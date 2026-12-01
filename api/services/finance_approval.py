"""
NSS ERP — approval chain for Finance entries and transfers (owner decisions 2026-11-17, 2026-11-27, 2026-11-30; SOL-FIN-006).

ONE home for the rules that decide who may approve an entry or a transfer, so the endpoints, the member dashboard list and the tests
share a single implementation. Finance decides only the FINANCIAL part: WHICH seats approve and in which order, as DATA - the rows of
nss.finance_approval_rule (read by ``api/services/finance_rules.py``): an organization's own copy, else the default of its organization
type. Everything about the seats belongs to Governance and is read from there (owner decision 2026-12-01): which posts a body has, who
sits in a seat, and who has been named to act on behalf of an absent or vacant seat. An organization with no rule keeps the ordinary
permission-based approval. The Bye-Law disbursement controls of the Kendra and the central Mahila Sangha (finance_authority.py) are
separate and run after this.

The starting matrix (the Sakha's, which the rules below describe in detail; the Kendra and the central Mahila Sangha are Treasurer then
Secretary by the Bye-Law, other levels Treasurer then President):

  1. Every entry is booked under a FINANCE HEAD.
  2. INCOME on a head flagged ``skips_approval`` (Pranami, Parichaya Patra, Anumati Patra, subscription ...) needs NO approval:
     it posts when it is submitted.
  3. Every other entry is approved by the office-bearers SEATED on the Governing Body, in the order of the rule - for a Sakha:
       step 1  the TREASURER (always first);
       step 2  the PRESIDENT.
  4. The first step approves ALONE an EXPENSE up to the head's ``treasurer_limit``, else the Sakha's default limit
     (finance_approval_policy) - only where the rule's first step allows it (``alone_within_limit``: the Sakha's). A head with no limit
     and no default always needs every step. Income that needs approval (a head not flagged) always needs every step.
  5. Every EXPENSE is supported by bills (finance_transaction_bill) that add up to its amount; a reimbursement head
     (``requires_member``) must also name the member who paid.
  6. The authority is the SEAT Governance says is held at the moment of deciding (the person named to act on behalf counts), never a
     permission and never the super administrator, so there is no override; a seat nobody sits in or acts for - the Treasurer's included -
     blocks the entry until Governance fills it. The Treasurer may approve an entry they recorded themselves (it is their office's
     spending authority); a later step may not be approved by the person who recorded the entry, and a later approver must be a different
     person from an earlier one - EXCEPT that one person who holds BOTH seats approves once for both (owner 2026-11-27).
  7. TRANSFERS (owner 2026-11-27): a transfer is approved by the SENDING organization's seats, by the steps of its TRANSFER rule; the
     first step alone up to the Sakha's DEFAULT limit where the rule allows it. The receiving organization takes no part. See
     ``decide_transfer``.
  8. PAYMENTS (owner 2026-11-27) have no steps of their own: they follow their expense's approval. Only a payment for MORE than the
     approved entry, or for a DIFFERENT person, needs the Treasurer's note (``payment_note_problem``).

Every decision is a ``finance_approval_step`` row (who, in which office, when, and that they acted on behalf when Governance named them to) AND an audit event.
Nothing here commits.
"""

from decimal import Decimal

from fastapi import HTTPException, status

from api.helpers import SAKHA_LIKE_ORG_TYPES_SQL, log_audit
from api.services import finance_rules as R
from api.services import seat_service

BODY_TYPE = "SAKHA_GOVERNING_BODY"
TREASURER, PRESIDENT, SECRETARY = "TREASURER", "PRESIDENT", "SECRETARY"
STAGE_LABEL = {1: "Treasurer", 2: "President"}      # the Sakha's matrix; a step's label comes from the rule (``stage_label``)

# What an entry needs. The values are kept for the pages and the API: BOTH means EVERY step of the organization's rule (the Sakha's two,
# the Kendra's Treasurer then Secretary ...), TREASURER the first step alone (inside the Treasurer limit), NONE nothing.
REQUIRES_NONE = "NONE"
REQUIRES_TREASURER = "TREASURER"
REQUIRES_BOTH = "TREASURER_THEN_PRESIDENT"


