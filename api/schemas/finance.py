"""
Pydantic models and controlled-value catalogues for the Finance API (Tier 12).

Backs api/routers/finance.py. Authority: docs/03_Solution/modules/finance/
(SOL-FIN-001..005, business rules FIN-BR-001..068).

Conventions:
  - The status / type / category sets below are the ONE definition used by the
    router, the /finance/reference endpoint (and therefore the UI) and the
    DDL parity test; they mirror the CHECK constraints in
    database/ddl/14_finance/.
  - The payment method is a master_data ``value_code`` (category
    PAYMENT_METHOD, admin-extendable), resolved server-side (unknown -> 422).
  - Money is Decimal, strictly positive, two decimals (NUMERIC(14,2));
    direction comes from the transaction type, not the sign.
  - Lifecycle ``status`` is never writable through PATCH; it moves only through
    the ``/transition`` endpoints.
"""

import re
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from pydantic import AfterValidator, BaseModel, Field, field_validator, model_validator

from api.schemas.governance_meetings import MeetingLink

# ── Controlled values (mirror the DDL CHECK constraints) ─────────────────

YEAR_STATUSES = ("PLANNED", "OPEN", "CLOSING", "CLOSED")
SCOPE_STATUSES = ("DRAFT", "ACTIVE", "CLOSING", "CLOSED")
SCOPE_TYPES = ("ORGANIZATION", "EVENT", "SPECIAL_PURPOSE", "RESTRICTED_FUND")
FUND_STATUSES = ("DRAFT", "ACTIVE", "INACTIVE")
FUND_TYPES = (
    "GENERAL", "SINKING_FUND", "PUBLICATION", "SPECIFIC_PURPOSE",
    "MEMBERSHIP_SUBSCRIPTION", "PRANAMI", "DONATION", "GRANT",
    "PROPERTY_INCOME", "MISCELLANEOUS",
)
# The short code of each fund type (3-5 letters, the second half of an automatic fund code, EKM-GEN) is MASTER DATA - category FUND_TYPE_CODE, seeded by
# database/seed/12_finance/05_fund_type_code_patch.sql and read by finance_contribution.fund_type_codes(); a new fund type needs a row there.
TRANSACTION_TYPES = ("INCOME", "EXPENSE", "ADJUSTMENT")
TRANSACTION_STATUSES = ("DRAFT", "PENDING_APPROVAL", "APPROVED", "POSTED", "SETTLED", "REJECTED", "CANCELLED")
# The purpose a transaction is booked under is a FINANCE HEAD (finance_head), customizable per Sangha: there is
# no fixed category list any more. A head's rules (direction, restricted, required fund type, Pranami, UPI) are data.
HEAD_DIRECTIONS = ("INCOME", "EXPENSE")
HEAD_STATUSES = ("ACTIVE", "INACTIVE")
ACCOUNT_STATUSES = ("ACTIVE", "INACTIVE")
ACCOUNT_TYPES = ("BANK", "POST_OFFICE")
PAYMENT_REQUEST_STATUSES = ("CREATED", "PENDING", "PAID", "FAILED", "EXPIRED", "CANCELLED")
GATEWAY_EVENT_OUTCOMES = ("POSTED", "PAID_NEEDS_REVIEW", "DUPLICATE", "IGNORED", "FAILED", "EXPIRED",
                          "UNKNOWN_REQUEST", "REJECTED_SIGNATURE", "ERROR")
RECEIPT_STATUSES = ("DRAFT", "ISSUED", "CANCELLED")
PAYMENT_STATUSES = ("DRAFT", "APPROVED", "INITIATED", "COMPLETED", "CANCELLED")
TRANSFER_STATUSES = ("DRAFT", "PENDING_APPROVAL", "APPROVED", "EXECUTED", "COMPLETED", "REJECTED", "CANCELLED")

MONEY_MAX = Decimal("999999999999.99")  # NUMERIC(14,2)


def _money(value: Decimal) -> Decimal:
    if value.as_tuple().exponent < -2:
        raise ValueError("Amount can have at most two decimal places.")
    return value


# Positive INR amount with at most two decimals.
Amount = Annotated[Decimal, Field(gt=0, le=MONEY_MAX), AfterValidator(_money)]


# ═══════════════════════════════════════════════════════════════════════
# Common
# ═══════════════════════════════════════════════════════════════════════

class TransitionRequest(BaseModel):
    """Move a record along its lifecycle; ``remarks`` is mandatory for reject / cancel."""

    status: str = Field(..., description="Target status")
    remarks: str | None = Field(None, max_length=2000)


class NamedCode(BaseModel):
    code: str
    name: str


class FinanceReference(BaseModel):
    """Everything the UI needs to build its pick-lists, from one definition."""

    finance_admin: bool                     # the caller is a finance ADMINISTRATOR (may create scopes and funds), not only a Treasurer
    kendra_side: bool = False               # the caller's admin scope reaches the Kendra: only they see the Kendra's procedures (annual budget, Sinking Fund dues)
    mahila_organization: dict | None = None  # the central Mahila Sangha {organization_pk, organization_name} when the caller's scope reaches it (its budget, audit; owner 2026-12-09)
    payment_methods: list[NamedCode]
    fund_types: list[str]
    fund_type_codes: dict[str, str]        # each fund type's short code (the part of an automatic fund code that names the type)
    scope_type_codes: dict[str, str]       # each scope type's short code (the part of an automatic scope code that names the type)
    scope_types: list[str]
    transaction_types: list[str]
    head_directions: list[str]
    account_types: list[str]
    gateway_providers: list[str]            # adapters ENABLED on this server (empty = UPI collection is off)
    disbursement_purposes: list[NamedCode]  # Bye-Law-permitted purposes (KENDRA_* / MAHILA_* prefix), master_data DISBURSEMENT_PURPOSE
    statuses: dict[str, list[str]]
    transitions: dict[str, list[dict]]


# ═══════════════════════════════════════════════════════════════════════
# Financial year
# ═══════════════════════════════════════════════════════════════════════

class YearCreate(BaseModel):
    """A Financial Year always runs 01 April - 31 March; only the starting year is chosen."""

    start_year: int = Field(..., ge=2000, le=2100, description="2026 -> year 2026-27 (2026-04-01 .. 2027-03-31)")


class CarriedOver(BaseModel):
    """What moved on to the open year when a year opened or closed (owner 2026-11-23: scopes and funds move to the next financial year automatically)."""

    to_year_code: str
    scopes: int
    funds: int                      # the funds of those scopes: a fund has no year of its own, it follows its scope, and its balance is cumulative
    scope_codes: list[str]


class YearResponse(BaseModel):
    financial_year_pk: UUID
    year_code: str
    start_date: date
    end_date: date
    status: str
    transaction_count: int = 0
    carried_over: CarriedOver | None = None      # only on the response of the transition that moved something


class YearListResponse(BaseModel):
    items: list[YearResponse]
    total: int


# ═══════════════════════════════════════════════════════════════════════
# Financial scope
# ═══════════════════════════════════════════════════════════════════════

class ScopeCreate(BaseModel):
    scope_code: str | None = Field(None, min_length=1, max_length=50, description="Left out, it is made from the Sangha's code and the scope type's code (EKM-ORG, EKM-EVT)")
    scope_name: str = Field(..., min_length=1, max_length=200)
    scope_type: str = Field(..., description="ORGANIZATION / EVENT / SPECIAL_PURPOSE / RESTRICTED_FUND")
    organization_pk: UUID | None = Field(None, description="Owning organization; omit for a scope with none (global authority only)")
    financial_year_pk: UUID | None = None
    parent_scope_pk: UUID | None = None
    activate: bool = Field(False, description="Create it ACTIVE instead of DRAFT (the same finance permission does both, so a draft is only an extra step)")


