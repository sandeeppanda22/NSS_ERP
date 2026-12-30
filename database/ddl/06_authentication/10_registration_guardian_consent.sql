-- =====================================================
-- NSS ERP
-- Module: Authentication & Security
-- File: 10_registration_guardian_consent.sql
-- Table: nss.registration_guardian_consent
-- Depth: 4 (depends on registration_claim, person)
-- Version: 1.0
-- Authority: Owner decision 2026-12-29 (point 5): a member's child may get
--            a Parichaya Patra before 18. A registrant UNDER 18 who claims
--            membership names a parent or guardian by Sangha Sevi ID or
--            Person ID (no name is asked). The guardian must be an active
--            member with a login: they give - or refuse - consent from
--            their own dashboard, and only after consent is GIVEN can an
--            administrator approve the claim. A minor without a membership
--            claim gets no account (the existing rule), so no row here.
-- Owner: Authentication & Security
--
-- Design decisions:
--   - One row per registration claim (unique), made with the claim.
--   - consent_status: PENDING -> GIVEN | REFUSED (final; a refused claim
--     is then rejected by the administrator as usual).
--   - The guardian is a PERSON with an active Sangha Sevi record and an
--     active login (checked by api/services/guardian_consent_service.py).
--   - The guardian can never be the minor themselves (CHECK).
--   - Soft delete + audit columns follow the standard pattern.
--
-- Dependencies:
--   - 06_authentication/03_registration_claim.sql
--   - 03_person/02_person.sql
-- =====================================================

CREATE TABLE IF NOT EXISTS nss.registration_guardian_consent
(
    -- ── Identity ────────────────────────────────────────

    registration_guardian_consent_pk UUID PRIMARY KEY
        DEFAULT gen_random_uuid(),

    registration_claim_pk UUID NOT NULL,

    minor_person_pk UUID NOT NULL,

    guardian_person_pk UUID NOT NULL,

    -- ── The guardian's answer ───────────────────────────

    consent_status VARCHAR(20) NOT NULL
        DEFAULT 'PENDING',

    decided_at TIMESTAMPTZ NULL,

    decision_remarks TEXT NULL,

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

    CONSTRAINT fk_registration_guardian_consent_claim
        FOREIGN KEY (registration_claim_pk)
        REFERENCES nss.registration_claim (registration_claim_pk),

    CONSTRAINT fk_registration_guardian_consent_minor
        FOREIGN KEY (minor_person_pk)
        REFERENCES nss.person (person_pk),

    CONSTRAINT fk_registration_guardian_consent_guardian
        FOREIGN KEY (guardian_person_pk)
        REFERENCES nss.person (person_pk),

    -- ── Unique Constraints ──────────────────────────────

    CONSTRAINT uq_registration_guardian_consent_claim
        UNIQUE (registration_claim_pk),

    -- ── CHECK Constraints ───────────────────────────────

    CONSTRAINT chk_registration_guardian_consent_status
        CHECK (consent_status IN ('PENDING', 'GIVEN', 'REFUSED')),

    -- PENDING has no decision time; GIVEN / REFUSED have one.
    CONSTRAINT chk_registration_guardian_consent_decided
        CHECK ((consent_status = 'PENDING') = (decided_at IS NULL)),

    -- A child cannot be their own guardian.
    CONSTRAINT chk_registration_guardian_consent_not_self
        CHECK (guardian_person_pk <> minor_person_pk),

    CONSTRAINT chk_registration_guardian_consent_soft_delete
        CHECK
        (
            (is_active = TRUE AND deleted_at IS NULL)
            OR
            (is_active = FALSE AND deleted_at IS NOT NULL)
        )
);

-- ── Indexes ─────────────────────────────────────────────

-- "Consents waiting for me" on the guardian's dashboard
CREATE INDEX IF NOT EXISTS idx_registration_guardian_consent_guardian
    ON nss.registration_guardian_consent (guardian_person_pk, consent_status)
    WHERE is_active = TRUE;
