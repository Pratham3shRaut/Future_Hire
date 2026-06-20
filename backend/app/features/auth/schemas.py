"""Auth request/response schemas (Pydantic V2)."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field
from pydantic.alias_generators import to_camel

from app.models.enums import OnboardingStatus, UserRole, UserStatus

# Responses serialize as camelCase (FastAPI serializes by alias) so the frontend
# reads `accessToken` / `fullName` etc. `populate_by_name` keeps internal
# construction by field name working.
_camel = ConfigDict(alias_generator=to_camel, populate_by_name=True)


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=2, max_length=160)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class RefreshRequest(BaseModel):
    refresh_token: str


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str = Field(min_length=8, max_length=128)


class VerifyEmailRequest(BaseModel):
    token: str


class GoogleCallbackRequest(BaseModel):
    code: str
    state: str | None = None


class TokenPair(BaseModel):
    model_config = _camel

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int  # access-token lifetime in seconds


class UserPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True, alias_generator=to_camel, populate_by_name=True)

    id: uuid.UUID
    email: EmailStr
    full_name: str
    role: UserRole
    status: UserStatus
    is_email_verified: bool
    onboarding_status: OnboardingStatus
    created_at: datetime


class AuthResult(BaseModel):
    model_config = _camel

    user: UserPublic
    tokens: TokenPair
