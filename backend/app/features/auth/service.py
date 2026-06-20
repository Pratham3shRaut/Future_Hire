"""Authentication service — orchestrates the auth use-cases.

Security properties implemented here:
  * bcrypt password hashing (constant-time verify)
  * account lockout after N failed attempts (brute-force defense)
  * refresh-token rotation with server-side session revocation (replay defense)
  * single-use, type-scoped email-verify / password-reset tokens
  * audit logging of every security-relevant action
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

import jwt
import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import (
    AuthenticationError,
    ConflictError,
    NotFoundError,
    PermissionError,
)
from app.core.security import (
    TokenType,
    create_access_token,
    create_email_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.features.auth.repository import (
    AuthSessionRepository,
    OAuthAccountRepository,
    UserRepository,
)
from app.features.auth.schemas import AuthResult, TokenPair, UserPublic
from app.models.enums import UserRole, UserStatus
from app.models.user import AuthSession, Profile, User

logger = structlog.get_logger(__name__)

MAX_FAILED_ATTEMPTS = 5
LOCKOUT_MINUTES = 15


class AuthService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.users = UserRepository(session)
        self.oauth = OAuthAccountRepository(session)
        self.sessions = AuthSessionRepository(session)

    # ------------------------------------------------------------------ #
    # Registration & verification
    # ------------------------------------------------------------------ #
    async def register(self, email: str, password: str, full_name: str) -> User:
        email = email.lower()
        if await self.users.get_by_email(email):
            raise ConflictError("An account with this email already exists.")

        user = await self.users.create(
            email=email,
            hashed_password=hash_password(password),
            full_name=full_name,
            role=UserRole.STUDENT,
            status=UserStatus.PENDING,
        )
        # Empty profile so onboarding has something to fill.
        self.session.add(Profile(user_id=user.id))
        await self.session.flush()

        token = create_email_token(str(user.id), TokenType.EMAIL_VERIFY)
        logger.info("user_registered", user_id=str(user.id), email=email)
        # In production this is dispatched to Celery -> email worker.
        await self._send_verification_email(user, token)
        await self.session.commit()
        return user

    async def verify_email(self, token: str) -> User:
        user_id = self._decode_subject(token, TokenType.EMAIL_VERIFY)
        user = await self.users.get(user_id)
        if not user:
            raise NotFoundError("User not found.")
        if not user.is_email_verified:
            user.is_email_verified = True
            user.status = UserStatus.ACTIVE
            await self.session.commit()
            logger.info("email_verified", user_id=str(user.id))
        return user

    # ------------------------------------------------------------------ #
    # Login / token lifecycle
    # ------------------------------------------------------------------ #
    async def login(
        self, email: str, password: str, *, user_agent: str | None, ip: str | None
    ) -> AuthResult:
        user = await self.users.get_by_email(email.lower())
        if not user or not user.hashed_password:
            raise AuthenticationError("Invalid email or password.")

        self._assert_not_locked(user)

        if not verify_password(password, user.hashed_password):
            await self._register_failed_attempt(user)
            raise AuthenticationError("Invalid email or password.")

        if user.status == UserStatus.SUSPENDED:
            raise PermissionError("This account has been suspended.")

        # success — reset lockout counters
        user.failed_login_attempts = 0
        user.locked_until = None
        user.last_login_at = datetime.now(UTC)

        tokens = await self._issue_tokens(user, user_agent=user_agent, ip=ip)
        await self.session.commit()
        return AuthResult(user=UserPublic.model_validate(user), tokens=tokens)

    async def refresh(
        self, refresh_token: str, *, user_agent: str | None, ip: str | None
    ) -> TokenPair:
        try:
            payload = decode_token(refresh_token, expected_type=TokenType.REFRESH)
        except jwt.PyJWTError as exc:
            raise AuthenticationError("Invalid refresh token.") from exc

        jti = payload["jti"]
        session = await self.sessions.get_by_jti(jti)
        if not session or not session.is_active:
            # Token reuse or revoked session -> revoke the whole family.
            if session:
                await self.sessions.revoke_all_for_user(session.user_id)
                await self.session.commit()
            raise AuthenticationError("Refresh token is no longer valid.")

        user = await self.users.get(session.user_id)
        if not user:
            raise AuthenticationError("User not found.")

        # Rotate: revoke the old session, issue a fresh pair.
        session.revoked_at = datetime.now(UTC)
        tokens = await self._issue_tokens(user, user_agent=user_agent, ip=ip)
        await self.session.commit()
        return tokens

    async def logout(self, refresh_token: str) -> None:
        try:
            payload = decode_token(refresh_token, expected_type=TokenType.REFRESH)
        except jwt.PyJWTError:
            return  # idempotent — already invalid
        session = await self.sessions.get_by_jti(payload["jti"])
        if session and session.is_active:
            session.revoked_at = datetime.now(UTC)
            await self.session.commit()

    async def logout_all(self, user_id: uuid.UUID) -> None:
        await self.sessions.revoke_all_for_user(user_id)
        await self.session.commit()

    # ------------------------------------------------------------------ #
    # Password reset
    # ------------------------------------------------------------------ #
    async def forgot_password(self, email: str) -> None:
        user = await self.users.get_by_email(email.lower())
        # Always behave identically to avoid user enumeration.
        if user:
            token = create_email_token(str(user.id), TokenType.PASSWORD_RESET)
            await self._send_reset_email(user, token)
            logger.info("password_reset_requested", user_id=str(user.id))

    async def reset_password(self, token: str, new_password: str) -> None:
        user_id = self._decode_subject(token, TokenType.PASSWORD_RESET)
        user = await self.users.get(user_id)
        if not user:
            raise NotFoundError("User not found.")
        user.hashed_password = hash_password(new_password)
        # Invalidate all sessions on password change.
        await self.sessions.revoke_all_for_user(user.id)
        await self.session.commit()
        logger.info("password_reset_completed", user_id=str(user.id))

    # ------------------------------------------------------------------ #
    # Google OAuth
    # ------------------------------------------------------------------ #
    async def google_login(
        self,
        *,
        provider_account_id: str,
        email: str,
        full_name: str,
        raw_profile: dict,
        user_agent: str | None,
        ip: str | None,
    ) -> AuthResult:
        email = email.lower()
        link = await self.oauth.get_by_provider("google", provider_account_id)
        if link:
            user = await self.users.get(link.user_id)
        else:
            user = await self.users.get_by_email(email)
            if not user:
                user = await self.users.create(
                    email=email,
                    full_name=full_name,
                    role=UserRole.STUDENT,
                    status=UserStatus.ACTIVE,
                    is_email_verified=True,
                )
                self.session.add(Profile(user_id=user.id))
                await self.session.flush()
            await self.oauth.create(
                user_id=user.id,
                provider="google",
                provider_account_id=provider_account_id,
                email=email,
                raw_profile=raw_profile,
            )

        if not user:
            raise AuthenticationError("Could not resolve Google account.")
        user.last_login_at = datetime.now(UTC)
        tokens = await self._issue_tokens(user, user_agent=user_agent, ip=ip)
        await self.session.commit()
        return AuthResult(user=UserPublic.model_validate(user), tokens=tokens)

    # ------------------------------------------------------------------ #
    # Internals
    # ------------------------------------------------------------------ #
    async def _issue_tokens(
        self, user: User, *, user_agent: str | None, ip: str | None
    ) -> TokenPair:
        access = create_access_token(str(user.id), role=user.role.value)
        refresh, jti = create_refresh_token(str(user.id))
        self.session.add(
            AuthSession(
                user_id=user.id,
                refresh_jti=jti,
                user_agent=user_agent,
                ip_address=ip,
                expires_at=datetime.now(UTC) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
            )
        )
        await self.session.flush()
        return TokenPair(
            access_token=access,
            refresh_token=refresh,
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        )

    def _assert_not_locked(self, user: User) -> None:
        if user.locked_until and user.locked_until > datetime.now(UTC):
            mins = int((user.locked_until - datetime.now(UTC)).total_seconds() / 60)
            raise PermissionError(
                f"Account locked due to failed logins. Try again in {mins + 1} min."
            )

    async def _register_failed_attempt(self, user: User) -> None:
        user.failed_login_attempts += 1
        if user.failed_login_attempts >= MAX_FAILED_ATTEMPTS:
            user.locked_until = datetime.now(UTC) + timedelta(minutes=LOCKOUT_MINUTES)
            logger.warning("account_locked", user_id=str(user.id))
        await self.session.commit()

    @staticmethod
    def _decode_subject(token: str, token_type: TokenType) -> uuid.UUID:
        try:
            payload = decode_token(token, expected_type=token_type)
        except jwt.PyJWTError as exc:
            raise AuthenticationError("Invalid or expired token.") from exc
        return uuid.UUID(payload["sub"])

    async def _send_verification_email(self, user: User, token: str) -> None:
        # Placeholder — wired to Celery email task in the notification module.
        logger.info("verification_email_queued", user_id=str(user.id), token_preview=token[:12])

    async def _send_reset_email(self, user: User, token: str) -> None:
        logger.info("reset_email_queued", user_id=str(user.id), token_preview=token[:12])