class ScopeUpdate(BaseModel):
    """Only while the scope is DRAFT or ACTIVE; code, type and organization are immutable."""

    scope_name: str | None = Field(None, min_length=1, max_length=200)
    financial_year_pk: UUID | None = None
    parent_scope_pk: UUID | None = None


class ScopeResponse(BaseModel):
    financial_scope_pk: UUID
    scope_code: str
    scope_name: str
    scope_type: str
    organization_pk: UUID | None
    organization_name: str | None
    financial_year_pk: UUID | None
    year_code: str | None
    parent_scope_pk: UUID | None
    parent_scope_code: str | None
    status: str
    fund_count: int = 0
    transaction_count: int = 0
    sub_scope_count: int = 0                  # year sub-scopes under this global scope (owner 19-12-2026, hierarchy display)
    parent_scope_name: str | None = None


class ScopeListResponse(BaseModel):
    items: list[ScopeResponse]
    total: int
    page: int
    page_size: int


# ═══════════════════════════════════════════════════════════════════════
# Fund
# ═══════════════════════════════════════════════════════════════════════

class FundCreate(BaseModel):
    fund_code: str | None = Field(None, min_length=1, max_length=50, description="Left out, it is made from the Sangha's code and the fund type's code (EKM-GEN)")
    fund_name: str = Field(..., min_length=1, max_length=200)
    fund_type: str
    financial_scope_pk: UUID
    is_restricted: bool = False
    restriction_purpose: str | None = Field(None, max_length=2000)
    organization_pk: UUID | None = Field(None, description="The Sakha, for a SINKING_FUND (FIN-BR-023/024)")
    activate: bool = Field(False, description="Create it ACTIVE instead of DRAFT; only when its scope is ACTIVE (otherwise it stays DRAFT)")


class FundUpdate(BaseModel):
    fund_name: str | None = Field(None, min_length=1, max_length=200)
    restriction_purpose: str | None = Field(None, max_length=2000)
    is_restricted: bool | None = Field(None, description="Only while the fund is DRAFT")


class FundResponse(BaseModel):
    fund_master_pk: UUID
    fund_code: str
    fund_name: str
    fund_type: str
    financial_scope_pk: UUID
    scope_code: str
    scope_name: str
    is_restricted: bool
    restriction_purpose: str | None
    organization_pk: UUID | None
    organization_name: str | None
    status: str
    balance: Decimal = Decimal("0.00")


class FundListResponse(BaseModel):
    items: list[FundResponse]
    total: int
    page: int
    page_size: int


# ═══════════════════════════════════════════════════════════════════════
# Transaction
# ═══════════════════════════════════════════════════════════════════════

class TransactionCreate(BaseModel):
    financial_year_pk: UUID
    financial_scope_pk: UUID
    fund_master_pk: UUID | None = None
    transaction_type: str = Field(..., description="INCOME / EXPENSE / ADJUSTMENT")
    finance_head_pk: UUID = Field(..., description="The finance head (purpose) of this entry; must belong to the scope's organization")
    amount: Amount
    transaction_date: date
    description: str | None = Field(None, max_length=2000)
    person_pk: UUID | None = None
    sangha_sevi_pk: UUID | None = None
    sangha_sevi_id: str | None = Field(
        None, max_length=20,
        description="Business id of the member the money is from / for (e.g. 'SS12'); resolves person_pk and "
                    "sangha_sevi_pk and makes the entry appear in that member's own Pranami tab",
    )


class TransactionUpdate(BaseModel):
    """DRAFT only. Omitted fields are unchanged; explicit null clears fund / description / person / sevi."""

    financial_year_pk: UUID | None = None
    financial_scope_pk: UUID | None = None
    fund_master_pk: UUID | None = None
    transaction_type: str | None = None
    finance_head_pk: UUID | None = None
    amount: Amount | None = None
    transaction_date: date | None = None
    description: str | None = Field(None, max_length=2000)
    person_pk: UUID | None = None
    sangha_sevi_pk: UUID | None = None
    sangha_sevi_id: str | None = Field(None, max_length=20, description="Member business id; null / blank unlinks the member")


class TransactionResponse(BaseModel):
    financial_transaction_pk: UUID
    transaction_reference: str
    financial_year_pk: UUID
    year_code: str
    financial_scope_pk: UUID
    scope_code: str
    scope_name: str
    scope_organization_pk: UUID | None
    scope_organization_name: str | None
    fund_master_pk: UUID | None
    fund_code: str | None
    fund_name: str | None
    transaction_type: str
    finance_head_pk: UUID | None
    finance_head_name: str | None
    transaction_category: str               # immutable snapshot of the head's code
    amount: Decimal
    transaction_date: date
    description: str | None
    person_pk: UUID | None
    person_name: str | None
    sangha_sevi_pk: UUID | None
    sangha_sevi_id: str | None
    status: str
    created_by_sangha_sevi_pk: UUID | None
    created_at: datetime
    receipted_amount: Decimal = Decimal("0.00")
    paid_amount: Decimal = Decimal("0.00")


class TransactionListResponse(BaseModel):
    items: list[TransactionResponse]
    total: int
    page: int
    page_size: int


# ═══════════════════════════════════════════════════════════════════════
# Receipt / payment evidence
# ═══════════════════════════════════════════════════════════════════════

class ReceiptCreate(BaseModel):
    receipt_date: date
    amount: Amount
    received_from: str | None = Field(None, max_length=200)
    payment_method_code: str | None = Field(None, description="PAYMENT_METHOD value_code, e.g. 'UPI'")
    instrument_reference: str | None = Field(None, max_length=100, description="UPI transaction id / cheque no. / bank reference")
    person_pk: UUID | None = None


class ReceiptResponse(BaseModel):
    financial_receipt_pk: UUID
    receipt_number: str
    financial_transaction_pk: UUID
    transaction_reference: str
    receipt_date: date
    amount: Decimal
    received_from: str | None
    payment_method_code: str | None
    payment_method_name: str | None
    instrument_reference: str | None
    person_pk: UUID | None
    person_name: str | None
    status: str
    cancellation_reason: str | None
    created_at: datetime


class ReceiptListResponse(BaseModel):
    items: list[ReceiptResponse]
    total: int
    page: int
    page_size: int


class PaymentCreate(BaseModel):
    payment_date: date
    amount: Amount
    paid_to: str | None = Field(None, max_length=200)
    payment_method_code: str | None = Field(None, description="PAYMENT_METHOD value_code, e.g. 'UPI'")
    instrument_reference: str | None = Field(None, max_length=100, description="UPI transaction id / cheque no. / bank reference")
    person_pk: UUID | None = None
    deviation_note: str | None = Field(None, max_length=2000, description="Why the payment is for more than the approved entry or for a "
                                       "different person (a Sakha's payment only; required then)")


class PaymentResponse(BaseModel):
    financial_payment_pk: UUID
    payment_reference: str
    financial_transaction_pk: UUID
    transaction_reference: str
    payment_date: date
    amount: Decimal
    paid_to: str | None
    payment_method_code: str | None
    payment_method_name: str | None
    instrument_reference: str | None
    person_pk: UUID | None
    person_name: str | None
    deviation_note: str | None = None
    status: str
    created_at: datetime


class PaymentListResponse(BaseModel):
    items: list[PaymentResponse]
    total: int
    page: int
    page_size: int


# ═══════════════════════════════════════════════════════════════════════
# Transfer
# ═══════════════════════════════════════════════════════════════════════

class TransferCreate(BaseModel):
    financial_year_pk: UUID
    source_scope_pk: UUID
    destination_scope_pk: UUID
    source_fund_pk: UUID | None = None
    destination_fund_pk: UUID | None = None
    amount: Amount
    transfer_date: date
    purpose: str = Field(..., min_length=1, max_length=2000)


