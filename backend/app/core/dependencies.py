"""Shared FastAPI dependencies: authentication + role-based access control.

Usage in routers::

    @router.get("/me")
    async def me(user: CurrentUser): ...

    @router.get("/admin", dependencies=[Depends(require_roles(UserRole.ADMIN))])
    async def admin_only(): ...
"""

from __future__ import annotations

import uuid
from typing import Annotated

import jwt
from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.exceptions import AuthenticationError, PermissionError
from app.core.security import TokenType, decode_token
from app.models.enums import UserRole, UserStatus
from app.models.user import User

_bearer = HTTPBearer(auto_error=False)


async def get_current_user(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    if credentials is None:
        raise AuthenticationError("Missing bearer token.")
    try:
        payload = decode_token(credentials.credentials, expected_type=TokenType.ACCESS)
    except jwt.ExpiredSignatureError as exc:
        raise AuthenticationError("Access token has expired.") from exc
    except jwt.PyJWTError as exc:
        raise AuthenticationError("Invalid access token.") from exc

    user = await db.get(User, uuid.UUID(payload["sub"]))
    if user is None or user.is_deleted:
        raise AuthenticationError("User no longer exists.")
    if user.status in (UserStatus.SUSPENDED, UserStatus.DEACTIVATED):
        raise PermissionError("Account is not active.")

    request.state.user_id = str(user.id)
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_roles(*roles: UserRole):
    """Dependency factory enforcing that the caller holds one of ``roles``."""

    async def _guard(user: CurrentUser) -> User:
        if user.role not in roles:
            raise PermissionError("Insufficient role for this resource.")
        return user

    return _guard


async def require_verified(user: CurrentUser) -> User:
    if not user.is_email_verified:
        raise PermissionError("Email verification required.")
    return user
