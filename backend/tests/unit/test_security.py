"""Unit tests for password hashing + JWT issue/verify (no DB)."""

from __future__ import annotations

import jwt
import pytest

from app.core.security import (
    TokenType,
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)

pytestmark = pytest.mark.unit


def test_password_hash_roundtrip():
    hashed = hash_password("S3cret-pass!")
    assert hashed != "S3cret-pass!"
    assert verify_password("S3cret-pass!", hashed)
    assert not verify_password("wrong", hashed)


def test_access_token_contains_role_and_type():
    token = create_access_token("user-123", role="student")
    payload = decode_token(token, expected_type=TokenType.ACCESS)
    assert payload["sub"] == "user-123"
    assert payload["role"] == "student"
    assert payload["type"] == "access"


def test_refresh_token_has_unique_jti():
    t1, jti1 = create_refresh_token("u")
    t2, jti2 = create_refresh_token("u")
    assert jti1 != jti2
    assert decode_token(t1, expected_type=TokenType.REFRESH)["jti"] == jti1


def test_wrong_token_type_rejected():
    token = create_access_token("u", role="student")
    with pytest.raises(jwt.InvalidTokenError):
        decode_token(token, expected_type=TokenType.REFRESH)


def test_tampered_token_rejected():
    token = create_access_token("u", role="student")
    with pytest.raises(jwt.PyJWTError):
        decode_token(token + "x", expected_type=TokenType.ACCESS)
