"""
NSS ERP — governance meetings (SOL-GOV-006, FROZEN 14-12-2026). ``/api/v1/governance/meetings``.

Every rule is in api/services/meeting_service.py; this router checks who is calling, calls the rules and shapes the answer.
A meeting is a Governance record, never an event (SOL-MOD21-006 §19). Every endpoint is login-only: authority comes from the
caller's live SEAT (the convening body's Secretary schedules, holds, records attendance, minutes and decisions - M-1, no
permission or administrator login stands in), from MEMBERSHIP of the meeting's body (agenda, minutes, attendance and decisions
- M-8), or from GOVERNANCE_VIEW / GOVERNANCE_MANAGE + admin scope (date, status and attendance count only - M-8a).

  GET    /reference                     kinds, statuses, the caller's bodies and what they may convene
  GET    ""                             the meetings the caller may see (filters: body, status, kind, dates)
  POST   ""                             schedule a meeting (the convening body's Secretary)
  GET    /my-decisions                  the decisions assigned to the caller (M-12)
  GET    /notices, POST /notices/seen   in-app notices of scheduled / rescheduled / cancelled meetings (§10)
  PATCH  /decisions/{pk}                change a decision while OPEN (the Secretary)
  POST   /decisions/{pk}/done           mark it done (the person it is assigned to, M-11)
  GET    /{pk}                          the meeting (full for members, restricted for administrators)
  PATCH  /{pk}                          agenda / time / venue / place / UPBS link while SCHEDULED
  POST   /{pk}/reschedule | /cancel | /held
  PUT    /{pk}/minutes                  write or correct the minutes (a correction keeps the old text, M-9)
  GET    /{pk}/history
  POST   /{pk}/decisions                record a decision (optionally the one a Finance step rests on, M-18)
  GET    /{pk}/register | /live, POST /{pk}/marks, GET /{pk}/member-lookup   the live attendance register

Static paths are declared before /{meeting_pk}.
"""

from datetime import date, datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query, Request, Response, status

from api.config import settings
from api.database import get_connection
from api.dependencies.auth import get_current_user, get_write_connection
from api.rate_limit import limiter, user_or_ip_key
from api.routers.governance import _person_name_sql
from api.schemas import governance_meetings as S
from api.services import live_register as LR
from api.services import meeting_service as MS
from api.services import seat_service
from api.services.event_service import forbidden, invalid, one, rows, today_ist
from api.services.local_mahila_service import is_female
from api.services.rbac_service import UserContext

router = APIRouter(prefix="/api/v1/governance/meetings", tags=["Governance meetings"])

_NAME = _person_name_sql("mp")


# ═══════════════════════════════════════════════════════════════════════
# Shared helpers
# ═══════════════════════════════════════════════════════════════════════

def _member(user: UserContext) -> str:
    if user.sangha_sevi_pk is None:
        raise forbidden("Only members with a Sangha Sevi ID can do this.")
    return str(user.sangha_sevi_pk)


def _title(m: dict) -> str:
    kind = m["meeting_kind"]
    if kind == "COMBINED":
        return "Combined meeting of the Kendra Governing Body and the Advisory Board"
    if kind in MS.GENERAL_KINDS:
        return f"General Body of {m.get('organization_name') or 'the Sangha'}"
    body = m.get("convening_body")
    return body["body_name"] if body else m["meeting_id"]


def _place(m: dict) -> str | None:
    return m.get("location_name") or m.get("place_text")


def _summary(m: dict, full: bool) -> S.MeetingSummary:
    data = {
        "governance_meeting_pk": m["governance_meeting_pk"], "meeting_id": m["meeting_id"], "meeting_kind": m["meeting_kind"],
        "title": _title(m), "bodies": m["bodies"], "meeting_date": m["meeting_date"], "status": m["status"],
        "attendance_count": m["attendance_count"], "full_view": full,
    }
    if full:
        data.update(start_time=m["start_time"], end_time=m["end_time"], place=_place(m))
    return S.MeetingSummary(**data)


def _load_seen(cur, user: UserContext, meeting_pk, *, lock: bool = False) -> tuple[dict, dict]:
    meeting = MS.load(cur, meeting_pk, lock=lock)
    return meeting, MS.require_sees(cur, user, meeting)


def _load_for_secretary(cur, user: UserContext, meeting_pk) -> dict:
    meeting = MS.load(cur, meeting_pk, lock=True)
    body = meeting["convening_body"] or {}
    MS.require_secretary(cur, user, MS.convening_body_pk(meeting), body.get("body_name", "this body"))
    return meeting


_DECISION_SELECT = f"""
    SELECT d.governance_meeting_decision_pk, d.decision_id, d.governance_meeting_pk, m.meeting_id, m.meeting_date, d.decision_text,
           d.assigned_to_sangha_sevi_pk, ass.sangha_sevi_id AS assigned_to_sangha_sevi_id, NULLIF({_person_name_sql('ap')}, '') AS assigned_to_name,
           d.target_date, d.status, d.done_on, d.done_note
      FROM nss.governance_meeting_decision d
      JOIN nss.governance_meeting m ON m.governance_meeting_pk = d.governance_meeting_pk
      LEFT JOIN nss.sangha_sevi ass ON ass.sangha_sevi_pk = d.assigned_to_sangha_sevi_pk
      LEFT JOIN nss.person ap ON ap.person_pk = ass.person_pk
     WHERE d.is_active = TRUE
"""


