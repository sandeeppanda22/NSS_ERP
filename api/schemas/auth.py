"""
NSS ERP — Authentication Pydantic schemas.

Request/response models for auth endpoints (Tier 5).
"""

from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


# ── Request schemas ──────────────────────────────────────────────────────

class LoginRequest(BaseModel):
    """POST /api/v1/auth/login"""
    login_id: str = Field(
        ...,
        min_length=1,
        max_length=20,
        description=(
            "Sangha Sevi ID (e.g., SS1) or Person ID (e.g., P1). "
            "Case-insensitive."
        ),
        examples=["SS1", "P1"],
    )
    password: str = Field(
        ...,
        min_length=1,
        max_length=128,
        description="Plaintext password",
    )


class RefreshRequest(BaseModel):
    """POST /api/v1/auth/refresh"""
    refresh_token: str = Field(
        ...,
        description="Valid refresh token from a previous login",
    )


class ChangePasswordRequest(BaseModel):
    """POST /api/v1/auth/change-password"""
    current_password: str = Field(
        ...,
        min_length=1,
        max_length=128,
        description="Current password for verification",
    )
    new_password: str = Field(
        ...,
        min_length=8,
        max_length=128,
        description="New password (8–128 chars, 1 uppercase, 1 digit)",
    )


class ForgotPasswordRequest(BaseModel):
    """POST /api/v1/auth/forgot-password"""
    login_id: str = Field(
        ...,
        min_length=1,
        max_length=20,
        description=(
            "Sangha Sevi ID (e.g., SS1) or Person ID (e.g., P1). "
            "Case-insensitive."
        ),
        examples=["SS1", "P1"],
    )


class ResetPasswordRequest(BaseModel):
    """POST /api/v1/auth/reset-password"""
    login_id: str = Field(
        ...,
        min_length=1,
        max_length=20,
        description="Same login ID used in the forgot-password request.",
    )
    otp: str = Field(
        ...,
        min_length=6,
        max_length=6,
        pattern=r"^\d{6}$",
        description="6-digit OTP received for password reset.",
    )
    new_password: str = Field(
        ...,
        min_length=8,
        max_length=128,
        description="New password (8–128 chars, 1 uppercase, 1 digit)",
    )


# ── Response schemas ─────────────────────────────────────────────────────

class LoginResponse(BaseModel):
    """Successful login response."""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int = Field(
        description="Access token lifetime in seconds"
    )
    force_password_change: bool = Field(
        default=False,
        description="True if the user must change password before proceeding",
    )
    temporary_password: bool = Field(
        default=False,
        description="True when the password to replace is a temporary one an administrator EMAILED "
                    "(owner 2026-12-28): the page asks for it by that name.",
    )
    password_expiry_warning: bool = Field(
        default=False,
        description="True if password expires within 30 days",
    )
    needs_policy_acceptance: bool = Field(
        default=False,
        description="True when the person has not yet accepted the current Terms of Service and Privacy Policy "
                    "(owner 2026-12-29): the page asks first (POST /auth/accept-policies).",
    )
    policy_version: str | None = Field(
        default=None,
        description="The current policy version (dd-mm-yyyy), shown with the request to accept.",
    )


class AcceptPoliciesResponse(BaseModel):
    """POST /api/v1/auth/accept-policies — the version that was accepted."""
    policy_version: str
    accepted: bool = True


class RefreshResponse(BaseModel):
    """Successful token refresh response."""
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class ScopeResponse(BaseModel):
    """A single role-scope assignment."""
    role_code: str
    role_name: str | None = None
    scope_level: str
    organization_pk: UUID | None = None
    organization_name: str | None = None
    organization_type_code: str | None = None
    by_seat: bool = False          # owner 20-12-2026: TRUE when the role comes from a governance seat (§63), not from an assignment


class SeatResponse(BaseModel):
    """A governance seat the user holds today (substantive or acting) - the top bar shows the highest one (owner 19-12-2026)."""
    body_type_code: str
    body_type_name: str | None = None
    body_name: str | None = None
    organization_pk: UUID | None = None          # None = an NSS-wide body (Kendra GB, Advisory Board, central Mahila Parichalana Mandali)
    organization_name: str | None = None
    position_code: str
    position_name: str | None = None
    position_order: int = 99                     # position_master.display_order: President 1 ... Member 10
    is_acting: bool = False


