import io
from datetime import date, datetime, timedelta
from unittest.mock import patch
from zoneinfo import ZoneInfo

import pytest

from app.models.models import ClassSession, Course, CourseSchedule, Group, GroupCourse

LOCAL_TZ = ZoneInfo("America/Sao_Paulo")

DAY_MAP = {
    0: "MONDAY", 1: "TUESDAY", 2: "WEDNESDAY",
    3: "THURSDAY", 4: "FRIDAY", 5: "SATURDAY", 6: "SUNDAY",
}


async def _setup_active_class(db_session, university, student):
    """Create a course/schedule/session that is currently active and return the ClassSession."""
    now = datetime.now(LOCAL_TZ)
    today = now.date()
    today_day = DAY_MAP[today.weekday()]

    group = Group(name="Checkin Group", university_id=university.id, invite_code="CHK001")
    db_session.add(group)
    await db_session.flush()

    course = Course(
        short_label="CS101",
        name="Intro CS",
        teacher="Prof. A",
        location="Lab 1",
        latitude=0.0,
        longitude=0.0,
        radius_meters=1000,
        university_id=university.id,
    )
    db_session.add(course)
    await db_session.flush()

    starts_at = (now - timedelta(minutes=30)).time()
    ends_at = (now + timedelta(hours=1)).time()
    schedule = CourseSchedule(
        course_id=course.id,
        day=today_day,
        starts_at=starts_at,
        ends_at=ends_at,
    )
    db_session.add(schedule)
    await db_session.flush()

    db_session.add(GroupCourse(group_id=group.id, course_id=course.id))
    student.group_id = group.id

    session = ClassSession(course_id=course.id, schedule_id=schedule.id, date=today)
    db_session.add(session)
    await db_session.commit()
    await db_session.refresh(session)
    await db_session.refresh(student)
    return session


async def test_current_class_no_group(client, student, auth_token):
    resp = await client.get(
        "/check-ins/current-class",
        headers={"Authorization": f"Bearer {auth_token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["classSession"] is None


async def test_current_class_requires_auth(client):
    resp = await client.get("/check-ins/current-class")
    assert resp.status_code == 401


async def test_checkin_success(client, db_session, student, auth_token, university):
    session = await _setup_active_class(db_session, university, student)

    with (
        patch("app.routers.checkins.upload_photo", return_value="checkins/test.jpg"),
        patch("app.routers.checkins.send_checkin_notification", return_value=[]),
    ):
        resp = await client.post(
            "/check-ins",
            data={
                "classSessionId": str(session.id),
                "latitude": "0.0",
                "longitude": "0.0",
            },
            files={"photo": ("photo.jpg", io.BytesIO(b"fake"), "image/jpeg")},
            headers={"Authorization": f"Bearer {auth_token}"},
        )

    assert resp.status_code == 201
    data = resp.json()
    assert "checkInPhotoId" in data
    assert data["pointsEarned"] == 5   # first check-in = streak 1 = 5 pts
    assert data["streakCount"] == 1


async def test_checkin_duplicate_returns_409(client, db_session, student, auth_token, university):
    session = await _setup_active_class(db_session, university, student)

    with (
        patch("app.routers.checkins.upload_photo", return_value="checkins/test.jpg"),
        patch("app.routers.checkins.send_checkin_notification", return_value=[]),
    ):
        await client.post(
            "/check-ins",
            data={"classSessionId": str(session.id), "latitude": "0.0", "longitude": "0.0"},
            files={"photo": ("p.jpg", io.BytesIO(b"x"), "image/jpeg")},
            headers={"Authorization": f"Bearer {auth_token}"},
        )
        resp2 = await client.post(
            "/check-ins",
            data={"classSessionId": str(session.id), "latitude": "0.0", "longitude": "0.0"},
            files={"photo": ("p.jpg", io.BytesIO(b"x"), "image/jpeg")},
            headers={"Authorization": f"Bearer {auth_token}"},
        )

    assert resp2.status_code == 409


async def test_checkin_too_far_returns_422(client, db_session, student, auth_token, university):
    session = await _setup_active_class(db_session, university, student)

    with (
        patch("app.routers.checkins.upload_photo", return_value="checkins/test.jpg"),
        patch("app.routers.checkins.send_checkin_notification", return_value=[]),
    ):
        resp = await client.post(
            "/check-ins",
            data={
                "classSessionId": str(session.id),
                "latitude": "90.0",  # far from 0.0
                "longitude": "0.0",
            },
            files={"photo": ("p.jpg", io.BytesIO(b"x"), "image/jpeg")},
            headers={"Authorization": f"Bearer {auth_token}"},
        )

    assert resp.status_code == 422
    assert resp.json()["detail"]["error"] == "TOO_FAR"


async def test_checkin_session_not_found_returns_404(client, student, auth_token, university, db_session):
    import uuid
    group = Group(name="G", university_id=university.id, invite_code="GRP404")
    db_session.add(group)
    student.group_id = group.id  # type: ignore
    await db_session.commit()
    await db_session.refresh(student)

    with (
        patch("app.routers.checkins.upload_photo", return_value="checkins/test.jpg"),
        patch("app.routers.checkins.send_checkin_notification", return_value=[]),
    ):
        resp = await client.post(
            "/check-ins",
            data={
                "classSessionId": str(uuid.uuid4()),
                "latitude": "0.0",
                "longitude": "0.0",
            },
            files={"photo": ("p.jpg", io.BytesIO(b"x"), "image/jpeg")},
            headers={"Authorization": f"Bearer {auth_token}"},
        )

    assert resp.status_code == 404