def _decisions(cur, user: UserContext, where: str, params: list, titles: dict) -> list[S.DecisionResponse]:
    cur.execute(_DECISION_SELECT + f" AND {where} ORDER BY d.status, d.target_date NULLS LAST, d.decision_id", params)
    out = []
    for d in rows(cur):
        out.append(S.DecisionResponse(
            **d, meeting_title=titles.get(str(d["governance_meeting_pk"]), d["meeting_id"]),
            can_mark_done=d["status"] == "OPEN" and user.sangha_sevi_pk is not None
            and str(d["assigned_to_sangha_sevi_pk"] or "") == str(user.sangha_sevi_pk),
        ))
    return out


def _frequency(cur, m: dict) -> S.Frequency | None:
    body = m.get("convening_body") or {}
    key = MS.frequency_key(m["meeting_kind"], body.get("body_type_code"))
    minimum = MS.MIN_PER_YEAR.get(key) if key else None
    if minimum is None or (m["meeting_kind"] == "BODY" and body.get("organization_pk") is not None):
        return None
    start, end = MS.financial_year_of(m["meeting_date"])
    if m["meeting_kind"] == "GENERAL_BODY":
        cur.execute("SELECT COUNT(*) FROM nss.governance_meeting WHERE is_active = TRUE AND status = 'HELD' AND meeting_kind = 'GENERAL_BODY' "
                    "AND meeting_date BETWEEN %s AND %s", (start, end))
    else:
        cur.execute("SELECT COUNT(*) FROM nss.governance_meeting m JOIN nss.governance_meeting_body mb ON mb.governance_meeting_pk = m.governance_meeting_pk "
                    "AND mb.is_convening AND mb.is_active WHERE m.is_active AND m.status = 'HELD' AND m.meeting_kind = 'BODY' "
                    "AND mb.body_master_pk = %s AND m.meeting_date BETWEEN %s AND %s", (str(body["body_master_pk"]), start, end))
    return S.Frequency(year_start=start, year_end=end, held=cur.fetchone()[0], minimum=minimum)


def _attendees(cur, meeting_pk) -> list[S.AttendeeRow]:
    return [S.AttendeeRow(**{k: r[k] for k in ("sangha_sevi_pk", "sangha_sevi_id", "member_name", "sakha_name")})
            for r in LR.current_marks(cur, LR.MEETING_ATTENDANCE, meeting_pk)]


def _detail(cur, user: UserContext, meeting_pk) -> S.MeetingDetail:
    m, who = _load_seen(cur, user, meeting_pk)
    full = who["member"] or who["secretary"]
    data = _summary(m, full).model_dump()
    data.update(is_member=who["member"], is_secretary=who["secretary"])
    if full:
        body = m.get("convening_body") or {}
        today = today_ist(cur)
        data.update(
            organization_name=m["organization_name"], event_location_pk=m["event_location_pk"], location_name=m["location_name"],
            place_text=m["place_text"], event_pk=m["event_pk"], event_id=m["event_id"], event_name=m["event_name"], agenda=m["agenda"],
            cancellation_reason=m["cancellation_reason"], minutes_text=m["minutes_text"], minutes_recorded_on=m["minutes_recorded_on"],
            attendees=_attendees(cur, meeting_pk),
            decisions=_decisions(cur, user, "d.governance_meeting_pk = %s", [str(meeting_pk)], {str(meeting_pk): _title(m)}),
            presiding=MS.presiding(m["meeting_kind"], body.get("body_type_code")),
            quorum=MS.quorum(body.get("body_type_code") if body.get("organization_pk") is None else None, m["meeting_kind"], m["attendance_count"]),
            frequency=_frequency(cur, m),
        )
        problem = None
        if m["status"] != "SCHEDULED":
            problem = f"The meeting is {m['status'].lower()}."
        elif m["meeting_date"] > today:
            problem = "A meeting is recorded as held only on or after its date."
        data.update(can_hold=who["secretary"] and problem is None, hold_problem=problem if who["secretary"] else None)
    elif m["status"] == "CANCELLED":
        data.update(cancellation_reason=None)
    return S.MeetingDetail(**data)


# ═══════════════════════════════════════════════════════════════════════
# Reference, list, schedule
# ═══════════════════════════════════════════════════════════════════════

