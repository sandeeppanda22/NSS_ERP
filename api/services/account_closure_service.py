"""
NSS ERP - closing a login, and a member's request to have theirs closed (owner decision 2026-12-29, point 1: A).

close_account() is the ONE way a login is closed - used by the administrator's "Delete account"
(admin.py::delete_user) and by approving a member's own request below. It closes the LOGIN only: the account is
soft-deleted (INACTIVE), its roles and admin scopes are revoked and any pending registration claim is rejected.
The Person, the membership and every record stay (AUTH-BR-010 FROZEN, "History Never Deleted"); nothing is erased.

The request (nss.account_closure_request): PENDING -> APPROVED | REFUSED | WITHDRAWN.
  * the member asks from Settings > Sign-in & security (one waiting request at a time);
  * an administrator with ADMIN_USER_MANAGE or PERSON_MANAGE, within their admin scope, approves or refuses with
    a reason (Settings > Members of my Sakha) - never their own;
  * the member is told by email (email_outbox, PERSONAL) and can take a waiting request back.
"""
from __future__ import annotations

from datetime import datetime, timezone

from fastapi import HTTPException, status

from api.helpers import log_audit
from api.services import email_outbox

PENDING, APPROVED, REFUSED, WITHDRAWN = "PENDING", "APPROVED", "REFUSED", "WITHDRAWN"
DECIDE_PERMISSIONS = ("ADMIN_USER_MANAGE", "PERSON_MANAGE")

# The reserved system account (sangha_sevi.is_system_account, MBR-038A - "NSS Admin", SS1) keeps the app running:
# its login is never closed, neither at its own request nor by another administrator (owner 2027-01-01).
SYSTEM_ACCOUNT_MESSAGE = "The NSS Admin system account cannot be closed: the app needs this login to keep running."


def is_system_account(cur, person_pk) -> bool:
    cur.execute("SELECT EXISTS (SELECT 1 FROM nss.sangha_sevi WHERE person_pk = %s AND is_system_account = TRUE)",
                (str(person_pk),))
    return bool(cur.fetchone()[0])


def require_not_system_account(cur, person_pk) -> None:
    if person_pk and is_system_account(cur, person_pk):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=SYSTEM_ACCOUNT_MESSAGE)


def close_account(cur, user_account_pk, person_pk, *, actor_pk, actor_user_account_pk, summary: str,
                  claim_remarks: str = "Auto-rejected: user account deleted") -> None:
    """Close a login (what "Delete account" has always done). The caller checks permission, scope and not-self;
    the system account is refused here, so no way of closing a login can reach it."""
    require_not_system_account(cur, person_pk)
    now = datetime.now(timezone.utc)
    cur.execute(
        """
        UPDATE nss.user_account
        SET is_active = FALSE,
            deleted_at = %s,
            account_status = 'INACTIVE',
            updated_at = NOW()
        WHERE user_account_pk = %s
        """,
        (now, str(user_account_pk)),
    )
    log_audit(cur, action="DELETE", table_name="user_account", record_pk=str(user_account_pk),
              actor_pk=actor_pk, actor_user_account_pk=str(actor_user_account_pk) if actor_user_account_pk else None,
              module="admin", summary=summary)

    # Soft-revoke all active roles
    cur.execute(
        """
        UPDATE nss.user_role
        SET is_active = FALSE,
            revoked_at = %s,
            deleted_at = %s,
            updated_at = NOW()
        WHERE user_account_pk = %s AND is_active = TRUE
        """,
        (now, now, str(user_account_pk)),
    )

    # Soft-deactivate all admin scopes for those roles
    cur.execute(
        """
        UPDATE nss.admin_scope
        SET is_active = FALSE,
            deleted_at = %s,
            updated_at = NOW()
        WHERE user_role_pk IN (
            SELECT user_role_pk FROM nss.user_role
            WHERE user_account_pk = %s
        )
        AND is_active = TRUE
        """,
        (now, str(user_account_pk)),
    )

    # AUTH-BR-010 (FROZEN): closing an account never deletes the Person, the Membership (Sangha Sevi + Sakha
    # affiliations) or any business record - only the login, its roles and its admin scopes go. The member stays on
    # the Sakha's roll and can be given access again (Create Person & Account, Step 3).

    # Any pending registration claim for this person is rejected
    cur.execute(
        """
        UPDATE nss.registration_claim
        SET claim_status = 'REJECTED',
            admin_remarks = %s,
            reviewed_at = %s,
            updated_at = NOW()
        WHERE person_pk = %s AND claim_status = 'PENDING'
        """,
        (claim_remarks, now, str(person_pk)),
    )


# ── the member's request ────────────────────────────────────────────────

_SELECT = """
    SELECT r.account_closure_request_pk, r.user_account_pk, r.person_pk, r.reason, r.request_status, r.created_at,
           r.decided_at, r.decision_remarks,
           CONCAT_WS(' ', p.first_name, p.middle_name, p.last_name) AS person_name, p.person_id,
           ss.sangha_sevi_id, o.organization_name AS sakha_name
      FROM nss.account_closure_request r
      JOIN nss.person p ON p.person_pk = r.person_pk
      LEFT JOIN nss.sangha_sevi ss ON ss.person_pk = r.person_pk AND ss.is_active = TRUE
      LEFT JOIN nss.organization o ON o.organization_pk = ss.organization_pk
"""
_COLS = ("account_closure_request_pk", "user_account_pk", "person_pk", "reason", "request_status", "created_at",
         "decided_at", "decision_remarks", "person_name", "person_id", "sangha_sevi_id", "sakha_name")


