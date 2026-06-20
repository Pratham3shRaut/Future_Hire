"""Minimal Google OAuth2 client (authorization-code flow).

Kept dependency-light (httpx only) so it is easy to test/mock. Exchanges the
auth code for tokens and fetches the user's profile.
"""

from __future__ import annotations

import httpx

from app.core.config import settings
from app.core.exceptions import ExternalServiceError

_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
_TOKEN_URL = "https://oauth2.googleapis.com/token"
_USERINFO_URL = "https://www.googleapis.com/oauth2/v3/userinfo"
_SCOPE = "openid email profile"


def build_authorization_url(state: str) -> str:
    params = {
        "client_id": settings.GOOGLE_CLIENT_ID,
        "redirect_uri": settings.GOOGLE_REDIRECT_URI,
        "response_type": "code",
        "scope": _SCOPE,
        "access_type": "offline",
        "prompt": "consent",
        "state": state,
    }
    query = "&".join(f"{k}={httpx.QueryParams({k: v})[k]}" for k, v in params.items())
    return f"{_AUTH_URL}?{query}"


async def exchange_code(code: str) -> dict:
    """Exchange an authorization code for the Google profile (sub/email/name)."""
    async with httpx.AsyncClient(timeout=10) as client:
        try:
            token_resp = await client.post(
                _TOKEN_URL,
                data={
                    "code": code,
                    "client_id": settings.GOOGLE_CLIENT_ID,
                    "client_secret": settings.GOOGLE_CLIENT_SECRET,
                    "redirect_uri": settings.GOOGLE_REDIRECT_URI,
                    "grant_type": "authorization_code",
                },
            )
            token_resp.raise_for_status()
            access_token = token_resp.json()["access_token"]

            profile_resp = await client.get(
                _USERINFO_URL, headers={"Authorization": f"Bearer {access_token}"}
            )
            profile_resp.raise_for_status()
            return profile_resp.json()
        except httpx.HTTPError as exc:
            raise ExternalServiceError("Google authentication failed.") from exc
