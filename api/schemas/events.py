"""
NSS ERP — Programmes & Events request / response models (Module #21, Tier 8; SOL-MOD21-006).

Enum lists are NOT repeated here: they live once in api/services/event_service.py (parity-tested
against the DDL CHECKs in tests/api/test_event_service.py).
"""

from datetime import date, datetime, time
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field, model_validator


# ── Programme types ────────────────────────────────────────────────────

class ProgrammeTypeQuickAdd(BaseModel):
    """Owner 17-12-2026 (§21): a new programme type typed straight into the event form's dropdown - the name only; the code is
    made from it, the organizer levels are the defaults. Anyone who can create events may add one; the list is NSS-wide."""
    programme_type_name: str = Field(..., min_length=1, max_length=150)


class ProgrammeTypeCreate(BaseModel):
    programme_type_code: str = Field(..., min_length=2, max_length=50, description="Upper case, e.g. GITA_JAYANTI; fixed once created")
    programme_type_name: str = Field(..., min_length=1, max_length=150)
    description: str | None = Field(None, max_length=2000)
    allowed_organizer_type_codes: list[str] | None = Field(
        None, description="ORGANIZATION_TYPE codes; default Kendra, Sakha Sangha, Sakha Asana, Patha Chakra, Mahila Sangha (decision #6)")
    is_annual: bool = False
    default_festival_master_pk: UUID | None = None


class ProgrammeTypeUpdate(BaseModel):
    programme_type_name: str | None = Field(None, min_length=1, max_length=150)
    description: str | None = Field(None, max_length=2000)
    allowed_organizer_type_codes: list[str] | None = None
    is_annual: bool | None = None
    default_festival_master_pk: UUID | None = None
    status: str | None = Field(None, pattern="^(ACTIVE|INACTIVE)$", description="Switch the type off (its events stay) or on")


class ProgrammeTypeResponse(BaseModel):
    programme_type_pk: UUID
    programme_type_code: str
    programme_type_name: str
    description: str | None
    allowed_organizer_type_codes: list[str]
    is_annual: bool
    default_festival_master_pk: UUID | None
    default_festival_name: str | None = None
    status: str
    event_count: int = 0


# ── Venues ─────────────────────────────────────────────────────────────

class VenueCreate(BaseModel):
    location_name: str = Field(..., min_length=1, max_length=200)
    address_text: str | None = Field(None, max_length=2000)
    district_pk: UUID | None = None
    pin_code: str | None = Field(None, pattern=r"^[1-9][0-9]{5}$")
    map_link: str | None = Field(None, max_length=500, pattern=r"^https://")
    notes: str | None = Field(None, max_length=2000)


class VenueUpdate(BaseModel):
    location_name: str | None = Field(None, min_length=1, max_length=200)
    address_text: str | None = Field(None, max_length=2000)
    district_pk: UUID | None = None
    pin_code: str | None = Field(None, pattern=r"^([1-9][0-9]{5})?$", description="Empty clears it")
    map_link: str | None = Field(None, max_length=500, pattern=r"^(https://.*)?$", description="Empty clears it")
    notes: str | None = Field(None, max_length=2000)


class VenueResponse(BaseModel):
    event_location_pk: UUID
    location_id: str
    location_name: str
    address_text: str | None
    district_pk: UUID | None
    district_name: str | None = None
    pin_code: str | None
    map_link: str | None
    notes: str | None
    event_count: int = 0
    # §21: set when the venue is an organization's premises (its address is then the organization's and cannot be edited here).
    organization_pk: UUID | None = None


# ── Events ─────────────────────────────────────────────────────────────

class EventCreate(BaseModel):
    programme_type_pk: UUID
    event_name: str = Field(..., min_length=1, max_length=200)
    description: str | None = Field(None, max_length=5000)
    organizer_organization_pk: UUID | None = Field(
        None, description="Empty = the creator's own organization (owner 13-12-2026); required when their scope gives no single one")
    event_location_pk: UUID | None = Field(None, description="Required before publishing")
    venue_organization_pk: UUID | None = Field(
        None, description="§21: hold it at this organization's premises instead (own premises, another Sakha); not with event_location_pk")
    start_date: date
    end_date: date | None = Field(None, description="Empty = a one-day event")
    festival_calendar_date_pk: UUID | None = Field(None, description="Optional festival date the event takes its date from")
    participant_type_codes: list[str] = Field(default_factory=list, description="Kept for the record; every member is a participant (§20.1)")
    registration_open: bool = False
    registration_closes_on: date | None = None
    registration_needs_payment: bool = False
    # §20.5: the plan (two totals) and, optionally, the year sub-scope the event's money is kept in (an existing one of the organizer).
    planned_income: Decimal | None = Field(None, ge=0, max_digits=14, decimal_places=2)
    planned_spending: Decimal | None = Field(None, ge=0, max_digits=14, decimal_places=2)
    financial_scope_pk: UUID | None = Field(None, description="An existing year sub-scope of the organizer (FIN-BR-069)")
    # Owner 17-12-2026 (SOL-MOD21-006 §22): the event's money set up in the same save, by a finance administrator of the organizer.
    create_sub_scope: bool = Field(False, description="Make this year's sub-scope (e.g. Rasa 2026) under the programme's global scope")
    global_scope_pk: UUID | None = Field(None, description="With create_sub_scope: the global scope to put it under; empty = the one named after "
                                                           "the programme type (made when missing)")
    pranami_amount: Decimal | None = Field(None, gt=0, max_digits=14, decimal_places=2, description="The fixed Pranami every registrant pays")
    pranami_account_pk: UUID | None = Field(None, description="The organizer's receiving account the Pranami is paid into")


