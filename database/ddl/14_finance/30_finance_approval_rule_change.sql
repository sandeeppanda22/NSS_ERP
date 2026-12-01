-- =====================================================
-- NSS ERP
-- Module: Finance (Tier 12)
-- File: 30_finance_approval_rule_change.sql
-- Table: nss.finance_approval_rule_change
-- Depth: 3 (depends on organization, master_data, person)
-- Version: 1.0
-- Authority: SOL-FIN-006 sections 9 and 10 (owner approval 2026-11-30).
-- Owner: NSS_ERP_ADMIN
-- Note: A proposal to change the approval steps. TARGET is either one organization's own copy (proposed by its President or administrator,
--       approved by its President; applies to that organization only) or a level default (proposed by the NSS ERP Administrator, approved
--       by the Kendra President; reaches every organization of the type that has not made its own change). The proposed step list is
--       stored whole (proposed_steps, JSON: step_no, position_code, body_type_code, alone_within_limit, cover[]) and is validated by the API
--       before it is stored and again when it is approved; locked Bye-Law rows can never be proposed away. A President's own proposal is
--       recorded as approved by them (decided_by = proposed_by). Approving creates the new version of the rule rows; the old ones are
--       superseded, never deleted. One open (PROPOSED) change per target and record kind.
-- =====================================================

CREATE TABLE IF NOT EXISTS nss.finance_approval_rule_change
(
    finance_approval_rule_change_pk UUID PRIMARY KEY
        DEFAULT gen_random_uuid(),

    change_reference VARCHAR(50) NOT NULL,

    -- Exactly one target: an organization's own copy or a level default.
    organization_pk UUID NULL,

    organization_type_master_data_pk UUID NULL,

    record_kind VARCHAR(20) NOT NULL,

    proposed_steps JSONB NOT NULL,

    reason TEXT NOT NULL,

    status VARCHAR(20) NOT NULL
        DEFAULT 'PROPOSED',

    proposed_by_person_pk UUID NOT NULL,

    proposed_at TIMESTAMPTZ NOT NULL
        DEFAULT CURRENT_TIMESTAMP,

    decided_by_person_pk UUID NULL,

    decided_at TIMESTAMPTZ NULL,

    decision_remarks TEXT NULL,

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

    CONSTRAINT uq_frc_reference UNIQUE (change_reference),

    CONSTRAINT fk_frc_organization
        FOREIGN KEY (organization_pk)
        REFERENCES nss.organization (organization_pk) ON DELETE RESTRICT,

    CONSTRAINT fk_frc_org_type
        FOREIGN KEY (organization_type_master_data_pk)
        REFERENCES nss.master_data (master_data_pk) ON DELETE RESTRICT,

    CONSTRAINT fk_frc_proposed_by
        FOREIGN KEY (proposed_by_person_pk)
        REFERENCES nss.person (person_pk) ON DELETE RESTRICT,

    CONSTRAINT fk_frc_decided_by
        FOREIGN KEY (decided_by_person_pk)
        REFERENCES nss.person (person_pk) ON DELETE RESTRICT,

    CONSTRAINT chk_frc_target_xor
        CHECK ((organization_pk IS NULL) <> (organization_type_master_data_pk IS NULL)),

    CONSTRAINT chk_frc_record_kind
        CHECK (record_kind IN ('ENTRY', 'TRANSFER')),

    CONSTRAINT chk_frc_status
        CHECK (status IN ('PROPOSED', 'APPROVED', 'REJECTED', 'WITHDRAWN')),

    CONSTRAINT chk_frc_steps_array
        CHECK (jsonb_typeof(proposed_steps) = 'array' AND jsonb_array_length(proposed_steps) >= 1),

    CONSTRAINT chk_frc_reason
        CHECK (BTRIM(reason) <> ''),

    -- A decision names who decided and when; an open proposal has neither.
    CONSTRAINT chk_frc_decision
        CHECK (
            (status = 'PROPOSED' AND decided_by_person_pk IS NULL AND decided_at IS NULL)
            OR
            (status IN ('APPROVED', 'REJECTED', 'WITHDRAWN') AND decided_by_person_pk IS NOT NULL AND decided_at IS NOT NULL)
        ),

    -- A rejection must say why.
    CONSTRAINT chk_frc_reject_remarks
        CHECK (status <> 'REJECTED' OR (decision_remarks IS NOT NULL AND BTRIM(decision_remarks) <> '')),

    CONSTRAINT chk_frc_soft_delete
        CHECK (
            (is_active = TRUE AND deleted_at IS NULL)
            OR
            (is_active = FALSE AND deleted_at IS NOT NULL)
        )
);

-- One open proposal per target and record kind.
CREATE UNIQUE INDEX IF NOT EXISTS uq_frc_open_org
    ON nss.finance_approval_rule_change (organization_pk, record_kind)
    WHERE status = 'PROPOSED' AND organization_pk IS NOT NULL AND is_active = TRUE;
CREATE UNIQUE INDEX IF NOT EXISTS uq_frc_open_type
    ON nss.finance_approval_rule_change (organization_type_master_data_pk, record_kind)
    WHERE status = 'PROPOSED' AND organization_type_master_data_pk IS NOT NULL AND is_active = TRUE;
CREATE INDEX IF NOT EXISTS idx_frc_status
    ON nss.finance_approval_rule_change (status, proposed_at);
