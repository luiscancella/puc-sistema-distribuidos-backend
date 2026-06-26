from datetime import time

import pytest

from app.models.models import Course, CourseSchedule


async def test_list_universities_empty(client, student, auth_token):
    resp = await client.get("/universities", headers={"Authorization": f"Bearer {auth_token}"})
    assert resp.status_code == 200
    assert resp.json() == []


async def test_list_universities(client, student, auth_token, university):
    resp = await client.get("/universities", headers={"Authorization": f"Bearer {auth_token}"})
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 1
    assert data[0]["id"] == str(university.id)
    assert data[0]["name"] == university.name


async def test_list_universities_requires_auth(client):
    resp = await client.get("/universities")
    assert resp.status_code == 401


async def test_list_courses_for_university(client, student, auth_token, university, db_session):
    course = Course(
        short_label="ENG101",
        name="Engineering Basics",
        teacher="Prof. B",
        location="Building C",
        latitude=-23.0,
        longitude=-46.0,
        university_id=university.id,
    )
    db_session.add(course)
    await db_session.flush()

    schedule = CourseSchedule(
        course_id=course.id,
        day="MONDAY",
        starts_at=time(8, 0),
        ends_at=time(10, 0),
    )
    db_session.add(schedule)
    await db_session.commit()

    resp = await client.get(
        f"/universities/{university.id}/courses",
        headers={"Authorization": f"Bearer {auth_token}"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 1
    assert data[0]["shortLabel"] == "ENG101"
    assert len(data[0]["schedules"]) == 1
    assert data[0]["schedules"][0]["day"] == "MONDAY"


async def test_list_courses_empty(client, student, auth_token, university):
    resp = await client.get(
        f"/universities/{university.id}/courses",
        headers={"Authorization": f"Bearer {auth_token}"},
    )
    assert resp.status_code == 200
    assert resp.json() == []
