from typing import List
from uuid import UUID
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession
from ..database import get_db
from ..dependencies import get_current_student
from ..models.models import Course, CourseSchedule, Student, University
from ..schemas.schemas import CourseOut, ScheduleOut, UniversityOut

router = APIRouter(tags=["universities"])


@router.get("/universities", response_model=List[UniversityOut])
async def list_universities(
    db: AsyncSession = Depends(get_db),
    _: Student = Depends(get_current_student),
):
    result = await db.execute(select(University))
    universities = result.scalars().all()
    return [UniversityOut(id=u.id, name=u.name, shortLabel=u.short_label) for u in universities]


@router.get("/universities/{university_id}/courses", response_model=List[CourseOut])
async def list_courses(
    university_id: UUID,
    db: AsyncSession = Depends(get_db),
    _: Student = Depends(get_current_student),
):
    result = await db.execute(
        select(Course)
        .where(Course.university_id == university_id)
        .options(selectinload(Course.schedules))
    )
    courses = result.scalars().all()
    out = []
    for c in courses:
        schedules = [
            ScheduleOut(
                id=s.id,
                day=s.day,
                startsAt=s.starts_at.strftime("%H:%M"),
                endsAt=s.ends_at.strftime("%H:%M") if s.ends_at else None,
            )
            for s in c.schedules
        ]
        out.append(
            CourseOut(
                id=c.id,
                shortLabel=c.short_label,
                name=c.name,
                teacher=c.teacher,
                location=c.location,
                schedules=schedules,
            )
        )
    return out
