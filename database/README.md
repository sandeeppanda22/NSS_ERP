# database/

Hand-written PostgreSQL DDL and seed data — the schema authority for the NSS ERP.

**DDL Execution Authority:** PostgreSQL role `nss_db_owner`
**Runtime Read:** PostgreSQL role `nss_db_backend` (read-only `SELECT`)
**Runtime Write:** PostgreSQL role `nss_db_writer` (`SELECT` + `INSERT`/`UPDATE` on every `nss.*`
table, no `DELETE`/DDL — Tier 5, see `scripts/05_create_writer_role.sql`)
**Architecture Authority:** SOL-ARCH-010 (DDL Creation Order),
SOL-ARCH-011 (Bootstrap Architecture), module table-design documents

> **Note:** PostgreSQL `nss_db_owner` is the *database-level* role that owns
> tables and executes DDL/seed scripts. It is **not** the ERP application
> role `NSS_ERP_ADMIN` (which is an RBAC role defined in `role_master` and
> enforced by the application layer). See SOL-ARCH-011 §7.2 for the
> full identity distinction.

> **Tier 5 (Authentication + Administration) is released in v0.11.0** (merged to `develop`/`main`). Relative to the last released schema (v0.10.4) it adds `ddl/06_authentication/` (5 tables),
> `ddl/07_administration/` (2 tables), `family_admin` (Family), `darshak_attendance_registration`
> and `credential_sequence_counter` (Membership), and `system_event_log` (Foundation, with
> `fn_audit_trigger()` attached to every other `nss.*` table) — **11 new tables**, plus
> `post_office`, `festival_master`, `festival_calendar_date` (Foundation; all-India geography and
> member-assisted geographic entry) — **14 new tables, 48 in total**; the
> `nss_db_writer` role (`scripts/05_create_writer_role.sql`) and `scripts/06_setup_env.sh`; the
> top-level `scripts/bootstrap_admin.py` + `seed/04_admin/`; and several new triggers
> (Organization address restriction + Kumari/Sevak one-per-Sakha, Family move-transition guard,
> Membership Sakha-only). It also **removes every Tier 4 "verification"/demo seed file**,
> `database/migrations/` and `database/fixes/` entirely (neither folder exists any more; the
> FAM-036 performance indexes now live in the table DDL itself). See `database/seed/README.md`,
> `database/scripts/README.md`, and `docs/PROJECT_DOCUMENTATION.md` → Architecture ("Tier 5").

> **Tier 6 (Governance, Correspondence, Attendance, Sakha re-parent approvals) is merged into `develop` (2026-11-02) and released as `v0.12.0` (2026-11-10; published; the 2026-10-30/31 re-parent, singleton-trigger, Sakha-like-function and RBAC/Advisory-Board patch files are committed).** It adds
> `ddl/08_governance/` (10 tables + `11_governance_immutability.sql` ballot-immutability triggers,
> build Phases 11b/11c with `seed/08_governance/`: 8 body types, 10 positions, 3 NSS-wide bodies),
> two Membership tables (`sakha_local_number_counter`, `membership_change_request`; Phase 7 is now
> 16 tables), `13_darshak_attendance_registration.sql` v1.1 (`initiated_by_sangha_sevi_pk` +
> `request_source`), `02_admin_scope.sql` v1.1 / `role_master` (`ADVISORY_BOARD` scope level), a
> 10th role (`NSS_ERP_ADVISORY_BOARD_ADMIN`, auto-granted at runtime; 8 `role_permission` rows since 2026-10-30), the 11th role `NSS_ERP_ATTENDANCE_MARKER`, and permissions
> `GOVERNANCE_*`, `CORRESPONDENCE_*`, `ATTENDANCE_*`, `GEO_ENTRY_APPROVE` (28 in total) — plus `ddl/09_correspondence/` (5 tables), `ddl/10_attendance/` (4 tables) and
> the Sakha re-parent approval tables `organization_reparent_request`/`_step` (`ddl/02_organization/06`-`07`) — **23 new tables, 71 in total at that merge (79 after Assets & Property and live refresh; 105 on 2026-12-02 incl. Finance; 108 on 2026-12-06 with the 3 User Guide tables)**; also the
> organization singleton trigger (`08_`), `nss.fn_is_sakha_like_org_type()` (`10_`), the `ADVISORY_BOARD` org type + organization patch, and an
> optional local-only demo seed (Phase 15, `RUN_DEMO_SEED`, `seed/demo/`, not in `render_build.sh`).

---

## Execution Order

### Full Build (from scratch)

The build follows the bootstrap sequence defined in SOL-ARCH-011. Prerequisites (superuser)
must complete before the `nss_db_owner` phases. Full walkthrough: `scripts/README.md` and
`docs/03_Solution/architecture/GETTING_STARTED.md`.

```bash
# Prerequisites (PostgreSQL superuser)
psql -U postgres -d postgres -f database/scripts/00_create_database.sql   # DB + 3 roles
psql -U postgres -d nss_erp  -f database/scripts/01_extensions.sql        # extensions + nss schema
./database/scripts/06_setup_env.sh      # sets passwords on all 3 roles, writes api/.env (+ JWT secret)

# Build (as nss_db_owner) — runs pip install, then Phases 0-14 (plus the optional Phase 15 demo seed when `RUN_DEMO_SEED` is set), and calls
# scripts/bootstrap_admin.py as Phase 13 (seeds admin SS1 / Admin@123)
./database/scripts/02_build.sh          # Windows: database\scripts\02_build.ps1
./database/scripts/03_validate.sh       # optional post-build checks (see its known gaps below)

# Run the API from the repository root
python3 -m uvicorn api.main:app --reload --port 8001
```

