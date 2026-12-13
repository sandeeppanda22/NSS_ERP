"""
NSS ERP — Programmes & Events router (Module #21, Tier 8).

Authority: docs/03_Solution/modules/programmes_events/06_programmes_events_owner_decisions.md
(SOL-MOD21-006, FROZEN 12-12-2026, §17 addendum). The rules live in api/services/event_service.py;
event ATTENDANCE (owned by Attendance, frozen BR-029) is in api/routers/attendance.py.

Who may do what (§3):
  * every member with an active Sangha Sevi ID (login only): published events of every Sakha,
    register / cancel their own registration, their notices, decisions assigned to them, the
    events they are named to mark;
  * EVENT_VIEW / EVENT_MANAGE + admin scope on the event's ORGANIZER: drafts, create / edit /
    publish / reschedule / cancel / complete / correct / copy, days, sessions, registrations,
    attendance markers, venues (no President step, no seat check - decision #5);
  * EVENT_CONFIGURE: programme types;
  * Advisory Board meetings, their minutes and decisions: the Advisory Board admins and the
    NSS ERP Administrator only (event_service.can_see_minutes) - not the Kendra Governing Body by
    its seats, so general NSS-wide scope is deliberately not enough here (follow-up 2).

Static paths are declared before /{event_pk} (a UUID path parameter would otherwise answer 422 for
"/venues"). Every write first catches stored statuses up (event_service.start_due_events).
"""

from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from api.database import get_connection
from api.dependencies.auth import get_current_user, get_write_connection
from api.dependencies.rbac import require_any_permission, require_permission
from api.helpers import log_audit, next_id
from api.routers.governance import _person_name_sql
from api.schemas import events as S
from api.services import event_service as ES
from api.services.rbac_service import UserContext, actor_scope_org_pks, require_org_in_scope

router = APIRouter(prefix="/api/v1/events", tags=["Programmes & Events"])

_VIEW = require_any_permission("EVENT_VIEW", "EVENT_MANAGE")
_MANAGE = require_permission("EVENT_MANAGE")
_CONFIGURE = require_permission("EVENT_CONFIGURE")

_MEMBER_NAME = _person_name_sql("mp")


# ═══════════════════════════════════════════════════════════════════════
# Shared helpers
# ═══════════════════════════════════════════════════════════════════════

def _audit(cur, user: UserContext, action: str, table: str, pk, summary: str, detail: dict | None = None) -> None:
    log_audit(cur, action=action, table_name=table, record_pk=str(pk), actor_pk=user.actor_pk,
              actor_user_account_pk=str(user.user_account_pk), module="events", summary=summary, detail=detail)


def _member(user: UserContext) -> str:
    if user.sangha_sevi_pk is None:
        raise ES.forbidden("Only members with a Sangha Sevi ID can do this.")
    return str(user.sangha_sevi_pk)


def _is_meeting(event: dict) -> bool:
    return event["programme_type_code"] == ES.ADVISORY_BOARD_MEETING


def _require_manage(cur, user: UserContext, event: dict) -> None:
    if _is_meeting(event) and not ES.can_see_minutes(user):
        raise ES.forbidden("Advisory Board meetings are managed by the Advisory Board's administrators.")
    require_org_in_scope(cur, user, event["organizer_organization_pk"], "manage this organization's events")


def _require_not_final(event: dict) -> None:
    if event["status"] in ES.FINAL:
        raise ES.invalid(f"This event is {event['status'].lower()}: only its recorded text can be corrected.")


def _require_minutes_access(user: UserContext) -> None:
    if not ES.can_see_minutes(user):
        raise ES.forbidden("Advisory Board minutes and decisions are seen by the Advisory Board's administrators only.")


def _venue(cur, venue_pk) -> None:
    if venue_pk is None:
        return
    cur.execute("SELECT 1 FROM nss.event_location WHERE event_location_pk = %s AND is_active = TRUE", (str(venue_pk),))
    if cur.fetchone() is None:
        raise ES.invalid("Venue not found.")


def _festival_date(cur, fcd_pk) -> None:
    if fcd_pk is None:
        return
    cur.execute("SELECT 1 FROM nss.festival_calendar_date WHERE festival_calendar_date_pk = %s AND is_active = TRUE", (str(fcd_pk),))
    if cur.fetchone() is None:
        raise ES.invalid("Festival date not found.")


def _summary(e: dict) -> dict:
    return {k: e.get(k) for k in S.EventSummary.model_fields}


def _list(cur, where: list[str], params: dict, page: int, page_size: int, order: str) -> S.EventListResponse:
    cond = " AND ".join(where) or "TRUE"
    cur.execute(f"SELECT COUNT(*) FROM ({ES.EVENT_SELECT}) x WHERE {cond}", params)
    total = cur.fetchone()[0]
    cur.execute(
        f"""
        SELECT x.*, (SELECT COUNT(*) FROM nss.event_registration r
                      WHERE r.event_pk = x.event_pk AND r.is_active = TRUE AND r.status <> 'CANCELLED') AS registered_count
          FROM ({ES.EVENT_SELECT}) x WHERE {cond} ORDER BY {order} LIMIT %(limit)s OFFSET %(offset)s
        """,
        {**params, "limit": page_size, "offset": (page - 1) * page_size},
    )
    return S.EventListResponse(items=[S.EventSummary(**_summary(r)) for r in ES.rows(cur)], total=total)


def _days(cur, event_pk) -> list[dict]:
    cur.execute(
        """
        SELECT d.event_day_pk, d.day_date, d.day_number, d.event_location_pk, l.location_name, d.notes
          FROM nss.event_day d LEFT JOIN nss.event_location l ON l.event_location_pk = d.event_location_pk
         WHERE d.event_pk = %s AND d.is_active = TRUE ORDER BY d.day_date
        """,
        (str(event_pk),),
    )
    return ES.rows(cur)


def _sessions(cur, event_pk) -> list[dict]:
    cur.execute(
        """
        SELECT s.event_session_pk, s.session_name, s.description, s.event_day_pk, d.day_date, s.start_time, s.end_time,
               s.event_location_pk, l.location_name, s.display_order
          FROM nss.event_session s
          LEFT JOIN nss.event_day d ON d.event_day_pk = s.event_day_pk
          LEFT JOIN nss.event_location l ON l.event_location_pk = s.event_location_pk
         WHERE s.event_pk = %s AND s.is_active = TRUE
         ORDER BY d.day_date NULLS FIRST, s.start_time NULLS LAST, s.display_order, s.session_name
        """,
        (str(event_pk),),
    )
    return ES.rows(cur)


def _registered_count(cur, event_pk) -> int:
    cur.execute("SELECT COUNT(*) FROM nss.event_registration WHERE event_pk = %s AND is_active = TRUE AND status <> 'CANCELLED'",
                (str(event_pk),))
    return cur.fetchone()[0]


_MY_REGISTRATION_SELECT = """
    SELECT r.event_registration_pk, e.event_pk, e.event_id, e.event_name,
           CASE WHEN e.status = 'PUBLISHED' AND e.start_date <= %(today)s THEN 'ACTIVE' ELSE e.status END AS event_status,
           e.start_date, e.end_date, o.organization_name AS organizer_name,
           md.value_code AS participant_type_code, md.value_name AS participant_type_name,
           r.status, r.registered_at, r.confirmed_at, r.cancelled_at, r.cancellation_reason
      FROM nss.event_registration r
      JOIN nss.event e ON e.event_pk = r.event_pk
      JOIN nss.organization o ON o.organization_pk = e.organizer_organization_pk
      JOIN nss.master_data md ON md.master_data_pk = r.participant_type_master_data_pk
     WHERE r.is_active = TRUE
"""


def _detail(cur, user: UserContext, event_pk, *, member_view: bool = False) -> S.EventDetail:
    today = ES.today_ist(cur)
    e = ES.load_event(cur, event_pk, today=today)
    collection = ES.collection_of(cur, event_pk)
    can_manage = ES.can_manage_event(cur, user, e)
    data = {
        **{k: e.get(k) for k in S.EventDetail.model_fields if k in e},
        "registered_count": _registered_count(cur, event_pk),
        "participant_types": ES.event_participant_types(cur, event_pk),
        "days": _days(cur, event_pk),
        "sessions": _sessions(cur, event_pk),
        "collection": collection if collection and (can_manage or e["registration_needs_payment"]) else None,
        "is_advisory_board_meeting": _is_meeting(e),
        "can_manage": can_manage,
    }
    may_mark = can_manage or ES.is_marker(cur, event_pk, user)
    problem = ES.marking_problem(e, today)
    data["can_mark"] = may_mark and problem is None
    data["marking_problem"] = problem if may_mark else None
    if member_view and user.sangha_sevi_pk is not None:
        cur.execute(_MY_REGISTRATION_SELECT + " AND r.event_pk = %(pk)s AND r.sangha_sevi_pk = %(me)s ORDER BY r.registered_at DESC LIMIT 1",
                    {"today": today, "pk": str(event_pk), "me": str(user.sangha_sevi_pk)})
        mine = ES.one(cur)
        if mine is not None:
            mine["fixed_amount"] = collection["fixed_amount"] if collection else None
            data["my_registration"] = mine
        live = mine is not None and mine["status"] != "CANCELLED"
        data["registration_problem"] = "You are already registered." if live else ES.registration_problem(e, today)
    return S.EventDetail(**data)


# ═══════════════════════════════════════════════════════════════════════
# Reference (one call for the screens)
# ═══════════════════════════════════════════════════════════════════════

_PROGRAMME_TYPE_SELECT = """
    SELECT pt.programme_type_pk, pt.programme_type_code, pt.programme_type_name, pt.description,
           pt.allowed_organizer_type_codes, pt.is_annual, pt.default_festival_master_pk, fm.festival_name AS default_festival_name,
           pt.is_system, pt.status,
           (SELECT COUNT(*) FROM nss.event e WHERE e.programme_type_pk = pt.programme_type_pk AND e.is_active = TRUE) AS event_count
      FROM nss.programme_type pt
      LEFT JOIN nss.festival_master fm ON fm.festival_master_pk = pt.default_festival_master_pk
     WHERE pt.is_active = TRUE
"""


