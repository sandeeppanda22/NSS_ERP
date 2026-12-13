-- =====================================================
-- NSS ERP
-- Module: Programmes & Events (Module #21, Tier 8)
-- File: 10_advisory_board_meeting.sql
-- Table: nss.advisory_board_meeting
-- Depth: 3 (depends on event)
-- Version: 1.0 (2026-12-12)
-- Authority: SOL-MOD21-006 §11, decision #12 + answer D (FROZEN 12-12-2026);
--            extension pattern of SOL-EVT-007 Gates B-D (BR-019, BR-056).
-- Owner: NSS_ERP_ADMIN
-- Note: A P&E-owned extension of an event of programme type
--       ADVISORY_BOARD_MEETING (organizer = the Advisory Board organization):
--       one row per meeting, holding its minutes. The meeting's date, venue and
--       attendance are the event's own. The programme type is checked by
--       trg_advisory_board_meeting_guard (13_programmes_events_guards.sql).
--       Visibility (§11): the Advisory Board admins, the NSS ERP Administrator
--       and, for their own decisions only, each decision's assignee - NOT the
--       Kendra Governing Body by its seats. Enforced in the API.
-- =====================================================

CREATE TABLE IF NOT EXISTS nss.advisory_board_meeting
(
    advisory_board_meeting_pk UUID PRIMARY KEY
        DEFAULT gen_random_uuid(),

    -- One extension row per meeting event.
    event_pk UUID NOT NULL,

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

    CONSTRAINT uq_advisory_board_meeting_event UNIQUE (event_pk),

    -- Minutes and the date they were recorded go together.
    CONSTRAINT chk_advisory_board_meeting_minutes
        CHECK (
            (minutes_text IS NULL AND minutes_recorded_on IS NULL)
            OR
            (minutes_text IS NOT NULL AND btrim(minutes_text) <> ''
             AND minutes_recorded_on IS NOT NULL)
        ),

    CONSTRAINT fk_advisory_board_meeting_event
        FOREIGN KEY (event_pk)
        REFERENCES nss.event (event_pk) ON DELETE RESTRICT,

    CONSTRAINT chk_advisory_board_meeting_soft_delete
        CHECK (
            (is_active = TRUE AND deleted_at IS NULL)
            OR
            (is_active = FALSE AND deleted_at IS NOT NULL)
        )
);
