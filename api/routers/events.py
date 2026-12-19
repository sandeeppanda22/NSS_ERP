"""
NSS ERP — Programmes & Events router (Module #21, Tier 8).

Authority: docs/03_Solution/modules/programmes_events/06_programmes_events_owner_decisions.md
(SOL-MOD21-006, FROZEN 12-12-2026, §17 addendum). The rules live in api/services/event_service.py;
event ATTENDANCE (owned by Attendance, frozen BR-029) is in api/routers/attendance.py.

Who may do what (§3):
  * every member with an active Sangha Sevi ID (login only): published events of every Sakha,
    register / cancel their own registration, their notices, the events they are named to mark;
  * EVENT_VIEW / EVENT_MANAGE + admin scope on the event's ORGANIZER: drafts, create / edit /
    publish / reschedule / cancel / complete / correct / copy, days, sessions, registrations,
    attendance markers, venues (no President step, no seat check - decision #5);
  * EVENT_CONFIGURE: programme types.
A meeting is never an event (owner 14-12-2026, SOL-MOD21-006 §19): meetings, their minutes and
decisions are Governance's (api/routers/governance_meetings.py, SOL-GOV-006).

Static paths are declared before /{event_pk} (a UUID path parameter would otherwise answer 422 for
"/venues"). Every write first catches stored statuses up (event_service.start_due_events).
"""

from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status

from api.database import get_connection
from api.dependencies.auth import get_current_user, get_write_connection
from api.dependencies.rbac import require_any_permission, require_permission
from api.helpers import log_audit, next_id
from api.routers import finance as FIN
from api.routers import finance_setup as FIN_SETUP
from api.routers.governance import _person_name_sql
from api.schemas import events as S
from api.schemas import finance as FS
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


def _require_manage(cur, user: UserContext, event: dict) -> None:
    require_org_in_scope(cur, user, event["organizer_organization_pk"], "manage this organization's events")


def _require_not_final(event: dict) -> None:
    if event["status"] in ES.FINAL:
        raise ES.invalid(f"This event is {event['status'].lower()}: only its recorded text can be corrected.")


def _venue(cur, venue_pk) -> None:
    if venue_pk is None:
        return
    cur.execute("SELECT 1 FROM nss.event_location WHERE event_location_pk = %s AND is_active = TRUE", (str(venue_pk),))
    if cur.fetchone() is None:
        raise ES.invalid("Venue not found.")


def _venue_pk(cur, user: UserContext, venue_pk, venue_org_pk):
    """The venue named by a create / edit: a venue from the list, or (§21) an organization's premises - own premises, another
    Sakha, the standing ones - made into its venue row on first use. Never both."""
    if venue_pk is not None and venue_org_pk is not None:
        raise ES.invalid("Choose one venue: a place from the list or an organization's premises, not both.")
    if venue_org_pk is not None:
        return ES.premises_venue(cur, venue_org_pk, actor_pk=user.actor_pk)
    _venue(cur, venue_pk)
    return str(venue_pk) if venue_pk else None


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
        # A member sees the collection of a paid event - and of any event with a live Pranami head, so its Pranami can be paid on the
        # event page (owner 18-12-2026), even when the "needs a fixed Pranami" flag was not ticked when the head was set up.
        "collection": collection if collection and (can_manage or e["registration_needs_payment"]
                                                    or (collection.get("finance_head_pk") and collection.get("head_status") == "ACTIVE")) else None,
        "can_manage": can_manage,
    }
    may_mark = can_manage or ES.is_marker(cur, event_pk, user)
    problem = ES.marking_problem(e, today)
    data["can_mark"] = may_mark and problem is None
    data["marking_problem"] = problem if may_mark else None
    if not member_view and ES.can_view_event_admin(cur, user, e):
        # §20.3 / §20.5: the numbers and the money, live, for the organizer's admins.
        data["numbers"] = ES.event_numbers(cur, e)
        data["money"] = ES.event_money(cur, e)
        linked = data["money"]["scope"] is not None
        data["can_change_finance_link"] = ES.can_change_finance_link(cur, user, e)
        data["can_set_finance_link"] = data["can_change_finance_link"] or (can_manage and not linked)
    if member_view and user.sangha_sevi_pk is not None:
        data["asked"] = ES.is_asked(cur, e, user.sangha_sevi_pk)
        data["my_answer"] = ES.my_answer(cur, event_pk, user.sangha_sevi_pk)
        data["answer_problem"] = ES.answer_problem(e, today) if data["asked"] else None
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
           pt.status,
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
        manage = user.has_permission("EVENT_MANAGE")
        default_org = ES.default_organizer(cur, user) if manage else None
        own = ES.own_organizers(cur, user) if manage else []
        fixed = ES.fixed_venues(cur) if manage else []
    return S.EventReference(
        statuses=list(ES.STATUSES), registration_statuses=list(ES.REGISTRATION_STATUSES),
        participant_types=participant_types, programme_types=programme_types,
        festivals=festivals, festival_dates=festival_dates,
        max_event_days=ES.MAX_EVENT_DAYS, late_marking_days=ES.LATE_MARKING_DAYS,
        can_view=user.has_any_permission("EVENT_VIEW", "EVENT_MANAGE"), can_manage=user.has_permission("EVENT_MANAGE"),
        can_configure=user.has_permission("EVENT_CONFIGURE"),
        default_organizer=default_org, own_organizers=own, fixed_venues=fixed,
    )