@router.get("/reference", response_model=S.EventReference)
def reference(user: UserContext = Depends(get_current_user), conn=Depends(get_connection)):
    """Statuses, participant types, programme types, festivals and their dates, the limits, and what the caller may do."""
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT md.value_code AS code, md.value_name AS name FROM nss.master_data md
              JOIN nss.master_category mc ON mc.master_category_pk = md.master_category_pk
             WHERE mc.category_code = %s AND md.is_active = TRUE ORDER BY md.display_order, md.value_name
            """,
            (ES.PARTICIPANT_TYPE_CATEGORY,),
        )
        participant_types = ES.rows(cur)
        cur.execute(_PROGRAMME_TYPE_SELECT + " ORDER BY LOWER(pt.programme_type_name)")
        programme_types = ES.rows(cur)
        cur.execute("SELECT festival_master_pk, festival_code, festival_name, is_erp_reference_date FROM nss.festival_master "
                    "WHERE is_active = TRUE ORDER BY display_order, festival_name")
        festivals = ES.rows(cur)
        cur.execute(
            """
            SELECT fcd.festival_calendar_date_pk, fcd.festival_master_pk, fm.festival_name, fcd.calendar_year, fcd.observed_date
              FROM nss.festival_calendar_date fcd JOIN nss.festival_master fm ON fm.festival_master_pk = fcd.festival_master_pk
             WHERE fcd.is_active = TRUE AND fm.is_active = TRUE
               AND fcd.calendar_year >= EXTRACT(YEAR FROM (NOW() AT TIME ZONE 'Asia/Kolkata'))::int - 1
             ORDER BY fcd.observed_date
            """
        )
        festival_dates = ES.rows(cur)
        default_org = ES.default_organizer(cur, user) if user.has_permission("EVENT_MANAGE") else None
    return S.EventReference(
        statuses=list(ES.STATUSES), registration_statuses=list(ES.REGISTRATION_STATUSES),
        participant_types=participant_types, programme_types=programme_types,
        festivals=festivals, festival_dates=festival_dates,
        max_event_days=ES.MAX_EVENT_DAYS, late_marking_days=ES.LATE_MARKING_DAYS,
        can_view=user.has_any_permission("EVENT_VIEW", "EVENT_MANAGE"), can_manage=user.has_permission("EVENT_MANAGE"),
        can_configure=user.has_permission("EVENT_CONFIGURE"), can_see_minutes=ES.can_see_minutes(user),
        default_organizer=default_org,
    )


# ═══════════════════════════════════════════════════════════════════════
# Programme types (EVENT_CONFIGURE)
# ═══════════════════════════════════════════════════════════════════════

def _check_organizer_types(cur, code: str, codes: list[str]) -> list[str]:
    codes = sorted({c.strip().upper() for c in codes if c and c.strip()})
    if not codes:
        raise ES.invalid("Choose at least one type of organization that may organize this programme.")
    cur.execute(
        """
        SELECT md.value_code FROM nss.master_data md JOIN nss.master_category mc ON mc.master_category_pk = md.master_category_pk
         WHERE mc.category_code = 'ORGANIZATION_TYPE' AND md.is_active = TRUE AND md.value_code = ANY(%s)
        """,
        (codes,),
    )
    known = {r[0] for r in cur.fetchall()}
    unknown = sorted(set(codes) - known)
    if unknown:
        raise ES.invalid("Unknown organization type: " + ", ".join(unknown) + ".")
    if ES.ADVISORY_BOARD_TYPE in codes and code != ES.ADVISORY_BOARD_MEETING:
        raise ES.invalid("The Advisory Board organizes its own meetings only (decision #12).")
    return codes


def _programme_type(cur, pk) -> S.ProgrammeTypeResponse:
    cur.execute(_PROGRAMME_TYPE_SELECT + " AND pt.programme_type_pk = %s", (str(pk),))
    row = ES.one(cur)
    if row is None:
        raise ES.not_found("Programme type not found.")
    return S.ProgrammeTypeResponse(**row)


@router.get("/programme-types", response_model=list[S.ProgrammeTypeResponse])
def list_programme_types(include_inactive: bool = False, user: UserContext = Depends(get_current_user), conn=Depends(get_connection)):
    with conn.cursor() as cur:
        cur.execute(_PROGRAMME_TYPE_SELECT + ("" if include_inactive else " AND pt.status = 'ACTIVE'")
                    + " ORDER BY LOWER(pt.programme_type_name)")
        return [S.ProgrammeTypeResponse(**r) for r in ES.rows(cur)]


@router.post("/programme-types", response_model=S.ProgrammeTypeResponse, status_code=status.HTTP_201_CREATED)
def create_programme_type(body: S.ProgrammeTypeCreate, user: UserContext = Depends(_CONFIGURE), conn=Depends(get_write_connection)):
    code = body.programme_type_code.strip().upper()
    if not code.replace("_", "").isalnum() or not code[0].isalpha():
        raise ES.invalid("A programme type code uses capital letters, digits and underscores, starting with a letter.")
    with conn.cursor() as cur:
        organizers = _check_organizer_types(cur, code, body.allowed_organizer_type_codes or list(ES.DEFAULT_ORGANIZER_TYPES))
        cur.execute("SELECT 1 FROM nss.programme_type WHERE programme_type_code = %s", (code,))
        if cur.fetchone():
            raise ES.conflict(f"A programme type {code} already exists.")
        cur.execute(
            """
            INSERT INTO nss.programme_type (programme_type_code, programme_type_name, description, allowed_organizer_type_codes,
                                            is_annual, default_festival_master_pk, created_by_sangha_sevi_pk)
            VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING programme_type_pk
            """,
            (code, body.programme_type_name.strip(), (body.description or "").strip() or None, organizers, body.is_annual,
             str(body.default_festival_master_pk) if body.default_festival_master_pk else None, user.actor_pk),
        )
        pk = cur.fetchone()[0]
        _audit(cur, user, "CREATE", "programme_type", pk, f"Created programme type {code}")
        return _programme_type(cur, pk)


@router.patch("/programme-types/{programme_type_pk}", response_model=S.ProgrammeTypeResponse)
def update_programme_type(programme_type_pk: UUID, body: S.ProgrammeTypeUpdate, user: UserContext = Depends(_CONFIGURE),
                          conn=Depends(get_write_connection)):
    with conn.cursor() as cur:
        pt = ES.load_programme_type(cur, programme_type_pk, active_only=False)
        sets: dict = {}
        given = body.model_fields_set
        if "programme_type_name" in given and body.programme_type_name:
            sets["programme_type_name"] = body.programme_type_name.strip()
        if "description" in given:
            sets["description"] = (body.description or "").strip() or None
        if "is_annual" in given and body.is_annual is not None:
            sets["is_annual"] = body.is_annual
        if "default_festival_master_pk" in given:
            sets["default_festival_master_pk"] = str(body.default_festival_master_pk) if body.default_festival_master_pk else None
        if "status" in given and body.status:
            sets["status"] = body.status
        if "allowed_organizer_type_codes" in given and body.allowed_organizer_type_codes is not None:
            if pt["is_system"]:
                raise ES.invalid(f"{pt['programme_type_name']} is a system type: who organizes it is fixed.")
            sets["allowed_organizer_type_codes"] = _check_organizer_types(cur, pt["programme_type_code"], body.allowed_organizer_type_codes)
        if not sets:
            raise ES.invalid("Nothing to change.")
        cols = ", ".join(f"{c} = %s" for c in sets)
        cur.execute(f"UPDATE nss.programme_type SET {cols}, updated_at = NOW(), updated_by_sangha_sevi_pk = %s WHERE programme_type_pk = %s",
                    [*sets.values(), user.actor_pk, str(programme_type_pk)])
        _audit(cur, user, "UPDATE", "programme_type", programme_type_pk, f"Updated programme type {pt['programme_type_code']}",
               {"changed": sorted(sets)})
        return _programme_type(cur, programme_type_pk)


# ═══════════════════════════════════════════════════════════════════════
# Venues (EVENT_MANAGE; a venue belongs to no organization)
# ═══════════════════════════════════════════════════════════════════════

_VENUE_SELECT = """
    SELECT l.event_location_pk, l.location_id, l.location_name, l.address_text, l.district_pk, d.district_name,
           l.pin_code, l.map_link, l.notes,
           (SELECT COUNT(*) FROM nss.event e WHERE e.event_location_pk = l.event_location_pk AND e.is_active = TRUE) AS event_count
      FROM nss.event_location l LEFT JOIN nss.district d ON d.district_pk = l.district_pk
     WHERE l.is_active = TRUE
