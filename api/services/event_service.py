"""
NSS ERP — Programmes & Events rules (Module #21, Tier 8).

Authority: docs/03_Solution/modules/programmes_events/06_programmes_events_owner_decisions.md
(SOL-MOD21-006, FROZEN 12-12-2026, incl. the §17 addendum). ONE place for every rule the
events router (api/routers/events.py), the event attendance endpoints (api/routers/attendance.py),
Finance's event collection (api/routers/finance_setup.py) and Finance's booking
(api/routers/finance_upi.py) need, so they can never disagree.

Two halves:
  * pure functions (no database) - statuses and moves, "has it started", rescheduling,
    who may register, the marking window, the organizer rule, copying days;
    tested DB-free in tests/api/test_event_service.py;
  * small SQL helpers that take a cursor - loading an event, starting the events that are
    due, rebuilding an event's days, writing history, the Finance link.

The database backstops the cheap rules (ddl/16_programmes_events/13_programmes_events_guards.sql);
this module enforces them first, with readable messages.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from fastapi import HTTPException, status

from api.helpers import SAKHA_LIKE_ORG_TYPES
from api.services.rbac_service import UserContext, org_in_scope

# ── Frozen vocabularies (parity-tested against the DDL CHECKs) ─────────────

STATUSES = ("DRAFT", "PUBLISHED", "ACTIVE", "COMPLETED", "CANCELLED")
FINAL = frozenset({"COMPLETED", "CANCELLED"})
# SOL-MOD21-006 §5.1 / §5.2 - the same list the DB guard trg_event_guard allows.
ALLOWED_MOVES = frozenset({
    ("DRAFT", "PUBLISHED"), ("DRAFT", "CANCELLED"),
    ("PUBLISHED", "ACTIVE"), ("PUBLISHED", "CANCELLED"),
    ("ACTIVE", "COMPLETED"), ("ACTIVE", "CANCELLED"), ("ACTIVE", "PUBLISHED"),
})
HISTORY_ACTIONS = ("CREATED", "PUBLISHED", "STARTED", "RESCHEDULED", "CANCELLED", "COMPLETED", "CORRECTED", "COPIED")
NOTICE_ACTIONS = ("PUBLISHED", "RESCHEDULED", "CANCELLED")                 # §9: notices for everyone
REGISTRATION_STATUSES = ("REGISTERED", "PENDING_PAYMENT", "CONFIRMED", "CANCELLED")
LIVE_REGISTRATION = ("REGISTERED", "PENDING_PAYMENT", "CONFIRMED")
DECISION_STATUSES = ("OPEN", "DONE")

# Default organizer levels of a programme type (owner 13-12-2026, §18: which LEVEL may organize a type is configured on the
# programme type later; none is fixed now, so every type starts open to these): the Kendra, the Sakha-like types (from the ONE
# definition, api/helpers.py SAKHA_LIKE_ORG_TYPES; never a hard-coded Sakha literal), the Anchalika / Zilla Sangha, the Patha
# Chakra and the CENTRAL Mahila Sangha (its parent is the Kendra). The Advisory Board is never a choice: it organizes only its
# own meetings, and gets them automatically.
DEFAULT_ORGANIZER_TYPES = ("KENDRA", *SAKHA_LIKE_ORG_TYPES, "ANCHALIKA_SANGHA", "ZILLA_SANGHA", "PATHA_CHAKRA", "MAHILA_SANGHA")
ADVISORY_BOARD_TYPE = "ADVISORY_BOARD"
ADVISORY_BOARD_MEETING = "ADVISORY_BOARD_MEETING"
PARTICIPANT_TYPE_CATEGORY = "EVENT_PARTICIPANT_TYPE"

MAX_EVENT_DAYS = 60                     # §17 item 3 (chk_event_length: end - start <= 59)
LATE_MARKING_DAYS = 7                   # §7 + follow-up 1: marking stays open 7 days after COMPLETED
NOTICE_LOOKBACK_DAYS = 90               # how far back the notices list reaches
MAX_NOTICES = 50


# ═══════════════════════════════════════════════════════════════════════
# Errors (plain words, the way every other module answers)
# ═══════════════════════════════════════════════════════════════════════

def invalid(message: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=message)


def conflict(message: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=message)


def forbidden(message: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=message)


def not_found(message: str = "Event not found.") -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=message)


# ═══════════════════════════════════════════════════════════════════════
# Pure rules
# ═══════════════════════════════════════════════════════════════════════

def effective_status(stored: str, start_date: date, today: date) -> str:
    """ACTIVE begins by itself on the start date (§5.1). The app has no scheduler and screens read through the
    read-only connection, so a PUBLISHED event whose start date has come is SHOWN as ACTIVE; the stored status
    catches up at the next write (start_due_events)."""
    if stored == "PUBLISHED" and start_date <= today:
        return "ACTIVE"
    return stored


def check_move(current: str, target: str) -> None:
    """Refuse a status move the frozen lifecycle does not allow (the DB guard is the backstop)."""
    if current in FINAL:
        raise invalid(f"This event is {current.lower()} and final: it cannot be reopened. "
                      "Use Correct to fix recorded text.")
    if (current, target) not in ALLOWED_MOVES:
        raise invalid(f"An event cannot move from {current.lower()} to {target.lower()}.")


def check_dates(start: date, end: date) -> None:
    if end < start:
        raise invalid("The end date cannot be before the start date.")
    if (end - start).days >= MAX_EVENT_DAYS:
        raise invalid(f"An event can last at most {MAX_EVENT_DAYS} days.")


def event_dates(start: date, end: date) -> list[date]:
    """Every date of the event, first to last (one event_day each)."""
    check_dates(start, end)
    return [start + timedelta(days=i) for i in range((end - start).days + 1)]


def reschedule_status(current_effective: str, new_start: date, new_end: date, today: date) -> str:
    """§5.2: rescheduling is an action while PUBLISHED or ACTIVE; the status follows the new dates
    (an ACTIVE event moved to a later start goes back to PUBLISHED)."""
    if current_effective not in ("PUBLISHED", "ACTIVE"):
        raise invalid("Only a published or active event can be rescheduled. A draft is simply edited.")
    check_dates(new_start, new_end)
    if new_end < today:
        raise invalid("The new dates are already in the past.")
    return "ACTIVE" if new_start <= today else "PUBLISHED"


def registration_problem(event: dict, today: date) -> str | None:
    """Why a member cannot register for *event* right now, or None (§6, answer B)."""
    eff = effective_status(event["status"], event["start_date"], today)
    if eff not in ("PUBLISHED", "ACTIVE"):
        return "Registration is only possible for a published event that has not finished."
    if not event["registration_open"]:
        return "Registration is not open for this event."
    if event["end_date"] < today:
        return "This event has finished."
    closes = event.get("registration_closes_on")
    if closes is not None and closes < today:
        return f"Registration closed on {closes:%d-%m-%Y}."
    return None


def marking_problem(event: dict, today: date) -> str | None:
    """Why attendance cannot be marked now, or None (§7 + follow-up 1): from the first day while ACTIVE, and
    until LATE_MARKING_DAYS after it was COMPLETED. Never for a DRAFT, a not-yet-started or a CANCELLED event."""
    eff = effective_status(event["status"], event["start_date"], today)
    if eff == "ACTIVE":
        return None
    if eff == "COMPLETED":
        done = event.get("completed_on")
        if done is not None and today <= done + timedelta(days=LATE_MARKING_DAYS):
            return None
        return f"Attendance can be added up to {LATE_MARKING_DAYS} days after the event was completed."
    if eff == "CANCELLED":
        return "This event was cancelled."
    if eff == "PUBLISHED":
        return "Attendance can be marked from the event's first day."
    return "This event is still a draft."


def organizer_problem(org_type_code: str | None, parent_type_code: str | None, allowed: list[str] | tuple) -> str | None:
    """Decision #6 + the programme type's allowed organizers: why this organization may not organize, or None.
    A Mahila Sangha may organize only when it is the CENTRAL one (its parent is the Kendra) - local ones are a later tier."""
    if org_type_code not in allowed:
        return "This organization cannot organize this type of programme."
    if org_type_code == "MAHILA_SANGHA" and parent_type_code != "KENDRA":
        return "Only the central Mahila Sangha can organize events for now; local Mahila Sanghas come later."
    return None


def copied_session_day(old_day_number: int | None, new_day_count: int) -> int | None:
    """Copy for next year (§5.6): a session keeps its day by NUMBER (day 2 stays day 2); a day the new dates do
    not have leaves the session untied to a day."""
    if old_day_number is None or old_day_number > new_day_count:
        return None
    return old_day_number


def can_see_minutes(user: UserContext) -> bool:
    """§11 + follow-up 2: Advisory Board minutes and decisions - the Advisory Board admins (scope level
    ADVISORY_BOARD: its President / Secretary by seat or the appointed admin) and the NSS ERP Administrator only.
    Deliberately NOT general admin scope: a Kendra admin (Kendra Governing Body seats included) reaches every
    organization but must not see them by virtue of those seats."""
    return user.is_super_admin() or any(s.scope_level == "ADVISORY_BOARD" for s in user.scopes)


def can_manage_event(cur, user: UserContext, event: dict) -> bool:
    """EVENT_MANAGE + admin scope on the organizer (§3); an Advisory Board meeting is managed only by those who may
    see its minutes (can_see_minutes). Shared by the events router and the event attendance endpoints."""
    if not user.has_permission("EVENT_MANAGE"):
        return False
    if event["programme_type_code"] == ADVISORY_BOARD_MEETING:
        return can_see_minutes(user)
    return org_in_scope(cur, user, event["organizer_organization_pk"])


def can_view_event_admin(cur, user: UserContext, event: dict) -> bool:
    """EVENT_VIEW / EVENT_MANAGE + admin scope on the organizer: the admin view (drafts, registrations, attendance)."""
    return user.has_any_permission("EVENT_VIEW", "EVENT_MANAGE") and org_in_scope(cur, user, event["organizer_organization_pk"])


def is_marker(cur, event_pk, user: UserContext) -> bool:
    """Named for this event as an attendance marker (§7): being named is the authority, no permission needed."""
    if user.sangha_sevi_pk is None:
        return False
    cur.execute("SELECT 1 FROM nss.event_attendance_marker WHERE event_pk = %s AND sangha_sevi_pk = %s AND is_active = TRUE",
                (str(event_pk), str(user.sangha_sevi_pk)))
    return cur.fetchone() is not None


# ═══════════════════════════════════════════════════════════════════════
# SQL helpers
# ═══════════════════════════════════════════════════════════════════════

def rows(cur) -> list[dict[str, Any]]:
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def one(cur) -> dict[str, Any] | None:
    r = cur.fetchone()
    if r is None:
        return None
    return dict(zip([d[0] for d in cur.description], r))


def today_ist(cur) -> date:
    cur.execute("SELECT (NOW() AT TIME ZONE 'Asia/Kolkata')::date")
    return cur.fetchone()[0]


# The one SELECT of an event (admin and member views share it). %(today)s = today_ist().
EVENT_SELECT = """
    SELECT e.event_pk, e.event_id, e.event_name, e.description, e.status AS stored_status,
           CASE WHEN e.status = 'PUBLISHED' AND e.start_date <= %(today)s THEN 'ACTIVE' ELSE e.status END AS status,
           e.start_date, e.end_date, e.registration_open, e.registration_closes_on, e.registration_needs_payment,
           e.published_at, e.completed_at, (e.completed_at AT TIME ZONE 'Asia/Kolkata')::date AS completed_on,
           e.cancelled_at, e.cancellation_reason, e.copied_from_event_pk, src.event_id AS copied_from_event_id,
           e.programme_type_pk, pt.programme_type_code, pt.programme_type_name,
           e.organizer_organization_pk, o.organization_name AS organizer_name, omd.value_code AS organizer_type_code,
           e.event_location_pk, l.location_id, l.location_name, l.address_text AS location_address, l.map_link AS location_map_link,
           e.festival_calendar_date_pk, fm.festival_name, fcd.observed_date AS festival_date,
           e.created_at, e.updated_at
      FROM nss.event e
      JOIN nss.programme_type pt ON pt.programme_type_pk = e.programme_type_pk
      JOIN nss.organization o ON o.organization_pk = e.organizer_organization_pk
      JOIN nss.master_data omd ON omd.master_data_pk = o.organization_type_master_data_pk
      LEFT JOIN nss.event_location l ON l.event_location_pk = e.event_location_pk
      LEFT JOIN nss.festival_calendar_date fcd ON fcd.festival_calendar_date_pk = e.festival_calendar_date_pk
      LEFT JOIN nss.festival_master fm ON fm.festival_master_pk = fcd.festival_master_pk
      LEFT JOIN nss.event src ON src.event_pk = e.copied_from_event_pk
     WHERE e.is_active = TRUE
