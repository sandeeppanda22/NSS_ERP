"""
NSS ERP — governance meetings: the rules (SOL-GOV-006, FROZEN 14-12-2026).

ONE place for every meeting rule, so the meetings router (api/routers/governance_meetings.py), the Finance budget / audit
steps that name a meeting (api/routers/finance_budget.py, finance_audit.py) and the tests can never disagree. A meeting is
a Governance record, never an event (SOL-MOD21-006 §19).

Two halves:
  * pure functions (no database) - statuses and moves, who presides (shown, never asked), the quorum and the
    four-a-year figures (information only), which meeting a Finance step needs; tested DB-free in
    tests/api/test_meeting_service.py;
  * SQL helpers that take a cursor - loading a meeting, the convening body and its seated Secretary, who is a member of
    a meeting, creating / holding / recording, decisions, history, and the Finance link.

Who acts (rule M-1): the SEATED Secretary of the convening body (substantive or acting, read live from Governance;
api/services/seat_service.py) - no permission and no administrator login stands in for the seat. The convening body is
the meeting's own body; for a combined meeting the Kendra Governing Body (C(i)(1)(a)); for the Kendra's General Body the
Kendra Governing Body (C(i)(5)(a)); for the Mahila General Body the central Mahila Parichalana Mandali (MS-6(i)(f), owner
rule for the rest). A member of the meeting (M-8, M-10) reads its agenda, minutes and decisions and may be given a
decision; an administrator who is not a member sees its date, status and attendance count only (M-8a).

The database backstops the cheap rules (ddl/08_governance/20_governance_meeting_guards.sql); this module enforces them
first, with readable messages. The numbers GM<n> / GMD<n> come from next_id() (owner 14-12-2026: "all the numbering
should be automated"). Nothing here commits.
"""

from __future__ import annotations

from datetime import date

from api.helpers import get_kendra_organization_pk, log_audit, next_id
from api.services import seat_service
from api.services.event_service import conflict, forbidden, invalid, one, rows, today_ist
from api.services.finance_authority import central_mahila_organization
from api.services.local_mahila_service import is_female
from api.services.rbac_service import UserContext, org_in_scope

# ── Frozen vocabularies (parity-tested against the DDL CHECKs) ─────────────

KINDS = ("BODY", "COMBINED", "GENERAL_BODY", "MAHILA_GENERAL_BODY")
GENERAL_KINDS = frozenset({"GENERAL_BODY", "MAHILA_GENERAL_BODY"})
STATUSES = ("SCHEDULED", "HELD", "CANCELLED")
FINAL = frozenset({"HELD", "CANCELLED"})
DECISION_STATUSES = ("OPEN", "DONE")
HISTORY_ACTIONS = ("SCHEDULED", "RESCHEDULED", "CHANGED", "CANCELLED", "HELD", "MINUTES_RECORDED", "MINUTES_CORRECTED")
NOTICE_ACTIONS = ("SCHEDULED", "RESCHEDULED", "CANCELLED")          # §10: the members' in-app notices

SECRETARY = "SECRETARY"
KENDRA_GB = "KENDRA_GOVERNING_BODY"
ADVISORY_BOARD = "ADVISORY_BOARD"
MAHILA_GB = "MAHILA_PARICHALANA_MANDALI"

# Information only (M-7), never blocks, never invented for another body.
QUORUM = {KENDRA_GB: 5}                                            # REF-003-C(i)(1)(e)
MIN_PER_YEAR = {KENDRA_GB: 4, ADVISORY_BOARD: 4, "GENERAL_BODY": 1}  # C(i)(1)(e), D(b)(i), E[b]

NOTICE_LOOKBACK_DAYS = 90
MAX_NOTICES = 50

# Who presides (§2) - SHOWN on the meeting, never an approval step (M-2). Bye-Law where it says so, else the owner rule.
_PRESIDES = {
    KENDRA_GB: ("The President of the Governing Body (the Vice-President in the President's absence)", "REF-003-C(i)(3)(a), C(i)(4)"),
    ADVISORY_BOARD: ("The President of the Advisory Board", "REF-003-D(c)"),
    MAHILA_GB: ("The President (the Vice-President in her absence)", "REF-MS-6(iii)(a), MS-6(v)"),
}


