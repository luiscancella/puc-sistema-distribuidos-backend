from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from ..database import get_db
from ..dependencies import get_current_student
from ..models.models import CheckInPhoto, Group, Student, University
from ..schemas.schemas import ProfileResponse, ProfileStats, RegisterPushTokenRequest, StudentOut
from ..services.streak import calculate_best_streak, calculate_current_streak

router = APIRouter(tags=["profile"])


@router.post("/profile/push-token")
async def register_push_token(
    body: RegisterPushTokenRequest,
    db: AsyncSession = Depends(get_db),
    student: Student = Depends(get_current_student),
):
    student.push_token = body.pushToken
    await db.commit()
    return {"ok": True}


@router.get("/profile", response_model=ProfileResponse)
async def get_profile(
    db: AsyncSession = Depends(get_db),
    student: Student = Depends(get_current_student),
):
    # Total approved check-ins
    checkins_result = await db.execute(
        select(func.count(CheckInPhoto.id))
        .where(CheckInPhoto.student_id == student.id)
        .where(CheckInPhoto.status == "APPROVED")
    )
    total_checkins = checkins_result.scalar() or 0

    # Total points
    points_result = await db.execute(
        select(func.coalesce(func.sum(CheckInPhoto.points_earned), 0))
        .where(CheckInPhoto.student_id == student.id)
    )
    total_points = points_result.scalar() or 0

    current_streak = await calculate_current_streak(student.id, db)
    best_streak = await calculate_best_streak(student.id, db)

    # Rank in group
    rank = 1
    university_name = None
    if student.group_id:
        members_result = await db.execute(
            select(Student).where(Student.group_id == student.group_id)
        )
        members = members_result.scalars().all()

        # Get points for all members
        member_points = []
        for m in members:
            r = await db.execute(
                select(func.coalesce(func.sum(CheckInPhoto.points_earned), 0))
                .where(CheckInPhoto.student_id == m.id)
            )
            member_points.append((m.id, r.scalar() or 0))

        member_points.sort(key=lambda x: x[1], reverse=True)
        for i, (mid, _) in enumerate(member_points):
            if mid == student.id:
                rank = i + 1
                break

        # University name from group
        group_result = await db.execute(select(Group).where(Group.id == student.group_id))
        group = group_result.scalar_one_or_none()
        if group:
            uni_result = await db.execute(select(University).where(University.id == group.university_id))
            uni = uni_result.scalar_one_or_none()
            if uni:
                university_name = uni.name

    return ProfileResponse(
        student=StudentOut(id=student.id, name=student.name, email=student.email, groupId=student.group_id),
        universityName=university_name,
        stats=ProfileStats(
            checkIns=total_checkins,
            currentStreak=current_streak,
            bestStreak=best_streak,
            points=total_points,
            rank=rank,
        ),
    )
