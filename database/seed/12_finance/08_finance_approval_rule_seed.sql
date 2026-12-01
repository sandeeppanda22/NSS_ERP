-- =====================================================
-- NSS ERP
-- Module: Finance (Tier 12)
-- File: 08_finance_approval_rule_seed.sql (idempotent seed)
-- Version: 2.0 (2026-12-01)
-- Authority: SOL-FIN-006 section 3 (Finance Approval Rules, owner approval 2026-11-30; owner decision 2026-12-01: every module deals only with
--            its own decisions - Finance decides the ORDER of the steps, Governance decides who sits in a seat, who acts on its behalf and
--            which posts a body has).
-- Note: The STARTING approval steps of each organization type (the level defaults). Run with run_sql / Invoke-Sql on every build, AFTER the
--       Finance tables and the governance seed (positions, body types). All-or-nothing PER (organization type, record kind): when ANY
--       default row exists for that pair - current, superseded or switched off - nothing is inserted for it, so a default that was
--       changed in the application (a new version, or a different set of steps) is never put back by a rebuild. An organization's own
--       copy (organization_pk set) is never touched. Source labels follow SOL-FIN-006: SOURCE_DERIVED = the Bye-Law's own words (locked),
--       OWNER_RULE = the owner's rule where the Bye-Law is silent.
--       A seat that is absent or vacant is NOT handled here: the step waits for whoever Governance says acts in that seat (the person
--       named to act on behalf, "acting_position_assignment").
--       Payments have no steps of their own (SOL-FIN-006 section 7); record kinds are ENTRY and TRANSFER.
-- =====================================================

INSERT INTO nss.id_sequence_master (sequence_code, sequence_name, prefix, current_value, padding_length)
VALUES ('FINANCE_APPROVAL_RULE_CHANGE', 'Finance Approval Rule Change Reference', 'FRC', 0, 0)
ON CONFLICT DO NOTHING;

INSERT INTO nss.finance_approval_rule
    (organization_type_master_data_pk, record_kind, step_no, position_code, body_type_master_pk, alone_within_limit,
     source_kind, source_reference, is_locked)
SELECT ot.master_data_pk, k.record_kind, s.step_no, s.position_code, bt.body_type_master_pk, s.alone_within_limit,
       s.source_kind, s.source_reference, (s.source_kind = 'SOURCE_DERIVED')
FROM (VALUES
    -- Sakha Sangha / Sakha Asana: Treasurer (alone inside the Treasurer limit), then the President (owner 2026-11-17, 2026-11-30).
    ('SAKHA_SANGHA',    'SAKHA_GOVERNING_BODY',        1, 'TREASURER', TRUE,  'OWNER_RULE', NULL),
    ('SAKHA_SANGHA',    'SAKHA_GOVERNING_BODY',        2, 'PRESIDENT', FALSE, 'OWNER_RULE', NULL),
    ('SAKHA_ASANA',     'SAKHA_GOVERNING_BODY',        1, 'TREASURER', TRUE,  'OWNER_RULE', NULL),
    ('SAKHA_ASANA',     'SAKHA_GOVERNING_BODY',        2, 'PRESIDENT', FALSE, 'OWNER_RULE', NULL),
    -- Kendra: the funds are operated jointly by the Secretary and the Treasurer (F[b]); the Treasurer is in charge of the funds (C(i)(7)(a)).
    ('KENDRA',          'KENDRA_GOVERNING_BODY',       1, 'TREASURER', FALSE, 'SOURCE_DERIVED', 'NSS Bye-Law F[b] (REF-003-F[b]); Duties of the Treasurer C(i)(7)(a) (REF-003-C(i)(7))'),
    ('KENDRA',          'KENDRA_GOVERNING_BODY',       2, 'SECRETARY', FALSE, 'SOURCE_DERIVED', 'NSS Bye-Law F[b] (REF-003-F[b]): operated jointly by the Secretary and the Treasurer'),
    -- Central Mahila Sangha: operated jointly by the Treasurer and the Secretary (7(ii)).
    ('MAHILA_SANGHA',   'MAHILA_PARICHALANA_MANDALI',  1, 'TREASURER', FALSE, 'SOURCE_DERIVED', 'Mahila Sangha Bye-Law 7(ii) (REF-MS-7(ii)); Duties of Treasurer 6(viii) (REF-MS-6(viii))'),
    ('MAHILA_SANGHA',   'MAHILA_PARICHALANA_MANDALI',  2, 'SECRETARY', FALSE, 'SOURCE_DERIVED', 'Mahila Sangha Bye-Law 7(ii) (REF-MS-7(ii)): operated jointly by the Treasurer and the Secretary'),
    -- Every other level with a Governing Body: the Bye-Law is silent, the owner's rule applies.
    ('ANCHALIKA_SANGHA','ANCHALIKA_GOVERNING_BODY',    1, 'TREASURER', FALSE, 'OWNER_RULE', NULL),
    ('ANCHALIKA_SANGHA','ANCHALIKA_GOVERNING_BODY',    2, 'PRESIDENT', FALSE, 'OWNER_RULE', NULL),
    ('ZILLA_SANGHA',    'ZILLA_GOVERNING_BODY',        1, 'TREASURER', FALSE, 'OWNER_RULE', NULL),
    ('ZILLA_SANGHA',    'ZILLA_GOVERNING_BODY',        2, 'PRESIDENT', FALSE, 'OWNER_RULE', NULL),
    ('PATHA_CHAKRA',    'PATHA_CHAKRA_GOVERNING_BODY', 1, 'TREASURER', FALSE, 'OWNER_RULE', NULL),
    ('PATHA_CHAKRA',    'PATHA_CHAKRA_GOVERNING_BODY', 2, 'PRESIDENT', FALSE, 'OWNER_RULE', NULL),
    ('SEVAK_SANGHA',    'SEVAK_SANGHA_EXECUTIVE',      1, 'TREASURER', FALSE, 'OWNER_RULE', NULL),
    ('SEVAK_SANGHA',    'SEVAK_SANGHA_EXECUTIVE',      2, 'PRESIDENT', FALSE, 'OWNER_RULE', NULL)
) AS s (org_type_code, body_type_code, step_no, position_code, alone_within_limit, source_kind, source_reference)
CROSS JOIN (VALUES ('ENTRY'), ('TRANSFER')) AS k (record_kind)
JOIN nss.master_category mc ON mc.category_code = 'ORGANIZATION_TYPE'
JOIN nss.master_data ot ON ot.master_category_pk = mc.master_category_pk AND ot.value_code = s.org_type_code
JOIN nss.body_type_master bt ON bt.body_type_code = s.body_type_code
WHERE NOT EXISTS (
    SELECT 1 FROM nss.finance_approval_rule r
     WHERE r.organization_pk IS NULL
       AND r.organization_type_master_data_pk = ot.master_data_pk
       AND r.record_kind = k.record_kind
);