def presiding(kind: str, body_type_code: str | None) -> dict:
    """{who, basis} - who presides over this meeting, and on what authority."""
    if kind == "COMBINED":
        who, basis = "The President of the Governing Body", "REF-003-D(c)"
    elif kind == "GENERAL_BODY":
        who, basis = "The President of the Governing Body of the Kendra Sangha", "REF-003-E[b]"
    elif kind == "MAHILA_GENERAL_BODY":
        who, basis = "The President of the Mahila Sangha", "REF-MS-6(iii)(a)"
    elif body_type_code in _PRESIDES:
        who, basis = _PRESIDES[body_type_code]
    else:
        who, basis = "The President of the body", "Owner rule (the Bye-Law is silent)"
    return {"who": who, "basis": basis}


def quorum(body_type_code: str | None, kind: str, present_count: int) -> dict | None:
    """{needed, present, met} for a body with a Bye-Law quorum (only the Kendra Governing Body), else None."""
    needed = QUORUM.get(body_type_code) if kind == "BODY" else None
    if needed is None:
        return None
    return {"needed": needed, "present": present_count, "met": present_count >= needed}


def financial_year_of(d: date) -> tuple[date, date]:
    """01 April - 31 March, the year d falls in."""
    start = date(d.year if d.month >= 4 else d.year - 1, 4, 1)
    return start, date(start.year + 1, 3, 31)


def frequency_key(kind: str, body_type_code: str | None) -> str | None:
    return "GENERAL_BODY" if kind == "GENERAL_BODY" else (body_type_code if kind == "BODY" else None)


def require_status(meeting: dict, allowed: tuple[str, ...], action: str) -> None:
    if meeting["status"] not in allowed:
        raise invalid(f"This meeting is {meeting['status'].lower()}: {action} is not possible now.")


def check_held_date(meeting_date: date, today: date) -> None:
    if meeting_date > today:
        raise invalid("A meeting is recorded as held only on or after its date.")


def check_not_future(d: date, today: date, label: str) -> None:
    if d > today:
        raise invalid(f"{label} cannot be in the future.")


def check_times(start_time, end_time) -> None:
    if start_time and end_time and end_time <= start_time:
        raise invalid("A meeting must end after it starts.")


def require_text(value: str | None, label: str) -> str:
    text = (value or "").strip()
    if not text:
        raise invalid(f"{label} is required.")
    return text


# ── Which meeting a Finance step needs (M-17) ─────────────────────────────
# purpose -> (meeting kind, body type of the convening body or None). The Kendra's bodies and the central Mahila
# Sangha's Governing Body are NSS-wide rows (organization NULL).
STEP_MEETINGS = {
    "KENDRA_GOVERNING_BODY": ("BODY", KENDRA_GB),
    "COMBINED": ("COMBINED", None),
    "GENERAL_BODY": ("GENERAL_BODY", None),
    "MAHILA_GOVERNING_BODY": ("BODY", MAHILA_GB),
    "MAHILA_GENERAL_BODY": ("MAHILA_GENERAL_BODY", None),
}
_STEP_LABEL = {
    "KENDRA_GOVERNING_BODY": "a meeting of the Kendra Governing Body",
    "COMBINED": "the combined meeting of the Governing Body and the Advisory Board",
    "GENERAL_BODY": "a meeting of the General Body of the Kendra Sangha",
    "MAHILA_GOVERNING_BODY": "a meeting of the Mahila Sangha's Governing Body",
    "MAHILA_GENERAL_BODY": "a meeting of the Mahila Sangha's General Body",
}


def step_label(purpose: str) -> str:
    return _STEP_LABEL[purpose]


def meeting_fits(meeting: dict, purpose: str) -> str | None:
    """None when *meeting* is the kind of meeting the step needs, else why not (pure; *meeting* as load() returns it)."""
    kind, body_type = STEP_MEETINGS[purpose]
    convening = meeting.get("convening_body") or {}
    if meeting["meeting_kind"] != kind:
        return f"This step happens in {_STEP_LABEL[purpose]}; {meeting['meeting_id']} is not one."
    if body_type is not None and (convening.get("body_type_code") != body_type or convening.get("organization_pk") is not None):
        return f"This step happens in {_STEP_LABEL[purpose]}; {meeting['meeting_id']} is a meeting of another body."
    if meeting["status"] != "HELD":
        return f"{meeting['meeting_id']} has not been held yet: record it as held first."
    return None


