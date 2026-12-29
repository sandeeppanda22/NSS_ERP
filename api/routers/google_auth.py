"""
NSS ERP — Google sign-in router (feature/sso-signin, owner 2026-12-26, option A).

  GET    /api/v1/auth/google/config  — public: is Google sign-in on, and the Client ID
  POST   /api/v1/auth/google/login   — public: sign in with a linked Google account
  GET    /api/v1/auth/google/link    — login: my linked Google account, if any
  POST   /api/v1/auth/google/link    — login + current password: link a Google account
  DELETE /api/v1/auth/google/link    — login: unlink my Google account

Rules (option A — login only):
  - Google never creates an account. A Google sign-in works only for a Google
    account that a member has linked to an EXISTING, ACTIVE login, and only
    after that member signed in with a password once and linked it.
  - The password stays a working way to sign in.
  - Everything after identity is proven (membership bar, lockout reset, audit,
    session row, tokens) is the SAME code as the password login: complete_sign_in().

The whole router answers 404 while GOOGLE_CLIENT_ID is not set, so an install
without Google behaves as it did before.
"""

from fastapi import APIRouter, Depends, HTTPException, Request, status

from api.config import settings
from api.services import settings_service
from api.database import get_connection
from api.dependencies.auth import get_current_user, get_write_connection
from api.helpers import get_master_data_pk, log_audit, record_password_history, validate_and_hash_password
from api.rate_limit import limiter
from api.routers.auth import complete_sign_in
from api.schemas.auth import LoginResponse, MessageResponse
from api.schemas.google_auth import (
    GoogleConfigResponse,
    GoogleLinkDoneResponse,
    GoogleLinkRequest,
    GoogleLinkStatusResponse,
    GoogleRegistrationProfileRequest,
    GoogleRegistrationProfileResponse,
    GoogleSetPasswordRequest,
    GoogleSignInRequest,
)
from api.services import google_address
from api.services import google_link_service as GL
from api.services import mailer
from api.services import google_sign_in
from api.services.auth_service import is_account_locked, verify_password
from api.services.google_sign_in import GoogleTokenError
from api.services.rbac_service import UserContext

router = APIRouter(prefix="/api/v1/auth/google", tags=["auth"])

_NOT_LINKED = (
    "This Google account is not linked to an NSS ERP login. Sign in with your "
    "ID and password, then link Google from your profile."
)
_UNVERIFIED = "Google sign-in could not be verified. Please try again."


def _require_enabled() -> None:
    if not settings_service.value("GOOGLE_CLIENT_ID"):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found.")


def _verify(credential: str):
    """Check the ID token; any refusal is one clear 401 (no detail on why)."""
    try:
        return google_sign_in.verify_credential(credential)
    except GoogleTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=_UNVERIFIED)


# ── GET /config ─────────────────────────────────────────────────────────

@router.get("/config", response_model=GoogleConfigResponse)
def google_config() -> GoogleConfigResponse:
    """Public. The Client ID is not secret; the browser needs it to draw the button."""
    enabled = bool(settings_service.value("GOOGLE_CLIENT_ID"))
    return GoogleConfigResponse(
        enabled=enabled,
        client_id=settings_service.value("GOOGLE_CLIENT_ID") or None,
        registration_scopes=google_sign_in.REGISTRATION_SCOPES if enabled else None,
    )


# ── POST /registration-profile ──────────────────────────────────────────

@router.post("/registration-profile", response_model=GoogleRegistrationProfileResponse)
@limiter.limit(settings.GOOGLE_LOGIN_RATE_LIMIT)
def google_registration_profile(
    body: GoogleRegistrationProfileRequest,
    request: Request,
    conn=Depends(get_connection),
) -> GoogleRegistrationProfileResponse:
    """Public. "Continue with Google" on the register page.

    Verifies the access token with Google, reads name / email / date of birth /
    gender, and returns them to pre-fill the form (every field stays editable),
    plus a 30-minute registration ticket for POST /register. Nothing is written.
    """
    _require_enabled()
    try:
        profile = google_sign_in.fetch_registration_profile(body.access_token)
    except GoogleTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=_UNVERIFIED)

    with conn.cursor() as cur:
        problem = GL.registration_problem(cur, profile.subject)
        if problem:
            code, message = problem
            # detail.msg is what NSS.errorMessage shows; detail.code lets the page offer the next
            # step; detail.email is the caller's OWN Google email (they just proved it), for the card.
            raise HTTPException(status_code=status.HTTP_409_CONFLICT,
                                detail={"msg": message, "code": code, "email": profile.email})
        gender_pk = None
        if profile.gender_code:
            # MALE / FEMALE are seeded GENDER values (seed/01_foundation/02_master_data.sql).
            gender_pk = str(get_master_data_pk(cur, "GENDER", profile.gender_code))
        # Address + mobile: optional when registering with Google (owner 2026-12-27);
        # only what matches the app's own lists is filled in.
        address = google_address.match_address(cur, profile.address)
    phone_code, mobile = google_address.split_phone(profile.phone)

    # Why an optional detail is not filled in, in words for the member (never the value).
    notes = []
    if not mobile:
        if "mobile number" in profile.not_allowed:
            notes.append("Mobile number: you did not allow Google to share it.")
        elif not profile.phone:
            notes.append("Mobile number: there is none in your Google profile "
                         "(Google does not share the recovery number of your Google account).")
        else:
            notes.append("Mobile number: the number in your Google profile is not a valid mobile number.")
    if not profile.address:
        if "address" in profile.not_allowed:
            notes.append("Address: you did not allow Google to share it.")
        else:
            notes.append("Address: there is none in your Google profile.")

    return GoogleRegistrationProfileResponse(
        first_name=profile.first_name,
        last_name=profile.last_name,
        email=profile.email,
        date_of_birth=profile.date_of_birth,
        gender_master_data_pk=gender_pk,
        country_phone_code=phone_code,
        mobile_number=mobile,
        **address,
        google_ticket=google_sign_in.make_registration_ticket(profile.subject, profile.email),
        # Only what the next page cannot do without (address and mobile are optional here).
        missing=[label for label, value in (
            ("first name", profile.first_name),
            ("last name", profile.last_name),
            ("date of birth", profile.date_of_birth),
            ("gender", gender_pk),
        ) if not value],
        not_shared=notes,
    )


