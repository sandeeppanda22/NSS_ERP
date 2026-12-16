-- =====================================================
-- NSS ERP
-- Module: Programmes & Events (Module #21, Tier 8)
-- File: 03_event.sql
-- Table: nss.event
-- Depth: 2 (depends on programme_type, organization, event_location,
--           festival_calendar_date)
-- Version: 1.1 (2026-12-16) - planned income / spending (SOL-MOD21-006 §20.5.5)
-- Authority: SOL-MOD21-006 §5 (FROZEN 12-12-2026); P&E-ARCH-001/002
--            (SOL-EVT-007); BR-002, BR-005, BR-081, BR-112/113.
-- Owner: NSS_ERP_ADMIN
-- Note: One occurrence of a programme (e.g. "UPBS 2027"). event_id = EVT<n>
--       (next_id('EVENT'), unpadded, decision #8).
--       Statuses (§5.1): DRAFT -> PUBLISHED -> ACTIVE -> COMPLETED, plus
--       CANCELLED. ACTIVE begins by itself on start_date: the server moves due
--       events whenever events are read or written (no scheduler). Rescheduling
--       is an ACTION recorded in event_history, not a status (§5.2), and may
--       move an ACTIVE event back to PUBLISHED. COMPLETED / CANCELLED are final
--       (no reopening, decision #4); the allowed moves are backstopped by
--       trg_event_guard (13_programmes_events_guards.sql).
--       The organizer-type rule (the programme type's allowed organizer levels,
--       configurable, SOL-MOD21-006 §18; the central Mahila Sangha only) is enforced in the API, which also defaults
--       the organizer to the creating admin's own organization.
--       Money is never stored here (P&E-ARCH-001): a paid registration is paid
--       through the event's Finance collection (financial_scope.event_pk).
--       v1.1 (§20.5): the event's money is its year SUB-SCOPE in Finance (a scope
--       with a financial year whose parent is the Sangha's global scope for the
--       programme, e.g. Ekamra -> Rasa -> Rasa 2026). The link is
--       financial_scope.event_pk (Finance builds after this table, so the event
--       cannot point at the scope). The two planned amounts below are PLANS
--       only; money in and spent are read from Finance, never stored here.
--       An event lasts at most 60 days, so its days (event_day) stay a short list.
-- =====================================================

CREATE TABLE IF NOT EXISTS nss.event
(
    -- ── Identity ────────────────────────────────────────

    event_pk UUID PRIMARY KEY
        DEFAULT gen_random_uuid(),

    event_id VARCHAR(20) NOT NULL,

    programme_type_pk UUID NOT NULL,

    event_name VARCHAR(200) NOT NULL,

    description TEXT NULL,

    -- ── Organizer / Where / When ────────────────────────

    -- Always an organization (BR-005), never a venue.
    organizer_organization_pk UUID NOT NULL,

    -- Required before publishing.
    event_location_pk UUID NULL,

    start_date DATE NOT NULL,

    end_date DATE NOT NULL,

    -- Optional festival date the event is linked to (§10).
    festival_calendar_date_pk UUID NULL,

    -- ── Registration (P&E-ARCH-001, §6) ─────────────────

    registration_open BOOLEAN NOT NULL
        DEFAULT FALSE,

    registration_closes_on DATE NULL,

    -- Paid registration: confirmed when Finance books the member's payment.
    registration_needs_payment BOOLEAN NOT NULL
        DEFAULT FALSE,

    -- ── Plan (§20.5.5): two totals, shown beside the actual money from Finance ──

    planned_income NUMERIC(14,2) NULL,

    planned_spending NUMERIC(14,2) NULL,

    -- ── Lifecycle ───────────────────────────────────────

    status VARCHAR(20) NOT NULL
        DEFAULT 'DRAFT',

    published_at TIMESTAMPTZ NULL,

    published_by_sangha_sevi_pk UUID NULL,

    completed_at TIMESTAMPTZ NULL,

    completed_by_sangha_sevi_pk UUID NULL,

    cancelled_at TIMESTAMPTZ NULL,

    cancelled_by_sangha_sevi_pk UUID NULL,

    cancellation_reason TEXT NULL,

    -- "Copy this event" (§5.6): the event this one was copied from.
    copied_from_event_pk UUID NULL,

    -- ── Lifecycle / Audit ───────────────────────────────

    is_active BOOLEAN NOT NULL
        DEFAULT TRUE,

    created_at TIMESTAMPTZ NOT NULL
        DEFAULT CURRENT_TIMESTAMP,

    created_by_sangha_sevi_pk UUID NULL,

    updated_at TIMESTAMPTZ NULL,

    updated_by_sangha_sevi_pk UUID NULL,

    deleted_at TIMESTAMPTZ NULL,

    deleted_by_sangha_sevi_pk UUID NULL,

    -- ── Constraints ─────────────────────────────────────

    CONSTRAINT uq_event_id UNIQUE (event_id),

    CONSTRAINT chk_event_name_not_blank
        CHECK (btrim(event_name) <> ''),

    CONSTRAINT chk_event_dates
        CHECK (end_date >= start_date),

    CONSTRAINT chk_event_length
        CHECK (end_date - start_date <= 59),

    CONSTRAINT chk_event_registration_closes
        CHECK (registration_closes_on IS NULL OR registration_closes_on <= end_date),

    CONSTRAINT chk_event_planned_amounts
        CHECK ((planned_income IS NULL OR planned_income >= 0)
               AND (planned_spending IS NULL OR planned_spending >= 0)),

    CONSTRAINT chk_event_status
        CHECK (status IN ('DRAFT', 'PUBLISHED', 'ACTIVE', 'COMPLETED', 'CANCELLED')),

    -- A published event has a venue (§5.1). A DRAFT may be cancelled without one.
    CONSTRAINT chk_event_venue_when_published
        CHECK (status IN ('DRAFT', 'CANCELLED') OR event_location_pk IS NOT NULL),

    CONSTRAINT chk_event_published_facts
        CHECK (status IN ('DRAFT', 'CANCELLED') OR published_at IS NOT NULL),

    CONSTRAINT chk_event_completed_facts
        CHECK ((status = 'COMPLETED') = (completed_at IS NOT NULL)),

    -- Cancelled <=> when and why are recorded (reason required, §5.1).
    CONSTRAINT chk_event_cancelled_facts
        CHECK (
            (status = 'CANCELLED')
            = (cancelled_at IS NOT NULL AND cancellation_reason IS NOT NULL
               AND btrim(cancellation_reason) <> '')
        ),

    CONSTRAINT chk_event_not_copied_from_self
        CHECK (copied_from_event_pk IS NULL OR copied_from_event_pk <> event_pk),

    CONSTRAINT fk_event_programme_type
        FOREIGN KEY (programme_type_pk)
        REFERENCES nss.programme_type (programme_type_pk) ON DELETE RESTRICT,

    CONSTRAINT fk_event_organizer
        FOREIGN KEY (organizer_organization_pk)
        REFERENCES nss.organization (organization_pk) ON DELETE RESTRICT,

    CONSTRAINT fk_event_location
        FOREIGN KEY (event_location_pk)
        REFERENCES nss.event_location (event_location_pk) ON DELETE RESTRICT,

    CONSTRAINT fk_event_festival_date
        FOREIGN KEY (festival_calendar_date_pk)
        REFERENCES nss.festival_calendar_date (festival_calendar_date_pk) ON DELETE RESTRICT,

    CONSTRAINT fk_event_copied_from
        FOREIGN KEY (copied_from_event_pk)
        REFERENCES nss.event (event_pk) ON DELETE RESTRICT,

    CONSTRAINT chk_event_soft_delete
        CHECK (
            (is_active = TRUE AND deleted_at IS NULL)
            OR
            (is_active = FALSE AND deleted_at IS NOT NULL)
        )
);

-- ── Indexes ─────────────────────────────────────────────

CREATE INDEX IF NOT EXISTS idx_event_organizer
    ON nss.event (organizer_organization_pk);

CREATE INDEX IF NOT EXISTS idx_event_programme_type
    ON nss.event (programme_type_pk);

CREATE INDEX IF NOT EXISTS idx_event_status_start
    ON nss.event (status, start_date) WHERE is_active = TRUE;

CREATE INDEX IF NOT EXISTS idx_event_location
    ON nss.event (event_location_pk) WHERE event_location_pk IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_event_festival_date
    ON nss.event (festival_calendar_date_pk) WHERE festival_calendar_date_pk IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_event_copied_from
    ON nss.event (copied_from_event_pk) WHERE copied_from_event_pk IS NOT NULL;
