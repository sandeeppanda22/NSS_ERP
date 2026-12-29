-- =====================================================
-- NSS ERP
-- Module: Settings
-- File: 03_notification_phone_channel.sql
-- Table: nss.notification_phone_channel
-- Depth: 3 (depends on person)
-- Version: 1.0
-- Authority: Owner decisions 2026-12-29: messages to a member's mobile go by TEXT MESSAGE (SMS) by
--            default; a member may switch WhatsApp on instead - "if whatsapp on no text message".
--            ONE switch per member, for all their messages (not per message kind).
-- Owner: Settings
--
-- Purpose:
--   The member's choice of how messages reach their mobile: SMS or WHATSAPP. No row = SMS (the
--   default for everyone). Which KINDS of message go to the mobile at all is
--   nss.notification_preference (channel PHONE); this table only says by which of the two.
--
-- Design decisions:
--   - Keyed on person_pk, like notification_preference.
--   - The choice may be saved before an SMS or WhatsApp provider exists; nothing is sent on a
--     channel that is not set up (api/services/settings_service.py, channel_available()).
--   - One ACTIVE row per person; a change soft-deletes the old row and inserts the new one, so
--     who changed it (the member or their Sakha administrator) and when is kept.
--
-- Dependencies: 03_person/02_person.sql
-- =====================================================

CREATE TABLE IF NOT EXISTS nss.notification_phone_channel
(
    -- ── Identity ────────────────────────────────────────

    notification_phone_channel_pk UUID PRIMARY KEY
        DEFAULT gen_random_uuid(),

    person_pk UUID NOT NULL,

    phone_channel VARCHAR(20) NOT NULL,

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

    CONSTRAINT fk_notification_phone_channel_person
        FOREIGN KEY (person_pk)
        REFERENCES nss.person (person_pk),

    -- ── CHECK Constraints ───────────────────────────────

    CONSTRAINT chk_notification_phone_channel_value
        CHECK (phone_channel IN ('SMS', 'WHATSAPP')),

    CONSTRAINT chk_notification_phone_channel_soft_delete
        CHECK
        (
            (is_active = TRUE AND deleted_at IS NULL)
            OR
            (is_active = FALSE AND deleted_at IS NOT NULL)
        )
);

-- ── Indexes ─────────────────────────────────────────────

-- One ACTIVE choice per person
CREATE UNIQUE INDEX IF NOT EXISTS uq_notification_phone_channel_active
    ON nss.notification_phone_channel (person_pk)
    WHERE is_active = TRUE;