def _row(r) -> dict:
    d = dict(zip(_COLS, r))
    for k in ("account_closure_request_pk", "user_account_pk", "person_pk"):
        d[k] = str(d[k])
    return d


def latest_for(cur, user_account_pk) -> dict | None:
    """The member's most recent request (to show its state), or None."""
    cur.execute(_SELECT + " WHERE r.user_account_pk = %s AND r.is_active = TRUE ORDER BY r.created_at DESC LIMIT 1",
                (str(user_account_pk),))
    r = cur.fetchone()
    return _row(r) if r else None


def ask(cur, user_account_pk, person_pk, reason: str | None, *, actor_sangha_sevi_pk=None) -> dict:
    """The member asks for their login to be closed (409 while one is waiting; 422 for the system account)."""
    require_not_system_account(cur, person_pk)
    current = latest_for(cur, user_account_pk)
    if current and current["request_status"] == PENDING:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="Your request to close your login is already waiting for a decision.")
    note = (reason or "").strip() or None
    cur.execute(
        """
        INSERT INTO nss.account_closure_request (user_account_pk, person_pk, reason, created_by_sangha_sevi_pk)
        VALUES (%s, %s, %s, %s) RETURNING account_closure_request_pk
        """,
        (str(user_account_pk), str(person_pk), note, str(actor_sangha_sevi_pk) if actor_sangha_sevi_pk else None),
    )
    return latest_for(cur, user_account_pk)


def _load_pending(cur, request_pk) -> dict:
    cur.execute(_SELECT + " WHERE r.account_closure_request_pk = %s AND r.is_active = TRUE FOR UPDATE OF r",
                (str(request_pk),))
    r = cur.fetchone()
    if r is None or r[4] != PENDING:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="There is no waiting request with that reference.")
    return _row(r)


def _set_status(cur, request_pk, new_status: str, remarks: str | None, actor_sangha_sevi_pk) -> None:
    actor = str(actor_sangha_sevi_pk) if actor_sangha_sevi_pk else None
    cur.execute(
        """
        UPDATE nss.account_closure_request
           SET request_status = %s, decided_at = NOW(), decided_by_sangha_sevi_pk = %s, decision_remarks = %s,
               updated_at = NOW(), updated_by_sangha_sevi_pk = %s
         WHERE account_closure_request_pk = %s
        """,
        (new_status, actor, remarks, actor, str(request_pk)),
    )


def withdraw(cur, user_account_pk, *, actor_sangha_sevi_pk=None) -> dict:
    """The member takes their waiting request back."""
    current = latest_for(cur, user_account_pk)
    if not current or current["request_status"] != PENDING:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="You have no waiting request to take back.")
    _load_pending(cur, current["account_closure_request_pk"])
    _set_status(cur, current["account_closure_request_pk"], WITHDRAWN, None, actor_sangha_sevi_pk)
    return latest_for(cur, user_account_pk)


def pending_in_scope(cur, allowed_org_pks: set[str] | None) -> list[dict]:
    """Waiting requests an administrator may decide: everyone for a global authority, else members whose active
    Sangha Sevi organization is inside the scope (the same reach as rbac_service.require_person_in_scope)."""
    if allowed_org_pks is None:
        cur.execute(_SELECT + " WHERE r.request_status = 'PENDING' AND r.is_active = TRUE ORDER BY r.created_at")
    else:
        if not allowed_org_pks:
            return []
        cur.execute(
            _SELECT + """ WHERE r.request_status = 'PENDING' AND r.is_active = TRUE
                AND EXISTS (SELECT 1 FROM nss.sangha_sevi s WHERE s.person_pk = r.person_pk AND s.is_active = TRUE
                             AND s.organization_pk = ANY(%s::uuid[]))
              ORDER BY r.created_at""",
            (sorted(allowed_org_pks),),
        )
    return [_row(r) for r in cur.fetchall()]


def decide(cur, request_pk, approve: bool, remarks: str | None, *, user) -> dict:
    """An administrator approves (the login is closed by close_account) or refuses (a reason is required).
    The caller has checked the permission; this checks scope and that it is not the administrator's own login."""
    from api.services.rbac_service import require_person_in_scope

    req = _load_pending(cur, request_pk)
    if str(req["user_account_pk"]) == str(user.user_account_pk):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT,
                            detail="Another administrator has to decide on your own request.")
    require_person_in_scope(cur, user, req["person_pk"], "decide on requests to close a login")
    note = (remarks or "").strip() or None
    if not approve and not note:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Say why the request is refused.")
    if approve:
        close_account(cur, req["user_account_pk"], req["person_pk"], actor_pk=user.actor_pk,
                      actor_user_account_pk=user.user_account_pk,
                      summary="Closed the login at the member's own request",
                      claim_remarks="Auto-rejected: login closed at the member's request")
    _set_status(cur, request_pk, APPROVED if approve else REFUSED, note, user.actor_pk)
    email_outbox.enqueue_account_closure(cur, req["person_pk"], approved=approve, remarks=note,
                                         actor_sangha_sevi_pk=user.actor_pk)
    cur.execute(_SELECT + " WHERE r.account_closure_request_pk = %s", (str(request_pk),))
    return _row(cur.fetchone())
