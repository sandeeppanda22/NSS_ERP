-- =====================================================
-- NSS ERP
-- Module: Notice board (owner request 2026-12-21)
-- File: 01_notice_reference_patch.sql (idempotent patch, run_sql on every build)
-- Version: 1.0 (2026-12-21)
-- =====================================================
-- The notice number NTC1, NTC2 ... (unpadded, through next_id()). 03_id_sequence_master.sql is existence-gated, so the
-- new sequence arrives here instead of by editing that seed. ON CONFLICT leaves an advanced counter alone.
-- =====================================================

INSERT INTO nss.id_sequence_master
(
    sequence_code,
    sequence_name,
    prefix,
    current_value,
    padding_length
)
VALUES
(
    'NOTICE',
    'Notice ID',
    'NTC',
    0,
    0
)
ON CONFLICT (sequence_code) DO NOTHING;