# ── POST /login ─────────────────────────────────────────────────────────

@router.post("/login", response_model=LoginResponse)
@limiter.limit(settings.GOOGLE_LOGIN_RATE_LIMIT)
def google_login(
    body: GoogleSignInRequest,
    request: Request,
    conn=Depends(get_write_connection),
) -> LoginResponse:
    """Sign in with a Google account that is linked to an existing login."""
    _require_enabled()
    identity = _verify(body.credential)

    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT ugl.user_google_link_pk,
                   ugl.user_account_pk,
                   ua.person_pk,
                   ua.account_status,
                   ua.failed_login_attempts,
                   ua.locked_until,
                   ua.force_password_change,
                   ua.password_expires_at
            FROM nss.user_google_link ugl
            JOIN nss.user_account ua
              ON ua.user_account_pk = ugl.user_account_pk
            WHERE ugl.google_subject = %s
              AND ugl.is_active = TRUE
              AND ua.is_active = TRUE
            """,
            (identity.subject,),
        )
        row = cur.fetchone()

    if row is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=_NOT_LINKED)

    (link_pk, user_account_pk, person_pk, account_status,
     failed_attempts, locked_until, force_pw_change, password_expires_at) = row

    # The same status and lockout rules as the password login (api/routers/auth.py::login).
    if account_status == "PENDING_APPROVAL":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your registration is pending approval by a Sakha administrator. Please wait for approval before logging in.",
        )
    if account_status != "ACTIVE":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=_NOT_LINKED)
    if is_account_locked(failed_attempts, locked_until):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Account is temporarily locked. Please try again later.",
        )

    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT ss.sangha_sevi_id
            FROM nss.sangha_sevi ss
            WHERE ss.person_pk = %s
              AND ss.is_active = TRUE
            """,
            (str(person_pk),),
        )
        sevi_row = cur.fetchone()
    if sevi_row is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="No Sangha Sevi membership found. Only registered Sangha Sevis can login.",
        )

    with conn.cursor() as cur:
        cur.execute(
            "UPDATE nss.user_google_link SET last_used_at = NOW() WHERE user_google_link_pk = %s",
            (str(link_pk),),
        )

    return complete_sign_in(
        conn, request,
        user_account_pk=user_account_pk,
        person_pk=person_pk,
        sangha_sevi_id=sevi_row[0],
        password_expires_at=password_expires_at,
        force_pw_change=force_pw_change,
    )


# ── GET /link ───────────────────────────────────────────────────────────

@router.get("/link", response_model=GoogleLinkStatusResponse)
def my_google_link(
    user: UserContext = Depends(get_current_user),
    conn=Depends(get_connection),
) -> GoogleLinkStatusResponse:
    """The caller's own Google link (never anyone else's)."""
    enabled = bool(settings_service.value("GOOGLE_CLIENT_ID"))
    with conn.cursor() as cur:
        password_set = not GL.has_no_password_of_own(cur, user.user_account_pk)
        cur.execute(
            """
            SELECT google_email, linked_at, last_used_at
            FROM nss.user_google_link
            WHERE user_account_pk = %s
              AND is_active = TRUE
            """,
            (str(user.user_account_pk),),
        )
        row = cur.fetchone()
    if row is None:
        return GoogleLinkStatusResponse(enabled=enabled, linked=False, password_set=password_set)
    return GoogleLinkStatusResponse(
        enabled=enabled, linked=True, password_set=password_set,
        google_email=row[0], linked_at=row[1], last_used_at=row[2],
    )


# ── POST /set-password ──────────────────────────────────────────────────

