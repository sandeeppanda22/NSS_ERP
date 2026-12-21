-- =====================================================
-- NSS ERP
-- Module: Organization (Patha Chakra - application, Parichalak approval, membership)
-- File: 12_patha_chakra_application_member.sql
-- Table: nss.patha_chakra_application_member
-- Depth: 3 (depends on patha_chakra_application, sangha_sevi)
-- Version: 1.0 (2026-12-20)
-- Authority: ORG-BR-111 / ORG-BR-112 (section 37, APPROVED by the owner 20-12-2026).
--
-- Design decisions:
--   - The members NAMED on a FOUNDING application, and each one's answer. Each named member ACCEPTS (owner
--     20-12-2026); the application goes to the Parichalak only with at least three ACCEPTED (the API counts).
--     A member who DECLINES drops from the list; one who has not answered (INVITED) is not counted.
--   - The applicant (a member starting it for himself) is a row too, ACCEPTED when the application is made.
--   - round_no_added: the round in which he was named (a changed, re-sent application names new members, who accept).
--   - TAKEN_OFF: the starter took him off the list before the decision (kept, never deleted).
--   - One row per member per application. The valid-Parichaya-Patra rule (ORG-BR-111) is checked by the API when the
--     application is sent and again when it is approved; membership itself is guarded in 15.
-- =====================================================

CREATE TABLE IF NOT EXISTS nss.patha_chakra_application_member
(
    -- ── Identity ────────────────────────────────────────

    patha_chakra_application_member_pk UUID PRIMARY KEY
        DEFAULT gen_random_uuid(),

    patha_chakra_application_pk UUID NOT NULL,

    sangha_sevi_pk UUID NOT NULL,

    -- ── Answer ──────────────────────────────────────────

    round_no_added SMALLINT NOT NULL
        DEFAULT 1,

    answer VARCHAR(20) NOT NULL
        DEFAULT 'INVITED',

    answered_at TIMESTAMPTZ NULL,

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

    CONSTRAINT fk_pc_app_member_application
        FOREIGN KEY (patha_chakra_application_pk)
        REFERENCES nss.patha_chakra_application (patha_chakra_application_pk),

    CONSTRAINT fk_pc_app_member_sangha_sevi
        FOREIGN KEY (sangha_sevi_pk)
        REFERENCES nss.sangha_sevi (sangha_sevi_pk),

    -- ── CHECK Constraints ───────────────────────────────

    CONSTRAINT chk_pc_app_member_answer
        CHECK (answer IN ('INVITED', 'ACCEPTED', 'DECLINED', 'TAKEN_OFF')),

    CONSTRAINT chk_pc_app_member_round
        CHECK (round_no_added >= 1),

    -- An answer has a time; an open invitation has none.
    CONSTRAINT chk_pc_app_member_answered
        CHECK
        (
            (answer = 'INVITED' AND answered_at IS NULL)
            OR
            (answer <> 'INVITED' AND answered_at IS NOT NULL)
        ),

    CONSTRAINT chk_pc_app_member_soft_delete
        CHECK
        (
            (is_active = TRUE AND deleted_at IS NULL)
            OR
            (is_active = FALSE AND deleted_at IS NOT NULL)
        )
);

-- ── Indexes ─────────────────────────────────────────────

CREATE UNIQUE INDEX IF NOT EXISTS uq_pc_app_member_once
    ON nss.patha_chakra_application_member (patha_chakra_application_pk, sangha_sevi_pk)
    WHERE is_active = TRUE;

CREATE INDEX IF NOT EXISTS idx_pc_app_member_sangha_sevi
    ON nss.patha_chakra_application_member (sangha_sevi_pk);

CREATE INDEX IF NOT EXISTS idx_pc_app_member_answer
    ON nss.patha_chakra_application_member (patha_chakra_application_pk, answer);