# ═══════════════════════════════════════════════════════════════════════
# SQL helpers
# ═══════════════════════════════════════════════════════════════════════

_MEETING_SELECT = """
    SELECT m.governance_meeting_pk, m.meeting_id, m.meeting_kind, m.organization_pk, o.organization_name,
           m.meeting_date, m.start_time, m.end_time, m.event_location_pk, l.location_name, m.place_text,
           m.event_pk, e.event_id, e.event_name, m.agenda, m.status, m.held_at, m.cancelled_at, m.cancellation_reason,
           m.minutes_text, m.minutes_recorded_on, m.created_at,
           (SELECT COUNT(*) FROM nss.governance_meeting_attendance a
             WHERE a.governance_meeting_pk = m.governance_meeting_pk AND a.is_active = TRUE) AS attendance_count
      FROM nss.governance_meeting m
      LEFT JOIN nss.organization o ON o.organization_pk = m.organization_pk
      LEFT JOIN nss.event_location l ON l.event_location_pk = m.event_location_pk
      LEFT JOIN nss.event e ON e.event_pk = m.event_pk
     WHERE m.is_active = TRUE
"""

_BODIES_SQL = """
    SELECT mb.governance_meeting_pk, mb.body_master_pk, bm.body_name, bt.body_type_code, bt.body_type_name, bm.organization_pk,
           mb.is_convening
      FROM nss.governance_meeting_body mb
      JOIN nss.body_master bm ON bm.body_master_pk = mb.body_master_pk
      JOIN nss.body_type_master bt ON bt.body_type_master_pk = bm.body_type_master_pk
     WHERE mb.is_active = TRUE AND mb.governance_meeting_pk = ANY(%s::uuid[])
     ORDER BY mb.is_convening DESC, bm.body_name
"""


def attach_bodies(cur, meetings: list[dict]) -> list[dict]:
    """Add bodies / convening_body to each meeting; for a General Body meeting, the convening body is the Kendra Governing
    Body or the central Mahila Governing Body (it has no body rows of its own)."""
    if not meetings:
        return meetings
    cur.execute(_BODIES_SQL, ([str(m["governance_meeting_pk"]) for m in meetings],))
    by_meeting: dict[str, list] = {}
    for b in rows(cur):
        by_meeting.setdefault(str(b.pop("governance_meeting_pk")), []).append(b)
    general = {}
    for kind, body_type in (("GENERAL_BODY", KENDRA_GB), ("MAHILA_GENERAL_BODY", MAHILA_GB)):
        if any(m["meeting_kind"] == kind for m in meetings):
            general[kind] = nss_wide_body(cur, body_type)
    for m in meetings:
        m["bodies"] = by_meeting.get(str(m["governance_meeting_pk"]), [])
        m["convening_body"] = next((b for b in m["bodies"] if b["is_convening"]), None) or general.get(m["meeting_kind"])
    return meetings


def nss_wide_body(cur, body_type_code: str) -> dict | None:
    cur.execute(
        """
        SELECT bm.body_master_pk, bm.body_name, bt.body_type_code, bt.body_type_name, bm.organization_pk, TRUE AS is_convening
          FROM nss.body_master bm JOIN nss.body_type_master bt ON bt.body_type_master_pk = bm.body_type_master_pk
         WHERE bt.body_type_code = %s AND bm.organization_pk IS NULL AND bm.is_active = TRUE
         LIMIT 1
        """,
        (body_type_code,),
    )
    return one(cur)


def load(cur, meeting_pk, *, lock: bool = False) -> dict:
    cur.execute(_MEETING_SELECT + " AND m.governance_meeting_pk = %s" + (" FOR UPDATE OF m" if lock else ""), (str(meeting_pk),))
    meeting = one(cur)
    if meeting is None:
        raise _not_found("Meeting not found.")
    return attach_bodies(cur, [meeting])[0]


def list_meetings(cur, where: str, params: list, *, limit: int = 200) -> list[dict]:
    cur.execute(_MEETING_SELECT + f" AND {where} ORDER BY m.meeting_date DESC, m.meeting_id DESC LIMIT %s", [*params, limit])
    return attach_bodies(cur, rows(cur))


def _not_found(message: str):
    from fastapi import HTTPException, status
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=message)


