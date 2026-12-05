-- =====================================================
-- NSS ERP
-- Module: User Guide (in-app help for members and admins)
-- File: 03_guide_faq.sql
-- Table: guide_faq
-- Depth: 1 (FK permission_master only)
-- Authority: SOL-GUIDE-001 (docs/03_Solution/modules/guide/01_user_guide_solution.md)
-- Owner: NSS_ERP_ADMIN
-- =====================================================
-- Frequently asked questions. Same audience / permission rule as guide_topic.

CREATE TABLE IF NOT EXISTS nss.guide_faq
(
    guide_faq_pk UUID PRIMARY KEY
        DEFAULT gen_random_uuid(),

    faq_code VARCHAR(60) NOT NULL,

    audience VARCHAR(10) NOT NULL,

    permission_code VARCHAR(80) NULL
        REFERENCES nss.permission_master (permission_code),

    question TEXT NOT NULL,

    answer TEXT NOT NULL,

    language_code VARCHAR(5) NOT NULL
        DEFAULT 'en',

    sort_order INTEGER NOT NULL
        DEFAULT 0,

    created_at TIMESTAMPTZ NOT NULL
        DEFAULT CURRENT_TIMESTAMP,

    created_by_sangha_sevi_pk UUID NULL,

    updated_at TIMESTAMPTZ NULL,

    updated_by_sangha_sevi_pk UUID NULL,

    deleted_at TIMESTAMPTZ NULL,

    is_active BOOLEAN NOT NULL
        DEFAULT TRUE,

    CONSTRAINT uq_guide_faq_code_language
        UNIQUE (faq_code, language_code),

    CONSTRAINT chk_guide_faq_audience
        CHECK (audience IN ('MEMBER', 'ADMIN')),

    CONSTRAINT chk_guide_faq_member_no_permission
        CHECK (audience <> 'MEMBER' OR permission_code IS NULL),

    CONSTRAINT chk_guide_faq_soft_delete
        CHECK
        (
            (is_active = TRUE AND deleted_at IS NULL)
            OR
            (is_active = FALSE AND deleted_at IS NOT NULL)
        )
);

CREATE INDEX IF NOT EXISTS idx_guide_faq_audience
    ON nss.guide_faq (audience, sort_order);
