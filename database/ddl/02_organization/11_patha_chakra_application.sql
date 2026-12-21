-- =====================================================
-- NSS ERP
-- Module: Organization (Patha Chakra - application, Parichalak approval, membership)
-- File: 11_patha_chakra_application.sql
-- Table: nss.patha_chakra_application
-- Depth: 2 (depends on organization, country / state / district, sangha_sevi, user_account, person)
-- Version: 1.0 (2026-12-20)
-- Authority: docs/03_Solution/modules/organization/04_organization_business_rules.md section 37
--            (ORG-BR-110..120, APPROVED by the owner 20-12-2026); Bye-Law REF-003-C(i)(8)(v).
--
-- Design decisions:
--   - One row per APPLICATION: to start a Patha Chakra (FOUNDING) or to make an inactive one active again
--     (REACTIVATION, ORG-BR-118). The Parichalak decides it (ORG-BR-113) - the live PARICHALAK seat, read by the API.
--   - application_id PCA<n> via next_id('PATHA_CHAKRA_APPLICATION').
--   - Started by a member (applicant_sangha_sevi_pk, who is then one of its members) or by an administrator
--     (started_by_admin = TRUE; he may name himself as a member too, or only others - owner 20-12-2026). Either way
--     started_by_user_account_pk records whose login made it.
--   - round_no counts the times it was sent: a REJECTED application may be changed and sent again (round + 1); every
--     round stays in nss.patha_chakra_history (the sequential view). Nothing is overwritten except the current
--     name / area / status of this row, whose old values the audit trigger keeps.
--   - status: AWAITING_ACCEPTANCE (members named, not yet >= 3 accepted) -> SENT (with the Parichalak) -> APPROVED |
--     REJECTED (-> changed -> AWAITING_ACCEPTANCE, round + 1) | WITHDRAWN (by the starter, any time before a decision).
--   - organization_pk: NULL for a FOUNDING until it is APPROVED (the organization is created then); for a REACTIVATION
--     the Patha Chakra itself. Its type is checked by trg_patha_chakra_application_guard (15).
--   - Area only (country / state / district), never a premises address (ORG-BR-099).
--   - No ON DELETE CASCADE; soft delete only (History Never Deleted).
-- =====================================================

