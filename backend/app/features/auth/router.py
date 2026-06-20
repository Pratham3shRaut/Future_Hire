"""Authentication & session-management API.

Routes here back the frontend Login / Register / Forgot-password / Google-login
/ Profile-setup screens. The refresh token is also set as an httpOnly, Secure,
SameSite=strict cookie so the SPA can refresh without exposing it to JS.
"""

from __future__ import annotations

import secrets
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.core.dependencies import CurrentUser
from app.core.responses import APIResponse
from app.features.auth import google
from app.features.auth.schemas import (
    AuthResult,
    ForgotPasswordRequest,
    GoogleCallbackRequest,
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    ResetPasswordRequest,
    TokenPair,
    UserPublic,
    VerifyEmailRequest,
)
from app.features.auth.service import AuthService

router = APIRouter(prefix="/auth", tags=["Authentication"])

_REFRESH_COOKIE = "fh_refresh"


def _set_refresh_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=_REFRESH_COOKIE,
        value=token,
        httponly=True,
        secure=settings.is_production,
        samesite="strict",
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 86_400,
        path=settings.API_V1_PREFIX + "/auth",
    )


def _client_meta(request: Request) -> tuple[str | None, str | None]:
    ua = request.headers.get("user-agent")
    ip = request.client.host if request.client else None
    return ua, ip


def _service(db: Annotated[AsyncSession, Depends(get_db)]) -> AuthService:
    return AuthService(db)


ServiceDep = Annotated[AuthService, Depends(_service)]


@router.post(
    "/register",
    response_model=APIResponse[UserPublic],
    status_code=status.HTTP_201_CREATED,
)
async def register(payload: RegisterRequest, service: ServiceDep):
    user = await service.register(payload.email, payload.password, payload.full_name)
    return APIResponse(data=UserPublic.model_validate(user))


@router.post("/verify-email", response_model=APIResponse[UserPublic])
async def verify_email(payload: VerifyEmailRequest, service: ServiceDep):
    user = await service.verify_email(payload.token)
    return APIResponse(data=UserPublic.model_validate(user))


@router.post("/login", response_model=APIResponse[AuthResult])
async def login(payload: LoginRequest, request: Request, response: Response, service: ServiceDep):
    ua, ip = _client_meta(request)
    result = await service.login(payload.email, payload.password, user_agent=ua, ip=ip)
    _set_refresh_cookie(response, result.tokens.refresh_token)
    return APIResponse(data=result)


@router.post("/refresh", response_model=APIResponse[TokenPair])
async def refresh(
    request: Request, response: Response, service: ServiceDep, payload: RefreshRequest | None = None
):
    # Accept the refresh token from the body or the httpOnly cookie.
    token = (payload.refresh_token if payload else None) or request.cookies.get(_REFRESH_COOKIE)
    if not token:
        from app.core.exceptions import AuthenticationError

        raise AuthenticationError("No refresh token provided.")
    ua, ip = _client_meta(request)
    tokens = await service.refresh(token, user_agent=ua, ip=ip)
    _set_refresh_cookie(response, tokens.refresh_token)
    return APIResponse(data=tokens)


@router.post("/logout", status_code=status.HTTP_200_OK)
async def logout(request: Request, response: Response, service: ServiceDep):
    token = request.cookies.get(_REFRESH_COOKIE)
    if token:
        await service.logout(token)
    response.delete_cookie(_REFRESH_COOKIE, path=settings.API_V1_PREFIX + "/auth")
    return APIResponse(data={"detail": "Logged out."})


@router.post("/logout-all")
async def logout_all(user: CurrentUser, service: ServiceDep):
    await service.logout_all(user.id)
    return APIResponse(data={"detail": "All sessions revoked."})


@router.post("/forgot-password")
async def forgot_password(payload: ForgotPasswordRequest, service: ServiceDep):
    await service.forgot_password(payload.email)
    # Always 200 to prevent account enumeration.
    return APIResponse(data={"detail": "If the account exists, a reset link was sent."})


@router.post("/reset-password")
async def reset_password(payload: ResetPasswordRequest, service: ServiceDep):
    await service.reset_password(payload.token, payload.new_password)
    return APIResponse(data={"detail": "Password updated. Please sign in."})


@router.get("/me", response_model=APIResponse[UserPublic])
async def me(user: CurrentUser):
    return APIResponse(data=UserPublic.model_validate(user))


# ---- Google OAuth ----------------------------------------------------------- #
@router.get("/google/login")
async def google_login_url():
    state = secrets.token_urlsafe(24)
    return APIResponse(
        data={"authorization_url": google.build_authorization_url(state), "state": state}
    )


@router.post("/google/callback", response_model=APIResponse[AuthResult])
async def google_callback(
    payload: GoogleCallbackRequest,
    request: Request,
    response: Response,
    service: ServiceDep,
):
    profile = await google.exchange_code(payload.code)
    ua, ip = _client_meta(request)
    result = await service.google_login(
        provider_account_id=profile["sub"],
        email=profile["email"],
        full_name=profile.get("name", profile["email"].split("@")[0]),
        raw_profile=profile,
        user_agent=ua,
        ip=ip,
    )
    _set_refresh_cookie(response, result.tokens.refresh_token)
    return APIResponse(data=result)
