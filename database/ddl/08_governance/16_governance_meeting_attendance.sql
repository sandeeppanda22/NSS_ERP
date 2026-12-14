-- =====================================================
-- NSS ERP
-- Module: Governance (Tier 6) - meetings
-- File: 16_governance_meeting_attendance.sql
-- Table: nss.governance_meeting_attendance
-- Depth: 6 (depends on governance_meeting, sangha_sevi)
-- Version: 1.0 (2026-12-14)
-- Authority: SOL-GOV-006 (FROZEN 14-12-2026) M-6, M-7, M-15.
-- Owner: NSS_ERP_ADMIN
-- Note: Who was PRESENT at a meeting (no ABSENT row: "a member who was not
--       there" is worked out from the body's seats when the list is shown).
--       Recorded by the convening body's seated Secretary (M-1); for a General
--       Body meeting by member search (M-15). Marked through the same live
--       register as event attendance (expected version = the row's last change,
--       idx below), so a row marked by mistake is soft deleted, never removed.
--       Who may be marked (a seated member of the meeting's body, a General Body
--       member with a valid Parichaya Patra) is checked by the API.
--       created_by_sangha_sevi_pk is the marker.
-- =====================================================

CREATE TABLE IF NOT EXISTS nss.governance_meeting_attendance
(
    governance_meeting_attendance_pk UUID PRIMARY KEY
        DEFAULT gen_random_uuid(),

    governance_meeting_pk UUID NOT NULL,

    sangha_sevi_pk UUID NOT NULL,

    marked_at TIMESTAMPTZ NOT NULL
        DEFAULT CURRENT_TIMESTAMP,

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

    CONSTRAINT fk_governance_meeting_attendance_meeting
        FOREIGN KEY (governance_meeting_pk)
        REFERENCES nss.governance_meeting (governance_meeting_pk) ON DELETE RESTRICT,

    CONSTRAINT fk_governance_meeting_attendance_member
        FOREIGN KEY (sangha_sevi_pk)
        REFERENCES nss.sangha_sevi (sangha_sevi_pk) ON DELETE RESTRICT,

    CONSTRAINT chk_governance_meeting_attendance_soft_delete
        CHECK (
            (is_active = TRUE AND deleted_at IS NULL)
            OR
            (is_active = FALSE AND deleted_at IS NOT NULL)
        )
);

-- ── Indexes ─────────────────────────────────────────────

-- A member is present at most once per meeting.
CREATE UNIQUE INDEX IF NOT EXISTS uq_governance_meeting_attendance_live
    ON nss.governance_meeting_attendance (governance_meeting_pk, sangha_sevi_pk)
    WHERE is_active = TRUE;

-- A member's own meeting attendance.
CREATE INDEX IF NOT EXISTS idx_governance_meeting_attendance_member
    ON nss.governance_meeting_attendance (sangha_sevi_pk) WHERE is_active = TRUE;

-- The live register's "changed since" read (same expression as the event register's).
CREATE INDEX IF NOT EXISTS idx_governance_meeting_attendance_last_change
    ON nss.governance_meeting_attendance
       (governance_meeting_pk, (GREATEST(created_at, COALESCE(updated_at, created_at))));