# ── Who acts, who is a member, who may look ────────────────────────────────

def convening_body_pk(meeting: dict) -> str | None:
    body = meeting.get("convening_body")
    return str(body["body_master_pk"]) if body else None


def is_secretary(cur, user: UserContext, body_pk) -> bool:
    return body_pk is not None and seat_service.person_holds_seat(cur, body_pk, user.person_pk, SECRETARY)


def require_secretary(cur, user: UserContext, body_pk, body_name: str) -> None:
    """Rule M-1: only the seated Secretary of the convening body acts. Rule M-3: a body with no Secretary seated is refused
    plainly (the owner says it does not happen in practice; no stand-in is invented)."""
    if body_pk is None:
        raise invalid("This meeting has no convening body on record.")
    if seat_service.live_seat_holder(cur, body_pk, SECRETARY) is None:
        raise invalid(f"{body_name} has no Secretary seated; seat one in Governance first.")
    if not is_secretary(cur, user, body_pk):
        raise forbidden(f"Only the Secretary of {body_name} schedules and records its meetings.")


def body_member_pks(cur, meeting: dict) -> set[str]:
    """Sangha Sevi pks seated on the meeting's body / bodies (a body or combined meeting only)."""
    return {sv for _, sv, _, _ in seat_service.seated_members(cur, [b["body_master_pk"] for b in meeting["bodies"]])}


# A General Body member of the Kendra Sangha (REF-003-E[a]): an active Sangha Sevi (alias ss) holding a Parichaya Patra
# valid on %(on)s. The ONE definition: membership checks, notices and the register's member search all use it.
VALID_PARICHAYA_SQL = """EXISTS (SELECT 1 FROM nss.parichaya_patra pp
                    WHERE pp.sangha_sevi_pk = ss.sangha_sevi_pk AND pp.status = 'ACTIVE'
                      AND pp.valid_from <= %(on)s AND pp.valid_to >= %(on)s)"""
GENERAL_BODY_SQL = f"""
    SELECT ss.sangha_sevi_pk FROM nss.sangha_sevi ss
     WHERE ss.is_active = TRUE AND ss.sangha_sevi_pk = ANY(%(pks)s::uuid[])
       AND {VALID_PARICHAYA_SQL}
"""


def members_among(cur, meeting: dict, sangha_sevi_pks) -> set[str]:
    """Which of these members belong to the meeting: seated on its body / bodies (M-8, M-13); for the Kendra's General
    Body an active Sangha Sevi holding a Parichaya Patra valid on the meeting date (M-14, REF-003-E[a]); for the Mahila
    General Body an active female Sangha Sevi (M-16, REF-MS-5(ii), the derived Mahila rule)."""
    pks = sorted({str(p) for p in sangha_sevi_pks if p})
    if not pks:
        return set()
    kind = meeting["meeting_kind"]
    if kind in ("BODY", "COMBINED"):
        return set(pks) & body_member_pks(cur, meeting)
    if kind == "GENERAL_BODY":
        cur.execute(GENERAL_BODY_SQL, {"pks": pks, "on": meeting["meeting_date"]})
        return {str(r[0]) for r in cur.fetchall()}
    cur.execute("SELECT sangha_sevi_pk FROM nss.sangha_sevi WHERE is_active = TRUE AND sangha_sevi_pk = ANY(%s::uuid[])", (pks,))
    return {str(r[0]) for r in cur.fetchall() if is_female(cur, r[0])}


def is_member(cur, user: UserContext, meeting: dict) -> bool:
    return user.sangha_sevi_pk is not None and bool(members_among(cur, meeting, [user.sangha_sevi_pk]))


def can_admin_view(cur, user: UserContext, meeting: dict) -> bool:
    """M-8a: an administrator who is not a member - GOVERNANCE_VIEW / GOVERNANCE_MANAGE and admin scope over the body's
    organization (an NSS-wide body: the global authority, or a NULL-organization scope managing that body type, the same
    reach as governance.py's scope guard); the General Body: scope over the Kendra / central Mahila Sangha."""
    if not user.has_any_permission("GOVERNANCE_VIEW", "GOVERNANCE_MANAGE"):
        return False
    if user.is_super_admin():
        return True
    if meeting["meeting_kind"] in GENERAL_KINDS:
        return org_in_scope(cur, user, meeting["organization_pk"])
    for b in meeting["bodies"]:
        if b["organization_pk"] is None:
            if user.is_nss_wide() or b["body_type_code"] in user.managed_null_org_body_types():
                return True
        elif org_in_scope(cur, user, b["organization_pk"]):
            return True
    return False