class TransferResponse(BaseModel):
    financial_transfer_pk: UUID
    transfer_reference: str
    financial_year_pk: UUID
    year_code: str
    source_scope_pk: UUID
    source_scope_code: str
    source_scope_name: str
    destination_scope_pk: UUID
    destination_scope_code: str
    destination_scope_name: str
    source_fund_pk: UUID | None
    source_fund_code: str | None
    destination_fund_pk: UUID | None
    destination_fund_code: str | None
    amount: Decimal
    transfer_date: date
    purpose: str
    status: str
    created_by_sangha_sevi_pk: UUID | None
    created_at: datetime


class TransferListResponse(BaseModel):
    items: list[TransferResponse]
    total: int
    page: int
    page_size: int


# ═══════════════════════════════════════════════════════════════════════
# Receiving accounts (per Sangha)
# ═══════════════════════════════════════════════════════════════════════

class AccountCreate(BaseModel):
    organization_pk: UUID
    account_label: str = Field(..., min_length=1, max_length=100)
    account_type: str = Field("BANK", description="BANK / POST_OFFICE")
    bank_name: str | None = Field(None, max_length=150)
    branch_name: str | None = Field(None, max_length=150)
    account_holder_name: str = Field(..., min_length=1, max_length=200)
    account_number_last4: str | None = Field(None, description="Last four digits ONLY - the full number is never stored")
    ifsc_code: str | None = Field(None, max_length=11)
    upi_vpa: str | None = Field(None, max_length=100, description="The UPI id payments are made to, e.g. sakha@okbank")
    gateway_provider: str | None = Field(None, max_length=30, description="MOCK / RAZORPAY - an adapter enabled on the server")
    gateway_credential_ref: str | None = Field(None, max_length=40, description="NAME of a server-side credential set (never a key)")
    gateway_merchant_ref: str | None = Field(None, max_length=100, description="Provider-side merchant / linked-account id (not a secret)")
    is_default: bool = False


class AccountUpdate(BaseModel):
    """Organization is immutable. Omitted = unchanged; explicit null clears an optional field."""

    account_label: str | None = Field(None, min_length=1, max_length=100)
    account_type: str | None = None
    bank_name: str | None = Field(None, max_length=150)
    branch_name: str | None = Field(None, max_length=150)
    account_holder_name: str | None = Field(None, min_length=1, max_length=200)
    account_number_last4: str | None = None
    ifsc_code: str | None = Field(None, max_length=11)
    upi_vpa: str | None = Field(None, max_length=100)
    gateway_provider: str | None = Field(None, max_length=30)
    gateway_credential_ref: str | None = Field(None, max_length=40)
    gateway_merchant_ref: str | None = Field(None, max_length=100)
    is_default: bool | None = None


class AccountResponse(BaseModel):
    financial_account_pk: UUID
    organization_pk: UUID
    organization_name: str | None
    account_label: str
    account_type: str
    bank_name: str | None
    branch_name: str | None
    account_holder_name: str
    account_number_last4: str | None
    ifsc_code: str | None
    upi_vpa: str | None
    gateway_provider: str | None
    gateway_credential_ref: str | None
    gateway_merchant_ref: str | None
    gateway_ready: bool = False             # provider enabled on this server AND its credential set fully configured
    is_default: bool
    status: str
    head_count: int = 0                     # heads whose UPI collection settles into this account


class AccountListResponse(BaseModel):
    items: list[AccountResponse]
    total: int
    page: int
    page_size: int


# ═══════════════════════════════════════════════════════════════════════
# Finance heads (customizable per Sangha, Kendra templates)
# ═══════════════════════════════════════════════════════════════════════

class HeadCreate(BaseModel):
    organization_pk: UUID | None = Field(None, description="Owning Sangha; omit for a Kendra TEMPLATE (global authority only)")
    head_code: str = Field(..., min_length=2, max_length=50, description="UPPER_SNAKE_CASE, immutable once created")
    head_name: str = Field(..., min_length=1, max_length=150)
    description: str | None = Field(None, max_length=2000)
    direction: str = Field(..., description="INCOME / EXPENSE")
    is_restricted: bool = False
    restriction_purpose: str | None = Field(None, max_length=2000)
    required_fund_type: str | None = Field(None, description="e.g. SINKING_FUND: entries must go to a fund of this type")
    is_pranami: bool = Field(False, description="Show these contributions in the member's own Pranami tab")
    allow_upi: bool = Field(False, description="May be collected by UPI (needs a collection scope and account)")
    collection_scope_pk: UUID | None = None
    collection_fund_pk: UUID | None = None
    collection_account_pk: UUID | None = None
    skips_approval: bool = Field(False, description="INCOME only: a Sakha posts income on this head without the Treasurer / President approval")
    treasurer_limit: Amount | None = Field(None, description="EXPENSE only: what a Sakha's Treasurer may approve alone on this head")
    requires_member: bool = Field(False, description="EXPENSE only: a reimbursement head - the member who paid must be named on the entry")


class EventCreate(BaseModel):
    """
    Set up an event a Sangha collects for (for example Rasa) in one step: an ACTIVE financial scope of type EVENT plus a
    member-payable UPI head collecting into it. Closing the event later is switching its head off.

    Programmes & Events (SOL-MOD21-006 §8, owner 13-12-2026): pass ``event_pk`` to collect for a Programmes & Events
    event - the scope then names the event (financial_scope.event_pk), takes its name, and the Sangha must be the event's
    organizer; ``fixed_amount`` is the registration fee (empty = any amount). Done by the organizer's Treasurer or a
    Finance admin (FINANCE_CONFIGURE on the organizer), as every Finance configuration.
    """

    organization_pk: UUID = Field(..., description="The Sangha running the event (own Sakha or the Kendra)")
    event_name: str | None = Field(None, min_length=1, max_length=150, description="Required unless event_pk is given")
    description: str | None = Field(None, max_length=2000, description="Shown to members: dates, venue, what the contribution is for")
    collection_account_pk: UUID = Field(..., description="The Sangha's receiving account (with a gateway configured)")
    event_pk: UUID | None = Field(None, description="The Programmes & Events event this collects for")
    fixed_amount: Decimal | None = Field(None, gt=0, max_digits=14, decimal_places=2, description="The registration fee; empty = any amount")

    @model_validator(mode="after")
    def _named(self):
        if self.event_pk is None and not (self.event_name or "").strip():
            raise ValueError("event_name is required unless event_pk is given.")
        return self


class HeadUpdate(BaseModel):
    """
    Code, organization, direction, restriction and required fund type never change once a transaction uses the head;
    name, description, order, Pranami, UPI collection and the collection targets stay editable. Explicit null clears.
    """

    head_name: str | None = Field(None, min_length=1, max_length=150)
    description: str | None = Field(None, max_length=2000)
    restriction_purpose: str | None = Field(None, max_length=2000)
    is_pranami: bool | None = None
    allow_upi: bool | None = None
    collection_scope_pk: UUID | None = None
    collection_fund_pk: UUID | None = None
    collection_account_pk: UUID | None = None
    fixed_amount: Amount | None = None
    due_period: str | None = Field(None, description="YEARLY / MONTHLY / ONE_TIME; needed with a fixed amount")
    allow_part_payment: bool | None = None
    skips_approval: bool | None = None
    treasurer_limit: Amount | None = None
    requires_member: bool | None = None


