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

import re
from datetime import date, timedelta
from typing import Any

from fastapi import HTTPException, status

from api.helpers import SAKHA_LIKE_ORG_TYPES, next_id, org_subtree_cte_sql
from api.services import patha_chakra_service as pcs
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

# Default organizer levels of a programme type (owner 13-12-2026, §18: which LEVEL may organize a type is configured on the
# programme type later; none is fixed now, so every type starts open to these): the Kendra, the Sakha-like types (from the ONE
# definition, api/helpers.py SAKHA_LIKE_ORG_TYPES; never a hard-coded Sakha literal), the Anchalika / Zilla Sangha, the Patha
# Chakra and the CENTRAL Mahila Sangha (its parent is the Kendra). The Advisory Board organizes no event (§18 item 3, §19):
# its meetings are Governance's (api/services/meeting_service.py).
DEFAULT_ORGANIZER_TYPES = ("KENDRA", *SAKHA_LIKE_ORG_TYPES, "ANCHALIKA_SANGHA", "ZILLA_SANGHA", "PATHA_CHAKRA", "MAHILA_SANGHA")
ADVISORY_BOARD_TYPE = "ADVISORY_BOARD"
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


def can_manage_event(cur, user: UserContext, event: dict) -> bool:
    """EVENT_MANAGE + admin scope on the organizer (§3). Shared by the events router and the event attendance endpoints."""
    if not user.has_permission("EVENT_MANAGE"):
        return False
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


# ── Venues: an ordinary place, or an organization's PREMISES (owner 17-12-2026, SOL-MOD21-006 §21) ──
# A premises venue is an event_location row naming its organization; its address is the organization's, read here and never copied.
def org_address_sql(o: str) -> tuple[str, str]:
    """(expression, joins) giving the printable premises address of organization alias `o` (address lines, city / village,
    district, PIN) - the ONE definition every venue read uses."""
    joins = (f" LEFT JOIN nss.city_village {o}_cv ON {o}_cv.city_village_pk = {o}.city_village_pk"
             f" LEFT JOIN nss.district {o}_d ON {o}_d.district_pk = {o}.district_pk"
             f" LEFT JOIN nss.postal_code {o}_pc ON {o}_pc.postal_code_pk = {o}.postal_code_pk")
    expr = (f"NULLIF(CONCAT_WS(', ', {o}.address_line_1, {o}.address_line_2, {o}_cv.city_village_name, {o}_d.district_name, "
            f"{o}_pc.postal_code), '')")
    return expr, joins


_VO_ADDRESS, _VO_JOINS = org_address_sql("vo")
# A venue's address (alias l = event_location): its own text for an ordinary place, the organization's for premises.
VENUE_ADDRESS_SQL = f"COALESCE(l.address_text, {_VO_ADDRESS})"
VENUE_ORG_JOINS_SQL = " LEFT JOIN nss.organization vo ON vo.organization_pk = l.organization_pk" + _VO_JOINS

# The two standing venues the event form always offers (§21): the premises of these singleton organizations (the Kendra's
# Satsikhya Mandira, Bhubaneswar; Smruti Mandira, Puri). Their rows and names come from the reference-data seed.
FIXED_VENUE_ORG_TYPES = ("KENDRA", "SMRUTI_MANDIRA")


