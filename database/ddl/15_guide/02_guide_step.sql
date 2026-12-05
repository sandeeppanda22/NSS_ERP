-- =====================================================
-- NSS ERP
-- Module: User Guide (in-app help for members and admins)
-- File: 02_guide_step.sql
-- Table: guide_step
-- Depth: 2 (FK guide_topic)
-- Authority: SOL-GUIDE-001 (docs/03_Solution/modules/guide/01_user_guide_solution.md)
-- Owner: NSS_ERP_ADMIN
-- =====================================================
-- The numbered steps of one topic. screenshot_file is a file name inside
-- frontend/assets/img/guide/ (NULL = the page shows a "picture coming soon" box).

CREATE TABLE IF NOT EXISTS nss.guide_step
(
    guide_step_pk UUID PRIMARY KEY
        DEFAULT gen_random_uuid(),

    guide_topic_pk UUID NOT NULL
        REFERENCES nss.guide_topic (guide_topic_pk),

    step_no INTEGER NOT NULL,

    step_text TEXT NOT NULL,

    screenshot_file VARCHAR(200) NULL,

    screenshot_alt TEXT NULL,

    created_at TIMESTAMPTZ NOT NULL
        DEFAULT CURRENT_TIMESTAMP,

    created_by_sangha_sevi_pk UUID NULL,

    updated_at TIMESTAMPTZ NULL,

    updated_by_sangha_sevi_pk UUID NULL,

    deleted_at TIMESTAMPTZ NULL,

    is_active BOOLEAN NOT NULL
        DEFAULT TRUE,

    CONSTRAINT uq_guide_step_topic_no
        UNIQUE (guide_topic_pk, step_no),

    CONSTRAINT chk_guide_step_no_positive
        CHECK (step_no > 0),

    CONSTRAINT chk_guide_step_soft_delete
        CHECK
        (
            (is_active = TRUE AND deleted_at IS NULL)
            OR
            (is_active = FALSE AND deleted_at IS NOT NULL)
        )
);