`02_build.sh` already runs `04_grant_backend.sql` (Phase 9) and `05_create_writer_role.sql`
(Phase 12); running them by hand is only needed if you skip the build script. The API needs
`api/.env` with `DB_NAME`/`DB_USER`/`DB_PASSWORD`/`DB_HOST`/`DB_PORT`, plus
`DB_WRITE_USER`/`DB_WRITE_PASSWORD`/`JWT_SECRET_KEY` for Tier 5 endpoints — `06_setup_env.sh`
generates all of them.

Build phases (authoritative detail in `scripts/README.md`):

| Phase | Content |
|------:|---------|
| 0 | Bootstrap RBAC — 3 tables + seed (11 roles, 28 permissions, 166 mappings incl. the idempotent `04_role_permission_mahila_advisory_board_patch.sql`), then the idempotent `05_assets_property_permissions_patch.sql` (`ASSET_VIEW`/`ASSET_MANAGE` + 12 grants → 30 permissions, 178 mappings), then `06_assets_property_permissions_revoke_patch.sql` (soft-deletes the 4 grants the original 16-row `05` created: Mahila VIEW+MANAGE, Anchalika/Zilla MANAGE), then `07_person_view_sensitive_auditor_revoke_patch.sql` (soft-deletes the Auditor's `PERSON_VIEW_SENSITIVE` grant, GDR-011: 178 rows, 177 active), then the Finance patches `08` (`FINANCE_VIEW`/`_MANAGE`/`_APPROVE`), `09` (`FINANCE_CONFIGURE`), `10` (role `NSS_ERP_SAKHA_TREASURER`), `11` (Finance-administrator roles `NSS_ERP_SAKHA_FINANCE_ADMIN`/`NSS_ERP_KENDRA_FINANCE_ADMIN` and, 2026-12-09, the central Mahila Sangha's `NSS_ERP_MAHILA_FINANCE_ADMIN`/`_VIEWER`) and `12` (soft-deletes the finance grants of the Kendra/Sakha/Patha Chakra/Anchalika/Zilla admin roles) |
| 1 | Foundation DDL — 14 tables (incl. `post_office`, `festival_master`/`festival_calendar_date`) |
| 2 | Foundation seed (incl. all-India PINs, post offices, ~673k `city_village` rows, festival calendar) |
| 3 | Organization DDL — 1 table + address-restriction, Kumari/Sevak/local-Mahila one-per-Sakha (`05_`, extended 2026-12-09), singleton triggers + `fn_is_sakha_like_org_type()` |
| 4 | Organization seed — 3 unique orgs, 56 Sakha PINs, 175 Sakha branches, counter sync, then the idempotent Advisory Board organization patch (`07_`) |
| 5 | Person DDL — 2 tables |
| 6 | Family DDL — 6 tables + move-transition guard trigger + the `family_head_history` audit columns now in `03_family_head_history.sql` (the former patch script `08_…` was removed 2026-12-02) |
| 7 | Membership DDL — 16 tables + Sakha-only trigger + idempotent `19_sakha_local_number_allocator.sql` and `20_home_affiliation_guard.sql` |
| 7b | Foundation audit FKs (`05_membership/16_foundation_audit_fk.sql`) |
| 8 | (reserved — demo seeds removed) |
| 9 | Grant `nss_db_backend` read-only |
| 10 | Authentication DDL — 5 tables + the GDR-009 legacy-member columns/CHECKs now in `03_registration_claim.sql` (the former patch script `06_…` was removed 2026-12-02) |
| 11 | Administration DDL — 2 tables |
| 11b | Governance DDL — 10 tables + ballot-immutability triggers, seat-count limits and nomination re-file index (`08_governance/11`-`13`) |
| 11c | Governance seed — body types, positions, 3 NSS-wide bodies, then the idempotent Sakha Asana governing-body patch (`04_`) |
| 11d | Correspondence DDL — 5 tables (`09_correspondence/`) |
| 11e | Attendance DDL — 4 tables (`10_attendance/`) + idempotent live-register index patch `05_attendance_live_version_index_patch.sql` |
| 11f | Organization re-parent approval DDL — 2 tables (`02_organization/06`-`07`; the former source-role patch `09_` was folded into `07_`) + `membership_status_change_request` (`05_membership/21_`; built here because it FKs `user_account`, so Membership totals 17) + Patha Chakra application / membership — 4 tables (`02_organization/11`-`14`) + guards (`15_`, `run_sql`), owner 2026-12-20, ORG-BR-110..120 |
| 11g | Assets & Property DDL — 7 tables (`11_assets_property/`) + idempotent guard triggers `08_assets_property_guards.sql` + idempotent `09_asset_custodian_org_type_function.sql` (custodian-eligible org types function + `trg_custodianship_custodian_guard`) + idempotent patch `12_…terminal_custody_patch.sql` (GDR-010 §2F, after the reference data; the `belongs_to` and `acquisition_method` columns are in `01_property.sql`/`02_asset.sql`, their former patches removed 2026-12-02) + idempotent reference-data patch (`seed/11_assets_property/01_…_patch.sql`: `PROPERTY`/`ASSET` id sequences, 7 master categories incl. `ACQUISITION_METHOD`, 38 values incl. the `DISPOSED`/`RETIRED` custodianship end reasons) |
| 11h | Live refresh DDL — 1 table `live_change_marker` + sequence `live_change_seq` (`12_live_refresh/01_`, existence-gated) and the idempotent statement-level change-marker triggers on the watched tables (`02_live_change_triggers.sql`, `run_sql` every build; owner decision 2026-11-03). `live_change_marker` is excluded from `fn_audit_trigger()` (Phase 14) |
| 11h2 | Programmes & Events DDL (Tier 8, SOL-MOD21-006 frozen 12-12-2026) — 9 tables (`16_programmes_events/01_`-`09_`) + Attendance's `event_attendance` (`10_attendance/06_`), BEFORE Finance because `financial_scope.event_pk` points at `event`; idempotent guards `16_programmes_events/13_` + `10_attendance/07_` and the reference-data patch `seed/16_programmes_events/01_` (EVT/VEN ids, participant types, 5 programme types). The 10th table, `event_registration` (`12_`), runs at the END of Phase 11i, after the Finance tables it points at. See `ddl/16_programmes_events/README.md` |
| 11h3 | Governance meetings DDL (SOL-GOV-006 frozen 14-12-2026) — 6 tables (`08_governance/14_`-`19_`) + idempotent guards `08_governance/20_` + the GM / GMD number sequences `seed/08_governance/05_`; AFTER Programmes & Events (venue, UPBS event) and BEFORE Finance (the budget and the audit name their meeting + decision). See `ddl/08_governance/README.md` |
| 11i | Finance DDL — 25 tables (`14_finance/` files `01`-`30`, existence-gated; see `ddl/14_finance/README.md`) + the idempotent Finance seed patches `seed/12_finance/01`-`08` (reference data, head templates, disbursement purposes, head approval flags, fund / scope type codes, Sinking Fund reimbursement, approval-rule matrix); the live-refresh trigger file is invoked at the END of this phase |
| 11j | User Guide DDL — 3 tables `guide_topic`, `guide_step`, `guide_faq` (`15_guide/01_`-`03_`, existence-gated) and the English guide content (`seed/15_guide/*.sql`, one file per area, `run_sql` on EVERY build, `ON CONFLICT DO NOTHING` so an administrator's edits survive; owner request 2026-12-04). Runs after the live-refresh triggers (end of Phase 11i) and before Phase 12, so the writer grant and the Phase 14 audit trigger cover the three tables |
| 12 | Grant `nss_db_writer` |
| 13 | Admin bootstrap (`scripts/bootstrap_admin.py`) |
| 13b | Geo attribution backfill of bulk-seeded geography rows |
| 13c | Audit-actor foreign keys — idempotent catalog-driven patch `13_audit_actor_fk/01_audit_actor_fk_patch.sql` (FK on every `*_by_sangha_sevi_pk`, NOT VALID then VALIDATE; see Two-Pass DDL Strategy) |
| 14 | Audit DDL — `system_event_log` + `fn_audit_trigger()` attached to every table |
| 15 | (optional, local dev) demo seed via `RUN_DEMO_SEED` — `seed/demo/nss_demo_seed.sql`, gitignored, not in `render_build.sh` |

### Execution Sequence (all implemented tables)

Sequence numbers (`Seq#`) are the global position from
SOL-ARCH-010. Within the same depth, tables have no mutual FK
dependency and may be created in any order.

| Phase | Module | File | Table | Depth | Seq# |
|------:|--------|------|-------|------:|-----:|
| 0 | Bootstrap | `01_role_master.sql` | `role_master` | 0 | #13 |
| 0 | Bootstrap | `02_permission_master.sql` | `permission_master` | 0 | #14 |
| 0 | Bootstrap | `03_role_permission.sql` | `role_permission` | 1 | #20 |
| 1 | Foundation | `02_master_category.sql` | `master_category` | 0 | #1 |
| 1 | Foundation | `03_system_setting.sql` | `system_setting` | 0 | #2 |
| 1 | Foundation | `04_id_sequence_master.sql` | `id_sequence_master` | 0 | #3 |
| 1 | Foundation | `05_country.sql` | `country` | 0 | #4 |
| 1 | Foundation | `06_document_master.sql` | `document_master` | 0 | #5 |
| 1 | Foundation | `07_field_change_log.sql` | `field_change_log` | 0 | #6 |
| 1 | Foundation | `08_master_data.sql` | `master_data` | 1 | #18 |
| 1 | Foundation | `09_state.sql` | `state` | 1 | #19 |
| 1 | Foundation | `10_district.sql` | `district` | 2 | #26 |
| 1 | Foundation | `12_postal_code.sql` | `postal_code` | 1 | #87 |
| 1 | Foundation | `13_post_office.sql` | `post_office` | 2 | — |
| 1 | Foundation | `11_city_village.sql` | `city_village` | 3 | #32 |
| 1 | Foundation | `16_festival_master.sql` / `17_festival_calendar_date.sql` | `festival_master`, `festival_calendar_date` | 0 / 1 | — |
| 3 | Organization | `03_organization.sql` | `organization` | 1 | #33 |

The Organization row above covers Phase 3's single table; the remaining modules' per-file
Depth/Seq# breakdown lives in their own module READMEs rather than being duplicated here:
- `ddl/02_organization/README.md` (3 tables incl. the re-parent pair, 3 triggers + 1 function)
- `ddl/03_person/README.md` (2 tables: `person`, `person_address`)
- `ddl/04_family/README.md` (6 tables: `family_group`, `family_relationship`,
  `family_head_history`, `family_transition_history`, `family_link`, `family_admin`, plus the
  move-transition guard trigger)
- `ddl/05_membership/README.md` (17 tables, `sangha_sevi` first, plus the Sakha-only trigger)
- `ddl/06_authentication/README.md` (5 tables) and `ddl/07_administration/README.md` (2 tables) —
  Tier 5
- `ddl/08_governance/README.md` (10 tables + immutability triggers) — Tier 6
- `ddl/09_correspondence/README.md` (5 tables, Correspondence Register) — Tier 6
- `ddl/10_attendance/README.md` (4 tables, Weekly Sangha Puja attendance) — Tier 6
- `ddl/11_assets_property/README.md` (7 tables + guard triggers, Assets & Property, Module #22) — Tier 6
- `ddl/12_live_refresh/README.md` (1 table + change-marker triggers) and `ddl/13_audit_actor_fk/README.md` (audit-actor FK patch)
- `ddl/01_foundation/README.md` also documents
  `festival_master`/`festival_calendar_date`, and Phase 14's
  `system_event_log` (15th Foundation table) and `fn_audit_trigger()`

**Total implemented: 130 tables** (distinct `CREATE TABLE` names in `database/ddl/**`, counted 2026-12-20: the 125 below + `event_attendance_response` (Programmes & Events §20, 2026-12-16) + the 4 Patha Chakra tables of `02_organization/11`-`14`, Phase 11f, owner 2026-12-20 - Organization is 7 now) — 3 Bootstrap RBAC + 15 Foundation (12 reference/geography + 2 festival + `system_event_log`) +
3 Organization (`organization` + `organization_reparent_request`/`organization_reparent_step`) + 2 Person + 6 Family + 17 Membership + 5 Authentication + 2 Administration + 16 Governance (10 + 6 meeting tables, Phase 11h3) + 5 Correspondence + 5 Attendance (incl. Tier 8 `event_attendance`) + 7 Assets & Property + 1 Live refresh + 25 Finance (Tier 12, `ddl/14_finance/` files 01-30, Phase 11i; `ddl/14_finance/README.md`) + 3 User Guide (`ddl/15_guide/`, Phase 11j) + 10 Programmes & Events (Tier 8, `ddl/16_programmes_events/`, Phase 11h2)
(`live_change_marker` is the live-refresh one; 2026-12-14: 3+15+3+2+6+17+5+2+16+5+5+7+1+25+3+10 = 125 - the two Advisory Board meeting tables left Programmes & Events and the six Governance meeting tables arrived, SOL-GOV-006; it was 121 on 2026-12-12, 108 before Programmes & Events, 105 on 2026-12-02 before the guide tables). Of those, 11 are Tier 5 additions
(see the banner above), 3 more Foundation tables arrived on the same branch, 16+1 are Tier 6 (10 Governance + 5 Correspondence incl. `correspondence_approval_step` + 2 Membership) 4 are Tier 6 (Attendance) 7 are Assets & Property (Module #22, Tier 6) and 1 is the live-refresh marker; the v0.10.4
baseline was 34.
**Organization type/status moved to Foundation `master_data` — standalone tables retired.**
**Phase 0 seed complete:** `role_master` (11 roles), `permission_master` (28, +2 from the Assets & Property patch = 30), `role_permission`
(166, +12 = 178) are all populated, so `require_permission(...)` checks succeed for roles with mappings.

See module READMEs for per-file details:
- `ddl/00_bootstrap/README.md` / `seed/00_bootstrap/README.md`
- `ddl/01_foundation/README.md` / `seed/01_foundation/README.md`
- `ddl/02_organization/README.md` / `seed/02_organization/README.md`
- `ddl/03_person/README.md` / `seed/03_person/README.md`
- `ddl/04_family/README.md` / `seed/04_family/README.md`
- `ddl/05_membership/README.md` / `seed/05_membership/README.md`
- `ddl/06_authentication/README.md`, `ddl/07_administration/README.md` (no seed folders of their
  own — see `seed/04_admin/README.md`)

---

## Two-Pass DDL Strategy (SOL-ARCH-010 §5, SOL-ARCH-011 §6)

- **Pass 1:** CREATE TABLE statements (files in `ddl/`) — no audit-actor FKs
- **Pass 2:** foreign keys on the `*_by_sangha_sevi_pk` audit-actor columns — implemented
  (owner decision 2026-11-04) as ONE idempotent, catalog-driven patch,
  `ddl/13_audit_actor_fk/01_audit_actor_fk_patch.sql`, build **Phase 13c** (after the admin bootstrap
  and the geo backfill, before the audit trigger; `run_sql`/`Invoke-Sql` on every build; identical in
  `02_build.sh`, `02_build.ps1`, `render_build.sh`). It adds `fk_<table>_<column>` (`FOREIGN KEY ...
  REFERENCES nss.sangha_sevi (sangha_sevi_pk)`) to every such column of every `nss` base table that has
  none yet (columns that already reference `sangha_sevi` keep their own constraint), as `NOT VALID`
  first (new/updated rows are checked at once; existing dangling values cannot break a rebuild) and then
  tries `VALIDATE`, only WARNing and leaving it NOT VALID on dangling data. Not 70 DDL edits: the loop
  picks up any future table/column. `03_validate` WARNs on actor columns without an FK and on FKs still
  NOT VALID; the diagnostic SELECT for dangling values is in `database/scripts/README.md` (Phase 13c).
  `system_event_log.actor_sangha_sevi_pk` is deliberately not covered. Rule for new tables: declare an
  audit-actor column as a plain nullable UUID named `*_by_sangha_sevi_pk`; the patch constrains it.

---

## Directory Structure

```
database/
├── scripts/
│   ├── 00_create_database.sql    Create DB + 3 roles + dblink (superuser, postgres DB)
│   ├── 01_extensions.sql         Install extensions + nss schema (superuser, nss_erp DB)
│   ├── 02_build.sh / .ps1        Full schema build (Phases 0-14, optional 15)
│   ├── 03_validate.sh / .ps1     Post-build validation (partial coverage — see below)
│   ├── 04_grant_backend.sql      Grant nss_db_backend read-only access to nss schema
│   ├── 05_create_writer_role.sql Grant nss_db_writer SELECT + INSERT/UPDATE (no DELETE) on nss.*
│   └── 06_setup_env.sh           Set role passwords + generate api/.env (bash only)
├── ddl/
│   ├── 00_bootstrap/     3 RBAC tables (Depths 0-1)
│   ├── 01_foundation/    15 tables: 14 reference/runtime tables (files 02-13, 16-17, Depths 0-3) +
│   │                     `14_system_event_log.sql` (audit trail, Tier 5); `15_audit_trigger.sql`
│   │                     (`fn_audit_trigger()` attached to every other `nss.*` table) creates
│   │                     no table. (No `01_*` file — extensions moved to scripts/01_extensions.sql)
│   ├── 02_organization/  3 tables (`organization` + re-parent request/step, files 03, 06, 07) + triggers/function
│   │                     (files 04, 05, 08, 10); no 01/02 — type/status masters retired
│   ├── 03_person/        2 tables (`person`, `person_address`); the superseded
│   │                     `01_person_master_tables.sql` stub has been deleted
│   ├── 04_family/        6 tables (incl. `family_admin`) + `07_family_move_transition_guard.sql`
│   ├── 05_membership/    17 tables (`sangha_sevi` first; incl. `darshak_attendance_registration`,
│   │                     `credential_sequence_counter`, `sakha_local_number_counter`, `membership_change_request`, `membership_status_change_request`) + `14_sakha_only_membership_trigger.sql`, `16_foundation_audit_fk.sql` (ALTER only)
│   ├── 06_authentication/ 5 tables: user_account, password_history, registration_claim,
│   │                     password_reset_token, user_session (Tier 5) + GDR-009 legacy-member columns in `03_registration_claim.sql`
│   │                     (idempotent `run_sql` patch, GDR-009: `is_legacy_member`/`darshak_is_legacy_member` + CHECKs)
│   ├── 07_administration/ 2 tables: user_role, admin_scope (Tier 5)
│   ├── 08_governance/    10 tables (bodies, assignments, elections, ballots) + `11_governance_immutability.sql`, `12_governance_seat_limits.sql`, `13_governance_nomination_refile_index.sql` (Tier 6) + 6 meeting tables `14`-`19` + `20_governance_meeting_guards.sql` (SOL-GOV-006, Phase 11h3)
│   ├── 09_correspondence/ 5 tables (Tier 6)
│   ├── 10_attendance/    4 tables: weekly_sangha_puja, weekly_sangha_puja_attendance, attendance_exception, attendance_review (Tier 6) + event_attendance (`06_`, Tier 8, built in Phase 11h2) + its guard `07_`
│   └── 11_assets_property/ 7 tables (property, asset, custodianship, property_statutory_record, maintenance_record, property_document, asset_document) + `08_assets_property_guards.sql` (idempotent lifecycle/history triggers) + `09_asset_custodian_org_type_function.sql` (physical-organization custodian guard) + patches `10`/`11` (columns) and `12` (terminal custody) (Module #22, Tier 6)
│   ├── 12_live_refresh/  1 table (`live_change_marker` + sequence `live_change_seq`) + `02_live_change_triggers.sql` (idempotent, every build; Phase 11h)
│   ├── 13_audit_actor_fk/ `01_audit_actor_fk_patch.sql` — idempotent catalog-driven audit-actor FK patch, no table (Phase 13c)
│   ├── 14_finance/       25 tables (files 01-30; Tier 12, Phase 11i; see its README)
│   ├── 15_guide/         3 tables: guide_topic, guide_step, guide_faq (in-app User Guide, Phase 11j; see its README)
│   └── 16_programmes_events/ 10 tables (files 01-09, 12) + `13_programmes_events_guards.sql` (Tier 8, Phase 11h2; `12_event_registration` after Finance; see its README)
├── seed/
│   ├── 00_bootstrap/     11 roles, 28 permissions, 166 role-permission mappings (+ patches 04, 05 = ASSET_VIEW/ASSET_MANAGE, 30/178, 06 = revoke of 4 withdrawn asset grants, 07 = Auditor Aadhaar revoke, 08-12 = Finance permissions and roles, 13 = EVENT_VIEW/EVENT_MANAGE/EVENT_CONFIGURE + 20 grants)
│   ├── 01_foundation/    reference + bulk geography data (files 01-11b; `09_sakha_postal_codes.sql` runs in Phase 4)
│   ├── 02_organization/  3 unique orgs + 175 real Sakha branches + org-code counter sync + Advisory Board patch (07)
│   ├── 03_person/        no seed data (README only)
│   ├── 04_admin/         one admin superuser, via scripts/bootstrap_admin.py (not plain psql)
│   ├── 04_family/        no seed data (README only)
│   ├── 05_membership/    no seed data (README only)
│   ├── 08_governance/    8 body types, 10 positions, 3 NSS-wide bodies + Sakha Asana governing-body patch (Tier 6) + `05` meeting number sequences GM / GMD (Phase 11h3)
│   ├── 11_assets_property/ idempotent reference-data patch only: `PROPERTY`/`ASSET` id sequences, 7 master categories, 38 master-data values (Module #22)
│   ├── 12_finance/       idempotent Finance patches `01`-`08` (reference data, head templates, purposes, type codes, approval-rule matrix; Phase 11i)
│   ├── 15_guide/         the English User Guide text, one idempotent `run_sql` file per area (Phase 11j; see its README)
│   ├── 16_programmes_events/ idempotent reference-data patch `01` (EVT/VEN ids, participant types, 5 programme types; Phase 11h2)
│   └── demo/             optional local-only demo seed (gitignored; RUN_DEMO_SEED)
│                         (no seed folders for 06_authentication/07_administration)
└── README.md             this file
```

(`04_admin` and `04_family` are two distinct seed folders that happen to share the `04_` prefix:
`04_family` mirrors `ddl/04_family/` and is empty, while `04_admin` is a Tier 5 addition with no
DDL-folder counterpart. Only `04_admin` contains SQL that `02_build.sh` runs.)
There is no `database/migrations/` or `database/fixes/` folder.

---

## Module Implementation Status

| Module | Tables | DDL Status | Next Action |
|--------|-------:|-----------|-------------|
| Bootstrap RBAC | 3 | ✅ IMPLEMENTED, seeded (11 roles / 30 permissions / 178 mappings incl. the Assets & Property patch; plus the Finance patches `08`-`12`: 4 `FINANCE_*` permissions and 3 finance roles `NSS_ERP_SAKHA_TREASURER` / `*_FINANCE_ADMIN`) | — |
| Foundation | 15 | ✅ IMPLEMENTED (12 original/geography incl. `post_office`, 2 festival tables, + `system_event_log`) | — |
| Organization | 3 | ✅ IMPLEMENTED (`organization`; Tier 6: `organization_reparent_request`/`_step`; + 3 triggers, 1 function) | — |
| Person | 2 | ✅ IMPLEMENTED | — |
| Family | 6 | ✅ IMPLEMENTED (`family_admin` Tier 5; + move-transition guard trigger) | — |
| Membership | 17 | ✅ IMPLEMENTED (`darshak_attendance_registration`, `credential_sequence_counter` Tier 5; `sakha_local_number_counter`, `membership_change_request`, `membership_status_change_request` Tier 6 and later; + Sakha-only trigger) | — |
| Authentication | 5 | ✅ Tier 5, released in v0.11.0 | — |
| Administration | 2 (`user_role`/`admin_scope`; the 3 RBAC definition tables live in Bootstrap) | ✅ Tier 5, released in v0.11.0 | — |
| Governance | 10 | ✅ Tier 6, released as `v0.12.0` | — |
| Correspondence | 5 | ✅ Tier 6, released as `v0.12.0` | — |
| Attendance | 4 | ✅ Tier 6, released as `v0.12.0` | Backend tests ran in the owner's DB run (2026-11-04/05) |
| Assets & Property | 7 | 🚧 Module #22 (Tier 6), written 2026-11-02, released as `v0.12.0`; exercised by the owner's full DB run after a rebuild | Review GDR-010 (`Proposed`); open the admin UI in a browser |
| Live refresh | 1 | ✅ `live_change_marker` + sequence + triggers | — |
| Finance | 25 | ✅ Tier 12, on `develop` (files `ddl/14_finance/01`-`30`), unreleased; DB suites partly run (2026-11-20), newest tables only DB-free tested | Full rebuild needed for the approval-rule tables; run the DB suites |
| Heritage | 4 | ⬜ NOT YET | — |

Table counts for the implemented modules above are the actual counts of tables created by their
DDL files (total 125 on 2026-12-14, with Programmes & Events and the Governance meetings). Family (6) and Membership (17) exceed the frozen SOL-ARCH-010 inventory
figures used in earlier planning (3 and 9 respectively) — the implemented slice grew during
design; this is a known SOL-ARCH-010 inventory drift to reconcile in a future governance pass,
not a build error. Modules not listed above have frozen table counts but are further down the
implementation tier order (SOL-ARCH-008).

---

## Naming Convention

- Internal UUID surrogate keys: `<entity>_pk`
- Business/external identifiers: `<entity>_id` for entity identifiers (`person_id`, `organization_id`, `family_group_id`/`family_id`, `sangha_sevi_id`) and `<entity>_code` for Foundation/reference-data codes (`category_code`, `value_code`, `organization_code`); values are unpadded sequence values (`P1`, `SS1`, `SKH1`, `F1`)
- Foreign keys: `fk_<source_table>_<target_concept>`
- Unique constraints: `uq_<table>_<columns>`
- Check constraints: `chk_<table>_<rule>`
- Indexes: `idx_<table>_<columns>`

---

## Scripts

All executable scripts live in `database/scripts/`. Run from the
repository root. `02_build.sh` and `03_validate.sh` (and their `.ps1` twins) accept optional
positional parameters:

```
DB_NAME  (default: nss_erp)
DB_USER  (default: nss_db_owner)
DB_HOST  (default: localhost)
DB_PORT  (default: 5432)
```

### 00_create_database.sql — Database and Role Setup

Run **once** by a PostgreSQL **superuser** (e.g. `postgres`) against the `postgres` database.
Installs `dblink` (for idempotent database creation), creates the `nss_db_owner`, `nss_db_backend`
and `nss_db_writer` roles (LOGIN, NOSUPERUSER, no password), creates the `nss_erp` database owned
by `nss_db_owner`, and grants `CONNECT` on it to `nss_db_backend` and `nss_db_writer`.
Fully idempotent — safe to re-run.

```bash
psql -U postgres -d postgres -f database/scripts/00_create_database.sql
```

**Important:** this creates PostgreSQL-level roles only — set passwords via
`database/scripts/06_setup_env.sh` (which also writes `api/.env`) or manually with
`ALTER ROLE ... PASSWORD '...'`. The ERP application role `NSS_ERP_ADMIN` is a row in
`role_master` (Phase 0 seed) and a separate security boundary (SOL-ARCH-011 §7.2).
`nss_db_owner` is intentionally not a SUPERUSER. The script's internal `dblink_exec` call
hardcodes a local-dev placeholder password for the `postgres` superuser connection it opens back
to itself — change it before running against a shared/non-local environment.

### 01_extensions.sql — PostgreSQL Extensions and `nss` Schema

Run by a PostgreSQL **superuser** against the `nss_erp` database, after
`00_create_database.sql`. Installs the extensions, creates the `nss` schema owned by
`nss_db_owner`, and sets `search_path` to `nss, public` on the database. Idempotent.

```bash
psql -U postgres -d nss_erp -f database/scripts/01_extensions.sql
```

| Extension | Purpose |
|-----------|---------|
| `pgcrypto` | UUID generation (`gen_random_uuid` for PK defaults) |
| `pg_trgm` | Trigram indexes for fuzzy/partial text search |
| `btree_gin` | GIN indexes on non-array scalar types |
| `postgis` | Geospatial types, indexes, and functions (distance, containment) |

### 02_build.sh — Full Schema Build

Runs `pip install -r requirements.txt`, then executes all DDL and seed scripts for the
implemented modules in SOL-ARCH-011 phase order, as `nss_db_owner` (see the phase table under
"Full Build" above and `scripts/README.md` for per-file detail).

```bash
./database/scripts/02_build.sh [DB_NAME] [DB_USER] [DB_HOST] [DB_PORT]
```


Table DDL and seeds are **existence-gated** (`run_ddl`/`run_seed`, deterministic
`to_regclass('nss.<table>')` check; `[EXISTS]`/`[SKIP]` for a table already present — its DDL **and**
seed are skipped, so edited seed rows or altered DDL on an existing table need a full rebuild). All
of `02_build.sh`, `02_build.ps1` (`Invoke-Ddl`/`Invoke-Seed`) and `render_build.sh` have this gate;
the error-text rule below remains the fallback for non-table files. Non-table objects (triggers, functions, grants, FKs) still go through `run_sql`.

Error handling: `set -euo pipefail` and psql `ON_ERROR_STOP=1`. A file whose output contains
`already exists` or `duplicate key value violates unique constraint` is reported `[SKIP]` and the
build continues, so **re-running against an existing database is supported** (idempotent); any
other error aborts immediately. (Phase 13, the admin bootstrap, is the exception — a failure is
counted, the build continues, and the final exit code is 1.) `render_build.sh` at the repository
root mirrors this sequence for Render/Neon (`RUN_DB_BOOTSTRAP` — `true`/`1`/`yes`/`on`, case/whitespace-insensitive; default off — gates only the Phase 13 admin seed) — keep the two in sync.

### 03_validate.sh — Post-Build Validation

Validates the build. **Does NOT execute any DDL or seed scripts** — run `02_build.sh` first.

```bash
./database/scripts/03_validate.sh [DB_NAME] [DB_USER] [DB_HOST] [DB_PORT]
```

| Module | Checks |
|--------|--------|
| Bootstrap RBAC (3 tables) | Existence, `role_master` row minimum, unique `role_code`, `role_permission` FK integrity |
| Foundation (11 tables; not `post_office`/`festival_*`/`system_event_log`) | Existence, row minimums, unique codes, FK integrity, deferred `document_master` columns |
| Organization (1 table) | Existence, row minimum, unique `organization_code`, FK integrity |
| Person (2 tables) | Existence, FK integrity, address FK columns |
| Authentication (5 tables) | Existence, `user_account`/`password_history` key columns, unique `person_pk`, FK integrity |
| Administration (2 tables) | Existence, key columns, FK integrity |

| Attendance (4 tables), Organization re-parent approval (2 tables) | Existence, key columns and FK-orphan checks (no seed, no row minimums) |
| Assets & Property (7 tables) | Existence, 13 key columns, FK-orphan checks, XOR / one-ACTIVE-custodian invariants, guard triggers, `PROPERTY`/`ASSET` sequences, the 7 master categories (incl. `ACQUISITION_METHOD`; `DISPOSED`/`RETIRED` end reasons present), ≥ 4 active `ASSET_MANAGE` and ≥ 8 active `ASSET_VIEW` grants, a FAIL check that the 4 withdrawn grants are not active, the `belongs_to_organization_pk` and `acquisition_method_master_data_pk` columns + FK orphans, the terminal-record insert guard, and a FAIL check that no ACTIVE custodianship remains on a DISPOSED property / RETIRED asset (no row minimums for runtime data) |
| Live refresh (1 table) and audit-actor FKs | `live_change_marker` existence/key columns, `trg_live_change_marker` present, WARN on watched tables without a marker row, FAIL if the marker table is audited; WARN on `*_by_sangha_sevi_pk` columns without an FK to `sangha_sevi` and on FKs still NOT VALID |
| Family (6), Membership (17, incl. `credential_sequence_counter`, `sakha_local_number_counter`, `membership_change_request`, `membership_status_change_request`), `system_event_log` | Existence only (no seed data, no key-column or FK checks) |
| Finance (25 tables, Module 10) | Existence of every Finance table (including `finance_year_closing`, `finance_year_audit`, `finance_transfer_approval_step`, `finance_approval_rule`, `finance_approval_rule_change`), key columns and FK-orphan checks for the newer ones; the initial year, `PAYMENT_METHOD` data and `FINANCE_*` permissions from the idempotent patches |
| User Guide (3 tables, Phase 11j) | Existence, key columns, FK-orphan checks, every active guide topic has at least one step |
| Programmes & Events (10 tables + `event_attendance`, Phase 11h2) | Existence, key columns (incl. `financial_scope.event_pk`), FK-orphan checks (incl. attendance on a day of the same event), the patch-delivered id sequences / participant types / no meeting type (§19) / `EVENT_*` grants / guard triggers |
| Governance meetings (6 tables, Phase 11h3, SOL-GOV-006) | Existence, key columns (incl. the Finance meeting links), FK-orphan checks, a body meeting has its convening body, the `GM` / `GMD` sequences and the six guard triggers |
| Governance (10 tables, Module 8) | Existence for all 10, plus 3 key columns and 3 FK-orphan checks in the `.sh` only (the `.ps1` has the table checks but not the key-column/FK checks); no seed minimums |
| Correspondence (5 tables: `correspondence`, `correspondence_document`, `correspondence_finance_reference`, `correspondence_sequence_counter`, `correspondence_approval_step`) | Existence, key columns, FK-orphan checks, unique `correspondence.reference_number` (no seed). The `correspondence_finance_reference` -> `financial_transaction` FK is deliberately not checked (Finance not built) |

Row-count checks assert `count >= expected` and only WARN when lower; the minimums track the
current seed (`role_master` 11, `permission_master` 33, `role_permission` 192, 162 master_data, 27 master_category, 21 sequences, 5 settings, 179 organizations; `person` 0).
Geography minimums: `state` 112, `district` 780, `postal_code` 17800, `city_village` 673000. The
`.sh` and `.ps1` versions run ~403 check calls in `.sh` vs ~396 in `.ps1` (counted 2026-12-12 as lines starting `check_` / `Check-`; the gap is small differences such as the Governance key-column and FK checks the `.ps1` lacks), including `city_village.district_pk` existence and minimum coverage (Simplified Geography Model).

**Extend this script when new modules are added to `02_build.sh`.**

### 04_grant_backend.sql / 05_create_writer_role.sql / 06_setup_env.sh

- `04_grant_backend.sql` (Phase 9): `USAGE` on `nss` + `SELECT` on all tables (and future tables via
  `ALTER DEFAULT PRIVILEGES`) for `nss_db_backend`.
- `05_create_writer_role.sql` (Phase 12): `USAGE`, `SELECT`, and `INSERT`/`UPDATE` (current and
  future tables) on the whole `nss` schema for `nss_db_writer` — **not** limited to auth/admin
  tables; no `DELETE`, `TRUNCATE`, `REFERENCES`, `TRIGGER`, or DDL.
- `06_setup_env.sh` (superuser, bash only): sets passwords on the 3 roles and writes `api/.env`
  including a random `JWT_SECRET_KEY`.

---

## Superseded Artifacts

`ddl/03_person/01_person_master_tables.sql` and `seed/03_person/01_person_master_tables.sql` were
deleted (2026-10-01; dead code, zero references) — gender/marital_status/address_type live in
Foundation `master_data`. Likewise the Foundation `city_village_postal_code_map` junction table.
