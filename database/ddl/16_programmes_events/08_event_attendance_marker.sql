-- =====================================================
-- NSS ERP
-- Module: Programmes & Events (Module #21, Tier 8)
-- File: 08_event_attendance_marker.sql
-- Table: nss.event_attendance_marker
-- Depth: 3 (depends on event, sangha_sevi)
-- Version: 1.0 (2026-12-12)
-- Authority: SOL-MOD21-006 §7 + answer C (FROZEN 12-12-2026).
-- Owner: NSS_ERP_ADMIN
-- Note: The members the organizer's admin names to mark attendance at ONE
--       event. Any active Sangha Sevi from any Sakha. Being named is the
--       authority (like a seat) and needs no permission - the marker only has
--       to be logged in. The Sakha-level NSS_ERP_ATTENDANCE_MARKER role is for
--       the weekly Sangha Puja and does not by itself mark events. Removing a
--       marker is a soft delete.
-- =====================================================

CREATE TABLE IF NOT EXISTS nss.event_attendance_marker
(
    event_attendance_marker_pk UUID PRIMARY KEY
        DEFAULT gen_random_uuid(),

    event_pk UUID NOT NULL,

    sangha_sevi_pk UUID NOT NULL,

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

    CONSTRAINT fk_event_attendance_marker_event
        FOREIGN KEY (event_pk)
        REFERENCES nss.event (event_pk) ON DELETE RESTRICT,

    CONSTRAINT fk_event_attendance_marker_member
        FOREIGN KEY (sangha_sevi_pk)
        REFERENCES nss.sangha_sevi (sangha_sevi_pk) ON DELETE RESTRICT,

    CONSTRAINT chk_event_attendance_marker_soft_delete
        CHECK (
            (is_active = TRUE AND deleted_at IS NULL)
            OR
            (is_active = FALSE AND deleted_at IS NOT NULL)
        )
);

-- ── Indexes ─────────────────────────────────────────────

CREATE UNIQUE INDEX IF NOT EXISTS uq_event_attendance_marker_active
    ON nss.event_attendance_marker (event_pk, sangha_sevi_pk)
    WHERE is_active = TRUE;

-- "Events I mark" for the member.
CREATE INDEX IF NOT EXISTS idx_event_attendance_marker_member
    ON nss.event_attendance_marker (sangha_sevi_pk) WHERE is_active = TRUE;
