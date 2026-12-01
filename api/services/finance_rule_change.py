"""
NSS ERP — changing the Finance approval rules (SOL-FIN-006 sections 9 and 10, owner approval 2026-11-30; owner decision 2026-12-01).

The rules of ``finance_approval.py`` are rows (nss.finance_approval_rule). This module holds the rules about CHANGING them:

  * WHO may propose and who must approve. An organization's own copy: proposed by that organization's President or its administrator,
    approved by that organization's President (a President's own proposal is an approval). A level default (an organization type):
    proposed by the NSS ERP Administrator, approved by the Kendra President. The approver is a SEAT read from Governance, never a permission.
  * WHAT a proposal may contain (``validate_steps``): contiguous steps from 1, a different seat at each step, real seats that are posts of
    the Governing Body (Governance's own composition, passed in - Finance does not keep a list of posts), the Treasurer always first, and
    the locks - a row taken from the Bye-Law (is_locked) can never be changed by anyone.
  * HOW an approved change takes effect (``apply_steps``): the current rows of that target and record kind are superseded, never deleted,
    and the new version's rows are written. Rows that did not change keep their source label and lock.

Finance decides only the order of the steps. Who sits in a seat, who acts on its behalf and which posts a body has are Governance's
decisions and are read from there. Nothing here commits.
"""

from fastapi import HTTPException, status

from api.services import finance_rules as R
from api.services import seat_service

MAX_STEPS = 5
KENDRA_BODY_TYPE = "KENDRA_GOVERNING_BODY"
TREASURER = "TREASURER"


def _invalid(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=detail)


def _forbidden(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=detail)


# ═══════════════════════════════════════════════════════════════════════
# What a proposal may contain
# ═══════════════════════════════════════════════════════════════════════

def normalise(steps: list[dict]) -> list[dict]:
    """The proposal as plain dicts in step order: {step_no, position_code, body_type_code, alone_within_limit}."""
    out = [{"step_no": int(s["step_no"]), "position_code": s["position_code"], "body_type_code": s["body_type_code"],
            "alone_within_limit": bool(s.get("alone_within_limit", False))} for s in steps]
    return sorted(out, key=lambda s: s["step_no"])


def shape_problem(steps: list[dict]) -> str | None:
    """Pure: what is wrong with the SHAPE of the steps (None = fine)."""
    if not 1 <= len(steps) <= MAX_STEPS:
        return f"A rule has between 1 and {MAX_STEPS} steps."
    if [s["step_no"] for s in steps] != list(range(1, len(steps) + 1)):
        return "The steps must be numbered 1, 2, 3 ... without gaps."
    if any(not s["position_code"] or not s["position_code"].strip() for s in steps):
        return "Every step needs a seat."
    seats = [s["position_code"] for s in steps]
    if len(set(seats)) != len(seats):
        return "Each step must be approved by a different seat: the same seat cannot approve twice."
    return None


def treasurer_problem(steps: list[dict]) -> str | None:
    """Pure: the Treasurer is always the first step."""
    return None if steps[0]["position_code"] == TREASURER else "The first step is always the Treasurer's."


def lock_problem(steps: list[dict], baseline: list[dict]) -> str | None:
    """Pure: a row taken from the Bye-Law (is_locked) can never change - same step, seat, body and flag (By-Law Supremacy)."""
    for b in baseline:
        if not b.get("is_locked"):
            continue
        new = next((s for s in steps if s["step_no"] == b["step_no"]), None)
        same = (new is not None and new["position_code"] == b["position_code"] and new["body_type_code"] == b["body_type_code"]
                and new["alone_within_limit"] == bool(b["alone_within_limit"]))
        if not same:
            return (f"Step {b['step_no']} ({R.position_label(b['position_code'])}) comes from the Bye-Law"
                    f"{' - ' + b['source_reference'] if b.get('source_reference') else ''} and cannot be changed.")
    return None


def unchanged(steps: list[dict], baseline: list[dict]) -> bool:
    """Pure: True when the proposal equals the current rule (nothing to change)."""
    def key(s):
        return (s["step_no"], s["position_code"], s["body_type_code"], bool(s["alone_within_limit"]))
    return sorted(map(key, steps)) == sorted(map(key, baseline))


def seat_problem(steps: list[dict], allowed: dict[str, set[str]] | None) -> str | None:
    """
    Pure: every seat must be a post of the Governing Body that supplies it - Governance's own composition (``allowed``: body type code ->
    position codes, e.g. a Sakha's President, Secretary and Treasurer; the Kendra's posts are not a Sakha's). ``None`` skips the check.
    """
    if allowed is None:
        return None
    for s in steps:
        posts = allowed.get(s["body_type_code"])
        if posts is not None and s["position_code"] not in posts:
            return (f"Step {s['step_no']}: {R.position_label(s['position_code'])} is not a post of the {R.position_label(s['body_type_code'])}. "
                    f"Choose one of: {', '.join(R.position_label(p) for p in sorted(posts))}.")
    return None


