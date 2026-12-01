"""
NSS ERP — Finance: the approval rules and how they are changed (SOL-FIN-006, owner approval 2026-11-30).

``/api/v1/finance`` — the rules of changing a rule live in ``api/services/finance_rule_change.py`` (one place); the steps themselves are
read by ``api/services/finance_rules.py``. This router only exposes them.

  GET    /approval-rules?organization_pk&record_kind       the rule in force for an organization            FINANCE_VIEW + scope
  GET    /approval-rules/defaults?organization_type_code   the level default of an organization type        FINANCE_VIEW
  POST   /approval-rule-changes                            propose a change                                  login + seat / admin (below)
  GET    /approval-rule-changes                            the proposals the caller may see                  FINANCE_VIEW + scope
  GET    /approval-rule-changes/{pk}                       one proposal                                      FINANCE_VIEW + scope
  GET    /my-rule-approvals                                proposals waiting for MY approval                 login only
  POST   /approval-rule-changes/{pk}/approve | /reject     decide                                            login only + the SEAT
  POST   /approval-rule-changes/{pk}/withdraw              the proposer takes it back                        login only (the proposer)

Who may propose: an organization's own copy - that organization's President (by seat) or its administrator (FINANCE_CONFIGURE inside the
admin scope); a level default - the NSS ERP Administrator. Who must approve: the organization's President, or for a default the Kendra
President - a SEAT read live, never a permission; a President's own proposal is an approval and takes effect at once. Every proposal and
decision is audited; the replaced rule rows are kept (history is never deleted).
"""

import json
from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status

from api.database import get_connection
from api.dependencies.auth import get_current_user, get_write_connection
from api.helpers import next_id
from api.routers import finance as F
from api.routers import governance as G
from api.schemas import finance as S
from api.services import finance_rule_change as C
from api.services import finance_rules as R
from api.services import seat_service
from api.services.rbac_service import UserContext

router = APIRouter(prefix="/api/v1/finance", tags=["finance"])

_VIEW = F._VIEW


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _forbidden(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=detail)


def _conflict(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=detail)


# ═══════════════════════════════════════════════════════════════════════
# Reading the rules
# ═══════════════════════════════════════════════════════════════════════

def _type_pk(cur, code: str):
    cur.execute(
        "SELECT md.master_data_pk FROM nss.master_data md JOIN nss.master_category mc ON mc.master_category_pk = md.master_category_pk "
        "WHERE mc.category_code = 'ORGANIZATION_TYPE' AND md.value_code = %s AND md.is_active = TRUE", (code,))
    row = cur.fetchone()
    if row is None:
        raise F._invalid(f"Unknown organization type {code}.")
    return row[0]


def _org_type_code(cur, organization_pk) -> str | None:
    cur.execute("SELECT md.value_code FROM nss.organization o JOIN nss.master_data md ON md.master_data_pk = o.organization_type_master_data_pk "
                "WHERE o.organization_pk = %s", (str(organization_pk),))
    row = cur.fetchone()
    return row[0] if row else None


def _steps_out(steps: list[dict]) -> list[dict]:
    return [{"step_no": s["step_no"], "position_code": s["position_code"], "body_type_code": s["body_type_code"],
             "alone_within_limit": bool(s["alone_within_limit"]), "is_locked": bool(s["is_locked"]),
             "source_kind": s["source_kind"], "source_reference": s.get("source_reference")} for s in steps]


def _posts_of(body_type_code: str | None, organization_pk=None) -> tuple[str, ...] | None:
    """The posts a Governing Body of this type may hold - asked of Governance (``governance.body_type_posts``), never kept here: a Sakha's
    are President, Secretary and Treasurer; the Kendra's include Vice-President, Parichalak and Assistant Secretary. None = unknown type."""
    return G.body_type_posts(body_type_code, organization_pk)


def _allowed_posts(steps: list[dict], organization_pk=None) -> dict[str, set[str]]:
    """body type code -> its posts, for every body type the proposal names (the input of ``C.validate_steps``)."""
    out = {}
    for bt in {s["body_type_code"] for s in steps}:
        posts = _posts_of(bt, organization_pk)
        if posts is not None:
            out[bt] = set(posts)
    return out


