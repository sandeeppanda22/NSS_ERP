-- =====================================================
-- NSS ERP
-- Module: Governance (Tier 6) - meetings
-- File: 20_governance_meeting_guards.sql (idempotent: CREATE OR REPLACE + DROP/CREATE TRIGGER)
-- Not a table - run with run_sql / Invoke-Sql on every build, after 14..19.
-- Version: 1.0 (2026-12-14)
-- Authority: SOL-GOV-006 (FROZEN 14-12-2026) M-4, M-5, M-9, M-11, M-13, M-15.
--
-- DB-level backstop for the rules the API enforces first (the seat checks -
-- who may act - are the API's: they read live Governance seats):
--
--   nss.fn_governance_meeting_guard()  BEFORE INSERT OR UPDATE on nss.governance_meeting
--     - meeting_id, meeting_kind and organization never change
--     - status moves only SCHEDULED -> HELD | CANCELLED (M-4); HELD and CANCELLED are
--       final, and a HELD / CANCELLED meeting's date never changes again
--     - HELD only on or after the meeting date
--     - a linked event is a UPBS event (M-15)
--
--   nss.fn_governance_meeting_body_guard()  BEFORE INSERT OR UPDATE on nss.governance_meeting_body
--     - only a BODY or COMBINED meeting has bodies
--     - a BODY meeting's body is its convening body
--     - a COMBINED meeting is the Kendra Governing Body (convening, C(i)(1)(a)) and
--       the Advisory Board (M-13)
--
--   nss.fn_governance_meeting_record_guard()  BEFORE INSERT on attendance / decision
--     - attendance and decisions belong to a HELD meeting (M-5)
--
--   nss.fn_governance_meeting_decision_guard()  BEFORE UPDATE on nss.governance_meeting_decision
--     - decision_id and meeting never change; a DONE decision is final (M-11)
--
--   nss.fn_governance_meeting_history_append_only()  BEFORE UPDATE OR DELETE on the history
--
-- All violations raise ERRCODE check_violation so the global
-- psycopg2.IntegrityError handler maps them to 422 rather than 500.
-- =====================================================

CREATE OR REPLACE FUNCTION nss.fn_governance_meeting_guard()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    IF NEW.event_pk IS NOT NULL AND (TG_OP = 'INSERT' OR NEW.event_pk IS DISTINCT FROM OLD.event_pk) THEN
        IF NOT EXISTS (
            SELECT 1
            FROM nss.event e
            JOIN nss.programme_type pt ON pt.programme_type_pk = e.programme_type_pk
            WHERE e.event_pk = NEW.event_pk AND pt.programme_type_code = 'UPBS'
        ) THEN
            RAISE EXCEPTION 'A General Body meeting is linked to a UPBS event only.'
                USING ERRCODE = 'check_violation';
        END IF;
    END IF;

    IF TG_OP = 'INSERT' THEN
        IF NEW.status <> 'SCHEDULED' THEN
            RAISE EXCEPTION 'A meeting starts as scheduled.'
                USING ERRCODE = 'check_violation';
        END IF;
        RETURN NEW;
    END IF;

    IF NEW.governance_meeting_pk IS DISTINCT FROM OLD.governance_meeting_pk
       OR NEW.meeting_id IS DISTINCT FROM OLD.meeting_id
       OR NEW.meeting_kind IS DISTINCT FROM OLD.meeting_kind
       OR NEW.organization_pk IS DISTINCT FROM OLD.organization_pk THEN
        RAISE EXCEPTION 'A meeting''s number, kind and organization never change.'
            USING ERRCODE = 'check_violation';
    END IF;

    IF OLD.status IN ('HELD', 'CANCELLED') THEN
        IF NEW.status IS DISTINCT FROM OLD.status THEN
            RAISE EXCEPTION 'A % meeting is final.', lower(OLD.status)
                USING ERRCODE = 'check_violation';
        END IF;
        IF NEW.meeting_date IS DISTINCT FROM OLD.meeting_date THEN
            RAISE EXCEPTION 'The date of a % meeting cannot change.', lower(OLD.status)
                USING ERRCODE = 'check_violation';
        END IF;
        RETURN NEW;
    END IF;

    IF NEW.status IS DISTINCT FROM OLD.status AND NEW.status NOT IN ('HELD', 'CANCELLED') THEN
        RAISE EXCEPTION 'A meeting cannot move from % to %.', OLD.status, NEW.status
            USING ERRCODE = 'check_violation';
    END IF;

    IF NEW.status = 'HELD' AND NEW.meeting_date > CURRENT_DATE THEN
        RAISE EXCEPTION 'A meeting is recorded as held only on or after its date.'
            USING ERRCODE = 'check_violation';
    END IF;

    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_governance_meeting_guard ON nss.governance_meeting;
CREATE TRIGGER trg_governance_meeting_guard
    BEFORE INSERT OR UPDATE ON nss.governance_meeting
    FOR EACH ROW EXECUTE FUNCTION nss.fn_governance_meeting_guard();


CREATE OR REPLACE FUNCTION nss.fn_governance_meeting_body_guard()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    v_kind VARCHAR(25);
    v_type VARCHAR(50);
BEGIN
    SELECT meeting_kind INTO v_kind
      FROM nss.governance_meeting WHERE governance_meeting_pk = NEW.governance_meeting_pk;
    SELECT bt.body_type_code INTO v_type
      FROM nss.body_master b JOIN nss.body_type_master bt ON bt.body_type_master_pk = b.body_type_master_pk
     WHERE b.body_master_pk = NEW.body_master_pk;

    IF v_kind NOT IN ('BODY', 'COMBINED') THEN
        RAISE EXCEPTION 'A General Body meeting is not a meeting of a governance body.'
            USING ERRCODE = 'check_violation';
    END IF;

    IF v_kind = 'BODY' AND NOT NEW.is_convening THEN
        RAISE EXCEPTION 'The body of a meeting is its convening body.'
            USING ERRCODE = 'check_violation';
    END IF;

    IF v_kind = 'COMBINED' AND NOT (
           (v_type = 'KENDRA_GOVERNING_BODY' AND NEW.is_convening)
        OR (v_type = 'ADVISORY_BOARD' AND NOT NEW.is_convening)
    ) THEN
        RAISE EXCEPTION 'A combined meeting is the Kendra Governing Body (convening) and the Advisory Board.'
            USING ERRCODE = 'check_violation';
    END IF;

    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_governance_meeting_body_guard ON nss.governance_meeting_body;
CREATE TRIGGER trg_governance_meeting_body_guard
    BEFORE INSERT OR UPDATE ON nss.governance_meeting_body
    FOR EACH ROW EXECUTE FUNCTION nss.fn_governance_meeting_body_guard();


CREATE OR REPLACE FUNCTION nss.fn_governance_meeting_record_guard()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM nss.governance_meeting m
        WHERE m.governance_meeting_pk = NEW.governance_meeting_pk AND m.status = 'HELD'
    ) THEN
        RAISE EXCEPTION 'Attendance and decisions are recorded for a held meeting only.'
            USING ERRCODE = 'check_violation';
    END IF;
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_governance_meeting_attendance_held ON nss.governance_meeting_attendance;
CREATE TRIGGER trg_governance_meeting_attendance_held
    BEFORE INSERT ON nss.governance_meeting_attendance
    FOR EACH ROW EXECUTE FUNCTION nss.fn_governance_meeting_record_guard();

