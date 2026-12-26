"""NSS ERP — Google sign-in request/response schemas (feature/sso-signin)."""

from datetime import datetime

from pydantic import BaseModel, Field


class GoogleConfigResponse(BaseModel):
    """GET /api/v1/auth/google/config — public: tells the login page whether to show the button."""
    enabled: bool
    client_id: str | None = None


class GoogleSignInRequest(BaseModel):
    """POST /api/v1/auth/google/login — the ID token from Google's button."""
    credential: str = Field(..., min_length=20, max_length=8192)


class GoogleLinkRequest(BaseModel):
    """POST /api/v1/auth/google/link — a logged-in member links a Google account.

    The current password is required again, so a stolen session alone cannot
    attach a new Google account to the login.
    """
    credential: str = Field(..., min_length=20, max_length=8192)
    password: str = Field(..., min_length=1, max_length=128)


class GoogleLinkStatusResponse(BaseModel):
    """GET /api/v1/auth/google/link — the caller's own link, if any."""
    enabled: bool
    linked: bool
    google_email: str | None = None
    linked_at: datetime | None = None
    last_used_at: datetime | None = None


class GoogleLinkDoneResponse(BaseModel):
    """POST /api/v1/auth/google/link — the link that was just made."""
    linked: bool = True
    google_email: str | None = None
    message: str
