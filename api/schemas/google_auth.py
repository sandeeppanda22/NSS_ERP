"""NSS ERP — Google sign-in request/response schemas (feature/sso-signin)."""

from datetime import date, datetime

from pydantic import BaseModel, Field


class GoogleConfigResponse(BaseModel):
    """GET /api/v1/auth/google/config — public: tells the pages whether to show Google."""
    enabled: bool
    client_id: str | None = None
    registration_scopes: str | None = None


class GoogleRegistrationProfileRequest(BaseModel):
    """POST /api/v1/auth/google/registration-profile — the access token from Google's consent popup."""
    access_token: str = Field(..., min_length=10, max_length=4096)


class GoogleRegistrationProfileResponse(BaseModel):
    """What Google could tell us, to pre-fill the register form. Any field may be missing."""
    first_name: str | None = None
    last_name: str | None = None
    email: str | None = None
    date_of_birth: date | None = None
    gender_master_data_pk: str | None = None
    google_ticket: str
    missing: list[str] = Field(default_factory=list,
                               description="Fields Google did not give, for the page to ask the member to fill in.")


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
