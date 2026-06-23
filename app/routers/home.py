from datetime import date, datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from ..database import get_db
from ..dependencies import get_current_student
from ..models.models import CheckInPhoto, Course, CourseSchedule, Group, GroupCourse, Student
from ..schemas.schemas import (
    CheckInInfo, CourseOut, GroupBasic, GroupMemberBasic, HomeResponse, ScheduleOut, StreakInfo, StudentOut,
)
from ..services.streak import calculate_current_streak, checked_in_today, points_for_streak

router = APIRouter(tags=["home"])


@router.get("/home", response_model=HomeResponse)
async def get_home(
    db: AsyncSession = Depends(get_db),
    student: Student = Depends(get_current_student),
):
    current_streak = await calculate_current_streak(student.id, db)
    today_checked = await checked_in_today(student.id, db)
    today_str = date.today().isoformat()
    midnight = datetime.combine(date.today(), datetime.min.time()).replace(tzinfo=timezone.utc)

    group_data = None
    if student.group_id:
        result = await db.execute(select(Group).where(Group.id == student.group_id))
        group = result.scalar_one_or_none()
        if group:
            members_result = await db.execute(
                select(Student).where(Student.group_id == group.id)
            )
            members_list = members_result.scalars().all()
            group_members = []
            for m in members_list:
                pts_result = await db.execute(
                    select(func.coalesce(func.sum(CheckInPhoto.points_earned), 0))
                    .where(CheckInPhoto.student_id == m.id)
                )
                pts = pts_result.scalar() or 0
                group_members.append(
                    GroupMemberBasic(
                        student=StudentOut(id=m.id, name=m.name, email=m.email, groupId=m.group_id),
                        points=pts,
                    )
                )
            
            courses_result = await db.execute(
                select(Course).where(Course.id.in_(
                    select(GroupCourse.course_id).where(GroupCourse.group_id == group.id)
                ))
            )
            courses_list = courses_result.scalars().all()
            courses_out = []
            for course in courses_list:
                schedules_result = await db.execute(
                    select(CourseSchedule).where(CourseSchedule.course_id == course.id)
                    .order_by(CourseSchedule.day, CourseSchedule.starts_at)
                )
                schedules = [
                    ScheduleOut(
                        id=s.id,
                        day=s.day,
                        startsAt=s.starts_at.isoformat(),
                        endsAt=s.ends_at.isoformat() if s.ends_at else None,
                    )
                    for s in schedules_result.scalars().all()
                ]
                courses_out.append(
                    CourseOut(
                        id=course.id,
                        shortLabel=course.short_label,
                        name=course.name,
                        teacher=course.teacher,
                        location=course.location,
                        schedules=schedules,
                    )
                )
            
            group_data = GroupBasic(members=group_members, courses=courses_out)

    return HomeResponse(
        streak=StreakInfo(
            currentStreak=current_streak,
            targetStreak=7,
            deadlineLabel=midnight.isoformat(),
        ),
        checkIn=CheckInInfo(
            checkedInToday=today_checked,
            pointReward=points_for_streak(current_streak + 1),
            dateLabel=today_str,
        ),
        group=group_data,
    )
