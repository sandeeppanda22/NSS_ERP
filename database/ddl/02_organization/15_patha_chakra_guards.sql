-- =====================================================
-- NSS ERP
-- Module: Organization (Patha Chakra - application, Parichalak approval, membership)
-- File: 15_patha_chakra_guards.sql (idempotent: CREATE OR REPLACE + DROP/CREATE TRIGGER)
-- Not a table - run with run_sql / Invoke-Sql on every build, after 11..14.
-- Version: 1.0 (2026-12-20)
-- Authority: ORG-BR-110..120 (section 37, APPROVED by the owner 20-12-2026).
--
-- DB-level backstop for the rules the API enforces first:
--
--   nss.fn_patha_chakra_member_guard()  BEFORE INSERT OR UPDATE on nss.patha_chakra_member
--     - the organization is a PATHA_CHAKRA; organization and member never change on a row
--     - status moves only INVITED -> ACTIVE | DECLINED, ACTIVE -> ENDED; DECLINED / ENDED are final
--     - becoming INVITED or ACTIVE needs an active, non-system Sangha Sevi with a VALID Parichaya Patra
--       (status ACTIVE, today - IST - within valid_from .. valid_to): ORG-BR-111
--
--   nss.fn_patha_chakra_application_guard()  BEFORE INSERT OR UPDATE on nss.patha_chakra_application
--     - its organization, when set, is a PATHA_CHAKRA
--     - application_id and kind never change; round_no never goes down
--     - a FOUNDING one starts AWAITING_ACCEPTANCE, a REACTIVATION one starts SENT (its members are the Patha Chakra's own)
--     - status moves only AWAITING_ACCEPTANCE -> SENT | WITHDRAWN, SENT -> APPROVED | REJECTED | WITHDRAWN,
--       REJECTED -> AWAITING_ACCEPTANCE | SENT (changed and sent again, ORG-BR-113) | WITHDRAWN;
--       APPROVED / WITHDRAWN are final
--
--   nss.fn_patha_chakra_history_append_only()  BEFORE UPDATE OR DELETE on nss.patha_chakra_history
--     - the sequential view is never rewritten or removed
--
-- All violations raise ERRCODE check_violation so the global psycopg2.IntegrityError handler maps them to 422.
-- =====================================================

CREATE OR REPLACE FUNCTION nss.fn_patha_chakra_member_guard()
RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    v_today DATE := (NOW() AT TIME ZONE 'Asia/Kolkata')::date;
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM nss.organization o
          JOIN nss.master_data md ON md.master_data_pk = o.organization_type_master_data_pk
         WHERE o.organization_pk = NEW.organization_pk AND md.value_code = 'PATHA_CHAKRA'
    ) THEN
        RAISE EXCEPTION 'Only a Patha Chakra has Patha Chakra members.'
            USING ERRCODE = 'check_violation';
    END IF;

    IF TG_OP = 'UPDATE' THEN
        IF NEW.organization_pk IS DISTINCT FROM OLD.organization_pk OR NEW.sangha_sevi_pk IS DISTINCT FROM OLD.sangha_sevi_pk THEN
            RAISE EXCEPTION 'A Patha Chakra membership never moves to another Patha Chakra or member.'
                USING ERRCODE = 'check_violation';
        END IF;
        IF NEW.member_status IS DISTINCT FROM OLD.member_status AND NOT (
               (OLD.member_status = 'INVITED' AND NEW.member_status IN ('ACTIVE', 'DECLINED'))
            OR (OLD.member_status = 'ACTIVE'  AND NEW.member_status = 'ENDED')
        ) THEN
            RAISE EXCEPTION 'A Patha Chakra membership cannot move from % to %.', OLD.member_status, NEW.member_status
                USING ERRCODE = 'check_violation';
        END IF;
    END IF;

    -- ORG-BR-111: only when the row BECOMES invited / active (an ended row is history and stays as it is).
    IF NEW.member_status IN ('INVITED', 'ACTIVE')
       AND (TG_OP = 'INSERT' OR NEW.member_status IS DISTINCT FROM OLD.member_status) THEN
        IF NOT EXISTS (
            SELECT 1 FROM nss.sangha_sevi ss
             WHERE ss.sangha_sevi_pk = NEW.sangha_sevi_pk AND ss.is_active = TRUE AND ss.is_system_account = FALSE
        ) THEN
            RAISE EXCEPTION 'Only an active Sangha Sevi can be a Patha Chakra member.'
                USING ERRCODE = 'check_violation';
        END IF;
        IF NOT EXISTS (
            SELECT 1 FROM nss.parichaya_patra pp
             WHERE pp.sangha_sevi_pk = NEW.sangha_sevi_pk AND pp.status = 'ACTIVE'
               AND pp.valid_from <= v_today AND pp.valid_to >= v_today
        ) THEN
            RAISE EXCEPTION 'A Patha Chakra member needs a valid Parichaya Patra.'
                USING ERRCODE = 'check_violation';
        END IF;
    END IF;

    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_patha_chakra_member_guard ON nss.patha_chakra_member;