def _invalid(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=detail)


def _forbidden(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=detail)


# ═══════════════════════════════════════════════════════════════════════
# Pure rules (no database)
# ═══════════════════════════════════════════════════════════════════════

def requirement(txn_type: str, amount: Decimal, skips_approval: bool, limit: Decimal | None, alone_ok: bool = True) -> str:
    """
    Which approvals an entry needs: NONE, TREASURER (the first step alone) or BOTH (every step of the rule). ``alone_ok`` is the rule's
    own flag on its first step (the Sakha's Treasurer may approve alone inside the limit; the Bye-Law levels do not use a limit).
    """
    if txn_type == "INCOME" and skips_approval:
        return REQUIRES_NONE
    if alone_ok and txn_type == "EXPENSE" and limit is not None and amount <= limit:
        return REQUIRES_TREASURER
    return REQUIRES_BOTH


def stages_for(required: str, total_steps: int = 2) -> list[int]:
    """The step numbers still to be taken for *required*; ``total_steps`` is how many steps the organization's rule has."""
    return {REQUIRES_NONE: [], REQUIRES_TREASURER: [1], REQUIRES_BOTH: list(range(1, total_steps + 1))}[required]


def stage_label(rule: dict | None, stage: int) -> str:
    """The name of the seat for *stage* in the rule ('Treasurer', 'Secretary' ...), for messages; the Sakha's names without a rule."""
    step = R.step_of(rule, stage) if rule else None
    return R.position_label(step["position_code"]) if step else STAGE_LABEL.get(stage, f"step {stage}")


def payment_note_problem(already_paid: Decimal, amount: Decimal, approved_amount: Decimal, entry_person_pk, payee_person_pk,
                         note: str | None) -> str | None:
    """
    A Sakha's payment follows the approval of its expense (owner 2026-11-27) - no steps of its own. Only when it is for MORE than the
    approved entry, or for a DIFFERENT person than the one the entry names, the Treasurer must give a note saying why. Returns what is
    wrong (None = fine): the note is missing. Pure; the caller applies it to a Sakha's payments only.
    """
    reasons = []
    if already_paid + amount > approved_amount:
        reasons.append(f"more than the approved amount ({already_paid + amount} against {approved_amount})")
    if entry_person_pk is not None and payee_person_pk is not None and str(entry_person_pk) != str(payee_person_pk):
        reasons.append("for a different person than the approved entry names")
    if reasons and not (note and note.strip()):
        return "This payment is " + " and ".join(reasons) + ": add a note saying why (deviation_note)."
    return None


def bills_problem(txn_type: str, amount: Decimal, bills_total: Decimal, bill_count: int) -> str | None:
    """Why the bills do not support this entry (None = fine). Only an EXPENSE needs bills."""
    if txn_type != "EXPENSE":
        return None
    if bill_count == 0:
        return "Every spend needs at least one bill: add the bill details before submitting."
    if bills_total != amount:
        return f"The bills add up to {bills_total:,.2f} but the spend is {amount:,.2f}; they must be equal."
    return None


# ═══════════════════════════════════════════════════════════════════════
# Which entries does the chain govern?
# ═══════════════════════════════════════════════════════════════════════

def is_sakha_org(cur, organization_pk) -> bool:
    """True for a Sakha Sangha / Sakha Asana. The Sakha-only rules (bills, the Treasurer's default limit, the seat-based finance
    administrators) use this; WHICH organizations the approval chain governs is decided by their rules (``is_chain_org``)."""
    if organization_pk is None:
        return False
    cur.execute(
        "SELECT 1 FROM nss.organization o JOIN nss.master_data md ON md.master_data_pk = o.organization_type_master_data_pk "
        f"WHERE o.organization_pk = %s AND md.value_code IN {SAKHA_LIKE_ORG_TYPES_SQL}",
        (str(organization_pk),),
    )
    return cur.fetchone() is not None