# The one SELECT of an event (admin and member views share it). %(today)s = today_ist().
EVENT_SELECT = """
    SELECT e.event_pk, e.event_id, e.event_name, e.description, e.status AS stored_status,
           CASE WHEN e.status = 'PUBLISHED' AND e.start_date <= %(today)s THEN 'ACTIVE' ELSE e.status END AS status,
           e.start_date, e.end_date, e.registration_open, e.registration_closes_on, e.registration_needs_payment,
           e.published_at, e.completed_at, (e.completed_at AT TIME ZONE 'Asia/Kolkata')::date AS completed_on,
           e.cancelled_at, e.cancellation_reason, e.copied_from_event_pk, src.event_id AS copied_from_event_id,
           e.programme_type_pk, pt.programme_type_code, pt.programme_type_name,
           e.organizer_organization_pk, o.organization_name AS organizer_name, omd.value_code AS organizer_type_code,
           e.event_location_pk, l.location_id, l.location_name, """ + VENUE_ADDRESS_SQL + """ AS location_address,
           l.map_link AS location_map_link, l.organization_pk AS location_organization_pk,
           e.festival_calendar_date_pk, fm.festival_name, fcd.observed_date AS festival_date,
           e.planned_income, e.planned_spending, pomd.value_code AS organizer_parent_type_code,
           e.created_at, e.updated_at
      FROM nss.event e
      JOIN nss.programme_type pt ON pt.programme_type_pk = e.programme_type_pk
      JOIN nss.organization o ON o.organization_pk = e.organizer_organization_pk
      JOIN nss.master_data omd ON omd.master_data_pk = o.organization_type_master_data_pk
      LEFT JOIN nss.organization po ON po.organization_pk = o.parent_organization_pk
      LEFT JOIN nss.master_data pomd ON pomd.master_data_pk = po.organization_type_master_data_pk
      LEFT JOIN nss.event_location l ON l.event_location_pk = e.event_location_pk""" + VENUE_ORG_JOINS_SQL + """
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
    """The organizer must be an ACTIVE organization the programme type allows (central Mahila only; never the Advisory
    Board - the type's allowed levels and the DDL CHECK already say so)."""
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


_OWN_ADDRESS, _OWN_JOINS = org_address_sql("o")
_ORG_CANDIDATE_SQL = """
    SELECT o.organization_pk, o.organization_name, md.value_code AS type_code, pmd.value_code AS parent_type_code,
           """ + _OWN_ADDRESS + """ AS address, (o.address_line_1 IS NOT NULL) AS has_premises
      FROM nss.organization o
      JOIN nss.master_data md ON md.master_data_pk = o.organization_type_master_data_pk
      LEFT JOIN nss.organization p ON p.organization_pk = o.parent_organization_pk
      LEFT JOIN nss.master_data pmd ON pmd.master_data_pk = p.organization_type_master_data_pk""" + _OWN_JOINS + """
     WHERE o.is_active = TRUE AND (o.organization_pk::text = ANY(%(pks)s)
           OR (%(kendra)s AND md.value_code = 'KENDRA')
           OR (%(mahila)s AND md.value_code = 'MAHILA_SANGHA' AND pmd.value_code = 'KENDRA'))
     ORDER BY o.organization_name
"""


def own_organizers(cur, user: UserContext, programme_type: dict | None = None) -> list[dict]:
    """The organizations the caller may organize an event FOR - their own (owner 17-12-2026, §21: the organizer is the creator's
    own organization, fixed). Read from the admin's scopes: a scoped admin -> the organization of each scope; an NSS-wide or
    Kendra admin and the NSS ERP Administrator -> the Kendra; the Mahila admin -> the central Mahila Sangha. The Advisory Board is
    never one (§19). Only organizations the programme type allows count (all default levels when no type is given). Each row
    carries its premises address (`address`, `has_premises`) for the venue's "own premises" choice."""
    allowed = programme_type["allowed_organizer_type_codes"] if programme_type else list(DEFAULT_ORGANIZER_TYPES)
    pks = sorted({str(s.organization_pk) for s in user.scopes if s.organization_pk})
    cur.execute(_ORG_CANDIDATE_SQL, {
        "pks": pks,
        "kendra": user.is_super_admin() or user.is_nss_wide(),
        "mahila": any(s.scope_level == "KENDRA_MAHILA_SANGHA" for s in user.scopes),
    })
    return [r for r in rows(cur) if r["type_code"] != ADVISORY_BOARD_TYPE
            and organizer_problem(r["type_code"], r["parent_type_code"], allowed) is None]


def default_organizer(cur, user: UserContext, programme_type: dict | None = None) -> dict | None:
    """Owner 13-12-2026 (§18): the admin creating an event has THEIR OWN organization selected as organizer - the one of
    own_organizers(). Returns {organization_pk, organization_name}, or None when there is not exactly one (the form then lets
    them pick among their own)."""
    fits = own_organizers(cur, user, programme_type)
    if len(fits) != 1:
        return None
    return {"organization_pk": fits[0]["organization_pk"], "organization_name": fits[0]["organization_name"]}


def require_own_organizer(cur, user: UserContext, organization_pk, programme_type: dict) -> None:
    """Owner 17-12-2026 (§21): an event is organized by the creator's OWN organization, never another one picked from a search.
    The NSS ERP Administrator (super administrator, by role) may still name any organizer the type allows - support work and
    the test suite; the page fixes the organizer for everyone."""
    if user.is_super_admin():
        return
    if str(organization_pk) not in {str(o["organization_pk"]) for o in own_organizers(cur, user, programme_type)}:
        raise invalid("An event is organized by your own organization; you cannot name another one as organizer.")


# ── Premises venues (§21) ──────────────────────────────────────────────

def premises_problem(*, active: bool, has_address: bool) -> str | None:
    """Pure: may this organization be an event venue? Only an active one with a premises address (ORG-BR-099 already keeps the
    Anchalika / Zilla Sangha and the Patha Chakra without one)."""
    if not active:
        return "That organization is not active."
    if not has_address:
        return "That organization has no premises address, so it cannot be a venue."
    return None


def premises_venue(cur, organization_pk, *, actor_pk=None) -> str:
    """The event_location_pk of an organization's premises venue, made on first use (VEN<n>, named after the organization; the
    two standing venues come from the seed with their own names). Its address is never copied - it is read from the organization."""
    cur.execute("SELECT organization_name, is_active, address_line_1 IS NOT NULL FROM nss.organization WHERE organization_pk = %s",
                (str(organization_pk),))
    org = cur.fetchone()
    if org is None:
        raise invalid("Venue organization not found.")
    problem = premises_problem(active=org[1], has_address=org[2])
    if problem:
        raise invalid(problem)
    cur.execute("SELECT event_location_pk FROM nss.event_location WHERE organization_pk = %s AND is_active = TRUE", (str(organization_pk),))
    found = cur.fetchone()
    if found:
        return str(found[0])
    cur.execute(
        "INSERT INTO nss.event_location (location_id, location_name, organization_pk, created_by_sangha_sevi_pk) "
        "VALUES (%s, %s, %s, %s) RETURNING event_location_pk",
        (next_id(cur, "EVENT_LOCATION"), org[0], str(organization_pk), actor_pk),
    )
    return str(cur.fetchone()[0])


def fixed_venues(cur) -> list[dict]:
    """The standing venues the form always offers (§21), with their addresses from the organization."""
    cur.execute(
        "SELECT l.event_location_pk, l.location_name, " + VENUE_ADDRESS_SQL + " AS address, l.organization_pk "
        "  FROM nss.event_location l" + VENUE_ORG_JOINS_SQL +
        "  JOIN nss.master_data vmd ON vmd.master_data_pk = vo.organization_type_master_data_pk "
        " WHERE l.is_active = TRUE AND vo.is_active = TRUE AND vmd.value_code = ANY(%s) ORDER BY vmd.value_code",
        (list(FIXED_VENUE_ORG_TYPES),),
    )
    return rows(cur)


def venue_sakhas(cur, q: str, limit: int = 20) -> list[dict]:
    """Every active Sakha-like organization with a premises address whose name matches - the "another Sakha" venue search (NSS-wide:
    a venue is a place, not an authority)."""
    expr, joins = org_address_sql("o")
    cur.execute(
        "SELECT o.organization_pk, o.organization_name, " + expr + " AS address FROM nss.organization o"
        "  JOIN nss.master_data md ON md.master_data_pk = o.organization_type_master_data_pk" + joins +
        " WHERE o.is_active = TRUE AND o.address_line_1 IS NOT NULL AND md.value_code = ANY(%s) AND o.organization_name ILIKE %s"
        " ORDER BY LOWER(o.organization_name) LIMIT %s",
        (list(SAKHA_LIKE_ORG_TYPES), f"%{q.strip()}%", limit),
    )
    return rows(cur)


# ── Programme types added from the event form (§21) ─────────────────────

def programme_type_code_from_name(name: str, taken: set[str]) -> str:
    """Pure: the code of a programme type made from its name (capitals, digits, underscores; starts with a letter; at most 50),
    numbered _2, _3 ... when taken. Nobody types a code."""
    base = re.sub(r"[^A-Z0-9]+", "_", name.upper()).strip("_")[:44] or "TYPE"
    if not base[0].isalpha():
        base = "T_" + base[:42]
    code, n = base, 2
    while code in taken:
        code, n = f"{base}_{n}", n + 1
    return code


def load_programme_type(cur, programme_type_pk=None, *, code: str | None = None, active_only: bool = True) -> dict:
    sql = ("SELECT programme_type_pk, programme_type_code, programme_type_name, description, allowed_organizer_type_codes, "
           "is_annual, default_festival_master_pk, status FROM nss.programme_type WHERE is_active = TRUE AND ")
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
    for those heads only. Owner 16-12-2026 (§20.2.4): a member who answered MAYBE may pay it in advance too, while the
    event has not finished. Used by Finance's Pranami cards."""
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
        UNION
        SELECT h.finance_head_pk
          FROM nss.event_attendance_response a
          JOIN nss.event e ON e.event_pk = a.event_pk AND e.is_active = TRUE AND e.registration_needs_payment = TRUE
                          AND e.status IN ('PUBLISHED', 'ACTIVE')
          JOIN nss.financial_scope s ON s.event_pk = e.event_pk AND s.is_active = TRUE AND s.status <> 'CLOSED'
          JOIN nss.finance_head h ON h.collection_scope_pk = s.financial_scope_pk AND h.is_active = TRUE AND h.direction = 'INCOME'
         WHERE a.sangha_sevi_pk = %s AND a.is_active = TRUE AND a.answer = 'MAYBE'
        """,
        (str(sangha_sevi_pk), str(sangha_sevi_pk)),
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



# ═══════════════════════════════════════════════════════════════════════
# §20 (owner 15/16-12-2026, approved 16-12-2026): who is expected, and the event's money
# ═══════════════════════════════════════════════════════════════════════

ANSWERS = ("YES", "NO", "MAYBE")                       # parity-tested against chk_event_attendance_response_answer
EXPECTED_ANSWERS = frozenset({"YES", "MAYBE"})         # §20.3: Maybe counts as expected, no reply does not
ASK_ALL, ASK_WOMEN, ASK_SUBTREE, ASK_PATHA_CHAKRA = "ALL", "WOMEN", "SUBTREE", "PATHA_CHAKRA"


def asked_kind(organizer_type_code: str | None, organizer_parent_type_code: str | None) -> str:
    """Who the organizing body's members are (§20.2.2): the Kendra asks every member; the central Mahila Sangha (its parent is the
    Kendra) every female member; a Patha Chakra ITS OWN members (owner 20-12-2026 - no Sakha is ever under a Patha Chakra, so the
    subtree rule asked nobody); any other organizer the members whose open Sakha affiliation - home or Darshak attendance - lies in
    its subtree (a Sakha: its own members; an Anchalika / Zilla: the members of the Sakhas under it). Pure."""
    if organizer_type_code == "KENDRA":
        return ASK_ALL
    if organizer_type_code == "MAHILA_SANGHA" and organizer_parent_type_code == "KENDRA":
        return ASK_WOMEN
    if organizer_type_code == "PATHA_CHAKRA":
        return ASK_PATHA_CHAKRA
    return ASK_SUBTREE


def answer_problem(event: dict, today: date) -> str | None:
    """Why "Will you attend?" cannot be answered or changed now (§20.2.5): only while the event is PUBLISHED and before its first day. Pure."""
    eff = effective_status(event["stored_status"], event["start_date"], today)
    if eff == "DRAFT":
        return "This event is not published yet."
    if eff == "CANCELLED":
        return "This event was cancelled."
    if eff != "PUBLISHED" or today >= event["start_date"]:
        return "Answers closed when the event began."
    return None


def expected_count(yes: int, maybe: int, registered_outside: int) -> int:
    """§20.3: expected (probable) = Yes + Maybe + members from outside the organizing body who registered. Pure."""
    return yes + maybe + registered_outside


_ACTIVE_MEMBER = "ss.is_active = TRUE AND ss.is_system_account = FALSE"


def patha_chakra_members_sql() -> str:
    """
    The members of a Patha Chakra (%(org)s), as ONE query (owner 20-12-2026, ORG-BR-119): its ACTIVE members who hold a valid
    Parichaya Patra today (patha_chakra_service.VALID_PATRA_SQL, the one definition; a lapsed member is not asked even before the
    automatic catch-up records his drop-out). Each member's membership still belongs to his Sakha (ORG-BR-110).
    """
    return ("SELECT m.sangha_sevi_pk FROM nss.patha_chakra_member m"
            " JOIN nss.sangha_sevi ss ON ss.sangha_sevi_pk = m.sangha_sevi_pk"
            " WHERE m.organization_pk = %(org)s::uuid AND m.member_status = 'ACTIVE' AND m.is_active"
            f" AND {pcs.VALID_PATRA_SQL('m.sangha_sevi_pk')} AND {_ACTIVE_MEMBER}")


def asked_members_sql(kind: str) -> str:
    """A query returning the sangha_sevi_pk of every member the event asks (one column). %(org)s = the organizer (SUBTREE / PATHA_CHAKRA)."""
    if kind == ASK_ALL:
        return f"SELECT ss.sangha_sevi_pk FROM nss.sangha_sevi ss WHERE {_ACTIVE_MEMBER}"
    if kind == ASK_WOMEN:
        return ("SELECT ss.sangha_sevi_pk FROM nss.sangha_sevi ss JOIN nss.person p ON p.person_pk = ss.person_pk "
                "JOIN nss.master_data g ON g.master_data_pk = p.gender_master_data_pk AND g.value_code = 'FEMALE' "
                f"WHERE {_ACTIVE_MEMBER}")
    if kind == ASK_PATHA_CHAKRA:
        return patha_chakra_members_sql()
    # Home Sakha = sangha_sevi.organization_pk (the authoritative home, as the membership scope filter reads it); a Darshak
    # attendee is found through an OPEN affiliation at a Sakha in the subtree. Both count (§20.2.2).
    return (org_subtree_cte_sql("SELECT %(org)s::uuid", "evt_subtree")
            + " SELECT ss.sangha_sevi_pk FROM nss.sangha_sevi ss"
              " JOIN evt_subtree t ON t.organization_pk = ss.organization_pk"
              f" WHERE {_ACTIVE_MEMBER}"
              " UNION"
              " SELECT a.sangha_sevi_pk FROM nss.membership_sakha_affiliation a"
              " JOIN evt_subtree t ON t.organization_pk = a.organization_pk"
              " JOIN nss.sangha_sevi ss ON ss.sangha_sevi_pk = a.sangha_sevi_pk"
              f" WHERE a.effective_to IS NULL AND {_ACTIVE_MEMBER}")


def _asked(event: dict) -> tuple[str, dict]:
    kind = asked_kind(event.get("organizer_type_code"), event.get("organizer_parent_type_code"))
    return asked_members_sql(kind), {"org": str(event["organizer_organization_pk"])}


def is_asked(cur, event: dict, sangha_sevi_pk) -> bool:
    if sangha_sevi_pk is None:
        return False
    sql, params = _asked(event)
    cur.execute(f"SELECT 1 FROM ({sql}) asked WHERE asked.sangha_sevi_pk = %(me)s LIMIT 1", {**params, "me": str(sangha_sevi_pk)})
    return cur.fetchone() is not None


def my_answer(cur, event_pk, sangha_sevi_pk) -> str | None:
    if sangha_sevi_pk is None:
        return None
    cur.execute("SELECT answer FROM nss.event_attendance_response WHERE event_pk = %s AND sangha_sevi_pk = %s AND is_active = TRUE",
                (str(event_pk), str(sangha_sevi_pk)))
    row = cur.fetchone()
    return row[0] if row else None


def event_numbers(cur, event: dict) -> dict:
    """§20.3, live: asked, each answer, no reply, registered from outside, expected and present (per day too)."""
    sql, params = _asked(event)
    cur.execute(
        f"""
        WITH asked AS ({sql}),
        ans AS (SELECT r.answer FROM nss.event_attendance_response r JOIN asked ON asked.sangha_sevi_pk = r.sangha_sevi_pk
                 WHERE r.event_pk = %(ev)s AND r.is_active = TRUE)
        SELECT (SELECT COUNT(*) FROM asked) AS asked,
               (SELECT COUNT(*) FROM ans WHERE answer = 'YES') AS yes,
               (SELECT COUNT(*) FROM ans WHERE answer = 'MAYBE') AS maybe,
               (SELECT COUNT(*) FROM ans WHERE answer = 'NO') AS no,
               (SELECT COUNT(*) FROM nss.event_registration g
                 WHERE g.event_pk = %(ev)s AND g.is_active = TRUE AND g.status <> 'CANCELLED'
                   AND NOT EXISTS (SELECT 1 FROM asked WHERE asked.sangha_sevi_pk = g.sangha_sevi_pk)) AS registered_outside,
               -- owner 18-12-2026: the organizing body's own ("home") registrations beside those from elsewhere
               (SELECT COUNT(*) FROM nss.event_registration g
                 WHERE g.event_pk = %(ev)s AND g.is_active = TRUE AND g.status <> 'CANCELLED'
                   AND EXISTS (SELECT 1 FROM asked WHERE asked.sangha_sevi_pk = g.sangha_sevi_pk)) AS registered_home,
               (SELECT COUNT(DISTINCT a.sangha_sevi_pk) FROM nss.event_attendance a WHERE a.event_pk = %(ev)s AND a.is_active = TRUE) AS present
        """,
        {**params, "ev": str(event["event_pk"])},
    )
    n = one(cur)
    n["no_reply"] = max(n["asked"] - n["yes"] - n["maybe"] - n["no"], 0)
    n["expected"] = expected_count(n["yes"], n["maybe"], n["registered_outside"])
    n["registered"] = n["registered_home"] + n["registered_outside"]
    cur.execute(
        """
        SELECT d.event_day_pk, d.day_number, d.day_date, COUNT(a.event_attendance_pk) AS present
          FROM nss.event_day d
          LEFT JOIN nss.event_attendance a ON a.event_day_pk = d.event_day_pk AND a.is_active = TRUE
         WHERE d.event_pk = %s AND d.is_active = TRUE GROUP BY d.event_day_pk, d.day_number, d.day_date ORDER BY d.day_date
        """,
        (str(event["event_pk"]),),
    )
    n["present_by_day"] = rows(cur)
    return n


def _live_registration(cur, event_pk, sangha_sevi_pk) -> dict | None:
    cur.execute("SELECT event_registration_pk, status FROM nss.event_registration WHERE event_pk = %s AND sangha_sevi_pk = %s "
                "AND is_active = TRUE AND status <> 'CANCELLED' FOR UPDATE", (str(event_pk), str(sangha_sevi_pk)))
    return one(cur)


def create_registration(cur, *, event: dict, sangha_sevi_pk, actor_pk) -> tuple[str, str]:
    """The one way a registration is made (§6 / §20.2.4): every member is a PARTICIPANT; a paid event waits for its Pranami
    (PENDING_PAYMENT) - unless the member already paid it in advance (a Maybe, §20.2.4), then it is CONFIRMED at once."""
    reg_status = "PENDING_PAYMENT" if event["registration_needs_payment"] else "REGISTERED"
    md_pk = participant_type_pks(cur, ["PARTICIPANT"])["PARTICIPANT"]
    cur.execute(
        "INSERT INTO nss.event_registration (event_pk, sangha_sevi_pk, participant_type_master_data_pk, status, created_by_sangha_sevi_pk) "
        "VALUES (%s, %s, %s, %s, %s) RETURNING event_registration_pk",
        (str(event["event_pk"]), str(sangha_sevi_pk), md_pk, reg_status, actor_pk),
    )
    pk = cur.fetchone()[0]
    if reg_status == "PENDING_PAYMENT" and confirm_if_already_paid(cur, event_pk=event["event_pk"], sangha_sevi_pk=sangha_sevi_pk, registration_pk=pk):
        reg_status = "CONFIRMED"
    return str(pk), reg_status


def confirm_if_already_paid(cur, *, event_pk, sangha_sevi_pk, registration_pk) -> bool:
    """A member who paid the event's fixed Pranami before registering (a Maybe paying in advance): the new registration is CONFIRMED,
    recording the latest booked payment. Same total rule as confirm_paid_registration."""
    collection = collection_of(cur, event_pk)
    if collection is None or collection["finance_head_pk"] is None:
        return False
    cur.execute(
        """
        SELECT COALESCE(SUM(t.amount), 0), (ARRAY_AGG(t.financial_transaction_pk ORDER BY t.created_at DESC))[1]
          FROM nss.financial_transaction t
         WHERE t.finance_head_pk = %s AND t.sangha_sevi_pk = %s AND t.is_active = TRUE
           AND t.transaction_type = 'INCOME' AND t.status IN ('POSTED', 'SETTLED')
        """,
        (str(collection["finance_head_pk"]), str(sangha_sevi_pk)),
    )
    paid, last_txn = cur.fetchone()
    fixed = collection["fixed_amount"]
    if last_txn is None or (fixed is not None and paid < fixed):
        return False
    cur.execute("UPDATE nss.event_registration SET status = 'CONFIRMED', confirmed_at = NOW(), financial_transaction_pk = %s, updated_at = NOW() "
                "WHERE event_registration_pk = %s", (str(last_txn), str(registration_pk)))
    return True


def set_answer(cur, *, event: dict, sangha_sevi_pk, answer: str, actor_pk, today: date) -> dict:
    """§20.2: record the member's Yes / No / Maybe (one row per member per event; a change UPDATEs it, the audit trail keeps the old one).
    Yes registers the member; changing Yes to No or Maybe cancels that registration (money already paid stays in Finance).
    Returns {answer, registration_status}."""
    if answer not in ANSWERS:
        raise invalid("Answer Yes, No or Maybe.")
    problem = answer_problem(event, today)
    if problem:
        raise invalid(problem)
    if not is_asked(cur, event, sangha_sevi_pk):
        raise forbidden("This question is for the members of the organizing body. You can register for the event instead.")
    cur.execute(
        """
        INSERT INTO nss.event_attendance_response (event_pk, sangha_sevi_pk, answer, answered_at, created_by_sangha_sevi_pk)
        VALUES (%s, %s, %s, clock_timestamp(), %s)
        ON CONFLICT (event_pk, sangha_sevi_pk) DO UPDATE
           SET answer = EXCLUDED.answer, answered_at = clock_timestamp(), updated_at = NOW(),
               updated_by_sangha_sevi_pk = EXCLUDED.created_by_sangha_sevi_pk
        """,
        (str(event["event_pk"]), str(sangha_sevi_pk), answer, actor_pk),
    )
    live = _live_registration(cur, event["event_pk"], sangha_sevi_pk)
    reg_status = live["status"] if live else None
    if answer == "YES" and live is None:
        _, reg_status = create_registration(cur, event=event, sangha_sevi_pk=sangha_sevi_pk, actor_pk=actor_pk)
    elif answer != "YES" and live is not None:
        cur.execute(
            "UPDATE nss.event_registration SET status = 'CANCELLED', cancelled_at = NOW(), cancelled_by_sangha_sevi_pk = %s, "
            "cancellation_reason = %s, updated_at = NOW(), updated_by_sangha_sevi_pk = %s WHERE event_registration_pk = %s",
            (str(sangha_sevi_pk), f"Answered {answer.title()}", str(sangha_sevi_pk), str(live["event_registration_pk"])),
        )
        reg_status = None
    return {"answer": answer, "registration_status": reg_status}


def questions_for(cur, sangha_sevi_pk, today: date) -> list[dict]:
    """The events now asking this member "Will you attend?" that they have not answered (§20.2, the notice). Read live."""
    if sangha_sevi_pk is None:
        return []
    cur.execute(
        EVENT_SELECT + """ AND e.status = 'PUBLISHED' AND e.start_date > %(today)s
            AND NOT EXISTS (SELECT 1 FROM nss.event_attendance_response r
                             WHERE r.event_pk = e.event_pk AND r.sangha_sevi_pk = %(me)s AND r.is_active = TRUE)
          ORDER BY e.start_date LIMIT 50""",
        {"today": today, "me": str(sangha_sevi_pk)},
    )
    return [e for e in rows(cur) if is_asked(cur, e, sangha_sevi_pk)]


# ── The event's money: its year sub-scope in Finance (§20.5, FIN-BR-069) ──

_SCOPE_SELECT = """
    SELECT s.financial_scope_pk, s.scope_code, s.scope_name, s.status, s.scope_type, s.organization_pk, s.financial_year_pk,
           s.parent_scope_pk, s.event_pk, ps.scope_code AS parent_scope_code, ps.scope_name AS parent_scope_name,
           ps.financial_year_pk AS parent_year_pk, y.year_code
      FROM nss.financial_scope s
      LEFT JOIN nss.financial_scope ps ON ps.financial_scope_pk = s.parent_scope_pk
      LEFT JOIN nss.financial_year y ON y.financial_year_pk = s.financial_year_pk
     WHERE s.is_active = TRUE