def _seat_options(cur, organization_pk=None, body_type_code: str | None = None) -> list[dict]:
    """
    The seats a step may name: the posts of the Governing Body that supplies the approvers (a Sakha's own posts, never the
    Kendra's), in governance's order. Given an organization, each seat also says who sits in it NOW - the person acting on behalf (absent
    or vacant seat, Governance "act on my behalf") when there is one, else the holder - or that it is vacant, so the person choosing sees
    the office-bearers, not just the titles.
    """
    cur.execute("SELECT position_code, position_name FROM nss.position_master WHERE is_active = TRUE AND position_code <> 'MEMBER'")
    names_by_code = dict(cur.fetchall())
    posts = _posts_of(body_type_code, organization_pk)
    codes = [c for c in posts if c in names_by_code] if posts is not None else sorted(names_by_code)
    options = [{"position_code": c, "position_name": names_by_code[c], "holder_name": None, "is_acting": False, "substantive_name": None,
                "is_vacant": False} for c in codes]
    body = R.body_for(cur, body_type_code, organization_pk) if organization_pk and body_type_code else None
    if body is None:
        return options
    live, substantive = {}, {}
    for o in options:
        code = o["position_code"]
        live[code] = seat_service.live_seat_holder(cur, body, code)
        sub = seat_service.assignment_person_for_position(cur, body, code)
        substantive[code] = sub[0] if sub else None
    people = {str(p) for p in [*(h[0] for h in live.values() if h), *(s for s in substantive.values() if s)]}
    names = {}
    if people:
        cur.execute(f"SELECT p.person_pk, {F._PERSON_NAME_SQL.format(a='p')} FROM nss.person p WHERE p.person_pk = ANY(%s::uuid[])", (sorted(people),))
        names = {str(pk): name for pk, name in cur.fetchall()}
    for o in options:
        holder = live[o["position_code"]]
        o["is_vacant"] = holder is None
        if holder:
            o["holder_name"] = names.get(str(holder[0]))
            o["is_acting"] = bool(holder[2])
            if holder[2] and substantive[o["position_code"]]:
                o["substantive_name"] = names.get(str(substantive[o["position_code"]]))
    return options


@router.get("/approval-rules/types", response_model=S.RuleTypeList)
def list_rule_types(user: UserContext = Depends(_VIEW), conn=Depends(get_connection)):
    """The organization types that have a default rule (what the NSS ERP Administrator may propose a change to)."""
    with conn.cursor() as cur:
        cur.execute(
            "SELECT DISTINCT md.value_code, md.value_name FROM nss.finance_approval_rule r "
            "JOIN nss.master_data md ON md.master_data_pk = r.organization_type_master_data_pk "
            "WHERE r.organization_pk IS NULL AND r.superseded_at IS NULL AND r.is_active = TRUE ORDER BY md.value_name")
        return {"items": [{"organization_type_code": c, "organization_type_name": n} for c, n in cur.fetchall()]}


def _open_change(cur, *, organization_pk, type_pk, kind):
    if organization_pk:
        cur.execute("SELECT finance_approval_rule_change_pk FROM nss.finance_approval_rule_change WHERE organization_pk = %s AND "
                    "record_kind = %s AND status = 'PROPOSED' AND is_active = TRUE", (str(organization_pk), kind))
    else:
        cur.execute("SELECT finance_approval_rule_change_pk FROM nss.finance_approval_rule_change WHERE organization_type_master_data_pk = %s "
                    "AND record_kind = %s AND status = 'PROPOSED' AND is_active = TRUE", (str(type_pk), kind))
    row = cur.fetchone()
    return row[0] if row else None


def _is_president(cur, user: UserContext, organization_pk, steps: list[dict]) -> bool:
    return user.person_pk is not None and C.president_of_organization(cur, organization_pk, steps) == str(user.person_pk)


