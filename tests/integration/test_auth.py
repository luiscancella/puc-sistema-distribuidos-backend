import pytest


async def test_sign_up_success(client):
    resp = await client.post("/auth/sign-up", json={
        "name": "John Doe",
        "email": "john@example.com",
        "password": "secret123",
    })
    assert resp.status_code == 201
    data = resp.json()
    assert "token" in data
    assert data["student"]["email"] == "john@example.com"
    assert data["student"]["name"] == "John Doe"
    assert data["student"]["groupId"] is None


async def test_sign_up_duplicate_email_returns_409(client):
    payload = {"name": "Alice", "email": "alice@example.com", "password": "pw"}
    r1 = await client.post("/auth/sign-up", json=payload)
    assert r1.status_code == 201
    r2 = await client.post("/auth/sign-up", json=payload)
    assert r2.status_code == 409


async def test_sign_in_success(client):
    await client.post("/auth/sign-up", json={
        "name": "Bob", "email": "bob@example.com", "password": "pass123",
    })
    resp = await client.post("/auth/sign-in", json={
        "email": "bob@example.com", "password": "pass123",
    })
    assert resp.status_code == 200
    assert "token" in resp.json()


async def test_sign_in_wrong_password_returns_401(client):
    await client.post("/auth/sign-up", json={
        "name": "Carol", "email": "carol@example.com", "password": "correct",
    })
    resp = await client.post("/auth/sign-in", json={
        "email": "carol@example.com", "password": "wrong",
    })
    assert resp.status_code == 401


async def test_sign_in_nonexistent_user_returns_401(client):
    resp = await client.post("/auth/sign-in", json={
        "email": "nobody@example.com", "password": "pw",
    })
    assert resp.status_code == 401


async def test_sign_up_token_is_usable(client):
    resp = await client.post("/auth/sign-up", json={
        "name": "Dave", "email": "dave@example.com", "password": "pw",
    })
    token = resp.json()["token"]
    me = await client.get("/profile", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
