-- =====================================================
-- NSS ERP
-- Module: Authentication & Security
-- File: 06_user_google_link.sql
-- Table: nss.user_google_link
-- Depth: 4 (depends on user_account)
-- Version: 1.0
-- Authority: Owner decision 2026-12-26 (Google sign-in, option A:
--            login only; a member links Google once from the profile,
--            after a password login). Feature branch feature/sso-signin.
-- Owner: Authentication & Security
--
-- Purpose:
--   Records that a Google account (identified by Google's permanent
--   "sub" claim, never by the email address) may sign in as one
--   existing user_account. Google never creates an account: a Google
--   sign-in only works for an account that already exists and is
--   ACTIVE, and only after the member has linked it with a password
--   login.
--
-- Design decisions:
--   - google_subject is the stable Google user id (the "sub" claim
--     of the verified ID token). The email is kept for display only,
--     because emails can change and are not unique per person here.
--   - One ACTIVE link per user_account and one ACTIVE link per Google
--     account (partial unique indexes). A member may unlink and link
--     another Google account later; the old row is soft-deleted, not
--     removed (history is never hard-deleted).
--   - last_used_at is bumped on each successful Google sign-in.
--   - Soft delete + audit columns follow the standard pattern.
--
-- Dependencies:
--   - 06_authentication/01_user_account.sql
-- =====================================================

CREATE TABLE IF NOT EXISTS nss.user_google_link
(
    -- ── Identity ────────────────────────────────────────

    user_google_link_pk UUID PRIMARY KEY
        DEFAULT gen_random_uuid(),

    user_account_pk UUID NOT NULL,

    -- ── Google identity ─────────────────────────────────

    google_subject VARCHAR(255) NOT NULL,

    google_email VARCHAR(320) NULL,

    -- ── Lifecycle ───────────────────────────────────────

    linked_at TIMESTAMPTZ NOT NULL
        DEFAULT CURRENT_TIMESTAMP,

    last_used_at TIMESTAMPTZ NULL,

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

    CONSTRAINT fk_user_google_link_user_account
        FOREIGN KEY (user_account_pk)
        REFERENCES nss.user_account (user_account_pk),

    -- ── CHECK Constraints ───────────────────────────────

    CONSTRAINT chk_user_google_link_subject_not_blank
        CHECK (LENGTH(TRIM(google_subject)) > 0),

    CONSTRAINT chk_user_google_link_soft_delete
        CHECK
        (
            (is_active = TRUE AND deleted_at IS NULL)
            OR
            (is_active = FALSE AND deleted_at IS NOT NULL)
        )
);

-- ── Indexes ─────────────────────────────────────────────

-- One ACTIVE Google account per user_account
CREATE UNIQUE INDEX IF NOT EXISTS uq_user_google_link_active_account
    ON nss.user_google_link (user_account_pk)
    WHERE is_active = TRUE;

-- One ACTIVE user_account per Google account
CREATE UNIQUE INDEX IF NOT EXISTS uq_user_google_link_active_subject
    ON nss.user_google_link (google_subject)
    WHERE is_active = TRUE;

CREATE INDEX IF NOT EXISTS idx_user_google_link_user_account
    ON nss.user_google_link (user_account_pk);
