-- =====================================================
-- NSS ERP
-- Module: Attendance (owner of event attendance records, frozen BR-029)
-- File: 06_event_attendance.sql
-- Table: nss.event_attendance
-- Depth: 4 (depends on event, event_day, sangha_sevi)
-- Version: 1.0 (2026-12-12)
-- Authority: docs/03_Solution/modules/programmes_events/
--            06_programmes_events_owner_decisions.md (SOL-MOD21-006 §7,
--            decision #11 + answer C + follow-up 1, FROZEN 12-12-2026);
--            P&E BR-028/029 (attendance is Attendance-owned and references the
--            event / event day); SOL-EVT-007 Gate F (the weekly Sangha Puja is
--            NOT touched - this table is separate from
--            weekly_sangha_puja_attendance).
-- Owner: NSS_ERP_ADMIN
-- Build order: runs in the Programmes & Events phase, after the P&E tables it
--       points at (the file lives here because Attendance owns the records).
-- Note: Who was PRESENT at an event - either for the WHOLE event
--       (event_day_pk NULL) or for one day (event_day_pk set); both kinds may
--       be used at the same event (owner 12-12-2026: "add event wide mark too
--       including per-day marking"). There is
--       no ABSENT row: "registered but not present" is worked out when the list
--       is shown. ANYONE who attends is recorded, registered or not (walk-ins).
--       A row marked by mistake is soft deleted. created_by_sangha_sevi_pk is
--       the marker. Who may mark and when (the event's named markers or the
--       organizer's admins; from the first day until 7 days after COMPLETED) is
--       enforced in the API. A day, when given, must belong to the event
--       (07_event_attendance_guard.sql).
--       Marking is LIVE like the weekly Puja register (owner 12-12-2026): several
--       markers at once see each other's marks within seconds through the
--       register's own poll, not the general live-refresh feed (this table stays
--       off that feed, like every attendance table).
-- =====================================================

CREATE TABLE IF NOT EXISTS nss.event_attendance
(
    event_attendance_pk UUID PRIMARY KEY
        DEFAULT gen_random_uuid(),

    event_pk UUID NOT NULL,

    -- NULL = present for the whole event; set = present on that day.
    event_day_pk UUID NULL,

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

    CONSTRAINT fk_event_attendance_event
        FOREIGN KEY (event_pk)
        REFERENCES nss.event (event_pk) ON DELETE RESTRICT,

    CONSTRAINT fk_event_attendance_day
        FOREIGN KEY (event_day_pk)
        REFERENCES nss.event_day (event_day_pk) ON DELETE RESTRICT,

    CONSTRAINT fk_event_attendance_member
        FOREIGN KEY (sangha_sevi_pk)
        REFERENCES nss.sangha_sevi (sangha_sevi_pk) ON DELETE RESTRICT,

    CONSTRAINT chk_event_attendance_soft_delete
        CHECK (
            (is_active = TRUE AND deleted_at IS NULL)
            OR
            (is_active = FALSE AND deleted_at IS NOT NULL)
        )
);

-- ── Indexes ─────────────────────────────────────────────

-- A member is present at most once per day ...
CREATE UNIQUE INDEX IF NOT EXISTS uq_event_attendance_live
    ON nss.event_attendance (event_day_pk, sangha_sevi_pk)
    WHERE is_active = TRUE AND event_day_pk IS NOT NULL;

-- ... and has at most one whole-event mark per event.
CREATE UNIQUE INDEX IF NOT EXISTS uq_event_attendance_live_whole_event
    ON nss.event_attendance (event_pk, sangha_sevi_pk)
    WHERE is_active = TRUE AND event_day_pk IS NULL;

CREATE INDEX IF NOT EXISTS idx_event_attendance_event
    ON nss.event_attendance (event_pk) WHERE is_active = TRUE;

-- A member's own event attendance.
CREATE INDEX IF NOT EXISTS idx_event_attendance_member
    ON nss.event_attendance (sangha_sevi_pk) WHERE is_active = TRUE;

-- The live marking register (owner 12-12-2026: event attendance uses the weekly
-- Puja register's live view - GET /attendance/events/{pk}/live, polled with
-- since + ETag, conflict-checked by each row's version). A row's version is its
-- last change; the same expression as idx_wspa_puja_last_change on the weekly
-- register. Removed (soft-deleted) rows are included so a removal is seen too.
CREATE INDEX IF NOT EXISTS idx_event_attendance_last_change
    ON nss.event_attendance
       (event_pk, (GREATEST(created_at, COALESCE(updated_at, created_at))));