class EventUpdate(BaseModel):
    """DRAFT: everything. PUBLISHED / ACTIVE: name, description, venue, festival, participant types and the
    registration settings (dates change only by Reschedule; type and organizer are fixed). Final events: use Correct."""
    programme_type_pk: UUID | None = None
    event_name: str | None = Field(None, min_length=1, max_length=200)
    description: str | None = Field(None, max_length=5000)
    organizer_organization_pk: UUID | None = None
    event_location_pk: UUID | None = None
    venue_organization_pk: UUID | None = Field(None, description="§21: an organization's premises; not with event_location_pk")
    start_date: date | None = None
    end_date: date | None = None
    festival_calendar_date_pk: UUID | None = None
    participant_type_codes: list[str] | None = None
    registration_open: bool | None = None
    registration_closes_on: date | None = None
    registration_needs_payment: bool | None = None
    planned_income: Decimal | None = Field(None, ge=0, max_digits=14, decimal_places=2)
    planned_spending: Decimal | None = Field(None, ge=0, max_digits=14, decimal_places=2)


class FinanceLinkBody(BaseModel):
    """§20.5.2-3: the year sub-scope the event's money is kept in. Set by the event admin while none is set; changed only by the
    organizer's Treasurer (seat) or a finance administrator."""
    financial_scope_pk: UUID


class SubScopeOption(BaseModel):
    """A year sub-scope the organizer may link (ACTIVE, of type EVENT, under a global scope, not linked to another live event)."""
    financial_scope_pk: UUID
    scope_code: str
    scope_name: str
    parent_scope_code: str
    parent_scope_name: str
    year_code: str


class GlobalScopeOption(BaseModel):
    """A global Event scope of the organizer (no year, no parent) a new year sub-scope may go under (§22)."""
    financial_scope_pk: UUID
    scope_code: str
    scope_name: str


class AccountOption(BaseModel):
    financial_account_pk: UUID
    account_label: str
    is_default: bool = False


class MoneyOptions(BaseModel):
    """What the event form's Money section offers the caller for this organizer (§22). The server re-checks every choice."""
    finance_admin: bool                     # may make the year sub-scope (and its global scope)
    can_set_pranami: bool                   # may set the fixed Pranami (FINANCE_CONFIGURE as a finance administrator)
    year_code: str | None = None            # the current financial year a new sub-scope is made in
    year_problem: str | None = None         # why no sub-scope can be made now (no year / the year is closed)
    sub_scopes: list[SubScopeOption] = []
    global_scopes: list[GlobalScopeOption] = []
    accounts: list[AccountOption] = []


class AnswerBody(BaseModel):
    answer: str = Field(..., pattern="^(YES|NO|MAYBE)$", description="Will you attend? (§20.2)")


class ReasonBody(BaseModel):
    reason: str = Field(..., min_length=3, max_length=2000)


class RescheduleBody(BaseModel):
    start_date: date
    end_date: date | None = Field(None, description="Empty = a one-day event")
    reason: str = Field(..., min_length=3, max_length=2000)


class CorrectBody(BaseModel):
    """A COMPLETED or CANCELLED event's recorded text (§5.3). Status and dates never change."""
    event_name: str | None = Field(None, min_length=1, max_length=200)
    description: str | None = Field(None, max_length=5000)
    reason: str = Field(..., min_length=3, max_length=2000)


class CopyBody(BaseModel):
    """Copy for next year (§5.6): a new DRAFT with new dates."""
    start_date: date
    end_date: date | None = None
    event_name: str | None = Field(None, min_length=1, max_length=200, description="Empty = the same name")


class ParticipantType(BaseModel):
    code: str
    name: str


class EventDay(BaseModel):
    event_day_pk: UUID
    day_date: date
    day_number: int
    event_location_pk: UUID | None
    location_name: str | None
    notes: str | None


