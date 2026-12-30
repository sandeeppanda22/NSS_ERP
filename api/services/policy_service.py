"""
NSS ERP - agreement to the Terms of Service and the Privacy Policy (owner 2026-12-29).

ONE place for the rule: every person accepts the CURRENT policy version once, and that is recorded in
nss.policy_acceptance (who, which version, when, how). The version is the "Last updated" date of /terms and
/privacy, dd-mm-yyyy: settings.POLICY_VERSION, or the value saved on the Settings tab. Changing it asks
everyone again at their next sign-in.

Used by:
  * POST /register and POST /register/claim - the tick box on the form (accepted_via REGISTRATION / CLAIM);
  * sign-in and GET /auth/me                 - needs_acceptance() tells the page to ask first;
  * POST /auth/accept-policies               - the "accept the terms" step at sign-in (SIGN_IN).
"""
from __future__ import annotations

import re

from api.services import settings_service

VIA = ("REGISTRATION", "CLAIM", "SIGN_IN")
_VERSION_SHAPE = re.compile(r"^\d{2}-\d{2}-\d{4}$")


def current_version(cur=None) -> str:
    """The policy version everyone must have accepted (dd-mm-yyyy)."""
    version = str(settings_service.value("POLICY_VERSION", cur) or "").strip()
    if not _VERSION_SHAPE.match(version):
        from api.config import settings
        version = settings.POLICY_VERSION
    return version


def has_accepted(cur, person_pk, version: str | None = None) -> bool:
    """True when this person accepted this version (default: the current one)."""
    if person_pk is None:
        return False
    cur.execute(
        """
        SELECT 1 FROM nss.policy_acceptance
        WHERE person_pk = %s AND policy_version = %s AND is_active = TRUE
        LIMIT 1
        """,
        (str(person_pk), version or current_version(cur)),
    )
    return cur.fetchone() is not None


def needs_acceptance(cur, person_pk) -> bool:
    """True when the person still has to accept the current version (the page asks before going on)."""
    return person_pk is not None and not has_accepted(cur, person_pk)


def record(cur, person_pk, via: str, *, actor_sangha_sevi_pk=None) -> str:
    """Record that the person accepted the current version. Idempotent: a second call changes nothing.

    Returns the version that was accepted. Runs on the WRITE connection (the audit trigger logs it)."""
    if via not in VIA:
        raise ValueError(f"accepted_via must be one of {VIA}")
    version = current_version(cur)
    cur.execute(
        """
        INSERT INTO nss.policy_acceptance (person_pk, policy_version, accepted_via, created_by_sangha_sevi_pk)
        SELECT %s, %s, %s, %s
        WHERE NOT EXISTS (
            SELECT 1 FROM nss.policy_acceptance
            WHERE person_pk = %s AND policy_version = %s AND is_active = TRUE
        )
        """,
        (str(person_pk), version, via, str(actor_sangha_sevi_pk) if actor_sangha_sevi_pk else None,
         str(person_pk), version),
    )
    return version
