import random
import string
from datetime import datetime, timedelta, timezone
from typing import List
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession
from ..database import get_db
from ..dependencies import get_current_student
from ..models.models import CheckInPhoto, Course, CourseSchedule, Group, GroupCourse, Student, University
from ..schemas.schemas import (
    CourseOut, CreateGroupRequest, GroupDetailResponse, GroupIdResponse,
    GroupMember, JoinGroupRequest, ScheduleOut, StudentOut, UniversityOut,
)

router = APIRouter(prefix="/groups", tags=["groups"])


def _generate_invite_code() -> str:
    chars = string.ascii_uppercase + string.digits
    return "".join(random.choices(chars, k=6))


async def _get_student_points(student_id: UUID, db: AsyncSession) -> int:
    result = await db.execute(
        select(func.coalesce(func.sum(CheckInPhoto.points_earned), 0))
        .where(CheckInPhoto.student_id == student_id)
    )
    return result.scalar() or 0


@router.post("", response_model=GroupIdResponse, status_code=201)
async def create_group(
    body: CreateGroupRequest,
    db: AsyncSession = Depends(get_db),
    student: Student = Depends(get_current_student),
):
    invite_code = _generate_invite_code()
    # Ensure unique invite code
    for _ in range(10):
        result = await db.execute(select(Group).where(Group.invite_code == invite_code))
        if not result.scalar_one_or_none():
            break
        invite_code = _generate_invite_code()

    group = Group(
        name=body.name,
        university_id=body.universityId,
        invite_code=invite_code,
    )
    db.add(group)
    await db.flush()

    for course_id in body.courseIds:
        db.add(GroupCourse(group_id=group.id, course_id=course_id))

    student.group_id = group.id
    await db.commit()
    await db.refresh(group)
    return GroupIdResponse(groupId=group.id)


@router.post("/join", response_model=GroupIdResponse)
async def join_group(
    body: JoinGroupRequest,
    db: AsyncSession = Depends(get_db),
    student: Student = Depends(get_current_student),
):
    if student.group_id:
        raise HTTPException(status_code=409, detail="Student already belongs to a group")

    result = await db.execute(select(Group).where(Group.invite_code == body.inviteCode))
    group = result.scalar_one_or_none()
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")

    count_result = await db.execute(
        select(func.count(Student.id)).where(Student.group_id == group.id)
    )
    member_count = count_result.scalar() or 0
    if member_count >= group.member_limit:
        raise HTTPException(status_code=409, detail="Group is full")

    student.group_id = group.id
    await db.commit()
    return GroupIdResponse(groupId=group.id)


@router.get("/{group_id}", response_model=GroupDetailResponse)
async def get_group(
    group_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_student: Student = Depends(get_current_student),
):
    result = await db.execute(
        select(Group)
        .where(Group.id == group_id)
        .options(
            selectinload(Group.university),
            selectinload(Group.students),
            selectinload(Group.group_courses).selectinload(GroupCourse.course).selectinload(Course.schedules),
        )
    )
    group = result.scalar_one_or_none()
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")

    # Weekly check-ins
    week_ago = datetime.now(timezone.utc) - timedelta(days=7)
    member_ids = [s.id for s in group.students]
    weekly_result = await db.execute(
        select(func.count(CheckInPhoto.id))
        .where(CheckInPhoto.student_id.in_(member_ids))
        .where(CheckInPhoto.submitted_at >= week_ago)
    )
    weekly_checkins = weekly_result.scalar() or 0

    # Build members with points
    members: List[GroupMember] = []
    for s in group.students:
        pts = await _get_student_points(s.id, db)
        members.append(
            GroupMember(
                student=StudentOut(id=s.id, name=s.name, email=s.email, groupId=s.group_id),
                points=pts,
                isCurrentUser=(s.id == current_student.id),
            )
        )
    members.sort(key=lambda m: m.points, reverse=True)

    courses_out = []
    for gc in group.group_courses:
        c = gc.course
        schedules = [
            ScheduleOut(
                id=sch.id,
                day=sch.day,
                startsAt=sch.starts_at.strftime("%H:%M"),
                endsAt=sch.ends_at.strftime("%H:%M") if sch.ends_at else None,
            )
            for sch in c.schedules
        ]
        courses_out.append(
            CourseOut(
                id=c.id,
                shortLabel=c.short_label,
                name=c.name,
                teacher=c.teacher,
                location=c.location,
                schedules=schedules,
            )
        )

    return GroupDetailResponse(
        id=group.id,
        name=group.name,
        university=UniversityOut(
            id=group.university.id,
            name=group.university.name,
            shortLabel=group.university.short_label,
        ),
        memberCount=len(group.students),
        memberLimit=group.member_limit,
        inviteCode=group.invite_code,
        weeklyCheckIns=weekly_checkins,
        courses=courses_out,
        members=members,
    )