class MeResponse(BaseModel):
    """GET /api/v1/auth/me — current user profile."""
    user_account_pk: UUID
    person_pk: UUID
    sangha_sevi_pk: UUID | None = None
    sangha_sevi_id: str
    person_name: str | None = None
    local_sakha_erp_id: str | None = None
    sakha_name: str | None = None
    account_status: str
    force_password_change: bool
    needs_policy_acceptance: bool = False      # owner 2026-12-29: the current Terms / Privacy Policy not accepted yet
    policy_version: str | None = None
    password_expires_at: datetime | None = None
    last_login_at: datetime | None = None
    permissions: list[str]
    scopes: list[ScopeResponse]
    seats: list[SeatResponse] = []
    admin_scope_org_pks: list[UUID] | None = None
    # ^ actor_scope_org_pks() result (ADMIN-BR-076/077): the actor's full
    #   recursive subtree of organization_pks they may act within. None
    #   means global reach (NSS_ERP_ADMIN / an NSS-WIDE scope) — not an
    #   empty list, which instead means "scoped but reaches nothing".
    #   Frontend-only consumer today: admin.js's govAssignableBodies
    #   filter for the Governance Assignments tab's body picker.


class MessageResponse(BaseModel):
    """Generic success message."""
    message: str


class UpdateProfileRequest(BaseModel):
    """PATCH /api/v1/auth/profile — update own profile.

    All fields optional; only non-None fields are applied (PATCH semantics).
    Name, demographics, emergency contact and remarks are now self-editable
    (SOL-PERSON — full personal-info edit, 2026-10-03). Aadhaar and photo are
    deliberately excluded — they are sensitive / have dedicated flows.

    Clearing semantics: free-text fields clear to NULL when sent as "" (empty
    after strip); first_name may not be blanked (NOT NULL). Master-data FKs
    cannot be cleared via this endpoint (omit = leave unchanged).
    """
    # Contact (pre-existing)
    mobile_number: str | None = Field(None, max_length=20)
    country_phone_code: str | None = Field(None, max_length=10)
    email: str | None = Field(None, max_length=255)
    date_of_birth: str | None = Field(None)

    @field_validator("date_of_birth")
    @classmethod
    def _date_of_birth_is_iso(cls, v: str | None) -> str | None:
        """A malformed date is a 422 here, not a 500 from the DB driver later."""
        if v is not None and v.strip():
            try:
                date.fromisoformat(v.strip())
            except ValueError:
                raise ValueError("date_of_birth must be a valid date in YYYY-MM-DD form.")
        return v

    # Name
    first_name: str | None = Field(None, max_length=100)
    middle_name: str | None = Field(None, max_length=100)
    last_name: str | None = Field(None, max_length=100)
    # Demographics (master_data FKs)
    gender_master_data_pk: UUID | None = Field(None)
    marital_status_master_data_pk: UUID | None = Field(None)
    blood_group_master_data_pk: UUID | None = Field(None)
    # Emergency contact
    emergency_contact_name: str | None = Field(None, max_length=150)
    emergency_contact_phone: str | None = Field(None, max_length=20)
    emergency_relationship_master_data_pk: UUID | None = Field(None)
    # Misc
    remarks: str | None = Field(None)


class ForgotPasswordResponse(BaseModel):
    """POST /api/v1/auth/forgot-password — response."""
    message: str
    masked_contact: str | None = Field(
        None,
        description="Masked email the reset code was sent to.",
    )
    sent_by_email: bool = Field(False, description="True when the code was emailed (owner 2026-12-27).")
    no_email: bool = Field(
        False, description="True when the person has no email on record: they are told to contact their Sakha administrator.",
    )
    otp_debug: str | None = Field(
        None,
        description=(
            "OTP in plaintext — DEVELOPMENT ONLY. "
            "Will be removed when email/SMS service is integrated."
        ),
    )


# ── Sessions (Tier 5 A4 — stateful session table) ────────────────────────

class SessionResponse(BaseModel):
    """A single active login session (nss.user_session row)."""
    user_session_pk: UUID
    device_label: str | None = None
    ip_address: str | None = None
    issued_at: datetime
    last_seen_at: datetime
    is_current: bool = Field(
        description="True if this is the session backing the request's own access token"
    )


class SessionListResponse(BaseModel):
    """GET /api/v1/auth/sessions — current user's active sessions."""
    sessions: list[SessionResponse]