# ═══════════════════════════════════════════════════════════════════════
# Programme types (EVENT_CONFIGURE)
# ═══════════════════════════════════════════════════════════════════════

def _check_organizer_types(cur, codes: list[str]) -> list[str]:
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
    if ES.ADVISORY_BOARD_TYPE in codes:
        raise ES.invalid("The Advisory Board organizes no event; its meetings are recorded in Governance.")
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
        organizers = _check_organizer_types(cur, body.allowed_organizer_type_codes or list(ES.DEFAULT_ORGANIZER_TYPES))
        cur.execute("SELECT 1 FROM nss.programme_type WHERE programme_type_code = %s", (code,))
        if cur.fetchone():
            raise ES.conflict(f"A programme type {code} already exists.")
        _require_new_type_name(cur, body.programme_type_name)
        pk = _insert_programme_type(cur, user, code, body.programme_type_name.strip(), (body.description or "").strip() or None,
                                    organizers, body.is_annual, body.default_festival_master_pk)
        return _programme_type(cur, pk)


@router.post("/programme-types/quick", response_model=S.ProgrammeTypeResponse, status_code=status.HTTP_201_CREATED)
def quick_add_programme_type(body: S.ProgrammeTypeQuickAdd, user: UserContext = Depends(_MANAGE), conn=Depends(get_write_connection)):
    """Owner 17-12-2026 (§21): a new type added from the event form's dropdown by anyone who can create events - the name only.
    The code is made from the name, the organizer levels are the defaults; the list is NSS-wide, so everyone sees it next time.
    Restricting a type's levels, the annual flag and the default festival stay on the Programme Types screen (EVENT_CONFIGURE)."""
    name = body.programme_type_name.strip()
    if not name:
        raise ES.invalid("Type the programme type's name.")
    with conn.cursor() as cur:
        _require_new_type_name(cur, name)
        cur.execute("SELECT programme_type_code FROM nss.programme_type")
        code = ES.programme_type_code_from_name(name, {r[0] for r in cur.fetchall()})
        pk = _insert_programme_type(cur, user, code, name, None, list(ES.DEFAULT_ORGANIZER_TYPES), False, None)
        return _programme_type(cur, pk)


def _require_new_type_name(cur, name: str) -> None:
    """The same name twice is one type (§21; capitals ignored): say which one, and that a switched-off one is switched on instead."""
    cur.execute("SELECT programme_type_name, status FROM nss.programme_type WHERE is_active = TRUE AND LOWER(BTRIM(programme_type_name)) = LOWER(BTRIM(%s))",
                (name,))
    row = cur.fetchone()
    if row:
        raise ES.conflict(f"The programme type {row[0]} is already in the list." if row[1] == "ACTIVE" else
                          f"The programme type {row[0]} exists but is switched off; switch it on under Programme Types.")