@router.get("/reference", response_model=S.MeetingReference)
def reference(user: UserContext = Depends(get_current_user), conn=Depends(get_connection)):
    with conn.cursor() as cur:
        my_bodies = []
        sat = seat_service.body_pks_sat_on(cur, user.sangha_sevi_pk)
        if sat:
            cur.execute(
                """
                SELECT bm.body_master_pk, bm.body_name, bt.body_type_code
                  FROM nss.body_master bm JOIN nss.body_type_master bt ON bt.body_type_master_pk = bm.body_type_master_pk
                 WHERE bm.body_master_pk = ANY(%s::uuid[]) AND bm.is_active = TRUE ORDER BY bm.body_name
                """,
                (sorted(sat),),
            )
            bodies = rows(cur)                          # read BEFORE the next query on this cursor replaces the result
            secretary_of = seat_service.seat_body_pks_held(cur, user.person_pk, MS.SECRETARY)
            my_bodies = [S.MyBody(**b, is_secretary=str(b["body_master_pk"]) in secretary_of) for b in bodies]

        def secretary_of_type(body_type):
            body = MS.nss_wide_body(cur, body_type)
            return body is not None and MS.is_secretary(cur, user, body["body_master_pk"])

        kendra_secretary = secretary_of_type(MS.KENDRA_GB)
        return S.MeetingReference(
            kinds=list(MS.KINDS), statuses=list(MS.STATUSES), my_bodies=my_bodies,
            can_convene_combined=kendra_secretary, can_convene_general_body=kendra_secretary,
            can_convene_mahila_general_body=secretary_of_type(MS.MAHILA_GB),
            sits_on_body=bool(sat), is_admin_viewer=user.has_any_permission("GOVERNANCE_VIEW", "GOVERNANCE_MANAGE"),
        )


@router.get("", response_model=S.MeetingListResponse)
def list_meetings(
    body_master_pk: UUID | None = Query(None),
    status_code: str | None = Query(None, alias="status", pattern="^(SCHEDULED|HELD|CANCELLED)$"),
    meeting_kind: str | None = Query(None, pattern="^(BODY|COMBINED|GENERAL_BODY|MAHILA_GENERAL_BODY)$"),
    date_from: date | None = None, date_to: date | None = None,
    user: UserContext = Depends(get_current_user), conn=Depends(get_connection),
):
    """The meetings the caller may see: those of the bodies they sit on, the General Bodies they belong to, and - for an
    administrator - those in their scope (date, status and attendance count only, M-8a)."""
    with conn.cursor() as cur:
        sat = sorted(seat_service.body_pks_sat_on(cur, user.sangha_sevi_pk))
        admin = user.has_any_permission("GOVERNANCE_VIEW", "GOVERNANCE_MANAGE")
        where = ["(EXISTS (SELECT 1 FROM nss.governance_meeting_body mb WHERE mb.governance_meeting_pk = m.governance_meeting_pk "
                 "AND mb.is_active AND mb.body_master_pk = ANY(%s::uuid[])) OR m.meeting_kind IN ('GENERAL_BODY', 'MAHILA_GENERAL_BODY') OR %s)"]
        params: list = [sat, admin]
        if body_master_pk is not None:
            where.append("EXISTS (SELECT 1 FROM nss.governance_meeting_body mb2 WHERE mb2.governance_meeting_pk = m.governance_meeting_pk "
                         "AND mb2.is_active AND mb2.body_master_pk = %s)")
            params.append(str(body_master_pk))
        for col, value in (("m.status", status_code), ("m.meeting_kind", meeting_kind)):
            if value:
                where.append(f"{col} = %s")
                params.append(value)
        if date_from:
            where.append("m.meeting_date >= %s")
            params.append(date_from)
        if date_to:
            where.append("m.meeting_date <= %s")
            params.append(date_to)
        items = []
        for m in MS.list_meetings(cur, " AND ".join(where), params):
            who = MS.access(cur, user, m)
            if who["member"] or who["secretary"] or who["admin_view"]:
                items.append(_summary(m, who["member"] or who["secretary"]))
    return S.MeetingListResponse(items=items, total=len(items))


@router.post("", response_model=S.MeetingDetail, status_code=status.HTTP_201_CREATED)
def schedule_meeting(body: S.MeetingCreate, user: UserContext = Depends(get_current_user), conn=Depends(get_write_connection)):
    """Schedule a meeting: GM<n> is made for it. The convening body's seated Secretary only (M-1): a body's own Secretary; the
    Kendra Secretary for a combined meeting and the Kendra's General Body; the Mahila Secretary for the Mahila General Body."""
    _member(user)
    with conn.cursor() as cur:
        pk = MS.schedule(cur, user, kind=body.meeting_kind, body_master_pk=body.body_master_pk, meeting_date=body.meeting_date,
                         start_time=body.start_time, end_time=body.end_time, event_location_pk=body.event_location_pk,
                         place_text=body.place_text, agenda=body.agenda, event_pk=body.event_pk)
        return _detail(cur, user, pk)


# ═══════════════════════════════════════════════════════════════════════
# The caller's own: decisions and notices
# ═══════════════════════════════════════════════════════════════════════

@router.get("/my-decisions", response_model=list[S.DecisionResponse])
def my_decisions(user: UserContext = Depends(get_current_user), conn=Depends(get_connection)):
    """The decisions assigned to the caller (M-12: shown on the dashboard of a body member)."""
    me = _member(user)
    with conn.cursor() as cur:
        cur.execute("SELECT DISTINCT d.governance_meeting_pk FROM nss.governance_meeting_decision d "
                    "WHERE d.is_active AND d.assigned_to_sangha_sevi_pk = %s", (me,))
        pks = [str(r[0]) for r in cur.fetchall()]
        titles = {}
        if pks:
            for m in MS.list_meetings(cur, "m.governance_meeting_pk = ANY(%s::uuid[])", [pks]):
                titles[str(m["governance_meeting_pk"])] = _title(m)
        return _decisions(cur, user, "d.assigned_to_sangha_sevi_pk = %s", [me], titles)