class HeadResponse(BaseModel):
    finance_head_pk: UUID
    organization_pk: UUID | None
    organization_name: str | None
    is_template: bool
    head_code: str
    head_name: str
    description: str | None
    direction: str
    is_restricted: bool
    restriction_purpose: str | None
    required_fund_type: str | None
    is_pranami: bool
    allow_upi: bool
    collection_scope_pk: UUID | None
    collection_scope_code: str | None
    collection_scope_name: str | None = None
    collection_fund_pk: UUID | None
    collection_fund_code: str | None
    collection_fund_name: str | None = None
    collection_account_pk: UUID | None
    collection_account_label: str | None
    template_head_pk: UUID | None
    status: str
    transaction_count: int = 0
    fixed_amount: Decimal | None = None
    due_date: date | None = None             # the date the amount is due by (set when the payment portal is opened)
    due_period: str | None = None
    allow_part_payment: bool = False
    applies_to_all_sakhas: bool = False
    skips_approval: bool = False
    treasurer_limit: Decimal | None = None
    requires_member: bool = False
    is_kendra_copy: bool = False             # a Sakha's own copy of a Kendra all-Sakhas head (amount / name follow the Kendra)
    needs_account: bool = False              # a copy with no receiving account yet: members cannot pay it
    copy_count: int = 0                      # on an all-Sakhas source: how many Sakhas hold a copy


class HeadDeleteResult(BaseModel):
    deleted: bool = True
    head_code: str
    copies_deleted: int = Field(0, description="For a Kendra head for all Sakhas: how many Sakha copies were removed with it")


class HeadListResponse(BaseModel):
    items: list[HeadResponse]
    total: int
    page: int
    page_size: int


DUE_PERIODS = ("YEARLY", "MONTHLY", "ONE_TIME")
CONTRIBUTION_TARGETS = ("ORGANIZATION", "ALL_SAKHAS")


class ContributionCreate(BaseModel):
    """
    The SIMPLE way to add a contribution (owner 2026-11-15): name, amount, how often, part payment. The server fills in the code,
    INCOME direction, member-visible, UPI collection, the Sangha's scope and (when omitted) its default receiving account.
    """

    organization_pk: UUID = Field(..., description="The Sangha that collects; for ALL_SAKHAS the Kendra")
    applies_to: str = Field("ORGANIZATION", description="ORGANIZATION = this Sangha only; ALL_SAKHAS = Kendra only: every Sakha gets its own copy")
    head_name: str = Field(..., min_length=1, max_length=150)
    description: str | None = Field(None, max_length=2000)
    fixed_amount: Amount | None = Field(None, description="Leave out for a free-amount contribution (donation style)")
    due_period: str | None = Field(None, description="YEARLY / MONTHLY / ONE_TIME; required with an amount")
    allow_part_payment: bool = False
    collection_account_pk: UUID | None = Field(None, description="Omit to use the Sangha's default receiving account; ignored for ALL_SAKHAS")
    collection_scope_pk: UUID | None = Field(None, description="The Sangha's ACTIVE financial scope the money is booked into; omit for its general scope (created when it has none). Not for ALL_SAKHAS (each Sakha uses its own)")
    collection_fund_pk: UUID | None = Field(None, description="Optional ACTIVE fund of that scope; needs collection_scope_pk")
    open_portal: bool = Field(True, description="False: create the head with its payment portal CLOSED (not in members' Pranami tab); open it later with POST /heads/{pk}/portal")


class PortalToggle(BaseModel):
    open: bool = Field(..., description="True: members of the Sangha can pay this head (it appears in their Pranami tab); False: closed")
    # What members are asked to pay, set when the portal is opened. Send all three (the page does); fixed_amount null = any amount.
    # A Sakha's copy of a Kendra head ignores nothing: sending these for a copy is refused (the Kendra sets the amount).
    fixed_amount: Amount | None = Field(None, description="Amount each member is asked to pay; null = any amount (donation style)")
    due_period: str | None = Field(None, description="YEARLY / MONTHLY / ONE_TIME; required with an amount")
    due_date: date | None = Field(None, description="The date it is due by. EVERY Pranami has one (a free-amount head too): required when the portal is opened, unless the head already has one")
    allow_part_payment: bool = False


class ContributionResult(BaseModel):
    head: HeadResponse
    copies_created: int = 0                   # ALL_SAKHAS: Sakhas that received a copy now
    needs_account: bool = False               # the head cannot be paid yet: add a receiving account with a payment gateway


class SyncCopiesResult(BaseModel):
    created: int                              # Sakhas that had no copy of the Kendra head yet
    updated: int                              # copies brought in line with the Kendra's name / amount / schedule


class GatewayProviderReadiness(BaseModel):
    provider: str
    enabled: bool                       # listed in UPI_GATEWAY_ENABLED_PROVIDERS on this server
    webhook_url: str                    # what to register with the provider (the provider's own dashboard)
    webhook_events: list[str]
    needs_credentials: bool             # MOCK needs none; a real provider needs UPI_<REF>_KEY_ID / _KEY_SECRET / _WEBHOOK_SECRET
    accounts_using_it: int              # receiving accounts (in the caller's scope) set to this provider
    accounts_ready: int                 # ... of which can take a payment now


class GatewayReadiness(BaseModel):
    """What to do - and what is already done - before a payment gateway can take real money. No secrets, only names."""

    providers: list[GatewayProviderReadiness]
    webhook_public: bool                # False on localhost: a provider cannot reach it, a tunnel or the deployed URL is needed
    request_expiry_minutes: int
    min_window_minutes: dict[str, int]  # provider -> the shortest payment window it accepts
    window_ok: bool
    credential_sets: list[str]          # the credential set names accounts use (e.g. RAZORPAY_MAIN) - the keys are UPI_<NAME>_...
    dev_install: bool


class AdoptTemplates(BaseModel):
    organization_pk: UUID
    template_pks: list[UUID] | None = Field(None, description="Only these templates; omit for every active template")


class AdoptTemplatesResult(BaseModel):
    created: int
    skipped: int                              # heads with that code already exist in the Sangha
    items: list[HeadResponse]


# ═══════════════════════════════════════════════════════════════════════
# UPI payment requests
# ═══════════════════════════════════════════════════════════════════════

class PaymentRequestCreate(BaseModel):
    """A treasurer asks a payer to pay by UPI; the head decides the scope, fund and account."""

    finance_head_pk: UUID
    amount: Amount
    sangha_sevi_id: str | None = Field(None, max_length=20, description="The paying member (e.g. SS12), if any")
    payer_name: str | None = Field(None, max_length=200, description="For a payer who is not a member")
    note: str | None = Field(None, max_length=500)


class MyPayRequest(BaseModel):
    """A signed-in member paying their OWN Pranami; the payer is the token, never a field."""

    finance_head_pk: UUID
    amount: Amount


class PaymentRequestResponse(BaseModel):
    upi_payment_request_pk: UUID
    request_reference: str
    finance_head_pk: UUID
    head_name: str
    financial_account_pk: UUID
    account_label: str
    upi_vpa: str | None
    organization_name: str | None
    financial_scope_pk: UUID
    scope_code: str
    amount: Decimal
    payer_sangha_sevi_id: str | None
    payer_name: str | None
    note: str | None
    provider: str
    provider_order_id: str | None           # the gateway's own id for this order (for reconciliation; not a secret)
    pay_url: str | None
    upi_uri: str | None
    expires_at: datetime
    status: str
    provider_payment_id: str | None
    paid_amount: Decimal | None
    paid_at: datetime | None
    failure_reason: str | None
    review_reason: str | None
    transaction_reference: str | None
    receipt_number: str | None
    line_count: int = 0                      # >0: one payment for several contributions (see /payment-requests/{pk})
    created_at: datetime


class PaymentRequestListResponse(BaseModel):
    items: list[PaymentRequestResponse]
    total: int
    page: int
    page_size: int