def is_chain_org(cur, organization_pk, record_kind: str = "ENTRY") -> bool:
    """True when the organization has an approval rule for *record_kind* (its own or its type's default, SOL-FIN-006): its records are
    approved by the seats the rule names. False = no rule, the ordinary permission-based approval applies."""
    return R.load_rule(cur, organization_pk, record_kind) is not None



def default_limit(cur, organization_pk) -> Decimal | None:
    cur.execute(
        "SELECT default_treasurer_limit FROM nss.finance_approval_policy WHERE organization_pk = %s AND is_active = TRUE",
        (str(organization_pk),),
    )
    row = cur.fetchone()
    return row[0] if row else None


def effective_limit(cur, head: dict, organization_pk) -> Decimal | None:
    """The amount the Treasurer may approve alone for this head: its own limit, else the Sakha default, else None."""
    if head.get("treasurer_limit") is not None:
        return head["treasurer_limit"]
    return default_limit(cur, organization_pk)


def _head(cur, head_pk) -> dict:
    cur.execute(
        "SELECT finance_head_pk, head_code, head_name, direction, skips_approval, treasurer_limit, requires_member "
        "FROM nss.finance_head WHERE finance_head_pk = %s",
        (str(head_pk),),
    )
    row = cur.fetchone()
    return dict(zip(("finance_head_pk", "head_code", "head_name", "direction", "skips_approval", "treasurer_limit", "requires_member"), row))


def bills_summary(cur, txn_pk) -> tuple[Decimal, int]:
    cur.execute(
        "SELECT COALESCE(SUM(amount), 0), COUNT(*) FROM nss.finance_transaction_bill WHERE financial_transaction_pk = %s AND is_active = TRUE",
        (str(txn_pk),),
    )
    total, count = cur.fetchone()
    return total, count


def submit_problems(cur, txn: dict, organization_pk) -> str | None:
    """What stops a Sakha entry from being SUBMITTED for approval (None = nothing): bills and, for a reimbursement, the member.
    The bills rule is the Sakha's own (owner 2026-11-17): other levels with an approval rule are not asked for bills."""
    if not is_sakha_org(cur, organization_pk):
        return None
    head = _head(cur, txn["finance_head_pk"])
    total, count = bills_summary(cur, txn["financial_transaction_pk"])
    problem = bills_problem(txn["transaction_type"], txn["amount"], total, count)
    if problem:
        return problem
    if head["requires_member"] and txn.get("person_pk") is None and txn.get("sangha_sevi_pk") is None:
        return f"{head['head_name']} repays a member: name the member who paid before submitting."
    return None


# ═══════════════════════════════════════════════════════════════════════
# Seats
# ═══════════════════════════════════════════════════════════════════════

def _body_pk(cur, organization_pk) -> str | None:
    return seat_service.find_body_master_pk(cur, BODY_TYPE, organization_pk)


def require_not_the_treasurer(cur, user, organization_pk, what: str) -> None:
    """
    Owner 2026-11-20: the seated (or acting) Treasurer of a Sakha may configure its finance (heads, contributions, events, accounts) but never the
    controls that bind THEMSELVES - their approval limit and a head's "needs no approval" flag - so they cannot loosen their own check. 403 when the
    caller holds the Treasurer seat of *organization_pk* (a Sakha); a no-op for any other caller or organization. By SEAT, like the approval chain
    itself: a Sakha admin who is not the Treasurer (the President / Secretary) sets these.
    """
    if organization_pk is None or getattr(user, "person_pk", None) is None:
        return
    body = _body_pk(cur, organization_pk)
    if body is None:
        return
    holder = seat_service.live_seat_holder(cur, body, TREASURER)
    if holder and str(holder[0]) == str(user.person_pk):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,
                            detail=f"The Treasurer cannot change {what}; the Sakha's President or Secretary sets it.")


FINANCE_OFFICES = (TREASURER, PRESIDENT, SECRETARY)


