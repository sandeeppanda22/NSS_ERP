"""
NSS ERP — temporary passwords an administrator emails (owner 2026-12-28).

ONE place decides how an administrator gives someone a password, for every flow that
used to make the administrator type one: Create Person & Account, Create Sangha Sevi
(with a login), Create Account for an existing Sangha Sevi, Reset Password, Reactivate
(the last three go through POST /admin/users, POST /admin/sangha-sevi and
POST /admin/users/{pk}/reset-password).

Two ways, chosen per request (password_delivery):

  EMAIL  - the server makes a random temporary password and emails it (api/services/mailer.py);
           the administrator never sees it. It works for TEMP_PASSWORD_VALID_DAYS (7) and the
           member must set their own at first sign-in (force_password_change). Needs mail to be
           set up and an email on the person's record, else 422 BEFORE anything is written.
  TYPED  - the administrator types one (as before), checked against the password policy.

The flow: plan_password() runs first (422s before any write) -> the endpoint writes the
account with plan.password_hash / plan.password_expires_at / plan.force_password_change ->
deliver() emails it, in the SAME transaction: a failed send raises 503 and everything is
rolled back, so no account is left with a password nobody received.
"""

from __future__ import annotations

import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status

from api.config import settings
from api.services import settings_service
from api.helpers import log_audit, validate_and_hash_password
from api.services import mailer
from api.services.auth_service import hash_password

DELIVERY_EMAIL = "EMAIL"
DELIVERY_TYPED = "TYPED"
DELIVERIES = (DELIVERY_EMAIL, DELIVERY_TYPED)

# Letters and digits without the look-alikes (0/O, 1/l/I): the member may have to type it from a phone.
_UPPER = "ABCDEFGHJKLMNPQRSTUVWXYZ"
_LOWER = "abcdefghijkmnpqrstuvwxyz"
_DIGITS = "23456789"
TEMP_PASSWORD_LENGTH = 10

NO_MAIL = "Email is not set up on this server, so a temporary password cannot be emailed. Type a password instead."
NO_EMAIL_ON_RECORD = (
    "This person has no email address on record, so a temporary password cannot be emailed. "
    "Type a password instead."
)
SEND_FAILED = "We could not send the email just now. Please try again in a few minutes, or type a password instead."
TEMP_EXPIRED = (
    "Your temporary password has expired. Please ask your Sakha administrator to send you a new one."
)
CHANGE_REQUIRED_CODE = "PASSWORD_CHANGE_REQUIRED"
CHANGE_REQUIRED_MESSAGE = "You must set a new password before you can continue."
# What a member who must change their password MAY still call (everything else is refused with
# CHANGE_REQUIRED_CODE): the change itself, signing out, and agreeing to the Terms / Privacy Policy
# (owner 2026-12-29: the sign-in page asks for that first, then for the new password).
CHANGE_ALLOWED_PATHS = ("/api/v1/auth/change-password", "/api/v1/auth/logout", "/api/v1/auth/accept-policies")


def password_has_lapsed(force_password_change: bool, password_expires_at, now: datetime | None = None) -> bool:
    """True for a password the member was told to replace (force_password_change) and did not,
    before its date: an emailed temporary password after its 7 days (owner 2026-12-28).

    A password the member chose themselves is never refused for its age here - that has always
    been a warning only (PASSWORD_EXPIRY_WARNING_DAYS).
    """
    if not force_password_change or password_expires_at is None:
        return False
    return password_expires_at < (now or datetime.now(timezone.utc))


def change_required_for(path: str, force_password_change: bool) -> bool:
    """True when this request must be refused because the member still has to change their password."""
    return bool(force_password_change) and path.rstrip("/") not in CHANGE_ALLOWED_PATHS


def temporary_password_pending(cur, user_account_pk, force_password_change: bool) -> bool:
    """True when the account's current password is an EMAILED temporary one the member has not replaced.

    Read from what is already recorded, no new column: deliver() writes a TEMP_PASSWORD_SENT audit event
    in the same transaction as the password_history row (same NOW()), so the temporary password is the
    current one when no password_history row is newer than that event. Lets the login page ask for
    "the temporary password from your email" by that name (owner 2026-12-28).
    """
    if not force_password_change:
        return False
    cur.execute(
        """
        SELECT EXISTS (
            SELECT 1 FROM nss.system_event_log e
            WHERE e.table_name = 'user_account' AND e.record_pk = %s AND e.action = 'TEMP_PASSWORD_SENT'
              AND e.event_at >= COALESCE(
                  (SELECT MAX(ph.created_at) FROM nss.password_history ph WHERE ph.user_account_pk = %s),
                  '-infinity'::timestamptz)
        )
        """,
        (str(user_account_pk), str(user_account_pk)),
    )
    return bool(cur.fetchone()[0])


@dataclass(frozen=True)
class PasswordPlan:
    delivery: str
    password_hash: str
    password_expires_at: datetime
    force_password_change: bool
    plain: str | None          # the temporary password (EMAIL only); never stored, never returned