class MyPayableHead(BaseModel):
    """
    One contribution card of the member's own Pranami tab: a head of their OWN Sakha or the Kendra, with its fixed amount and
    what they have paid / still owe in the current period. ``payable`` is false while the Sangha has no ready receiving account.
    """

    finance_head_pk: UUID
    head_name: str
    description: str | None
    organization_pk: UUID
    organization_name: str | None           # the Sangha the money goes to
    is_kendra: bool
    event_name: str | None                  # set when the head collects for an event (e.g. Rasa)
    upi_vpa: str | None
    fixed_amount: Decimal | None = None
    due_period: str | None = None
    due_date: date | None = None            # the date it is due by; None for a free-amount head
    overdue: bool = False                   # past its due date and still unpaid (DUE / PART)
    allow_part_payment: bool = False
    state: str = "OPEN"                     # PAID / PART / DUE / OPEN (no fixed amount)
    paid_amount: Decimal = Decimal("0")
    due_amount: Decimal | None = None
    pending_amount: Decimal = Decimal("0")  # in an unexpired UPI request, not booked yet - never counted as paid
    pending_request_pk: UUID | None = None  # that waiting request (the newest), so the member can resume or cancel it
    period_label: str | None = None         # e.g. "2026-27", "Nov 2026" or "one time"
    payable: bool = True
    paused: bool = False                       # the financial year (or this Sangha's books for it) is closing / closed: payment is switched off, with the reason below
    unavailable_reason: str | None = None


class MyPayment(BaseModel):
    """The member-facing view of their own payment request (no internal review notes or ids)."""

    upi_payment_request_pk: UUID
    request_reference: str
    head_name: str
    organization_name: str | None           # the Sangha being paid
    amount: Decimal
    status: str
    pay_url: str | None
    upi_uri: str | None
    expires_at: datetime
    paid_at: datetime | None
    receipt_number: str | None
    financial_receipt_pk: UUID | None = None   # the member's own receipt: GET /finance/my-pranami/receipts/{pk}/pdf
    demo_payable: bool = False                 # a demo (MOCK gateway) payment still waiting: the page offers "Complete the payment (demo)"
    items: list["MyPaymentItem"] = []          # a payment for several contributions: what it covers, with each one's own receipt


class MyPaymentRequest(MyPayment):
    """A payment a treasurer / admin ASKED this member to make (it appears in their Pranami tab until paid, declined or expired)."""

    asked_by_name: str | None = None           # who asked; None for a payment the member started themselves
    note: str | None = None


class MyPaymentItem(BaseModel):
    head_name: str
    amount: Decimal
    receipt_number: str | None = None
    financial_receipt_pk: UUID | None = None


class MyPayItem(BaseModel):
    finance_head_pk: UUID
    amount: Amount


class MyPayMultipleRequest(BaseModel):
    """A signed-in member paying SEVERAL of their own contributions in one UPI payment; the payer is the token, never a field."""

    items: list[MyPayItem] = Field(..., min_length=1, max_length=12)


MyPayment.model_rebuild()


class WebhookAck(BaseModel):
    outcome: str


# ═══════════════════════════════════════════════════════════════════════
# Member-facing: "My Pranami"
# ═══════════════════════════════════════════════════════════════════════

class MyPranamiReceipt(BaseModel):
    financial_receipt_pk: UUID               # the member's own receipt: GET /finance/my-pranami/receipts/{pk}/pdf
    receipt_number: str
    receipt_date: date
    amount: Decimal
    payment_method_name: str | None
    instrument_reference: str | None


class MyPranamiItem(BaseModel):
    financial_transaction_pk: UUID
    transaction_reference: str
    transaction_date: date
    year_code: str
    transaction_category: str
    finance_head_name: str
    amount: Decimal
    scope_name: str
    organization_name: str | None
    status: str
    receipts: list[MyPranamiReceipt] = []


class MyPranami(BaseModel):
    """
    The caller's OWN Pranami: posted / settled income of the Pranami categories linked to them
    (by Sangha Sevi or person). Nothing else of the books is exposed - no descriptions, no
    funds, no other member.
    """

    sangha_sevi_id: str | None
    items: list[MyPranamiItem]


# ═══════════════════════════════════════════════════════════════════════
# Sakha approval chain: bills, the Treasurer's default limit, decisions (owner decision 2026-11-17)
# ═══════════════════════════════════════════════════════════════════════

class BillCreate(BaseModel):
    """One bill / receipt / invoice supporting a spend. The app stores the record (and an optional https link), not the file."""

    vendor_name: str = Field(..., min_length=1, max_length=200, description="Who issued it, or the member being reimbursed")
    bill_number: str | None = Field(None, max_length=100)
    bill_date: date
    amount: Amount
    document_url: str | None = Field(None, max_length=500, description="Optional https link to a photo / scan (for example a Drive file)")
    description: str | None = Field(None, max_length=2000)

    @field_validator("document_url")
    @classmethod
    def _https_only(cls, v):
        if v is None:
            return v
        v = v.strip()
        if not v:
            return None
        if not re.match(r"^https://[^\s]+$", v, re.IGNORECASE):
            raise ValueError("The bill link must start with https://")
        return v


class BillResponse(BaseModel):
    finance_transaction_bill_pk: UUID
    vendor_name: str
    bill_number: str | None
    bill_date: date
    amount: Decimal
    document_url: str | None
    description: str | None
    created_at: datetime


class BillListResponse(BaseModel):
    items: list[BillResponse]
    total_amount: Decimal                    # what the live bills add up to; a Sakha spend needs it equal to the amount
    count: int


class ApprovalPolicyWrite(BaseModel):
    organization_pk: UUID
    default_treasurer_limit: Amount | None = Field(None, description="What the Treasurer may approve alone on a head with no limit of its own; null = none")


class ApprovalPolicyResponse(BaseModel):
    organization_pk: UUID
    organization_name: str | None
    default_treasurer_limit: Decimal | None


class ApprovalStepResponse(BaseModel):
    step_no: int
    position_code: str                       # TREASURER / PRESIDENT / SECRETARY (Secretary = President seat vacant)
    decision: str
    decided_at: datetime
    decided_by_name: str | None
    remarks: str | None
    cover_reason: str | None


class ApprovalState(BaseModel):
    """Where one entry stands in the Sakha chain."""

    applies: bool                            # false: not a Sakha entry, the ordinary single approval applies
    requires: str | None                     # NONE / TREASURER / TREASURER_THEN_PRESIDENT
    limit: Decimal | None                    # the Treasurer's limit that applied (expense only)
    steps: list[ApprovalStepResponse] = []
    next_stage: int | None = None
    next_position: str | None = None
    next_cover_reason: str | None = None
    complete: bool = False
    blocked_reason: str | None = None
    rule_seats: list[str] = []                # the seats of the organization's rule, in order (Governance says who sits in them)
    bills_total: Decimal = Decimal("0")
    bill_count: int = 0
    submit_problem: str | None = None        # what still stops the entry being submitted (bills / reimbursed member)


class ApprovalDecision(BaseModel):
    remarks: str | None = Field(None, max_length=2000)


class ApprovalResult(BaseModel):
    financial_transaction_pk: UUID
    transaction_reference: str
    status: str                              # the entry's status after this decision (PENDING_APPROVAL while a second step is due)
    final: str | None                        # APPROVED (the entry is now posted) / REJECTED / null = waiting for the next step
    message: str


class MyApprovalItem(BaseModel):
    """An entry waiting for the CALLER's approval, with what they need to judge it. Names, never ids of other people."""

    financial_transaction_pk: UUID
    transaction_reference: str
    transaction_type: str
    transaction_date: date
    head_name: str
    amount: Decimal
    description: str | None
    organization_name: str | None
    recorded_by_name: str | None
    member_name: str | None                  # the member being reimbursed, when named
    stage: int
    position_code: str                       # the office the caller acts in for this step
    cover_reason: str | None
    requires: str
    total_steps: int = 2                     # how many steps the organization's rule has
    limit: Decimal | None
    steps: list[ApprovalStepResponse] = []
    bills: list[BillResponse] = []
    bills_total: Decimal = Decimal("0")


