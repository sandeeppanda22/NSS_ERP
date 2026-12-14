-- =====================================================
-- NSS ERP
-- Module: Governance (Tier 6) - meetings
-- File: 05_governance_meeting_reference_data_patch.sql (idempotent patch)
-- Version: 1.0 (2026-12-14)
-- Authority: SOL-GOV-006 (FROZEN 14-12-2026); owner 14-12-2026: "all the numbering should be
--            automated and auto generated in sequence".
-- =====================================================
-- The Governance seeds are existence-gated, so the meeting numbers arrive here,
-- applied with run_sql / Invoke-Sql on every build after the meeting tables,
-- INSERT ... ON CONFLICT DO NOTHING (a re-run never resets a counter).
--
-- Adds (id_sequence_master, unpadded, read only through next_id()):
--   GOVERNANCE_MEETING           GM1, GM2 ...   (a meeting's number)
--   GOVERNANCE_MEETING_DECISION  GMD1, GMD2 ... (a decision's number)
-- =====================================================

INSERT INTO nss.id_sequence_master
    (sequence_code, sequence_name, prefix, current_value, padding_length)
VALUES
    ('GOVERNANCE_MEETING',          'Meeting ID',          'GM',  0, 0),
    ('GOVERNANCE_MEETING_DECISION', 'Meeting Decision ID', 'GMD', 0, 0)
ON CONFLICT DO NOTHING;
