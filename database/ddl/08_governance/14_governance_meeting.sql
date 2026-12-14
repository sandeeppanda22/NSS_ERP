-- =====================================================
-- NSS ERP
-- Module: Governance (Tier 6) - meetings
-- File: 14_governance_meeting.sql
-- Table: nss.governance_meeting
-- Depth: 5 (depends on organization, event_location, event)
-- Version: 1.0 (2026-12-14)
-- Authority: docs/03_Solution/modules/governance/
--            06_governance_meetings_owner_decisions.md (SOL-GOV-006, FROZEN 14-12-2026):
--            M-1, M-4/M-5 (statuses), M-8 (minutes), M-13 (combined), M-14..M-16 (General Bodies).
-- Owner: NSS_ERP_ADMIN
-- Build order: Phase 11h3, AFTER Programmes & Events (it points at event_location and event)
--       and BEFORE Finance (finance_budget / finance_year_audit point at meetings).
-- Note: A meeting is a Governance record, never an event (SOL-MOD21-006 §19).
--       meeting_id = GM<n> (next_id('GOVERNANCE_MEETING'), unpadded, made by the API;
--       nobody types it).
--       meeting_kind:
--         BODY                 one governance body (its row in governance_meeting_body)
--         COMBINED             the Kendra Governing Body + the Advisory Board (two rows)
--         GENERAL_BODY         the Kendra Sangha's General Body (organization = the Kendra)
--         MAHILA_GENERAL_BODY  the Mahila Sangha's General Body (organization = the central Mahila Sangha)
--       Statuses (M-4): SCHEDULED -> HELD | CANCELLED (reason required); HELD and
--       CANCELLED are final (guard: 20_governance_meeting_guards.sql). A rescheduled
--       meeting stays SCHEDULED with a new date; the change is in the history.
--       Minutes belong to a HELD meeting only (M-5). event_pk links a General Body
--       meeting to that year's UPBS event (M-15; the guard checks the type).
--       minutes_recorded_by_sangha_sevi_pk is an audit-actor column (Phase 13c adds its FK).
-- =====================================================

CREATE TABLE IF NOT EXISTS nss.governance_meeting
(
    -- ── Identity ────────────────────────────────────────

    governance_meeting_pk UUID PRIMARY KEY
        DEFAULT gen_random_uuid(),

    -- GM<n>, permanent.
    meeting_id VARCHAR(20) NOT NULL,

    meeting_kind VARCHAR(25) NOT NULL,

    -- The Kendra (GENERAL_BODY) or the central Mahila Sangha (MAHILA_GENERAL_BODY);
    -- NULL for a body meeting (its bodies are in governance_meeting_body).
    organization_pk UUID NULL,

    -- ── When and where ──────────────────────────────────

    meeting_date DATE NOT NULL,

    start_time TIME NULL,

    end_time TIME NULL,

    -- From the shared venue list, or a free-text place (the President decides the
    -- place, C(i)(1)(e) - it need not be a listed venue). Either may be empty.
    event_location_pk UUID NULL,

    place_text VARCHAR(300) NULL,

    -- That year's UPBS event (GENERAL_BODY only, M-15).
    event_pk UUID NULL,

    agenda TEXT NULL,

    -- ── Status ──────────────────────────────────────────

    status VARCHAR(15) NOT NULL
        DEFAULT 'SCHEDULED',

    held_at TIMESTAMPTZ NULL,

    cancelled_at TIMESTAMPTZ NULL,

    cancellation_reason TEXT NULL,

    -- ── Minutes (M-8, M-9: corrections keep the old text in the history) ──

    minutes_text TEXT NULL,

    minutes_recorded_on DATE NULL,

    minutes_recorded_by_sangha_sevi_pk UUID NULL,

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

    CONSTRAINT uq_governance_meeting_id UNIQUE (meeting_id),

    CONSTRAINT chk_governance_meeting_kind
        CHECK (meeting_kind IN ('BODY', 'COMBINED', 'GENERAL_BODY', 'MAHILA_GENERAL_BODY')),

    -- A General Body meeting names its organization; a body meeting does not.
    CONSTRAINT chk_governance_meeting_organization
        CHECK ((meeting_kind IN ('GENERAL_BODY', 'MAHILA_GENERAL_BODY')) = (organization_pk IS NOT NULL)),

    -- Only the Kendra's General Body is held at the time of UPBS (E[b]).
    CONSTRAINT chk_governance_meeting_event_link
        CHECK (event_pk IS NULL OR meeting_kind = 'GENERAL_BODY'),

    CONSTRAINT chk_governance_meeting_times
        CHECK (start_time IS NULL OR end_time IS NULL OR end_time > start_time),

    CONSTRAINT chk_governance_meeting_status
        CHECK (status IN ('SCHEDULED', 'HELD', 'CANCELLED')),

    CONSTRAINT chk_governance_meeting_held_facts
        CHECK ((status = 'HELD') = (held_at IS NOT NULL)),

    CONSTRAINT chk_governance_meeting_cancel_facts
        CHECK ((status = 'CANCELLED') = (cancelled_at IS NOT NULL
                                         AND cancellation_reason IS NOT NULL
                                         AND btrim(cancellation_reason) <> '')),

    -- Minutes are written after the meeting (M-5), never before or on a cancelled one.
    CONSTRAINT chk_governance_meeting_minutes_when_held
        CHECK (minutes_text IS NULL OR status = 'HELD'),

    CONSTRAINT chk_governance_meeting_minutes_facts
        CHECK ((minutes_text IS NULL) = (minutes_recorded_on IS NULL)),

    CONSTRAINT chk_governance_meeting_minutes_not_blank
        CHECK (minutes_text IS NULL OR btrim(minutes_text) <> ''),

    CONSTRAINT chk_governance_meeting_minutes_date
        CHECK (minutes_recorded_on IS NULL OR minutes_recorded_on >= meeting_date),

    CONSTRAINT fk_governance_meeting_organization
        FOREIGN KEY (organization_pk)
        REFERENCES nss.organization (organization_pk) ON DELETE RESTRICT,

    CONSTRAINT fk_governance_meeting_venue
        FOREIGN KEY (event_location_pk)
        REFERENCES nss.event_location (event_location_pk) ON DELETE RESTRICT,

    CONSTRAINT fk_governance_meeting_event
        FOREIGN KEY (event_pk)
        REFERENCES nss.event (event_pk) ON DELETE RESTRICT,

    CONSTRAINT chk_governance_meeting_soft_delete
        CHECK (
            (is_active = TRUE AND deleted_at IS NULL)
            OR
            (is_active = FALSE AND deleted_at IS NOT NULL)
        )
);

-- ── Indexes ─────────────────────────────────────────────

CREATE INDEX IF NOT EXISTS idx_governance_meeting_date
    ON nss.governance_meeting (meeting_date DESC) WHERE is_active = TRUE;

CREATE INDEX IF NOT EXISTS idx_governance_meeting_general_body
    ON nss.governance_meeting (organization_pk, meeting_date)
    WHERE organization_pk IS NOT NULL AND is_active = TRUE;

CREATE INDEX IF NOT EXISTS idx_governance_meeting_event
    ON nss.governance_meeting (event_pk) WHERE event_pk IS NOT NULL;
