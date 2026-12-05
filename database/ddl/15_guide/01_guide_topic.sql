-- =====================================================
-- NSS ERP
-- Module: User Guide (in-app help for members and admins)
-- File: 01_guide_topic.sql
-- Table: guide_topic
-- Depth: 1 (FK permission_master only)
-- Authority: SOL-GUIDE-001 (docs/03_Solution/modules/guide/01_user_guide_solution.md)
-- Owner: NSS_ERP_ADMIN
-- =====================================================
-- One row per guide topic (one screen task, e.g. "Signing in for the first time").
-- audience MEMBER  -> shown to every signed-in user (permission_code NULL).
-- audience ADMIN   -> shown only to a user who holds permission_code (or, when
--                     permission_code is NULL, any user who holds at least one
--                     permission named by an ADMIN topic: the admin intro).
-- Content is data, never hard-coded in the app (owner rule: serve from the DB).

CREATE TABLE IF NOT EXISTS nss.guide_topic
(
    guide_topic_pk UUID PRIMARY KEY
        DEFAULT gen_random_uuid(),

    topic_code VARCHAR(60) NOT NULL,

    audience VARCHAR(10) NOT NULL,

    section_title VARCHAR(120) NOT NULL,

    title VARCHAR(200) NOT NULL,

    summary TEXT NOT NULL,

    permission_code VARCHAR(80) NULL
        REFERENCES nss.permission_master (permission_code),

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

    CONSTRAINT uq_guide_topic_code_language
        UNIQUE (topic_code, language_code),

    CONSTRAINT chk_guide_topic_audience
        CHECK (audience IN ('MEMBER', 'ADMIN')),

    CONSTRAINT chk_guide_topic_member_no_permission
        CHECK (audience <> 'MEMBER' OR permission_code IS NULL),

    CONSTRAINT chk_guide_topic_soft_delete
        CHECK
        (
            (is_active = TRUE AND deleted_at IS NULL)
            OR
            (is_active = FALSE AND deleted_at IS NOT NULL)
        )
);

CREATE INDEX IF NOT EXISTS idx_guide_topic_audience
    ON nss.guide_topic (audience, sort_order);
