"""
NSS ERP - a parent's or guardian's consent for a minor's registration (owner decision 2026-12-29, point 5).

The Sangha gives a member's child a Parichaya Patra before 18. So a registrant YOUNGER than MINOR_AGE_YEARS (18)
who CLAIMS MEMBERSHIP (POST /register with has_membership, or POST /register/claim) must name a parent or guardian
by Sangha Sevi ID or Person ID - no name is asked. The guardian must be an active member who can sign in: they
give - or refuse - consent from their own dashboard (Pending Items), and an administrator can approve the claim
only after the consent is GIVEN (claim_approval.py::approve_claim). A minor with no membership claim gets no login
(the existing rule), so nothing is asked of them here.

ONE place for: who is a minor, who can be a guardian, the consent row, and the approval guard.
"""
from __future__ import annotations

from datetime import date

from fastapi import HTTPException, status

from api.services import settings_service

PENDING, GIVEN, REFUSED = "PENDING", "GIVEN", "REFUSED"

# One answer for every reason a guardian ID is not accepted, on purpose: this is asked on the PUBLIC register page,
# so it must not tell a stranger whether an ID exists, has a login, or belongs to a child.
GUARDIAN_NOT_ACCEPTED = (
    "We could not accept that parent or guardian. They must be an NSS member who can sign in to the app (an adult). "
    "Check their Sangha Sevi ID or Person ID."
)
GUARDIAN_REQUIRED = (
    "You are under {age}. Enter the Sangha Sevi ID or Person ID of your parent or guardian - they will be asked to "
    "give consent from their own dashboard before your registration can be approved."
)


def minor_age() -> int:
    try:
        return int(settings_service.value("MINOR_AGE_YEARS"))
    except (TypeError, ValueError):
        from api.config import settings
        return settings.MINOR_AGE_YEARS


def age_on(born: date, on: date) -> int:
    """Whole years from born to on."""
    return on.year - born.year - ((on.month, on.day) < (born.month, born.day))


def is_minor(born, on: date | None = None) -> bool:
    """True when the person is younger than MINOR_AGE_YEARS today (no date of birth = not known to be a minor)."""
    if born is None:
        return False
    if isinstance(born, str):
        born = date.fromisoformat(born)
    return age_on(born, on or date.today()) < minor_age()


def require_guardian_id(raw: str | None) -> str:
    """The guardian ID a minor must give (422 with the explanation when it is missing)."""
    value = (raw or "").strip().upper()
    if not value:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=GUARDIAN_REQUIRED.format(age=minor_age()))
    return value


def resolve_guardian(cur, raw_id: str, minor_person_pk=None) -> str:
    """The guardian's person_pk for a Sangha Sevi ID or Person ID. They must be an active Sangha Sevi with an ACTIVE
    login, not a minor themselves, and not the registrant. Every refusal is the same message (GUARDIAN_NOT_ACCEPTED)."""
    value = require_guardian_id(raw_id)
    cur.execute(
        """
        SELECT p.person_pk, p.date_of_birth
          FROM nss.person p
          JOIN nss.sangha_sevi ss ON ss.person_pk = p.person_pk AND ss.is_active = TRUE
          JOIN nss.user_account ua ON ua.person_pk = p.person_pk AND ua.is_active = TRUE AND ua.account_status = 'ACTIVE'
         WHERE p.is_active = TRUE
           AND (UPPER(ss.sangha_sevi_id) = %s OR UPPER(p.person_id) = %s)
         LIMIT 1
        """,
        (value, value),
    )
    row = cur.fetchone()
    if row is None or is_minor(row[1]) or (minor_person_pk is not None and str(row[0]) == str(minor_person_pk)):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=GUARDIAN_NOT_ACCEPTED)
    return str(row[0])


def create_pending(cur, claim_pk, minor_person_pk, guardian_person_pk) -> None:
    """The consent request, made in the same transaction as the claim."""
    cur.execute(
        """
        INSERT INTO nss.registration_guardian_consent (registration_claim_pk, minor_person_pk, guardian_person_pk)
        VALUES (%s, %s, %s)
        """,
        (str(claim_pk), str(minor_person_pk), str(guardian_person_pk)),
    )


