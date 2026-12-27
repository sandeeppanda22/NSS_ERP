"""
NSS ERP — Google account links: the ONE place a user_google_link row is made
(feature/sso-signin).

Used by:
  - POST /api/v1/auth/google/link   (a member links Google from the Personal tab)
  - claim approval                  (a member who registered with Google; owner
                                     2026-12-26 "link automatically", made at
                                     APPROVAL, never before)
and the registration-time checks of POST /api/v1/register.
"""

from __future__ import annotations

import secrets

from api.helpers import log_audit

ACCOUNT_ALREADY_LINKED = "This login already has a Google account linked. Unlink it first."
GOOGLE_ALREADY_LINKED = "This Google account is already linked to another NSS ERP login."
GOOGLE_ALREADY_REGISTERING = (
    "This Google account was already used for a registration that is waiting for approval. "
    "You will be able to sign in with Google once your Sakha administrator approves it."
)
GOOGLE_HAS_A_LOGIN = (
    "You are already registered: this Google account signs in to an NSS ERP login. "
    "Sign in with Google instead of registering again."
)
SET_A_PASSWORD_FIRST = (
    "Set a password first, so you can still sign in after Google is unlinked."
)


# ── Registering with Google and no password (owner 2026-12-27) ────────────

def unusable_password() -> str:
    """A long random password nobody is told: user_account.password_hash is NOT NULL,
    but a member who registered with Google signs in with Google only, until they
    set a password of their own (set_own_password)."""
    return secrets.token_urlsafe(48) + "Aa1"


def has_no_password_of_own(cur, user_account_pk) -> bool:
    """True for a login made by registering with Google that has had no password set since.

    The ONE definition: the claim was made with Google (registration_google_identity)
    and password_history holds nothing after the INITIAL (random) password - a password
    the member set, an admin reset or a self-service reset all add a row.
    """
    cur.execute(
        """
        SELECT
            EXISTS (
                SELECT 1
                FROM nss.registration_google_identity rgi
                JOIN nss.registration_claim rc ON rc.registration_claim_pk = rgi.registration_claim_pk
                WHERE rc.user_account_pk = %s AND rgi.is_active = TRUE
            )
            AND NOT EXISTS (
                SELECT 1 FROM nss.password_history ph
                WHERE ph.user_account_pk = %s AND ph.changed_reason <> 'INITIAL'
            )
        """,
        (str(user_account_pk), str(user_account_pk)),
    )
    return bool(cur.fetchone()[0])


def subject_is_linked(cur, subject: str) -> bool:
    cur.execute(
        "SELECT 1 FROM nss.user_google_link WHERE google_subject = %s AND is_active = TRUE",
        (subject,),
    )
    return cur.fetchone() is not None


def account_is_linked(cur, user_account_pk) -> bool:
    cur.execute(
        "SELECT 1 FROM nss.user_google_link WHERE user_account_pk = %s AND is_active = TRUE",
        (str(user_account_pk),),
    )
    return cur.fetchone() is not None


def subject_is_pending(cur, subject: str) -> bool:
    cur.execute(
        """
        SELECT 1 FROM nss.registration_google_identity
        WHERE google_subject = %s AND outcome = 'PENDING' AND is_active = TRUE
        """,
        (subject,),
    )
    return cur.fetchone() is not None


def link_problem(cur, user_account_pk, subject: str) -> str | None:
    """Why this Google account cannot be linked to this login now, or None."""
    if account_is_linked(cur, user_account_pk):
        return ACCOUNT_ALREADY_LINKED
    if subject_is_linked(cur, subject):
        return GOOGLE_ALREADY_LINKED
    return None


def registration_problem(cur, subject: str) -> tuple[str, str] | None:
    """Why this Google account cannot be used for a NEW registration, or None.

    Returns (code, message): ALREADY_MEMBER (it already signs in to a login - the page
    offers "Sign in with Google") or ALREADY_REGISTERING (a registration with it waits).
    """
    if subject_is_linked(cur, subject):
        return "ALREADY_MEMBER", GOOGLE_HAS_A_LOGIN
    if subject_is_pending(cur, subject):
        return "ALREADY_REGISTERING", GOOGLE_ALREADY_REGISTERING
    return None