"""


def event_scope(cur, event_pk) -> dict | None:
    """The year sub-scope the event names (financial_scope.event_pk), the live one first."""
    cur.execute(_SCOPE_SELECT + " AND s.event_pk = %s ORDER BY (s.status <> 'CLOSED') DESC, s.created_at DESC LIMIT 1", (str(event_pk),))
    return one(cur)


def sub_scope_options(cur, organization_pk) -> list[dict]:
    """The year sub-scopes an event of *organization_pk* may name: ACTIVE, type EVENT, with a year, under a global scope, and not
    already naming another event."""
    cur.execute(_SCOPE_SELECT + """ AND s.organization_pk = %s AND s.status = 'ACTIVE' AND s.scope_type = 'EVENT'
            AND s.parent_scope_pk IS NOT NULL AND s.financial_year_pk IS NOT NULL AND s.event_pk IS NULL
          ORDER BY y.start_date DESC NULLS LAST, LOWER(s.scope_name)""", (str(organization_pk),))
    return rows(cur)


# ── The event's money set up from the event form (owner 17-12-2026, SOL-MOD21-006 §22) ──────────────────────

def global_scope_options(cur, organization_pk) -> list[dict]:
    """The organizer's global Event scopes (ACTIVE, no year, no parent) a new year sub-scope may go under."""
    cur.execute("SELECT financial_scope_pk, scope_code, scope_name FROM nss.financial_scope WHERE is_active = TRUE AND status = 'ACTIVE' "
                "AND scope_type = 'EVENT' AND organization_pk = %s AND financial_year_pk IS NULL AND parent_scope_pk IS NULL "
                "ORDER BY LOWER(scope_name)", (str(organization_pk),))
    return rows(cur)


