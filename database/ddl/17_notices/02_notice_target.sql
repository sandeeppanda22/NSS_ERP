-- =====================================================
-- NSS ERP
-- Module: Notice board (owner request 2026-12-21)
-- File: 02_notice_target.sql
-- Table: nss.notice_target
-- Depth: 3 (depends on notice, organization)
-- Version: 1.0 (2026-12-21)
--
-- Design decisions (owner 2026-12-21: "chosen" audience, inside the poster's own reach):
--   - One row = one organization the poster chose. With include_sub_organizations the whole subtree below it is addressed
--     too (a Zilla and all its Sakhas); without it, only that organization itself (one chosen Sakha).
--   - A member sees a notice when ANY of their open Sakha affiliations is a target (or beneath one that includes its
--     subtree). The API works this out with the shared helpers.org_subtree_cte_sql(); that the poster may address the
--     organization at all is checked there too (admin scope), never here.
--   - A notice has at least one target: enforced by the API (and WARNed by 03_validate), not by a constraint.
-- =====================================================

CREATE TABLE IF NOT EXISTS nss.notice_target
(
    notice_target_pk UUID PRIMARY KEY
        DEFAULT gen_random_uuid(),

    notice_pk UUID NOT NULL,

    organization_pk UUID NOT NULL,

    include_sub_organizations BOOLEAN NOT NULL
        DEFAULT TRUE,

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

    CONSTRAINT fk_notice_target_notice
        FOREIGN KEY (notice_pk)
        REFERENCES nss.notice (notice_pk),

    CONSTRAINT fk_notice_target_organization
        FOREIGN KEY (organization_pk)
        REFERENCES nss.organization (organization_pk),

    CONSTRAINT chk_notice_target_soft_delete
        CHECK
        (
            (is_active = TRUE AND deleted_at IS NULL)
            OR
            (is_active = FALSE AND deleted_at IS NOT NULL)
        )
);

-- One ACTIVE row per notice and organization (a removed target may be chosen again later).
CREATE UNIQUE INDEX IF NOT EXISTS uq_notice_target_active
    ON nss.notice_target (notice_pk, organization_pk)
    WHERE is_active = TRUE;

CREATE INDEX IF NOT EXISTS idx_notice_target_organization
    ON nss.notice_target (organization_pk)
    WHERE is_active = TRUE;
