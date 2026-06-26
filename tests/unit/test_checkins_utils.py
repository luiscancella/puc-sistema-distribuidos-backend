from dataclasses import dataclass
from datetime import date, datetime, time
from typing import Optional
from zoneinfo import ZoneInfo

import pytest

from app.routers.checkins import _checkin_window, _haversine

LOCAL_TZ = ZoneInfo("America/Sao_Paulo")


@dataclass
class FakeSchedule:
    starts_at: time
    ends_at: Optional[time] = None


# ── _haversine ────────────────────────────────────────────────────────────────

def test_haversine_same_point_is_zero():
    assert _haversine(0.0, 0.0, 0.0, 0.0) == pytest.approx(0.0)


def test_haversine_known_distance_sp_to_rio():
    # São Paulo (-23.55, -46.63) para o Rio de Janeiro (-22.91, -43.17): ~357 km
    dist = _haversine(-23.5505, -46.6333, -22.9068, -43.1729)
    assert 350_000 < dist < 370_000


def test_haversine_short_distance():
    # ~111 m per 0.001° along equator
    dist = _haversine(0.0, 0.0, 0.0, 0.001)
    assert 100 < dist < 120


def test_haversine_is_symmetric():
    d1 = _haversine(10.0, 20.0, 30.0, 40.0)
    d2 = _haversine(30.0, 40.0, 10.0, 20.0)
    assert d1 == pytest.approx(d2)


# ── _checkin_window ───────────────────────────────────────────────────────────

def test_checkin_window_with_ends_at():
    schedule = FakeSchedule(starts_at=time(8, 0), ends_at=time(10, 0))
    session_date = date(2025, 1, 15)
    start, end = _checkin_window(schedule, session_date)

    assert start == datetime(2025, 1, 15, 8, 0, tzinfo=LOCAL_TZ)
    # ends_at + 30 min
    assert end == datetime(2025, 1, 15, 10, 30, tzinfo=LOCAL_TZ)


def test_checkin_window_without_ends_at():
    schedule = FakeSchedule(starts_at=time(14, 0), ends_at=None)
    session_date = date(2025, 3, 10)
    start, end = _checkin_window(schedule, session_date)

    assert start == datetime(2025, 3, 10, 14, 0, tzinfo=LOCAL_TZ)
    # starts + 2h30min
    assert end == datetime(2025, 3, 10, 16, 30, tzinfo=LOCAL_TZ)


def test_checkin_window_end_is_after_start():
    schedule = FakeSchedule(starts_at=time(9, 0), ends_at=time(11, 0))
    start, end = _checkin_window(schedule, date(2025, 6, 1))
    assert end > start