def money_setup_problem(*, financial_scope_pk, create_sub_scope: bool, global_scope_pk, pranami_amount, pranami_account_pk,
                        registration_open: bool) -> str | None:
    """Pure: why the Money part of a new event cannot be done as asked, or None (§22)."""
    if financial_scope_pk is not None and create_sub_scope:
        return "Choose an existing year sub-scope or make a new one, not both."
    if global_scope_pk is not None and not create_sub_scope:
        return "A global scope is chosen only when making a new year sub-scope under it."
    if (pranami_amount is None) != (pranami_account_pk is None):
        return "The Pranami needs both its fixed amount and the account it is paid into."
    if pranami_amount is not None and financial_scope_pk is None and not create_sub_scope:
        return "The Pranami is collected into the event's year sub-scope: choose one or make one."
    if pranami_amount is not None and not registration_open:
        return "Members pay the Pranami when they register: let members register."
    return None


def year_sub_scope_of(cur, global_scope_pk, year_pk) -> dict | None:
    """The live year sub-scope of a global scope in a year (one at most, uq_financial_scope_sub_scope_year), or None."""
    cur.execute(_SCOPE_SELECT + " AND s.parent_scope_pk = %s AND s.financial_year_pk = %s", (str(global_scope_pk), str(year_pk)))
    return one(cur)


