-- =====================================================
-- NSS ERP
-- Module: Bootstrap RBAC
-- File: 14_notice_permissions_patch.sql (idempotent patch)
-- Version: 1.0 (2026-12-21) - Notice board (owner request 2026-12-21)
-- Authority: owner answers 2026-12-21: Kendra, Anchalika and Zilla administrators post (Anchalika / Zilla for the
--            Sakhas beneath them) and so do Sakha office bearers for their own Sakha.
-- =====================================================
-- 01_permission_master.sql and 03_role_permission.sql are existence-gated by 02_build.sh / 02_build.ps1 /
-- render_build.sh, so this single file carries the module's RBAC: applied with run_sql / Invoke-Sql on every build,
-- INSERT ... ON CONFLICT DO NOTHING. Never removes or re-activates anything.
--
-- Permission (1):  NOTICE_MANAGE - post, edit, pin, archive and list the notices of organizations inside the actor's
--                  admin scope. The grant carries NO reach by itself: the API bounds the poster to their own admin scope,
--                  and to addressing organizations inside it (Kendra: anyone; an Anchalika / Zilla admin: the Sakhas
--                  beneath; a Sakha admin - which a Sakha's President and Secretary hold by seat (section 63): their own
--                  Sakha). A member needs NO permission to read the notices addressed to them (login only).
--
-- Grants (5 rows): NSS_ERP_ADMIN, NSS_ERP_KENDRA_ADMIN, NSS_ERP_ANCHALIKA_ADMIN, NSS_ERP_ZILLA_ADMIN, NSS_ERP_SAKHA_ADMIN.
-- Deliberately NOT granted: Patha Chakra, Mahila and Advisory Board admins, the Auditor, the Report Viewer and the finance
-- roles (not named by the owner; say so if they should post too).
-- =====================================================

INSERT INTO nss.permission_master
    (permission_code, permission_name, module_code, description, display_order)
VALUES
    ('NOTICE_MANAGE',
     'Manage Notices',
     'NOTICE',
     'Post, edit, pin and archive notices for the organizations inside the actor''s admin scope, and choose which '
     'of those organizations (and the Sakhas beneath them) each notice is addressed to. Members need no permission '
     'to read the notices addressed to them.',
     38)
ON CONFLICT (permission_code) DO NOTHING;

WITH mappings (role_code, permission_code) AS (
    VALUES
    ('NSS_ERP_ADMIN', 'NOTICE_MANAGE'),
    ('NSS_ERP_KENDRA_ADMIN', 'NOTICE_MANAGE'),
    ('NSS_ERP_ANCHALIKA_ADMIN', 'NOTICE_MANAGE'),
    ('NSS_ERP_ZILLA_ADMIN', 'NOTICE_MANAGE'),
    ('NSS_ERP_SAKHA_ADMIN', 'NOTICE_MANAGE')
)
INSERT INTO nss.role_permission (role_master_pk, permission_master_pk)
SELECT r.role_master_pk, p.permission_master_pk
FROM mappings m
JOIN nss.role_master r       ON r.role_code = m.role_code AND r.is_active = TRUE
JOIN nss.permission_master p ON p.permission_code = m.permission_code AND p.is_active = TRUE
ON CONFLICT (role_master_pk, permission_master_pk) DO NOTHING;
