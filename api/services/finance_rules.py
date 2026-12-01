"""
NSS ERP — Finance approval rules (SOL-FIN-006, owner approval 2026-11-30; owner decision 2026-12-01).

Finance decides only the FINANCIAL part of an approval: which seats approve, in what order, and whether the first may approve alone inside
the Treasurer's limit. That is DATA (nss.finance_approval_rule), not code. Everything about the seats themselves belongs to Governance and
is read from there, never stored or re-decided here: which posts a body has, who sits in a seat now, and who has been named to act on
behalf of an absent or vacant seat (``seat_service.live_seat_holder``: the acting delegate comes first). This module is the ONE place
that reads the rule rows and turns them into "who may act on this step right now":

  load_rule(cur, organization_pk, record_kind)  the organization's own current rows for that kind, else the default rows of its
                                                organization type, else None (the organization has no rule: the ordinary
                                                permission-based approval applies)
  resolve_step(cur, organization_pk, step)      the person Governance says sits (or acts) in the step's seat now, or None = the
                                                step waits until Governance fills the seat or names someone to act on its behalf
  holds_own_seat(cur, organization_pk, step, person_pk)
                                                True when the person sits (or acts) in the step's seat: used by the
                                                one-person-two-seats rule

The seat is read live at the moment of deciding; no permission and no super administrator can stand in for an empty seat. The body that
supplies a seat is found by body type: the organization's own body when it has one (a Sakha's Governing Body), else the NSS-wide body of
that type (the Kendra Governing Body, the Mahila Parichalana Mandali). Nothing here commits.
"""

from api.services import seat_service

RECORD_KINDS = ("ENTRY", "TRANSFER")

# Recorded on a step taken by the person Governance named to act on behalf of the seat (absent or vacant).
ACTING_COVER = "ACTING_COVER"

_RULE_COLUMNS = """
    r.finance_approval_rule_pk, r.step_no, r.position_code, bt.body_type_code, r.alone_within_limit, r.is_locked, r.source_kind,
    r.version_no, r.source_reference
"""
_RULE_FROM = """
      FROM nss.finance_approval_rule r
      JOIN nss.body_type_master bt ON bt.body_type_master_pk = r.body_type_master_pk
"""
_CURRENT = "r.record_kind = %s AND r.superseded_at IS NULL AND r.is_active = TRUE"


def _rows(cur, where: str, params: tuple) -> list[dict]:
    cur.execute("SELECT" + _RULE_COLUMNS + _RULE_FROM + " WHERE " + where + " ORDER BY r.step_no", params)
    cols = ("finance_approval_rule_pk", "step_no", "position_code", "body_type_code", "alone_within_limit", "is_locked", "source_kind",
            "version_no", "source_reference")
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def default_rule(cur, organization_type_pk, record_kind: str = "ENTRY") -> dict | None:
    """The level default of an organization TYPE (master_data pk) for *record_kind*, same shape as ``load_rule``."""
    steps = _rows(cur, "r.organization_pk IS NULL AND r.organization_type_master_data_pk = %s AND " + _CURRENT,
                  (str(organization_type_pk), record_kind))
    return {"origin": "DEFAULT", "record_kind": record_kind, "steps": steps} if steps else None


def load_rule(cur, organization_pk, record_kind: str = "ENTRY") -> dict | None:
    """
    The approval steps that govern *record_kind* for the organization: {"origin": "ORGANIZATION" | "DEFAULT", "record_kind", "steps": [...]}
    with each step {step_no, position_code, body_type_code, alone_within_limit, is_locked, source_kind, source_reference};
    None when neither the organization nor its type has a rule (the ordinary permission-based approval applies).
    """
    if organization_pk is None:
        return None
    org = str(organization_pk)
    for origin, where, params in (
        ("ORGANIZATION", "r.organization_pk = %s AND " + _CURRENT, (org, record_kind)),
        ("DEFAULT",
         "r.organization_pk IS NULL AND r.organization_type_master_data_pk = "
         "(SELECT o.organization_type_master_data_pk FROM nss.organization o WHERE o.organization_pk = %s) AND " + _CURRENT,
         (org, record_kind)),
    ):
        steps = _rows(cur, where, params)
        if steps:
            return {"origin": origin, "record_kind": record_kind, "steps": steps}
    return None


def step_of(rule: dict, stage: int) -> dict | None:
    return next((s for s in rule["steps"] if s["step_no"] == stage), None)


def body_for(cur, body_type_code: str, organization_pk) -> str | None:
    """The body that supplies the seats: the organization's own body of that type, else the NSS-wide body of that type."""
    return (seat_service.find_body_master_pk(cur, body_type_code, organization_pk)
            or seat_service.find_body_master_pk(cur, body_type_code, None))


def resolve_step(cur, organization_pk, step: dict) -> dict | None:
    """
    {person_pk, position_code, cover_reason} of who may take *step* now, or None (nobody: the step waits). Governance decides who that is:
    the person named to act on behalf of the seat when there is one (cover_reason ACTING_COVER), else the seat's holder.
    """
    body = body_for(cur, step["body_type_code"], organization_pk)
    if body is None:
        return None
    holder = seat_service.live_seat_holder(cur, body, step["position_code"])
    if holder:
        return {"person_pk": holder[0], "position_code": step["position_code"], "cover_reason": ACTING_COVER if holder[2] else None}
    return None


def holds_own_seat(cur, organization_pk, step: dict, person_pk) -> bool:
    """True when *person_pk* sits (substantive or acting on behalf) in the step's seat now."""
    body = body_for(cur, step["body_type_code"], organization_pk)
    if body is None:
        return False
    holder = seat_service.live_seat_holder(cur, body, step["position_code"])
    return bool(holder) and str(holder[0]) == str(person_pk)


def position_label(position_code: str) -> str:
    """'ASSISTANT_SECRETARY' -> 'Assistant Secretary' (for messages)."""
    return position_code.replace("_", " ").title()
