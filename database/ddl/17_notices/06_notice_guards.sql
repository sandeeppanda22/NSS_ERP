-- =====================================================
-- NSS ERP
-- Module: Notice board (owner request 2026-12-21)
-- File: 06_notice_guards.sql (idempotent: run_sql on every build)
-- Depends: 01-05 (all five notice tables)
-- Version: 1.0 (2026-12-21)
--
-- Database backstops for rules the API also enforces (one definition of each number: the constants in
-- api/services/notice_service.py must equal the ones below - parity-tested):
--   1. trg_notice_status_guard        ARCHIVED is final: an archived notice never goes back to PUBLISHED, is never pinned
--                                     again and keeps its title and text (history is never rewritten).
--   2. trg_notice_content_guard       on notice_link / notice_attachment / notice_target: nothing is added to an ARCHIVED
--                                     notice; at most 5 active links and 5 active files per notice.
-- =====================================================

-- ── 1. A notice's status moves one way ───────────────────

CREATE OR REPLACE FUNCTION nss.fn_notice_status_guard()
RETURNS trigger
LANGUAGE plpgsql
AS $fn$
BEGIN
    IF OLD.notice_status = 'ARCHIVED' THEN
        IF NEW.notice_status <> 'ARCHIVED' THEN
            RAISE EXCEPTION 'An archived notice cannot be published again (notice %).', OLD.notice_id
                USING ERRCODE = 'check_violation';
        END IF;
        IF NEW.title IS DISTINCT FROM OLD.title OR NEW.body IS DISTINCT FROM OLD.body THEN
            RAISE EXCEPTION 'An archived notice cannot be edited (notice %).', OLD.notice_id
                USING ERRCODE = 'check_violation';
        END IF;
    END IF;
    RETURN NEW;
END;
$fn$;

DROP TRIGGER IF EXISTS trg_notice_status_guard ON nss.notice;
CREATE TRIGGER trg_notice_status_guard
    BEFORE UPDATE ON nss.notice
    FOR EACH ROW
    EXECUTE FUNCTION nss.fn_notice_status_guard();

-- ── 2. What may be attached to a notice ──────────────────

CREATE OR REPLACE FUNCTION nss.fn_notice_content_guard()
RETURNS trigger
LANGUAGE plpgsql
AS $fn$
DECLARE
    v_status VARCHAR(20);
    v_count  INTEGER;
BEGIN
    SELECT n.notice_status INTO v_status FROM nss.notice n WHERE n.notice_pk = NEW.notice_pk;
    IF v_status = 'ARCHIVED' AND NEW.is_active = TRUE THEN
        RAISE EXCEPTION 'Nothing can be added to an archived notice.' USING ERRCODE = 'check_violation';
    END IF;

    IF NEW.is_active = TRUE AND TG_TABLE_NAME = 'notice_link' THEN
        SELECT COUNT(*) INTO v_count FROM nss.notice_link
        WHERE notice_pk = NEW.notice_pk AND is_active = TRUE AND notice_link_pk <> NEW.notice_link_pk;
        IF v_count >= 5 THEN
            RAISE EXCEPTION 'A notice can carry at most 5 links.' USING ERRCODE = 'check_violation';
        END IF;
    ELSIF NEW.is_active = TRUE AND TG_TABLE_NAME = 'notice_attachment' THEN
        SELECT COUNT(*) INTO v_count FROM nss.notice_attachment
        WHERE notice_pk = NEW.notice_pk AND is_active = TRUE AND notice_attachment_pk <> NEW.notice_attachment_pk;
        IF v_count >= 5 THEN
            RAISE EXCEPTION 'A notice can carry at most 5 files.' USING ERRCODE = 'check_violation';
        END IF;
    END IF;
    RETURN NEW;
END;
$fn$;

DROP TRIGGER IF EXISTS trg_notice_content_guard ON nss.notice_link;
CREATE TRIGGER trg_notice_content_guard
    BEFORE INSERT ON nss.notice_link
    FOR EACH ROW
    EXECUTE FUNCTION nss.fn_notice_content_guard();

DROP TRIGGER IF EXISTS trg_notice_content_guard ON nss.notice_attachment;
CREATE TRIGGER trg_notice_content_guard
    BEFORE INSERT ON nss.notice_attachment
    FOR EACH ROW
    EXECUTE FUNCTION nss.fn_notice_content_guard();

DROP TRIGGER IF EXISTS trg_notice_content_guard ON nss.notice_target;
CREATE TRIGGER trg_notice_content_guard
    BEFORE INSERT ON nss.notice_target
    FOR EACH ROW
    EXECUTE FUNCTION nss.fn_notice_content_guard();