@router.post("/set-password", response_model=MessageResponse)
def set_own_password(
    body: GoogleSetPasswordRequest,
    user: UserContext = Depends(get_current_user),
    conn=Depends(get_write_connection),
) -> MessageResponse:
    """A member who registered with Google sets their FIRST password (owner 2026-12-27).

    Only for a login that has no password of its own yet (they never knew the random
    one); everyone else changes their password with the current one
    (POST /auth/change-password).
    """
    with conn.cursor() as cur:
        if not GL.has_no_password_of_own(cur, user.user_account_pk):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This login already has a password. Use Change Password instead.",
            )
    new_hash, new_expiry = validate_and_hash_password(body.new_password)
    with conn.cursor() as cur:
        cur.execute(
            """
            UPDATE nss.user_account
            SET password_hash = %s,
                password_changed_at = NOW(),
                password_expires_at = %s,
                force_password_change = FALSE,
                updated_at = NOW()
            WHERE user_account_pk = %s
            """,
            (new_hash, new_expiry, str(user.user_account_pk)),
        )
        record_password_history(cur, str(user.user_account_pk), new_hash, "USER_CHANGE", actor_pk=user.actor_pk)
        log_audit(cur, action="PASSWORD_CHANGE", table_name="user_account", record_pk=str(user.user_account_pk),
                  actor_pk=user.actor_pk, actor_user_account_pk=str(user.user_account_pk),
                  module="auth", summary="Member who registered with Google set a password")
        # "Your password has been changed" (owner 2026-12-28) - best effort.
        mailer.notify_password_changed(cur, user.person_pk, "FIRST_PASSWORD")
    return MessageResponse(
        message="Password set. You can now sign in with your ID and password as well as with Google."
    )


# ── POST /link ──────────────────────────────────────────────────────────

@router.post("/link", response_model=GoogleLinkDoneResponse, status_code=status.HTTP_201_CREATED)
def link_google(
    body: GoogleLinkRequest,
    user: UserContext = Depends(get_current_user),
    conn=Depends(get_write_connection),
) -> GoogleLinkDoneResponse:
    """Link a Google account to MY login. Needs my current password."""
    _require_enabled()
    if bool(body.credential) == bool(body.access_token):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                            detail="Send either a Google credential or a Google access token.")
    # 422, not 401: a 401 on a logged-in call reads as "session expired" to the page.
    try:
        if body.access_token:
            identity = google_sign_in.verify_access_token(body.access_token)
        else:
            identity = google_sign_in.verify_credential(body.credential)
    except GoogleTokenError:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=_UNVERIFIED)

    with conn.cursor() as cur:
        cur.execute(
            "SELECT password_hash FROM nss.user_account WHERE user_account_pk = %s AND is_active = TRUE",
            (str(user.user_account_pk),),
        )
        ua_row = cur.fetchone()
    if ua_row is None or not verify_password(ua_row[0], body.password):
        # 403, not 401: a 401 on an authenticated call would look like an expired session.
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Your password is not correct.")

    with conn.cursor() as cur:
        problem = GL.link_problem(cur, user.user_account_pk, identity.subject)
        if problem:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=problem)
        GL.create_link(
            cur, user_account_pk=user.user_account_pk, subject=identity.subject,
            email=identity.email, actor_sangha_sevi_pk=user.sangha_sevi_pk,
        )

    return GoogleLinkDoneResponse(
        linked=True,
        google_email=identity.email,
        message="Google account linked. You can now sign in with Google.",
    )


# ── DELETE /link ────────────────────────────────────────────────────────

@router.delete("/link", response_model=GoogleLinkStatusResponse)
def unlink_google(
    user: UserContext = Depends(get_current_user),
    conn=Depends(get_write_connection),
) -> GoogleLinkStatusResponse:
    """Unlink my Google account. Soft delete: the row stays for the history."""
    enabled = bool(settings_service.value("GOOGLE_CLIENT_ID"))
    actor = str(user.sangha_sevi_pk) if user.sangha_sevi_pk else None
    with conn.cursor() as cur:
        # Registered with Google and no password set yet: unlinking would lock them out.
        if GL.has_no_password_of_own(cur, user.user_account_pk):
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=GL.SET_A_PASSWORD_FIRST)
        cur.execute(
            """
            UPDATE nss.user_google_link
            SET is_active = FALSE,
                deleted_at = NOW(),
                deleted_by_sangha_sevi_pk = %s,
                updated_at = NOW(),
                updated_by_sangha_sevi_pk = %s
            WHERE user_account_pk = %s
              AND is_active = TRUE
            RETURNING user_google_link_pk
            """,
            (actor, actor, str(user.user_account_pk)),
        )
        row = cur.fetchone()
        if row is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No Google account is linked.")
        log_audit(cur, action="GOOGLE_UNLINK", table_name="user_google_link", record_pk=str(row[0]),
                  actor_user_account_pk=str(user.user_account_pk), module="auth",
                  summary="Google account unlinked from this login")
    return GoogleLinkStatusResponse(enabled=enabled, linked=False, password_set=True)