def _may_propose_for_org(cur, user: UserContext, organization_pk, steps: list[dict]) -> bool:
    """The organization's President (by seat), or its administrator (FINANCE_CONFIGURE inside the admin scope)."""
    if _is_president(cur, user, organization_pk, steps):
        return True
    if not user.has_permission("FINANCE_CONFIGURE"):
        return False
    try:
        F._require_org_access(cur, user, organization_pk, "change the approval rules of this organization")
    except HTTPException:
        return False
    return True


@router.get("/approval-rules", response_model=S.ApprovalRuleResponse)
def get_approval_rule(organization_pk: UUID = Query(...), record_kind: str = Query("ENTRY"), user: UserContext = Depends(_VIEW),
                      conn=Depends(get_connection)):
    """The rule in force for an organization: its own copy when it has made one, else the default of its organization type."""
    if record_kind not in S.RULE_RECORD_KINDS:
        raise F._invalid(f"record_kind must be one of {', '.join(S.RULE_RECORD_KINDS)}.")
    with conn.cursor() as cur:
        F._require_org_access(cur, user, organization_pk, "see the approval rules of this organization")
        rule = R.load_rule(cur, organization_pk, record_kind)
        if rule is None:
            raise F._not_found("Approval rule")
        return {"organization_pk": organization_pk, "organization_type_code": _org_type_code(cur, organization_pk), "record_kind": record_kind,
                "origin": rule["origin"], "steps": _steps_out(rule["steps"]),
                "can_propose": _may_propose_for_org(cur, user, organization_pk, rule["steps"]),
                "open_change_pk": _open_change(cur, organization_pk=organization_pk, type_pk=None, kind=record_kind),
                "seat_options": _seat_options(cur, organization_pk, rule["steps"][0]["body_type_code"])}


@router.get("/approval-rules/defaults", response_model=S.ApprovalRuleResponse)
def get_default_rule(organization_type_code: str = Query(..., max_length=50), record_kind: str = Query("ENTRY"),
                     user: UserContext = Depends(_VIEW), conn=Depends(get_connection)):
    """The starting rule of an organization type (what every organization of that type uses until it makes its own change)."""
    if record_kind not in S.RULE_RECORD_KINDS:
        raise F._invalid(f"record_kind must be one of {', '.join(S.RULE_RECORD_KINDS)}.")
    with conn.cursor() as cur:
        type_pk = _type_pk(cur, organization_type_code)
        rule = R.default_rule(cur, type_pk, record_kind)
        if rule is None:
            raise F._not_found("Approval rule")
        return {"organization_pk": None, "organization_type_code": organization_type_code, "record_kind": record_kind, "origin": "DEFAULT",
                "steps": _steps_out(rule["steps"]), "can_propose": user.is_super_admin(),
                "open_change_pk": _open_change(cur, organization_pk=None, type_pk=type_pk, kind=record_kind),
                "seat_options": _seat_options(cur)}


# ═══════════════════════════════════════════════════════════════════════
# Changes
# ═══════════════════════════════════════════════════════════════════════

_CHANGE_SELECT = f"""
    SELECT c.finance_approval_rule_change_pk, c.change_reference, c.organization_pk, o.organization_name, md.value_code AS type_code,
           c.organization_type_master_data_pk, c.record_kind, c.status, c.reason, c.proposed_steps, c.proposed_at, c.decided_at,
           c.decision_remarks, c.proposed_by_person_pk, c.decided_by_person_pk,
           {F._PERSON_NAME_SQL.format(a='pp')} AS proposed_by_name, {F._PERSON_NAME_SQL.format(a='dp')} AS decided_by_name
      FROM nss.finance_approval_rule_change c
      LEFT JOIN nss.organization o ON o.organization_pk = c.organization_pk
      LEFT JOIN nss.master_data md ON md.master_data_pk = COALESCE(c.organization_type_master_data_pk, o.organization_type_master_data_pk)
      JOIN nss.person pp ON pp.person_pk = c.proposed_by_person_pk
      LEFT JOIN nss.person dp ON dp.person_pk = c.decided_by_person_pk
"""


