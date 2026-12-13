-- =====================================================
-- NSS ERP
-- Module: Programmes & Events (Module #21, Tier 8)
-- File: 01_programmes_events_reference_data_patch.sql (idempotent patch)
-- Version: 1.0 (2026-12-12)
-- Authority: docs/03_Solution/modules/programmes_events/
--            06_programmes_events_owner_decisions.md (SOL-MOD21-006 §4, §6,
--            decisions #8 / #12, answer E; FROZEN 12-12-2026); BR-003, BR-099.
-- =====================================================
-- The Foundation seeds are existence-gated, so this module carries its OWN
-- reference data here, applied with run_sql / Invoke-Sql on every build after
-- the P&E tables, INSERT ... ON CONFLICT DO NOTHING (a re-run never overwrites
-- a value or programme type an admin has since renamed or switched off).
--
-- Adds:
--   id_sequence_master   EVENT (EVT1, EVT2 ...), EVENT_LOCATION (VEN1 ...),
--                        ADVISORY_BOARD_DECISION (ABD1 ...) - unpadded.
--   master_category      EVENT_PARTICIPANT_TYPE
--   master_data          PARTICIPANT, DELEGATE, GUEST, VOLUNTEER (admin-extendable)
--   programme_type       the five BR-003 types + ADVISORY_BOARD_MEETING (the
--                        Advisory Board organization only, system type) +
--                        SPECIAL_EVENT (BR-099). Organizers per decision #6:
--                        Kendra, Sakha Sangha / Sakha Asana, Patha Chakra, the
--                        central Mahila Sangha (MAHILA_SANGHA; a LOCAL Mahila
--                        Sangha is refused by the API - wings come later).
--   No festivals are added (answer E): an event admin adds the festival for
--   their own event from the event form.
-- =====================================================

INSERT INTO nss.id_sequence_master
    (sequence_code, sequence_name, prefix, current_value, padding_length)
VALUES
    ('EVENT',                   'Event ID',                   'EVT', 0, 0),
    ('EVENT_LOCATION',          'Venue ID',                   'VEN', 0, 0),
    ('ADVISORY_BOARD_DECISION', 'Advisory Board Decision ID', 'ABD', 0, 0)
ON CONFLICT DO NOTHING;

INSERT INTO nss.master_category (category_code, category_name, description, display_order)
VALUES
    ('EVENT_PARTICIPANT_TYPE', 'Event Participant Type',
     'How a member takes part in an event; the organizer picks which ones an event takes (SOL-MOD21-006 §6; admin-extendable)', 40)
ON CONFLICT (category_code) DO NOTHING;

INSERT INTO nss.master_data (master_category_pk, value_code, value_name, display_order)
SELECT mc.master_category_pk, v.value_code, v.value_name, v.display_order
FROM nss.master_category mc
JOIN (VALUES
    ('EVENT_PARTICIPANT_TYPE', 'PARTICIPANT', 'Participant', 1),
    ('EVENT_PARTICIPANT_TYPE', 'DELEGATE',    'Delegate',    2),
    ('EVENT_PARTICIPANT_TYPE', 'GUEST',       'Guest',       3),
    ('EVENT_PARTICIPANT_TYPE', 'VOLUNTEER',   'Volunteer',   4)
) AS v (category_code, value_code, value_name, display_order)
  ON v.category_code = mc.category_code
ON CONFLICT (master_category_pk, value_code) DO NOTHING;

INSERT INTO nss.programme_type
    (programme_type_code, programme_type_name, description, allowed_organizer_type_codes, is_annual, is_system)
VALUES
    ('KISHOR_PUJA', 'Kishor Puja',
     'Kishor Puja (BR-003).',
     ARRAY['KENDRA', 'SAKHA_SANGHA', 'SAKHA_ASANA', 'PATHA_CHAKRA', 'MAHILA_SANGHA']::VARCHAR(50)[], TRUE, FALSE),
    ('JANMOUTSABA', 'Janmoutsaba',
     'Janmoutsaba (BR-003).',
     ARRAY['KENDRA', 'SAKHA_SANGHA', 'SAKHA_ASANA', 'PATHA_CHAKRA', 'MAHILA_SANGHA']::VARCHAR(50)[], TRUE, FALSE),
    ('SARADIYA_ALOCHANA_CHAKRA', 'Saradiya Alochana Chakra',
     'Saradiya Alochana Chakra (BR-003).',
     ARRAY['KENDRA', 'SAKHA_SANGHA', 'SAKHA_ASANA', 'PATHA_CHAKRA', 'MAHILA_SANGHA']::VARCHAR(50)[], TRUE, FALSE),
    ('UPBS', 'UPBS',
     'UPBS (BR-003). Its own extension (sessions mapping, BR-018/020/021) comes in a later tier.',
     ARRAY['KENDRA', 'SAKHA_SANGHA', 'SAKHA_ASANA', 'PATHA_CHAKRA', 'MAHILA_SANGHA']::VARCHAR(50)[], TRUE, FALSE),
    ('RASOUTSABA', 'Rasoutsaba',
     'Rasoutsaba (BR-003).',
     ARRAY['KENDRA', 'SAKHA_SANGHA', 'SAKHA_ASANA', 'PATHA_CHAKRA', 'MAHILA_SANGHA']::VARCHAR(50)[], TRUE, FALSE),
    ('SPECIAL_EVENT', 'Special Event',
     'A one-off event that is not a recurring programme (BR-099).',
     ARRAY['KENDRA', 'SAKHA_SANGHA', 'SAKHA_ASANA', 'PATHA_CHAKRA', 'MAHILA_SANGHA']::VARCHAR(50)[], FALSE, FALSE),
    ('ADVISORY_BOARD_MEETING', 'Advisory Board Meeting',
     'A meeting of the Advisory Board, with its minutes and decisions (SOL-MOD21-006 decision #12). Organized by the Advisory Board organization only.',
     ARRAY['ADVISORY_BOARD']::VARCHAR(50)[], FALSE, TRUE)
ON CONFLICT (programme_type_code) DO NOTHING;
