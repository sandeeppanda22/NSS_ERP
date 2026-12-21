-- =====================================================
-- NSS ERP
-- Module: Notice board (owner request 2026-12-21)
-- File: 04_notice_attachment.sql
-- Table: nss.notice_attachment
-- Depth: 3 (depends on notice)
-- Version: 1.0 (2026-12-21)
--
-- Design decisions (owner 2026-12-21, option B: small files kept inside PostgreSQL):
--   - Render's disk is temporary and the app has no object storage yet, so a small file lives in this table as BYTEA and
--     survives a redeploy. The limits keep the database small: 1 byte - 2 MB per file (the API also caps a notice at
--     5 files, trg_notice_content_guard in 06_notice_guards.sql), and only the types below (extend the list here, in
--     api/services/notice_service.py and in frontend nss-config.js together - one value list, parity-tested).
--   - The bytes are NEVER copied into the audit tables: fn_audit_trigger() redacts notice_attachment.file_data (v1.5);
--     the name, type and size are still logged, so "who attached what, when" stays visible.
--   - The list endpoints never select file_data; only the download route reads it.
--   - When object storage is chosen later, a storage key column is added by a patch and file_data stops being written.
-- =====================================================

CREATE TABLE IF NOT EXISTS nss.notice_attachment
(
    notice_attachment_pk UUID PRIMARY KEY
        DEFAULT gen_random_uuid(),

    notice_pk UUID NOT NULL,

    file_name VARCHAR(255) NOT NULL,

    content_type VARCHAR(100) NOT NULL,

    file_size_bytes INTEGER NOT NULL,

    file_data BYTEA NOT NULL,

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

    CONSTRAINT fk_notice_attachment_notice
        FOREIGN KEY (notice_pk)
        REFERENCES nss.notice (notice_pk),

    CONSTRAINT chk_notice_attachment_name
        CHECK (btrim(file_name) <> ''),

    CONSTRAINT chk_notice_attachment_type
        CHECK (content_type IN ('application/pdf', 'image/png', 'image/jpeg')),

    CONSTRAINT chk_notice_attachment_size
        CHECK (file_size_bytes BETWEEN 1 AND 2097152),

    -- The stored bytes are exactly as many as the size says.
    CONSTRAINT chk_notice_attachment_bytes
        CHECK (octet_length(file_data) = file_size_bytes),

    CONSTRAINT chk_notice_attachment_soft_delete
        CHECK
        (
            (is_active = TRUE AND deleted_at IS NULL)
            OR
            (is_active = FALSE AND deleted_at IS NOT NULL)
        )
);

CREATE INDEX IF NOT EXISTS idx_notice_attachment_notice
    ON nss.notice_attachment (notice_pk)
    WHERE is_active = TRUE;
