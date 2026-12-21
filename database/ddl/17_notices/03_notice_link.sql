-- =====================================================
-- NSS ERP
-- Module: Notice board (owner request 2026-12-21)
-- File: 03_notice_link.sql
-- Table: nss.notice_link
-- Depth: 3 (depends on notice)
-- Version: 1.0 (2026-12-21)
--
-- Design decisions:
--   - A link a notice points at (a form, a video, a document held elsewhere). https only: the page renders a link only
--     with that scheme, and the table refuses anything else (same rule as bill links in Finance).
--   - At most 5 links per notice (trg_notice_content_guard, 06_notice_guards.sql).
-- =====================================================

CREATE TABLE IF NOT EXISTS nss.notice_link
(
    notice_link_pk UUID PRIMARY KEY
        DEFAULT gen_random_uuid(),

    notice_pk UUID NOT NULL,

    link_label VARCHAR(120) NOT NULL,

    link_url VARCHAR(500) NOT NULL,

    display_order SMALLINT NOT NULL
        DEFAULT 0,

    -- ── Audit ───────────────────────────────────────────

    created_at TIMESTAMPTZ NOT NULL
        DEFAULT CURRENT_TIMESTAMP,

    created_by_sangha_sevi_pk UUID NULL,

    updated_at TIMESTAMPTZ NULL,

    updated_by_sangha_sevi_pk UUID NULL,

    deleted_at TIMESTAMPTZ NULL,

    deleted_by_sangha_sevi_pk UUID NULL,

    is_active BOOLEAN NOT NULL
        DEFAULT TRUE,

    CONSTRAINT fk_notice_link_notice
        FOREIGN KEY (notice_pk)
        REFERENCES nss.notice (notice_pk),

    CONSTRAINT chk_notice_link_label
        CHECK (btrim(link_label) <> ''),

    CONSTRAINT chk_notice_link_url
        CHECK (link_url ~* '^https://[^[:space:]]+$'),

    CONSTRAINT chk_notice_link_soft_delete
        CHECK
        (
            (is_active = TRUE AND deleted_at IS NULL)
            OR
            (is_active = FALSE AND deleted_at IS NOT NULL)
        )
);

CREATE INDEX IF NOT EXISTS idx_notice_link_notice
    ON nss.notice_link (notice_pk, display_order)
    WHERE is_active = TRUE;
