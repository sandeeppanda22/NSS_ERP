-- =====================================================
-- NSS ERP
-- Module: Governance (Tier 6) - meetings
-- File: 19_governance_meeting_notice_seen.sql
-- Table: nss.governance_meeting_notice_seen
-- Depth: 3 (depends on sangha_sevi)
-- Version: 1.0 (2026-12-14)
-- Authority: SOL-GOV-006 (FROZEN 14-12-2026) §10 (in-app notices only).
-- Owner: NSS_ERP_ADMIN
-- Note: How far a member has read their meeting notices (one row per member,
--       the same shape as nss.event_notice_seen): notices newer than
--       seen_up_to are "new" and counted on the sidebar.
-- =====================================================

CREATE TABLE IF NOT EXISTS nss.governance_meeting_notice_seen
(
    governance_meeting_notice_seen_pk UUID PRIMARY KEY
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

    CONSTRAINT uq_governance_meeting_notice_seen_member UNIQUE (sangha_sevi_pk),

    CONSTRAINT fk_governance_meeting_notice_seen_member
        FOREIGN KEY (sangha_sevi_pk)
        REFERENCES nss.sangha_sevi (sangha_sevi_pk) ON DELETE RESTRICT
);
