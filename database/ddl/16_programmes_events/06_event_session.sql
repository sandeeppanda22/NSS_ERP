-- =====================================================
-- NSS ERP
-- Module: Programmes & Events (Module #21, Tier 8)
-- File: 06_event_session.sql
-- Table: nss.event_session
-- Depth: 4 (depends on event, event_day, event_location)
-- Version: 1.0 (2026-12-12)
-- Authority: P&E-ARCH-002 (sessions optional, organizer-defined; SOL-EVT-007
--            Gate E); SOL-MOD21-006 §5.5 (FROZEN 12-12-2026); BR-017, BR-110,
--            BR-111.
-- Owner: NSS_ERP_ADMIN
-- Note: Optional parts of an event (e.g. "Morning Satsang"). A session never
--       becomes an event of its own (BR-111). event_day_pk NULL = the session
--       is not tied to one day. The day must belong to the same event
--       (trg_event_session_day_guard, 13_programmes_events_guards.sql).
-- =====================================================

CREATE TABLE IF NOT EXISTS nss.event_session
(
    event_session_pk UUID PRIMARY KEY
        DEFAULT gen_random_uuid(),

    event_pk UUID NOT NULL,

    event_day_pk UUID NULL,

    session_name VARCHAR(200) NOT NULL,

    description TEXT NULL,

    start_time TIME NULL,

    end_time TIME NULL,

    -- NULL = the day's (else the event's) venue.
    event_location_pk UUID NULL,

    display_order INTEGER NOT NULL
        DEFAULT 0,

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

    CONSTRAINT chk_event_session_name_not_blank
        CHECK (btrim(session_name) <> ''),

    CONSTRAINT chk_event_session_times
        CHECK (start_time IS NULL OR end_time IS NULL OR end_time > start_time),

    CONSTRAINT fk_event_session_event
        FOREIGN KEY (event_pk)
        REFERENCES nss.event (event_pk) ON DELETE RESTRICT,

    CONSTRAINT fk_event_session_day
        FOREIGN KEY (event_day_pk)
        REFERENCES nss.event_day (event_day_pk) ON DELETE RESTRICT,

    CONSTRAINT fk_event_session_location
        FOREIGN KEY (event_location_pk)
        REFERENCES nss.event_location (event_location_pk) ON DELETE RESTRICT,

    CONSTRAINT chk_event_session_soft_delete
        CHECK (
            (is_active = TRUE AND deleted_at IS NULL)
            OR
            (is_active = FALSE AND deleted_at IS NOT NULL)
        )
);

-- ── Indexes ─────────────────────────────────────────────

CREATE INDEX IF NOT EXISTS idx_event_session_event
    ON nss.event_session (event_pk) WHERE is_active = TRUE;

CREATE INDEX IF NOT EXISTS idx_event_session_day
    ON nss.event_session (event_day_pk) WHERE event_day_pk IS NOT NULL;