CREATE TRIGGER trg_patha_chakra_member_guard
    BEFORE INSERT OR UPDATE ON nss.patha_chakra_member
    FOR EACH ROW EXECUTE FUNCTION nss.fn_patha_chakra_member_guard();


CREATE OR REPLACE FUNCTION nss.fn_patha_chakra_application_guard()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    IF NEW.organization_pk IS NOT NULL AND NOT EXISTS (
        SELECT 1 FROM nss.organization o
          JOIN nss.master_data md ON md.master_data_pk = o.organization_type_master_data_pk
         WHERE o.organization_pk = NEW.organization_pk AND md.value_code = 'PATHA_CHAKRA'
    ) THEN
        RAISE EXCEPTION 'A Patha Chakra application belongs to a Patha Chakra.'
            USING ERRCODE = 'check_violation';
    END IF;

    IF TG_OP = 'INSERT' THEN
        IF (NEW.application_kind = 'FOUNDING' AND NEW.application_status <> 'AWAITING_ACCEPTANCE')
           OR (NEW.application_kind = 'REACTIVATION' AND NEW.application_status <> 'SENT') THEN
            RAISE EXCEPTION 'A new % application cannot start as %.', lower(NEW.application_kind), NEW.application_status
                USING ERRCODE = 'check_violation';
        END IF;
        RETURN NEW;
    END IF;

    IF NEW.application_id IS DISTINCT FROM OLD.application_id OR NEW.application_kind IS DISTINCT FROM OLD.application_kind THEN
        RAISE EXCEPTION 'A Patha Chakra application''s number and kind never change.'
            USING ERRCODE = 'check_violation';
    END IF;
    IF NEW.round_no < OLD.round_no THEN
        RAISE EXCEPTION 'A Patha Chakra application''s round never goes back.'
            USING ERRCODE = 'check_violation';
    END IF;
    IF NEW.application_status IS DISTINCT FROM OLD.application_status AND NOT (
           (OLD.application_status = 'AWAITING_ACCEPTANCE' AND NEW.application_status IN ('SENT', 'WITHDRAWN'))
        OR (OLD.application_status = 'SENT'     AND NEW.application_status IN ('APPROVED', 'REJECTED', 'WITHDRAWN'))
        OR (OLD.application_status = 'REJECTED' AND NEW.application_status IN ('AWAITING_ACCEPTANCE', 'SENT', 'WITHDRAWN'))
    ) THEN
        RAISE EXCEPTION 'A Patha Chakra application cannot move from % to %.', OLD.application_status, NEW.application_status
            USING ERRCODE = 'check_violation';
    END IF;

    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_patha_chakra_application_guard ON nss.patha_chakra_application;
CREATE TRIGGER trg_patha_chakra_application_guard
    BEFORE INSERT OR UPDATE ON nss.patha_chakra_application
    FOR EACH ROW EXECUTE FUNCTION nss.fn_patha_chakra_application_guard();


CREATE OR REPLACE FUNCTION nss.fn_patha_chakra_history_append_only()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    RAISE EXCEPTION 'Patha Chakra history is never changed or removed.'
        USING ERRCODE = 'check_violation';
END;
$$;

DROP TRIGGER IF EXISTS trg_patha_chakra_history_append_only ON nss.patha_chakra_history;
CREATE TRIGGER trg_patha_chakra_history_append_only
    BEFORE UPDATE OR DELETE ON nss.patha_chakra_history
    FOR EACH ROW EXECUTE FUNCTION nss.fn_patha_chakra_history_append_only();
