-- =====================================================
-- NSS ERP
-- Module: Attendance
-- File: 07_event_attendance_guard.sql (idempotent: DROP/CREATE TRIGGER)
-- Not a table - run with run_sql / Invoke-Sql on every build, AFTER
-- ddl/16_programmes_events/13_programmes_events_guards.sql (which defines
-- nss.fn_event_day_matches_event()) and after 06_event_attendance.sql.
-- Version: 1.0 (2026-12-12)
-- Authority: SOL-MOD21-006 §7 (FROZEN 12-12-2026).
--
--   trg_event_attendance_day_guard  BEFORE INSERT OR UPDATE on nss.event_attendance
--     - the row's event_day_pk belongs to the row's own event_pk. One shared
--       function (Programmes & Events owns it; no second copy here).
-- =====================================================

DROP TRIGGER IF EXISTS trg_event_attendance_day_guard ON nss.event_attendance;
CREATE TRIGGER trg_event_attendance_day_guard
    BEFORE INSERT OR UPDATE OF event_pk, event_day_pk ON nss.event_attendance
    FOR EACH ROW EXECUTE FUNCTION nss.fn_event_day_matches_event();