def _insert_programme_type(cur, user: UserContext, code: str, name: str, description, organizers: list[str], is_annual: bool,
                           festival_pk) -> str:
    """The one INSERT of a programme type (the Programme Types screen and the event form's quick add)."""
    cur.execute(
        """
        INSERT INTO nss.programme_type (programme_type_code, programme_type_name, description, allowed_organizer_type_codes,
                                        is_annual, default_festival_master_pk, created_by_sangha_sevi_pk)
        VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING programme_type_pk
        """,
        (code, name, description, organizers, is_annual, str(festival_pk) if festival_pk else None, user.actor_pk),
    )
    pk = cur.fetchone()[0]
    _audit(cur, user, "CREATE", "programme_type", pk, f"Created programme type {code}")
    return pk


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
            sets["allowed_organizer_type_codes"] = _check_organizer_types(cur, body.allowed_organizer_type_codes)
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
    SELECT l.event_location_pk, l.location_id, l.location_name, """ + ES.VENUE_ADDRESS_SQL + """ AS address_text, l.district_pk,
           d.district_name, l.pin_code, l.map_link, l.notes, l.organization_pk,
           (SELECT COUNT(*) FROM nss.event e WHERE e.event_location_pk = l.event_location_pk AND e.is_active = TRUE) AS event_count
      FROM nss.event_location l LEFT JOIN nss.district d ON d.district_pk = l.district_pk""" + ES.VENUE_ORG_JOINS_SQL + """
     WHERE l.is_active = TRUE
"""


def _venue_row(cur, pk) -> S.VenueResponse:
    cur.execute(_VENUE_SELECT + " AND l.event_location_pk = %s", (str(pk),))
    row = ES.one(cur)
    if row is None:
        raise ES.not_found("Venue not found.")
    return S.VenueResponse(**row)


def _not_premises(venue: S.VenueResponse) -> None:
    """§21: an organization's premises venue follows the organization (its name and address); it is not edited or removed here."""
    if venue.organization_pk is not None:
        raise ES.invalid("This venue is an organization's premises: its address is the organization's, and it is not edited or removed here.")


@router.get("/venue-sakhas", response_model=list[S.VenueSakha])
def venue_sakhas(q: str = Query("", max_length=100), user: UserContext = Depends(_MANAGE), conn=Depends(get_connection)):
    """§21: the "another Sakha" venue search - every active Sakha with a premises address, NSS-wide (a venue is a place, not an authority)."""
    with conn.cursor() as cur:
        return [S.VenueSakha(**r) for r in ES.venue_sakhas(cur, q)]