class MyApprovals(BaseModel):
    items: list[MyApprovalItem]
    total: int


class TransferApprovalState(BaseModel):
    """Where one transfer stands in the SENDING Sakha's chain (owner 2026-11-27)."""

    applies: bool                            # false: the sending organization is not a Sakha, the ordinary approval applies
    requires: str | None                     # TREASURER / TREASURER_THEN_PRESIDENT
    limit: Decimal | None                    # the Sakha's default Treasurer limit that applied
    steps: list[ApprovalStepResponse] = []
    next_stage: int | None = None
    next_position: str | None = None
    next_cover_reason: str | None = None
    complete: bool = False
    blocked_reason: str | None = None
    rule_seats: list[str] = []                # the seats of the organization's rule, in order (Governance says who sits in them)


class TransferApprovalResult(BaseModel):
    financial_transfer_pk: UUID
    transfer_reference: str
    status: str                              # the transfer's status after this decision (PENDING_APPROVAL while a second step is due)
    final: str | None                        # APPROVED / REJECTED / null = waiting for the next step
    message: str


class MyTransferApprovalItem(BaseModel):
    """A transfer waiting for the CALLER's approval, with what they need to judge it."""

    financial_transfer_pk: UUID
    transfer_reference: str
    transfer_date: date
    amount: Decimal
    purpose: str
    organization_name: str                   # the sending Sakha
    source_scope_code: str | None = None
    destination_scope_code: str | None = None
    recorded_by_name: str | None = None
    stage: int | None = None
    position_code: str | None = None
    cover_reason: str | None = None
    requires: str | None = None
    total_steps: int = 2
    limit: Decimal | None = None
    steps: list[ApprovalStepResponse] = []


class MyTransferApprovals(BaseModel):
    items: list[MyTransferApprovalItem]
    total: int


# ═══════════════════════════════════════════════════════════════════════
# Approval rules and their changes (SOL-FIN-006)
# ═══════════════════════════════════════════════════════════════════════

RULE_RECORD_KINDS = ("ENTRY", "TRANSFER")
RULE_CHANGE_STATUSES = ("PROPOSED", "APPROVED", "REJECTED", "WITHDRAWN")


class RuleStep(BaseModel):
    """One step of a rule as proposed: which seat of which Governing Body approves it. Who sits in that seat, or acts on its behalf, is Governance's."""

    step_no: int = Field(..., ge=1)
    position_code: str = Field(..., min_length=1, max_length=50)
    body_type_code: str = Field(..., min_length=1, max_length=50)
    alone_within_limit: bool = False


class RuleStepResponse(RuleStep):
    is_locked: bool = False
    source_kind: str                          # SOURCE_DERIVED (Bye-Law) / INTERPRETATION / OWNER_RULE
    source_reference: str | None = None


class ApprovalRuleResponse(BaseModel):
    """The rule in force for an organization (its own copy, else its type's default) or the default of a type."""

    organization_pk: UUID | None = None
    organization_type_code: str | None = None
    record_kind: str
    origin: str                               # ORGANIZATION / DEFAULT
    steps: list[RuleStepResponse]
    can_propose: bool = False                 # the caller may propose a change to it
    open_change_pk: UUID | None = None        # a proposal still waiting for approval
    seat_options: list["SeatOption"] = []     # the posts of the body that supplies the approvers (Governance's composition)


class SeatOption(BaseModel):
    """A post a step may name. With an organization, who sits in it NOW (acting delegates included) is filled in."""

    position_code: str
    position_name: str
    holder_name: str | None = None            # the person acting in the seat now (the "on behalf" delegate when there is one), else its holder
    is_acting: bool = False                   # holder_name is someone acting on behalf of the seat's holder or in a vacant seat
    substantive_name: str | None = None       # the holder the acting person stands in for, when there is one
    is_vacant: bool = False                   # an organization was given and nobody sits in the seat


class RuleTypeOption(BaseModel):
    organization_type_code: str
    organization_type_name: str


class RuleTypeList(BaseModel):
    items: list[RuleTypeOption]


class RuleChangeCreate(BaseModel):
    """Exactly one of organization_pk (that organization's own copy) or organization_type_code (the level default)."""

    organization_pk: UUID | None = None
    organization_type_code: str | None = Field(None, max_length=50)
    record_kind: str = Field(..., description="ENTRY or TRANSFER")
    steps: list[RuleStep] = Field(..., min_length=1, max_length=5)
    reason: str = Field(..., min_length=1, max_length=2000)

    @field_validator("record_kind")
    @classmethod
    def _kind(cls, v: str) -> str:
        if v not in RULE_RECORD_KINDS:
            raise ValueError(f"record_kind must be one of {', '.join(RULE_RECORD_KINDS)}")
        return v


class RuleChangeResponse(BaseModel):
    finance_approval_rule_change_pk: UUID
    change_reference: str
    organization_pk: UUID | None = None
    organization_name: str | None = None
    organization_type_code: str | None = None
    record_kind: str
    status: str
    reason: str
    proposed_steps: list[RuleStep]
    proposed_by_name: str | None = None
    proposed_at: datetime
    decided_by_name: str | None = None
    decided_at: datetime | None = None
    decision_remarks: str | None = None
    can_decide: bool = False                  # the caller sits in the approver's seat now
    can_withdraw: bool = False                # the caller proposed it and it is still open
    message: str | None = None


class RuleChangeListResponse(BaseModel):
    items: list[RuleChangeResponse]
    total: int


# ═══════════════════════════════════════════════════════════════════════
# Summary
# ═══════════════════════════════════════════════════════════════════════

class FundSummaryRow(BaseModel):
    fund_master_pk: UUID
    fund_code: str
    fund_name: str
    scope_code: str
    is_restricted: bool
    income: Decimal
    expense: Decimal
    transfers_in: Decimal
    transfers_out: Decimal
    balance: Decimal


class CategorySummaryRow(BaseModel):
    transaction_type: str
    transaction_category: str
    finance_head_name: str | None = None
    total: Decimal
    count: int


class FinanceSummary(BaseModel):
    """
    Posted/settled income and expense (ADJUSTMENT rows are excluded: their sign
    convention is PENDING, lifecycle §40), pending-approval counts, per-fund
    balances and per-category totals, for the caller's visible scopes.
    """

    financial_year_pk: UUID | None
    year_code: str | None
    financial_scope_pk: UUID | None
    income_total: Decimal
    expense_total: Decimal
    net: Decimal
    pending_transactions: int
    pending_transfers: int
    draft_transactions: int
    by_fund: list[FundSummaryRow]
    by_category: list[CategorySummaryRow]


# ═══════════════════════════════════════════════════════════════════════
# Bye-Law disbursement authority (Kendra / central Mahila Sangha money)
# ═══════════════════════════════════════════════════════════════════════

class AuthorityWrite(BaseModel):
    """Steps 1 and 2 of a disbursement: the Governing Body's scheme approval and (Kendra) the President's written order."""

    resolution_reference: str = Field(..., min_length=1, max_length=100, description="Governing Body resolution / minute reference")
    resolution_date: date
    scheme_description: str = Field(..., min_length=1, max_length=4000, description="The scheme the Governing Body approved")
    purpose_code: str = Field(..., max_length=50, description="DISBURSEMENT_PURPOSE value; KENDRA_* or MAHILA_* to match the body")
    parichalak_consulted: bool = Field(False, description="Required for Mahila money and for Satsikshya Bistar")
    president_order_reference: str | None = Field(None, max_length=100, description="Kendra only: the President's written order")
    president_order_date: date | None = None


