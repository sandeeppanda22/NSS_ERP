-- =====================================================
-- NSS ERP
-- Module: Settings
-- File: 02_notification_preference.sql
-- Table: nss.notification_preference
-- Depth: 3 (depends on person)
-- Version: 1.1
-- Authority: Owner decisions 2026-12-28 (Settings page): a member chooses which messages reach
--            them by which channel; security emails and receipts can never be switched off;
--            a Sakha administrator may change the choices of the members of their own Sakha.
--            1.1 (owner 2026-12-29): the channels are EMAIL and PHONE (the member's mobile); whether
--            PHONE goes by text message or WhatsApp is ONE switch per member, kept in
--            nss.notification_phone_channel (03_notification_phone_channel.sql).
-- Owner: Settings
--
-- Purpose:
--   One row per person, message category and channel the person (or their Sakha administrator)
--   has CHOSEN. No row = the default for that category (on). The categories that can never be
--   switched off (password / security messages, payment receipts) are never stored here.
--
-- Design decisions:
--   - Keyed on person_pk: the messages are about the person (their profile, their receipts),
--     whether or not they are a Sangha Sevi yet.
--   - category is validated by the application's ONE list (api/services/settings_service.py,
--     NOTIFICATION_CATEGORIES) so a new category needs no DDL; channel is fixed here.
--   - PHONE rows may be saved before a text-message or WhatsApp provider exists; nothing is
--     sent on a channel that is not set up.
--   - One ACTIVE row per (person, category, channel); a change soft-deletes the old row and
--     inserts the new one, so who changed it and when is kept.
--
-- Dependencies: 03_person/02_person.sql
-- =====================================================

CREATE TABLE IF NOT EXISTS nss.notification_preference
(
    -- ── Identity ────────────────────────────────────────

    notification_preference_pk UUID PRIMARY KEY
        DEFAULT gen_random_uuid(),

    person_pk UUID NOT NULL,

    category VARCHAR(40) NOT NULL,

    channel VARCHAR(20) NOT NULL,

    is_enabled BOOLEAN NOT NULL,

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

    CONSTRAINT fk_notification_preference_person
        FOREIGN KEY (person_pk)
        REFERENCES nss.person (person_pk),

    -- ── CHECK Constraints ───────────────────────────────

    CONSTRAINT chk_notification_preference_category_format
        CHECK (category ~ '^[A-Z][A-Z0-9_]{1,39}$'),

    CONSTRAINT chk_notification_preference_channel
        CHECK (channel IN ('EMAIL', 'PHONE')),

    CONSTRAINT chk_notification_preference_soft_delete
        CHECK
        (
            (is_active = TRUE AND deleted_at IS NULL)
            OR
            (is_active = FALSE AND deleted_at IS NOT NULL)
        )
);

-- ── Indexes ─────────────────────────────────────────────

-- One ACTIVE choice per person, category and channel
CREATE UNIQUE INDEX IF NOT EXISTS uq_notification_preference_active
    ON nss.notification_preference (person_pk, category, channel)
    WHERE is_active = TRUE;

CREATE INDEX IF NOT EXISTS idx_notification_preference_person
    ON nss.notification_preference (person_pk);