def office_sakhas(cur, person_pk) -> set[str]:
    """
    The Sakhas (organization_pks) whose Governing Body seats this person holds as TREASURER, PRESIDENT or SECRETARY right now - substantively
    or as acting cover (owner 2026-11-22: they are the finance administrators of their own Sakha, "they head the finance department", by seat).
    """
    if person_pk is None:
        return set()
    held: set[str] = set()
    for position in FINANCE_OFFICES:
        held |= seat_service.seat_body_pks_held(cur, person_pk, position)
    if not held:
        return set()
    cur.execute(
        """
        SELECT bm.organization_pk
          FROM nss.body_master bm
          JOIN nss.body_type_master bt ON bt.body_type_master_pk = bm.body_type_master_pk
         WHERE bm.body_master_pk = ANY(%s::uuid[]) AND bt.body_type_code = %s AND bm.organization_pk IS NOT NULL AND bm.is_active = TRUE
        """,
        (sorted(held), BODY_TYPE),
    )
    return {str(r[0]) for r in cur.fetchall()}


def approver_for_stage(cur, organization_pk, stage: int, record_kind: str = "ENTRY", rule: dict | None = None) -> dict | None:
    """
    Who may take *stage* right now: {person_pk, position_code, cover_reason} or None when nobody may (the step waits).
    Read from the organization's approval rule (SOL-FIN-006) and from Governance: the person sitting in the step's seat, or the person
    Governance named to act on its behalf (cover_reason ACTING_COVER).
    """
    rule = rule or R.load_rule(cur, organization_pk, record_kind)
    step = R.step_of(rule, stage) if rule else None
    return R.resolve_step(cur, organization_pk, step) if step else None


def holds_next_seat(cur, organization_pk, user, stage: int, record_kind: str = "ENTRY", rule: dict | None = None) -> bool:
    """True when the caller sits (or acts on behalf) in the seat of step *stage* now: one person holding both seats approves once
    for both (owner 2026-11-27)."""
    rule = rule or R.load_rule(cur, organization_pk, record_kind)
    step = R.step_of(rule, stage) if rule else None
    return step is not None and R.holds_own_seat(cur, organization_pk, step, user.person_pk)


# ═══════════════════════════════════════════════════════════════════════
# State of one entry
# ═══════════════════════════════════════════════════════════════════════

def _steps(cur, txn_pk) -> list[dict]:
    cur.execute(
        """
        SELECT s.step_no, s.position_code, s.decision, s.decided_at, s.remarks, s.cover_reason,
               s.decided_by_person_pk, NULLIF(TRIM(CONCAT_WS(' ', p.first_name, p.middle_name, p.last_name)), '') AS decided_by_name
          FROM nss.finance_approval_step s
          JOIN nss.person p ON p.person_pk = s.decided_by_person_pk
         WHERE s.financial_transaction_pk = %s AND s.is_active = TRUE
         ORDER BY s.step_no
        """,
        (str(txn_pk),),
    )
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def creator_person(cur, created_by_sangha_sevi_pk) -> str | None:
    if created_by_sangha_sevi_pk is None:
        return None
    cur.execute("SELECT person_pk FROM nss.sangha_sevi WHERE sangha_sevi_pk = %s", (str(created_by_sangha_sevi_pk),))
    row = cur.fetchone()
    return str(row[0]) if row else None


def _blocked_reason(rule: dict, stage: int) -> str:
    """Why nobody can take *stage*: nobody sits in its seat and nobody has been named to act on its behalf (Governance decides both)."""
    seat = R.position_label(R.step_of(rule, stage)["position_code"])
    return (f"The {seat} seat of this organization is vacant and nobody has been named to act on its behalf in Governance, "
            f"so nobody can approve yet.")


