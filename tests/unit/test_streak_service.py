from datetime import date, timedelta
from unittest.mock import AsyncMock, patch

import pytest

from app.services.streak import (
    calculate_best_streak,
    calculate_current_streak,
    checked_in_today,
    points_for_streak,
)


def test_points_zero_or_negative():
    assert points_for_streak(0) == 0
    assert points_for_streak(-1) == 0


def test_points_table_values():
    assert points_for_streak(1) == 5
    assert points_for_streak(2) == 8
    assert points_for_streak(3) == 12
    assert points_for_streak(4) == 17
    assert points_for_streak(5) == 23
    assert points_for_streak(6) == 30
    assert points_for_streak(7) == 40


def test_points_at_30_or_above():
    assert points_for_streak(30) == 100
    assert points_for_streak(50) == 100


def test_points_between_7_and_30_are_interpolated():
    p = points_for_streak(18)
    assert 40 < p < 100


def test_points_increase_monotonically():
    values = [points_for_streak(i) for i in range(1, 31)]
    assert values == sorted(values)

async def test_current_streak_no_checkins():
    with patch("app.services.streak._get_checkin_dates", new_callable=AsyncMock, return_value=[]):
        assert await calculate_current_streak("any-id", None) == 0


async def test_current_streak_only_today():
    today = date.today()
    with patch("app.services.streak._get_checkin_dates", new_callable=AsyncMock, return_value=[today]):
        assert await calculate_current_streak("any-id", None) == 1


async def test_current_streak_consecutive_days_including_today():
    today = date.today()
    dates = [today, today - timedelta(days=1), today - timedelta(days=2)]
    with patch("app.services.streak._get_checkin_dates", new_callable=AsyncMock, return_value=dates):
        assert await calculate_current_streak("any-id", None) == 3


async def test_current_streak_gap_resets():
    today = date.today()
    dates = [today, today - timedelta(days=2)]
    with patch("app.services.streak._get_checkin_dates", new_callable=AsyncMock, return_value=dates):
        streak = await calculate_current_streak("any-id", None)
        assert streak == 1


async def test_current_streak_yesterday_only():
    yesterday = date.today() - timedelta(days=1)
    with patch("app.services.streak._get_checkin_dates", new_callable=AsyncMock, return_value=[yesterday]):
        assert await calculate_current_streak("any-id", None) == 1

async def test_best_streak_empty():
    with patch("app.services.streak._get_checkin_dates", new_callable=AsyncMock, return_value=[]):
        assert await calculate_best_streak("any-id", None) == 0


async def test_best_streak_single_day():
    dates = [date(2025, 1, 1)]
    with patch("app.services.streak._get_checkin_dates", new_callable=AsyncMock, return_value=dates):
        assert await calculate_best_streak("any-id", None) == 1


async def test_best_streak_picks_longest_run():
    dates = sorted([
        date(2025, 1, 1),
        date(2025, 1, 2),
        date(2025, 1, 3),
        date(2025, 1, 10),
        date(2025, 1, 11),
    ])
    with patch("app.services.streak._get_checkin_dates", new_callable=AsyncMock, return_value=dates):
        assert await calculate_best_streak("any-id", None) == 3


async def test_checked_in_today_true():
    with patch("app.services.streak._get_checkin_dates", new_callable=AsyncMock, return_value=[date.today()]):
        assert await checked_in_today("any-id", None) is True


async def test_checked_in_today_false():
    yesterday = date.today() - timedelta(days=1)
    with patch("app.services.streak._get_checkin_dates", new_callable=AsyncMock, return_value=[yesterday]):
        assert await checked_in_today("any-id", None) is False