class AuthorityResponse(BaseModel):
    finance_disbursement_authority_pk: UUID
    bye_law_basis: str
    resolution_reference: str
    resolution_date: date
    scheme_description: str
    purpose_code: str
    purpose_name: str
    parichalak_consulted: bool
    president_order_reference: str | None
    president_order_date: date | None
    president_person_pk: UUID | None
    treasurer_person_pk: UUID | None
    treasurer_signed_at: datetime | None
    secretary_person_pk: UUID | None
    secretary_signed_at: datetime | None


class AuthorityState(BaseModel):
    """Whether Bye-Law controls apply to a payment / transfer, what they need, and where it stands."""

    applies: bool
    bye_law_basis: str | None
    requirements: list[str]
    authority: AuthorityResponse | None
    next_step: str | None
    status: str | None = None
    note: str | None = None


# ═══════════════════════════════════════════════════════════════════════
# Kendra annual budget (FIN-BR-041)
# ═══════════════════════════════════════════════════════════════════════

BUDGET_STATUSES = ("DRAFT", "REFERRED", "VIEWS_RECEIVED", "PASSED")


class BudgetCreate(BaseModel):
    financial_year_pk: UUID
    organization_pk: UUID | None = Field(None, description="The Kendra; left out, the one active Kendra is used")
    notes: str | None = Field(None, max_length=2000)


class BudgetLineWrite(BaseModel):
    """The planned amount for one head; writing a head that already has a line changes its amount."""

    finance_head_pk: UUID
    amount: Amount
    notes: str | None = Field(None, max_length=500)
    reason: str | None = Field(None, max_length=500, description="Why the line changes; required once the budget has left DRAFT (it is kept in the audit trail)")


class BudgetReferWrite(BaseModel):
    """Referring files a numbered letter from the Kendra to the Advisory Board in the Correspondence register, automatically."""

    referred_on: date | None = Field(None, description="The day the draft was sent; today when left out")


class BudgetViewsWrite(BaseModel):
    """
    The Advisory Board's considered views. Required before the budget can pass; they are views, not a veto. Recording them files the
    Advisory Board's reply in the Correspondence register (a reply to its copy of the referral), and the new letter's number becomes
    the budget's advisory reference - nobody types one.
    """

    advisory_views_date: date | None = Field(None, description="The day of the reply; today when left out")
    advisory_views_summary: str = Field(..., min_length=1, max_length=2000, description="What the Advisory Board said (it becomes the letter's remarks)")


class BudgetPassWrite(BaseModel):
    """The Governing Body passed the budget (SOL-GOV-006 M-17 / M-18): name the HELD Kendra Governing Body meeting and its decision,
    or - as that body's seated Secretary - record the meeting now in the same save. The resolution date is the meeting's date."""

    meeting: MeetingLink


class BudgetCorrectWrite(BaseModel):
    """
    A correction to what was recorded (owner 2026-11-24): the Advisory Board's summary once its views are on file. A reason is required and is kept,
    with the old and new text, in the audit trail. The Correspondence letters are not rewritten (history is never deleted): the correction lives on
    the budget. The Governing Body's decision is a meeting record (SOL-GOV-006): it is corrected in that meeting's minutes, not here.
    """

    advisory_views_summary: str = Field(..., min_length=1, max_length=2000)
    reason: str = Field(..., min_length=1, max_length=500, description="Why it is being corrected (required)")


class BudgetReopenWrite(BaseModel):
    remarks: str = Field(..., min_length=1, max_length=1000, description="Why the draft goes back (required)")


class BudgetLineResponse(BaseModel):
    finance_budget_line_pk: UUID
    finance_head_pk: UUID
    head_code: str
    head_name: str
    direction: str                      # INCOME | EXPENSE
    amount: Decimal                     # planned
    actual: Decimal                     # POSTED / SETTLED so far this year
    remaining: Decimal                  # planned - actual (negative = over)
    over_budget: bool                   # an EXPENSE above its line (flag only; spending is never blocked)
    notes: str | None


class BudgetUnbudgetedResponse(BaseModel):
    """Money booked on a head that has no line in the budget (flag only)."""

    finance_head_pk: UUID
    head_code: str
    head_name: str
    direction: str
    actual: Decimal


class BudgetTotals(BaseModel):
    planned_income: Decimal
    planned_expense: Decimal
    actual_income: Decimal
    actual_expense: Decimal
    planned_surplus: Decimal            # planned income - planned expense


class BudgetResponse(BaseModel):
    finance_budget_pk: UUID
    financial_year_pk: UUID
    year_code: str
    organization_pk: UUID
    organization_name: str
    status: str
    notes: str | None
    referred_on: date | None
    referral_correspondence_pk: UUID | None      # the letter filed in the Kendra's register
    referral_reference: str | None               # its number (the Kendra's OUTWARD)
    referral_inward_reference: str | None        # the Advisory Board's own INWARD number for the same letter
    advisory_reference: str | None               # the number of the Advisory Board's reply (its OUTWARD)
    views_correspondence_pk: UUID | None
    views_inward_reference: str | None           # the Kendra's INWARD number for that reply
    advisory_views_date: date | None
    advisory_views_summary: str | None
    # The Governing Body meeting and the decision that passed it (SOL-GOV-006 M-17); resolution_date is that meeting's date.
    resolution_meeting_pk: UUID | None = None
    resolution_meeting_id: str | None = None
    resolution_decision_pk: UUID | None = None
    resolution_decision_id: str | None = None
    resolution_decision_text: str | None = None
    resolution_date: date | None
    next_step: str | None               # what has to happen next, in words
    changes_need_reason: bool           # true once the budget has left DRAFT: a change to a line is still allowed, but is recorded with a reason
    has_steps: bool = True              # the Kendra's budget has the four steps; a Sakha's is a plain plan (no referral, no resolution)
    created_at: datetime
    updated_at: datetime | None


class BudgetDetailResponse(BudgetResponse):
    lines: list[BudgetLineResponse]
    unbudgeted: list[BudgetUnbudgetedResponse]
    totals: BudgetTotals


class BudgetListResponse(BaseModel):
    items: list[BudgetResponse]
    total: int


# ═══════════════════════════════════════════════════════════════════════
# Sinking Fund reimbursement (Bye-Law C(i)(2)(xviii), FIN-BR-026)
# ═══════════════════════════════════════════════════════════════════════

SINKING_REIMBURSEMENT_STATUSES = ("OPEN", "PARTLY_REIMBURSED", "REIMBURSED")


class SinkingReimbursementCreate(BaseModel):
    expenditure_transaction_pk: UUID = Field(..., description="A POSTED / SETTLED EXPENSE from a Sakha's Sinking Fund")
    takeover_reason: str = Field(..., min_length=1, max_length=1000, description="Why the Kendra took over the Sakha's seva / pujas")
    resolution_reference: str | None = Field(None, max_length=100, description="The Governing Body resolution, when there is one")


class SinkingReimbursementPay(BaseModel):
    amount: Amount
    transaction_date: date | None = Field(None, description="Date the Sakha paid; today when left out")
    description: str | None = Field(None, max_length=500)


class SinkingReimbursementEntry(BaseModel):
    financial_transaction_pk: UUID
    transaction_reference: str
    transaction_date: date
    amount: Decimal
    status: str
    description: str | None = None


class SinkingReimbursementResponse(BaseModel):
    finance_sinking_reimbursement_pk: UUID
    reimbursement_reference: str
    expenditure_transaction_pk: UUID
    expenditure_reference: str
    expenditure_date: date
    expenditure_description: str | None = None
    fund_master_pk: UUID
    fund_code: str
    fund_name: str
    sakha_organization_pk: UUID
    sakha_name: str
    takeover_reason: str
    resolution_reference: str | None = None
    amount_due: Decimal
    reimbursed_amount: Decimal                 # POSTED / SETTLED reimbursements, read from the books
    pending_amount: Decimal                    # reimbursements recorded but not yet posted
    outstanding_amount: Decimal                # due - reimbursed
    status: str                                # OPEN / PARTLY_REIMBURSED / REIMBURSED
    created_at: datetime | None = None


