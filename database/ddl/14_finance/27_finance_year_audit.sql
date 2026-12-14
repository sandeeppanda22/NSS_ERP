-- =====================================================
-- NSS ERP
-- Module: Finance (Tier 12)
-- File: 27_finance_year_audit.sql
-- Table: nss.finance_year_audit
-- Depth: 7 (depends on financial_year, organization, correspondence, governance_meeting_decision)
-- Version: 1.1 (2026-12-14: each step the Bye-Law places in a meeting names the HELD meeting + its decision instead of
--          typed text - SOL-GOV-006 M-17; full rebuild)
-- Authority: NSS Bye-Law Section G (REF-003-G): "The Accounts of the Kendra Sangha shall be audited every year by appointing a
--            qualified Auditor by the Governing Body and the Audit Report shall be placed first before the Governing Body and then
--            in the combined meeting of the Governing Body and the Advisory Board for their approval only after which the same will
--            be placed before the General Body of the Kendra Sangha by the Secretary."; owner request 2026-11-26;
--            SOL-GOV-006 (FROZEN 14-12-2026) M-17 / M-18.
-- Owner: NSS_ERP_ADMIN
-- Note: ONE audit per organization per financial year, for the Kendra and (owner 2026-12-09) the central Mahila Sangha only - no rule is invented
--       for other levels, FIN-BR-044. The Kendra's five recorded facts, never skipped or reordered:
--         APPOINTED (the Governing Body appointed the Auditor: name, optional firm; at a HELD Kendra Governing Body meeting + its decision)
--         -> REPORT_RECEIVED (the Audit Report: reference, date, optional https link - the app has no file upload; not a meeting)
--         -> PLACED_BEFORE_GB (placed before the Governing Body: a HELD Kendra Governing Body meeting + its decision; a numbered letter to
--            the Advisory Board is filed in Correspondence for the combined meeting)
--         -> APPROVED (the combined meeting of the Governing Body and the Advisory Board approved it: a HELD COMBINED meeting + its decision)
--         -> PLACED_BEFORE_GENERAL_BODY (the Secretary placed it before the General Body: a HELD General Body meeting + its decision; final).
--       Each *_on date is the named meeting's date (set by the API). Every *_meeting_pk / *_decision_pk pair is one composite FK onto
--       nss.governance_meeting_decision (governance_meeting_pk, governance_meeting_decision_pk), so the database itself refuses a
--       decision of another meeting; that the meeting is HELD and of the right body is checked by the API (SOL-GOV-006 M-17).
--       The financial year's status does not gate any step (owner 2026-11-26: the audit may run while the year is open, closing
--       or closed). Dates keep that order and are never in the future (also checked in the API).
--       THE CENTRAL MAHILA SANGHA (owner 2026-12-09; Mahila Bye-Law clause 9, REF-MS-9: "The accounts of Sangha shall be audited every year
--       by appointing a qualified auditor and the audit report shall be placed before the Governing Body for final approval only after which
--       the same will be placed before the General Body of the Sangha by the Secretary"): audit_basis = 'MAHILA'. Four recorded facts -
--         APPOINTED (a HELD Mahila Parichalana Mandali meeting) -> REPORT_RECEIVED -> APPROVED (the Governing Body's own final approval:
--         a HELD Mahila Parichalana Mandali meeting) -> PLACED_BEFORE_GENERAL_BODY (a HELD Mahila General Body meeting).
--       There is no Advisory Board and no combined meeting, so the Governing-Body placement columns (gb_*, advisory_correspondence_pk) stay
--       NULL and the status PLACED_BEFORE_GB is never used for it. Every other level has no audit (FIN-BR-044).
-- =====================================================

CREATE TABLE IF NOT EXISTS nss.finance_year_audit
(
    finance_year_audit_pk UUID PRIMARY KEY
        DEFAULT gen_random_uuid(),

    financial_year_pk UUID NOT NULL,

    organization_pk UUID NOT NULL,

    -- Which Bye-Law's audit this is: the Kendra's (Section G) or the central Mahila Sangha's (clause 9).
    audit_basis VARCHAR(10) NOT NULL
        DEFAULT 'KENDRA',

    status VARCHAR(30) NOT NULL
        DEFAULT 'APPOINTED',

    notes TEXT NULL,

    -- 1. The Governing Body's appointment of a qualified Auditor.
    auditor_name VARCHAR(200) NOT NULL,

    auditor_firm VARCHAR(200) NULL,

    appointed_on DATE NOT NULL,

    appointment_meeting_pk UUID NOT NULL,

    appointment_decision_pk UUID NOT NULL,

    -- 2. The Audit Report.
    report_reference VARCHAR(100) NULL,

    report_date DATE NULL,

    report_link VARCHAR(500) NULL,

    -- 3. Placed before the Governing Body; the letter filed to the Advisory Board for the combined meeting.
    gb_placed_on DATE NULL,

    gb_meeting_pk UUID NULL,

    gb_decision_pk UUID NULL,

    advisory_correspondence_pk UUID NULL,

    -- 4. Approved: the combined meeting of the Governing Body and the Advisory Board (Kendra), or the Governing Body (Mahila).
    approved_on DATE NULL,

    approval_meeting_pk UUID NULL,

    approval_decision_pk UUID NULL,

    -- 5. The Secretary placed it before the General Body.
    general_body_on DATE NULL,

    general_body_meeting_pk UUID NULL,

    general_body_decision_pk UUID NULL,

    -- ── Lifecycle / Audit ───────────────────────────────

    is_active BOOLEAN NOT NULL
        DEFAULT TRUE,

    created_at TIMESTAMPTZ NOT NULL
        DEFAULT CURRENT_TIMESTAMP,

    created_by_sangha_sevi_pk UUID NULL,

    updated_at TIMESTAMPTZ NULL,

    updated_by_sangha_sevi_pk UUID NULL,

    deleted_at TIMESTAMPTZ NULL,

    deleted_by_sangha_sevi_pk UUID NULL,

    CONSTRAINT fk_finance_year_audit_year
        FOREIGN KEY (financial_year_pk)
        REFERENCES nss.financial_year (financial_year_pk) ON DELETE RESTRICT,

    CONSTRAINT fk_finance_year_audit_organization
        FOREIGN KEY (organization_pk)
        REFERENCES nss.organization (organization_pk) ON DELETE RESTRICT,

    CONSTRAINT fk_finance_year_audit_letter
        FOREIGN KEY (advisory_correspondence_pk)
        REFERENCES nss.correspondence (correspondence_pk) ON DELETE RESTRICT,

    -- Each step: the decision of THAT meeting (composite FK, SOL-GOV-006 M-17).
    CONSTRAINT fk_finance_year_audit_appointment_decision
        FOREIGN KEY (appointment_meeting_pk, appointment_decision_pk)
        REFERENCES nss.governance_meeting_decision (governance_meeting_pk, governance_meeting_decision_pk) ON DELETE RESTRICT,

    CONSTRAINT fk_finance_year_audit_gb_decision
        FOREIGN KEY (gb_meeting_pk, gb_decision_pk)
        REFERENCES nss.governance_meeting_decision (governance_meeting_pk, governance_meeting_decision_pk) ON DELETE RESTRICT,

    CONSTRAINT fk_finance_year_audit_approval_decision
        FOREIGN KEY (approval_meeting_pk, approval_decision_pk)
        REFERENCES nss.governance_meeting_decision (governance_meeting_pk, governance_meeting_decision_pk) ON DELETE RESTRICT,

    CONSTRAINT fk_finance_year_audit_general_body_decision
        FOREIGN KEY (general_body_meeting_pk, general_body_decision_pk)
        REFERENCES nss.governance_meeting_decision (governance_meeting_pk, governance_meeting_decision_pk) ON DELETE RESTRICT,

    CONSTRAINT chk_finance_year_audit_basis
        CHECK (audit_basis IN ('KENDRA', 'MAHILA')),

    CONSTRAINT chk_finance_year_audit_status
        CHECK (status IN ('APPOINTED', 'REPORT_RECEIVED', 'PLACED_BEFORE_GB', 'APPROVED', 'PLACED_BEFORE_GENERAL_BODY')),

    CONSTRAINT chk_finance_year_audit_appointment
        CHECK (BTRIM(auditor_name) <> ''),

    -- Each step's facts are present from that step on, and absent before it.
    CONSTRAINT chk_finance_year_audit_report
        CHECK (
            (status <> 'APPOINTED'
             AND report_reference IS NOT NULL AND BTRIM(report_reference) <> '' AND report_date IS NOT NULL)
            OR
            (status = 'APPOINTED'
             AND report_reference IS NULL AND report_date IS NULL AND report_link IS NULL)
        ),

    -- The Kendra places the report before the Governing Body first (and a letter goes to the Advisory Board); the Mahila Sangha has no such step.
    CONSTRAINT chk_finance_year_audit_gb
        CHECK (
            (audit_basis = 'KENDRA' AND (
                (status IN ('PLACED_BEFORE_GB', 'APPROVED', 'PLACED_BEFORE_GENERAL_BODY')
                 AND gb_placed_on IS NOT NULL AND gb_meeting_pk IS NOT NULL AND gb_decision_pk IS NOT NULL)
                OR
                (status IN ('APPOINTED', 'REPORT_RECEIVED')
                 AND gb_placed_on IS NULL AND gb_meeting_pk IS NULL AND gb_decision_pk IS NULL
                 AND advisory_correspondence_pk IS NULL)
            ))
            OR
            (audit_basis = 'MAHILA' AND status <> 'PLACED_BEFORE_GB'
             AND gb_placed_on IS NULL AND gb_meeting_pk IS NULL AND gb_decision_pk IS NULL
             AND advisory_correspondence_pk IS NULL)
        ),

    CONSTRAINT chk_finance_year_audit_approval
        CHECK (
            (status IN ('APPROVED', 'PLACED_BEFORE_GENERAL_BODY')
             AND approved_on IS NOT NULL AND approval_meeting_pk IS NOT NULL AND approval_decision_pk IS NOT NULL)
            OR
            (status NOT IN ('APPROVED', 'PLACED_BEFORE_GENERAL_BODY')
             AND approved_on IS NULL AND approval_meeting_pk IS NULL AND approval_decision_pk IS NULL)
        ),

    CONSTRAINT chk_finance_year_audit_general_body
        CHECK (
            (status = 'PLACED_BEFORE_GENERAL_BODY'
             AND general_body_on IS NOT NULL AND general_body_meeting_pk IS NOT NULL AND general_body_decision_pk IS NOT NULL)
            OR
            (status <> 'PLACED_BEFORE_GENERAL_BODY'
             AND general_body_on IS NULL AND general_body_meeting_pk IS NULL AND general_body_decision_pk IS NULL)
        ),

    -- The order of the facts: appointment, report, Governing Body, combined meeting, General Body.
    CONSTRAINT chk_finance_year_audit_order
        CHECK (
            (report_date IS NULL OR report_date >= appointed_on)
            AND (gb_placed_on IS NULL OR report_date IS NULL OR gb_placed_on >= report_date)
            AND (approved_on IS NULL OR gb_placed_on IS NULL OR approved_on >= gb_placed_on)
            AND (approved_on IS NULL OR report_date IS NULL OR approved_on >= report_date)
            AND (general_body_on IS NULL OR approved_on IS NULL OR general_body_on >= approved_on)
        ),

    CONSTRAINT chk_finance_year_audit_soft_delete
        CHECK (
            (is_active = TRUE AND deleted_at IS NULL)
            OR
            (is_active = FALSE AND deleted_at IS NOT NULL)
        )
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_finance_year_audit_year_org
    ON nss.finance_year_audit (financial_year_pk, organization_pk) WHERE is_active = TRUE;
CREATE INDEX IF NOT EXISTS idx_finance_year_audit_organization
    ON nss.finance_year_audit (organization_pk);
CREATE INDEX IF NOT EXISTS idx_finance_year_audit_appointment_meeting
    ON nss.finance_year_audit (appointment_meeting_pk);
