from datetime import timedelta

import pytest

from app.services.auth import (
    _parse_expires_in,
    create_token,
    decode_token,
    hash_password,
    verify_password,
)


def test_hash_password_produces_different_hashes():
    h1 = hash_password("secret")
    h2 = hash_password("secret")
    assert h1 != h2  # bcrypt salts are random


def test_verify_password_correct():
    hashed = hash_password("mypassword")
    assert verify_password("mypassword", hashed) is True


def test_verify_password_wrong():
    hashed = hash_password("mypassword")
    assert verify_password("wrong", hashed) is False


def test_parse_expires_in_days():
    assert _parse_expires_in("30d") == timedelta(days=30)
    assert _parse_expires_in("1d") == timedelta(days=1)


def test_parse_expires_in_hours():
    assert _parse_expires_in("12h") == timedelta(hours=12)


def test_parse_expires_in_minutes():
    assert _parse_expires_in("60") == timedelta(minutes=60)


def test_create_and_decode_token():
    token = create_token("student-uuid-123", "student@test.com")
    payload = decode_token(token)
    assert payload is not None
    assert payload["studentId"] == "student-uuid-123"
    assert payload["email"] == "student@test.com"


def test_decode_invalid_token_returns_none():
    assert decode_token("not.a.valid.token") is None


def test_decode_tampered_token_returns_none():
    token = create_token("id", "email@test.com")
    tampered = token[:-5] + "XXXXX"
    assert decode_token(tampered) is None
