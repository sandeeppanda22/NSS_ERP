-- =====================================================
-- NSS ERP
-- Module: Programmes & Events (Module #21, Tier 8)
-- File: 13_programmes_events_guards.sql (idempotent: CREATE OR REPLACE + DROP/CREATE TRIGGER)
-- Not a table - run with run_sql / Invoke-Sql on every build, after 01..09 and 12.
-- Version: 1.1 (2026-12-14: the Advisory Board meeting guard is gone with its table, SOL-MOD21-006 §19)
--          1.2 (2026-12-16: answers to "Will you attend?" change only while the event is PUBLISHED, §20.2.5)
-- Authority: SOL-MOD21-006 §5 (FROZEN 12-12-2026); BR-040/041, BR-080.
--
-- DB-level backstop for the rules the API enforces first:
--
--   nss.fn_event_guard()  BEFORE UPDATE on nss.event
--     - event_id is immutable (permanent business identifier)
--     - status moves only along SOL-MOD21-006 §5.1 / §5.2:
--         DRAFT     -> PUBLISHED | CANCELLED
--         PUBLISHED -> ACTIVE | CANCELLED
--         ACTIVE    -> COMPLETED | CANCELLED | PUBLISHED (a reschedule to a
--                      later start date moves it back)
--       COMPLETED / CANCELLED are final: no status change, and the dates,
--       programme type and organizer never change again (no reopening,
--       decision #4; text corrections stay possible, §5.3)
--
--   nss.fn_event_history_append_only()  BEFORE UPDATE OR DELETE on nss.event_history
--     - history is never rewritten or removed (BR-040, BR-080)
--
--   nss.fn_event_day_matches_event()  BEFORE INSERT OR UPDATE on nss.event_session
--     - a row's event_day_pk (when set) belongs to the row's own event_pk.
--       The same function guards the Attendance-owned nss.event_attendance
--       (ddl/10_attendance/07_event_attendance_guard.sql, run after this file).
--
--   nss.fn_event_attendance_response_guard()  BEFORE INSERT OR UPDATE on nss.event_attendance_response
--     - an answer is given or changed only while its event is PUBLISHED (from the first day the
--       answers are locked, SOL-MOD21-006 §20.2.5; the API also checks the date), and a row never
--       moves to another event or member
--
-- All violations raise ERRCODE check_violation so the global
-- psycopg2.IntegrityError handler maps them to 422 rather than 500.
-- =====================================================

CREATE OR REPLACE FUNCTION nss.fn_event_guard()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    IF NEW.event_pk IS DISTINCT FROM OLD.event_pk
       OR NEW.event_id IS DISTINCT FROM OLD.event_id THEN
        RAISE EXCEPTION 'An event''s identifiers never change.'
            USING ERRCODE = 'check_violation';
    END IF;

    IF OLD.status IN ('COMPLETED', 'CANCELLED') THEN
        IF NEW.status IS DISTINCT FROM OLD.status THEN
            RAISE EXCEPTION 'A % event is final and cannot be reopened.', lower(OLD.status)
                USING ERRCODE = 'check_violation';
        END IF;
        IF NEW.start_date IS DISTINCT FROM OLD.start_date
           OR NEW.end_date IS DISTINCT FROM OLD.end_date
           OR NEW.programme_type_pk IS DISTINCT FROM OLD.programme_type_pk
           OR NEW.organizer_organization_pk IS DISTINCT FROM OLD.organizer_organization_pk THEN
            RAISE EXCEPTION 'A % event''s dates, type and organizer cannot change.', lower(OLD.status)
                USING ERRCODE = 'check_violation';
        END IF;
        RETURN NEW;
    END IF;

    IF NEW.status IS DISTINCT FROM OLD.status AND NOT (
           (OLD.status = 'DRAFT'     AND NEW.status IN ('PUBLISHED', 'CANCELLED'))
        OR (OLD.status = 'PUBLISHED' AND NEW.status IN ('ACTIVE', 'CANCELLED'))
        OR (OLD.status = 'ACTIVE'    AND NEW.status IN ('COMPLETED', 'CANCELLED', 'PUBLISHED'))
    ) THEN
        RAISE EXCEPTION 'An event cannot move from % to %.', OLD.status, NEW.status
            USING ERRCODE = 'check_violation';
    END IF;

    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_event_guard ON nss.event;
CREATE TRIGGER trg_event_guard
    BEFORE UPDATE ON nss.event
    FOR EACH ROW EXECUTE FUNCTION nss.fn_event_guard();


CREATE OR REPLACE FUNCTION nss.fn_event_history_append_only()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    RAISE EXCEPTION 'Event history is never changed or removed.'
        USING ERRCODE = 'check_violation';
END;
$$;

DROP TRIGGER IF EXISTS trg_event_history_append_only ON nss.event_history;
CREATE TRIGGER trg_event_history_append_only
    BEFORE UPDATE OR DELETE ON nss.event_history
    FOR EACH ROW EXECUTE FUNCTION nss.fn_event_history_append_only();


CREATE OR REPLACE FUNCTION nss.fn_event_day_matches_event()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    IF NEW.event_day_pk IS NOT NULL AND NOT EXISTS (
        SELECT 1 FROM nss.event_day d
        WHERE d.event_day_pk = NEW.event_day_pk AND d.event_pk = NEW.event_pk
    ) THEN
        RAISE EXCEPTION 'That day does not belong to this event.'
            USING ERRCODE = 'check_violation';
    END IF;
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_event_session_day_guard ON nss.event_session;
CREATE TRIGGER trg_event_session_day_guard
    BEFORE INSERT OR UPDATE OF event_pk, event_day_pk ON nss.event_session
    FOR EACH ROW EXECUTE FUNCTION nss.fn_event_day_matches_event();


CREATE OR REPLACE FUNCTION nss.fn_event_attendance_response_guard()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    IF TG_OP = 'UPDATE' AND (NEW.event_pk <> OLD.event_pk OR NEW.sangha_sevi_pk <> OLD.sangha_sevi_pk) THEN
        RAISE EXCEPTION 'An answer belongs to one member and one event; it cannot be moved.'
            USING ERRCODE = 'check_violation';
    END IF;
    IF NOT EXISTS (
        SELECT 1 FROM nss.event e
        WHERE e.event_pk = NEW.event_pk AND e.status = 'PUBLISHED' AND e.is_active = TRUE
    ) THEN
        RAISE EXCEPTION 'Answers can be given or changed only before the event begins.'
            USING ERRCODE = 'check_violation';
    END IF;
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_event_attendance_response_guard ON nss.event_attendance_response;
CREATE TRIGGER trg_event_attendance_response_guard
    BEFORE INSERT OR UPDATE ON nss.event_attendance_response
    FOR EACH ROW EXECUTE FUNCTION nss.fn_event_attendance_response_guard();