def access(cur, user: UserContext, meeting: dict) -> dict:
    """What the caller may see and do with this meeting: {member, secretary, admin_view} (any may be False)."""
    secretary = user.person_pk is not None and is_secretary(cur, user, convening_body_pk(meeting))
    member = is_member(cur, user, meeting)
    return {"member": member, "secretary": secretary, "admin_view": can_admin_view(cur, user, meeting)}


def require_sees(cur, user: UserContext, meeting: dict) -> dict:
    who = access(cur, user, meeting)
    if not (who["member"] or who["secretary"] or who["admin_view"]):
        raise forbidden("Only the members of this body, its Secretary and its administrators can see this meeting.")
    return who


def require_member_view(who: dict) -> None:
    """The agenda, minutes, attendance names and decisions: members of the body (and its Secretary) only (M-8, M-8a)."""
    if not (who["member"] or who["secretary"]):
        raise forbidden("Only the members of this body can read its agenda, minutes and decisions.")


# ── History and audit ───────────────────────────────────────────────────

def add_history(cur, meeting_pk, action: str, *, actor_pk, from_status=None, to_status=None, old=None, new=None, reason=None) -> None:
    from psycopg2.extras import Json
    cur.execute(
        "INSERT INTO nss.governance_meeting_history (governance_meeting_pk, action, from_status, to_status, old_values, new_values, reason, "
        "created_by_sangha_sevi_pk) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
        (str(meeting_pk), action, from_status, to_status, Json(_jsonable(old)) if old else None, Json(_jsonable(new)) if new else None,
         reason, actor_pk),
    )


def _jsonable(d: dict | None) -> dict | None:
    return None if d is None else {k: (v.isoformat() if hasattr(v, "isoformat") else (str(v) if v is not None else None)) for k, v in d.items()}


def audit(cur, user: UserContext, action: str, table: str, pk, summary: str, detail: dict | None = None) -> None:
    log_audit(cur, action=action, table_name=table, record_pk=str(pk), actor_pk=user.actor_pk,
              actor_user_account_pk=str(user.user_account_pk), module="governance", summary=summary, detail=detail)


# ── Creating, holding, cancelling ───────────────────────────────────────

def convening_for_new(cur, *, kind: str, body_master_pk=None) -> tuple[dict, list[tuple[str, bool]], str | None]:
    """For a meeting about to be scheduled: (convening body, [(body_master_pk, is_convening)], organization_pk)."""
    if kind == "BODY":
        if body_master_pk is None:
            raise invalid("Choose the body this meeting is of.")
        cur.execute(
            """
            SELECT bm.body_master_pk, bm.body_name, bt.body_type_code, bt.body_type_name, bm.organization_pk, TRUE AS is_convening
              FROM nss.body_master bm JOIN nss.body_type_master bt ON bt.body_type_master_pk = bm.body_type_master_pk
             WHERE bm.body_master_pk = %s AND bm.is_active = TRUE
            """,
            (str(body_master_pk),),
        )
        body = one(cur)
        if body is None:
            raise invalid("Body not found.")
        return body, [(str(body["body_master_pk"]), True)], None
    if kind == "COMBINED":
        kendra, board = nss_wide_body(cur, KENDRA_GB), nss_wide_body(cur, ADVISORY_BOARD)
        if kendra is None or board is None:
            raise invalid("The Kendra Governing Body and the Advisory Board must both exist for a combined meeting.")
        return kendra, [(str(kendra["body_master_pk"]), True), (str(board["body_master_pk"]), False)], None
    if kind == "GENERAL_BODY":
        org = get_kendra_organization_pk(cur)
        body = nss_wide_body(cur, KENDRA_GB)
        if org is None or body is None:
            raise invalid("There is no active Kendra (or Kendra Governing Body) to hold a General Body meeting.")
        return body, [], str(org)
    if kind == "MAHILA_GENERAL_BODY":
        org = central_mahila_organization(cur)
        body = nss_wide_body(cur, MAHILA_GB)
        if org is None or body is None:
            raise invalid("There is no central Mahila Sangha (or its Governing Body) to hold a General Body meeting.")
        return body, [], str(org["organization_pk"])
    raise invalid(f"meeting_kind must be one of {', '.join(KINDS)}.")


