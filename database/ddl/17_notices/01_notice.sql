-- =====================================================
-- NSS ERP
-- Module: Notice board (owner request 2026-12-21)
-- File: 01_notice.sql
-- Table: nss.notice
-- Depth: 2 (depends on organization)
-- Version: 1.0 (2026-12-21)
--
-- Design decisions (owner 2026-12-21):
--   - A notice is posted by an administrator on behalf of ONE organization (organization_pk = the organization whose
--     admin scope the poster acts in: the Kendra, an Anchalika / Zilla Sangha, or a Sakha). Who may post, and to whom, is
--     decided by the API from admin scope (the poster can only address organizations inside their own reach); the table
--     only records it.
--   - Its audience is the rows of nss.notice_target (chosen by the poster, never wider than the poster's reach).
--   - Text, links (notice_link) and small files (notice_attachment, stored in PostgreSQL) make up the content.
--   - A notice can be PINNED (shown first) and never expires: it stays PUBLISHED until it is ARCHIVED (soft: kept for the
--     record, hidden from members). History is never deleted.
--   - Reference: NTC<n> through next_id() (sequence code NOTICE, seed/17_notices/01_notice_reference_patch.sql).
-- =====================================================

CREATE TABLE IF NOT EXISTS nss.notice
(
    -- ── Identity ────────────────────────────────────────

    notice_pk UUID PRIMARY KEY
        DEFAULT gen_random_uuid(),

    notice_id VARCHAR(20) NOT NULL,

    -- The organization the notice is posted for (the poster's own organization).
    organization_pk UUID NOT NULL,

    -- ── Content ─────────────────────────────────────────

    title VARCHAR(200) NOT NULL,

    body TEXT NOT NULL,

    -- ── Pinning ─────────────────────────────────────────

    is_pinned BOOLEAN NOT NULL
        DEFAULT FALSE,

    pinned_at TIMESTAMPTZ NULL,

    pinned_by_sangha_sevi_pk UUID NULL,

    -- ── Lifecycle ───────────────────────────────────────

    notice_status VARCHAR(20) NOT NULL
        DEFAULT 'PUBLISHED',

    archived_at TIMESTAMPTZ NULL,

    archived_by_sangha_sevi_pk UUID NULL,

    archive_reason TEXT NULL,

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

    -- ── Foreign Keys ────────────────────────────────────

    CONSTRAINT fk_notice_organization
        FOREIGN KEY (organization_pk)
        REFERENCES nss.organization (organization_pk),

    -- ── Unique ──────────────────────────────────────────

    CONSTRAINT uq_notice_id
        UNIQUE (notice_id),

    -- ── CHECK Constraints ───────────────────────────────

    CONSTRAINT chk_notice_status
        CHECK (notice_status IN ('PUBLISHED', 'ARCHIVED')),

    CONSTRAINT chk_notice_title
        CHECK (btrim(title) <> ''),

    CONSTRAINT chk_notice_body
        CHECK (btrim(body) <> ''),

    -- Pinned means pinned_at is set; an archived notice is never pinned.
    CONSTRAINT chk_notice_pinned
        CHECK
        (
            (is_pinned = TRUE  AND pinned_at IS NOT NULL AND notice_status = 'PUBLISHED')
            OR
            (is_pinned = FALSE)
        ),

    -- ARCHIVED has when it was archived; PUBLISHED has not.
    CONSTRAINT chk_notice_archived
        CHECK
        (
            (notice_status = 'ARCHIVED'  AND archived_at IS NOT NULL)
            OR
            (notice_status = 'PUBLISHED' AND archived_at IS NULL)
        ),

    CONSTRAINT chk_notice_soft_delete
        CHECK
        (
            (is_active = TRUE AND deleted_at IS NULL)
            OR
            (is_active = FALSE AND deleted_at IS NOT NULL)
        )
);

-- ── Indexes ─────────────────────────────────────────────

-- The member's list: published notices, pinned first, newest first.
CREATE INDEX IF NOT EXISTS idx_notice_list
    ON nss.notice (is_pinned DESC, created_at DESC)
    WHERE notice_status = 'PUBLISHED' AND is_active = TRUE;

CREATE INDEX IF NOT EXISTS idx_notice_organization
    ON nss.notice (organization_pk);
