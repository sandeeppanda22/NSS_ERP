-- =====================================================
-- NSS ERP
-- Module: Programmes & Events (Module #21, Tier 8)
-- File: 04_event_participant_type.sql
-- Table: nss.event_participant_type
-- Depth: 3 (depends on event, master_data)
-- Version: 1.0 (2026-12-12)
-- Authority: SOL-MOD21-006 §6 + answer B (FROZEN 12-12-2026).
-- Owner: NSS_ERP_ADMIN
-- Note: The participant types an event takes, chosen by the organizer when
--       creating it. Values are master_data, category EVENT_PARTICIPANT_TYPE
--       (PARTICIPANT, DELEGATE, GUEST, VOLUNTEER; admin-extendable). A member
--       registers as one of these. Removing a type is a soft delete.
-- =====================================================

CREATE TABLE IF NOT EXISTS nss.event_participant_type
(
    event_participant_type_pk UUID PRIMARY KEY
        DEFAULT gen_random_uuid(),

    event_pk UUID NOT NULL,

    participant_type_master_data_pk UUID NOT NULL,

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

    CONSTRAINT fk_event_participant_type_event
        FOREIGN KEY (event_pk)
        REFERENCES nss.event (event_pk) ON DELETE RESTRICT,

    CONSTRAINT fk_event_participant_type_value
        FOREIGN KEY (participant_type_master_data_pk)
        REFERENCES nss.master_data (master_data_pk) ON DELETE RESTRICT,

    CONSTRAINT chk_event_participant_type_soft_delete
        CHECK (
            (is_active = TRUE AND deleted_at IS NULL)
            OR
            (is_active = FALSE AND deleted_at IS NOT NULL)
        )
);

-- ── Indexes ─────────────────────────────────────────────

-- One live row per type per event.
CREATE UNIQUE INDEX IF NOT EXISTS uq_event_participant_type_active
    ON nss.event_participant_type (event_pk, participant_type_master_data_pk)
    WHERE is_active = TRUE;