_NOTICE_CANDIDATES_SQL = f"""
    SELECT h.action AS kind, m.governance_meeting_pk, h.reason, h.created_at AS at
      FROM nss.governance_meeting_history h
      JOIN nss.governance_meeting m ON m.governance_meeting_pk = h.governance_meeting_pk AND m.is_active = TRUE
     WHERE h.action IN ('SCHEDULED', 'RESCHEDULED', 'CANCELLED')
       AND h.created_at >= NOW() - INTERVAL '{MS.NOTICE_LOOKBACK_DAYS} days'
       AND (EXISTS (SELECT 1 FROM nss.governance_meeting_body mb WHERE mb.governance_meeting_pk = m.governance_meeting_pk
                     AND mb.is_active AND mb.body_master_pk = ANY(%(sat)s::uuid[]))
            OR (m.meeting_kind = 'GENERAL_BODY' AND %(general)s) OR (m.meeting_kind = 'MAHILA_GENERAL_BODY' AND %(mahila)s))
     ORDER BY h.created_at DESC
     LIMIT {MS.MAX_NOTICES * 2}
"""


def _notices(cur, user: UserContext) -> tuple[list[S.MeetingNotice], int]:
    me = _member(user)
    sat = sorted(seat_service.body_pks_sat_on(cur, me))
    cur.execute(MS.GENERAL_BODY_SQL, {"pks": [me], "on": today_ist(cur)})
    general = cur.fetchone() is not None
    cur.execute(_NOTICE_CANDIDATES_SQL, {"sat": sat, "general": general, "mahila": is_female(cur, me)})
    found = rows(cur)
    cur.execute("SELECT seen_up_to FROM nss.governance_meeting_notice_seen WHERE sangha_sevi_pk = %s", (me,))
    seen = (one(cur) or {}).get("seen_up_to")
    meetings = {}
    pks = sorted({str(n["governance_meeting_pk"]) for n in found})
    if pks:
        meetings = {str(m["governance_meeting_pk"]): m for m in MS.list_meetings(cur, "m.governance_meeting_pk = ANY(%s::uuid[])", [pks])}
    items = []
    for n in found:
        m = meetings.get(str(n["governance_meeting_pk"]))
        if m is None or (m["meeting_kind"] in MS.GENERAL_KINDS and not MS.is_member(cur, user, m)):
            continue
        items.append(S.MeetingNotice(kind=n["kind"], governance_meeting_pk=m["governance_meeting_pk"], meeting_id=m["meeting_id"],
                                     title=_title(m), meeting_date=m["meeting_date"], reason=n["reason"], at=n["at"],
                                     unseen=seen is None or n["at"] > seen))
        if len(items) >= MS.MAX_NOTICES:
            break
    return items, sum(1 for i in items if i.unseen)


@router.get("/notices", response_model=S.MeetingNoticeListResponse)
def notices(user: UserContext = Depends(get_current_user), conn=Depends(get_connection)):
    """In-app notices (§10): the meetings of the caller's bodies and General Bodies scheduled, rescheduled or cancelled lately."""
    with conn.cursor() as cur:
        items, unseen = _notices(cur, user)
    return S.MeetingNoticeListResponse(items=items, unseen_count=unseen)


