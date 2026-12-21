-- =====================================================
-- NSS ERP
-- Module: Notice board (owner request 2026-12-21)
-- File: 05_notice_seen.sql
-- Table: nss.notice_seen
-- Depth: 3 (depends on notice, sangha_sevi)
-- Version: 1.0 (2026-12-21)
--
-- Design decisions (owner 2026-12-21: a new notice raises the bell count, like Events notifications):
--   - One row = this member has seen this notice (they opened the list or the notice). The unseen count is the notices a
--     member may see MINUS the ones here; nothing is stored for a notice nobody has opened.
--   - Kept (never deleted) and audited like every table; it is small (one row per member per notice) and is NOT on the
--     live feed (what a member has read is theirs alone).
-- =====================================================

CREATE TABLE IF NOT EXISTS nss.notice_seen
(
    notice_seen_pk UUID PRIMARY KEY
        DEFAULT gen_random_uuid(),

    notice_pk UUID NOT NULL,

    sangha_sevi_pk UUID NOT NULL,

    seen_at TIMESTAMPTZ NOT NULL
        DEFAULT CURRENT_TIMESTAMP,

    -- ── Audit ───────────────────────────────────────────

    created_at TIMESTAMPTZ NOT NULL
        DEFAULT CURRENT_TIMESTAMP,

    created_by_sangha_sevi_pk UUID NULL,

    CONSTRAINT fk_notice_seen_notice
        FOREIGN KEY (notice_pk)
        REFERENCES nss.notice (notice_pk),

    CONSTRAINT fk_notice_seen_sangha_sevi
        FOREIGN KEY (sangha_sevi_pk)
        REFERENCES nss.sangha_sevi (sangha_sevi_pk),

    -- Seen once: the second time changes nothing (ON CONFLICT DO NOTHING in the API).
    CONSTRAINT uq_notice_seen
        UNIQUE (notice_pk, sangha_sevi_pk)
);

CREATE INDEX IF NOT EXISTS idx_notice_seen_member
    ON nss.notice_seen (sangha_sevi_pk);