def check_upbs(cur, kind: str, event_pk) -> None:
    if event_pk is None:
        return
    if kind != "GENERAL_BODY":
        raise invalid("Only the Kendra's General Body meeting is linked to the UPBS event (REF-003-E[b]).")
    cur.execute(
        "SELECT 1 FROM nss.event e JOIN nss.programme_type pt ON pt.programme_type_pk = e.programme_type_pk "
        "WHERE e.event_pk = %s AND e.is_active = TRUE AND pt.programme_type_code = 'UPBS'",
        (str(event_pk),),
    )
    if cur.fetchone() is None:
        raise invalid("A General Body meeting is linked to a UPBS event only.")


def check_venue(cur, venue_pk) -> None:
    if venue_pk is None:
        return
    cur.execute("SELECT 1 FROM nss.event_location WHERE event_location_pk = %s AND is_active = TRUE", (str(venue_pk),))
    if cur.fetchone() is None:
        raise invalid("Venue not found.")


def schedule(cur, user: UserContext, *, kind: str, body_master_pk=None, meeting_date: date, start_time=None, end_time=None,
             event_location_pk=None, place_text: str | None = None, agenda: str | None = None, event_pk=None) -> str:
    """A new SCHEDULED meeting (M-4): GM<n>, its body rows, a SCHEDULED history row (the members' notice, §10).
    The caller is the convening body's seated Secretary (M-1)."""
    if kind not in KINDS:
        raise invalid(f"meeting_kind must be one of {', '.join(KINDS)}.")
    convening, body_rows, org = convening_for_new(cur, kind=kind, body_master_pk=body_master_pk)
    require_secretary(cur, user, convening["body_master_pk"], convening["body_name"])
    check_times(start_time, end_time)
    check_venue(cur, event_location_pk)
    check_upbs(cur, kind, event_pk)
    meeting_id = next_id(cur, "GOVERNANCE_MEETING")
    cur.execute(
        """
        INSERT INTO nss.governance_meeting (meeting_id, meeting_kind, organization_pk, meeting_date, start_time, end_time,
                                            event_location_pk, place_text, event_pk, agenda, created_by_sangha_sevi_pk)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING governance_meeting_pk
        """,
        (meeting_id, kind, org, meeting_date, start_time, end_time, str(event_location_pk) if event_location_pk else None,
         (place_text or "").strip() or None, str(event_pk) if event_pk else None, (agenda or "").strip() or None, user.actor_pk),
    )
    pk = cur.fetchone()[0]
    for body_pk, convening_flag in body_rows:
        cur.execute("INSERT INTO nss.governance_meeting_body (governance_meeting_pk, body_master_pk, is_convening, created_by_sangha_sevi_pk) "
                    "VALUES (%s, %s, %s, %s)", (str(pk), body_pk, convening_flag, user.actor_pk))
    add_history(cur, pk, "SCHEDULED", actor_pk=user.actor_pk, to_status="SCHEDULED", new={"meeting_date": meeting_date})
    audit(cur, user, "CREATE", "governance_meeting", pk, f"Scheduled meeting {meeting_id} of {convening['body_name']}",
          {"meeting_kind": kind, "meeting_date": str(meeting_date)})
    return str(pk)


def mark_held(cur, user: UserContext, meeting: dict) -> None:
    require_status(meeting, ("SCHEDULED",), "recording it as held")
    check_held_date(meeting["meeting_date"], today_ist(cur))
    cur.execute("UPDATE nss.governance_meeting SET status = 'HELD', held_at = NOW(), updated_at = NOW(), updated_by_sangha_sevi_pk = %s "
                "WHERE governance_meeting_pk = %s", (user.actor_pk, str(meeting["governance_meeting_pk"])))
    add_history(cur, meeting["governance_meeting_pk"], "HELD", actor_pk=user.actor_pk, from_status="SCHEDULED", to_status="HELD")
    audit(cur, user, "STATUS_CHANGE", "governance_meeting", meeting["governance_meeting_pk"], f"Meeting {meeting['meeting_id']} held")
    meeting["status"] = "HELD"


