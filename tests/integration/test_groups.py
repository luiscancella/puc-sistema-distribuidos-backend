import pytest
from sqlalchemy import select

from app.models.models import Course, CourseSchedule, Group, GroupCourse, Student
from app.services.auth import create_token, hash_password


async def test_create_group_success(client, student, auth_token, university, db_session):
    course = Course(
        short_label="MAT101",
        name="Calculus",
        teacher="Prof. Smith",
        location="Room A",
        latitude=-23.55,
        longitude=-46.63,
        university_id=university.id,
    )
    db_session.add(course)
    await db_session.commit()
    await db_session.refresh(course)

    resp = await client.post(
        "/groups",
        json={
            "universityId": str(university.id),
            "name": "Study Group Alpha",
            "courseIds": [str(course.id)],
        },
        headers={"Authorization": f"Bearer {auth_token}"},
    )
    assert resp.status_code == 201
    assert "groupId" in resp.json()


async def test_create_group_requires_auth(client, university):
    resp = await client.post(
        "/groups",
        json={"universityId": str(university.id), "name": "G", "courseIds": []},
    )
    assert resp.status_code == 401


async def test_join_group_success(client, university, db_session):
    group = Group(name="Open Group", university_id=university.id, invite_code="JOIN01")
    db_session.add(group)
    await db_session.commit()

    joiner = Student(name="Joiner", email="joiner@example.com", password_hash=hash_password("pw"))
    db_session.add(joiner)
    await db_session.commit()
    await db_session.refresh(joiner)
    token = create_token(str(joiner.id), joiner.email)

    resp = await client.post(
        "/groups/join",
        json={"inviteCode": "JOIN01"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    assert "groupId" in resp.json()


async def test_join_group_already_member_returns_409(client, student, auth_token, group):
    resp = await client.post(
        "/groups/join",
        json={"inviteCode": group.invite_code},
        headers={"Authorization": f"Bearer {auth_token}"},
    )
    assert resp.status_code == 409


async def test_join_group_invalid_code_returns_404(client, student, auth_token):
    resp = await client.post(
        "/groups/join",
        json={"inviteCode": "NOCODE"},
        headers={"Authorization": f"Bearer {auth_token}"},
    )
    assert resp.status_code == 404


async def test_get_group_detail(client, student, auth_token, group, university):
    resp = await client.get(
        f"/groups/{group.id}",
        headers={"Authorization": f"Bearer {auth_token}"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["id"] == str(group.id)
    assert data["name"] == group.name
    assert data["university"]["id"] == str(university.id)
    assert data["memberCount"] == 1
    assert len(data["members"]) == 1


async def test_get_group_not_found_returns_404(client, student, auth_token):
    import uuid
    fake_id = uuid.uuid4()
    resp = await client.get(
        f"/groups/{fake_id}",
        headers={"Authorization": f"Bearer {auth_token}"},
    )
    assert resp.status_code == 404
