-- =====================================================
-- NSS ERP
-- Module: Programmes & Events (Module #21, Tier 8)
-- File: 09_event_notice_seen.sql
-- Table: nss.event_notice_seen
-- Depth: 2 (depends on sangha_sevi)
-- Version: 1.0 (2026-12-12)
-- Authority: SOL-MOD21-006 §9 + answer A (FROZEN 12-12-2026); BR-045/046.
-- Owner: NSS_ERP_ADMIN
-- Note: In-app notices only (no email / SMS / push). The notices themselves
--       are READ from event_history and event_registration - nothing is copied
--       per member, so publishing an event writes no row per member. This table
--       keeps one row per member: the time up to which they have seen their
--       notices. Opening the Events tab moves it forward, which clears the
--       badge. No soft delete: a row is only ever moved forward.
-- =====================================================

CREATE TABLE IF NOT EXISTS nss.event_notice_seen
(
    event_notice_seen_pk UUID PRIMARY KEY
        DEFAULT gen_random_uuid(),

    sangha_sevi_pk UUID NOT NULL,

    seen_up_to TIMESTAMPTZ NOT NULL,

    -- ── Audit ───────────────────────────────────────────

    is_active BOOLEAN NOT NULL
        DEFAULT TRUE,

    created_at TIMESTAMPTZ NOT NULL
        DEFAULT CURRENT_TIMESTAMP,

    created_by_sangha_sevi_pk UUID NULL,

    updated_at TIMESTAMPTZ NULL,

    updated_by_sangha_sevi_pk UUID NULL,

    -- ── Constraints ─────────────────────────────────────

    CONSTRAINT uq_event_notice_seen_member UNIQUE (sangha_sevi_pk),

    CONSTRAINT fk_event_notice_seen_member
        FOREIGN KEY (sangha_sevi_pk)
        REFERENCES nss.sangha_sevi (sangha_sevi_pk) ON DELETE RESTRICT
);
