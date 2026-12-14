-- =====================================================
-- NSS ERP
-- Module: Governance (Tier 6) - meetings
-- File: 15_governance_meeting_body.sql
-- Table: nss.governance_meeting_body
-- Depth: 6 (depends on governance_meeting, body_master)
-- Version: 1.0 (2026-12-14)
-- Authority: SOL-GOV-006 (FROZEN 14-12-2026) M-1, M-13.
-- Owner: NSS_ERP_ADMIN
-- Note: The body (or bodies) a meeting is of. A BODY meeting has one row, a
--       COMBINED meeting two (the Kendra Governing Body, which convenes - its
--       Secretary, C(i)(1)(a) - and the Advisory Board), a General Body meeting
--       none. is_convening marks the body whose seated Secretary acts (M-1).
--       The row counts per kind are checked by the API; the guard file checks
--       the kind and the combined meeting's two body types.
-- =====================================================

CREATE TABLE IF NOT EXISTS nss.governance_meeting_body
(
    governance_meeting_body_pk UUID PRIMARY KEY
        DEFAULT gen_random_uuid(),

    governance_meeting_pk UUID NOT NULL,

    body_master_pk UUID NOT NULL,

    is_convening BOOLEAN NOT NULL
        DEFAULT TRUE,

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

    -- ── Constraints ─────────────────────────────────────

    CONSTRAINT uq_governance_meeting_body UNIQUE (governance_meeting_pk, body_master_pk),

    CONSTRAINT fk_governance_meeting_body_meeting
        FOREIGN KEY (governance_meeting_pk)
        REFERENCES nss.governance_meeting (governance_meeting_pk) ON DELETE RESTRICT,

    CONSTRAINT fk_governance_meeting_body_body
        FOREIGN KEY (body_master_pk)
        REFERENCES nss.body_master (body_master_pk) ON DELETE RESTRICT,

    CONSTRAINT chk_governance_meeting_body_soft_delete
        CHECK (
            (is_active = TRUE AND deleted_at IS NULL)
            OR
            (is_active = FALSE AND deleted_at IS NOT NULL)
        )
);

-- ── Indexes ─────────────────────────────────────────────

-- One convening body per meeting.
CREATE UNIQUE INDEX IF NOT EXISTS uq_governance_meeting_body_convening
    ON nss.governance_meeting_body (governance_meeting_pk)
    WHERE is_convening = TRUE AND is_active = TRUE;

-- "The meetings of this body" (the body's page, the four-a-year count).
CREATE INDEX IF NOT EXISTS idx_governance_meeting_body_body
    ON nss.governance_meeting_body (body_master_pk) WHERE is_active = TRUE;