@router.get("/venues", response_model=list[S.VenueResponse])
def list_venues(q: str | None = Query(None, max_length=100),
                include_premises: bool = Query(False, description="§21: also the organizations' premises venues (the list shows other places only)"),
                user: UserContext = Depends(_VIEW), conn=Depends(get_connection)):
    sql = _VENUE_SELECT + ("" if include_premises else " AND l.organization_pk IS NULL")
    with conn.cursor() as cur:
        if q and q.strip():
            cur.execute(sql + " AND (l.location_name ILIKE %s OR l.location_id ILIKE %s) ORDER BY LOWER(l.location_name) LIMIT 200",
                        (f"%{q.strip()}%", f"{q.strip()}%"))
        else:
            cur.execute(sql + " ORDER BY LOWER(l.location_name) LIMIT 500")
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
        _not_premises(_venue_row(cur, event_location_pk))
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
        _not_premises(_venue_row(cur, event_location_pk))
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
    """Any active member registers for any published event (answer B); every member is a participant (§20.1). A paid event waits
    for its Pranami (PENDING_PAYMENT); Finance confirms it when the payment is booked. A member of the organizing body who registers
    while the question is open is answering Yes (§20.2.4)."""
    me = _member(user)
    with conn.cursor() as cur:
        ES.start_due_events(cur)
        today = ES.today_ist(cur)
        event = ES.load_event(cur, event_pk, today=today, lock=True)
        if event["published_at"] is None:
            raise ES.not_found()
        cur.execute("SELECT 1 FROM nss.sangha_sevi WHERE sangha_sevi_pk = %s AND is_active = TRUE", (me,))
        if cur.fetchone() is None:
            raise ES.forbidden("Only members with an active Sangha Sevi ID can register.")
        cur.execute("SELECT 1 FROM nss.event_registration WHERE event_pk = %s AND sangha_sevi_pk = %s AND is_active = TRUE "
                    "AND status <> 'CANCELLED'", (str(event_pk), me))
        if cur.fetchone():
            raise ES.conflict("You are already registered for this event.")
        if ES.answer_problem(event, today) is None and ES.is_asked(cur, event, me):
            ES.set_answer(cur, event=event, sangha_sevi_pk=me, answer="YES", actor_pk=user.actor_pk, today=today)
            _audit(cur, user, "CREATE", "event_registration", event_pk, f"Answered Yes (registered) for {event['event_id']}")
            return _my_registration(cur, ES._live_registration(cur, event_pk, me)["event_registration_pk"], today)
        problem = ES.registration_problem(event, today)
        if problem:
            raise ES.invalid(problem)
        if event["registration_needs_payment"]:
            collection = ES.collection_of(cur, event_pk)
            if collection is None or collection["finance_head_pk"] is None or collection["head_status"] != "ACTIVE":
                raise ES.invalid("Registration opens when the organizer has set up payment for this event.")
        pk, reg_status = ES.create_registration(cur, event=event, sangha_sevi_pk=me, actor_pk=user.actor_pk)
        _audit(cur, user, "CREATE", "event_registration", pk, f"Registered for {event['event_id']}", {"status": reg_status})
        return _my_registration(cur, pk, today)


@router.put("/published/{event_pk}/answer", response_model=S.EventDetail)
def answer_question(event_pk: UUID, body: S.AnswerBody, user: UserContext = Depends(get_current_user), conn=Depends(get_write_connection)):
    """"Will you attend?" (§20.2): a member of the organizing body answers Yes / No / Maybe, and may change it until the first day.
    Yes registers them; No / Maybe cancels a registration made by an earlier Yes. Login only."""
    me = _member(user)
    with conn.cursor() as cur:
        ES.start_due_events(cur)
        today = ES.today_ist(cur)
        event = ES.load_event(cur, event_pk, today=today, lock=True)
        if event["published_at"] is None:
            raise ES.not_found()
        before = ES.my_answer(cur, event_pk, me)
        result = ES.set_answer(cur, event=event, sangha_sevi_pk=me, answer=body.answer, actor_pk=user.actor_pk, today=today)
        _audit(cur, user, "UPDATE" if before else "CREATE", "event_attendance_response", event_pk,
               f"Answered {body.answer.title()} for {event['event_id']}", {"from": before, **result})
        return _detail(cur, user, event_pk, member_view=True)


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
        # §20.2: an open "Will you attend?" stays a notice (and counts on the badge) until it is answered.
        questions = [{"kind": "ATTENDANCE_QUESTION", "event_pk": q["event_pk"], "event_id": q["event_id"], "event_name": q["event_name"],
                      "organizer_name": q["organizer_name"], "start_date": q["start_date"], "end_date": q["end_date"], "reason": None,
                      "at": q["published_at"], "unseen": True} for q in ES.questions_for(cur, me, ES.today_ist(cur))]
    unseen = (items[0]["unseen_count"] if items else 0) + len(questions)
    merged = sorted(questions + items, key=lambda i: i["at"], reverse=True)[:ES.MAX_NOTICES]
    return S.NoticeListResponse(items=[S.Notice(**{k: i[k] for k in S.Notice.model_fields}) for i in merged], unseen_count=unseen)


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
    """A new DRAFT event: EVT<n>, its days and its participant types. No organizer given = the creator's own organization
    (owner 13-12-2026, event_service.default_organizer); the Advisory Board organizes no event (§19)."""
    with conn.cursor() as cur:
        ES.start_due_events(cur)
        pt = ES.load_programme_type(cur, body.programme_type_pk)
        organizer = body.organizer_organization_pk
        if organizer is None:
            found = ES.default_organizer(cur, user, pt)
            if found is None:
                raise ES.invalid("Choose the organizer: your admin scope does not name one organization that can organize this programme.")
            organizer = found["organization_pk"]
        require_org_in_scope(cur, user, organizer, "organize events for this organization")
        ES.organizer_check(cur, organizer, pt)
        ES.require_own_organizer(cur, user, organizer, pt)
        end = body.end_date or body.start_date
        ES.check_dates(body.start_date, end)
        if body.registration_closes_on and body.registration_closes_on > end:
            raise ES.invalid("Registration cannot close after the event ends.")
        venue_pk = _venue_pk(cur, user, body.event_location_pk, body.venue_organization_pk)
        _festival_date(cur, body.festival_calendar_date_pk)
        money_problem = ES.money_setup_problem(
            financial_scope_pk=body.financial_scope_pk, create_sub_scope=body.create_sub_scope, global_scope_pk=body.global_scope_pk,
            pranami_amount=body.pranami_amount, pranami_account_pk=body.pranami_account_pk, registration_open=body.registration_open)
        if money_problem:
            raise ES.invalid(money_problem)
        codes = sorted({c.strip().upper() for c in body.participant_type_codes if c.strip()})
        ES.participant_type_pks(cur, codes)
        # All or nothing (§22): a refused money step (no finance role, a taken sub-scope, an account without a gateway) leaves no
        # half-made event, scope or head behind - the same way Finance's own event setup works.
        cur.execute("SAVEPOINT event_create")
        try:
            pk, event_id = _insert_event(cur, conn, user, body, pt, organizer, venue_pk, end, codes)
        except HTTPException:
            cur.execute("ROLLBACK TO SAVEPOINT event_create")
            raise
        cur.execute("RELEASE SAVEPOINT event_create")
        _audit(cur, user, "CREATE", "event", pk, f"Created event {event_id} ({body.event_name.strip()})")
        return _detail(cur, user, pk)