def make_temporary_password() -> str:
    """A random temporary password that always passes the password policy
    (at least one capital letter and one digit) and is easy to read from a phone."""
    chars = [secrets.choice(_UPPER), secrets.choice(_LOWER), secrets.choice(_DIGITS)]
    pool = _UPPER + _LOWER + _DIGITS
    chars += [secrets.choice(pool) for _ in range(TEMP_PASSWORD_LENGTH - len(chars))]
    secrets.SystemRandom().shuffle(chars)
    return "".join(chars)


def temporary_expiry(now: datetime | None = None) -> datetime:
    return (now or datetime.now(timezone.utc)) + timedelta(days=settings_service.value("TEMP_PASSWORD_VALID_DAYS"))


def plan_password(cur, *, person_pk, delivery: str | None, typed_password: str | None,
                  force_password_change: bool = True) -> PasswordPlan:
    """Decide the password for an account being created / reset. Raises 422 before anything is written."""
    delivery = (delivery or DELIVERY_TYPED).upper()
    if delivery not in DELIVERIES:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                            detail="password_delivery must be EMAIL or TYPED.")

    if delivery == DELIVERY_TYPED:
        if not typed_password:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                                detail="A password is required.")
        password_hash, expires_at = validate_and_hash_password(typed_password)
        return PasswordPlan(DELIVERY_TYPED, password_hash, expires_at, force_password_change, None)

    # EMAIL
    if typed_password:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                            detail="Do not type a password when it is to be emailed.")
    if not mailer.mail_enabled():
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=NO_MAIL)
    email, _first, _gender = mailer.recipient(cur, person_pk)
    if not email:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=NO_EMAIL_ON_RECORD)
    plain = make_temporary_password()
    # A temporary password always has to be replaced at first sign-in, whatever the form said.
    return PasswordPlan(DELIVERY_EMAIL, hash_password(plain), temporary_expiry(), True, plain)


def delivery_options(cur, person_pk) -> dict:
    """What the admin screens need to offer "Email a temporary password" (owner 2026-12-28).

    {mail_enabled, email_available, masked_email, reason}: reason says in words why EMAIL is
    not offered (None when it is). Only a masked address is ever returned.
    """
    mail_on = mailer.mail_enabled()
    email, _first, _gender = mailer.recipient(cur, person_pk) if person_pk else (None, None, None)
    reason = None
    if not mail_on:
        reason = NO_MAIL
    elif not email:
        reason = NO_EMAIL_ON_RECORD
    return {
        "mail_enabled": mail_on,
        "email_available": mail_on and bool(email),
        "masked_email": mailer.mask_email(email) if email else None,
        "reason": reason,
        "valid_days": settings_service.value("TEMP_PASSWORD_VALID_DAYS"),
    }


def login_url(base_url: str) -> str:
    """The sign-in address for the email: PUBLIC_BASE_URL if set, else the address the administrator used."""
    return f"{(settings_service.value("PUBLIC_BASE_URL") or str(base_url).rstrip('/'))}/login"


def _login_id(cur, person_pk) -> str:
    """The ID the member signs in with: their Sangha Sevi ID, else their Person ID."""
    cur.execute(
        """
        SELECT COALESCE(
                   (SELECT ss.sangha_sevi_id FROM nss.sangha_sevi ss
                     WHERE ss.person_pk = p.person_pk AND ss.is_active = TRUE),
                   p.person_id)
        FROM nss.person p WHERE p.person_pk = %s
        """,
        (str(person_pk),),
    )
    row = cur.fetchone()
    return row[0] if row else ""


def deliver(cur, plan: PasswordPlan, *, person_pk, user_account_pk, base_url: str,
            actor_user_account_pk=None, actor_pk=None) -> str | None:
    """Email the temporary password (EMAIL only). Returns the masked address it went to, else None.

    Call AFTER the account is written and in the same transaction: a failed send raises 503,
    the transaction rolls back, and no account is left with a password nobody received.
    """
    if plan.delivery != DELIVERY_EMAIL:
        return None
    email, first_name, gender_code = mailer.recipient(cur, person_pk)
    if not email:                                   # cannot happen after plan_password(); belt and braces
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=NO_EMAIL_ON_RECORD)
    subject, text, html = mailer.temporary_password_email(
        first_name, gender_code, _login_id(cur, person_pk), plan.plain,
        settings_service.value("TEMP_PASSWORD_VALID_DAYS"), login_url(base_url),
    )
    try:
        mailer.send_email(email, subject, text, html)
    except mailer.MailError:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=SEND_FAILED)
    log_audit(cur, action="TEMP_PASSWORD_SENT", table_name="user_account", record_pk=str(user_account_pk),
              actor_pk=actor_pk, actor_user_account_pk=str(actor_user_account_pk) if actor_user_account_pk else None,
              module="admin", summary="Temporary password emailed to the member")
    return mailer.mask_email(email)
