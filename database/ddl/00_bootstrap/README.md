# database/ddl/00_bootstrap/

Bootstrap RBAC DDL — 3 tables (Depths 0–1) per SOL-BOOT-001, SOL-ARCH-011, SOL-ARCH-010.

Authority: SOL-BOOT-001, SOL-ARCH-011, SOL-ARCH-010

## Why this runs before Foundation

`role_master` and `permission_master` have zero FK dependencies on any other table,
so per SOL-ARCH-011 they are created and seeded in a "Phase 0" that runs before
Foundation — resolving the audit-actor circular dependency (audit columns need a
`sangha_sevi` identity that itself depends on Foundation/Organization/Person, which
don't exist yet at this point). Audit-actor FKs (`*_by_sangha_sevi_pk`) on these
tables are deferred to Pass 2, same as every other module.

## DDL Execution Order

| # | File | Table | Depth | Sequence |
|--:|------|-------|------:|:--------:|
| 01 | `01_role_master.sql` | `role_master` | 0 | #13 |
| 02 | `02_permission_master.sql` | `permission_master` | 0 | #14 |
| 03 | `03_role_permission.sql` | `role_permission` | 1 | #20 |

## Ownership

Administration owns all 3 tables
(`docs/03_Solution/modules/administration/05_administration_table_design.md` §2,
Table Ownership Declaration) — "Bootstrap" here describes DDL-execution phasing
only, not a separate module or a change of ownership. Column-level design is
frozen in `docs/03_Solution/modules/administration/06_bootstrap_rbac_table_design.md`
(SOL-BOOT-001).

## Design Notes

- **`role_master.scope_level`** CHECK constraint allows `NSS-WIDE`/`KENDRA`/`ANCHALIKA`/
  `ZILLA`/`SAKHA`/`PATHA_CHAKRA`/`KENDRA_MAHILA_SANGHA`/`ADVISORY_BOARD` (or NULL) — 8 values
  (`ADVISORY_BOARD` added in Tier 6), matching the 10-role catalogue in SOL-ADMIN-004 §8.7
  (7 organizational roles, one per non-`NSS-WIDE` scope level, plus 3 system roles, all three
  explicitly scoped `NSS-WIDE` rather than left NULL); the seed now holds 11 roles (adds
  `NSS_ERP_ADVISORY_BOARD_ADMIN` and `NSS_ERP_ATTENDANCE_MARKER`, a second SAKHA-scoped role).
  `admin_scope.scope_level` (Administration) uses the same 8-value list.
- **`role_permission`** has a reduced audit-column set (no `updated_at`/
  `updated_by_sangha_sevi_pk`) since mappings are never updated in place, only
  soft-deleted and recreated.

## Status

DDL is complete for all 3 tables, and all three are seeded (11 roles, 28 permissions, 166
role-permission mappings; the idempotent `05_assets_property_permissions_patch.sql` adds `ASSET_VIEW`/`ASSET_MANAGE` and 12 grants → 30 / 178; `06_assets_property_permissions_revoke_patch.sql` soft-deletes 4 grants an earlier version of `05` created; `07_person_view_sensitive_auditor_revoke_patch.sql` soft-deletes the Auditor `PERSON_VIEW_SENSITIVE` grant → 178 rows, 177 active; patches `08`-`12` add the `FINANCE_*` permissions and the Treasurer / Finance-administrator roles (incl. the central Mahila Sangha's two, 2026-12-09) and revoke the old admin-role finance grants — 33 permissions / 192 mappings are the `03_validate` minimums) — see `database/seed/00_bootstrap/README.md`. Build phase: Phase 0 of
`database/scripts/02_build.sh`/`.ps1`.