def create_link(cur, *, user_account_pk, subject: str, email: str | None,
                actor_sangha_sevi_pk=None, actor_user_account_pk=None,
                summary: str = "Google account linked to this login"):
    """Insert the link row and its audit event. Callers check link_problem() first."""
    cur.execute(
        """
        INSERT INTO nss.user_google_link (
            user_account_pk, google_subject, google_email,
            created_by_sangha_sevi_pk
        ) VALUES (%s, %s, %s, %s)
        RETURNING user_google_link_pk
        """,
        (
            str(user_account_pk), subject, email,
            str(actor_sangha_sevi_pk) if actor_sangha_sevi_pk else None,
        ),
    )
    link_pk = cur.fetchone()[0]
    log_audit(cur, action="GOOGLE_LINK", table_name="user_google_link", record_pk=str(link_pk),
              actor_user_account_pk=str(actor_user_account_pk or user_account_pk), module="auth",
              summary=summary)
    return link_pk


def record_registration_identity(cur, *, registration_claim_pk, subject: str, email: str | None) -> None:
    """Remember the Google account a registrant used, against their claim (PENDING)."""
    cur.execute(
        """
        INSERT INTO nss.registration_google_identity (
            registration_claim_pk, google_subject, google_email
        ) VALUES (%s, %s, %s)
        """,
        (str(registration_claim_pk), subject, email),
    )


def link_on_approval(cur, *, registration_claim_pk, user_account_pk,
                     actor_sangha_sevi_pk=None, actor_user_account_pk=None) -> str | None:
    """At claim approval: turn the claim's PENDING Google identity into a login link.

    Returns "LINKED", "SKIPPED" (that Google account or this login was linked
    meanwhile - approval goes ahead, the member can link later from the Personal
    tab), or None when the claim was not made with Google.
    """
    cur.execute(
        """
        SELECT registration_google_identity_pk, google_subject, google_email
        FROM nss.registration_google_identity
        WHERE registration_claim_pk = %s AND outcome = 'PENDING' AND is_active = TRUE
        FOR UPDATE
        """,
        (str(registration_claim_pk),),
    )
    row = cur.fetchone()
    if row is None:
        return None
    identity_pk, subject, email = row
    actor = str(actor_sangha_sevi_pk) if actor_sangha_sevi_pk else None

    if link_problem(cur, user_account_pk, subject):
        cur.execute(
            """
            UPDATE nss.registration_google_identity
            SET outcome = 'SKIPPED', resolved_at = NOW(),
                updated_at = NOW(), updated_by_sangha_sevi_pk = %s
            WHERE registration_google_identity_pk = %s
            """,
            (actor, str(identity_pk)),
        )
        return "SKIPPED"

    link_pk = create_link(
        cur, user_account_pk=user_account_pk, subject=subject, email=email,
        actor_sangha_sevi_pk=actor_sangha_sevi_pk, actor_user_account_pk=actor_user_account_pk,
        summary="Google account linked at registration approval",
    )
    cur.execute(
        """
        UPDATE nss.registration_google_identity
        SET outcome = 'LINKED', user_google_link_pk = %s, resolved_at = NOW(),
            updated_at = NOW(), updated_by_sangha_sevi_pk = %s
        WHERE registration_google_identity_pk = %s
        """,
        (str(link_pk), actor, str(identity_pk)),
    )
    return "LINKED"


def close_on_rejection(cur, *, registration_claim_pk, actor_sangha_sevi_pk=None) -> None:
    """At claim rejection: free the Google account for another registration."""
    cur.execute(
        """
        UPDATE nss.registration_google_identity
        SET outcome = 'REJECTED', resolved_at = NOW(),
            updated_at = NOW(), updated_by_sangha_sevi_pk = %s
        WHERE registration_claim_pk = %s AND outcome = 'PENDING' AND is_active = TRUE
        """,
        (str(actor_sangha_sevi_pk) if actor_sangha_sevi_pk else None, str(registration_claim_pk)),
    )
