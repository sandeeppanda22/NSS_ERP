-- =====================================================
-- NSS ERP
-- Module: Programmes & Events (Module #21, Tier 8)
-- File: 05_event_day.sql
-- Table: nss.event_day
-- Depth: 3 (depends on event, event_location)
-- Version: 1.0 (2026-12-12)
-- Authority: SOL-MOD21-006 §5.5 (FROZEN 12-12-2026); BR-113 multi-day events.
-- Owner: NSS_ERP_ADMIN
-- Note: One row per date from the event's start to its end, created by the
--       server whenever the dates are set or changed (a one-day event has one
--       day). A day may name its own venue; NULL = the event's venue. On a
--       reschedule the days are rebuilt: a date no longer covered is soft
--       deleted, and a day that already holds attendance can never be dropped
--       (the API refuses the reschedule and names the day). Event attendance
--       (Attendance-owned nss.event_attendance) is recorded per day or for the
--       whole event.
-- =====================================================

CREATE TABLE IF NOT EXISTS nss.event_day
(
    event_day_pk UUID PRIMARY KEY
        DEFAULT gen_random_uuid(),

    event_pk UUID NOT NULL,

    day_date DATE NOT NULL,

    -- 1 = the first day.
    day_number SMALLINT NOT NULL,

    -- NULL = the event's own venue.
    event_location_pk UUID NULL,

    notes TEXT NULL,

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

    CONSTRAINT chk_event_day_number
        CHECK (day_number BETWEEN 1 AND 60),

    CONSTRAINT fk_event_day_event
        FOREIGN KEY (event_pk)
        REFERENCES nss.event (event_pk) ON DELETE RESTRICT,

    CONSTRAINT fk_event_day_location
        FOREIGN KEY (event_location_pk)
        REFERENCES nss.event_location (event_location_pk) ON DELETE RESTRICT,

    CONSTRAINT chk_event_day_soft_delete
        CHECK (
            (is_active = TRUE AND deleted_at IS NULL)
            OR
            (is_active = FALSE AND deleted_at IS NOT NULL)
        )
);

-- ── Indexes ─────────────────────────────────────────────

-- One live day per date per event.
CREATE UNIQUE INDEX IF NOT EXISTS uq_event_day_active_date
    ON nss.event_day (event_pk, day_date)
    WHERE is_active = TRUE;

CREATE INDEX IF NOT EXISTS idx_event_day_date
    ON nss.event_day (day_date) WHERE is_active = TRUE;
