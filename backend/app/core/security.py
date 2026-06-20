"""Security primitives: password hashing + JWT issue/verify.

Token model:
  * access  — short-lived (minutes), carries identity + role + scopes
  * refresh — long-lived (days), carries a rotating ``jti`` so it can be
              revoked / rotated (see auth.service). Each token type is tagged
              with ``type`` to prevent cross-use.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from typing import Any

import jwt
from passlib.context import CryptContext

from app.core.config import settings

_pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")


class TokenType(StrEnum):
    ACCESS = "access"
    REFRESH = "refresh"
    EMAIL_VERIFY = "email_verify"
    PASSWORD_RESET = "password_reset"


# ---------------------------------------------------------------------- #
# Passwords
# ---------------------------------------------------------------------- #
def hash_password(plain: str) -> str:
    return _pwd.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    return _pwd.verify(plain, hashed)


# ---------------------------------------------------------------------- #
# JWT
# ---------------------------------------------------------------------- #
def _encode(payload: dict[str, Any], expires: timedelta, token_type: TokenType) -> str:
    now = datetime.now(UTC)
    to_encode = {
        **payload,
        "type": token_type.value,
        "iat": now,
        "nbf": now,
        "exp": now + expires,
        "jti": uuid.uuid4().hex,
    }
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def create_access_token(subject: str, *, role: str, extra: dict[str, Any] | None = None) -> str:
    return _encode(
        {"sub": subject, "role": role, **(extra or {})},
        timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
        TokenType.ACCESS,
    )


def create_refresh_token(subject: str, *, jti: str | None = None) -> tuple[str, str]:
    """Return ``(token, jti)``. The jti is persisted so it can be rotated/revoked."""
    now = datetime.now(UTC)
    token_jti = jti or uuid.uuid4().hex
    payload = {
        "sub": subject,
        "type": TokenType.REFRESH.value,
        "iat": now,
        "nbf": now,
        "exp": now + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        "jti": token_jti,
    }
    token = jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return token, token_jti


def create_email_token(subject: str, token_type: TokenType) -> str:
    hours = (
        settings.EMAIL_VERIFICATION_TOKEN_EXPIRE_HOURS
        if token_type is TokenType.EMAIL_VERIFY
        else settings.PASSWORD_RESET_TOKEN_EXPIRE_HOURS
    )
    return _encode({"sub": subject}, timedelta(hours=hours), token_type)


def decode_token(token: str, *, expected_type: TokenType | None = None) -> dict[str, Any]:
    """Decode + validate a JWT. Raises ``jwt.PyJWTError`` on failure."""
    payload = jwt.decode(
        token,
        settings.SECRET_KEY,
        algorithms=[settings.JWT_ALGORITHM],
        options={"require": ["exp", "iat", "sub", "type"]},
    )
    if expected_type and payload.get("type") != expected_type.value:
        raise jwt.InvalidTokenError(
            f"Expected token type {expected_type.value}, got {payload.get('type')}"
        )
    return payload
