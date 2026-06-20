"""Repositories for the auth aggregate: users + refresh sessions."""

from __future__ import annotations

import uuid
from datetime import UTC

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.user import AuthSession, OAuthAccount, User
from app.shared.repository import BaseRepository


class UserRepository(BaseRepository[User]):
    model = User

    async def get_by_email(self, email: str) -> User | None:
        return await self.get_by(email=email.lower())

    async def get_with_profile(self, user_id: uuid.UUID) -> User | None:
        stmt = (
            select(User)
            .where(User.id == user_id, User.is_deleted.is_(False))
            .options(selectinload(User.profile), selectinload(User.subscription))
        )
        return await self.session.scalar(stmt)


class OAuthAccountRepository(BaseRepository[OAuthAccount]):
    model = OAuthAccount

    async def get_by_provider(self, provider: str, provider_account_id: str) -> OAuthAccount | None:
        return await self.get_by(provider=provider, provider_account_id=provider_account_id)


class AuthSessionRepository(BaseRepository[AuthSession]):
    model = AuthSession

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session)

    async def get_by_jti(self, jti: str) -> AuthSession | None:
        return await self.get_by(refresh_jti=jti)

    async def revoke_all_for_user(self, user_id: uuid.UUID) -> None:
        sessions = await self.list(user_id=user_id, limit=1000)
        from datetime import datetime

        now = datetime.now(UTC)
        for s in sessions:
            if s.revoked_at is None:
                s.revoked_at = now
        await self.session.flush()
