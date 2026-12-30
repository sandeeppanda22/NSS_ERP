-- =====================================================
-- NSS ERP
-- Module: Settings / Messages
-- File: 04_email_outbox.sql
-- Table: nss.email_outbox
-- Depth: 2 (depends on person)
-- Version: 1.0
-- Authority: Owner decisions 2026-12-29 (point 4): the app emails members
--            about NOTICES (only to members whose notice emails are
--            switched on), PAYMENT RECEIPTS (with the PDF attached) and
--            changes to their PROFILE. Emails wait here and are sent in
--            the background (api/services/email_outbox.py) up to a daily
--            cap (setting EMAIL_DAILY_LIMIT - a Gmail account sends about
--            500 a day); whatever is left goes the next day.
-- Owner: Settings
--
-- Design decisions:
--   - The ADDRESS is not stored when the email is queued: it is read from
--     the person's profile when it is SENT, so mail only ever goes to the
--     email address on the profile at that moment (owner 2026-12-29).
--     The address actually used is kept masked (sent_to_masked).
--   - The member's choice is checked again when sending: a notice email
--     queued before the member switched notices off is SKIPPED.
--   - A receipt's PDF is not stored: attachment_kind RECEIPT_PDF +
--     attachment_source_pk (the financial_receipt) - the PDF is built when
--     the email is sent, from the receipt as it then is.
--   - dedupe_key: the same notice / receipt never mails a person twice
--     (partial unique index); profile-change emails have none.
--   - priority: 1 = about the member (receipts, profile), 5 = notices;
--     the daily cap sends the important ones first.
--   - status: QUEUED -> SENT | SKIPPED (no email on the profile, notices
--     switched off, mail not set up) | FAILED (gave up after
--     EMAIL_MAX_ATTEMPTS tries).
--   - body_text / body_html are redacted in the audit logs
--     (15_audit_trigger.sql v1.7): the message itself is not audit data.
--   - Soft delete + audit columns follow the standard pattern.
--
-- Dependencies:
--   - 03_person/02_person.sql
-- =====================================================

CREATE TABLE IF NOT EXISTS nss.email_outbox
(
    -- ── Identity ────────────────────────────────────────

    email_outbox_pk UUID PRIMARY KEY
        DEFAULT gen_random_uuid(),

    person_pk UUID NOT NULL,

    -- ── The message ─────────────────────────────────────

    category VARCHAR(20) NOT NULL,

    subject VARCHAR(300) NOT NULL,

    body_text TEXT NOT NULL,

    body_html TEXT NULL,

    attachment_kind VARCHAR(20) NULL,

    attachment_source_pk UUID NULL,

    dedupe_key VARCHAR(200) NULL,

    priority SMALLINT NOT NULL
        DEFAULT 5,

    -- ── Sending ─────────────────────────────────────────

    send_status VARCHAR(20) NOT NULL
        DEFAULT 'QUEUED',

    attempts SMALLINT NOT NULL
        DEFAULT 0,

    next_attempt_at TIMESTAMPTZ NOT NULL
        DEFAULT CURRENT_TIMESTAMP,

    last_error VARCHAR(300) NULL,

    sent_at TIMESTAMPTZ NULL,

    sent_to_masked VARCHAR(320) NULL,

    provider VARCHAR(20) NULL,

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

    CONSTRAINT fk_email_outbox_person
        FOREIGN KEY (person_pk)
        REFERENCES nss.person (person_pk),

    -- ── CHECK Constraints ───────────────────────────────

    CONSTRAINT chk_email_outbox_category
        CHECK (category IN ('NOTICES', 'RECEIPTS', 'PERSONAL')),

    CONSTRAINT chk_email_outbox_status
        CHECK (send_status IN ('QUEUED', 'SENT', 'SKIPPED', 'FAILED')),

    CONSTRAINT chk_email_outbox_attachment
        CHECK ((attachment_kind IS NULL AND attachment_source_pk IS NULL)
               OR (attachment_kind = 'RECEIPT_PDF' AND attachment_source_pk IS NOT NULL)),

    -- SENT always has its time; nothing else does.
    CONSTRAINT chk_email_outbox_sent
        CHECK ((send_status = 'SENT') = (sent_at IS NOT NULL)),

    CONSTRAINT chk_email_outbox_attempts
        CHECK (attempts >= 0),

    CONSTRAINT chk_email_outbox_priority
        CHECK (priority BETWEEN 1 AND 9),

    CONSTRAINT chk_email_outbox_soft_delete
        CHECK
        (
            (is_active = TRUE AND deleted_at IS NULL)
            OR
            (is_active = FALSE AND deleted_at IS NOT NULL)
        )
);

-- ── Indexes ─────────────────────────────────────────────

-- The same notice / receipt never mails a person twice
CREATE UNIQUE INDEX IF NOT EXISTS uq_email_outbox_dedupe
    ON nss.email_outbox (dedupe_key)
    WHERE dedupe_key IS NOT NULL AND is_active = TRUE;

-- What the sender picks next
CREATE INDEX IF NOT EXISTS idx_email_outbox_queue
    ON nss.email_outbox (priority, next_attempt_at)
    WHERE send_status = 'QUEUED' AND is_active = TRUE;

-- Today's count against the daily cap
CREATE INDEX IF NOT EXISTS idx_email_outbox_sent_at
    ON nss.email_outbox (sent_at)
    WHERE send_status = 'SENT';