CREATE TABLE IF NOT EXISTS nss.patha_chakra_application
(
    -- ── Identity ────────────────────────────────────────

    patha_chakra_application_pk UUID PRIMARY KEY
        DEFAULT gen_random_uuid(),

    application_id VARCHAR(20) NOT NULL,

    application_kind VARCHAR(20) NOT NULL
        DEFAULT 'FOUNDING',

    -- ── Subject ─────────────────────────────────────────

    organization_pk UUID NULL,

    proposed_name VARCHAR(200) NOT NULL,

    country_pk UUID NULL,

    state_pk UUID NULL,

    district_pk UUID NULL,

    -- ── Who started it ──────────────────────────────────

    applicant_sangha_sevi_pk UUID NULL,

    started_by_user_account_pk UUID NOT NULL,

    started_by_admin BOOLEAN NOT NULL
        DEFAULT FALSE,

    -- ── Progress ────────────────────────────────────────

    round_no SMALLINT NOT NULL
        DEFAULT 1,

    application_status VARCHAR(20) NOT NULL
        DEFAULT 'AWAITING_ACCEPTANCE',

    sent_at TIMESTAMPTZ NULL,

    decided_at TIMESTAMPTZ NULL,

    decided_by_person_pk UUID NULL,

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

    CONSTRAINT fk_pc_app_organization
        FOREIGN KEY (organization_pk)
        REFERENCES nss.organization (organization_pk),

    CONSTRAINT fk_pc_app_country
        FOREIGN KEY (country_pk)
        REFERENCES nss.country (country_pk),

    CONSTRAINT fk_pc_app_state
        FOREIGN KEY (state_pk)
        REFERENCES nss.state (state_pk),

    CONSTRAINT fk_pc_app_district
        FOREIGN KEY (district_pk)
        REFERENCES nss.district (district_pk),

    CONSTRAINT fk_pc_app_applicant
        FOREIGN KEY (applicant_sangha_sevi_pk)
        REFERENCES nss.sangha_sevi (sangha_sevi_pk),

    CONSTRAINT fk_pc_app_started_by_account
        FOREIGN KEY (started_by_user_account_pk)
        REFERENCES nss.user_account (user_account_pk),

    CONSTRAINT fk_pc_app_decided_by
        FOREIGN KEY (decided_by_person_pk)
        REFERENCES nss.person (person_pk),

    -- ── CHECK Constraints ───────────────────────────────

    CONSTRAINT chk_pc_app_kind
        CHECK (application_kind IN ('FOUNDING', 'REACTIVATION')),

    CONSTRAINT chk_pc_app_status
        CHECK (application_status IN ('AWAITING_ACCEPTANCE', 'SENT', 'APPROVED', 'REJECTED', 'WITHDRAWN')),

    CONSTRAINT chk_pc_app_round
        CHECK (round_no >= 1),

    CONSTRAINT chk_pc_app_name
        CHECK (btrim(proposed_name) <> ''),

    -- A member applies for himself; an administrator may start one without being the applicant.
    CONSTRAINT chk_pc_app_starter
        CHECK (started_by_admin = TRUE OR applicant_sangha_sevi_pk IS NOT NULL),

    -- A reactivation is always of an existing Patha Chakra; an approved founding has created one.
    CONSTRAINT chk_pc_app_organization
        CHECK
        (
            (application_kind = 'REACTIVATION' AND organization_pk IS NOT NULL)
            OR
            (application_kind = 'FOUNDING' AND (application_status <> 'APPROVED' OR organization_pk IS NOT NULL))
        ),

    -- Sent once it reached the Parichalak; decided once approved / rejected; a rejection says why (ORG-BR-113).
    CONSTRAINT chk_pc_app_sent
        CHECK (application_status NOT IN ('SENT', 'APPROVED', 'REJECTED') OR sent_at IS NOT NULL),

    CONSTRAINT chk_pc_app_decided
        CHECK
        (
            (application_status IN ('APPROVED', 'REJECTED') AND decided_at IS NOT NULL)
            OR
            (application_status NOT IN ('APPROVED', 'REJECTED') AND decided_at IS NULL)
        ),

    CONSTRAINT chk_pc_app_rejection_reason
        CHECK (application_status <> 'REJECTED' OR btrim(coalesce(decision_remarks, '')) <> ''),

    CONSTRAINT chk_pc_app_soft_delete
        CHECK
        (
            (is_active = TRUE AND deleted_at IS NULL)
            OR
            (is_active = FALSE AND deleted_at IS NOT NULL)
        )
);

-- ── Indexes ─────────────────────────────────────────────

CREATE UNIQUE INDEX IF NOT EXISTS uq_pc_app_application_id
    ON nss.patha_chakra_application (application_id);

-- An application is OPEN until it is approved or withdrawn (a rejected one may be changed and sent again).
-- One open founding application per proposed name; one open reactivation per Patha Chakra.
CREATE UNIQUE INDEX IF NOT EXISTS uq_pc_app_open_founding_name
    ON nss.patha_chakra_application (lower(btrim(proposed_name)))
    WHERE application_kind = 'FOUNDING' AND application_status IN ('AWAITING_ACCEPTANCE', 'SENT', 'REJECTED') AND is_active = TRUE;

CREATE UNIQUE INDEX IF NOT EXISTS uq_pc_app_open_reactivation
    ON nss.patha_chakra_application (organization_pk)
    WHERE application_kind = 'REACTIVATION' AND application_status IN ('AWAITING_ACCEPTANCE', 'SENT', 'REJECTED') AND is_active = TRUE;

CREATE INDEX IF NOT EXISTS idx_pc_app_organization
    ON nss.patha_chakra_application (organization_pk);

CREATE INDEX IF NOT EXISTS idx_pc_app_applicant
    ON nss.patha_chakra_application (applicant_sangha_sevi_pk);

CREATE INDEX IF NOT EXISTS idx_pc_app_status
    ON nss.patha_chakra_application (application_status);
