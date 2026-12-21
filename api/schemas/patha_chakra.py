"""NSS ERP — Patha Chakra application / membership schemas (ORG-BR-110..120)."""
from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, Field


class ApplicationCreate(BaseModel):
    """Start a Patha Chakra (ORG-BR-112). A member is a member of it himself; an administrator chooses (include_myself)."""
    proposed_name: str = Field(min_length=1, max_length=200)
    country_pk: UUID
    state_pk: UUID
    district_pk: UUID
    member_sangha_sevi_pks: list[UUID] = Field(default_factory=list, description="The OTHER members named; each accepts")
    include_myself: bool = Field(True, description="Ignored for a member (always included); an administrator may leave himself out")


class ApplicationChange(BaseModel):
    """Change an application before it is sent, or a rejected one before sending it again (ORG-BR-113)."""
    proposed_name: str | None = Field(None, min_length=1, max_length=200)
    country_pk: UUID | None = None
    state_pk: UUID | None = None
    district_pk: UUID | None = None
    add_member_sangha_sevi_pks: list[UUID] = Field(default_factory=list)
    take_off_member_sangha_sevi_pks: list[UUID] = Field(default_factory=list)


class Answer(BaseModel):
    accept: bool


class Decision(BaseModel):
    approve: bool
    remarks: str | None = Field(None, max_length=2000, description="Required to reject")


class MemberAdd(BaseModel):
    sangha_sevi_pk: UUID


class Reason(BaseModel):
    remarks: str | None = Field(None, max_length=2000)


class MemberLookup(BaseModel):
    sangha_sevi_pk: UUID
    sangha_sevi_id: str
    name: str
    sakha_name: str | None = None
    problem: str | None = None            # why he cannot be named, or None


class NamedMember(BaseModel):
    sangha_sevi_pk: UUID
    sangha_sevi_id: str
    name: str
    sakha_name: str | None = None
    answer: str
    round_no_added: int
    answered_at: datetime | None = None


class HistoryStep(BaseModel):
    event_code: str
    event_at: datetime
    round_no: int | None = None
    acted_by_name: str | None = None
    member_name: str | None = None
    remarks: str | None = None


class ApplicationResponse(BaseModel):
    patha_chakra_application_pk: UUID
    application_id: str
    application_kind: str
    organization_pk: UUID | None = None
    proposed_name: str
    country_pk: UUID | None = None
    state_pk: UUID | None = None
    district_pk: UUID | None = None
    district_name: str | None = None
    state_name: str | None = None
    started_by_admin: bool
    applicant_sangha_sevi_pk: UUID | None = None
    applicant_name: str | None = None
    round_no: int
    application_status: str
    sent_at: datetime | None = None
    decided_at: datetime | None = None
    decision_remarks: str | None = None
    accepted_count: int = 0
    # what the caller may do now
    can_change: bool = False
    can_send: bool = False
    can_withdraw: bool = False
    can_decide: bool = False
    my_answer: str | None = None
    members: list[NamedMember] = []
    history: list[HistoryStep] = []


class ApplicationListResponse(BaseModel):
    items: list[ApplicationResponse]
    total: int


class Member(BaseModel):
    patha_chakra_member_pk: UUID
    sangha_sevi_pk: UUID
    sangha_sevi_id: str
    name: str
    sakha_name: str | None = None
    member_status: str
    joined_on: date | None = None
    ended_on: date | None = None
    end_reason: str | None = None
    position_code: str | None = None      # his seat on the Governing Body today, if any


class PathaChakraResponse(BaseModel):
    organization_pk: UUID
    organization_name: str
    organization_code: str | None = None
    status_code: str
    active_member_count: int
    members: list[Member] = []
    my_positions: list[str] = []
    can_add_members: bool = False
    can_remove_members: bool = False
    can_ask_reactivation: bool = False
    open_reactivation_pk: UUID | None = None
    history: list[HistoryStep] = []


class MyPathaChakra(BaseModel):
    """GET /patha-chakra/my: the caller's own place in all this."""
    membership: Member | None = None
    patha_chakra: PathaChakraResponse | None = None
    invitations: list[dict] = []          # Patha Chakras that invited him (member rows INVITED)
    applications: list[ApplicationResponse] = []   # started by him or naming him
    is_parichalak: bool = False
    awaiting_my_decision: int = 0
    can_start_as_admin: bool = False
    can_apply: bool = False
    apply_problem: str | None = None