def _baseline(cur, change: dict) -> list[dict]:
    """The rule the change would replace: the organization's rule in force, or the default of the type."""
    if change["organization_pk"]:
        rule = R.load_rule(cur, change["organization_pk"], change["record_kind"])
    else:
        rule = R.default_rule(cur, change["organization_type_master_data_pk"], change["record_kind"])
    if rule is None:
        raise F._invalid("There is no approval rule to change here.")
    return rule["steps"]


def _approver(cur, change: dict) -> str | None:
    return C.approver_for(cur, change, _baseline(cur, change))


def _change_out(cur, user: UserContext, change: dict, message: str | None = None) -> dict:
    steps = change["proposed_steps"]
    if isinstance(steps, str):
        steps = json.loads(steps)
    open_ = change["status"] == "PROPOSED"
    approver = _approver(cur, change) if open_ else None
    return {
        "finance_approval_rule_change_pk": change["finance_approval_rule_change_pk"], "change_reference": change["change_reference"],
        "organization_pk": change["organization_pk"], "organization_name": change["organization_name"],
        "organization_type_code": change["type_code"], "record_kind": change["record_kind"], "status": change["status"],
        "reason": change["reason"], "proposed_steps": steps, "proposed_by_name": change["proposed_by_name"],
        "proposed_at": change["proposed_at"], "decided_by_name": change["decided_by_name"], "decided_at": change["decided_at"],
        "decision_remarks": change["decision_remarks"],
        "can_decide": bool(open_ and approver and user.person_pk is not None and str(user.person_pk) == str(approver)),
        "can_withdraw": bool(open_ and user.person_pk is not None and str(change["proposed_by_person_pk"]) == str(user.person_pk)),
        "message": message,
    }


def _load_change(cur, pk, *, lock: bool = False) -> dict:
    cur.execute(_CHANGE_SELECT + " WHERE c.finance_approval_rule_change_pk = %s AND c.is_active = TRUE" + (" FOR UPDATE OF c" if lock else ""),
                (str(pk),))
    row = F._fetch_one(cur)
    if row is None:
        raise F._not_found("Rule change")
    return row


def _take_effect(cur, user: UserContext, change: dict, steps: list[dict]) -> int:
    baseline = _baseline(cur, change)
    return C.apply_steps(cur, user, organization_pk=change["organization_pk"],
                         organization_type_pk=change["organization_type_master_data_pk"], record_kind=change["record_kind"],
                         steps=steps, baseline=baseline)


@router.post("/approval-rule-changes", response_model=S.RuleChangeResponse, status_code=status.HTTP_201_CREATED)
def propose_change(body: S.RuleChangeCreate, user: UserContext = Depends(get_current_user), conn=Depends(get_write_connection)):
    """Propose new steps for an organization's own copy of the rule, or for the default of an organization type."""
    if (body.organization_pk is None) == (body.organization_type_code is None):
        raise F._invalid("Name either an organization (its own copy) or an organization type (the default), not both.")
    if user.person_pk is None:
        raise _forbidden("Only a member can propose a change to the approval rules.")
    with conn.cursor() as cur:
        type_pk = None
        if body.organization_pk is not None:
            F._require_active_organization(cur, body.organization_pk, "Organization")
            rule = R.load_rule(cur, body.organization_pk, body.record_kind)
            if rule is None:
                raise F._invalid("This organization has no approval rule to change.")
            if not _may_propose_for_org(cur, user, body.organization_pk, rule["steps"]):
                raise _forbidden("Only the President of this organization or its administrator can propose a change to its approval rules.")
        else:
            if not user.is_super_admin():
                raise _forbidden("Only the NSS ERP Administrator can propose a change to the default rules of a level.")
            type_pk = _type_pk(cur, body.organization_type_code)
            rule = R.default_rule(cur, type_pk, body.record_kind)
            if rule is None:
                raise F._invalid("This level has no default approval rule to change.")
        proposed = [s.model_dump() for s in body.steps]
        steps = C.validate_steps(cur, proposed, rule["steps"], _allowed_posts(proposed, body.organization_pk))
        if _open_change(cur, organization_pk=body.organization_pk, type_pk=type_pk, kind=body.record_kind):
            raise _conflict("A change to this rule is already waiting for approval: decide or withdraw it first.")
        reference = next_id(cur, "FINANCE_APPROVAL_RULE_CHANGE")
        cur.execute(
            """
            INSERT INTO nss.finance_approval_rule_change
                (change_reference, organization_pk, organization_type_master_data_pk, record_kind, proposed_steps, reason,
                 proposed_by_person_pk, created_by_sangha_sevi_pk)
            VALUES (%s, %s, %s, %s, %s::jsonb, %s, %s, %s) RETURNING finance_approval_rule_change_pk
            """,
            (reference, str(body.organization_pk) if body.organization_pk else None, str(type_pk) if type_pk else None, body.record_kind,
             json.dumps(steps), body.reason.strip(), str(user.person_pk), user.actor_pk),
        )
        pk = cur.fetchone()[0]
        F._audit(cur, user, "CREATE", "finance_approval_rule_change", pk, f"Proposed a change to the approval rules ({reference})",
                 {"record_kind": body.record_kind, "steps": steps})
        change = _load_change(cur, pk, lock=True)
        message = "Proposed. It takes effect when the approver gives approval."
        approver = _approver(cur, change)
        if approver is not None and str(approver) == str(user.person_pk):
            # The approver proposed it: that is the approval (SOL-FIN-006 section 9).
            version = _take_effect(cur, user, change, steps)
            F._update_row(cur, user, "finance_approval_rule_change", "finance_approval_rule_change_pk", pk,
                          {"status": "APPROVED", "decided_by_person_pk": str(user.person_pk), "decided_at": _now()})
            F._audit(cur, user, "APPROVE", "finance_approval_rule_change", pk, f"Approved the change {reference} (proposed by the approver)",
                     {"version": version, "self": True})
            change = _load_change(cur, pk)
            message = f"Approved and in force from now (version {version})."
        return _change_out(cur, user, change, message)