def validate_steps(cur, steps: list[dict], baseline: list[dict], allowed: dict[str, set[str]] | None = None) -> list[dict]:
    """Normalise and check a proposal against its baseline (the rule it would replace). Returns the normalised steps; raises 422."""
    steps = normalise(steps)
    for problem in (shape_problem(steps), seat_problem(steps, allowed) if steps else None,
                    treasurer_problem(steps) if steps else None, lock_problem(steps, baseline)):
        if problem:
            raise _invalid(problem)
    if unchanged(steps, baseline):
        raise _invalid("This is the rule already in force: there is nothing to change.")
    positions = {s["position_code"] for s in steps}
    cur.execute("SELECT position_code FROM nss.position_master WHERE position_code = ANY(%s) AND is_active = TRUE", (sorted(positions),))
    unknown = positions - {r[0] for r in cur.fetchall()}
    if unknown:
        raise _invalid(f"Unknown seat(s): {', '.join(sorted(unknown))}.")
    bodies = {s["body_type_code"] for s in steps}
    cur.execute("SELECT body_type_code FROM nss.body_type_master WHERE body_type_code = ANY(%s)", (sorted(bodies),))
    missing = bodies - {r[0] for r in cur.fetchall()}
    if missing:
        raise _invalid(f"Unknown Governing Body type(s): {', '.join(sorted(missing))}.")
    return steps


# ═══════════════════════════════════════════════════════════════════════
# Who may propose and who must approve (read from Governance)
# ═══════════════════════════════════════════════════════════════════════

def president_of_organization(cur, organization_pk, steps: list[dict]) -> str | None:
    """The person now in the PRESIDENT seat of the body that supplies this organization's approvers (None when nobody sits there)."""
    body = R.body_for(cur, steps[0]["body_type_code"], organization_pk)
    holder = seat_service.live_seat_holder(cur, body, "PRESIDENT") if body else None
    return str(holder[0]) if holder else None


def kendra_president(cur) -> str | None:
    body = seat_service.find_body_master_pk(cur, KENDRA_BODY_TYPE, None)
    holder = seat_service.live_seat_holder(cur, body, "PRESIDENT") if body else None
    return str(holder[0]) if holder else None


def approver_for(cur, change: dict, baseline_steps: list[dict]) -> str | None:
    """The person who must approve *change*: the organization's President, or for a level default the Kendra President."""
    if change.get("organization_pk"):
        return president_of_organization(cur, change["organization_pk"], baseline_steps)
    return kendra_president(cur)


# ═══════════════════════════════════════════════════════════════════════
# Taking effect
# ═══════════════════════════════════════════════════════════════════════

def apply_steps(cur, user, *, organization_pk, organization_type_pk, record_kind: str, steps: list[dict], baseline: list[dict]) -> int:
    """
    Supersede the current rows of the target + record kind and write the new version. A step that keeps its seat and body keeps its
    source label, clause and lock; a changed or new step is an OWNER_RULE row. Returns the new version number.
    """
    where = ("organization_pk = %s" if organization_pk else "organization_pk IS NULL AND organization_type_master_data_pk = %s")
    key = str(organization_pk or organization_type_pk)
    cur.execute(f"SELECT COALESCE(MAX(version_no), 0) FROM nss.finance_approval_rule WHERE {where} AND record_kind = %s", (key, record_kind))
    version = cur.fetchone()[0] + 1
    cur.execute(
        f"UPDATE nss.finance_approval_rule SET superseded_at = CURRENT_TIMESTAMP, updated_at = CURRENT_TIMESTAMP, "
        f"updated_by_sangha_sevi_pk = %s WHERE {where} AND record_kind = %s AND superseded_at IS NULL AND is_active = TRUE",
        (user.actor_pk, key, record_kind),
    )
    by_no = {b["step_no"]: b for b in baseline}
    for s in steps:
        old = by_no.get(s["step_no"])
        same_seat = old is not None and old["position_code"] == s["position_code"] and old["body_type_code"] == s["body_type_code"]
        source_kind = old["source_kind"] if same_seat else "OWNER_RULE"
        reference = old.get("source_reference") if same_seat else None
        locked = bool(old["is_locked"]) if same_seat else False
        cur.execute(
            """
            INSERT INTO nss.finance_approval_rule
                (organization_type_master_data_pk, organization_pk, record_kind, step_no, position_code, body_type_master_pk,
                 alone_within_limit, source_kind, source_reference, is_locked, version_no, created_by_sangha_sevi_pk)
            SELECT %s, %s, %s, %s, %s, bt.body_type_master_pk, %s, %s, %s, %s, %s, %s
              FROM nss.body_type_master bt WHERE bt.body_type_code = %s
            """,
            (None if organization_pk else str(organization_type_pk), str(organization_pk) if organization_pk else None, record_kind,
             s["step_no"], s["position_code"], s["alone_within_limit"], source_kind, reference, locked, version, user.actor_pk,
             s["body_type_code"]),
        )
    return version