class EventDayUpdate(BaseModel):
    event_location_pk: UUID | None = Field(None, description="Null = the event's own venue")
    notes: str | None = Field(None, max_length=2000)


class SessionCreate(BaseModel):
    session_name: str = Field(..., min_length=1, max_length=200)
    description: str | None = Field(None, max_length=2000)
    event_day_pk: UUID | None = None
    start_time: time | None = None
    end_time: time | None = None
    event_location_pk: UUID | None = None
    display_order: int = Field(0, ge=0, le=1000)

    @model_validator(mode="after")
    def _times(self):
        if self.start_time and self.end_time and self.end_time <= self.start_time:
            raise ValueError("A session must end after it starts.")
        return self


class SessionUpdate(BaseModel):
    session_name: str | None = Field(None, min_length=1, max_length=200)
    description: str | None = Field(None, max_length=2000)
    event_day_pk: UUID | None = None
    start_time: time | None = None
    end_time: time | None = None
    event_location_pk: UUID | None = None
    display_order: int | None = Field(None, ge=0, le=1000)


class EventSession(BaseModel):
    event_session_pk: UUID
    session_name: str
    description: str | None
    event_day_pk: UUID | None
    day_date: date | None
    start_time: time | None
    end_time: time | None
    event_location_pk: UUID | None
    location_name: str | None
    display_order: int


class Collection(BaseModel):
    """The event's Finance collection (§8), read from Finance."""
    financial_scope_pk: UUID
    scope_code: str
    finance_head_pk: UUID | None
    head_name: str | None
    fixed_amount: Decimal | None
    head_status: str | None


class EventSummary(BaseModel):
    event_pk: UUID
    event_id: str
    event_name: str
    status: str
    programme_type_code: str
    programme_type_name: str
    organizer_organization_pk: UUID
    organizer_name: str
    start_date: date
    end_date: date
    location_name: str | None
    registration_open: bool
    registration_needs_payment: bool
    registered_count: int = 0
    cancellation_reason: str | None = None


class EventListResponse(BaseModel):
    items: list[EventSummary]
    total: int


class DayPresent(BaseModel):
    event_day_pk: UUID
    day_number: int
    day_date: date
    present: int


class EventNumbers(BaseModel):
    """§20.3: separate numbers, never interchangeable. expected = yes + maybe + registered_outside (no reply is not counted)."""
    asked: int
    yes: int
    maybe: int
    no: int
    no_reply: int
    registered_outside: int
    expected: int
    present: int
    # owner 18-12-2026: registrations of the organizing body ("home") beside those from elsewhere (registered_outside)
    registered_home: int = 0
    registered: int = 0                     # registered_home + registered_outside
    present_by_day: list[DayPresent] = []


class EventScope(BaseModel):
    financial_scope_pk: UUID
    scope_code: str
    scope_name: str
    status: str
    parent_scope_code: str | None
    parent_scope_name: str | None
    year_code: str | None


class EventMoney(BaseModel):
    """§20.5: the plan beside the money read from Finance (POSTED / SETTLED entries of the event's year sub-scope)."""
    scope: EventScope | None
    planned_income: Decimal | None
    planned_spending: Decimal | None
    money_in: Decimal
    money_spent: Decimal


class MoneyEntry(BaseModel):
    financial_transaction_pk: UUID
    transaction_reference: str
    transaction_date: date
    amount: Decimal
    description: str | None
    member_name: str | None
    status: str


class MoneyHead(BaseModel):
    finance_head_pk: UUID
    head_name: str
    direction: str
    total: Decimal
    entries: list[MoneyEntry]


class EventMoneyDetail(EventMoney):
    heads: list[MoneyHead]


class EventDetail(EventSummary):
    description: str | None
    organizer_type_code: str
    programme_type_pk: UUID
    event_location_pk: UUID | None
    location_id: str | None
    location_address: str | None
    location_map_link: str | None
    location_organization_pk: UUID | None = None          # §21: the venue is this organization's premises
    festival_calendar_date_pk: UUID | None
    festival_name: str | None
    festival_date: date | None
    registration_closes_on: date | None
    published_at: datetime | None
    completed_at: datetime | None
    cancelled_at: datetime | None
    copied_from_event_pk: UUID | None
    copied_from_event_id: str | None
    participant_types: list[ParticipantType]
    days: list[EventDay]
    sessions: list[EventSession]
    collection: Collection | None = None
    planned_income: Decimal | None = None
    planned_spending: Decimal | None = None
    # §20: the numbers and the money (admin view), and whether the caller may change the Finance link (Treasurer / finance admin).
    numbers: EventNumbers | None = None
    money: EventMoney | None = None
    can_change_finance_link: bool = False
    can_set_finance_link: bool = False
    # What the caller may do (the page shows buttons only where these say so).
    can_manage: bool = False
    can_mark: bool = False
    marking_problem: str | None = None
    # Member view only
    my_registration: "MyRegistration | None" = None
    registration_problem: str | None = None
    asked: bool = False                           # §20.2: the caller is a member of the organizing body
    my_answer: str | None = None                  # YES / NO / MAYBE
    answer_problem: str | None = None             # why the answer cannot be given or changed now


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


