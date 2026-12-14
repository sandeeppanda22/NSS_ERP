-- =====================================================
-- NSS ERP
-- Module: Governance (Tier 6) - meetings
-- File: 17_governance_meeting_decision.sql
-- Table: nss.governance_meeting_decision
-- Depth: 6 (depends on governance_meeting, sangha_sevi)
-- Version: 1.0 (2026-12-14)
-- Authority: SOL-GOV-006 (FROZEN 14-12-2026) M-10, M-11, M-12, M-17.
--            Replaces nss.advisory_board_decision (SOL-MOD21-006 §19).
-- Owner: NSS_ERP_ADMIN
-- Note: A decision recorded at a HELD meeting. decision_id = GMD<n>
--       (next_id('GOVERNANCE_MEETING_DECISION'), unpadded, made by the API; nobody
--       types it). Assigned to ONE member of the meeting's body (either body of
--       a combined meeting; a General Body member for a General Body meeting) -
--       never an organization, never anyone outside it (M-10, checked by the
--       API). May be left unassigned (a decision for the record). The person it
--       is assigned to marks it DONE (M-11); DONE is final. The Secretary may
--       reassign it within the body while OPEN.
--       UNIQUE (governance_meeting_pk, governance_meeting_decision_pk) lets a
--       Finance step name "this decision of that meeting" with one composite FK,
--       so the database itself refuses a decision of another meeting (M-17).
--       assigned_to_sangha_sevi_pk is NOT an audit-actor column (it does not end
--       in _by_sangha_sevi_pk), so its FK is declared here.
-- =====================================================

CREATE TABLE IF NOT EXISTS nss.governance_meeting_decision
(
    governance_meeting_decision_pk UUID PRIMARY KEY
        DEFAULT gen_random_uuid(),

    decision_id VARCHAR(20) NOT NULL,

    governance_meeting_pk UUID NOT NULL,

    decision_text TEXT NOT NULL,

    assigned_to_sangha_sevi_pk UUID NULL,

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

    CONSTRAINT uq_governance_meeting_decision_id UNIQUE (decision_id),

    CONSTRAINT uq_governance_meeting_decision_of_meeting
        UNIQUE (governance_meeting_pk, governance_meeting_decision_pk),

    CONSTRAINT chk_governance_meeting_decision_text_not_blank
        CHECK (btrim(decision_text) <> ''),

    CONSTRAINT chk_governance_meeting_decision_status
        CHECK (status IN ('OPEN', 'DONE')),

    CONSTRAINT chk_governance_meeting_decision_done_facts
        CHECK ((status = 'DONE') = (done_on IS NOT NULL)),

    -- Only an assigned decision is marked done by its person (M-11).
    CONSTRAINT chk_governance_meeting_decision_done_needs_assignee
        CHECK (status = 'OPEN' OR assigned_to_sangha_sevi_pk IS NOT NULL),

    CONSTRAINT fk_governance_meeting_decision_meeting
        FOREIGN KEY (governance_meeting_pk)
        REFERENCES nss.governance_meeting (governance_meeting_pk) ON DELETE RESTRICT,

    CONSTRAINT fk_governance_meeting_decision_member
        FOREIGN KEY (assigned_to_sangha_sevi_pk)
        REFERENCES nss.sangha_sevi (sangha_sevi_pk) ON DELETE RESTRICT,

    CONSTRAINT chk_governance_meeting_decision_soft_delete
        CHECK (
            (is_active = TRUE AND deleted_at IS NULL)
            OR
            (is_active = FALSE AND deleted_at IS NOT NULL)
        )
);

-- ── Indexes ─────────────────────────────────────────────

CREATE INDEX IF NOT EXISTS idx_governance_meeting_decision_meeting
    ON nss.governance_meeting_decision (governance_meeting_pk);

-- "Decisions assigned to me" (M-12).
CREATE INDEX IF NOT EXISTS idx_governance_meeting_decision_member
    ON nss.governance_meeting_decision (assigned_to_sangha_sevi_pk)
    WHERE assigned_to_sangha_sevi_pk IS NOT NULL AND is_active = TRUE;
