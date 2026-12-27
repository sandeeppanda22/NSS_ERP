-- =====================================================
-- NSS ERP
-- Module: Authentication & Security
-- File: 07_registration_google_identity.sql
-- Table: nss.registration_google_identity
-- Depth: 4 (depends on registration_claim)
-- Version: 1.0
-- Authority: Owner decision 2026-12-26 (Google sign-in, option B (ii) +
--            "link automatically": a member may register with Google; the
--            Google account becomes a login link only when the claim is
--            APPROVED, never before). Feature branch feature/sso-signin.
-- Owner: Authentication & Security
--
-- Purpose:
--   Remembers which Google account a registrant used on the register
--   page, against their registration_claim. At approval
--   (api/routers/claim_approval.py) a user_google_link row is made from
--   it; at rejection it is closed, so the Google account is free to be
--   used again.
--
-- Design decisions:
--   - Its own table, so registration_claim is not altered (no rebuild).
--   - google_subject = Google's permanent account id ("sub"); the email
--     is display only.
--   - outcome: PENDING (claim waiting) -> LINKED (approved and linked)
--     | SKIPPED (approved, but that Google account was by then linked to
--     another login) | REJECTED (claim rejected).
--   - One PENDING row per Google account at a time (partial unique
--     index), and one row per claim.
--   - Soft delete + audit columns follow the standard pattern.
--
-- Dependencies:
--   - 06_authentication/03_registration_claim.sql
--   - 06_authentication/06_user_google_link.sql
-- =====================================================

CREATE TABLE IF NOT EXISTS nss.registration_google_identity
(
    -- ── Identity ────────────────────────────────────────

    registration_google_identity_pk UUID PRIMARY KEY
        DEFAULT gen_random_uuid(),

    registration_claim_pk UUID NOT NULL,

    -- ── Google identity ─────────────────────────────────

    google_subject VARCHAR(255) NOT NULL,

    google_email VARCHAR(320) NULL,

    -- ── Outcome ─────────────────────────────────────────

    outcome VARCHAR(20) NOT NULL
        DEFAULT 'PENDING',

    user_google_link_pk UUID NULL,

    resolved_at TIMESTAMPTZ NULL,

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

    CONSTRAINT fk_registration_google_identity_claim
        FOREIGN KEY (registration_claim_pk)
        REFERENCES nss.registration_claim (registration_claim_pk),

    CONSTRAINT fk_registration_google_identity_link
        FOREIGN KEY (user_google_link_pk)
        REFERENCES nss.user_google_link (user_google_link_pk),

    -- ── Unique Constraints ──────────────────────────────

    CONSTRAINT uq_registration_google_identity_claim
        UNIQUE (registration_claim_pk),

    -- ── CHECK Constraints ───────────────────────────────

    CONSTRAINT chk_registration_google_identity_subject_not_blank
        CHECK (LENGTH(TRIM(google_subject)) > 0),

    CONSTRAINT chk_registration_google_identity_outcome
        CHECK (outcome IN ('PENDING', 'LINKED', 'SKIPPED', 'REJECTED')),

    -- LINKED always names its link; nothing else does.
    CONSTRAINT chk_registration_google_identity_link
        CHECK ((outcome = 'LINKED') = (user_google_link_pk IS NOT NULL)),

    -- PENDING has no resolution time; every other outcome has one.
    CONSTRAINT chk_registration_google_identity_resolved
        CHECK ((outcome = 'PENDING') = (resolved_at IS NULL)),

    CONSTRAINT chk_registration_google_identity_soft_delete
        CHECK
        (
            (is_active = TRUE AND deleted_at IS NULL)
            OR
            (is_active = FALSE AND deleted_at IS NOT NULL)
        )
);

-- ── Indexes ─────────────────────────────────────────────

-- One waiting registration per Google account
CREATE UNIQUE INDEX IF NOT EXISTS uq_registration_google_identity_pending_subject
    ON nss.registration_google_identity (google_subject)
    WHERE outcome = 'PENDING' AND is_active = TRUE;

CREATE INDEX IF NOT EXISTS idx_registration_google_identity_subject
    ON nss.registration_google_identity (google_subject);
