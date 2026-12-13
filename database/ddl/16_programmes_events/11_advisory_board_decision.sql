-- =====================================================
-- NSS ERP
-- Module: Programmes & Events (Module #21, Tier 8)
-- File: 11_advisory_board_decision.sql
-- Table: nss.advisory_board_decision
-- Depth: 4 (depends on advisory_board_meeting, sangha_sevi, organization)
-- Version: 1.0 (2026-12-12)
-- Authority: SOL-MOD21-006 §11, answer D + confirmed default 1 (OPEN / DONE)
--            (FROZEN 12-12-2026).
-- Owner: NSS_ERP_ADMIN
-- Note: A decision taken at an Advisory Board meeting. decision_id = ABD<n>
--       (next_id('ADVISORY_BOARD_DECISION'), unpadded). Assigned to a member
--       and / or an organization (either may be empty: a decision for the
--       record only). OPEN -> DONE with a closing note; DONE is final.
--       assigned_to_sangha_sevi_pk is NOT an audit-actor column (it does not
--       end in _by_sangha_sevi_pk), so its FK is declared here.
-- =====================================================

CREATE TABLE IF NOT EXISTS nss.advisory_board_decision
(
    advisory_board_decision_pk UUID PRIMARY KEY
        DEFAULT gen_random_uuid(),

    decision_id VARCHAR(20) NOT NULL,

    advisory_board_meeting_pk UUID NOT NULL,

    decision_text TEXT NOT NULL,

    assigned_to_sangha_sevi_pk UUID NULL,

    assigned_to_organization_pk UUID NULL,

    target_date DATE NULL,

    status VARCHAR(10) NOT NULL
        DEFAULT 'OPEN',

    done_on DATE NULL,

    done_note TEXT NULL,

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

    CONSTRAINT uq_advisory_board_decision_id UNIQUE (decision_id),

    CONSTRAINT chk_advisory_board_decision_text_not_blank
        CHECK (btrim(decision_text) <> ''),

    CONSTRAINT chk_advisory_board_decision_status
        CHECK (status IN ('OPEN', 'DONE')),

    CONSTRAINT chk_advisory_board_decision_done_facts
        CHECK ((status = 'DONE') = (done_on IS NOT NULL)),

    CONSTRAINT fk_advisory_board_decision_meeting
        FOREIGN KEY (advisory_board_meeting_pk)
        REFERENCES nss.advisory_board_meeting (advisory_board_meeting_pk) ON DELETE RESTRICT,

    CONSTRAINT fk_advisory_board_decision_member
        FOREIGN KEY (assigned_to_sangha_sevi_pk)
        REFERENCES nss.sangha_sevi (sangha_sevi_pk) ON DELETE RESTRICT,

    CONSTRAINT fk_advisory_board_decision_organization
        FOREIGN KEY (assigned_to_organization_pk)
        REFERENCES nss.organization (organization_pk) ON DELETE RESTRICT,

    CONSTRAINT chk_advisory_board_decision_soft_delete
        CHECK (
            (is_active = TRUE AND deleted_at IS NULL)
            OR
            (is_active = FALSE AND deleted_at IS NOT NULL)
        )
);

-- ── Indexes ─────────────────────────────────────────────

CREATE INDEX IF NOT EXISTS idx_advisory_board_decision_meeting
    ON nss.advisory_board_decision (advisory_board_meeting_pk);

-- "Decisions assigned to me".
CREATE INDEX IF NOT EXISTS idx_advisory_board_decision_member
    ON nss.advisory_board_decision (assigned_to_sangha_sevi_pk)
    WHERE assigned_to_sangha_sevi_pk IS NOT NULL AND is_active = TRUE;

CREATE INDEX IF NOT EXISTS idx_advisory_board_decision_organization
    ON nss.advisory_board_decision (assigned_to_organization_pk)
    WHERE assigned_to_organization_pk IS NOT NULL;
