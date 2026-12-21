-- =====================================================
-- NSS ERP
-- Module: Organization (Patha Chakra - application, Parichalak approval, membership)
-- File: 14_patha_chakra_history.sql
-- Table: nss.patha_chakra_history
-- Depth: 3 (depends on organization, patha_chakra_application, sangha_sevi)
-- Version: 1.0 (2026-12-20)
-- Authority: ORG-BR-113 ("every round is kept and shown in order - a sequential, historical view"), ORG-BR-116..118
--            (section 37, APPROVED by the owner 20-12-2026).
--
-- Design decisions:
--   - ONE timeline for an application and the Patha Chakra it becomes: every step is a row, in order of event_at.
--   - Append-only: a row is never changed (trg_patha_chakra_history_append_only, 15); the writer role has no DELETE.
--   - application_pk and / or organization_pk (at least one): a founding application's steps before approval carry
--     only the application; from approval on, both; a membership step or "became inactive", the organization.
--   - acted_by_sangha_sevi_pk: who did it; NULL for an automatic step (a lapsed Parichaya Patra, fewer than three
--     members) or an administrator with no Sangha Sevi. member_sangha_sevi_pk: the member the step is about.
-- =====================================================

CREATE TABLE IF NOT EXISTS nss.patha_chakra_history
(
    -- ── Identity ────────────────────────────────────────

    patha_chakra_history_pk UUID PRIMARY KEY
        DEFAULT gen_random_uuid(),

    patha_chakra_application_pk UUID NULL,

    organization_pk UUID NULL,

    round_no SMALLINT NULL,

    -- ── The step ────────────────────────────────────────

    event_code VARCHAR(40) NOT NULL,

    event_at TIMESTAMPTZ NOT NULL
        DEFAULT CURRENT_TIMESTAMP,

    acted_by_sangha_sevi_pk UUID NULL,

    member_sangha_sevi_pk UUID NULL,

    remarks TEXT NULL,

    -- ── Audit ───────────────────────────────────────────

    created_at TIMESTAMPTZ NOT NULL
        DEFAULT CURRENT_TIMESTAMP,

    created_by_sangha_sevi_pk UUID NULL,

    is_active BOOLEAN NOT NULL
        DEFAULT TRUE,

    -- ── Foreign Keys ────────────────────────────────────

    CONSTRAINT fk_pc_history_application
        FOREIGN KEY (patha_chakra_application_pk)
        REFERENCES nss.patha_chakra_application (patha_chakra_application_pk),

    CONSTRAINT fk_pc_history_organization
        FOREIGN KEY (organization_pk)
        REFERENCES nss.organization (organization_pk),

    CONSTRAINT fk_pc_history_member
        FOREIGN KEY (member_sangha_sevi_pk)
        REFERENCES nss.sangha_sevi (sangha_sevi_pk),

    -- ── CHECK Constraints ───────────────────────────────

    CONSTRAINT chk_pc_history_subject
        CHECK (patha_chakra_application_pk IS NOT NULL OR organization_pk IS NOT NULL),

    CONSTRAINT chk_pc_history_event
        CHECK (event_code IN (
            -- the application (ORG-BR-112 / 113)
            'APPLICATION_MADE', 'MEMBER_NAMED', 'MEMBER_TAKEN_OFF', 'MEMBER_ACCEPTED', 'MEMBER_DECLINED',
            'SENT', 'APPROVED', 'REJECTED', 'CHANGED', 'SENT_AGAIN', 'WITHDRAWN',
            -- membership after approval (ORG-BR-115..117, 120)
            'MEMBER_INVITED', 'MEMBER_JOINED', 'INVITATION_DECLINED', 'MEMBER_LEFT', 'MEMBER_REMOVED',
            'DROPPED_PARICHAYA_PATRA_NOT_VALID',
            -- the Patha Chakra itself (ORG-BR-118)
            'BECAME_INACTIVE', 'REACTIVATION_ASKED', 'REACTIVATED', 'REACTIVATION_REJECTED'
        )),

    -- A rejection and a removal say why.
    CONSTRAINT chk_pc_history_reason
        CHECK (event_code NOT IN ('REJECTED', 'REACTIVATION_REJECTED', 'MEMBER_REMOVED') OR btrim(coalesce(remarks, '')) <> ''),

    -- A member step names the member.
    CONSTRAINT chk_pc_history_member_steps
        CHECK (event_code NOT IN ('MEMBER_NAMED', 'MEMBER_TAKEN_OFF', 'MEMBER_ACCEPTED', 'MEMBER_DECLINED', 'MEMBER_INVITED',
                                  'MEMBER_JOINED', 'INVITATION_DECLINED', 'MEMBER_LEFT', 'MEMBER_REMOVED',
                                  'DROPPED_PARICHAYA_PATRA_NOT_VALID')
               OR member_sangha_sevi_pk IS NOT NULL)
);

-- ── Indexes ─────────────────────────────────────────────

CREATE INDEX IF NOT EXISTS idx_pc_history_application
    ON nss.patha_chakra_history (patha_chakra_application_pk, event_at);

CREATE INDEX IF NOT EXISTS idx_pc_history_organization
    ON nss.patha_chakra_history (organization_pk, event_at);
