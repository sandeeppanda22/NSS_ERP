-- =====================================================
-- NSS ERP
-- Module: Programmes & Events (Module #21, Tier 8)
-- File: 01_programme_type.sql
-- Table: nss.programme_type
-- Depth: 1 (depends on festival_master)
-- Version: 1.0 (2026-12-12)
-- Authority: docs/03_Solution/modules/programmes_events/
--            06_programmes_events_owner_decisions.md (SOL-MOD21-006 §4,
--            FROZEN 12-12-2026); BR-001..BR-003, BR-094/095.
-- Owner: NSS_ERP_ADMIN
-- Note: A reusable programme definition (e.g. UPBS, RASOUTSABA). Each
--       occurrence is an nss.event. allowed_organizer_type_codes holds
--       ORGANIZATION_TYPE master_data codes - the LEVELS that may organize the
--       type, configurable by the programme-type administrators (owner
--       13-12-2026, SOL-MOD21-006 §18: none fixed now; the seed opens every type
--       to the Kendra, Sakha Sangha / Asana, Anchalika / Zilla Sangha, Patha
--       Chakra and the central Mahila Sangha; ADVISORY_BOARD only for the
--       ADVISORY_BOARD_MEETING type, never a choice for anything else). The codes
--       are checked against master_data by the API, the same way org-type rules
--       are enforced elsewhere. is_system marks a type whose code and organizers are fixed
--       (ADVISORY_BOARD_MEETING). A type with events is never deleted, only
--       switched INACTIVE (BR-094/095).
-- =====================================================

CREATE TABLE IF NOT EXISTS nss.programme_type
(
    -- ── Identity ────────────────────────────────────────

    programme_type_pk UUID PRIMARY KEY
        DEFAULT gen_random_uuid(),

    -- Fixed once created (BR-091).
    programme_type_code VARCHAR(50) NOT NULL,

    programme_type_name VARCHAR(150) NOT NULL,

    description TEXT NULL,

    -- ── Configuration ───────────────────────────────────

    -- ORGANIZATION_TYPE codes allowed to organize an event of this type.
    allowed_organizer_type_codes VARCHAR(50)[] NOT NULL,

    -- Held every year (BR-049). Informational: next year's event is made by
    -- copying (SOL-MOD21-006 §5.6), never generated.
    is_annual BOOLEAN NOT NULL
        DEFAULT FALSE,

    -- Optional festival whose date a new event of this type suggests (§10).
    default_festival_master_pk UUID NULL,

    -- Code and organizer types are fixed (ADVISORY_BOARD_MEETING).
    is_system BOOLEAN NOT NULL
        DEFAULT FALSE,

    status VARCHAR(20) NOT NULL
        DEFAULT 'ACTIVE',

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

    CONSTRAINT uq_programme_type_code UNIQUE (programme_type_code),

    CONSTRAINT chk_programme_type_code_format
        CHECK (programme_type_code ~ '^[A-Z][A-Z0-9_]{1,49}$'),

    CONSTRAINT chk_programme_type_name_not_blank
        CHECK (btrim(programme_type_name) <> ''),

    CONSTRAINT chk_programme_type_organizers
        CHECK (cardinality(allowed_organizer_type_codes) >= 1),

    -- The Advisory Board organizes its own meetings and nothing else (decision #12).
    CONSTRAINT chk_programme_type_advisory_board_only_for_meetings
        CHECK (
            (programme_type_code = 'ADVISORY_BOARD_MEETING'
                AND allowed_organizer_type_codes = ARRAY['ADVISORY_BOARD']::VARCHAR(50)[])
            OR
            (programme_type_code <> 'ADVISORY_BOARD_MEETING'
                AND NOT ('ADVISORY_BOARD' = ANY (allowed_organizer_type_codes)))
        ),

    CONSTRAINT chk_programme_type_status
        CHECK (status IN ('ACTIVE', 'INACTIVE')),

    CONSTRAINT fk_programme_type_default_festival
        FOREIGN KEY (default_festival_master_pk)
        REFERENCES nss.festival_master (festival_master_pk) ON DELETE RESTRICT,

    CONSTRAINT chk_programme_type_soft_delete
        CHECK (
            (is_active = TRUE AND deleted_at IS NULL)
            OR
            (is_active = FALSE AND deleted_at IS NOT NULL)
        )
);

-- ── Indexes ─────────────────────────────────────────────

CREATE INDEX IF NOT EXISTS idx_programme_type_status
    ON nss.programme_type (status) WHERE is_active = TRUE;
