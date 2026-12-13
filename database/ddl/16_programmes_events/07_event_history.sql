-- =====================================================
-- NSS ERP
-- Module: Programmes & Events (Module #21, Tier 8)
-- File: 07_event_history.sql
-- Table: nss.event_history
-- Depth: 3 (depends on event)
-- Version: 1.0 (2026-12-12)
-- Authority: SOL-MOD21-006 §5.7 and §9 (FROZEN 12-12-2026); BR-040/042,
--            BR-080, BR-082/083.
-- Owner: NSS_ERP_ADMIN
-- Note: The readable record of what happened to an event, with the reason.
--       APPEND-ONLY: no update, no delete (trg_event_history_append_only,
--       13_programmes_events_guards.sql). The database audit trigger still
--       logs every table as usual; this table adds the plain story and the
--       reason. It is ALSO the source of the members' in-app notices (§9):
--       PUBLISHED, RESCHEDULED and CANCELLED rows are notices for everyone.
--       created_by_sangha_sevi_pk is the actor (NULL for a system action such
--       as STARTED, the automatic move to ACTIVE).
--       Registration changes are notices for the member concerned only; they
--       are read from event_registration, not written here.
-- =====================================================

CREATE TABLE IF NOT EXISTS nss.event_history
(
    event_history_pk UUID PRIMARY KEY
        DEFAULT gen_random_uuid(),

    event_pk UUID NOT NULL,

    action VARCHAR(20) NOT NULL,

    from_status VARCHAR(20) NULL,

    to_status VARCHAR(20) NULL,

    -- What changed: e.g. {"start_date": ..., "end_date": ...} before / after.
    old_values JSONB NULL,

    new_values JSONB NULL,

    reason TEXT NULL,

    -- ── Audit (append-only: created only) ───────────────

    is_active BOOLEAN NOT NULL
        DEFAULT TRUE,

    created_at TIMESTAMPTZ NOT NULL
        DEFAULT CURRENT_TIMESTAMP,

    created_by_sangha_sevi_pk UUID NULL,

    -- ── Constraints ─────────────────────────────────────

    CONSTRAINT chk_event_history_action
        CHECK (action IN ('CREATED', 'PUBLISHED', 'STARTED', 'RESCHEDULED',
                          'CANCELLED', 'COMPLETED', 'CORRECTED', 'COPIED')),

    CONSTRAINT chk_event_history_statuses
        CHECK (
            (from_status IS NULL OR from_status IN ('DRAFT', 'PUBLISHED', 'ACTIVE', 'COMPLETED', 'CANCELLED'))
            AND
            (to_status IS NULL OR to_status IN ('DRAFT', 'PUBLISHED', 'ACTIVE', 'COMPLETED', 'CANCELLED'))
        ),

    -- A reschedule, a cancellation and a correction always carry their reason.
    CONSTRAINT chk_event_history_reason
        CHECK (action NOT IN ('RESCHEDULED', 'CANCELLED', 'CORRECTED')
               OR (reason IS NOT NULL AND btrim(reason) <> '')),

    CONSTRAINT fk_event_history_event
        FOREIGN KEY (event_pk)
        REFERENCES nss.event (event_pk) ON DELETE RESTRICT
);

-- ── Indexes ─────────────────────────────────────────────

CREATE INDEX IF NOT EXISTS idx_event_history_event
    ON nss.event_history (event_pk, created_at);

-- The notices query: recent PUBLISHED / RESCHEDULED / CANCELLED rows.
CREATE INDEX IF NOT EXISTS idx_event_history_notices
    ON nss.event_history (created_at)
    WHERE action IN ('PUBLISHED', 'RESCHEDULED', 'CANCELLED');