def _insert_event(cur, conn, user: UserContext, body: S.EventCreate, pt: dict, organizer, venue_pk, end, codes) -> tuple:
    """The writes of a new event: the row, its money (§22), its days and participant types, the history line. Returns (pk, event_id)."""
    event_id = next_id(cur, "EVENT")
    cur.execute(
        """
        INSERT INTO nss.event (event_id, programme_type_pk, event_name, description, organizer_organization_pk, event_location_pk,
                               start_date, end_date, festival_calendar_date_pk, registration_open, registration_closes_on,
                               registration_needs_payment, planned_income, planned_spending, created_by_sangha_sevi_pk)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING event_pk
        """,
        (event_id, str(pt["programme_type_pk"]), body.event_name.strip(), (body.description or "").strip() or None,
         str(organizer), venue_pk,
         body.start_date, end, str(body.festival_calendar_date_pk) if body.festival_calendar_date_pk else None,
         body.registration_open, body.registration_closes_on, body.registration_needs_payment or body.pranami_amount is not None,
         body.planned_income, body.planned_spending, user.actor_pk),
    )
    pk = cur.fetchone()[0]
    scope_pk = body.financial_scope_pk
    if body.create_sub_scope:
        # §22: this year's sub-scope (and, when missing, the programme's global scope) made by Finance's own create-scope.
        scope_pk = _make_year_sub_scope(cur, conn, user, organizer, pt, body.global_scope_pk)
    if scope_pk is not None:
        # §20.5.2: the event names its year sub-scope (an existing one picked, or the one just made).
        ES.link_scope(cur, event=ES.load_event(cur, pk), scope_pk=scope_pk, actor_pk=user.actor_pk)
    ES.sync_days(cur, pk, body.start_date, end, actor_pk=user.actor_pk)
    ES.set_participant_types(cur, pk, codes, actor_pk=user.actor_pk)
    if body.pranami_amount is not None:
        # §22: the fixed Pranami head INTO the linked sub-scope, by Finance's own event-Pranami setup (§20.4).
        _make_event_pranami(conn, user, pk, organizer, body.pranami_amount, body.pranami_account_pk)
    ES.add_history(cur, pk, "CREATED", actor_pk=user.actor_pk, to_status="DRAFT", new={"start_date": body.start_date, "end_date": end})
    return pk, event_id


