-- =====================================================
-- NSS ERP
-- Module: Programmes & Events (Module #21, Tier 8)
-- File: 02_event_location.sql
-- Table: nss.event_location
-- Depth: 1 (depends on district)
-- Version: 1.0 (2026-12-12)
-- Authority: SOL-MOD21-006 decision #7 (FROZEN 12-12-2026); BR-006/007/010.
-- Owner: NSS_ERP_ADMIN
-- Note: The reusable venue list. A venue is a physical place, never an
--       organization (BR-006, "Organization ≠ Event Location"). It belongs to
--       no organization: anyone with EVENT_MANAGE may add one. Business id
--       location_id = VEN<n> (next_id('EVENT_LOCATION'), unpadded).
-- =====================================================

CREATE TABLE IF NOT EXISTS nss.event_location
(
    -- ── Identity ────────────────────────────────────────

    event_location_pk UUID PRIMARY KEY
        DEFAULT gen_random_uuid(),

    location_id VARCHAR(20) NOT NULL,

    location_name VARCHAR(200) NOT NULL,

    -- ── Where ───────────────────────────────────────────

    address_text TEXT NULL,

    district_pk UUID NULL,

    pin_code VARCHAR(6) NULL,

    -- Optional map link (https only).
    map_link VARCHAR(500) NULL,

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

    CONSTRAINT uq_event_location_id UNIQUE (location_id),

    CONSTRAINT chk_event_location_name_not_blank
        CHECK (btrim(location_name) <> ''),

    CONSTRAINT chk_event_location_pin_code
        CHECK (pin_code IS NULL OR pin_code ~ '^[1-9][0-9]{5}$'),

    CONSTRAINT chk_event_location_map_link
        CHECK (map_link IS NULL OR map_link ~ '^https://'),

    CONSTRAINT fk_event_location_district
        FOREIGN KEY (district_pk)
        REFERENCES nss.district (district_pk) ON DELETE RESTRICT,

    CONSTRAINT chk_event_location_soft_delete
        CHECK (
            (is_active = TRUE AND deleted_at IS NULL)
            OR
            (is_active = FALSE AND deleted_at IS NOT NULL)
        )
);

-- ── Indexes ─────────────────────────────────────────────

CREATE INDEX IF NOT EXISTS idx_event_location_district
    ON nss.event_location (district_pk) WHERE district_pk IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_event_location_name_trgm
    ON nss.event_location USING gin (location_name gin_trgm_ops);