def record_attendance(cur, user: UserContext, meeting: dict, sangha_sevi_pks) -> None:
    """Mark these members present (one go, M-18; the live register is the everyday way). Each must belong to the meeting."""
    from api.services import live_register as LR
    pks = sorted({str(p) for p in sangha_sevi_pks if p})
    if not pks:
        return
    outside = set(pks) - members_among(cur, meeting, pks)
    if outside:
        raise invalid("Only the members of this meeting's body can be marked present.")
    LR.save(cur, LR.MEETING_ATTENDANCE, meeting["governance_meeting_pk"],
            [{"sangha_sevi_pk": p, "day_pk": None, "present": True, "expected_version": None, "has_expected_version": False} for p in pks],
            overwrite_keys=[], actor_sangha_sevi_pk=user.sangha_sevi_pk, label=meeting["meeting_id"])


def add_decision(cur, user: UserContext, meeting: dict, *, text: str, assignee_pk=None, target_date: date | None = None) -> str:
    """GMD<n> on a HELD meeting (M-10). The assignee, when given, is a member of the meeting's body (never an organization)."""
    require_status(meeting, ("HELD",), "recording a decision")
    text = require_text(text, "The decision")
    if assignee_pk is not None and not members_among(cur, meeting, [assignee_pk]):
        raise invalid("A decision is assigned to a member of this meeting's body only.")
    decision_id = next_id(cur, "GOVERNANCE_MEETING_DECISION")
    cur.execute(
        "INSERT INTO nss.governance_meeting_decision (decision_id, governance_meeting_pk, decision_text, assigned_to_sangha_sevi_pk, target_date, "
        "created_by_sangha_sevi_pk) VALUES (%s, %s, %s, %s, %s, %s) RETURNING governance_meeting_decision_pk",
        (decision_id, str(meeting["governance_meeting_pk"]), text, str(assignee_pk) if assignee_pk else None, target_date, user.actor_pk),
    )
    pk = cur.fetchone()[0]
    audit(cur, user, "CREATE", "governance_meeting_decision", pk, f"Recorded decision {decision_id} of meeting {meeting['meeting_id']}")
    return str(pk)


def set_minutes(cur, user: UserContext, meeting: dict, *, text: str, recorded_on: date, reason: str | None) -> None:
    """Write the minutes of a HELD meeting (M-5). Once recorded, a change is a correction with a reason; the earlier text is
    kept in the history (M-9)."""
    require_status(meeting, ("HELD",), "writing its minutes")
    text = require_text(text, "The minutes")
    check_not_future(recorded_on, today_ist(cur), "The date the minutes were recorded")
    if recorded_on < meeting["meeting_date"]:
        raise invalid("Minutes are recorded on or after the meeting date.")
    earlier = meeting["minutes_text"]
    if earlier is not None and text == earlier and recorded_on == meeting["minutes_recorded_on"]:
        raise invalid("Nothing to change: the minutes are already as given.")
    correction = earlier is not None
    why = require_text(reason, "The reason for correcting the minutes") if correction else None
    cur.execute(
        "UPDATE nss.governance_meeting SET minutes_text = %s, minutes_recorded_on = %s, minutes_recorded_by_sangha_sevi_pk = %s, "
        "updated_at = NOW(), updated_by_sangha_sevi_pk = %s WHERE governance_meeting_pk = %s",
        (text, recorded_on, user.actor_pk, user.actor_pk, str(meeting["governance_meeting_pk"])),
    )
    add_history(cur, meeting["governance_meeting_pk"], "MINUTES_CORRECTED" if correction else "MINUTES_RECORDED", actor_pk=user.actor_pk,
                old={"minutes_text": earlier, "minutes_recorded_on": meeting["minutes_recorded_on"]} if correction else None,
                new={"minutes_recorded_on": recorded_on}, reason=why)
    audit(cur, user, "UPDATE", "governance_meeting", meeting["governance_meeting_pk"],
          ("Corrected" if correction else "Recorded") + f" the minutes of meeting {meeting['meeting_id']}")


# ── The Finance link (M-17 / M-18) ──────────────────────────────────────