def _make_year_sub_scope(cur, conn, user: UserContext, organizer, pt: dict, global_scope_pk) -> str:
    """§22: this financial year's sub-scope of the event's money (e.g. Rasa 2026) under a global scope of the organizer - the chosen one,
    else the one named after the programme type, made when missing. Both through Finance's own POST /finance/scopes handler (its finance-
    administrator, scope, current-year and FIN-BR-069 rules); a free sub-scope already there for the year is reused."""
    if not user.has_permission("FINANCE_MANAGE"):
        raise ES.forbidden("Only a finance administrator of the organizer makes the event's year sub-scope.")
    year = FIN.current_year(cur)
    if year is None or year["status"] == "CLOSED":
        raise ES.invalid("There is no financial year open for a new sub-scope; choose an existing one or set the money up later.")
    if global_scope_pk is None:
        cur.execute("SELECT financial_scope_pk FROM nss.financial_scope WHERE is_active = TRUE AND status = 'ACTIVE' AND scope_type = 'EVENT' "
                    "AND organization_pk = %s AND financial_year_pk IS NULL AND parent_scope_pk IS NULL "
                    "AND LOWER(BTRIM(scope_name)) = LOWER(BTRIM(%s)) ORDER BY created_at LIMIT 1", (str(organizer), pt["programme_type_name"]))
        found = cur.fetchone()
        # Called as a plain function, Finance's handler returns its row as a dict (FastAPI builds ScopeResponse only for HTTP callers).
        global_scope_pk = found[0] if found else FIN.create_scope(
            FS.ScopeCreate(scope_name=pt["programme_type_name"], scope_type="EVENT", organization_pk=organizer, activate=True),
            user, conn)["financial_scope_pk"]
    if str(global_scope_pk) not in {str(g["financial_scope_pk"]) for g in ES.global_scope_options(cur, organizer)}:
        raise ES.invalid("That global scope is not an active Event scope of the organizer spanning years.")
    sub = ES.year_sub_scope_of(cur, global_scope_pk, year["financial_year_pk"])
    if sub is not None:
        problem = ES.reusable_sub_scope_problem(sub)
        if problem:
            raise ES.conflict(problem)
        return str(sub["financial_scope_pk"])
    cur.execute("SELECT scope_name FROM nss.financial_scope WHERE financial_scope_pk = %s", (str(global_scope_pk),))
    made = FIN.create_scope(
        FS.ScopeCreate(scope_name=f"{cur.fetchone()[0]} {year['year_code']}", scope_type="EVENT", organization_pk=organizer,
                       financial_year_pk=year["financial_year_pk"], parent_scope_pk=global_scope_pk, activate=True),
        user, conn)
    return str(made["financial_scope_pk"])


def _make_event_pranami(conn, user: UserContext, event_pk, organizer, amount, account_pk) -> None:
    """§22: the event's fixed Pranami, by Finance's own POST /finance/events handler for an event (§20.4: a ONE_TIME head in the event's
    year sub-scope, paid into the organizer's account). FINANCE_CONFIGURE is that route's own gate."""
    if not user.has_permission("FINANCE_CONFIGURE"):
        raise ES.forbidden("Only the organizer's Treasurer or a finance administrator sets the event's Pranami.")
    FIN_SETUP.create_event(FS.EventCreate(organization_pk=organizer, collection_account_pk=account_pk, event_pk=event_pk, fixed_amount=amount),
                           user, conn)