def state(cur, txn: dict, organization_pk) -> dict:
    """
    Where an entry stands in its organization's approval rule: what it needs, what is done, and who must act next. ``txn`` needs
    transaction_type, amount, status, finance_head_pk, financial_transaction_pk. Always safe to call; an entry of an organization
    with no approval rule reports applies=False.
    """
    out = {"applies": False, "requires": None, "limit": None, "steps": [], "next_stage": None, "next_position": None,
           "next_person_pk": None, "next_cover_reason": None, "complete": False, "blocked_reason": None, "total_steps": 0, "rule_seats": []}
    rule = R.load_rule(cur, organization_pk, "ENTRY")
    if rule is None:
        return out
    head = _head(cur, txn["finance_head_pk"])
    alone_ok = bool(R.step_of(rule, 1)["alone_within_limit"])
    limit = effective_limit(cur, head, organization_pk) if txn["transaction_type"] == "EXPENSE" and alone_ok else None
    required = requirement(txn["transaction_type"], txn["amount"], head["skips_approval"], limit, alone_ok)
    steps = _steps(cur, txn["financial_transaction_pk"])
    total = len(rule["steps"])
    out.update(applies=True, requires=required, limit=limit, steps=steps, total_steps=total, rule_seats=[s["position_code"] for s in rule["steps"]])
    needed = stages_for(required, total)
    done = {s["step_no"] for s in steps if s["decision"] == "APPROVED"}
    pending = [n for n in needed if n not in done]
    if not pending:
        out["complete"] = True
        return out
    stage = pending[0]
    who = approver_for_stage(cur, organization_pk, stage, rule=rule)
    out.update(next_stage=stage)
    if who is None:
        out["blocked_reason"] = _blocked_reason(rule, stage)
    else:
        out.update(next_position=who["position_code"], next_person_pk=who["person_pk"], next_cover_reason=who["cover_reason"])
    return out


# ═══════════════════════════════════════════════════════════════════════
# Deciding
# ═══════════════════════════════════════════════════════════════════════

def _audit(cur, user, action: str, txn: dict, summary: str, detail: dict) -> None:
    log_audit(
        cur, action=action, table_name="financial_transaction", record_pk=str(txn["financial_transaction_pk"]),
        actor_pk=user.actor_pk, actor_user_account_pk=str(user.user_account_pk), module="finance", summary=summary, detail=detail,
    )


def _insert_step(cur, table: str, fk_column: str, record_pk, stage: int, position: str, decision: str, user, remarks: str | None,
                 cover_reason: str | None):
    """ONE writer of an approval step row, for a transaction (finance_approval_step) and a transfer (finance_transfer_approval_step)."""
    cur.execute(
        f"""
        INSERT INTO nss.{table}
            ({fk_column}, step_no, position_code, decision, decided_by_person_pk, remarks, cover_reason, created_by_sangha_sevi_pk)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s) RETURNING {table}_pk
        """,
        (str(record_pk), stage, position, decision, str(user.person_pk), (remarks or "").strip() or None, cover_reason, user.actor_pk),
    )
    return cur.fetchone()[0]


def _apply(cur, user, organization_pk, st: dict, decision: str, remarks: str | None, *, table: str, fk_column: str, record_pk,
           record_kind: str, audit, extra_detail: dict | None = None) -> dict:
    """
    The part of a decision shared by entries and transfers: write the caller's step and, when they ALSO hold the own seat of the next
    required step(s), those steps too - one person in both seats approves once for both (owner 2026-11-27; cover never counts).
    Returns {"final": "APPROVED" | "REJECTED" | None, "step_pk", "stage", "position"} (stage / position = the LAST step recorded).
    """
    stage, position = st["next_stage"], st["next_position"]
    step_pk = _insert_step(cur, table, fk_column, record_pk, stage, position, decision, user, remarks, st["next_cover_reason"])
    needed = stages_for(st["requires"], st.get("total_steps", 2))
    cascaded: list[int] = []
    if decision == "APPROVED":
        nxt = stage + 1
        while nxt in needed and holds_next_seat(cur, organization_pk, user, nxt, record_kind):
            second = approver_for_stage(cur, organization_pk, nxt, record_kind)
            _insert_step(cur, table, fk_column, record_pk, nxt, second["position_code"], "APPROVED", user, remarks, second["cover_reason"])
            cascaded.append(nxt)
            nxt += 1
    detail = {"step_no": stage, "position": position, "decision": decision, "cover_reason": st["next_cover_reason"],
              "remarks": (remarks or "").strip() or None, "requires": st["requires"], "also_second_seat": bool(cascaded),
              **(extra_detail or {})}
    audit("APPROVE" if decision == "APPROVED" else "REJECT", position, stage, detail)
    final = None
    last_stage = cascaded[-1] if cascaded else stage
    if decision == "REJECTED":
        final = "REJECTED"
    elif last_stage == needed[-1]:
        final = "APPROVED"
    if cascaded:
        position = second["position_code"]
    return {"final": final, "step_pk": str(step_pk), "stage": last_stage, "position": position}


