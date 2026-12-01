-- =====================================================
-- NSS ERP
-- Module: Finance (Tier 12)
-- File: 28_finance_transfer_approval_step.sql
-- Table: nss.finance_transfer_approval_step
-- Depth: 4 (depends on financial_transfer, person)
-- Version: 1.0
-- Authority: owner decision 2026-11-27 (a Sakha's transfer between Sanghas is approved by the SENDING Sakha's seats: the
--            Treasurer first, then the President - the Secretary when no President is seated or covering. The Treasurer may
--            approve alone a transfer up to the Sakha's default Treasurer limit (finance_approval_policy). Payments need no
--            steps of their own.)
-- Owner: NSS_ERP_ADMIN
-- Note: One row per DECISION taken on a Sakha transfer. Mirrors nss.finance_approval_step (file 17) for transfers. The authority
--       is the governing-body SEAT the decider holds at the moment of deciding (position_code), never a permission or the super
--       administrator. A step is recorded once per transfer (uq_ftas_step); a rejection is a step too.
-- =====================================================

CREATE TABLE IF NOT EXISTS nss.finance_transfer_approval_step
(
    finance_transfer_approval_step_pk UUID PRIMARY KEY
        DEFAULT gen_random_uuid(),

    financial_transfer_pk UUID NOT NULL,

    step_no SMALLINT NOT NULL,

    position_code VARCHAR(30) NOT NULL,

    decision VARCHAR(10) NOT NULL,

    decided_by_person_pk UUID NOT NULL,

    decided_at TIMESTAMPTZ NOT NULL
        DEFAULT CURRENT_TIMESTAMP,

    remarks TEXT NULL,

    cover_reason VARCHAR(40) NULL,

    -- ── Lifecycle / Audit ───────────────────────────────

    is_active BOOLEAN NOT NULL
        DEFAULT TRUE,

    created_at TIMESTAMPTZ NOT NULL
        DEFAULT CURRENT_TIMESTAMP,

    created_by_sangha_sevi_pk UUID NULL,

    updated_at TIMESTAMPTZ NULL,

    updated_by_sangha_sevi_pk UUID NULL,

    deleted_at TIMESTAMPTZ NULL,

    deleted_by_sangha_sevi_pk UUID NULL,

    CONSTRAINT fk_ftas_transfer
        FOREIGN KEY (financial_transfer_pk)
        REFERENCES nss.financial_transfer (financial_transfer_pk) ON DELETE RESTRICT,

    CONSTRAINT fk_ftas_person
        FOREIGN KEY (decided_by_person_pk)
        REFERENCES nss.person (person_pk) ON DELETE RESTRICT,

    CONSTRAINT chk_ftas_step_no
        CHECK (step_no >= 1),

    -- The seat is any governing-body position (rules are data: nss.finance_approval_rule decides which seat takes which step).
    CONSTRAINT fk_ftas_position
        FOREIGN KEY (position_code)
        REFERENCES nss.position_master (position_code) ON DELETE RESTRICT,

    CONSTRAINT chk_ftas_decision
        CHECK (decision IN ('APPROVED', 'REJECTED')),

    CONSTRAINT chk_ftas_cover_reason
        CHECK (cover_reason IS NULL OR cover_reason IN ('ACTING_COVER')),

    -- A rejection must say why.
    CONSTRAINT chk_ftas_reject_remarks
        CHECK (decision <> 'REJECTED' OR (remarks IS NOT NULL AND BTRIM(remarks) <> '')),

    CONSTRAINT chk_ftas_soft_delete
        CHECK (
            (is_active = TRUE AND deleted_at IS NULL)
            OR
            (is_active = FALSE AND deleted_at IS NOT NULL)
        )
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_ftas_step
    ON nss.finance_transfer_approval_step (financial_transfer_pk, step_no) WHERE is_active = TRUE;
CREATE INDEX IF NOT EXISTS idx_ftas_person
    ON nss.finance_transfer_approval_step (decided_by_person_pk);
