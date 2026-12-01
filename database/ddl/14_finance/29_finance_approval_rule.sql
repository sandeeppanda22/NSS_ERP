-- =====================================================
-- NSS ERP
-- Module: Finance (Tier 12)
-- File: 29_finance_approval_rule.sql
-- Table: nss.finance_approval_rule
-- Depth: 3 (depends on master_data, organization, position_master, body_type_master)
-- Version: 1.0
-- Authority: SOL-FIN-006 (Finance Approval Rules, owner approval 2026-11-30); By-Law Supremacy; Configuration Over Hardcoding.
-- Owner: NSS_ERP_ADMIN
-- Note: Who approves a finance record is DATA. One row = one step of one rule: for this level (a default for every organization of an
--       organization type) or for this one organization (its own copy), for this kind of record, step N is taken by this seat of this
--       governing body. Finance decides only the ORDER of the steps; WHO sits in a seat, who acts on its behalf when it is absent or
--       vacant, and which posts a body has are Governance's decisions and are read from there (nothing about a seat's holder is stored here).
--       A step whose seat has nobody acting waits until Governance fills it.
--       Level defaults are loaded by seed/12_finance/08_finance_approval_rule_seed.sql; an organization's own copy replaces the WHOLE step
--       list of one record kind for that organization only. Rows whose source is SOURCE_DERIVED (the Bye-Law) are locked. A replaced row is
--       never deleted: it keeps its version and gets superseded_at (history is never deleted). Payments have no steps of their own.
-- =====================================================

CREATE TABLE IF NOT EXISTS nss.finance_approval_rule
(
    finance_approval_rule_pk UUID PRIMARY KEY
        DEFAULT gen_random_uuid(),

    -- Exactly one of the two: a level default (organization type) or one organization's own copy.
    organization_type_master_data_pk UUID NULL,

    organization_pk UUID NULL,

    record_kind VARCHAR(20) NOT NULL,

    step_no SMALLINT NOT NULL,

    position_code VARCHAR(50) NOT NULL,

    body_type_master_pk UUID NOT NULL,

    alone_within_limit BOOLEAN NOT NULL
        DEFAULT FALSE,

    source_kind VARCHAR(20) NOT NULL,

    source_reference VARCHAR(300) NULL,

    is_locked BOOLEAN NOT NULL
        DEFAULT FALSE,

    version_no INTEGER NOT NULL
        DEFAULT 1,

    effective_from TIMESTAMPTZ NOT NULL
        DEFAULT CURRENT_TIMESTAMP,

    superseded_at TIMESTAMPTZ NULL,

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

    CONSTRAINT fk_far_org_type
        FOREIGN KEY (organization_type_master_data_pk)
        REFERENCES nss.master_data (master_data_pk) ON DELETE RESTRICT,

    CONSTRAINT fk_far_organization
        FOREIGN KEY (organization_pk)
        REFERENCES nss.organization (organization_pk) ON DELETE RESTRICT,

    CONSTRAINT fk_far_position
        FOREIGN KEY (position_code)
        REFERENCES nss.position_master (position_code) ON DELETE RESTRICT,

    CONSTRAINT fk_far_body_type
        FOREIGN KEY (body_type_master_pk)
        REFERENCES nss.body_type_master (body_type_master_pk) ON DELETE RESTRICT,

    CONSTRAINT chk_far_scope_xor
        CHECK ((organization_type_master_data_pk IS NULL) <> (organization_pk IS NULL)),

    CONSTRAINT chk_far_record_kind
        CHECK (record_kind IN ('ENTRY', 'TRANSFER')),

    CONSTRAINT chk_far_step_no
        CHECK (step_no >= 1),

    CONSTRAINT chk_far_source_kind
        CHECK (source_kind IN ('SOURCE_DERIVED', 'INTERPRETATION', 'OWNER_RULE')),

    -- The Bye-Law is supreme: a row taken straight from it can never be edited in the application.
    CONSTRAINT chk_far_source_locked
        CHECK (source_kind <> 'SOURCE_DERIVED' OR is_locked = TRUE),

    CONSTRAINT chk_far_source_reference
        CHECK (source_kind = 'OWNER_RULE' OR (source_reference IS NOT NULL AND BTRIM(source_reference) <> '')),

    CONSTRAINT chk_far_version
        CHECK (version_no >= 1),

    CONSTRAINT chk_far_superseded
        CHECK (superseded_at IS NULL OR superseded_at >= effective_from),

    CONSTRAINT chk_far_soft_delete
        CHECK (
            (is_active = TRUE AND deleted_at IS NULL)
            OR
            (is_active = FALSE AND deleted_at IS NOT NULL)
        )
);

-- One CURRENT row per step: for a level default ...
CREATE UNIQUE INDEX IF NOT EXISTS uq_far_default_step
    ON nss.finance_approval_rule (organization_type_master_data_pk, record_kind, step_no)
    WHERE organization_pk IS NULL AND superseded_at IS NULL AND is_active = TRUE;
-- ... and for an organization's own copy.
CREATE UNIQUE INDEX IF NOT EXISTS uq_far_org_step
    ON nss.finance_approval_rule (organization_pk, record_kind, step_no)
    WHERE organization_type_master_data_pk IS NULL AND superseded_at IS NULL AND is_active = TRUE;
CREATE INDEX IF NOT EXISTS idx_far_org_type
    ON nss.finance_approval_rule (organization_type_master_data_pk) WHERE organization_type_master_data_pk IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_far_organization
    ON nss.finance_approval_rule (organization_pk) WHERE organization_pk IS NOT NULL;
