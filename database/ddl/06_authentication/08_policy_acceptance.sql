-- =====================================================
-- NSS ERP
-- Module: Authentication & Security
-- File: 08_policy_acceptance.sql
-- Table: nss.policy_acceptance
-- Depth: 2 (depends on person)
-- Version: 1.0
-- Authority: Owner decision 2026-12-29 ("6. ok"): agreement to the Terms of
--            Service and the Privacy Policy (/terms, /privacy) is RECORDED -
--            a tick box when registering, and everyone else accepts once at
--            their next sign-in. A new policy version asks everyone again.
-- Owner: Authentication & Security
--
-- Purpose:
--   One row per person per policy version they agreed to: when, and how
--   (on the register form, on the "already registered" claim form, or at
--   sign-in). This is the proof that the person accepted the terms.
--
-- Design decisions:
--   - Its own table, so person / user_account are not altered (no rebuild).
--   - policy_version is the "Last updated" date of the two pages, written
--     dd-mm-yyyy (settings.POLICY_VERSION, api/services/policy_service.py).
--     Both pages share ONE version.
--   - Keyed on person_pk, not the login: a registrant who has no login yet
--     (has_membership = false) still accepted on the form.
--   - Append-only in practice: one active row per (person, version); the
--     history of earlier versions stays.
--   - Soft delete + audit columns follow the standard pattern.
--
-- Dependencies:
--   - 03_person/02_person.sql
-- =====================================================

CREATE TABLE IF NOT EXISTS nss.policy_acceptance
(
    -- ── Identity ────────────────────────────────────────

    policy_acceptance_pk UUID PRIMARY KEY
        DEFAULT gen_random_uuid(),

    person_pk UUID NOT NULL,

    -- ── What was accepted, when and how ─────────────────

    policy_version VARCHAR(20) NOT NULL,

    accepted_at TIMESTAMPTZ NOT NULL
        DEFAULT CURRENT_TIMESTAMP,

    accepted_via VARCHAR(20) NOT NULL,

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

    CONSTRAINT fk_policy_acceptance_person
        FOREIGN KEY (person_pk)
        REFERENCES nss.person (person_pk),

    -- ── CHECK Constraints ───────────────────────────────

    -- the pages' "Last updated" date, dd-mm-yyyy
    CONSTRAINT chk_policy_acceptance_version_format
        CHECK (policy_version ~ '^[0-9]{2}-[0-9]{2}-[0-9]{4}$'),

    CONSTRAINT chk_policy_acceptance_via
        CHECK (accepted_via IN ('REGISTRATION', 'CLAIM', 'SIGN_IN')),

    CONSTRAINT chk_policy_acceptance_soft_delete
        CHECK
        (
            (is_active = TRUE AND deleted_at IS NULL)
            OR
            (is_active = FALSE AND deleted_at IS NOT NULL)
        )
);

-- ── Indexes ─────────────────────────────────────────────

-- A person accepts a version once
CREATE UNIQUE INDEX IF NOT EXISTS uq_policy_acceptance_person_version
    ON nss.policy_acceptance (person_pk, policy_version)
    WHERE is_active = TRUE;
