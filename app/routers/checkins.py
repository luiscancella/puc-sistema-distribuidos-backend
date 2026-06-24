import logging
import math
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
from uuid import UUID
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession
from ..database import get_db
from ..dependencies import get_current_student
from ..models.models import (
    AttendanceRecord, CheckInPhoto, ClassSession, Course,
    CourseSchedule, Group, GroupCourse, Student,
)
from ..schemas.schemas import CheckInResponse, ClassSessionOut, CourseSessionOut, CurrentClassResponse
from ..services.minio_service import upload_photo
from ..services.push import send_checkin_notification
from ..services.streak import calculate_current_streak, points_for_streak

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/check-ins", tags=["check-ins"])

LOCAL_TZ = ZoneInfo("America/Sao_Paulo")

DAY_MAP = {
    0: "MONDAY",
    1: "TUESDAY",
    2: "WEDNESDAY",
    3: "THURSDAY",
    4: "FRIDAY",
    5: "SATURDAY",
    6: "SUNDAY",
}


def _haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371000
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _checkin_window(schedule: CourseSchedule, session_date: date):
    start = datetime.combine(session_date, schedule.starts_at, tzinfo=LOCAL_TZ)
    if schedule.ends_at:
        end = datetime.combine(session_date, schedule.ends_at, tzinfo=LOCAL_TZ) + timedelta(minutes=30)
    else:
        end = start + timedelta(hours=2, minutes=30)
    return start, end


@router.get("/current-class", response_model=CurrentClassResponse)
async def current_class(
    db: AsyncSession = Depends(get_db),
    student: Student = Depends(get_current_student),
):
    if not student.group_id:
        return CurrentClassResponse(classSession=None)

    now = datetime.now(LOCAL_TZ)
    today = now.date()
    today_day = DAY_MAP[today.weekday()]

    # Get courses for the student's group
    gc_result = await db.execute(
        select(GroupCourse)
        .where(GroupCourse.group_id == student.group_id)
        .options(
            selectinload(GroupCourse.course).selectinload(Course.schedules)
        )
    )
    group_courses = gc_result.scalars().all()

    for gc in group_courses:
        course = gc.course
        for schedule in course.schedules:
            if schedule.day != today_day:
                continue
            start, end = _checkin_window(schedule, today)
            if not (start <= now <= end):
                continue

            # Get or create class session
            session_result = await db.execute(
                select(ClassSession).where(
                    ClassSession.course_id == course.id,
                    ClassSession.date == today,
                )
            )
            session = session_result.scalar_one_or_none()
            if not session:
                session = ClassSession(
                    course_id=course.id,
                    schedule_id=schedule.id,
                    date=today,
                )
                db.add(session)
                try:
                    await db.commit()
                    await db.refresh(session)
                except IntegrityError:
                    await db.rollback()
                    session_result = await db.execute(
                        select(ClassSession).where(
                            ClassSession.course_id == course.id,
                            ClassSession.date == today,
                        )
                    )
                    session = session_result.scalar_one()

            return CurrentClassResponse(
                classSession=ClassSessionOut(
                    id=session.id,
                    course=CourseSessionOut(
                        id=course.id,
                        name=course.name,
                        shortLabel=course.short_label,
                        location=course.location,
                    ),
                    date=today.isoformat(),
                )
            )

    return CurrentClassResponse(classSession=None)


@router.post("", response_model=CheckInResponse, status_code=201)
async def do_checkin(
    classSessionId: UUID = Form(...),
    photo: UploadFile = File(...),
    latitude: float = Form(...),
    longitude: float = Form(...),
    db: AsyncSession = Depends(get_db),
    student: Student = Depends(get_current_student),
):
    # Load session with course and schedule
    session_result = await db.execute(
        select(ClassSession)
        .where(ClassSession.id == classSessionId)
        .options(
            selectinload(ClassSession.course),
            selectinload(ClassSession.schedule),
        )
    )
    session = session_result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Class session not found")

    course = session.course
    schedule = session.schedule

    # Validate location
    distance = _haversine(latitude, longitude, course.latitude, course.longitude)
    if distance > course.radius_meters:
        raise HTTPException(
            status_code=422,
            detail={"error": "TOO_FAR", "distanceMeters": round(distance, 2)},
        )

    # Validate time window
    now = datetime.now(LOCAL_TZ)
    start, end = _checkin_window(schedule, session.date)
    if not (start <= now <= end):
        raise HTTPException(status_code=422, detail="Outside check-in window")

    # Check duplicate
    existing = await db.execute(
        select(CheckInPhoto).where(
            CheckInPhoto.student_id == student.id,
            CheckInPhoto.class_id == session.id,
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail={"error": "ALREADY_CHECKED_IN"})

    # Upload photo
    photo_data = await photo.read()
    object_name = f"checkins/{student.id}/{session.id}.jpg"
    photo_uri = upload_photo(object_name, photo_data)

    # Calculate points
    current_streak = await calculate_current_streak(student.id, db)
    new_streak = current_streak + 1
    points = points_for_streak(new_streak)

    # Insert records
    checkin = CheckInPhoto(
        class_id=session.id,
        student_id=student.id,
        photo_uri=photo_uri,
        points_earned=points,
    )
    db.add(checkin)

    attendance = AttendanceRecord(
        student_id=student.id,
        session_id=session.id,
        status="PRESENT",
    )
    db.add(attendance)

    try:
        await db.commit()
        await db.refresh(checkin)
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=409, detail={"error": "ALREADY_CHECKED_IN"})

    try:
        if student.group_id:
            members_result = await db.execute(
                select(Student).where(
                    Student.group_id == student.group_id,
                    Student.id != student.id,
                    Student.push_token.isnot(None),
                )
            )
            members = members_result.scalars().all()
            tokens = [m.push_token for m in members]
            if tokens:
                invalid_tokens = send_checkin_notification(tokens, student.name, course.name)
                if invalid_tokens:
                    for member in members:
                        if member.push_token in invalid_tokens:
                            member.push_token = None
                    await db.commit()
    except Exception:
        logger.exception("Failed to send check-in push notification")

    return CheckInResponse(
        checkInPhotoId=checkin.id,
        pointsEarned=points,
        streakCount=new_streak,
    )
