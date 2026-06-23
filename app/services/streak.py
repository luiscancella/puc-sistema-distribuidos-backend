from datetime import date, timedelta
from typing import List
from uuid import UUID
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from ..models.models import CheckInPhoto


def points_for_streak(streak: int) -> int:
    table = {
        1: 5,
        2: 8,
        3: 12,
        4: 17,
        5: 23,
        6: 30,
        7: 40
    }
    if streak <= 0:
        return 0
    if streak in table:
        return table[streak]
    if streak >= 30:
        return 100
    return round(40 + (100 - 40) * (streak - 7) / (30 - 7))


async def _get_checkin_dates(student_id: UUID, db: AsyncSession) -> List[date]:
    result = await db.execute(
        select(func.date(CheckInPhoto.submitted_at))
        .where(CheckInPhoto.student_id == student_id)
        .distinct()
        .order_by(func.date(CheckInPhoto.submitted_at).desc())
    )
    return [row[0] for row in result.fetchall()]


async def calculate_current_streak(student_id: UUID, db: AsyncSession) -> int:
    dates = set(await _get_checkin_dates(student_id, db))
    today = date.today()
    current = today if today in dates else today - timedelta(days=1)
    streak = 0
    while current in dates:
        streak += 1
        current -= timedelta(days=1)
    return streak


async def calculate_best_streak(student_id: UUID, db: AsyncSession) -> int:
    dates = sorted(await _get_checkin_dates(student_id, db))
    if not dates:
        return 0
    best = current = 1
    for i in range(1, len(dates)):
        if (dates[i] - dates[i - 1]).days == 1:
            current += 1
            best = max(best, current)
        elif (dates[i] - dates[i - 1]).days > 1:
            current = 1
    return best


async def checked_in_today(student_id: UUID, db: AsyncSession) -> bool:
    dates = set(await _get_checkin_dates(student_id, db))
    return date.today() in dates