def _check_turn(cur, user, st: dict, rule_label: str, maker: str | None, record_word: str) -> None:
    """The refusals every decision shares: nobody seated, not the caller's turn, the maker-checker rules for later steps."""
    stage = st["next_stage"]
    if st["next_person_pk"] is None:
        raise _invalid(st["blocked_reason"])
    if str(user.person_pk) != str(st["next_person_pk"]):
        raise _forbidden(f"Only the {R.position_label(st['next_position'])} of {rule_label} (the person now holding that seat) can take this step.")
    if stage >= 2:
        if maker is not None and maker == str(user.person_pk):
            raise _forbidden(f"You recorded this {record_word}, so another office-bearer must give this approval.")
        if any(str(s["decided_by_person_pk"]) == str(user.person_pk) for s in st["steps"] if s["decision"] == "APPROVED"):
            raise _forbidden("The second approval must come from a different person than the first.")


def decide(cur, user, txn: dict, organization_pk, decision: str, remarks: str | None) -> dict:
    """
    Record the caller's APPROVE / REJECT of the next step. Returns {"final": "APPROVED" | "REJECTED" | None, ...}:
    "APPROVED" means that was the last required step (the caller then posts the entry), None that one more step is due.
    Raises 403 when the caller is not the person who may act now, 422 when the entry is not waiting for this.
    """
    if txn["status"] != "PENDING_APPROVAL":
        raise _invalid(f"The entry is {txn['status']}; only an entry waiting for approval can be decided.")
    st = state(cur, txn, organization_pk)
    if not st["applies"]:
        raise _invalid("This entry is not governed by an approval rule.")
    if st["requires"] == REQUIRES_NONE:
        raise _invalid("This entry needs no approval.")
    if st["complete"]:
        raise _invalid("This entry has already been approved.")
    problem = submit_problems(cur, txn, organization_pk)
    if problem and decision == "APPROVED":
        raise _invalid(problem)
    maker = creator_person(cur, txn.get("created_by_sangha_sevi_pk"))
    _check_turn(cur, user, st, "this organization", maker, "entry")
    if decision == "REJECTED" and not (remarks and remarks.strip()):
        raise _invalid("A rejection needs a reason.")
    stage = st["next_stage"]

    def audit(action, position, step_no, detail):
        detail["treasurer_recorded_it"] = bool(maker and maker == str(user.person_pk) and step_no == 1)
        _audit(cur, user, action, txn, f"{R.position_label(position)} {decision.lower()} {txn['transaction_reference']} (step {step_no})", detail)

    return _apply(cur, user, organization_pk, st, decision, remarks, table="finance_approval_step", fk_column="financial_transaction_pk",
                  record_pk=txn["financial_transaction_pk"], record_kind="ENTRY", audit=audit)


# ═══════════════════════════════════════════════════════════════════════
# Transfers (owner 2026-11-27)
# ═══════════════════════════════════════════════════════════════════════
# A transfer is approved by the SENDING organization's seats, by the steps of that organization's TRANSFER rule (SOL-FIN-006): for a
# Sakha the Treasurer then the President, for the Kendra and the central Mahila Sangha the Treasurer then the Secretary. The first step
# alone up to the Sakha's DEFAULT Treasurer limit where the rule allows it. The receiving organization takes no part. One person holding
# both seats approves once for both.