def reusable_sub_scope_problem(sub: dict) -> str | None:
    """Pure: an existing year sub-scope may be reused for a new event only while it is ACTIVE and keeps no other event's money."""
    if sub["status"] != "ACTIVE":
        return f"{sub['scope_code']} ({sub['scope_name']}) is {sub['status'].lower()}; it cannot take a new event."
    if sub["event_pk"] is not None:
        return (f"{sub['parent_scope_name']} already has its {sub['year_code']} sub-scope {sub['scope_code']}, which keeps another event's "
                "money: choose another global scope, or link this event to that one later.")
    return None


def link_problem(scope: dict | None, event: dict) -> str | None:
    """Why *scope* cannot be the event's money (§20.5, FIN-BR-069), or None. Pure."""
    if scope is None:
        return "That financial scope was not found."
    if scope["status"] == "CLOSED":
        return f"{scope['scope_code']} is closed."
    if scope["scope_type"] != "EVENT":
        return f"{scope['scope_code']} is not an Event scope."
    if scope["parent_scope_pk"] is None or scope["financial_year_pk"] is None:
        return f"{scope['scope_code']} is not a year sub-scope: choose the year's scope under the programme's global scope (e.g. Rasa -> Rasa 2026)."
    if str(scope["organization_pk"] or "") != str(event["organizer_organization_pk"]):
        return f"{scope['scope_code']} belongs to another Sangha; the event's money is kept by its organizer."
    if scope["event_pk"] is not None and str(scope["event_pk"]) != str(event["event_pk"]):
        return f"{scope['scope_code']} already keeps another event's money."
    return None


