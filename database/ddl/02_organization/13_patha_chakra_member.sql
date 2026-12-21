-- =====================================================
-- NSS ERP
-- Module: Organization (Patha Chakra - application, Parichalak approval, membership)
-- File: 13_patha_chakra_member.sql
-- Table: nss.patha_chakra_member
-- Depth: 2 (depends on organization, sangha_sevi, patha_chakra_application)
-- Version: 1.0 (2026-12-20)
-- Authority: ORG-BR-110, 111, 115, 116, 117, 118, 120 (section 37, APPROVED by the owner 20-12-2026).
--
-- Design decisions:
--   - Membership of a Patha Chakra. It never changes the member's home Sakha, Local Sakha Number, Kendra Number or any
--     credential (ORG-BR-110): it is an additional association, kept here and nowhere else.
--   - status: INVITED (added after approval by its President / Secretary or an administrator, not yet accepted -
--     ORG-BR-115 / 120) -> ACTIVE (accepted, or a founder accepted on the approved application) | DECLINED;
--     ACTIVE -> ENDED (left, removed with a reason, his Parichaya Patra no longer valid - ORG-BR-116 / 117).
--     A row is ENDED, never deleted (History Never Deleted); a member who returns gets a new row.
--   - ONE Patha Chakra at a time (ORG-BR-111): at most one INVITED-or-ACTIVE row per Sangha Sevi, across all of them.
--   - source_application_pk: the approved FOUNDING application a founder came from (NULL for a member added later).
--   - Only an active Sangha Sevi with a VALID Parichaya Patra may be INVITED or ACTIVE, and only in a PATHA_CHAKRA
--     organization: trg_patha_chakra_member_guard (15).
-- =====================================================

CREATE TABLE IF NOT EXISTS nss.patha_chakra_member
(
    -- ── Identity ────────────────────────────────────────

    patha_chakra_member_pk UUID PRIMARY KEY
        DEFAULT gen_random_uuid(),

    organization_pk UUID NOT NULL,

    sangha_sevi_pk UUID NOT NULL,

    source_application_pk UUID NULL,

    -- ── Lifecycle ───────────────────────────────────────

    member_status VARCHAR(20) NOT NULL
        DEFAULT 'INVITED',

    invited_on DATE NULL,

    joined_on DATE NULL,

    ended_on DATE NULL,

    end_reason VARCHAR(30) NULL,

    end_remarks TEXT NULL,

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

    CONSTRAINT fk_pc_member_organization
        FOREIGN KEY (organization_pk)
        REFERENCES nss.organization (organization_pk),

    CONSTRAINT fk_pc_member_sangha_sevi
        FOREIGN KEY (sangha_sevi_pk)
        REFERENCES nss.sangha_sevi (sangha_sevi_pk),

    CONSTRAINT fk_pc_member_source_application
        FOREIGN KEY (source_application_pk)
        REFERENCES nss.patha_chakra_application (patha_chakra_application_pk),

    -- ── CHECK Constraints ───────────────────────────────

    CONSTRAINT chk_pc_member_status
        CHECK (member_status IN ('INVITED', 'ACTIVE', 'DECLINED', 'ENDED')),

    CONSTRAINT chk_pc_member_end_reason
        CHECK (end_reason IS NULL OR end_reason IN ('LEFT', 'REMOVED', 'PARICHAYA_PATRA_NOT_VALID')),

    -- ACTIVE has joined and not ended; ENDED has joined, ended and says why; INVITED / DECLINED never joined.
    CONSTRAINT chk_pc_member_lifecycle
        CHECK
        (
            (member_status = 'ACTIVE'   AND joined_on IS NOT NULL AND ended_on IS NULL AND end_reason IS NULL)
            OR
            (member_status = 'ENDED'    AND joined_on IS NOT NULL AND ended_on IS NOT NULL AND end_reason IS NOT NULL
                                        AND ended_on >= joined_on)
            OR
            (member_status IN ('INVITED', 'DECLINED') AND joined_on IS NULL AND ended_on IS NULL AND end_reason IS NULL)
        ),

    -- A removal says why (ORG-BR-116).
    CONSTRAINT chk_pc_member_removal_reason
        CHECK (end_reason IS DISTINCT FROM 'REMOVED' OR btrim(coalesce(end_remarks, '')) <> ''),

    CONSTRAINT chk_pc_member_soft_delete
        CHECK
        (
            (is_active = TRUE AND deleted_at IS NULL)
            OR
            (is_active = FALSE AND deleted_at IS NOT NULL)
        )
);

-- ── Indexes ─────────────────────────────────────────────

-- ONE Patha Chakra at a time (ORG-BR-111): an open invitation counts, so he cannot be invited to a second one.
CREATE UNIQUE INDEX IF NOT EXISTS uq_pc_member_one_patha_chakra
    ON nss.patha_chakra_member (sangha_sevi_pk)
    WHERE member_status IN ('INVITED', 'ACTIVE') AND is_active = TRUE;

CREATE INDEX IF NOT EXISTS idx_pc_member_organization_status
    ON nss.patha_chakra_member (organization_pk, member_status);
