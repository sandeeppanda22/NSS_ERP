"""
NSS ERP — request / response shapes of the governance meetings API (SOL-GOV-006, FROZEN 14-12-2026).

The vocabularies live once in api/services/meeting_service.py (parity-tested against the DDL CHECKs).
"""

from __future__ import annotations

from datetime import date, datetime, time
from uuid import UUID

from pydantic import BaseModel, Field


# ── Bodies and the caller ──────────────────────────────────────────────

class MeetingBody(BaseModel):
    body_master_pk: UUID
    body_name: str
    body_type_code: str
    body_type_name: str
    is_convening: bool = True
    organization_pk: UUID | None = None           # None = an NSS-wide body (the Kendra's bodies, the central Mahila Sangha's)


class MyBody(BaseModel):
    body_master_pk: UUID
    body_name: str
    body_type_code: str
    is_secretary: bool


class MeetingReference(BaseModel):
    kinds: list[str]
    statuses: list[str]
    my_bodies: list[MyBody]                       # the bodies the caller sits on (any seat, acting included)
    # Which of the meetings that are not of one body the caller may convene (as the convening body's Secretary).
    can_convene_combined: bool
    can_convene_general_body: bool
    can_convene_mahila_general_body: bool
    sits_on_body: bool                            # M-12: "Decisions assigned to me" is shown only to a body member
    is_admin_viewer: bool                         # GOVERNANCE_VIEW / MANAGE: the restricted view of meetings in scope


# ── Meetings ───────────────────────────────────────────────────────────

class MeetingCreate(BaseModel):
    meeting_kind: str = Field("BODY", pattern="^(BODY|COMBINED|GENERAL_BODY|MAHILA_GENERAL_BODY)$")
    body_master_pk: UUID | None = Field(None, description="The body (a BODY meeting only)")
    meeting_date: date
    start_time: time | None = None
    end_time: time | None = None
    event_location_pk: UUID | None = Field(None, description="A venue from the shared list")
    place_text: str | None = Field(None, max_length=300, description="Or the place in words")
    agenda: str | None = Field(None, max_length=20000)
    event_pk: UUID | None = Field(None, description="The year's UPBS event (the Kendra's General Body only, REF-003-E[b])")


class MeetingUpdate(BaseModel):
    start_time: time | None = None
    end_time: time | None = None
    event_location_pk: UUID | None = None
    place_text: str | None = Field(None, max_length=300)
    agenda: str | None = Field(None, max_length=20000)
    event_pk: UUID | None = None


class RescheduleBody(BaseModel):
    meeting_date: date
    start_time: time | None = None
    end_time: time | None = None
    reason: str = Field(..., min_length=1, max_length=2000)


class ReasonBody(BaseModel):
    reason: str = Field(..., min_length=1, max_length=2000)


class MinutesBody(BaseModel):
    minutes_text: str = Field(..., min_length=1, max_length=50000)
    minutes_recorded_on: date | None = Field(None, description="Empty = today")
    reason: str | None = Field(None, max_length=2000, description="Required to correct minutes already recorded (M-9)")


class Presiding(BaseModel):
    who: str
    basis: str


class Quorum(BaseModel):
    needed: int
    present: int
    met: bool


class Frequency(BaseModel):
    """M-7: meetings HELD in the financial year of this meeting against the Bye-Law minimum (information only)."""
    year_start: date
    year_end: date
    held: int
    minimum: int


class MeetingSummary(BaseModel):
    governance_meeting_pk: UUID
    meeting_id: str
    meeting_kind: str
    title: str                                    # the body (or "Combined meeting", "General Body of ...")
    bodies: list[MeetingBody]
    meeting_date: date
    status: str
    attendance_count: int
    # Members (and the Secretary) only; an administrator outside the body sees date, status and count (M-8a).
    full_view: bool
    start_time: time | None = None
    end_time: time | None = None
    place: str | None = None


class MeetingListResponse(BaseModel):
    items: list[MeetingSummary]
    total: int


class AttendeeRow(BaseModel):
    sangha_sevi_pk: UUID
    sangha_sevi_id: str | None
    member_name: str | None
    sakha_name: str | None


class DecisionResponse(BaseModel):
    governance_meeting_decision_pk: UUID
    decision_id: str
    governance_meeting_pk: UUID
    meeting_id: str
    meeting_title: str
    meeting_date: date
    decision_text: str
    assigned_to_sangha_sevi_pk: UUID | None
    assigned_to_sangha_sevi_id: str | None
    assigned_to_name: str | None
    target_date: date | None
    status: str
    done_on: date | None
    done_note: str | None
    can_mark_done: bool = False                   # the caller is the person it is assigned to (M-11)


class MeetingDetail(MeetingSummary):
    organization_name: str | None = None
    event_location_pk: UUID | None = None
    location_name: str | None = None
    place_text: str | None = None
    event_pk: UUID | None = None
    event_id: str | None = None
    event_name: str | None = None
    agenda: str | None = None
    cancellation_reason: str | None = None
    minutes_text: str | None = None
    minutes_recorded_on: date | None = None
    attendees: list[AttendeeRow] = []
    decisions: list[DecisionResponse] = []
    presiding: Presiding | None = None
    quorum: Quorum | None = None
    frequency: Frequency | None = None
    # What the caller is and may do (the page shows buttons only where these say so).
    is_member: bool = False
    is_secretary: bool = False
    can_hold: bool = False
    hold_problem: str | None = None