"""


def _venue_row(cur, pk) -> S.VenueResponse:
    cur.execute(_VENUE_SELECT + " AND l.event_location_pk = %s", (str(pk),))
    row = ES.one(cur)
    if row is None:
        raise ES.not_found("Venue not found.")
    return S.VenueResponse(**row)


@router.get("/venues", response_model=list[S.VenueResponse])
def list_venues(q: str | None = Query(None, max_length=100), user: UserContext = Depends(_VIEW), conn=Depends(get_connection)):
    with conn.cursor() as cur:
        if q and q.strip():
            cur.execute(_VENUE_SELECT + " AND (l.location_name ILIKE %s OR l.location_id ILIKE %s) ORDER BY LOWER(l.location_name) LIMIT 200",
                        (f"%{q.strip()}%", f"{q.strip()}%"))
        else:
            cur.execute(_VENUE_SELECT + " ORDER BY LOWER(l.location_name) LIMIT 500")
        return [S.VenueResponse(**r) for r in ES.rows(cur)]


@router.post("/venues", response_model=S.VenueResponse, status_code=status.HTTP_201_CREATED)
def create_venue(body: S.VenueCreate, user: UserContext = Depends(_MANAGE), conn=Depends(get_write_connection)):
    with conn.cursor() as cur:
        location_id = next_id(cur, "EVENT_LOCATION")
        cur.execute(
            """
            INSERT INTO nss.event_location (location_id, location_name, address_text, district_pk, pin_code, map_link, notes,
                                            created_by_sangha_sevi_pk)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s) RETURNING event_location_pk
            """,
            (location_id, body.location_name.strip(), (body.address_text or "").strip() or None,
             str(body.district_pk) if body.district_pk else None, body.pin_code, body.map_link,
             (body.notes or "").strip() or None, user.actor_pk),
        )
        pk = cur.fetchone()[0]
        _audit(cur, user, "CREATE", "event_location", pk, f"Added venue {location_id} ({body.location_name.strip()})")
        return _venue_row(cur, pk)


@router.patch("/venues/{event_location_pk}", response_model=S.VenueResponse)
def update_venue(event_location_pk: UUID, body: S.VenueUpdate, user: UserContext = Depends(_MANAGE), conn=Depends(get_write_connection)):
    with conn.cursor() as cur:
        _venue_row(cur, event_location_pk)
        sets: dict = {}
        for field in ("location_name", "address_text", "notes"):
            if field in body.model_fields_set:
                value = (getattr(body, field) or "").strip() or None
                if field == "location_name" and value is None:
                    raise ES.invalid("A venue needs a name.")
                sets[field] = value
        for field in ("pin_code", "map_link"):
            if field in body.model_fields_set:
                sets[field] = getattr(body, field) or None
        if "district_pk" in body.model_fields_set:
            sets["district_pk"] = str(body.district_pk) if body.district_pk else None
        if not sets:
            raise ES.invalid("Nothing to change.")
        cols = ", ".join(f"{c} = %s" for c in sets)
        cur.execute(f"UPDATE nss.event_location SET {cols}, updated_at = NOW(), updated_by_sangha_sevi_pk = %s WHERE event_location_pk = %s",
                    [*sets.values(), user.actor_pk, str(event_location_pk)])
        _audit(cur, user, "UPDATE", "event_location", event_location_pk, "Updated venue", {"changed": sorted(sets)})
        return _venue_row(cur, event_location_pk)


@router.delete("/venues/{event_location_pk}", status_code=status.HTTP_204_NO_CONTENT)
def delete_venue(event_location_pk: UUID, user: UserContext = Depends(_MANAGE), conn=Depends(get_write_connection)):
    """Soft delete. A venue an event that has not finished still uses is kept (change the event's venue first)."""
    with conn.cursor() as cur:
        _venue_row(cur, event_location_pk)
        cur.execute(
            "SELECT event_id FROM nss.event WHERE is_active = TRUE AND status NOT IN ('COMPLETED', 'CANCELLED') AND "
            "(event_location_pk = %s OR event_pk IN (SELECT event_pk FROM nss.event_day WHERE event_location_pk = %s AND is_active = TRUE)) "
            "ORDER BY event_id LIMIT 5",
            (str(event_location_pk), str(event_location_pk)),
        )
        using = [r[0] for r in cur.fetchall()]
        if using:
            raise ES.conflict("Events that have not finished still use this venue: " + ", ".join(using) + ".")
        cur.execute("UPDATE nss.event_location SET is_active = FALSE, deleted_at = NOW(), deleted_by_sangha_sevi_pk = %s "
                    "WHERE event_location_pk = %s", (user.actor_pk, str(event_location_pk)))
        _audit(cur, user, "DELETE", "event_location", event_location_pk, "Removed venue")


# ═══════════════════════════════════════════════════════════════════════
# Member side (login only)
# ═══════════════════════════════════════════════════════════════════════

@router.get("/published", response_model=S.EventListResponse)
def published_events(
    when: str = Query("upcoming", pattern="^(upcoming|past|all)$"),
    q: str | None = Query(None, max_length=100),
    programme_type_code: str | None = Query(None, max_length=50),
    page: int = Query(1, ge=1), page_size: int = Query(25, ge=1, le=100),
    user: UserContext = Depends(get_current_user), conn=Depends(get_connection),
):
    """Every published event of every Sakha (decision #15): published, active, completed and cancelled ones (with the reason)."""
    with conn.cursor() as cur:
        today = ES.today_ist(cur)
        where = ["x.published_at IS NOT NULL"]
        params: dict = {"today": today}
        if when == "upcoming":
            where.append("x.end_date >= %(today)s")
        elif when == "past":
            where.append("x.end_date < %(today)s")
        if q and q.strip():
            where.append("(x.event_name ILIKE %(q)s OR x.organizer_name ILIKE %(q)s OR x.event_id ILIKE %(qid)s)")
            params.update(q=f"%{q.strip()}%", qid=f"{q.strip()}%")
        if programme_type_code:
            where.append("x.programme_type_code = %(ptc)s")
            params["ptc"] = programme_type_code.strip().upper()
        order = "x.start_date, x.event_id" if when == "upcoming" else "x.start_date DESC, x.event_id"
        return _list(cur, where, params, page, page_size, order)


@router.get("/published/{event_pk}", response_model=S.EventDetail)
def published_event(event_pk: UUID, user: UserContext = Depends(get_current_user), conn=Depends(get_connection)):
    with conn.cursor() as cur:
        event = ES.load_event(cur, event_pk)
        if event["published_at"] is None:
            raise ES.not_found()
        return _detail(cur, user, event_pk, member_view=True)


@router.post("/published/{event_pk}/register", response_model=S.MyRegistration, status_code=status.HTTP_201_CREATED)
def register(event_pk: UUID, body: S.RegisterBody, user: UserContext = Depends(get_current_user), conn=Depends(get_write_connection)):
    """Any active member registers for any published event (answer B), as one of the event's participant types. A paid
    event waits for the payment (PENDING_PAYMENT); Finance confirms it when the payment is booked."""
    me = _member(user)
    with conn.cursor() as cur:
        ES.start_due_events(cur)
        today = ES.today_ist(cur)
        event = ES.load_event(cur, event_pk, today=today, lock=True)
        if event["published_at"] is None:
            raise ES.not_found()
        problem = ES.registration_problem(event, today)
        if problem:
            raise ES.invalid(problem)
        code = body.participant_type_code.strip().upper()
        allowed = {p["code"]: p for p in ES.event_participant_types(cur, event_pk)}
        if code not in allowed:
            raise ES.invalid("This event does not take that type of participant. It takes: "
                             + (", ".join(p["name"] for p in allowed.values()) or "none") + ".")
        cur.execute("SELECT 1 FROM nss.sangha_sevi WHERE sangha_sevi_pk = %s AND is_active = TRUE", (me,))
        if cur.fetchone() is None:
            raise ES.forbidden("Only members with an active Sangha Sevi ID can register.")
        reg_status = "REGISTERED"
        if event["registration_needs_payment"]:
            collection = ES.collection_of(cur, event_pk)
            if collection is None or collection["finance_head_pk"] is None or collection["head_status"] != "ACTIVE":
                raise ES.invalid("Registration opens when the organizer has set up payment for this event.")
            reg_status = "PENDING_PAYMENT"
        cur.execute("SELECT 1 FROM nss.event_registration WHERE event_pk = %s AND sangha_sevi_pk = %s AND is_active = TRUE "
                    "AND status <> 'CANCELLED'", (str(event_pk), me))
        if cur.fetchone():
            raise ES.conflict("You are already registered for this event.")
        md_pk = ES.participant_type_pks(cur, [code])[code]
        cur.execute(
            "INSERT INTO nss.event_registration (event_pk, sangha_sevi_pk, participant_type_master_data_pk, status, created_by_sangha_sevi_pk) "
            "VALUES (%s, %s, %s, %s, %s) RETURNING event_registration_pk",
            (str(event_pk), me, md_pk, reg_status, user.actor_pk),
        )
        pk = cur.fetchone()[0]
        _audit(cur, user, "CREATE", "event_registration", pk, f"Registered for {event['event_id']} as {code}", {"status": reg_status})
        return _my_registration(cur, pk, today)


def _my_registration(cur, pk, today) -> S.MyRegistration:
    cur.execute(_MY_REGISTRATION_SELECT + " AND r.event_registration_pk = %(pk)s", {"today": today, "pk": str(pk)})
    row = ES.one(cur)
    collection = ES.collection_of(cur, row["event_pk"])
    row["fixed_amount"] = collection["fixed_amount"] if collection else None
    return S.MyRegistration(**row)


@router.get("/my-registrations", response_model=list[S.MyRegistration])
def my_registrations(user: UserContext = Depends(get_current_user), conn=Depends(get_connection)):
    me = _member(user)
    with conn.cursor() as cur:
        today = ES.today_ist(cur)
        cur.execute(_MY_REGISTRATION_SELECT + " AND r.sangha_sevi_pk = %(me)s ORDER BY e.start_date DESC, r.registered_at DESC LIMIT 200",
                    {"today": today, "me": me})
        out = []
        for row in ES.rows(cur):
            collection = ES.collection_of(cur, row["event_pk"])
            row["fixed_amount"] = collection["fixed_amount"] if collection else None
            out.append(S.MyRegistration(**row))
        return out


@router.post("/my-registrations/{event_registration_pk}/cancel", response_model=S.MyRegistration)
def cancel_my_registration(event_registration_pk: UUID, body: S.CancelRegistrationBody, user: UserContext = Depends(get_current_user),
                           conn=Depends(get_write_connection)):
    """A member cancels their own registration before the event ends (reason optional). Money already paid stays in Finance:
    any refund is the organizer's Treasurer's matter."""
    me = _member(user)
    with conn.cursor() as cur:
        today = ES.today_ist(cur)
        cur.execute("SELECT r.status, e.end_date, e.event_id FROM nss.event_registration r JOIN nss.event e ON e.event_pk = r.event_pk "
                    "WHERE r.event_registration_pk = %s AND r.sangha_sevi_pk = %s AND r.is_active = TRUE FOR UPDATE OF r",
                    (str(event_registration_pk), me))
        row = cur.fetchone()
        if row is None:
            raise ES.not_found("Registration not found.")
        if row[0] == "CANCELLED":
            raise ES.conflict("This registration is already cancelled.")
        if row[1] < today:
            raise ES.invalid("The event has finished; its registrations can no longer be cancelled.")
        cur.execute("UPDATE nss.event_registration SET status = 'CANCELLED', cancelled_at = NOW(), cancelled_by_sangha_sevi_pk = %s, "
                    "cancellation_reason = %s, updated_at = NOW(), updated_by_sangha_sevi_pk = %s WHERE event_registration_pk = %s",
                    (me, (body.reason or "").strip() or None, me, str(event_registration_pk)))
        _audit(cur, user, "STATUS_CHANGE", "event_registration", event_registration_pk, f"Cancelled own registration for {row[2]}")
        return _my_registration(cur, event_registration_pk, today)


@router.get("/my-marking", response_model=S.EventListResponse)
def my_marking(user: UserContext = Depends(get_current_user), conn=Depends(get_connection)):
    """The events the caller is named to mark attendance at (§7) that are not cancelled."""
    me = _member(user)
    with conn.cursor() as cur:
        today = ES.today_ist(cur)
        where = ["x.status <> 'CANCELLED'", "x.published_at IS NOT NULL",
                 "EXISTS (SELECT 1 FROM nss.event_attendance_marker m WHERE m.event_pk = x.event_pk AND m.sangha_sevi_pk = %(me)s AND m.is_active = TRUE)",
                 f"(x.status <> 'COMPLETED' OR x.completed_on >= %(today)s - {ES.LATE_MARKING_DAYS})"]
        return _list(cur, where, {"today": today, "me": me}, 1, 100, "x.start_date, x.event_id")


# ── Notices (§9) ───────────────────────────────────────────────────────

_NOTICES_SQL = f"""
    WITH seen AS (SELECT seen_up_to FROM nss.event_notice_seen WHERE sangha_sevi_pk = %(me)s),
    n AS (
        SELECT h.action AS kind, e.event_pk, e.event_id, e.event_name, o.organization_name AS organizer_name,
               e.start_date, e.end_date, h.reason, h.created_at AS at
          FROM nss.event_history h
          JOIN nss.event e ON e.event_pk = h.event_pk AND e.is_active = TRUE AND e.published_at IS NOT NULL
          JOIN nss.organization o ON o.organization_pk = e.organizer_organization_pk
         WHERE h.action IN ('PUBLISHED', 'RESCHEDULED', 'CANCELLED') AND h.created_at >= NOW() - INTERVAL '{ES.NOTICE_LOOKBACK_DAYS} days'
        UNION ALL
        SELECT 'REGISTRATION_CONFIRMED', e.event_pk, e.event_id, e.event_name, o.organization_name, e.start_date, e.end_date, NULL, r.confirmed_at
          FROM nss.event_registration r
          JOIN nss.event e ON e.event_pk = r.event_pk
          JOIN nss.organization o ON o.organization_pk = e.organizer_organization_pk
         WHERE r.sangha_sevi_pk = %(me)s AND r.is_active = TRUE AND r.confirmed_at >= NOW() - INTERVAL '{ES.NOTICE_LOOKBACK_DAYS} days'
        UNION ALL
        SELECT 'REGISTRATION_CANCELLED', e.event_pk, e.event_id, e.event_name, o.organization_name, e.start_date, e.end_date,
               r.cancellation_reason, r.cancelled_at
          FROM nss.event_registration r
          JOIN nss.event e ON e.event_pk = r.event_pk
          JOIN nss.organization o ON o.organization_pk = e.organizer_organization_pk
         WHERE r.sangha_sevi_pk = %(me)s AND r.is_active = TRUE AND r.cancelled_at >= NOW() - INTERVAL '{ES.NOTICE_LOOKBACK_DAYS} days'
           AND r.cancelled_by_sangha_sevi_pk IS DISTINCT FROM r.sangha_sevi_pk
    )
    SELECT n.*, (seen.seen_up_to IS NULL OR n.at > seen.seen_up_to) AS unseen,
           COUNT(*) FILTER (WHERE seen.seen_up_to IS NULL OR n.at > seen.seen_up_to) OVER () AS unseen_count
      FROM n LEFT JOIN seen ON TRUE ORDER BY n.at DESC LIMIT {ES.MAX_NOTICES}
"""


@router.get("/notices", response_model=S.NoticeListResponse)
def notices(user: UserContext = Depends(get_current_user), conn=Depends(get_connection)):
    """In-app notices (answer A): events published / rescheduled / cancelled lately, and changes to the caller's own
    registrations (confirmed after payment, cancelled by an admin). Read from history - nothing is copied per member."""
    me = _member(user)
    with conn.cursor() as cur:
        cur.execute(_NOTICES_SQL, {"me": me})
        items = ES.rows(cur)
    unseen = items[0]["unseen_count"] if items else 0
    return S.NoticeListResponse(items=[S.Notice(**{k: i[k] for k in S.Notice.model_fields}) for i in items], unseen_count=unseen)


@router.post("/notices/seen", status_code=status.HTTP_204_NO_CONTENT)
def notices_seen(user: UserContext = Depends(get_current_user), conn=Depends(get_write_connection)):
    """Opening the Events tab clears the badge: the member's "seen up to" moves to now."""
    me = _member(user)
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO nss.event_notice_seen (sangha_sevi_pk, seen_up_to, created_by_sangha_sevi_pk) VALUES (%s, clock_timestamp(), %s)
            ON CONFLICT (sangha_sevi_pk) DO UPDATE SET seen_up_to = clock_timestamp(), updated_at = NOW(), updated_by_sangha_sevi_pk = EXCLUDED.created_by_sangha_sevi_pk
            """,
            (me, me),
        )


# ── Decisions assigned to me (§11) ─────────────────────────────────────

_DECISION_SELECT = f"""
    SELECT d.advisory_board_decision_pk, d.decision_id, e.event_pk, e.event_id, e.start_date AS meeting_date, d.decision_text,
           d.assigned_to_sangha_sevi_pk, ass.sangha_sevi_id AS assigned_to_sangha_sevi_id,
           NULLIF({_person_name_sql('ap')}, '') AS assigned_to_name,
           d.assigned_to_organization_pk, ao.organization_name AS assigned_to_organization_name,
           d.target_date, d.status, d.done_on, d.done_note
      FROM nss.advisory_board_decision d
      JOIN nss.advisory_board_meeting m ON m.advisory_board_meeting_pk = d.advisory_board_meeting_pk
      JOIN nss.event e ON e.event_pk = m.event_pk
      LEFT JOIN nss.sangha_sevi ass ON ass.sangha_sevi_pk = d.assigned_to_sangha_sevi_pk
      LEFT JOIN nss.person ap ON ap.person_pk = ass.person_pk
      LEFT JOIN nss.organization ao ON ao.organization_pk = d.assigned_to_organization_pk
     WHERE d.is_active = TRUE
"""


@router.get("/my-decisions", response_model=list[S.DecisionResponse])
def my_decisions(user: UserContext = Depends(get_current_user), conn=Depends(get_connection)):
    """The Advisory Board decisions assigned to the caller (they see their own decisions only, §11)."""
    me = _member(user)
    with conn.cursor() as cur:
        cur.execute(_DECISION_SELECT + " AND d.assigned_to_sangha_sevi_pk = %s ORDER BY d.status, d.target_date NULLS LAST, d.decision_id",
                    (me,))
        return [S.DecisionResponse(**r) for r in ES.rows(cur)]


def _load_decision(cur, pk, *, lock: bool = False) -> dict:
    cur.execute(_DECISION_SELECT + " AND d.advisory_board_decision_pk = %s" + (" FOR UPDATE OF d" if lock else ""), (str(pk),))
    row = ES.one(cur)
    if row is None:
        raise ES.not_found("Decision not found.")
    return row


@router.patch("/decisions/{advisory_board_decision_pk}", response_model=S.DecisionResponse)
def update_decision(advisory_board_decision_pk: UUID, body: S.DecisionUpdate, user: UserContext = Depends(_MANAGE),
                    conn=Depends(get_write_connection)):
    _require_minutes_access(user)
    with conn.cursor() as cur:
        d = _load_decision(cur, advisory_board_decision_pk, lock=True)
        event = ES.load_event(cur, d["event_pk"])
        sets: dict = {}
        given = body.model_fields_set
        if "decision_text" in given and body.decision_text:
            sets["decision_text"] = body.decision_text.strip()
        for f in ("assigned_to_sangha_sevi_pk", "assigned_to_organization_pk"):
            if f in given:
                sets[f] = str(getattr(body, f)) if getattr(body, f) else None
        if "target_date" in given:
            sets["target_date"] = body.target_date
        if not sets:
            raise ES.invalid("Nothing to change.")
        _check_assignees(cur, sets.get("assigned_to_sangha_sevi_pk"), sets.get("assigned_to_organization_pk"))
        text_change = "decision_text" in sets and sets["decision_text"] != d["decision_text"]
        if text_change and event["status"] == "COMPLETED":
            if not (body.reason or "").strip():
                raise ES.invalid("The meeting is completed: give a reason for correcting the decision's text.")
            ES.add_history(cur, d["event_pk"], "CORRECTED", actor_pk=user.actor_pk, reason=body.reason.strip(),
                           old={"decision_id": d["decision_id"], "decision_text": d["decision_text"]},
                           new={"decision_id": d["decision_id"], "decision_text": sets["decision_text"]})
        cols = ", ".join(f"{c} = %s" for c in sets)
        cur.execute(f"UPDATE nss.advisory_board_decision SET {cols}, updated_at = NOW(), updated_by_sangha_sevi_pk = %s "
                    "WHERE advisory_board_decision_pk = %s", [*sets.values(), user.actor_pk, str(advisory_board_decision_pk)])
        _audit(cur, user, "UPDATE", "advisory_board_decision", advisory_board_decision_pk, f"Updated decision {d['decision_id']}",
               {"changed": sorted(sets)})
        return S.DecisionResponse(**_load_decision(cur, advisory_board_decision_pk))


@router.post("/decisions/{advisory_board_decision_pk}/done", response_model=S.DecisionResponse)
def decision_done(advisory_board_decision_pk: UUID, body: S.DecisionDone, user: UserContext = Depends(_MANAGE),
                  conn=Depends(get_write_connection)):
    """OPEN -> DONE with a closing note (confirmed default 1). DONE is final."""
    _require_minutes_access(user)
    with conn.cursor() as cur:
        d = _load_decision(cur, advisory_board_decision_pk, lock=True)
        if d["status"] == "DONE":
            raise ES.conflict(f"Decision {d['decision_id']} is already done.")
        done_on = body.done_on or ES.today_ist(cur)
        cur.execute("UPDATE nss.advisory_board_decision SET status = 'DONE', done_on = %s, done_note = %s, updated_at = NOW(), "
                    "updated_by_sangha_sevi_pk = %s WHERE advisory_board_decision_pk = %s",
                    (done_on, (body.done_note or "").strip() or None, user.actor_pk, str(advisory_board_decision_pk)))
        _audit(cur, user, "STATUS_CHANGE", "advisory_board_decision", advisory_board_decision_pk, f"Decision {d['decision_id']} done")
        return S.DecisionResponse(**_load_decision(cur, advisory_board_decision_pk))


def _check_assignees(cur, sangha_sevi_pk, organization_pk) -> None:
    if sangha_sevi_pk:
        cur.execute("SELECT 1 FROM nss.sangha_sevi WHERE sangha_sevi_pk = %s AND is_active = TRUE", (sangha_sevi_pk,))
        if cur.fetchone() is None:
            raise ES.invalid("The member a decision is assigned to must have an active Sangha Sevi ID.")
    if organization_pk:
        cur.execute("SELECT 1 FROM nss.organization WHERE organization_pk = %s AND is_active = TRUE", (organization_pk,))
        if cur.fetchone() is None:
            raise ES.invalid("Organization not found.")


# ── An admin cancels someone's registration ─────────────────────────────

@router.post("/registrations/{event_registration_pk}/cancel", response_model=S.RegistrationRow)
def admin_cancel_registration(event_registration_pk: UUID, body: S.ReasonBody, user: UserContext = Depends(_MANAGE),
                              conn=Depends(get_write_connection)):
    with conn.cursor() as cur:
        cur.execute("SELECT event_pk, status FROM nss.event_registration WHERE event_registration_pk = %s AND is_active = TRUE FOR UPDATE",
                    (str(event_registration_pk),))
        row = cur.fetchone()
        if row is None:
            raise ES.not_found("Registration not found.")
        event = ES.load_event(cur, row[0])
        _require_manage(cur, user, event)
        if row[1] == "CANCELLED":
            raise ES.conflict("This registration is already cancelled.")
        cur.execute("UPDATE nss.event_registration SET status = 'CANCELLED', cancelled_at = NOW(), cancelled_by_sangha_sevi_pk = %s, "
                    "cancellation_reason = %s, updated_at = NOW(), updated_by_sangha_sevi_pk = %s WHERE event_registration_pk = %s",
                    (user.actor_pk, body.reason.strip(), user.actor_pk, str(event_registration_pk)))
        _audit(cur, user, "STATUS_CHANGE", "event_registration", event_registration_pk,
               f"Cancelled a registration for {event['event_id']}", {"reason": body.reason.strip()})
        return _registration_rows(cur, row[0], only_pk=event_registration_pk)[0]


_REGISTRATION_ROWS_SQL = f"""
    SELECT r.event_registration_pk, r.sangha_sevi_pk, ss.sangha_sevi_id, NULLIF({_MEMBER_NAME}, '') AS member_name,
           so.organization_name AS sakha_name, md.value_code AS participant_type_code, md.value_name AS participant_type_name,
           r.status, r.registered_at, r.confirmed_at, r.cancelled_at, r.cancellation_reason
      FROM nss.event_registration r
      JOIN nss.sangha_sevi ss ON ss.sangha_sevi_pk = r.sangha_sevi_pk
      JOIN nss.person mp ON mp.person_pk = ss.person_pk
      LEFT JOIN nss.organization so ON so.organization_pk = ss.organization_pk
      JOIN nss.master_data md ON md.master_data_pk = r.participant_type_master_data_pk
     WHERE r.is_active = TRUE AND r.event_pk = %s
"""


def _registration_rows(cur, event_pk, *, only_pk=None) -> list[S.RegistrationRow]:
    if only_pk is not None:
        cur.execute(_REGISTRATION_ROWS_SQL + " AND r.event_registration_pk = %s", (str(event_pk), str(only_pk)))
    else:
        cur.execute(_REGISTRATION_ROWS_SQL + " ORDER BY (r.status = 'CANCELLED'), LOWER(" + _MEMBER_NAME + ")", (str(event_pk),))
    return [S.RegistrationRow(**r) for r in ES.rows(cur)]


# ═══════════════════════════════════════════════════════════════════════
# Events - admin side (EVENT_VIEW / EVENT_MANAGE + scope on the organizer)
# ═══════════════════════════════════════════════════════════════════════

@router.get("", response_model=S.EventListResponse)
def list_events(
    status_filter: str | None = Query(None, alias="status", pattern="^(DRAFT|PUBLISHED|ACTIVE|COMPLETED|CANCELLED)$"),
    programme_type_code: str | None = Query(None, max_length=50),
    organizer_organization_pk: UUID | None = None,
    q: str | None = Query(None, max_length=100),
    date_from: date | None = None, date_to: date | None = None,
    page: int = Query(1, ge=1), page_size: int = Query(25, ge=1, le=100),
    user: UserContext = Depends(_VIEW), conn=Depends(get_connection),
):
    """Every event of the organizations inside the caller's admin scope, drafts included."""
    with conn.cursor() as cur:
        allowed = actor_scope_org_pks(cur, user)
        where: list[str] = []
        params: dict = {"today": ES.today_ist(cur)}
        if allowed is not None:
            where.append("x.organizer_organization_pk::text = ANY(%(orgs)s)")
            params["orgs"] = sorted(allowed)
        if status_filter:
            where.append("x.status = %(st)s")
            params["st"] = status_filter
        if programme_type_code:
            where.append("x.programme_type_code = %(ptc)s")
            params["ptc"] = programme_type_code.strip().upper()
        if organizer_organization_pk:
            where.append("x.organizer_organization_pk = %(org)s")
            params["org"] = str(organizer_organization_pk)
        if q and q.strip():
            where.append("(x.event_name ILIKE %(q)s OR x.event_id ILIKE %(qid)s OR x.organizer_name ILIKE %(q)s)")
            params.update(q=f"%{q.strip()}%", qid=f"{q.strip()}%")
        if date_from:
            where.append("x.end_date >= %(df)s")
            params["df"] = date_from
        if date_to:
            where.append("x.start_date <= %(dt)s")
            params["dt"] = date_to
        return _list(cur, where, params, page, page_size, "x.start_date DESC, x.event_id DESC")


@router.post("", response_model=S.EventDetail, status_code=status.HTTP_201_CREATED)
def create_event(body: S.EventCreate, user: UserContext = Depends(_MANAGE), conn=Depends(get_write_connection)):
    """A new DRAFT event: EVT<n>, its days, its participant types (and, for an Advisory Board meeting, its minutes record).
    No organizer given = the creator's own organization (owner 13-12-2026, event_service.default_organizer); an Advisory
    Board meeting is always organized by the Advisory Board, which is never a choice for anything else."""
    with conn.cursor() as cur:
        ES.start_due_events(cur)
        pt = ES.load_programme_type(cur, body.programme_type_pk)
        if pt["programme_type_code"] == ES.ADVISORY_BOARD_MEETING and not ES.can_see_minutes(user):
            raise ES.forbidden("Advisory Board meetings are organized by the Advisory Board's administrators.")
        organizer = body.organizer_organization_pk
        if organizer is None:
            found = ES.default_organizer(cur, user, pt)
            if found is None:
                raise ES.invalid("Choose the organizer: your admin scope does not name one organization that can organize this programme.")
            organizer = found["organization_pk"]
        require_org_in_scope(cur, user, organizer, "organize events for this organization")
        ES.organizer_check(cur, organizer, pt)
        end = body.end_date or body.start_date
        ES.check_dates(body.start_date, end)
        if body.registration_closes_on and body.registration_closes_on > end:
            raise ES.invalid("Registration cannot close after the event ends.")
        _venue(cur, body.event_location_pk)
        _festival_date(cur, body.festival_calendar_date_pk)
        codes = sorted({c.strip().upper() for c in body.participant_type_codes if c.strip()})
        ES.participant_type_pks(cur, codes)
        event_id = next_id(cur, "EVENT")
        cur.execute(
            """
            INSERT INTO nss.event (event_id, programme_type_pk, event_name, description, organizer_organization_pk, event_location_pk,
                                   start_date, end_date, festival_calendar_date_pk, registration_open, registration_closes_on,
                                   registration_needs_payment, created_by_sangha_sevi_pk)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING event_pk
            """,
            (event_id, str(pt["programme_type_pk"]), body.event_name.strip(), (body.description or "").strip() or None,
             str(organizer), str(body.event_location_pk) if body.event_location_pk else None,
             body.start_date, end, str(body.festival_calendar_date_pk) if body.festival_calendar_date_pk else None,
             body.registration_open, body.registration_closes_on, body.registration_needs_payment, user.actor_pk),
        )
        pk = cur.fetchone()[0]
        ES.sync_days(cur, pk, body.start_date, end, actor_pk=user.actor_pk)
        ES.set_participant_types(cur, pk, codes, actor_pk=user.actor_pk)
        if pt["programme_type_code"] == ES.ADVISORY_BOARD_MEETING:
            cur.execute("INSERT INTO nss.advisory_board_meeting (event_pk, created_by_sangha_sevi_pk) VALUES (%s, %s)", (str(pk), user.actor_pk))
        ES.add_history(cur, pk, "CREATED", actor_pk=user.actor_pk, to_status="DRAFT",
                       new={"start_date": body.start_date, "end_date": end})
        _audit(cur, user, "CREATE", "event", pk, f"Created event {event_id} ({body.event_name.strip()})")
        return _detail(cur, user, pk)


@router.get("/{event_pk}", response_model=S.EventDetail)
def get_event(event_pk: UUID, user: UserContext = Depends(_VIEW), conn=Depends(get_connection)):
    with conn.cursor() as cur:
        event = ES.load_event(cur, event_pk)
        require_org_in_scope(cur, user, event["organizer_organization_pk"], "view this organization's events")
        return _detail(cur, user, event_pk)


@router.patch("/{event_pk}", response_model=S.EventDetail)
def update_event(event_pk: UUID, body: S.EventUpdate, user: UserContext = Depends(_MANAGE), conn=Depends(get_write_connection)):
    """DRAFT: anything. PUBLISHED / ACTIVE: name, description, venue, festival, participant types, registration settings
    (dates change by Reschedule; type and organizer are fixed once published). COMPLETED / CANCELLED: use Correct."""
    with conn.cursor() as cur:
        ES.start_due_events(cur)
        e = ES.load_event(cur, event_pk, lock=True)
        _require_manage(cur, user, e)
        _require_not_final(e)
        given = body.model_fields_set
        draft = e["stored_status"] == "DRAFT"
        sets: dict = {}
        pt = None
        for field in ("programme_type_pk", "organizer_organization_pk", "start_date", "end_date"):
            if field in given and getattr(body, field) is not None and str(getattr(body, field)) != str(e[field]) and not draft:
                raise ES.invalid("Once published, the dates change by Reschedule, and the type and organizer are fixed.")
        if draft and ("programme_type_pk" in given or "organizer_organization_pk" in given):
            pt = ES.load_programme_type(cur, body.programme_type_pk or e["programme_type_pk"])
            if pt["programme_type_code"] == ES.ADVISORY_BOARD_MEETING or e["programme_type_code"] == ES.ADVISORY_BOARD_MEETING:
                if pt["programme_type_code"] != e["programme_type_code"]:
                    raise ES.invalid("An Advisory Board meeting cannot change to or from another type; create a new event instead.")
            org = body.organizer_organization_pk or e["organizer_organization_pk"]
            require_org_in_scope(cur, user, org, "organize events for this organization")
            ES.organizer_check(cur, org, pt)
            sets["programme_type_pk"] = str(pt["programme_type_pk"])
            sets["organizer_organization_pk"] = str(org)
        start, end = e["start_date"], e["end_date"]
        if draft:
            if body.start_date:
                start = body.start_date
            if "end_date" in given:
                end = body.end_date or start
            elif body.start_date:
                end = start + (e["end_date"] - e["start_date"])          # a new start keeps the event's length
        if draft and (start != e["start_date"] or end != e["end_date"]):
            ES.check_dates(start, end)
            sets.update(start_date=start, end_date=end)
        if "event_name" in given and body.event_name:
            sets["event_name"] = body.event_name.strip()
        if "description" in given:
            sets["description"] = (body.description or "").strip() or None
        if "event_location_pk" in given:
            if body.event_location_pk is None and e["stored_status"] != "DRAFT":
                raise ES.invalid("A published event needs a venue.")
            _venue(cur, body.event_location_pk)
            sets["event_location_pk"] = str(body.event_location_pk) if body.event_location_pk else None
        if "festival_calendar_date_pk" in given:
            _festival_date(cur, body.festival_calendar_date_pk)
            sets["festival_calendar_date_pk"] = str(body.festival_calendar_date_pk) if body.festival_calendar_date_pk else None
        for field in ("registration_open", "registration_needs_payment"):
            if field in given and getattr(body, field) is not None:
                sets[field] = getattr(body, field)
        if "registration_closes_on" in given:
            sets["registration_closes_on"] = body.registration_closes_on
        closes = sets.get("registration_closes_on", e["registration_closes_on"])
        if closes and closes > sets.get("end_date", e["end_date"]):
            raise ES.invalid("Registration cannot close after the event ends.")
        if "participant_type_codes" in given and body.participant_type_codes is not None:
            codes = sorted({c.strip().upper() for c in body.participant_type_codes if c.strip()})
            ES.set_participant_types(cur, event_pk, codes, actor_pk=user.actor_pk)
        if not draft and sets.get("registration_open", e["registration_open"]) and not ES.event_participant_types(cur, event_pk):
            raise ES.invalid("Choose at least one participant type before opening registration.")
        if sets:
            cols = ", ".join(f"{c} = %s" for c in sets)
            cur.execute(f"UPDATE nss.event SET {cols}, updated_at = NOW(), updated_by_sangha_sevi_pk = %s WHERE event_pk = %s",
                        [*sets.values(), user.actor_pk, str(event_pk)])
            if "start_date" in sets:
                ES.sync_days(cur, event_pk, start, end, actor_pk=user.actor_pk)
        if not sets and "participant_type_codes" not in given:
            raise ES.invalid("Nothing to change.")
        _audit(cur, user, "UPDATE", "event", event_pk, f"Edited event {e['event_id']}",
               {"changed": sorted(sets) + (["participant_types"] if "participant_type_codes" in given else [])})
        return _detail(cur, user, event_pk)


def _move(cur, user: UserContext, event_pk, target: str) -> dict:
    """Common start of every lifecycle action: catch statuses up, lock, check authority and the move."""
    ES.start_due_events(cur)
    e = ES.load_event(cur, event_pk, lock=True)
    _require_manage(cur, user, e)
    ES.check_move(e["stored_status"], target)
    return e


@router.post("/{event_pk}/publish", response_model=S.EventDetail)
def publish_event(event_pk: UUID, user: UserContext = Depends(_MANAGE), conn=Depends(get_write_connection)):
    """DRAFT -> PUBLISHED: every member sees it (and is notified). Needs a venue, dates not past, and a participant type when
    registration is open. It becomes ACTIVE by itself on its start date (straight away when that is today or earlier)."""
    with conn.cursor() as cur:
        e = _move(cur, user, event_pk, "PUBLISHED")
        today = ES.today_ist(cur)
        if e["event_location_pk"] is None:
            raise ES.invalid("Choose a venue before publishing.")
        if e["end_date"] < today:
            raise ES.invalid("The event's dates are in the past.")
        if e["registration_open"] and not ES.event_participant_types(cur, event_pk):
            raise ES.invalid("Choose at least one participant type before publishing with registration open.")
        cur.execute("UPDATE nss.event SET status = 'PUBLISHED', published_at = NOW(), published_by_sangha_sevi_pk = %s, updated_at = NOW(), "
                    "updated_by_sangha_sevi_pk = %s WHERE event_pk = %s", (user.actor_pk, user.actor_pk, str(event_pk)))
        ES.add_history(cur, event_pk, "PUBLISHED", actor_pk=user.actor_pk, from_status="DRAFT", to_status="PUBLISHED")
        ES.start_due_events(cur)
        _audit(cur, user, "STATUS_CHANGE", "event", event_pk, f"Published event {e['event_id']}")
        return _detail(cur, user, event_pk)


@router.post("/{event_pk}/reschedule", response_model=S.EventDetail)
def reschedule_event(event_pk: UUID, body: S.RescheduleBody, user: UserContext = Depends(_MANAGE), conn=Depends(get_write_connection)):
    """An ACTION, not a status (§5.2): new dates with a reason, kept in the history; the status follows the new dates; the
    days are rebuilt (a day with attendance cannot be dropped); registrations stay and members are notified."""
    with conn.cursor() as cur:
        ES.start_due_events(cur)
        e = ES.load_event(cur, event_pk, lock=True)
        _require_manage(cur, user, e)
        today = ES.today_ist(cur)
        end = body.end_date or body.start_date
        target = ES.reschedule_status(e["status"], body.start_date, end, today)
        if body.start_date == e["start_date"] and end == e["end_date"]:
            raise ES.invalid("These are the event's current dates.")
        if e["registration_closes_on"] and e["registration_closes_on"] > end:
            raise ES.invalid("Registration closes after the new end date; change the closing date first.")
        ES.sync_days(cur, event_pk, body.start_date, end, actor_pk=user.actor_pk)
        cur.execute("UPDATE nss.event SET start_date = %s, end_date = %s, status = %s, updated_at = NOW(), updated_by_sangha_sevi_pk = %s "
                    "WHERE event_pk = %s", (body.start_date, end, target, user.actor_pk, str(event_pk)))
        ES.add_history(cur, event_pk, "RESCHEDULED", actor_pk=user.actor_pk, from_status=e["stored_status"], to_status=target,
                       old={"start_date": e["start_date"], "end_date": e["end_date"]}, new={"start_date": body.start_date, "end_date": end},
                       reason=body.reason.strip())
        _audit(cur, user, "UPDATE", "event", event_pk, f"Rescheduled event {e['event_id']}", {"reason": body.reason.strip()})
        return _detail(cur, user, event_pk)


@router.post("/{event_pk}/cancel", response_model=S.EventDetail)
def cancel_event(event_pk: UUID, body: S.ReasonBody, user: UserContext = Depends(_MANAGE), conn=Depends(get_write_connection)):
    """DRAFT / PUBLISHED / ACTIVE -> CANCELLED with a reason. Final. Registrations stay on record; money already paid stays in Finance."""
    with conn.cursor() as cur:
        e = _move(cur, user, event_pk, "CANCELLED")
        cur.execute("UPDATE nss.event SET status = 'CANCELLED', cancelled_at = NOW(), cancelled_by_sangha_sevi_pk = %s, cancellation_reason = %s, "
                    "updated_at = NOW(), updated_by_sangha_sevi_pk = %s WHERE event_pk = %s",
                    (user.actor_pk, body.reason.strip(), user.actor_pk, str(event_pk)))
        ES.add_history(cur, event_pk, "CANCELLED", actor_pk=user.actor_pk, from_status=e["stored_status"], to_status="CANCELLED",
                       reason=body.reason.strip())
        _audit(cur, user, "STATUS_CHANGE", "event", event_pk, f"Cancelled event {e['event_id']}", {"reason": body.reason.strip()})
        return _detail(cur, user, event_pk)


@router.post("/{event_pk}/complete", response_model=S.EventDetail)
def complete_event(event_pk: UUID, user: UserContext = Depends(_MANAGE), conn=Depends(get_write_connection)):
    """ACTIVE -> COMPLETED on or after its last day. Final; attendance can still be added for 7 days."""
    with conn.cursor() as cur:
        e = _move(cur, user, event_pk, "COMPLETED")
        if ES.today_ist(cur) < e["end_date"]:
            raise ES.invalid(f"The event can be completed on or after its last day ({e['end_date']:%d-%m-%Y}).")
        cur.execute("UPDATE nss.event SET status = 'COMPLETED', completed_at = NOW(), completed_by_sangha_sevi_pk = %s, updated_at = NOW(), "
                    "updated_by_sangha_sevi_pk = %s WHERE event_pk = %s", (user.actor_pk, user.actor_pk, str(event_pk)))
        ES.add_history(cur, event_pk, "COMPLETED", actor_pk=user.actor_pk, from_status="ACTIVE", to_status="COMPLETED")
        _audit(cur, user, "STATUS_CHANGE", "event", event_pk, f"Completed event {e['event_id']}")
        return _detail(cur, user, event_pk)


@router.post("/{event_pk}/correct", response_model=S.EventDetail)
def correct_event(event_pk: UUID, body: S.CorrectBody, user: UserContext = Depends(_MANAGE), conn=Depends(get_write_connection)):
    """A COMPLETED / CANCELLED event's recorded text, with a reason (§5.3). Status and dates never change."""
    with conn.cursor() as cur:
        ES.start_due_events(cur)
        e = ES.load_event(cur, event_pk, lock=True)
        _require_manage(cur, user, e)
        if e["stored_status"] not in ES.FINAL:
            raise ES.invalid("Only a completed or cancelled event is corrected; edit an event that has not finished.")
        sets: dict = {}
        if "event_name" in body.model_fields_set and body.event_name and body.event_name.strip() != e["event_name"]:
            sets["event_name"] = body.event_name.strip()
        if "description" in body.model_fields_set and ((body.description or "").strip() or None) != e["description"]:
            sets["description"] = (body.description or "").strip() or None
        if not sets:
            raise ES.invalid("Nothing to correct.")
        cols = ", ".join(f"{c} = %s" for c in sets)
        cur.execute(f"UPDATE nss.event SET {cols}, updated_at = NOW(), updated_by_sangha_sevi_pk = %s WHERE event_pk = %s",
                    [*sets.values(), user.actor_pk, str(event_pk)])
        ES.add_history(cur, event_pk, "CORRECTED", actor_pk=user.actor_pk, reason=body.reason.strip(),
                       old={k: e[k] for k in sets}, new=sets)
        _audit(cur, user, "UPDATE", "event", event_pk, f"Corrected event {e['event_id']}", {"reason": body.reason.strip()})
        return _detail(cur, user, event_pk)


@router.post("/{event_pk}/copy", response_model=S.EventDetail, status_code=status.HTTP_201_CREATED)
def copy_event(event_pk: UUID, body: S.CopyBody, user: UserContext = Depends(_MANAGE), conn=Depends(get_write_connection)):
    """Next year's event (§5.6): a new DRAFT with the same type, organizer, name, description, venue, participant types,
    registration settings and sessions (by day number), and NEW dates. Registrations, attendance, history, finance, the
    festival link and minutes are not copied."""
    with conn.cursor() as cur:
        ES.start_due_events(cur)
        src = ES.load_event(cur, event_pk)
        _require_manage(cur, user, src)
        pt = ES.load_programme_type(cur, src["programme_type_pk"])
        ES.organizer_check(cur, src["organizer_organization_pk"], pt)
        end = body.end_date or body.start_date
        days = ES.event_dates(body.start_date, end)
        event_id = next_id(cur, "EVENT")
        name = (body.event_name or "").strip() or src["event_name"]
        cur.execute(
            """
            INSERT INTO nss.event (event_id, programme_type_pk, event_name, description, organizer_organization_pk, event_location_pk,
                                   start_date, end_date, registration_open, registration_needs_payment, copied_from_event_pk,
                                   created_by_sangha_sevi_pk)
            SELECT %s, programme_type_pk, %s, description, organizer_organization_pk, event_location_pk, %s, %s,
                   registration_open, registration_needs_payment, event_pk, %s
              FROM nss.event WHERE event_pk = %s RETURNING event_pk
            """,
            (event_id, name, body.start_date, end, user.actor_pk, str(event_pk)),
        )
        pk = cur.fetchone()[0]
        ES.sync_days(cur, pk, body.start_date, end, actor_pk=user.actor_pk)
        ES.set_participant_types(cur, pk, [p["code"] for p in ES.event_participant_types(cur, event_pk)], actor_pk=user.actor_pk)
        cur.execute("SELECT day_number, event_day_pk FROM nss.event_day WHERE event_pk = %s AND is_active = TRUE", (str(pk),))
        new_days = {r[0]: r[1] for r in cur.fetchall()}
        cur.execute(
            "SELECT s.session_name, s.description, d.day_number, s.start_time, s.end_time, s.event_location_pk, s.display_order "
            "FROM nss.event_session s LEFT JOIN nss.event_day d ON d.event_day_pk = s.event_day_pk "
            "WHERE s.event_pk = %s AND s.is_active = TRUE", (str(event_pk),),
        )
        for s in ES.rows(cur):
            number = ES.copied_session_day(s["day_number"], len(days))
            cur.execute(
                "INSERT INTO nss.event_session (event_pk, event_day_pk, session_name, description, start_time, end_time, event_location_pk, "
                "display_order, created_by_sangha_sevi_pk) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)",
                (str(pk), str(new_days[number]) if number else None, s["session_name"], s["description"], s["start_time"], s["end_time"],
                 str(s["event_location_pk"]) if s["event_location_pk"] else None, s["display_order"], user.actor_pk),
            )
        if _is_meeting(src):
            cur.execute("INSERT INTO nss.advisory_board_meeting (event_pk, created_by_sangha_sevi_pk) VALUES (%s, %s)", (str(pk), user.actor_pk))
        ES.add_history(cur, pk, "COPIED", actor_pk=user.actor_pk, to_status="DRAFT", old={"copied_from": src["event_id"]},
                       new={"start_date": body.start_date, "end_date": end})
        _audit(cur, user, "CREATE", "event", pk, f"Copied event {src['event_id']} to {event_id}")
        return _detail(cur, user, pk)


@router.get("/{event_pk}/history", response_model=list[S.HistoryEntry])
def event_history(event_pk: UUID, user: UserContext = Depends(_VIEW), conn=Depends(get_connection)):
    with conn.cursor() as cur:
        e = ES.load_event(cur, event_pk)
        require_org_in_scope(cur, user, e["organizer_organization_pk"], "view this organization's events")
        cur.execute(
            f"""
            SELECT h.action, h.from_status, h.to_status, h.old_values, h.new_values, h.reason, h.created_at,
                   NULLIF({_MEMBER_NAME}, '') AS by_name, ss.sangha_sevi_id AS by_sangha_sevi_id
              FROM nss.event_history h
              LEFT JOIN nss.sangha_sevi ss ON ss.sangha_sevi_pk = h.created_by_sangha_sevi_pk
              LEFT JOIN nss.person mp ON mp.person_pk = ss.person_pk
             WHERE h.event_pk = %s ORDER BY h.created_at, h.event_history_pk
            """,
            (str(event_pk),),
        )
        return [S.HistoryEntry(**r) for r in ES.rows(cur)]


# ── Days and sessions ──────────────────────────────────────────────────

def _managed_open_event(cur, user: UserContext, event_pk) -> dict:
    ES.start_due_events(cur)
    e = ES.load_event(cur, event_pk, lock=True)
    _require_manage(cur, user, e)
    _require_not_final(e)
    return e


@router.patch("/{event_pk}/days/{event_day_pk}", response_model=S.EventDetail)
def update_day(event_pk: UUID, event_day_pk: UUID, body: S.EventDayUpdate, user: UserContext = Depends(_MANAGE),
               conn=Depends(get_write_connection)):
    """A day's own venue (null = the event's) and notes."""
    with conn.cursor() as cur:
        _managed_open_event(cur, user, event_pk)
        cur.execute("SELECT 1 FROM nss.event_day WHERE event_day_pk = %s AND event_pk = %s AND is_active = TRUE", (str(event_day_pk), str(event_pk)))
        if cur.fetchone() is None:
            raise ES.not_found("Day not found.")
        sets: dict = {}
        if "event_location_pk" in body.model_fields_set:
            _venue(cur, body.event_location_pk)
            sets["event_location_pk"] = str(body.event_location_pk) if body.event_location_pk else None
        if "notes" in body.model_fields_set:
            sets["notes"] = (body.notes or "").strip() or None
        if not sets:
            raise ES.invalid("Nothing to change.")
        cols = ", ".join(f"{c} = %s" for c in sets)
        cur.execute(f"UPDATE nss.event_day SET {cols}, updated_at = NOW(), updated_by_sangha_sevi_pk = %s WHERE event_day_pk = %s",
                    [*sets.values(), user.actor_pk, str(event_day_pk)])
        _audit(cur, user, "UPDATE", "event_day", event_day_pk, "Updated an event day", {"changed": sorted(sets)})
        return _detail(cur, user, event_pk)


def _session_day(cur, event_pk, day_pk) -> None:
    if day_pk is None:
        return
    cur.execute("SELECT 1 FROM nss.event_day WHERE event_day_pk = %s AND event_pk = %s AND is_active = TRUE", (str(day_pk), str(event_pk)))
    if cur.fetchone() is None:
        raise ES.invalid("That day is not one of this event's days.")


@router.post("/{event_pk}/sessions", response_model=S.EventDetail, status_code=status.HTTP_201_CREATED)
def add_session(event_pk: UUID, body: S.SessionCreate, user: UserContext = Depends(_MANAGE), conn=Depends(get_write_connection)):
    with conn.cursor() as cur:
        _managed_open_event(cur, user, event_pk)
        _session_day(cur, event_pk, body.event_day_pk)
        _venue(cur, body.event_location_pk)
        cur.execute(
            "INSERT INTO nss.event_session (event_pk, event_day_pk, session_name, description, start_time, end_time, event_location_pk, "
            "display_order, created_by_sangha_sevi_pk) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING event_session_pk",
            (str(event_pk), str(body.event_day_pk) if body.event_day_pk else None, body.session_name.strip(),
             (body.description or "").strip() or None, body.start_time, body.end_time,
             str(body.event_location_pk) if body.event_location_pk else None, body.display_order, user.actor_pk),
        )
        pk = cur.fetchone()[0]
        _audit(cur, user, "CREATE", "event_session", pk, f"Added session {body.session_name.strip()}")
        return _detail(cur, user, event_pk)


@router.patch("/{event_pk}/sessions/{event_session_pk}", response_model=S.EventDetail)
def update_session(event_pk: UUID, event_session_pk: UUID, body: S.SessionUpdate, user: UserContext = Depends(_MANAGE),
                   conn=Depends(get_write_connection)):
    with conn.cursor() as cur:
        _managed_open_event(cur, user, event_pk)
        cur.execute("SELECT start_time, end_time FROM nss.event_session WHERE event_session_pk = %s AND event_pk = %s AND is_active = TRUE",
                    (str(event_session_pk), str(event_pk)))
        row = cur.fetchone()
        if row is None:
            raise ES.not_found("Session not found.")
        sets: dict = {}
        given = body.model_fields_set
        if "session_name" in given and body.session_name:
            sets["session_name"] = body.session_name.strip()
        if "description" in given:
            sets["description"] = (body.description or "").strip() or None
        if "event_day_pk" in given:
            _session_day(cur, event_pk, body.event_day_pk)
            sets["event_day_pk"] = str(body.event_day_pk) if body.event_day_pk else None
        if "event_location_pk" in given:
            _venue(cur, body.event_location_pk)
            sets["event_location_pk"] = str(body.event_location_pk) if body.event_location_pk else None
        for f in ("start_time", "end_time"):
            if f in given:
                sets[f] = getattr(body, f)
        if "display_order" in given and body.display_order is not None:
            sets["display_order"] = body.display_order
        start, end = sets.get("start_time", row[0]), sets.get("end_time", row[1])
        if start and end and end <= start:
            raise ES.invalid("A session must end after it starts.")
        if not sets:
            raise ES.invalid("Nothing to change.")
        cols = ", ".join(f"{c} = %s" for c in sets)
        cur.execute(f"UPDATE nss.event_session SET {cols}, updated_at = NOW(), updated_by_sangha_sevi_pk = %s WHERE event_session_pk = %s",
                    [*sets.values(), user.actor_pk, str(event_session_pk)])
        _audit(cur, user, "UPDATE", "event_session", event_session_pk, "Updated a session", {"changed": sorted(sets)})
        return _detail(cur, user, event_pk)


@router.delete("/{event_pk}/sessions/{event_session_pk}", response_model=S.EventDetail)
def delete_session(event_pk: UUID, event_session_pk: UUID, user: UserContext = Depends(_MANAGE), conn=Depends(get_write_connection)):
    with conn.cursor() as cur:
        _managed_open_event(cur, user, event_pk)
        cur.execute("UPDATE nss.event_session SET is_active = FALSE, deleted_at = NOW(), deleted_by_sangha_sevi_pk = %s "
                    "WHERE event_session_pk = %s AND event_pk = %s AND is_active = TRUE RETURNING event_session_pk",
                    (user.actor_pk, str(event_session_pk), str(event_pk)))
        if cur.fetchone() is None:
            raise ES.not_found("Session not found.")
        _audit(cur, user, "DELETE", "event_session", event_session_pk, "Removed a session")
        return _detail(cur, user, event_pk)


# ── Registrations and attendance markers ───────────────────────────────

@router.get("/{event_pk}/registrations", response_model=S.RegistrationListResponse)
def event_registrations(event_pk: UUID, user: UserContext = Depends(_VIEW), conn=Depends(get_connection)):
    with conn.cursor() as cur:
        e = ES.load_event(cur, event_pk)
        require_org_in_scope(cur, user, e["organizer_organization_pk"], "view this organization's events")
        items = _registration_rows(cur, event_pk)
    counts = {s: sum(1 for i in items if i.status == s) for s in ES.REGISTRATION_STATUSES}
    return S.RegistrationListResponse(items=items, total=len(items), counts=counts)


_MARKER_SQL = f"""
    SELECT m.event_attendance_marker_pk, m.sangha_sevi_pk, ss.sangha_sevi_id, NULLIF({_MEMBER_NAME}, '') AS member_name,
           so.organization_name AS sakha_name
      FROM nss.event_attendance_marker m
      JOIN nss.sangha_sevi ss ON ss.sangha_sevi_pk = m.sangha_sevi_pk
      JOIN nss.person mp ON mp.person_pk = ss.person_pk
      LEFT JOIN nss.organization so ON so.organization_pk = ss.organization_pk
     WHERE m.event_pk = %s AND m.is_active = TRUE
"""


def _markers(cur, event_pk) -> list[S.MarkerRow]:
    cur.execute(_MARKER_SQL + " ORDER BY LOWER(" + _MEMBER_NAME + ")", (str(event_pk),))
    return [S.MarkerRow(**r) for r in ES.rows(cur)]


@router.get("/{event_pk}/markers", response_model=list[S.MarkerRow])
def list_markers(event_pk: UUID, user: UserContext = Depends(_VIEW), conn=Depends(get_connection)):
    with conn.cursor() as cur:
        e = ES.load_event(cur, event_pk)
        require_org_in_scope(cur, user, e["organizer_organization_pk"], "view this organization's events")
        return _markers(cur, event_pk)


@router.post("/{event_pk}/markers", response_model=list[S.MarkerRow], status_code=status.HTTP_201_CREATED)
def add_marker(event_pk: UUID, body: S.MarkerAdd, user: UserContext = Depends(_MANAGE), conn=Depends(get_write_connection)):
    """Name a member - any active Sangha Sevi, from any Sakha - to mark attendance at this event (§7)."""
    with conn.cursor() as cur:
        e = _managed_open_event(cur, user, event_pk)
        cur.execute("SELECT 1 FROM nss.sangha_sevi WHERE sangha_sevi_pk = %s AND is_active = TRUE", (str(body.sangha_sevi_pk),))
        if cur.fetchone() is None:
            raise ES.invalid("An attendance marker needs an active Sangha Sevi ID.")
        cur.execute("SELECT 1 FROM nss.event_attendance_marker WHERE event_pk = %s AND sangha_sevi_pk = %s AND is_active = TRUE",
                    (str(event_pk), str(body.sangha_sevi_pk)))
        if cur.fetchone():
            raise ES.conflict("This member already marks attendance at this event.")
        cur.execute("INSERT INTO nss.event_attendance_marker (event_pk, sangha_sevi_pk, created_by_sangha_sevi_pk) VALUES (%s, %s, %s) "
                    "RETURNING event_attendance_marker_pk", (str(event_pk), str(body.sangha_sevi_pk), user.actor_pk))
        pk = cur.fetchone()[0]
        _audit(cur, user, "CREATE", "event_attendance_marker", pk, f"Named an attendance marker for {e['event_id']}")
        return _markers(cur, event_pk)


@router.delete("/{event_pk}/markers/{event_attendance_marker_pk}", response_model=list[S.MarkerRow])
def remove_marker(event_pk: UUID, event_attendance_marker_pk: UUID, user: UserContext = Depends(_MANAGE), conn=Depends(get_write_connection)):
    with conn.cursor() as cur:
        ES.start_due_events(cur)
        e = ES.load_event(cur, event_pk, lock=True)
        _require_manage(cur, user, e)
        cur.execute("UPDATE nss.event_attendance_marker SET is_active = FALSE, deleted_at = NOW(), deleted_by_sangha_sevi_pk = %s "
                    "WHERE event_attendance_marker_pk = %s AND event_pk = %s AND is_active = TRUE RETURNING event_attendance_marker_pk",
                    (user.actor_pk, str(event_attendance_marker_pk), str(event_pk)))
        if cur.fetchone() is None:
            raise ES.not_found("Marker not found.")
        _audit(cur, user, "DELETE", "event_attendance_marker", event_attendance_marker_pk, f"Removed an attendance marker from {e['event_id']}")
        return _markers(cur, event_pk)


# ── Advisory Board minutes and decisions (§11) ─────────────────────────

def _meeting(cur, event_pk) -> tuple[dict, dict]:
    e = ES.load_event(cur, event_pk)
    if not _is_meeting(e):
        raise ES.invalid("Minutes and decisions belong to Advisory Board meetings only.")
    cur.execute(
        f"""
        SELECT m.advisory_board_meeting_pk, m.minutes_text, m.minutes_recorded_on, NULLIF({_MEMBER_NAME}, '') AS recorded_by_name
          FROM nss.advisory_board_meeting m
          LEFT JOIN nss.sangha_sevi ss ON ss.sangha_sevi_pk = m.minutes_recorded_by_sangha_sevi_pk
          LEFT JOIN nss.person mp ON mp.person_pk = ss.person_pk
         WHERE m.event_pk = %s AND m.is_active = TRUE
        """,
        (str(event_pk),),
    )
    m = ES.one(cur)
    if m is None:
        raise ES.not_found("This meeting has no minutes record.")
    return e, m


@router.get("/{event_pk}/minutes", response_model=S.MinutesResponse)
def get_minutes(event_pk: UUID, user: UserContext = Depends(get_current_user), conn=Depends(get_connection)):
    _require_minutes_access(user)
    with conn.cursor() as cur:
        _e, m = _meeting(cur, event_pk)
        return S.MinutesResponse(event_pk=event_pk, minutes_text=m["minutes_text"], minutes_recorded_on=m["minutes_recorded_on"],
                                 recorded_by_name=m["recorded_by_name"])


@router.put("/{event_pk}/minutes", response_model=S.MinutesResponse)
def put_minutes(event_pk: UUID, body: S.MinutesBody, user: UserContext = Depends(_MANAGE), conn=Depends(get_write_connection)):
    """Record or change the minutes. Once the meeting is COMPLETED a change is a correction with a reason (§11, §5.3)."""
    _require_minutes_access(user)
    with conn.cursor() as cur:
        ES.start_due_events(cur)
        e, m = _meeting(cur, event_pk)
        if e["status"] == "CANCELLED":
            raise ES.invalid("This meeting was cancelled.")
        if body.minutes_recorded_on > ES.today_ist(cur):
            raise ES.invalid("Minutes cannot be dated in the future.")
        text = body.minutes_text.strip()
        if e["status"] == "COMPLETED" and m["minutes_text"] is not None and text != m["minutes_text"]:
            if not (body.reason or "").strip():
                raise ES.invalid("The meeting is completed: give a reason for correcting its minutes.")
            ES.add_history(cur, event_pk, "CORRECTED", actor_pk=user.actor_pk, reason=body.reason.strip(),
                           old={"minutes": "changed"}, new={"minutes_recorded_on": body.minutes_recorded_on})
        cur.execute("UPDATE nss.advisory_board_meeting SET minutes_text = %s, minutes_recorded_on = %s, minutes_recorded_by_sangha_sevi_pk = %s, "
                    "updated_at = NOW(), updated_by_sangha_sevi_pk = %s WHERE advisory_board_meeting_pk = %s",
                    (text, body.minutes_recorded_on, user.actor_pk, user.actor_pk, str(m["advisory_board_meeting_pk"])))
        _audit(cur, user, "UPDATE", "advisory_board_meeting", m["advisory_board_meeting_pk"], f"Recorded minutes of {e['event_id']}")
        _e, m = _meeting(cur, event_pk)
        return S.MinutesResponse(event_pk=event_pk, minutes_text=m["minutes_text"], minutes_recorded_on=m["minutes_recorded_on"],
                                 recorded_by_name=m["recorded_by_name"])


@router.get("/{event_pk}/decisions", response_model=list[S.DecisionResponse])
def list_decisions(event_pk: UUID, user: UserContext = Depends(get_current_user), conn=Depends(get_connection)):
    _require_minutes_access(user)
    with conn.cursor() as cur:
        _meeting(cur, event_pk)
        cur.execute(_DECISION_SELECT + " AND e.event_pk = %s ORDER BY d.decision_id", (str(event_pk),))
        return [S.DecisionResponse(**r) for r in ES.rows(cur)]


@router.post("/{event_pk}/decisions", response_model=S.DecisionResponse, status_code=status.HTTP_201_CREATED)
def add_decision(event_pk: UUID, body: S.DecisionCreate, user: UserContext = Depends(_MANAGE), conn=Depends(get_write_connection)):
    """A decision of the meeting: ABD<n>, the text, who it is assigned to (a member and / or an organization), an optional target date."""
    _require_minutes_access(user)
    with conn.cursor() as cur:
        ES.start_due_events(cur)
        e, m = _meeting(cur, event_pk)
        if e["status"] == "CANCELLED":
            raise ES.invalid("This meeting was cancelled.")
        member = str(body.assigned_to_sangha_sevi_pk) if body.assigned_to_sangha_sevi_pk else None
        org = str(body.assigned_to_organization_pk) if body.assigned_to_organization_pk else None
        _check_assignees(cur, member, org)
        decision_id = next_id(cur, "ADVISORY_BOARD_DECISION")
        cur.execute(
            "INSERT INTO nss.advisory_board_decision (decision_id, advisory_board_meeting_pk, decision_text, assigned_to_sangha_sevi_pk, "
            "assigned_to_organization_pk, target_date, created_by_sangha_sevi_pk) VALUES (%s, %s, %s, %s, %s, %s, %s) "
            "RETURNING advisory_board_decision_pk",
            (decision_id, str(m["advisory_board_meeting_pk"]), body.decision_text.strip(), member, org, body.target_date, user.actor_pk),
        )
        pk = cur.fetchone()[0]
        _audit(cur, user, "CREATE", "advisory_board_decision", pk, f"Recorded decision {decision_id} of {e['event_id']}")
        return S.DecisionResponse(**_load_decision(cur, pk))
