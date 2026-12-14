-- =====================================================
-- NSS ERP
-- Module: Governance (Tier 6) - meetings
-- File: 18_governance_meeting_history.sql
-- Table: nss.governance_meeting_history
-- Depth: 6 (depends on governance_meeting)
-- Version: 1.0 (2026-12-14)
-- Authority: SOL-GOV-006 (FROZEN 14-12-2026) M-4, M-9, §10 (notices).
-- Owner: NSS_ERP_ADMIN
-- Note: Append-only story of a meeting (the guard file refuses UPDATE and
--       DELETE). Also the source of the members' in-app notices (§10):
--       SCHEDULED / RESCHEDULED / CANCELLED rows. A reschedule, a cancellation
--       and a minutes correction always carry their reason; a minutes
--       correction keeps the earlier text in old_values (M-9).
-- =====================================================

CREATE TABLE IF NOT EXISTS nss.governance_meeting_history
(
    governance_meeting_history_pk UUID PRIMARY KEY
        DEFAULT gen_random_uuid(),

    governance_meeting_pk UUID NOT NULL,

    action VARCHAR(25) NOT NULL,

    from_status VARCHAR(15) NULL,

    to_status VARCHAR(15) NULL,

    -- What changed, before / after: e.g. {"meeting_date": ...}, {"minutes_text": ...}.
    old_values JSONB NULL,

    new_values JSONB NULL,

    reason TEXT NULL,

    -- ── Audit (append-only: created only) ───────────────

    is_active BOOLEAN NOT NULL
        DEFAULT TRUE,

    -- clock_timestamp(): several rows written in one transaction keep their order.
    created_at TIMESTAMPTZ NOT NULL
        DEFAULT clock_timestamp(),

    created_by_sangha_sevi_pk UUID NULL,

    -- ── Constraints ─────────────────────────────────────

    CONSTRAINT chk_governance_meeting_history_action
        CHECK (action IN ('SCHEDULED', 'RESCHEDULED', 'CHANGED', 'CANCELLED', 'HELD',
                          'MINUTES_RECORDED', 'MINUTES_CORRECTED')),

    CONSTRAINT chk_governance_meeting_history_statuses
        CHECK (
            (from_status IS NULL OR from_status IN ('SCHEDULED', 'HELD', 'CANCELLED'))
            AND
            (to_status IS NULL OR to_status IN ('SCHEDULED', 'HELD', 'CANCELLED'))
        ),

    CONSTRAINT chk_governance_meeting_history_reason
        CHECK (action NOT IN ('RESCHEDULED', 'CANCELLED', 'MINUTES_CORRECTED')
               OR (reason IS NOT NULL AND btrim(reason) <> '')),

    CONSTRAINT fk_governance_meeting_history_meeting
        FOREIGN KEY (governance_meeting_pk)
        REFERENCES nss.governance_meeting (governance_meeting_pk) ON DELETE RESTRICT
);

-- ── Indexes ─────────────────────────────────────────────

CREATE INDEX IF NOT EXISTS idx_governance_meeting_history_meeting
    ON nss.governance_meeting_history (governance_meeting_pk, created_at);

-- The notices query: recent SCHEDULED / RESCHEDULED / CANCELLED rows.
CREATE INDEX IF NOT EXISTS idx_governance_meeting_history_notices
    ON nss.governance_meeting_history (created_at DESC)
    WHERE action IN ('SCHEDULED', 'RESCHEDULED', 'CANCELLED');