DROP TRIGGER IF EXISTS trg_governance_meeting_decision_held ON nss.governance_meeting_decision;
CREATE TRIGGER trg_governance_meeting_decision_held
    BEFORE INSERT ON nss.governance_meeting_decision
    FOR EACH ROW EXECUTE FUNCTION nss.fn_governance_meeting_record_guard();


CREATE OR REPLACE FUNCTION nss.fn_governance_meeting_decision_guard()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    IF NEW.decision_id IS DISTINCT FROM OLD.decision_id
       OR NEW.governance_meeting_pk IS DISTINCT FROM OLD.governance_meeting_pk THEN
        RAISE EXCEPTION 'A decision''s number and meeting never change.'
            USING ERRCODE = 'check_violation';
    END IF;
    IF OLD.status = 'DONE' AND (
           NEW.status IS DISTINCT FROM OLD.status
        OR NEW.decision_text IS DISTINCT FROM OLD.decision_text
        OR NEW.assigned_to_sangha_sevi_pk IS DISTINCT FROM OLD.assigned_to_sangha_sevi_pk
        OR NEW.done_on IS DISTINCT FROM OLD.done_on
    ) THEN
        RAISE EXCEPTION 'A done decision is final.'
            USING ERRCODE = 'check_violation';
    END IF;
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_governance_meeting_decision_guard ON nss.governance_meeting_decision;
CREATE TRIGGER trg_governance_meeting_decision_guard
    BEFORE UPDATE ON nss.governance_meeting_decision
    FOR EACH ROW EXECUTE FUNCTION nss.fn_governance_meeting_decision_guard();


CREATE OR REPLACE FUNCTION nss.fn_governance_meeting_history_append_only()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    RAISE EXCEPTION 'Meeting history is never changed or removed.'
        USING ERRCODE = 'check_violation';
END;
$$;

DROP TRIGGER IF EXISTS trg_governance_meeting_history_append_only ON nss.governance_meeting_history;
CREATE TRIGGER trg_governance_meeting_history_append_only
    BEFORE UPDATE OR DELETE ON nss.governance_meeting_history
    FOR EACH ROW EXECUTE FUNCTION nss.fn_governance_meeting_history_append_only();
