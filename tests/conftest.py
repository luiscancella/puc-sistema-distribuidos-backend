from datetime import UTC, datetime
from unittest.mock import AsyncMock, patch

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from app.main import app
from app.models.models import Group, Student, University
from app.services.auth import create_token, hash_password

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


def _sqlite_now():
    return datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S.%f")


@pytest_asyncio.fixture
async def db_engine():
    engine = create_async_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})

    @event.listens_for(engine.sync_engine, "connect")
    def on_connect(dbapi_conn, _):
        dbapi_conn.create_function("now", 0, _sqlite_now)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield engine

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest_asyncio.fixture
async def db_session(db_engine):
    Session = sessionmaker(db_engine, class_=AsyncSession, expire_on_commit=False)
    async with Session() as session:
        yield session


@pytest_asyncio.fixture
async def client(db_session):
    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    with (
        patch("app.main.init_db", new_callable=AsyncMock),
        patch("app.main.ensure_bucket"),
        patch("app.main.seed", new_callable=AsyncMock),
    ):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            yield ac

    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def student(db_session) -> Student:
    s = Student(
        name="Test Student",
        email="test@example.com",
        password_hash=hash_password("password123"),
    )
    db_session.add(s)
    await db_session.commit()
    await db_session.refresh(s)
    return s


@pytest_asyncio.fixture
async def auth_token(student) -> str:
    return create_token(str(student.id), student.email)


@pytest_asyncio.fixture
async def university(db_session) -> University:
    u = University(name="Test University", short_label="TU")
    db_session.add(u)
    await db_session.commit()
    await db_session.refresh(u)
    return u


@pytest_asyncio.fixture
async def group(db_session, university, student) -> Group:
    g = Group(name="Test Group", university_id=university.id, invite_code="TSTGRP")
    db_session.add(g)
    await db_session.flush()
    student.group_id = g.id
    await db_session.commit()
    await db_session.refresh(g)
    await db_session.refresh(student)
    return g