class SinkingReimbursementDetail(SinkingReimbursementResponse):
    reimbursements: list[SinkingReimbursementEntry]
    next_step: str | None = None


class SinkingReimbursementListResponse(BaseModel):
    items: list[SinkingReimbursementResponse]
    total: int


class SinkingExpenditureOption(BaseModel):
    """A Sinking Fund expenditure that has not been registered as owed yet."""

    financial_transaction_pk: UUID
    transaction_reference: str
    transaction_date: date
    amount: Decimal
    description: str | None = None
    fund_code: str
    fund_name: str
    sakha_organization_pk: UUID
    sakha_name: str


class SinkingSakhaSummary(BaseModel):
    """One Sakha's Sinking Fund dues, for the Kendra's page."""

    sakha_organization_pk: UUID
    sakha_name: str
    registered_count: int
    owed_amount: Decimal
    reimbursed_amount: Decimal
    outstanding_amount: Decimal
    unregistered_count: int                     # spent from its Sinking Fund, not registered as owed yet
    unregistered_amount: Decimal


class SinkingSummaryResponse(BaseModel):
    items: list[SinkingSakhaSummary]
    total: int


class SinkingExpenditureListResponse(BaseModel):
    items: list[SinkingExpenditureOption]
    total: int


# ═══════════════════════════════════════════════════════════════════════
# Closing the financial year Sakha by Sakha and Kendra (owner request 2026-11-25)
# ═══════════════════════════════════════════════════════════════════════

YEAR_CLOSING_STATUSES = ("OPEN", "CLOSING", "CLOSED")


class YearClosingWrite(BaseModel):
    organization_pk: UUID = Field(..., description="The Sakha or the Kendra whose books are being closed")
    status: str = Field(..., description="CLOSING (no new entries, finish what is in progress) or CLOSED (books shut)")
    remarks: str | None = Field(None, max_length=500)


class YearClosingRow(BaseModel):
    organization_pk: UUID
    organization_name: str
    organization_type_code: str | None = None
    status: str                                 # OPEN / CLOSING / CLOSED
    transaction_count: int = 0
    transfer_count: int = 0
    unfinished_transactions: int = 0
    unfinished_transfers: int = 0
    unfinished_receipts: int = 0                # draft receipts
    unfinished_payments: int = 0                # payments not yet completed or cancelled
    unfinished_online_payments: int = 0         # payable, or paid and not yet booked
    closed_on: date | None = None
    next_status: str | None = None              # the step the caller may take now (CLOSING / CLOSED), None when there is none
    can_act: bool = False                       # the caller is a finance administrator of this Sangha and the year can still close


class YearClosingListResponse(BaseModel):
    financial_year_pk: UUID
    year_code: str
    year_status: str
    items: list[YearClosingRow]
    total: int


class YearClosingResult(YearClosingRow):
    year_closed: bool = False                   # the last Sangha closed, so the year closed by itself



# ═══════════════════════════════════════════════════════════════════════
# Kendra annual audit (Bye-Law Section G, REF-003-G)
# ═══════════════════════════════════════════════════════════════════════

AUDIT_STATUSES = ("APPOINTED", "REPORT_RECEIVED", "PLACED_BEFORE_GB", "APPROVED", "PLACED_BEFORE_GENERAL_BODY")


class AuditCreate(BaseModel):
    """The Governing Body's appointment of the qualified Auditor starts the year's audit (any financial year, whatever its status)."""

    financial_year_pk: UUID
    organization_pk: UUID | None = Field(None, description="The Kendra or the central Mahila Sangha; left out, the one active Kendra is used")
    auditor_name: str = Field(..., min_length=1, max_length=200)
    auditor_firm: str | None = Field(None, max_length=200)
    # The Governing Body meeting (and its decision) that appointed the Auditor - or that meeting recorded now (SOL-GOV-006 M-17 / M-18).
    # The appointment date is the meeting's date.
    meeting: MeetingLink
    notes: str | None = Field(None, max_length=2000)


class AuditReportWrite(BaseModel):
    report_reference: str = Field(..., min_length=1, max_length=100, description="The Audit Report's own reference / number")
    report_date: date
    report_link: str | None = Field(None, max_length=500, description="Optional https link to the report (the app has no file upload)")


class AuditGoverningBodyWrite(BaseModel):
    """Placing the report before the Governing Body (its HELD meeting + decision) files a numbered letter Kendra -> Advisory Board in
    Correspondence, automatically. The date is the meeting's."""

    meeting: MeetingLink


class AuditApprovalWrite(BaseModel):
    """The Kendra: the combined meeting of the Governing Body and the Advisory Board. The Mahila Sangha: its Governing Body."""

    meeting: MeetingLink


class AuditGeneralBodyWrite(BaseModel):
    """The Secretary placed it before the General Body (the Kendra's, or the Mahila Sangha's)."""

    meeting: MeetingLink


class AuditCorrectWrite(BaseModel):
    """A correction to recorded text (the status never moves); a reason is required and is kept, with the old and new text, in the audit trail.
    The meeting steps are meeting records (SOL-GOV-006) and are corrected in their meetings' minutes, not here."""

    auditor_name: str | None = Field(None, min_length=1, max_length=200)
    auditor_firm: str | None = Field(None, max_length=200)
    report_reference: str | None = Field(None, min_length=1, max_length=100)
    report_link: str | None = Field(None, max_length=500)
    reason: str = Field(..., min_length=1, max_length=500, description="Why it is being corrected (required)")


class AuditExemptResponse(BaseModel):
    """Bye-Law clause 17: the Parichalak's personal expenditure is not subject to any audit; shown for information only."""

    count: int
    total: Decimal
    note: str


class AuditResponse(BaseModel):
    finance_year_audit_pk: UUID
    financial_year_pk: UUID
    year_code: str
    year_status: str
    organization_pk: UUID
    organization_name: str
    audit_basis: str = "KENDRA"                      # KENDRA (Bye-Law Section G, five steps) or MAHILA (Mahila Bye-Law clause 9, four steps)
    status: str
    notes: str | None
    auditor_name: str
    auditor_firm: str | None
    appointed_on: date
    # Each meeting step names its HELD meeting + decision (SOL-GOV-006 M-17); the date is that meeting's.
    appointment_meeting_pk: UUID | None = None
    appointment_meeting_id: str | None = None
    appointment_decision_pk: UUID | None = None
    appointment_decision_id: str | None = None
    report_reference: str | None
    report_date: date | None
    report_link: str | None
    gb_placed_on: date | None
    gb_meeting_pk: UUID | None = None
    gb_meeting_id: str | None = None
    gb_decision_pk: UUID | None = None
    gb_decision_id: str | None = None
    advisory_correspondence_pk: UUID | None
    advisory_letter_reference: str | None            # the Kendra's OUTWARD letter to the Advisory Board
    advisory_letter_inward_reference: str | None     # the Advisory Board's own INWARD number for the same letter
    approved_on: date | None
    approval_meeting_pk: UUID | None = None
    approval_meeting_id: str | None = None
    approval_decision_pk: UUID | None = None
    approval_decision_id: str | None = None
    general_body_on: date | None
    general_body_meeting_pk: UUID | None = None
    general_body_meeting_id: str | None = None
    general_body_decision_pk: UUID | None = None
    general_body_decision_id: str | None = None
    next_step: str | None
    step_number: int
    steps_total: int
    created_at: datetime
    updated_at: datetime | None


class AuditDetailResponse(AuditResponse):
    not_subject_to_audit: AuditExemptResponse


class AuditListResponse(BaseModel):
    items: list[AuditResponse]
    total: int