@router.post("/notices/seen", status_code=status.HTTP_204_NO_CONTENT)
def notices_seen(user: UserContext = Depends(get_current_user), conn=Depends(get_write_connection)):
    me = _member(user)
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO nss.governance_meeting_notice_seen (sangha_sevi_pk, seen_up_to, created_by_sangha_sevi_pk) VALUES (%s, clock_timestamp(), %s)
            ON CONFLICT (sangha_sevi_pk) DO UPDATE SET seen_up_to = clock_timestamp(), updated_at = NOW(), updated_by_sangha_sevi_pk = EXCLUDED.created_by_sangha_sevi_pk
            """,
            (me, me),
        )


# ═══════════════════════════════════════════════════════════════════════
# Decisions (by their own pk)
# ═══════════════════════════════════════════════════════════════════════

def _decision_for_secretary(cur, user: UserContext, decision_pk) -> tuple[dict, dict]:
    d = MS.load_decision(cur, decision_pk, lock=True)
    return d, _load_for_secretary(cur, user, d["governance_meeting_pk"])


def _one_decision(cur, user: UserContext, decision_pk, meeting: dict) -> S.DecisionResponse:
    found = _decisions(cur, user, "d.governance_meeting_decision_pk = %s", [str(decision_pk)],
                       {str(meeting["governance_meeting_pk"]): _title(meeting)})
    return found[0]


@router.patch("/decisions/{governance_meeting_decision_pk}", response_model=S.DecisionResponse)
def update_decision(governance_meeting_decision_pk: UUID, body: S.DecisionUpdate, user: UserContext = Depends(get_current_user),
                    conn=Depends(get_write_connection)):
    """The Secretary changes an OPEN decision: its text (with a reason, kept in the audit trail), its assignee (a member of the
    body, M-10) or its target date."""
    with conn.cursor() as cur:
        d, meeting = _decision_for_secretary(cur, user, governance_meeting_decision_pk)
        if d["status"] != "OPEN":
            raise invalid(f"Decision {d['decision_id']} is done; it is final.")
        given = body.model_fields_set
        sets: dict = {}
        if "decision_text" in given and body.decision_text and body.decision_text.strip() != d["decision_text"]:
            MS.require_text(body.reason, "The reason for changing the decision")
            sets["decision_text"] = body.decision_text.strip()
        if "assigned_to_sangha_sevi_pk" in given:
            pk = body.assigned_to_sangha_sevi_pk
            if pk is not None and not MS.members_among(cur, meeting, [pk]):
                raise invalid("A decision is assigned to a member of this meeting's body only.")
            sets["assigned_to_sangha_sevi_pk"] = str(pk) if pk else None
        if "target_date" in given:
            sets["target_date"] = body.target_date
        if not sets:
            raise invalid("Nothing to change.")
        cols = ", ".join(f"{c} = %s" for c in sets)
        cur.execute(f"UPDATE nss.governance_meeting_decision SET {cols}, updated_at = NOW(), updated_by_sangha_sevi_pk = %s "
                    "WHERE governance_meeting_decision_pk = %s", [*sets.values(), user.actor_pk, str(governance_meeting_decision_pk)])
        MS.audit(cur, user, "UPDATE", "governance_meeting_decision", governance_meeting_decision_pk, f"Changed decision {d['decision_id']}",
                 {"changed": sorted(sets), "reason": (body.reason or "").strip() or None,
                  "old_text": d["decision_text"] if "decision_text" in sets else None})
        return _one_decision(cur, user, governance_meeting_decision_pk, meeting)


@router.post("/decisions/{governance_meeting_decision_pk}/done", response_model=S.DecisionResponse)
def decision_done(governance_meeting_decision_pk: UUID, body: S.DecisionDone, user: UserContext = Depends(get_current_user),
                  conn=Depends(get_write_connection)):
    """The person a decision is assigned to marks it done (M-11); done is final."""
    me = _member(user)
    with conn.cursor() as cur:
        d = MS.load_decision(cur, governance_meeting_decision_pk, lock=True)
        if str(d["assigned_to_sangha_sevi_pk"] or "") != me:
            raise forbidden("Only the person a decision is assigned to marks it done.")
        if d["status"] == "DONE":
            raise invalid(f"Decision {d['decision_id']} is already done.")
        meeting = MS.load(cur, d["governance_meeting_pk"])
        done_on = body.done_on or today_ist(cur)
        MS.check_not_future(done_on, today_ist(cur), "The date it was done")
        if done_on < meeting["meeting_date"]:
            raise invalid("A decision is done on or after the meeting that took it.")
        cur.execute("UPDATE nss.governance_meeting_decision SET status = 'DONE', done_on = %s, done_note = %s, updated_at = NOW(), "
                    "updated_by_sangha_sevi_pk = %s WHERE governance_meeting_decision_pk = %s",
                    (done_on, (body.done_note or "").strip() or None, user.actor_pk, str(governance_meeting_decision_pk)))
        MS.audit(cur, user, "STATUS_CHANGE", "governance_meeting_decision", governance_meeting_decision_pk, f"Decision {d['decision_id']} done")
        return _one_decision(cur, user, governance_meeting_decision_pk, meeting)


# ═══════════════════════════════════════════════════════════════════════
# One meeting
# ═══════════════════════════════════════════════════════════════════════

@router.get("/{meeting_pk}", response_model=S.MeetingDetail)
def get_meeting(meeting_pk: UUID, user: UserContext = Depends(get_current_user), conn=Depends(get_connection)):
    with conn.cursor() as cur:
        return _detail(cur, user, meeting_pk)


@router.patch("/{meeting_pk}", response_model=S.MeetingDetail)
def update_meeting(meeting_pk: UUID, body: S.MeetingUpdate, user: UserContext = Depends(get_current_user), conn=Depends(get_write_connection)):
    """While SCHEDULED: agenda, times, venue, place and (the Kendra's General Body) the UPBS link. The date moves by Reschedule."""
    with conn.cursor() as cur:
        m = _load_for_secretary(cur, user, meeting_pk)
        MS.require_status(m, ("SCHEDULED",), "changing it")
        given = body.model_fields_set
        sets: dict = {}
        for col in ("start_time", "end_time"):
            if col in given:
                sets[col] = getattr(body, col)
        MS.check_times(sets.get("start_time", m["start_time"]), sets.get("end_time", m["end_time"]))
        if "event_location_pk" in given:
            MS.check_venue(cur, body.event_location_pk)
            sets["event_location_pk"] = str(body.event_location_pk) if body.event_location_pk else None
        if "place_text" in given:
            sets["place_text"] = (body.place_text or "").strip() or None
        if "agenda" in given:
            sets["agenda"] = (body.agenda or "").strip() or None
        if "event_pk" in given:
            MS.check_upbs(cur, m["meeting_kind"], body.event_pk)
            sets["event_pk"] = str(body.event_pk) if body.event_pk else None
        if not sets:
            raise invalid("Nothing to change.")
        cols = ", ".join(f"{c} = %s" for c in sets)
        cur.execute(f"UPDATE nss.governance_meeting SET {cols}, updated_at = NOW(), updated_by_sangha_sevi_pk = %s WHERE governance_meeting_pk = %s",
                    [*sets.values(), user.actor_pk, str(meeting_pk)])
        MS.add_history(cur, meeting_pk, "CHANGED", actor_pk=user.actor_pk, new={k: v for k, v in sets.items() if k != "agenda"})
        MS.audit(cur, user, "UPDATE", "governance_meeting", meeting_pk, f"Changed meeting {m['meeting_id']}", {"changed": sorted(sets)})
        return _detail(cur, user, meeting_pk)


@router.post("/{meeting_pk}/reschedule", response_model=S.MeetingDetail)
def reschedule_meeting(meeting_pk: UUID, body: S.RescheduleBody, user: UserContext = Depends(get_current_user), conn=Depends(get_write_connection)):
    """A new date (and times) with a reason; the members are notified (§10)."""
    with conn.cursor() as cur:
        m = _load_for_secretary(cur, user, meeting_pk)
        MS.require_status(m, ("SCHEDULED",), "rescheduling it")
        reason = MS.require_text(body.reason, "The reason")
        if body.meeting_date == m["meeting_date"] and body.start_time == m["start_time"] and body.end_time == m["end_time"]:
            raise invalid("Give a new date or time to reschedule the meeting.")
        MS.check_times(body.start_time, body.end_time)
        cur.execute("UPDATE nss.governance_meeting SET meeting_date = %s, start_time = %s, end_time = %s, updated_at = NOW(), "
                    "updated_by_sangha_sevi_pk = %s WHERE governance_meeting_pk = %s",
                    (body.meeting_date, body.start_time, body.end_time, user.actor_pk, str(meeting_pk)))
        MS.add_history(cur, meeting_pk, "RESCHEDULED", actor_pk=user.actor_pk, reason=reason,
                       old={"meeting_date": m["meeting_date"], "start_time": m["start_time"]},
                       new={"meeting_date": body.meeting_date, "start_time": body.start_time})
        MS.audit(cur, user, "UPDATE", "governance_meeting", meeting_pk, f"Rescheduled meeting {m['meeting_id']}",
                 {"from": str(m["meeting_date"]), "to": str(body.meeting_date), "reason": reason})
        return _detail(cur, user, meeting_pk)


@router.post("/{meeting_pk}/cancel", response_model=S.MeetingDetail)
def cancel_meeting(meeting_pk: UUID, body: S.ReasonBody, user: UserContext = Depends(get_current_user), conn=Depends(get_write_connection)):
    with conn.cursor() as cur:
        m = _load_for_secretary(cur, user, meeting_pk)
        MS.require_status(m, ("SCHEDULED",), "cancelling it")
        reason = MS.require_text(body.reason, "The reason")
        cur.execute("UPDATE nss.governance_meeting SET status = 'CANCELLED', cancelled_at = NOW(), cancellation_reason = %s, updated_at = NOW(), "
                    "updated_by_sangha_sevi_pk = %s WHERE governance_meeting_pk = %s", (reason, user.actor_pk, str(meeting_pk)))
        MS.add_history(cur, meeting_pk, "CANCELLED", actor_pk=user.actor_pk, from_status="SCHEDULED", to_status="CANCELLED", reason=reason)
        MS.audit(cur, user, "STATUS_CHANGE", "governance_meeting", meeting_pk, f"Cancelled meeting {m['meeting_id']}", {"reason": reason})
        return _detail(cur, user, meeting_pk)


@router.post("/{meeting_pk}/held", response_model=S.MeetingDetail)
def hold_meeting(meeting_pk: UUID, user: UserContext = Depends(get_current_user), conn=Depends(get_write_connection)):
    """Record that the meeting was held (on or after its date); then its attendance, minutes and decisions are recorded."""
    with conn.cursor() as cur:
        m = _load_for_secretary(cur, user, meeting_pk)
        MS.mark_held(cur, user, m)
        return _detail(cur, user, meeting_pk)


@router.put("/{meeting_pk}/minutes", response_model=S.MeetingDetail)
def put_minutes(meeting_pk: UUID, body: S.MinutesBody, user: UserContext = Depends(get_current_user), conn=Depends(get_write_connection)):
    with conn.cursor() as cur:
        m = _load_for_secretary(cur, user, meeting_pk)
        MS.set_minutes(cur, user, m, text=body.minutes_text, recorded_on=body.minutes_recorded_on or today_ist(cur), reason=body.reason)
        return _detail(cur, user, meeting_pk)


@router.get("/{meeting_pk}/history", response_model=list[S.HistoryEntry])
def meeting_history(meeting_pk: UUID, user: UserContext = Depends(get_current_user), conn=Depends(get_connection)):
    with conn.cursor() as cur:
        _, who = _load_seen(cur, user, meeting_pk)
        MS.require_member_view(who)
        cur.execute(
            f"""
            SELECT h.action, h.from_status, h.to_status, h.old_values, h.new_values, h.reason, h.created_at,
                   NULLIF({_NAME}, '') AS by_name, ss.sangha_sevi_id AS by_sangha_sevi_id
              FROM nss.governance_meeting_history h
              LEFT JOIN nss.sangha_sevi ss ON ss.sangha_sevi_pk = h.created_by_sangha_sevi_pk
              LEFT JOIN nss.person mp ON mp.person_pk = ss.person_pk
             WHERE h.governance_meeting_pk = %s ORDER BY h.created_at
            """,
            (str(meeting_pk),),
        )
        return [S.HistoryEntry(**r) for r in rows(cur)]


@router.post("/{meeting_pk}/decisions", response_model=S.DecisionResponse, status_code=status.HTTP_201_CREATED)
def add_decision(meeting_pk: UUID, body: S.DecisionCreate, user: UserContext = Depends(get_current_user), conn=Depends(get_write_connection)):
    """Record a decision of a HELD meeting: GMD<n> is made for it. With finance_step, this decision is the one a Finance step rests
    on and the step is recorded in the same save (M-18): the budget passes, or that step of the audit is recorded. The Finance step's
    own permission and scope apply; anything refused saves nothing."""
    with conn.cursor() as cur:
        m = _load_for_secretary(cur, user, meeting_pk)
        decision_pk = MS.add_decision(cur, user, m, text=body.decision_text, assignee_pk=body.assigned_to_sangha_sevi_pk, target_date=body.target_date)
        step = body.finance_step
        if step is not None:
            link = S.MeetingLink(governance_meeting_pk=meeting_pk, governance_meeting_decision_pk=decision_pk)
            if step.step == "BUDGET_PASS":
                from api.routers.finance_budget import apply_pass
                if step.finance_budget_pk is None:
                    raise invalid("Name the budget this decision passes.")
                apply_pass(cur, user, step.finance_budget_pk, meeting=link)
            else:
                from api.routers.finance_audit import apply_step
                from api.services import finance_audit as A
                if step.finance_year_audit_pk is None:
                    raise invalid("Name the audit this decision is a step of.")
                apply_step(cur, user, step.finance_year_audit_pk,
                           {"AUDIT_GOVERNING_BODY": A.PLACED_BEFORE_GB, "AUDIT_APPROVAL": A.APPROVED,
                            "AUDIT_GENERAL_BODY": A.PLACED_BEFORE_GENERAL_BODY}[step.step], meeting=link)
        return _one_decision(cur, user, decision_pk, m)


# ═══════════════════════════════════════════════════════════════════════
# Attendance: the shared live register (api/services/live_register.py)
# ═══════════════════════════════════════════════════════════════════════

def _mark_row(r: dict) -> S.MeetingMarkRow:
    return S.MeetingMarkRow(
        governance_meeting_attendance_pk=r["pk"], key=r["key"], sangha_sevi_pk=r["sangha_sevi_pk"], sangha_sevi_id=r["sangha_sevi_id"],
        member_name=r["member_name"], sakha_name=r["sakha_name"], is_active=r["is_active"], version=r["version"],
        marked_by_name=r["marked_by_name"], marked_by_sangha_sevi_id=r["marked_by_sangha_sevi_id"],
    )


def _register_access(cur, user: UserContext, meeting_pk, *, marking: bool) -> tuple[dict, dict]:
    m, who = _load_seen(cur, user, meeting_pk)
    MS.require_member_view(who)
    if marking and not who["secretary"]:
        raise forbidden("Only the Secretary of the convening body records the attendance.")
    return m, who


def _marking_problem(m: dict, who: dict) -> str | None:
    if not who["secretary"]:
        return "Only the Secretary of the convening body records the attendance."
    if m["status"] != "HELD":
        return "Attendance is recorded once the meeting is recorded as held." if m["status"] == "SCHEDULED" else "This meeting was cancelled."
    return None


def _roster(cur, m: dict) -> list[S.RosterPerson]:
    if m["meeting_kind"] in MS.GENERAL_KINDS:
        return []
    seats = seat_service.seated_members(cur, [b["body_master_pk"] for b in m["bodies"]])
    if not seats:
        return []
    names = {str(b["body_master_pk"]): b["body_name"] for b in m["bodies"]}
    cur.execute(
        f"""
        SELECT ss.sangha_sevi_pk, ss.sangha_sevi_id, NULLIF({_NAME}, '') AS member_name, so.organization_name AS sakha_name
          FROM nss.sangha_sevi ss JOIN nss.person mp ON mp.person_pk = ss.person_pk
          LEFT JOIN nss.organization so ON so.organization_pk = ss.organization_pk
         WHERE ss.sangha_sevi_pk = ANY(%s::uuid[])
        """,
        (sorted({s[1] for s in seats}),),
    )
    people = {str(r["sangha_sevi_pk"]): r for r in rows(cur)}
    out, seen = [], set()
    for body_pk, sv, position, _acting in sorted(seats, key=lambda s: (names.get(s[0], ""), s[2] != "PRESIDENT", s[2])):
        if sv in seen or sv not in people:
            continue
        seen.add(sv)
        out.append(S.RosterPerson(**people[sv], position_code=position, body_name=names.get(body_pk)))
    return out


@router.get("/{meeting_pk}/register", response_model=S.MeetingRegisterResponse)
def meeting_register(meeting_pk: UUID, user: UserContext = Depends(get_current_user), conn=Depends(get_connection)):
    """The meeting's attendance register: the body's seated members (a General Body: search instead) and the current marks."""
    with conn.cursor() as cur:
        m, who = _register_access(cur, user, meeting_pk, marking=False)
        cur.execute("SELECT clock_timestamp()")
        server_time = cur.fetchone()[0]
        problem = _marking_problem(m, who)
        return S.MeetingRegisterResponse(
            governance_meeting_pk=m["governance_meeting_pk"], meeting_id=m["meeting_id"], title=_title(m), status=m["status"],
            meeting_date=m["meeting_date"], roster=_roster(cur, m), search_only=m["meeting_kind"] in MS.GENERAL_KINDS,
            marks=[_mark_row(r) for r in LR.current_marks(cur, LR.MEETING_ATTENDANCE, meeting_pk)],
            can_mark=problem is None, marking_problem=problem, server_time=server_time,
        )


@router.get("/{meeting_pk}/live", response_model=S.MeetingLiveResponse,
            responses={304: {"description": "Nothing changed since the ETag in If-None-Match"}})
@limiter.limit(settings.LIVE_ATTENDANCE_RATE_LIMIT, key_func=user_or_ip_key)
def meeting_live(
    request: Request, meeting_pk: UUID, response: Response,
    since: datetime | None = Query(None, description="ISO-8601 server_time of the previous poll; omit for every row"),
    if_none_match: str | None = Header(None),
    user: UserContext = Depends(get_current_user), conn=Depends(get_connection),
):
    """Live-register poll - the same contract as the weekly and the event registers (shared code)."""
    with conn.cursor() as cur:
        _register_access(cur, user, meeting_pk, marking=False)
        state = LR.poll(cur, LR.MEETING_ATTENDANCE, meeting_pk, since=since, if_none_match=if_none_match)
    if state.get("not_modified"):
        return Response(status_code=status.HTTP_304_NOT_MODIFIED, headers={"ETag": state["etag"]})
    response.headers["ETag"] = state["etag"]
    return S.MeetingLiveResponse(server_time=state["server_time"], marked_count=state["marked_count"],
                                 changed=[_mark_row(r) for r in state["changed"]])


@router.post("/{meeting_pk}/marks", response_model=list[S.MeetingMarkRow],
             responses={409: {"description": "detail.conflicts: marks someone else changed since expected_version"}})
def mark_meeting_attendance(meeting_pk: UUID, body: S.MeetingMarkRequest, user: UserContext = Depends(get_current_user),
                            conn=Depends(get_write_connection)):
    """Mark members present (or remove a mark). Only members of the meeting can be marked (M-6, M-15)."""
    with conn.cursor() as cur:
        m, who = _register_access(cur, user, meeting_pk, marking=True)
        problem = _marking_problem(m, who)
        if problem:
            raise invalid(problem)
        wanted = {str(r.sangha_sevi_pk) for r in body.records if r.present}
        if wanted - MS.members_among(cur, m, wanted):
            raise invalid("Only the members of this meeting's body can be marked present." if m["meeting_kind"] in ("BODY", "COMBINED")
                          else "Only a member of this General Body can be marked present.")
        saved = LR.save(cur, LR.MEETING_ATTENDANCE, meeting_pk, LR.items_from(body.records, day_attr=None),
                        overwrite_keys=body.overwrite_keys, actor_sangha_sevi_pk=user.sangha_sevi_pk, label=m["meeting_id"])
    return [_mark_row(r) for r in saved]


@router.get("/{meeting_pk}/member-lookup", response_model=list[S.MeetingMemberMatch])
def meeting_member_lookup(meeting_pk: UUID, q: str = Query(..., min_length=2, max_length=100),
                          user: UserContext = Depends(get_current_user), conn=Depends(get_connection)):
    """Find a member to mark or to give a decision: by Sangha Sevi ID, Local Sakha Number or name - among the body's seated members, or
    (a General Body) among its members (M-15). The Secretary only."""
    with conn.cursor() as cur:
        m, _ = _register_access(cur, user, meeting_pk, marking=True)
        if m["meeting_kind"] in ("BODY", "COMBINED"):
            found = LR.search_members(cur, q, extra_where="AND ss.sangha_sevi_pk = ANY(%(within)s::uuid[])",
                                      extra_params={"within": sorted(MS.body_member_pks(cur, m))})
        elif m["meeting_kind"] == "GENERAL_BODY":
            found = LR.search_members(cur, q, extra_where=f"AND {MS.VALID_PARICHAYA_SQL}", extra_params={"on": m["meeting_date"]})
        else:
            found = [f for f in LR.search_members(cur, q, limit=60) if is_female(cur, f["sangha_sevi_pk"])][:20]
        return [S.MeetingMemberMatch(**f) for f in found]