@router.get("/money-options", response_model=S.MoneyOptions)
def money_options(organization_pk: UUID | None = Query(None, description="The organizer (required)"), user: UserContext = Depends(_MANAGE),
                  conn=Depends(get_connection)):
    """§22: what the event form's Money section offers for this organizer - the year sub-scopes to pick, and for a finance administrator
    the global scopes a new one may go under, the current year and the receiving accounts."""
    if organization_pk is None:
        raise ES.invalid("Name the organizer (organization_pk).")
    with conn.cursor() as cur:
        require_org_in_scope(cur, user, organization_pk, "organize events for this organization")
        finance_admin = user.has_permission("FINANCE_MANAGE") and FIN._is_finance_admin(cur, user, organization_pk)
        can_pranami = user.has_permission("FINANCE_CONFIGURE") and FIN._is_finance_admin(cur, user, organization_pk)
        year = FIN.current_year(cur)
        year_problem = (None if year is not None and year["status"] != "CLOSED"
                        else "There is no financial year open for a new sub-scope.")
        accounts: list = []
        if can_pranami:
            cur.execute("SELECT financial_account_pk, account_label, is_default FROM nss.financial_account WHERE is_active = TRUE "
                        "AND status = 'ACTIVE' AND organization_pk = %s ORDER BY is_default DESC, LOWER(account_label)", (str(organization_pk),))
            accounts = ES.rows(cur)
        return S.MoneyOptions(
            finance_admin=finance_admin, can_set_pranami=can_pranami,
            year_code=year["year_code"] if year else None, year_problem=year_problem,
            sub_scopes=ES.sub_scope_options(cur, organization_pk),
            global_scopes=ES.global_scope_options(cur, organization_pk) if finance_admin else [],
            accounts=accounts,
        )


@router.get("/sub-scopes", response_model=list[S.SubScopeOption])
def sub_scopes(organization_pk: UUID | None = Query(None, description="The organizer (required)"), user: UserContext = Depends(_MANAGE),
               conn=Depends(get_connection)):
    """The year sub-scopes an event of this organizer may keep its money in (§20.5.2): made by its finance administrator, picked here."""
    if organization_pk is None:
        raise ES.invalid("Name the organizer (organization_pk).")
    with conn.cursor() as cur:
        require_org_in_scope(cur, user, organization_pk, "organize events for this organization")
        return [S.SubScopeOption(**r) for r in ES.sub_scope_options(cur, organization_pk)]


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
            org = body.organizer_organization_pk or e["organizer_organization_pk"]
            require_org_in_scope(cur, user, org, "organize events for this organization")
            ES.organizer_check(cur, org, pt)
            if "organizer_organization_pk" in given and str(org) != str(e["organizer_organization_pk"]):
                ES.require_own_organizer(cur, user, org, pt)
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
        if "event_location_pk" in given or "venue_organization_pk" in given:
            venue_pk = _venue_pk(cur, user, body.event_location_pk, body.venue_organization_pk)
            if venue_pk is None and e["stored_status"] != "DRAFT":
                raise ES.invalid("A published event needs a venue.")
            sets["event_location_pk"] = venue_pk
        if "festival_calendar_date_pk" in given:
            _festival_date(cur, body.festival_calendar_date_pk)
            sets["festival_calendar_date_pk"] = str(body.festival_calendar_date_pk) if body.festival_calendar_date_pk else None
        for field in ("registration_open", "registration_needs_payment"):
            if field in given and getattr(body, field) is not None:
                sets[field] = getattr(body, field)
        if "registration_closes_on" in given:
            sets["registration_closes_on"] = body.registration_closes_on
        for field in ("planned_income", "planned_spending"):            # §20.5.5: the plan, changeable in any open status
            if field in given:
                sets[field] = getattr(body, field)
        closes = sets.get("registration_closes_on", e["registration_closes_on"])
        if closes and closes > sets.get("end_date", e["end_date"]):
            raise ES.invalid("Registration cannot close after the event ends.")
        if "participant_type_codes" in given and body.participant_type_codes is not None:
            codes = sorted({c.strip().upper() for c in body.participant_type_codes if c.strip()})
            ES.set_participant_types(cur, event_pk, codes, actor_pk=user.actor_pk)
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
    """DRAFT -> PUBLISHED: every member sees it (and is notified), and the organizing body's members are asked "Will you attend?"
    (§20.2). Needs a venue and dates not past. It becomes ACTIVE by itself on its start date (straight away when that is today or earlier)."""
    with conn.cursor() as cur:
        e = _move(cur, user, event_pk, "PUBLISHED")
        today = ES.today_ist(cur)
        if e["event_location_pk"] is None:
            raise ES.invalid("Choose a venue before publishing.")
        if e["end_date"] < today:
            raise ES.invalid("The event's dates are in the past.")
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
    registration settings and sessions (by day number), and NEW dates. Registrations, attendance, history, finance and the
    festival link are not copied."""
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

# ── The event's money (§20.5): its year sub-scope in Finance ───────────

@router.put("/{event_pk}/finance-link", response_model=S.EventDetail)
def set_finance_link(event_pk: UUID, body: S.FinanceLinkBody, user: UserContext = Depends(get_current_user),
                     conn=Depends(get_write_connection)):
    """Name the year sub-scope the event's money is kept in (§20.5.2-3). While none is set, the event's admin (EVENT_MANAGE + scope on the
    organizer) may set it; once set, only the organizer's Treasurer (by seat) or a finance administrator changes it."""
    with conn.cursor() as cur:
        e = ES.load_event(cur, event_pk, lock=True)
        _require_not_final(e)
        current = ES.event_scope(cur, event_pk)
        if not ES.can_change_finance_link(cur, user, e):
            if current is not None:
                raise ES.forbidden("Only the organizer's Treasurer or a finance administrator can change where this event's money is kept.")
            if not ES.can_manage_event(cur, user, e):
                raise ES.forbidden("Only the event's admin, the organizer's Treasurer or a finance administrator can set where its money is kept.")
        before = ES.link_scope(cur, event=e, scope_pk=body.financial_scope_pk, actor_pk=user.actor_pk)
        _audit(cur, user, "UPDATE", "event", event_pk, f"Event {e['event_id']} keeps its money in another scope" if before else
               f"Event {e['event_id']} keeps its money in a year sub-scope",
               {"from": str(before["financial_scope_pk"]) if before else None, "to": str(body.financial_scope_pk)})
        return _detail(cur, user, event_pk)