def transfer_requirement(amount: Decimal, limit: Decimal | None, alone_ok: bool = True) -> str:
    return REQUIRES_TREASURER if alone_ok and limit is not None and amount <= limit else REQUIRES_BOTH


def transfer_steps(cur, transfer_pk) -> list[dict]:
    cur.execute(
        """
        SELECT s.step_no, s.position_code, s.decision, s.decided_at, s.remarks, s.cover_reason,
               s.decided_by_person_pk, NULLIF(TRIM(CONCAT_WS(' ', p.first_name, p.middle_name, p.last_name)), '') AS decided_by_name
          FROM nss.finance_transfer_approval_step s
          JOIN nss.person p ON p.person_pk = s.decided_by_person_pk
         WHERE s.financial_transfer_pk = %s AND s.is_active = TRUE
         ORDER BY s.step_no
        """,
        (str(transfer_pk),),
    )
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def transfer_state(cur, transfer: dict, organization_pk) -> dict:
    """Where a transfer stands in the SENDING organization's rule; ``applies`` is False when that organization has no TRANSFER rule."""
    out = {"applies": False, "requires": None, "limit": None, "steps": [], "next_stage": None, "next_position": None,
           "next_person_pk": None, "next_cover_reason": None, "complete": False, "blocked_reason": None, "total_steps": 0, "rule_seats": []}
    rule = R.load_rule(cur, organization_pk, "TRANSFER")
    if rule is None:
        return out
    alone_ok = bool(R.step_of(rule, 1)["alone_within_limit"])
    limit = default_limit(cur, organization_pk) if alone_ok else None
    required = transfer_requirement(transfer["amount"], limit, alone_ok)
    steps = transfer_steps(cur, transfer["financial_transfer_pk"])
    total = len(rule["steps"])
    out.update(applies=True, requires=required, limit=limit, steps=steps, total_steps=total, rule_seats=[s["position_code"] for s in rule["steps"]])
    pending = [n for n in stages_for(required, total) if n not in {s["step_no"] for s in steps if s["decision"] == "APPROVED"}]
    if not pending:
        out["complete"] = True
        return out
    stage = pending[0]
    who = approver_for_stage(cur, organization_pk, stage, "TRANSFER", rule)
    out.update(next_stage=stage)
    if who is None:
        out["blocked_reason"] = _blocked_reason(rule, stage).replace("this organization", "the sending organization")
    else:
        out.update(next_position=who["position_code"], next_person_pk=who["person_pk"], next_cover_reason=who["cover_reason"])
    return out


def decide_transfer(cur, user, transfer: dict, organization_pk, decision: str, remarks: str | None) -> dict:
    """APPROVE / REJECT the next step of a transfer. Same contract as ``decide``: {"final": APPROVED | REJECTED | None, ...}."""
    if transfer["status"] != "PENDING_APPROVAL":
        raise _invalid(f"The transfer is {transfer['status']}; only a transfer waiting for approval can be decided.")
    st = transfer_state(cur, transfer, organization_pk)
    if not st["applies"]:
        raise _invalid("This transfer is not governed by an approval rule.")
    if st["complete"]:
        raise _invalid("This transfer has already been approved.")
    maker = creator_person(cur, transfer.get("created_by_sangha_sevi_pk"))
    _check_turn(cur, user, st, "the sending organization", maker, "transfer")
    if decision == "REJECTED" and not (remarks and remarks.strip()):
        raise _invalid("A rejection needs a reason.")

    def audit(action, position, step_no, detail):
        log_audit(
            cur, action=action, table_name="financial_transfer", record_pk=str(transfer["financial_transfer_pk"]), actor_pk=user.actor_pk,
            actor_user_account_pk=str(user.user_account_pk), module="finance",
            summary=f"{R.position_label(position)} {decision.lower()} {transfer['transfer_reference']} (step {step_no})", detail=detail,
        )

    return _apply(cur, user, organization_pk, st, decision, remarks, table="finance_transfer_approval_step", fk_column="financial_transfer_pk",
                  record_pk=transfer["financial_transfer_pk"], record_kind="TRANSFER", audit=audit)
