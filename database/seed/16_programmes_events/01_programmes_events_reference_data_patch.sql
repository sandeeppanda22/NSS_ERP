-- =====================================================
-- NSS ERP
-- Module: Programmes & Events (Module #21, Tier 8)
-- File: 01_programmes_events_reference_data_patch.sql (idempotent patch)
-- Version: 1.2 (2026-12-14: owner - a meeting is not an event, SOL-MOD21-006 §19: no Advisory Board Meeting type, no
--          ABD sequence; meetings and their numbers are Governance's, seed/08_governance/05)
-- Earlier: 1.1 (2026-12-13: owner - organizer levels are configurable, none fixed now; Zilla / Anchalika added to the
--          default; Rasoutsaba not seeded; SOL-MOD21-006 §18)
-- Authority: docs/03_Solution/modules/programmes_events/
--            06_programmes_events_owner_decisions.md (SOL-MOD21-006 §4, §6, §18, §19,
--            decision #8, answer E; FROZEN 12-12-2026); BR-003, BR-099.
-- =====================================================
-- The Foundation seeds are existence-gated, so this module carries its OWN
-- reference data here, applied with run_sql / Invoke-Sql on every build after
-- the P&E tables, INSERT ... ON CONFLICT DO NOTHING (a re-run never overwrites
-- a value or programme type an admin has since renamed or switched off).
--
-- Adds:
--   id_sequence_master   EVENT (EVT1, EVT2 ...), EVENT_LOCATION (VEN1 ...) - unpadded.
--   master_category      EVENT_PARTICIPANT_TYPE
--   master_data          PARTICIPANT, DELEGATE, GUEST, VOLUNTEER (admin-extendable)
--   programme_type       Kishor Puja, Janmoutsaba, Saradiya Alochana Chakra, UPBS (BR-003)
--                        and Special Event (BR-099). Rasoutsaba is NOT seeded
--                        (owner 13-12-2026); admins add it as a programme type when needed.
--                        Owner 13-12-2026 (§18): which LEVEL may organize a type is set by
--                        the programme-type administrators later; none is fixed now, so
--                        every type starts open to the Kendra, Sakha Sangha / Sakha Asana,
--                        Anchalika / Zilla Sangha, Patha Chakra and the central Mahila
--                        Sangha (a LOCAL Mahila Sangha is refused by the API - wings come later).
--   No festivals are added (answer E): an event admin adds the festival for
--   their own event from the event form.
-- =====================================================

INSERT INTO nss.id_sequence_master
    (sequence_code, sequence_name, prefix, current_value, padding_length)
VALUES
    ('EVENT',          'Event ID', 'EVT', 0, 0),
    ('EVENT_LOCATION', 'Venue ID', 'VEN', 0, 0)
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

-- Default organizers (§18): the Kendra, every Sakha-like type (from the ONE SQL definition nss.fn_is_sakha_like_org_type() -
-- never a hard-coded Sakha literal, tests/api/test_sakha_asana_parity.py), the Anchalika / Zilla Sangha, the Patha Chakra and
-- the (central) Mahila Sangha. The Advisory Board organizes no event (§18 item 3, §19).
WITH organizers AS (
    SELECT ARRAY['KENDRA']::VARCHAR(50)[]
           || ARRAY(SELECT md.value_code::VARCHAR(50)
                      FROM nss.master_data md JOIN nss.master_category mc ON mc.master_category_pk = md.master_category_pk
                     WHERE mc.category_code = 'ORGANIZATION_TYPE' AND md.is_active = TRUE AND nss.fn_is_sakha_like_org_type(md.value_code)
                     ORDER BY md.display_order)
           || ARRAY['ANCHALIKA_SANGHA', 'ZILLA_SANGHA', 'PATHA_CHAKRA', 'MAHILA_SANGHA']::VARCHAR(50)[] AS codes
)
INSERT INTO nss.programme_type
    (programme_type_code, programme_type_name, description, allowed_organizer_type_codes, is_annual)
SELECT v.code, v.name, v.description, o.codes, v.is_annual
  FROM (VALUES
    ('KISHOR_PUJA', 'Kishor Puja', 'Kishor Puja (BR-003).', TRUE),
    ('JANMOUTSABA', 'Janmoutsaba', 'Janmoutsaba (BR-003).', TRUE),
    ('SARADIYA_ALOCHANA_CHAKRA', 'Saradiya Alochana Chakra', 'Saradiya Alochana Chakra (BR-003).', TRUE),
    ('UPBS', 'UPBS', 'UPBS (BR-003). Its own extension (sessions mapping, BR-018/020/021) comes in a later tier.', TRUE),
    ('SPECIAL_EVENT', 'Special Event', 'A one-off event that is not a recurring programme (BR-099).', FALSE)
  ) AS v (code, name, description, is_annual)
 CROSS JOIN organizers o
ON CONFLICT (programme_type_code) DO NOTHING;

-- The two standing venues (owner 17-12-2026, SOL-MOD21-006 §21): the premises of the Kendra (Satsikhya Mandira, Bhubaneswar) and of
-- Smruti Mandira, Puri. Each is an event_location row naming its organization; the address is read from the organization.
-- Idempotent: an organization that already has an active premises venue is skipped; the VEN numbers come from the same counter
-- next_id() uses, bumped once for the rows added.
WITH wanted AS (
    SELECT o.organization_pk, v.label, ROW_NUMBER() OVER (ORDER BY v.ord) AS rn
      FROM (VALUES ('KENDRA', 'Satsikhya Mandira, Bhubaneswar', 1), ('SMRUTI_MANDIRA', 'Smruti Mandira, Puri', 2)) AS v (type_code, label, ord)
      JOIN nss.master_data md ON md.value_code = v.type_code
      JOIN nss.master_category mc ON mc.master_category_pk = md.master_category_pk AND mc.category_code = 'ORGANIZATION_TYPE'
      JOIN nss.organization o ON o.organization_type_master_data_pk = md.master_data_pk AND o.is_active = TRUE
     WHERE NOT EXISTS (SELECT 1 FROM nss.event_location l WHERE l.organization_pk = o.organization_pk AND l.is_active = TRUE)
),
bumped AS (
    UPDATE nss.id_sequence_master SET current_value = current_value + (SELECT COUNT(*) FROM wanted), updated_at = NOW()
     WHERE sequence_code = 'EVENT_LOCATION' AND EXISTS (SELECT 1 FROM wanted)
    RETURNING prefix, current_value
)
INSERT INTO nss.event_location (location_id, location_name, organization_pk)
SELECT b.prefix || (b.current_value - (SELECT COUNT(*) FROM wanted) + w.rn), w.label, w.organization_pk
  FROM wanted w CROSS JOIN bumped b;
