-- =====================================================
-- NSS ERP
-- Module: Settings
-- File: 01_runtime_setting.sql
-- Table: nss.runtime_setting
-- Depth: 2 (no business dependencies)
-- Version: 1.0
-- Authority: Owner decisions 2026-12-28 (Settings page): the mail, Google sign-in and payment
--            settings are entered on /settings instead of being typed into api/.env; secrets are
--            stored ENCRYPTED and are write-only on the page.
-- Owner: Settings
--
-- Purpose:
--   The settings the app reads while running, entered by the NSS ERP Administrator on the
--   Settings page. Each row is one setting, named exactly like the environment variable it
--   replaces (SMTP_PASSWORD, BREVO_API_KEY, GOOGLE_CLIENT_ID, UPI_<REF>_KEY_SECRET ...).
--   A setting with no ACTIVE row falls back to the environment variable, so an install that
--   keeps using api/.env / Render's environment works exactly as before.
--
-- Design decisions:
--   - Which keys exist, which are secret and who may change them is the application's ONE
--     list (api/services/settings_service.py), not this table: a new setting needs no DDL.
--   - Secrets: value_encrypted = AES-256-GCM with SETTINGS_ENCRYPTION_KEY (environment only,
--     never in the database), blob "v1:<nonce>:<ciphertext>", the setting_key as associated
--     data (a value cannot be moved to another key). value_text stays NULL. The page only
--     ever sees "set / not set".
--   - Non-secrets: value_text, value_encrypted NULL.
--   - One ACTIVE row per key (partial unique index). Changing a setting soft-deletes the old
--     row and inserts the new one, so the history (who, when) is kept; "Clear" soft-deletes.
--   - The audit trigger (15_audit_trigger.sql v1.6) never copies value_encrypted into the
--     audit tables - the change itself (key, who, when) is still logged.
--
-- Dependencies: none (audit actor FKs come from 13_audit_actor_fk).
-- =====================================================

CREATE TABLE IF NOT EXISTS nss.runtime_setting
(
    -- ── Identity ────────────────────────────────────────

    runtime_setting_pk UUID PRIMARY KEY
        DEFAULT gen_random_uuid(),

    setting_key VARCHAR(100) NOT NULL,

    -- ── Value ───────────────────────────────────────────

    is_secret BOOLEAN NOT NULL,

    value_text TEXT NULL,

    value_encrypted TEXT NULL,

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

    -- ── CHECK Constraints ───────────────────────────────

    -- Named like an environment variable: capitals, digits, underscores.
    CONSTRAINT chk_runtime_setting_key_format
        CHECK (setting_key ~ '^[A-Z][A-Z0-9_]{1,99}$'),

    -- A secret lives only encrypted; a plain setting only as text. Exactly one is filled.
    CONSTRAINT chk_runtime_setting_value_kind
        CHECK
        (
            (is_secret = TRUE  AND value_encrypted IS NOT NULL AND value_text IS NULL)
            OR
            (is_secret = FALSE AND value_text IS NOT NULL AND value_encrypted IS NULL)
        ),

    CONSTRAINT chk_runtime_setting_encrypted_format
        CHECK (value_encrypted IS NULL OR value_encrypted LIKE 'v1:%'),

    CONSTRAINT chk_runtime_setting_soft_delete
        CHECK
        (
            (is_active = TRUE AND deleted_at IS NULL)
            OR
            (is_active = FALSE AND deleted_at IS NOT NULL)
        )
);

-- ── Indexes ─────────────────────────────────────────────

-- One ACTIVE value per setting
CREATE UNIQUE INDEX IF NOT EXISTS uq_runtime_setting_active_key
    ON nss.runtime_setting (setting_key)
    WHERE is_active = TRUE;

CREATE INDEX IF NOT EXISTS idx_runtime_setting_key
    ON nss.runtime_setting (setting_key);