def link_scope(cur, *, event: dict, scope_pk, actor_pk) -> dict | None:
    """Name *scope_pk* as the event's year sub-scope; the earlier one (if any) stops naming the event. Returns the earlier scope."""
    cur.execute(_SCOPE_SELECT + " AND s.financial_scope_pk = %s FOR UPDATE OF s", (str(scope_pk),))
    scope = one(cur)
    problem = link_problem(scope, event)
    if problem:
        raise invalid(problem)
    before = event_scope(cur, event["event_pk"])
    if before is not None and str(before["financial_scope_pk"]) == str(scope_pk):
        return before
    cur.execute("UPDATE nss.financial_scope SET event_pk = NULL, updated_at = NOW(), updated_by_sangha_sevi_pk = %s "
                "WHERE event_pk = %s AND financial_scope_pk <> %s", (actor_pk, str(event["event_pk"]), str(scope_pk)))
    cur.execute("UPDATE nss.financial_scope SET event_pk = %s, updated_at = NOW(), updated_by_sangha_sevi_pk = %s WHERE financial_scope_pk = %s",
                (str(event["event_pk"]), actor_pk, str(scope_pk)))
    return before


def can_change_finance_link(cur, user: UserContext, event: dict) -> bool:
    """§20.5.3: once set, only the organizer's Treasurer (by seat) or a finance administrator changes the link - Finance's own definition
    of a finance administrator (seat or Finance role, finance.py::_is_finance_admin), asked about the organizer."""
    from api.routers.finance import _is_finance_admin        # local: Finance imports this module
    return _is_finance_admin(cur, user, event["organizer_organization_pk"])


def event_money(cur, event: dict) -> dict:
    """§20.5.4-6, live: the plan beside the money in and spent of the year sub-scope (POSTED / SETTLED only, read from Finance)."""
    scope = event_scope(cur, event["event_pk"])
    money_in = money_spent = 0
    if scope is not None:
        cur.execute(
            """
            SELECT COALESCE(SUM(amount) FILTER (WHERE transaction_type = 'INCOME'), 0),
                   COALESCE(SUM(amount) FILTER (WHERE transaction_type = 'EXPENSE'), 0)
              FROM nss.financial_transaction
             WHERE financial_scope_pk = %s AND is_active = TRUE AND status IN ('POSTED', 'SETTLED')
            """,
            (str(scope["financial_scope_pk"]),),
        )
        money_in, money_spent = cur.fetchone()
    return {"scope": scope, "planned_income": event.get("planned_income"), "planned_spending": event.get("planned_spending"),
            "money_in": money_in, "money_spent": money_spent}