@router.get("/approval-rule-changes", response_model=S.RuleChangeListResponse)
def list_changes(organization_pk: UUID | None = Query(None), status_filter: str | None = Query(None, alias="status"),
                 user: UserContext = Depends(_VIEW), conn=Depends(get_connection)):
    with conn.cursor() as cur:
        vis, params = F._visible(cur, user, "c.organization_pk")
        where = ["c.is_active = TRUE", f"(c.organization_pk IS NULL AND %s OR ({vis}))"]
        params = [user.is_super_admin(), *params]
        if organization_pk:
            where.append("c.organization_pk = %s"); params.append(str(organization_pk))
        if status_filter:
            if status_filter not in S.RULE_CHANGE_STATUSES:
                raise F._invalid(f"status must be one of {', '.join(S.RULE_CHANGE_STATUSES)}.")
            where.append("c.status = %s"); params.append(status_filter)
        cur.execute(_CHANGE_SELECT + " WHERE " + " AND ".join(where) + " ORDER BY c.proposed_at DESC LIMIT 200", params)
        rows = F._fetch_all(cur)
        return {"items": [_change_out(cur, user, r) for r in rows], "total": len(rows)}


@router.get("/approval-rule-changes/{change_pk}", response_model=S.RuleChangeResponse)
def get_change(change_pk: UUID, user: UserContext = Depends(_VIEW), conn=Depends(get_connection)):
    with conn.cursor() as cur:
        change = _load_change(cur, change_pk)
        if change["organization_pk"] is not None:
            F._require_org_access(cur, user, change["organization_pk"], "see this proposed change")
        elif not user.is_super_admin():
            raise F._not_found("Rule change")
        return _change_out(cur, user, change)


@router.get("/my-rule-approvals", response_model=S.RuleChangeListResponse)
def my_rule_approvals(user: UserContext = Depends(get_current_user), conn=Depends(get_connection)):
    """The proposals waiting for the CALLER's approval: they sit in the approver's seat now. Login only."""
    with conn.cursor() as cur:
        if user.person_pk is None:
            return {"items": [], "total": 0}
        cur.execute(_CHANGE_SELECT + " WHERE c.status = 'PROPOSED' AND c.is_active = TRUE ORDER BY c.proposed_at LIMIT 200")
        items = []
        for row in F._fetch_all(cur):
            out = _change_out(cur, user, row)
            if out["can_decide"]:
                items.append(out)
        return {"items": items, "total": len(items)}