def for_claims(cur, claim_pks) -> dict[str, dict]:
    """{claim_pk: {guardian_consent_status, guardian_name, guardian_id}} for the claims that need a consent."""
    pks = [str(p) for p in claim_pks]
    if not pks:
        return {}
    cur.execute(
        """
        SELECT gc.registration_claim_pk, gc.consent_status, gc.decision_remarks,
               CONCAT_WS(' ', g.first_name, g.middle_name, g.last_name), COALESCE(ss.sangha_sevi_id, g.person_id)
          FROM nss.registration_guardian_consent gc
          JOIN nss.person g ON g.person_pk = gc.guardian_person_pk
          LEFT JOIN nss.sangha_sevi ss ON ss.person_pk = g.person_pk AND ss.is_active = TRUE
         WHERE gc.registration_claim_pk = ANY(%s::uuid[]) AND gc.is_active = TRUE
        """,
        (pks,),
    )
    return {str(r[0]): {"guardian_consent_status": r[1], "guardian_consent_remarks": r[2],
                        "guardian_name": r[3], "guardian_id": r[4]} for r in cur.fetchall()}


def approval_problem(cur, claim_pk) -> str | None:
    """Why the claim cannot be approved yet because of the guardian, or None (no consent needed, or GIVEN)."""
    info = for_claims(cur, [claim_pk]).get(str(claim_pk))
    if info is None or info["guardian_consent_status"] == GIVEN:
        return None
    if info["guardian_consent_status"] == REFUSED:
        return "The parent or guardian refused consent, so this registration cannot be approved. Reject it instead."
    return ("This registrant is a minor. Their parent or guardian "
            f"({info['guardian_name'] or info['guardian_id']}) has not given consent yet.")


def require_approvable(cur, claim_pk) -> None:
    problem = approval_problem(cur, claim_pk)
    if problem:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=problem)


def waiting_for(cur, guardian_person_pk) -> list[dict]:
    """The consent requests waiting for this guardian (the claim still PENDING)."""
    cur.execute(
        """
        SELECT gc.registration_guardian_consent_pk, gc.created_at,
               CONCAT_WS(' ', m.first_name, m.middle_name, m.last_name), m.person_id, m.date_of_birth,
               o.organization_name, mt.value_name
          FROM nss.registration_guardian_consent gc
          JOIN nss.registration_claim rc ON rc.registration_claim_pk = gc.registration_claim_pk
               AND rc.claim_status = 'PENDING' AND rc.is_active = TRUE
          JOIN nss.person m ON m.person_pk = gc.minor_person_pk
          LEFT JOIN nss.organization o ON o.organization_pk = rc.claimed_organization_pk
          LEFT JOIN nss.master_data mt ON mt.master_data_pk = rc.claimed_membership_type_master_data_pk
         WHERE gc.guardian_person_pk = %s AND gc.consent_status = 'PENDING' AND gc.is_active = TRUE
         ORDER BY gc.created_at
        """,
        (str(guardian_person_pk),),
    )
    return [{"registration_guardian_consent_pk": str(r[0]), "requested_at": r[1], "minor_name": r[2],
             "minor_person_id": r[3], "minor_date_of_birth": r[4], "sakha_name": r[5], "membership_type": r[6]}
            for r in cur.fetchall()]


def decide(cur, consent_pk, guardian_person_pk, give: bool, remarks: str | None, *, actor_sangha_sevi_pk=None) -> str:
    """The guardian gives or refuses consent. Only the named guardian, only while waiting (else the same 404)."""
    cur.execute(
        """
        SELECT gc.consent_status, rc.claim_status
          FROM nss.registration_guardian_consent gc
          JOIN nss.registration_claim rc ON rc.registration_claim_pk = gc.registration_claim_pk
         WHERE gc.registration_guardian_consent_pk = %s AND gc.guardian_person_pk = %s AND gc.is_active = TRUE
         FOR UPDATE OF gc
        """,
        (str(consent_pk), str(guardian_person_pk)),
    )
    row = cur.fetchone()
    if row is None or row[0] != PENDING or row[1] != "PENDING":
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="There is no consent request waiting for you with that reference.")
    new_status = GIVEN if give else REFUSED
    note = (remarks or "").strip() or None
    if not give and not note:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Say why you do not give consent.")
    cur.execute(
        """
        UPDATE nss.registration_guardian_consent
           SET consent_status = %s, decided_at = NOW(), decision_remarks = %s,
               updated_at = NOW(), updated_by_sangha_sevi_pk = %s
         WHERE registration_guardian_consent_pk = %s
        """,
        (new_status, note, str(actor_sangha_sevi_pk) if actor_sangha_sevi_pk else None, str(consent_pk)),
    )
    return new_status