"""


def load_event(cur, event_pk, *, today: date | None = None, lock: bool = False) -> dict:
    today = today or today_ist(cur)
    cur.execute(EVENT_SELECT + " AND e.event_pk = %(pk)s" + (" FOR UPDATE OF e" if lock else ""),
                {"today": today, "pk": str(event_pk)})
    event = one(cur)
    if event is None:
        raise not_found()
    return event


def add_history(cur, event_pk, action: str, *, actor_pk: str | None, from_status: str | None = None,
                to_status: str | None = None, old: dict | None = None, new: dict | None = None,
                reason: str | None = None) -> None:
    from psycopg2.extras import Json
    # clock_timestamp(), not the column default (the transaction's start): one action can write two rows (PUBLISHED then
    # STARTED) and their order - and the notices' "seen up to" comparison - must follow the real time.
    cur.execute(
        """
        INSERT INTO nss.event_history (event_pk, action, from_status, to_status, old_values, new_values, reason,
                                       created_by_sangha_sevi_pk, created_at)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, clock_timestamp())
        """,
        (str(event_pk), action, from_status, to_status,
         Json(old, dumps=_dumps) if old is not None else None,
         Json(new, dumps=_dumps) if new is not None else None,
         reason, actor_pk),
    )


def _dumps(value) -> str:
    import json
    return json.dumps(value, default=str)


def start_due_events(cur) -> int:
    """Catch the stored status up (§5.1): every PUBLISHED event whose start date has come becomes ACTIVE, with a
    STARTED history row (a system action: no actor). Run at the start of every events write. Returns how many."""
    today = today_ist(cur)
    cur.execute(
        "UPDATE nss.event SET status = 'ACTIVE', updated_at = NOW() "
        "WHERE is_active = TRUE AND status = 'PUBLISHED' AND start_date <= %s RETURNING event_pk",
        (today,),
    )
    started = [r[0] for r in cur.fetchall()]
    for pk in started:
        add_history(cur, pk, "STARTED", actor_pk=None, from_status="PUBLISHED", to_status="ACTIVE")
    return len(started)


def sync_days(cur, event_pk, start: date, end: date, *, actor_pk: str | None) -> None:
    """Rebuild an event's days to match its dates (§5.5): add the missing dates, soft delete the dates no longer
    covered and renumber. A dropped day that already holds attendance refuses the whole change, naming the day
    (§5.2); a session tied to a dropped day is kept but no longer tied to a day."""
    wanted = event_dates(start, end)
    cur.execute("SELECT event_day_pk, day_date FROM nss.event_day WHERE event_pk = %s AND is_active = TRUE", (str(event_pk),))
    current = {r[1]: r[0] for r in cur.fetchall()}
    dropped = [d for d in current if d not in wanted]
    if dropped:
        cur.execute(
            "SELECT DISTINCT d.day_date FROM nss.event_attendance a JOIN nss.event_day d ON d.event_day_pk = a.event_day_pk "
            "WHERE a.is_active = TRUE AND a.event_day_pk = ANY(%s::uuid[]) ORDER BY 1",
            ([str(current[d]) for d in dropped],),
        )
        held = [r[0] for r in cur.fetchall()]
        if held:
            raise invalid("These days already have attendance and cannot be dropped: "
                          + ", ".join(f"{d:%d-%m-%Y}" for d in held) + ".")
        for d in dropped:
            cur.execute("UPDATE nss.event_session SET event_day_pk = NULL, updated_at = NOW(), updated_by_sangha_sevi_pk = %s "
                        "WHERE event_day_pk = %s AND is_active = TRUE", (actor_pk, str(current[d])))
            cur.execute("UPDATE nss.event_day SET is_active = FALSE, deleted_at = NOW(), deleted_by_sangha_sevi_pk = %s "
                        "WHERE event_day_pk = %s", (actor_pk, str(current[d])))
    for number, d in enumerate(wanted, start=1):
        if d in current:
            cur.execute("UPDATE nss.event_day SET day_number = %s, updated_at = NOW() WHERE event_day_pk = %s AND day_number <> %s",
                        (number, str(current[d]), number))
        else:
            cur.execute("INSERT INTO nss.event_day (event_pk, day_date, day_number, created_by_sangha_sevi_pk) VALUES (%s, %s, %s, %s)",
                        (str(event_pk), d, number, actor_pk))


def participant_type_pks(cur, codes: list[str]) -> dict[str, str]:
    """{code: master_data_pk} for the given EVENT_PARTICIPANT_TYPE codes; 422 on an unknown one."""
    if not codes:
        return {}
    cur.execute(
        """
        SELECT md.value_code, md.master_data_pk FROM nss.master_data md
          JOIN nss.master_category mc ON mc.master_category_pk = md.master_category_pk
         WHERE mc.category_code = %s AND md.is_active = TRUE AND md.value_code = ANY(%s)
        """,
        (PARTICIPANT_TYPE_CATEGORY, list(codes)),
    )
    found = {r[0]: str(r[1]) for r in cur.fetchall()}
    unknown = sorted(set(codes) - set(found))
    if unknown:
        raise invalid("Unknown participant type: " + ", ".join(unknown) + ".")
    return found


def event_participant_types(cur, event_pk) -> list[dict]:
    cur.execute(
        """
        SELECT md.value_code AS code, md.value_name AS name FROM nss.event_participant_type ept
          JOIN nss.master_data md ON md.master_data_pk = ept.participant_type_master_data_pk
         WHERE ept.event_pk = %s AND ept.is_active = TRUE ORDER BY md.display_order, md.value_name
        """,
        (str(event_pk),),
    )
    return rows(cur)


def set_participant_types(cur, event_pk, codes: list[str], *, actor_pk: str | None) -> None:
    wanted = participant_type_pks(cur, codes)
    cur.execute("SELECT event_participant_type_pk, participant_type_master_data_pk FROM nss.event_participant_type "
                "WHERE event_pk = %s AND is_active = TRUE", (str(event_pk),))
    current = {str(r[1]): r[0] for r in cur.fetchall()}
    for md_pk, row_pk in current.items():
        if md_pk not in wanted.values():
            cur.execute("UPDATE nss.event_participant_type SET is_active = FALSE, deleted_at = NOW(), deleted_by_sangha_sevi_pk = %s "
                        "WHERE event_participant_type_pk = %s", (actor_pk, str(row_pk)))
    for md_pk in wanted.values():
        if md_pk not in current:
            cur.execute("INSERT INTO nss.event_participant_type (event_pk, participant_type_master_data_pk, created_by_sangha_sevi_pk) "
                        "VALUES (%s, %s, %s)", (str(event_pk), md_pk, actor_pk))


def organizer_check(cur, organization_pk, programme_type: dict) -> dict:
    """The organizer must be an ACTIVE organization the programme type allows (central Mahila only; the Advisory Board for its
    meetings only - the type's allowed levels already say so)."""
    cur.execute(
        """
        SELECT o.organization_pk, o.organization_name, md.value_code AS type_code, pmd.value_code AS parent_type_code,
               smd.value_code AS status_code
          FROM nss.organization o
          JOIN nss.master_data md ON md.master_data_pk = o.organization_type_master_data_pk
          LEFT JOIN nss.master_data smd ON smd.master_data_pk = o.status_master_data_pk
          LEFT JOIN nss.organization p ON p.organization_pk = o.parent_organization_pk
          LEFT JOIN nss.master_data pmd ON pmd.master_data_pk = p.organization_type_master_data_pk
         WHERE o.organization_pk = %s AND o.is_active = TRUE
        """,
        (str(organization_pk),),
    )
    org = one(cur)
    if org is None:
        raise invalid("Organizer not found.")
    problem = organizer_problem(org["type_code"], org["parent_type_code"], programme_type["allowed_organizer_type_codes"])
    if problem:
        raise invalid(problem)
    return org


_ORG_CANDIDATE_SQL = """
    SELECT o.organization_pk, o.organization_name, md.value_code AS type_code, pmd.value_code AS parent_type_code
      FROM nss.organization o
      JOIN nss.master_data md ON md.master_data_pk = o.organization_type_master_data_pk
      LEFT JOIN nss.organization p ON p.organization_pk = o.parent_organization_pk
      LEFT JOIN nss.master_data pmd ON pmd.master_data_pk = p.organization_type_master_data_pk
     WHERE o.is_active = TRUE AND (o.organization_pk::text = ANY(%(pks)s)
           OR (%(kendra)s AND md.value_code = 'KENDRA')
           OR (%(mahila)s AND md.value_code = 'MAHILA_SANGHA' AND pmd.value_code = 'KENDRA')
           OR (%(ab)s AND md.value_code = 'ADVISORY_BOARD'))
     ORDER BY o.organization_name
"""


def default_organizer(cur, user: UserContext, programme_type: dict | None = None) -> dict | None:
    """Owner 13-12-2026 (§18): the admin creating an event has THEIR OWN organization selected as organizer. Read from the
    admin's scopes: a scoped admin -> the organization of the scope (a Sakha / Zilla / Anchalika / Patha Chakra admin);
    an NSS-wide or Kendra admin and the NSS ERP Administrator -> the Kendra; the Mahila admin -> the central Mahila Sangha;
    an Advisory Board meeting -> the Advisory Board (never offered for anything else). Only organizations the programme type
    allows count (all default levels when no type is given). Returns {organization_pk, organization_name}, or None when the
    caller's scope gives no single answer (several organizations, or none) - the form then asks them to choose."""
    meeting = programme_type is not None and programme_type["programme_type_code"] == ADVISORY_BOARD_MEETING
    allowed = programme_type["allowed_organizer_type_codes"] if programme_type else list(DEFAULT_ORGANIZER_TYPES)
    pks = sorted({str(s.organization_pk) for s in user.scopes if s.organization_pk})
    cur.execute(_ORG_CANDIDATE_SQL, {
        "pks": pks,
        "kendra": user.is_super_admin() or user.is_nss_wide(),
        "mahila": any(s.scope_level == "KENDRA_MAHILA_SANGHA" for s in user.scopes),
        "ab": meeting and can_see_minutes(user),
    })
    fits = [r for r in rows(cur) if organizer_problem(r["type_code"], r["parent_type_code"], allowed) is None]
    if meeting:
        fits = [r for r in fits if r["type_code"] == ADVISORY_BOARD_TYPE]
    else:
        fits = [r for r in fits if r["type_code"] != ADVISORY_BOARD_TYPE]
    if len(fits) != 1:
        return None
    return {"organization_pk": fits[0]["organization_pk"], "organization_name": fits[0]["organization_name"]}


def load_programme_type(cur, programme_type_pk=None, *, code: str | None = None, active_only: bool = True) -> dict:
    sql = ("SELECT programme_type_pk, programme_type_code, programme_type_name, description, allowed_organizer_type_codes, "
           "is_annual, default_festival_master_pk, is_system, status FROM nss.programme_type WHERE is_active = TRUE AND ")
    if code is not None:
        cur.execute(sql + "programme_type_code = %s", (code,))
    else:
        cur.execute(sql + "programme_type_pk = %s", (str(programme_type_pk),))
    pt = one(cur)
    if pt is None:
        raise invalid("Programme type not found.")
    if active_only and pt["status"] != "ACTIVE":
        raise invalid(f"The programme type {pt['programme_type_name']} is switched off.")
    return pt


# ── Finance link (SOL-MOD21-006 §6, §8; owner 13-12-2026) ─────────────────

def collection_of(cur, event_pk) -> dict | None:
    """The event's live Finance collection: its EVENT scope (not CLOSED) and the member-payable income head that
    collects into it, with the fixed amount (the registration fee) - or None when none is set up."""
    cur.execute(
        """
        SELECT s.financial_scope_pk, s.scope_code, s.status AS scope_status,
               h.finance_head_pk, h.head_name, h.fixed_amount, h.status AS head_status
          FROM nss.financial_scope s
          LEFT JOIN LATERAL (
                SELECT h.* FROM nss.finance_head h
                 WHERE h.collection_scope_pk = s.financial_scope_pk AND h.is_active = TRUE AND h.direction = 'INCOME'
                 ORDER BY (h.status = 'ACTIVE') DESC, h.created_at LIMIT 1) h ON TRUE
         WHERE s.event_pk = %s AND s.is_active = TRUE AND s.status <> 'CLOSED'
         LIMIT 1
        """,
        (str(event_pk),),
    )
    return one(cur)


def payable_event_head_pks(cur, sangha_sevi_pk) -> list[str]:
    """Owner 13-12-2026 (decision 1): a member who has a live registration for a PAID event may pay that event's
    collection head, whoever organizes it - an exception to "own Sakha, the Kendra (and the central Mahila Sangha)"
    for those heads only. Used by Finance's Pranami cards."""
    if sangha_sevi_pk is None:
        return []
    cur.execute(
        """
        SELECT DISTINCT h.finance_head_pk
          FROM nss.event_registration r
          JOIN nss.event e ON e.event_pk = r.event_pk AND e.is_active = TRUE AND e.registration_needs_payment = TRUE
          JOIN nss.financial_scope s ON s.event_pk = e.event_pk AND s.is_active = TRUE AND s.status <> 'CLOSED'
          JOIN nss.finance_head h ON h.collection_scope_pk = s.financial_scope_pk AND h.is_active = TRUE AND h.direction = 'INCOME'
         WHERE r.sangha_sevi_pk = %s AND r.is_active = TRUE AND r.status IN ('PENDING_PAYMENT', 'CONFIRMED')
        """,
        (str(sangha_sevi_pk),),
    )
    return [str(r[0]) for r in cur.fetchall()]


def confirm_paid_registration(cur, *, scope_pk, head_pk, sangha_sevi_pk, txn_pk) -> bool:
    """Called by Finance when it BOOKS a payment (the one place Finance's booking calls P&E, §6). When the scope is
    an event's collection and the payer has a PENDING_PAYMENT registration for that event, the registration becomes
    CONFIRMED and records the booked transaction - once the member's booked total on the head reaches the head's
    fixed amount (any amount when there is none). Returns True when a registration was confirmed."""
    if sangha_sevi_pk is None:
        return False
    cur.execute(
        """
        SELECT r.event_registration_pk, h.fixed_amount,
               (SELECT COALESCE(SUM(t.amount), 0) FROM nss.financial_transaction t
                 WHERE t.finance_head_pk = h.finance_head_pk AND t.sangha_sevi_pk = r.sangha_sevi_pk AND t.is_active = TRUE
                   AND t.transaction_type = 'INCOME' AND t.status IN ('POSTED', 'SETTLED')) AS paid
          FROM nss.financial_scope s
          JOIN nss.event_registration r ON r.event_pk = s.event_pk AND r.is_active = TRUE AND r.status = 'PENDING_PAYMENT'
          JOIN nss.finance_head h ON h.finance_head_pk = %s
         WHERE s.financial_scope_pk = %s AND s.event_pk IS NOT NULL AND r.sangha_sevi_pk = %s
         FOR UPDATE OF r
        """,
        (str(head_pk), str(scope_pk), str(sangha_sevi_pk)),
    )
    row = one(cur)
    if row is None:
        return False
    if row["fixed_amount"] is not None and row["paid"] < row["fixed_amount"]:
        return False
    cur.execute(
        "UPDATE nss.event_registration SET status = 'CONFIRMED', confirmed_at = NOW(), financial_transaction_pk = %s, updated_at = NOW() "
        "WHERE event_registration_pk = %s",
        (str(txn_pk), str(row["event_registration_pk"])),
    )
    return True