def _decide(change_pk: UUID, user: UserContext, conn, decision: str, remarks: str | None) -> dict:
    if user.person_pk is None:
        raise _forbidden("Only the approver can decide a proposed change.")
    with conn.cursor() as cur:
        change = _load_change(cur, change_pk, lock=True)
        if change["status"] != "PROPOSED":
            raise F._invalid(f"This change is {change['status']}; only a proposal waiting for approval can be decided.")
        approver = _approver(cur, change)
        if approver is None:
            raise F._invalid("Nobody sits in the approver's seat (the President) yet, so nobody can decide this change.")
        if str(approver) != str(user.person_pk):
            raise _forbidden("Only the President who must approve this change (the person now holding that seat) can decide it.")
        if decision == "REJECTED" and not (remarks and remarks.strip()):
            raise F._invalid("A rejection needs a reason.")
        message = None
        if decision == "APPROVED":
            steps = json.loads(change["proposed_steps"]) if isinstance(change["proposed_steps"], str) else change["proposed_steps"]
            # The rule may have changed since the proposal: check it again against what is in force NOW.
            steps = C.validate_steps(cur, steps, _baseline(cur, change), _allowed_posts(steps, change["organization_pk"]))
            version = _take_effect(cur, user, change, steps)
            message = f"Approved and in force from now (version {version})."
        else:
            message = "Rejected."
        F._update_row(cur, user, "finance_approval_rule_change", "finance_approval_rule_change_pk", change_pk,
                      {"status": decision, "decided_by_person_pk": str(user.person_pk), "decided_at": _now(),
                       "decision_remarks": F._clean(remarks)})
        F._audit(cur, user, "APPROVE" if decision == "APPROVED" else "REJECT", "finance_approval_rule_change", change_pk,
                 f"{'Approved' if decision == 'APPROVED' else 'Rejected'} the change {change['change_reference']}",
                 {"remarks": F._clean(remarks)})
        return _change_out(cur, user, _load_change(cur, change_pk), message)


@router.post("/approval-rule-changes/{change_pk}/approve", response_model=S.RuleChangeResponse)
def approve_change(change_pk: UUID, body: S.ApprovalDecision | None = None, user: UserContext = Depends(get_current_user),
                   conn=Depends(get_write_connection)):
    return _decide(change_pk, user, conn, "APPROVED", body.remarks if body else None)


@router.post("/approval-rule-changes/{change_pk}/reject", response_model=S.RuleChangeResponse)
def reject_change(change_pk: UUID, body: S.ApprovalDecision, user: UserContext = Depends(get_current_user),
                  conn=Depends(get_write_connection)):
    return _decide(change_pk, user, conn, "REJECTED", body.remarks)


@router.post("/approval-rule-changes/{change_pk}/withdraw", response_model=S.RuleChangeResponse)
def withdraw_change(change_pk: UUID, body: S.ApprovalDecision | None = None, user: UserContext = Depends(get_current_user),
                    conn=Depends(get_write_connection)):
    """The proposer takes an open proposal back."""
    with conn.cursor() as cur:
        change = _load_change(cur, change_pk, lock=True)
        if user.person_pk is None or str(change["proposed_by_person_pk"]) != str(user.person_pk):
            raise _forbidden("Only the person who proposed this change can withdraw it.")
        if change["status"] != "PROPOSED":
            raise F._invalid(f"This change is {change['status']}; only a proposal waiting for approval can be withdrawn.")
        F._update_row(cur, user, "finance_approval_rule_change", "finance_approval_rule_change_pk", change_pk,
                      {"status": "WITHDRAWN", "decided_by_person_pk": str(user.person_pk), "decided_at": _now(),
                       "decision_remarks": F._clean(body.remarks) if body else None})
        F._audit(cur, user, "STATUS_CHANGE", "finance_approval_rule_change", change_pk, f"Withdrew the change {change['change_reference']}", {})
        return _change_out(cur, user, _load_change(cur, change_pk), "Withdrawn.")