class HistoryEntry(BaseModel):
    action: str
    from_status: str | None
    to_status: str | None
    old_values: dict | None
    new_values: dict | None
    reason: str | None
    created_at: datetime
    by_name: str | None
    by_sangha_sevi_id: str | None


# ── Decisions ──────────────────────────────────────────────────────────

class FinanceStep(BaseModel):
    """M-18, from the meeting's side: the decision being recorded is the one a Finance step rests on, and the step is
    recorded in the same save. budget_pass: the Kendra budget passes. audit_governing_body / audit_approval /
    audit_general_body: that step of the year's audit."""
    step: str = Field(..., pattern="^(BUDGET_PASS|AUDIT_GOVERNING_BODY|AUDIT_APPROVAL|AUDIT_GENERAL_BODY)$")
    finance_budget_pk: UUID | None = None
    finance_year_audit_pk: UUID | None = None


class DecisionCreate(BaseModel):
    decision_text: str = Field(..., min_length=1, max_length=10000)
    assigned_to_sangha_sevi_pk: UUID | None = Field(None, description="A member of the meeting's body (M-10)")
    target_date: date | None = None
    finance_step: FinanceStep | None = None


class DecisionUpdate(BaseModel):
    decision_text: str | None = Field(None, min_length=1, max_length=10000)
    assigned_to_sangha_sevi_pk: UUID | None = None
    target_date: date | None = None
    reason: str | None = Field(None, max_length=2000, description="Required to change the text of a decision")


class DecisionDone(BaseModel):
    done_on: date | None = Field(None, description="Empty = today")
    done_note: str | None = Field(None, max_length=2000)


# ── Notices (§10) ──────────────────────────────────────────────────────

class MeetingNotice(BaseModel):
    kind: str = Field(..., description="SCHEDULED / RESCHEDULED / CANCELLED")
    governance_meeting_pk: UUID
    meeting_id: str
    title: str
    meeting_date: date
    reason: str | None
    at: datetime
    unseen: bool


class MeetingNoticeListResponse(BaseModel):
    items: list[MeetingNotice]
    unseen_count: int


# ── Attendance: the shared live register (api/services/live_register.py) ──

class RosterPerson(BaseModel):
    sangha_sevi_pk: UUID
    sangha_sevi_id: str | None
    member_name: str | None
    sakha_name: str | None
    position_code: str | None = None
    body_name: str | None = None


class MeetingMarkRow(BaseModel):
    governance_meeting_attendance_pk: UUID
    key: str
    sangha_sevi_pk: UUID
    sangha_sevi_id: str | None
    member_name: str | None
    sakha_name: str | None
    is_active: bool                               # False = the mark was removed
    version: datetime
    marked_by_name: str | None
    marked_by_sangha_sevi_id: str | None


class MeetingRegisterResponse(BaseModel):
    governance_meeting_pk: UUID
    meeting_id: str
    title: str
    status: str
    meeting_date: date
    # The body's seated members (a body or combined meeting); a General Body has no list to tick - search instead (M-15).
    roster: list[RosterPerson]
    search_only: bool
    marks: list[MeetingMarkRow]
    can_mark: bool
    marking_problem: str | None
    server_time: datetime


class MeetingLiveResponse(BaseModel):
    server_time: datetime
    marked_count: int
    changed: list[MeetingMarkRow]


class MeetingMarkItem(BaseModel):
    sangha_sevi_pk: UUID
    present: bool = True
    expected_version: datetime | None = None


class MeetingMarkRequest(BaseModel):
    records: list[MeetingMarkItem] = Field(..., min_length=1, max_length=500)
    overwrite_keys: list[str] = Field(default_factory=list, max_length=500)


class MeetingMemberMatch(BaseModel):
    sangha_sevi_pk: UUID
    sangha_sevi_id: str
    member_name: str | None
    sakha_name: str | None
    local_sakha_number: str | None = None


# ── The Finance link (M-17 / M-18), shared by the budget and the audit write shapes ──

class MeetingRecordNow(BaseModel):
    """Record the meeting in the same save (M-18): only the convening body's seated Secretary."""
    meeting_date: date
    attendee_sangha_sevi_pks: list[UUID] = Field(default_factory=list, max_length=500)
    decision_text: str = Field(..., min_length=1, max_length=10000)
    minutes_text: str | None = Field(None, max_length=50000)
    place_text: str | None = Field(None, max_length=300)
    event_location_pk: UUID | None = None
    event_pk: UUID | None = Field(None, description="The year's UPBS event (the Kendra's General Body only)")


class MeetingLink(BaseModel):
    """The HELD meeting and its decision a Finance step rests on (M-17) - or, with record_meeting, the meeting recorded now."""
    governance_meeting_pk: UUID | None = None
    governance_meeting_decision_pk: UUID | None = None
    record_meeting: MeetingRecordNow | None = None


class MeetingLinkResponse(BaseModel):
    governance_meeting_pk: UUID
    meeting_id: str
    meeting_date: date
    governance_meeting_decision_pk: UUID
    decision_id: str
    decision_text: str | None = None
