-- =====================================================
-- NSS ERP
-- Module: Bootstrap RBAC
-- File: 13_event_permissions_patch.sql (idempotent patch)
-- Version: 1.0 (2026-12-12) - Programmes & Events (Module #21, Tier 8)
-- Authority: docs/03_Solution/modules/programmes_events/
--            06_programmes_events_owner_decisions.md (SOL-MOD21-006 §3,
--            decision #5 "any type of admin", FROZEN 12-12-2026); BR-043
--            (authorization uses the common RBAC), BR-067 (governance seats
--            are not application roles).
-- =====================================================
-- 01_permission_master.sql and 03_role_permission.sql are existence-gated by
-- 02_build.sh / 02_build.ps1 / render_build.sh, so this single file carries the
-- module's RBAC: applied with run_sql / Invoke-Sql on every build,
-- INSERT ... ON CONFLICT DO NOTHING. Never removes or re-activates anything.
--
-- Permissions (3):  EVENT_VIEW, EVENT_MANAGE, EVENT_CONFIGURE
--
-- Grants (20 rows). Every admin role manages the events of the organizations
-- inside its own admin scope - the grant carries no reach by itself; reads and
-- writes are bounded server-side by admin scope on the event's ORGANIZER:
--   NSS_ERP_ADMIN, NSS_ERP_KENDRA_ADMIN              VIEW + MANAGE + CONFIGURE
--   NSS_ERP_ANCHALIKA_ADMIN, NSS_ERP_ZILLA_ADMIN     VIEW + MANAGE (the Sakhas beneath them;
--                                                    they are not organizers themselves)
--   NSS_ERP_SAKHA_ADMIN, NSS_ERP_PATHA_CHAKRA_ADMIN  VIEW + MANAGE
--   NSS_ERP_KENDRA_MAHILA_SANGHA_ADMIN               VIEW + MANAGE (the central Mahila Sangha)
--   NSS_ERP_ADVISORY_BOARD_ADMIN                     VIEW + MANAGE (Advisory Board meetings)
--   NSS_ERP_AUDITOR, NSS_ERP_REPORT_VIEWER           VIEW
-- Deliberately NOT granted: NSS_ERP_ATTENDANCE_MARKER (weekly Puja only; event
-- markers are named per event, SOL-MOD21-006 §7) and the finance-only roles.
-- A member needs NO permission to see published events, register, or mark
-- attendance at an event they are named for (login only).
-- =====================================================

INSERT INTO nss.permission_master
    (permission_code, permission_name, module_code, description, display_order)
VALUES
    ('EVENT_VIEW',
     'View Programmes & Events',
     'EVENT',
     'See every event, including DRAFT events, its registrations, attendance and markers, for '
     'events whose ORGANIZER falls within the actor''s admin scope. Published events need no '
     'permission: every member sees them.',
     35),
    ('EVENT_MANAGE',
     'Manage Programmes & Events',
     'EVENT',
     'Create, edit, publish, reschedule, cancel, complete, correct and copy events; manage their '
     'days, sessions, participant types, registrations and attendance markers; mark attendance; '
     'add venues; record Advisory Board minutes and decisions - for events whose ORGANIZER falls '
     'within the actor''s admin scope. No President step (SOL-MOD21-006 decision #5).',
     36),
    ('EVENT_CONFIGURE',
     'Configure Programme Types',
     'EVENT',
     'Add, edit and switch off programme types (the reusable definitions events are made from).',
     37)
ON CONFLICT (permission_code) DO NOTHING;

WITH mappings (role_code, permission_code) AS (
    VALUES
    ('NSS_ERP_ADMIN', 'EVENT_VIEW'),
    ('NSS_ERP_ADMIN', 'EVENT_MANAGE'),
    ('NSS_ERP_ADMIN', 'EVENT_CONFIGURE'),
    ('NSS_ERP_KENDRA_ADMIN', 'EVENT_VIEW'),
    ('NSS_ERP_KENDRA_ADMIN', 'EVENT_MANAGE'),
    ('NSS_ERP_KENDRA_ADMIN', 'EVENT_CONFIGURE'),
    ('NSS_ERP_ANCHALIKA_ADMIN', 'EVENT_VIEW'),
    ('NSS_ERP_ANCHALIKA_ADMIN', 'EVENT_MANAGE'),
    ('NSS_ERP_ZILLA_ADMIN', 'EVENT_VIEW'),
    ('NSS_ERP_ZILLA_ADMIN', 'EVENT_MANAGE'),
    ('NSS_ERP_SAKHA_ADMIN', 'EVENT_VIEW'),
    ('NSS_ERP_SAKHA_ADMIN', 'EVENT_MANAGE'),
    ('NSS_ERP_PATHA_CHAKRA_ADMIN', 'EVENT_VIEW'),
    ('NSS_ERP_PATHA_CHAKRA_ADMIN', 'EVENT_MANAGE'),
    ('NSS_ERP_KENDRA_MAHILA_SANGHA_ADMIN', 'EVENT_VIEW'),
    ('NSS_ERP_KENDRA_MAHILA_SANGHA_ADMIN', 'EVENT_MANAGE'),
    ('NSS_ERP_ADVISORY_BOARD_ADMIN', 'EVENT_VIEW'),
    ('NSS_ERP_ADVISORY_BOARD_ADMIN', 'EVENT_MANAGE'),
    ('NSS_ERP_AUDITOR', 'EVENT_VIEW'),
    ('NSS_ERP_REPORT_VIEWER', 'EVENT_VIEW')
)
INSERT INTO nss.role_permission (role_master_pk, permission_master_pk)
SELECT r.role_master_pk, p.permission_master_pk
FROM mappings m
JOIN nss.role_master r       ON r.role_code = m.role_code AND r.is_active = TRUE
JOIN nss.permission_master p ON p.permission_code = m.permission_code AND p.is_active = TRUE
ON CONFLICT (role_master_pk, permission_master_pk) DO NOTHING;