_MONEY_ENTRIES_SQL = f"""
    SELECT t.financial_transaction_pk, t.transaction_reference, t.transaction_date, t.amount, t.description, t.status,
           t.transaction_type, h.finance_head_pk, h.head_name, NULLIF({_MEMBER_NAME}, '') AS member_name
      FROM nss.financial_transaction t
      JOIN nss.finance_head h ON h.finance_head_pk = t.finance_head_pk
      LEFT JOIN nss.sangha_sevi ss ON ss.sangha_sevi_pk = t.sangha_sevi_pk
      LEFT JOIN nss.person mp ON mp.person_pk = ss.person_pk
     WHERE t.financial_scope_pk = %s AND t.is_active = TRUE AND t.status IN ('POSTED', 'SETTLED')
       AND t.transaction_type IN ('INCOME', 'EXPENSE')
     ORDER BY LOWER(h.head_name), t.transaction_date DESC, t.transaction_reference
     LIMIT 2000
"""


@router.get("/{event_pk}/money", response_model=S.EventMoneyDetail)
def event_money_detail(event_pk: UUID, user: UserContext = Depends(_VIEW), conn=Depends(get_connection)):
    """"See the details" (§20.5.5): the plan, the money in and spent, and the actual money head by head with the entries behind each -
    read from Finance (POSTED / SETTLED entries of the event's year sub-scope)."""
    with conn.cursor() as cur:
        e = ES.load_event(cur, event_pk)
        require_org_in_scope(cur, user, e["organizer_organization_pk"], "view this organization's events")
        money = ES.event_money(cur, e)
        heads: dict[str, dict] = {}
        if money["scope"] is not None:
            cur.execute(_MONEY_ENTRIES_SQL, (str(money["scope"]["financial_scope_pk"]),))
            for r in ES.rows(cur):
                head = heads.setdefault(str(r["finance_head_pk"]), {"finance_head_pk": r["finance_head_pk"], "head_name": r["head_name"],
                                                                     "direction": r["transaction_type"], "total": 0, "entries": []})
                head["total"] += r["amount"]
                head["entries"].append(r)
        return S.EventMoneyDetail(**money, heads=list(heads.values()))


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