# ── Registration ───────────────────────────────────────────────────────

class RegisterBody(BaseModel):
    participant_type_code: str = Field("PARTICIPANT", min_length=1, max_length=50,
                                       description="Every member is a participant (§20.1); kept for the record")


class CancelRegistrationBody(BaseModel):
    reason: str | None = Field(None, max_length=2000, description="Required when an admin cancels someone's registration")


class MyRegistration(BaseModel):
    event_registration_pk: UUID
    event_pk: UUID
    event_id: str
    event_name: str
    event_status: str
    start_date: date
    end_date: date
    organizer_name: str
    participant_type_code: str
    participant_type_name: str
    status: str
    registered_at: datetime
    confirmed_at: datetime | None
    cancelled_at: datetime | None
    cancellation_reason: str | None
    fixed_amount: Decimal | None = None


class RegistrationRow(BaseModel):
    event_registration_pk: UUID
    sangha_sevi_pk: UUID
    sangha_sevi_id: str | None
    member_name: str | None
    sakha_name: str | None
    participant_type_code: str
    participant_type_name: str
    status: str
    registered_at: datetime
    confirmed_at: datetime | None
    cancelled_at: datetime | None
    cancellation_reason: str | None


class RegistrationListResponse(BaseModel):
    items: list[RegistrationRow]
    total: int
    counts: dict[str, int]


# ── Markers ────────────────────────────────────────────────────────────

class MarkerAdd(BaseModel):
    sangha_sevi_pk: UUID


class MarkerRow(BaseModel):
    event_attendance_marker_pk: UUID
    sangha_sevi_pk: UUID
    sangha_sevi_id: str | None
    member_name: str | None
    sakha_name: str | None


# ── Notices ────────────────────────────────────────────────────────────

class Notice(BaseModel):
    kind: str = Field(..., description="PUBLISHED / RESCHEDULED / CANCELLED (everyone), REGISTRATION_CONFIRMED / REGISTRATION_CANCELLED (mine), "
                                       "or ATTENDANCE_QUESTION (asked, not yet answered, §20.2)")
    event_pk: UUID
    event_id: str
    event_name: str
    organizer_name: str
    start_date: date
    end_date: date
    reason: str | None
    at: datetime
    unseen: bool


class NoticeListResponse(BaseModel):
    items: list[Notice]
    unseen_count: int


# ── Reference (one call for the screens) ───────────────────────────────

class FestivalDate(BaseModel):
    festival_calendar_date_pk: UUID
    festival_master_pk: UUID
    festival_name: str
    calendar_year: int
    observed_date: date


class Festival(BaseModel):
    festival_master_pk: UUID
    festival_code: str
    festival_name: str
    is_erp_reference_date: bool


class DefaultOrganizer(BaseModel):
    organization_pk: UUID
    organization_name: str


class OwnOrganizer(BaseModel):
    """One of the caller's own organizations (§21): the organizer of their events, with its premises address for the venue."""
    organization_pk: UUID
    organization_name: str
    type_code: str
    address: str | None = None
    has_premises: bool = False


class FixedVenue(BaseModel):
    """A standing venue the form always offers (§21): the Kendra's Satsikhya Mandira, Smruti Mandira."""
    event_location_pk: UUID
    location_name: str
    address: str | None = None
    organization_pk: UUID


class VenueSakha(BaseModel):
    organization_pk: UUID
    organization_name: str
    address: str | None = None


class EventReference(BaseModel):
    statuses: list[str]
    registration_statuses: list[str]
    participant_types: list[ParticipantType]
    programme_types: list[ProgrammeTypeResponse]
    festivals: list[Festival]
    festival_dates: list[FestivalDate]
    max_event_days: int
    late_marking_days: int
    can_view: bool
    can_manage: bool
    can_configure: bool
    # The caller's own organization, pre-selected as organizer on a new event (owner 13-12-2026); None = they choose.
    default_organizer: DefaultOrganizer | None = None
    # §21: the caller's own organizations (the organizer is one of them, fixed) and the standing venues.
    own_organizers: list[OwnOrganizer] = []
    fixed_venues: list[FixedVenue] = []


EventDetail.model_rebuild()