_DECISION_SELECT = """
    SELECT d.governance_meeting_decision_pk, d.decision_id, d.governance_meeting_pk, d.decision_text, d.assigned_to_sangha_sevi_pk,
           d.target_date, d.status, d.done_on, d.done_note
      FROM nss.governance_meeting_decision d WHERE d.is_active = TRUE
"""


def load_decision(cur, decision_pk, *, lock: bool = False) -> dict:
    cur.execute(_DECISION_SELECT + " AND d.governance_meeting_decision_pk = %s" + (" FOR UPDATE OF d" if lock else ""), (str(decision_pk),))
    d = one(cur)
    if d is None:
        raise _not_found("Decision not found.")
    return d


def record_held_meeting(cur, user: UserContext, *, purpose: str, meeting_date: date, attendee_pks, decision_text: str,
                        minutes_text: str | None = None, place_text: str | None = None, event_location_pk=None,
                        event_pk=None) -> tuple[dict, str]:
    """One go (M-18), in the Bye-Law order: the meeting the step needs is scheduled and recorded as HELD, its attendance and
    its decision are recorded. Only the convening body's seated Secretary (M-1). Returns (meeting, decision_pk)."""
    kind, body_type = STEP_MEETINGS[purpose]
    body_pk = None
    if kind == "BODY":
        body = nss_wide_body(cur, body_type)
        if body is None:
            raise invalid(f"There is no {body_type.replace('_', ' ').title()} on record to hold {step_label(purpose)}.")
        body_pk = body["body_master_pk"]
    check_not_future(meeting_date, today_ist(cur), "The meeting date")
    pk = schedule(cur, user, kind=kind, body_master_pk=body_pk, meeting_date=meeting_date, event_location_pk=event_location_pk,
                  place_text=place_text, event_pk=event_pk)
    meeting = load(cur, pk, lock=True)
    mark_held(cur, user, meeting)
    record_attendance(cur, user, meeting, attendee_pks)
    if minutes_text and minutes_text.strip():
        meeting = load(cur, pk, lock=True)
        set_minutes(cur, user, meeting, text=minutes_text, recorded_on=meeting_date, reason=None)
    decision_pk = add_decision(cur, user, meeting, text=decision_text)
    return load(cur, pk), decision_pk


def resolve_step(cur, user: UserContext, *, purpose: str, meeting_pk=None, decision_pk=None, record=None,
                 not_before: date | None = None) -> dict:
    """The meeting + decision a Finance step rests on (M-17): an existing HELD meeting of the right body and a decision OF
    THAT meeting, or - *record* given - the meeting recorded in one go (M-18). Checks the date is not in the future and not
    before the step's earlier dates. Returns {meeting_pk, decision_pk, meeting_date, meeting_id, decision_id}."""
    today = today_ist(cur)
    if record is not None:
        if not_before is not None and record.meeting_date < not_before:
            raise invalid(f"The meeting cannot be dated before {not_before.isoformat()}, the step before it.")
        meeting, decision_pk = record_held_meeting(
            cur, user, purpose=purpose, meeting_date=record.meeting_date, attendee_pks=record.attendee_sangha_sevi_pks,
            decision_text=record.decision_text, minutes_text=record.minutes_text, place_text=record.place_text,
            event_location_pk=record.event_location_pk, event_pk=getattr(record, "event_pk", None),
        )
    else:
        if meeting_pk is None or decision_pk is None:
            raise invalid(f"Name {step_label(purpose)} and its decision, or record the meeting now.")
        meeting = load(cur, meeting_pk)
        problem = meeting_fits(meeting, purpose)
        if problem:
            raise invalid(problem)
        decision = load_decision(cur, decision_pk)
        if str(decision["governance_meeting_pk"]) != str(meeting["governance_meeting_pk"]):
            raise invalid(f"That decision was not taken at {meeting['meeting_id']}.")
        if not_before is not None and meeting["meeting_date"] < not_before:
            raise invalid(f"{meeting['meeting_id']} was held before the step it follows ({not_before.isoformat()}).")
    check_not_future(meeting["meeting_date"], today, "The meeting date")
    decision = load_decision(cur, decision_pk)
    return {"meeting_pk": str(meeting["governance_meeting_pk"]), "decision_pk": str(decision["governance_meeting_decision_pk"]),
            "meeting_date": meeting["meeting_date"], "meeting_id": meeting["meeting_id"], "decision_id": decision["decision_id"]}
