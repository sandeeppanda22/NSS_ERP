# NSS ERP — Project Documentation

> Standalone, code-verified reference for the NSS ERP repository. `CLAUDE.md` is the terse
> agent operating memory; `README.md` is the public pitch; per-area detail lives in
> `api/README.md`, `database/README.md`, `frontend/README.md` and `tests/README.md`. Where
> documents disagree with the code, the code wins.

## Overview

NSS ERP is an in-development ERP for **Nilachala Saraswata Sangha (NSS)**, a religious/spiritual
organization. The data model follows NSS's own statutory structure (Kendra → Anchalika/Zilla →
Sakha), its membership identity (Sangha Sevi ID), Family, Governance, Attendance, Correspondence
Assets & Property and Finance (all built), and (designed, not yet built, apart from the central and automatic local Mahila Sangha pieces named below) Mahila/Kumari/Kishor/Sevak Sangha, Heritage and more.

Method: **Constitution First → Governance → Requirements → Solution → Implementation**, and for
delivery **Database First → API First → UI First**, built vertically one tier at a time
(`docs/03_Solution/architecture/IMPLEMENTATION_DEPENDENCY_ORDER.md`, unified Tier 0-13 order).

What exists today:

| Layer | State |
|---|---|
| API (`api/`) | FastAPI + raw `psycopg2`, no ORM. 33 router modules, 463 endpoints (451 `@router.<verb>` decorators in `api/routers/*.py` + the 12 routes `assets_property.py::_register_entity_routes` adds with `add_api_route`, recounted 2026-12-14; includes Programmes & Events: `events.py` 43, 4 event-attendance routes in `attendance.py`, `POST /foundation/festivals`). |
| Database (`database/`) | Hand-written PostgreSQL DDL, 125 tables in schema `nss` (distinct `CREATE TABLE` names in `database/ddl/**`, 2026-12-14: Finance 25, User Guide 3, Programmes & Events 10 + `event_attendance`, Governance meetings 6 — database layer only), no migration tool. |
| Frontend (`frontend/`) | Five static pages (`login`, `register`, `dashboard`, `admin`, `guide`), Tailwind + DaisyUI + Alpine.js, served by the same FastAPI app. |
| Tests (`tests/`) | pytest, real-DB integration tests plus Playwright UI tests (7645 items collected on 2026-12-02: api 4135, db 548, security 1739, ui 1223; not run in this refresh). |
| Docs (`docs/`) | A mature governance and solution-design corpus, well ahead of the code (22 module design folders; only some are implemented). |

Not built: Flutter mobile client, Tiers 7, 9-11, 13 (Heritage, Kumari/Kishor/Sevak,
Mahila, Publications/UPBS, Reports/Backup) (Finance, Tier 12, and Programmes & Events, Tier 8, are built and merged into `develop` but not yet in a tagged release; the Governance meetings (SOL-GOV-006) exist as a database layer only; Assets & Property backend and admin UI are built; the owner has reviewed the redone UI by hand, Playwright runs of the newest screens have not happened). Render.com + Neon.dev
deployment is declared (`render.yaml`, `render_build.sh`, env templates in `deploy/`); the DEV build succeeded on Render + Neon on 2026-11-09 (phases 0-14, 79 tables) and PROD is not yet rebuilt.

### Tier status

| Tier | Scope | Status |
|---:|---|---|
| 0 | Bootstrap RBAC (`role_master`, `permission_master`, `role_permission`) | Released (v0.6.0 line) |
| 1 | Foundation (master data, geography, sequences, settings, festival calendar) | Released v0.7.0 |
| 2 | Organization | Released v0.8.0 |
| 3 | Person | Released v0.9.0 |
| 4 | Family + Membership | Released v0.10.0 (hotfixes v0.10.1-v0.10.3, performance v0.10.4) |
| 5 | Authentication + Administration + Audit | Released v0.11.0 (on `develop` and `main`) |
| 6 | Governance + Correspondence + Membership change requests + Attendance + Sakha re-parent approvals | Merged into `develop` 2026-11-02 (merge `bc6e42f`; 37 commits from `feature/tier6-governance`, incl. the 2026-10-30/31 work: Advisory Board org type, null-org scopes, re-parent workflow, Sakha Asana parity, member address editor, local Sakha ID / legacy numbering, live attendance), **released as `v0.12.0` on 2026-11-10 (pushed and published)**; fix 1 (per-user `/live` rate limit, `api/rate_limit.py`) and fix 2 (adaptive live polling in `attendance-register.js`, `_attRegisterShown()` hooks in `admin.js`/`dashboard.js`, UI tests) are committed |
| 6 (rest) | Assets & Property (Module #22) | **Implemented 2026-11-02, committed 2026-11-03, merged into `develop` 2026-11-09 (`a83e896`)** — 7 tables (`ddl/11_assets_property/`, build Phase 11g), `assets_property.py` (26 endpoints), `ASSET_VIEW`/`ASSET_MANAGE`, 757 backend tests collected (never run against a DB); implementation decisions in GDR-010 (`Proposed`). Admin UI added 2026-11-02: `admin.html` group "Assets & Property" with Properties / Assets tabs, logic in `assets-property.js`, 83 UI source-parsing tests; never opened in a browser. Owner decisions 2026-11-03 (GDR-010 §2E/§2F, uncommitted): optional `ACQUISITION_METHOD` master-data column on `property`/`asset`; DISPOSED/RETIRED END the active custodianship in the same transaction while the last custodian stays on the record (effective custodian = active, else the last ENDED one for a terminal record, used by detail/list/filters/scope checks; `custodian_is_last`/`custodian_ended_at`); patch `12_…terminal_custody_patch.sql` (the `acquisition_method` column is in the table DDL since 2026-12-02); guard `trg_custodianship_terminal_guard`. |
| 7, 9-11, 13 | Heritage, Kumari/Kishor/Sevak (9), Mahila (10), Publications + UPBS, Reports + Backup | Design only |
| 8 | Programmes & Events (Module #21; decisions SOL-MOD21-006 frozen 2026-12-12) | **Built, in `develop` (`e43f72a` DB, `2eaa84f` API, `891b9a4` screens), unreleased, never run against the project DB or opened in a browser.** DB: `ddl/16_programmes_events/` (10 tables) + `ddl/10_attendance/06`-`07` (`event_attendance`), seed `seed/16_programmes_events/`, permissions patch `seed/00_bootstrap/13_event_permissions_patch.sql`. API: `api/routers/events.py` (43 endpoints, `/api/v1/events`), `api/schemas/events.py`, rules in `api/services/event_service.py`, 4 event-attendance routes in `attendance.py`, `POST /foundation/festivals`, Finance event collection. UI: admin sidebar group "Programmes & Events" + member dashboard "Events" tab (`events-admin.js`, `events-member.js`, `event-register.js`). Tests: `tests/api/test_events.py`, `test_event_service.py`, `tests/security/test_events_security.py`, `tests/ui/test_ui_events.py`, `tests/db/test_programmes_events_schema.py`. |
| 8 / 6 | Governance meetings (SOL-GOV-006, frozen 2026-12-14) | **Database layer only** (`f6f7284`): `ddl/08_governance/14`-`20` (6 tables + guards, build Phase 11h3), `seed/08_governance/05`, `tests/db/test_governance_meetings_schema.py`. It REMOVED `advisory_board_meeting` / `advisory_board_decision` from P&E and made `finance_budget` / `finance_year_audit` link a held meeting + decision instead of typed resolution text. **The API and UI have NOT been adapted:** `api/routers/events.py`, `api/schemas/events.py`, `api/services/event_service.py`, the event screens (`admin.html`, `dashboard.html`, `events-admin.js`) and several event tests still reference the removed tables, and `api/services/finance_budget.py` still uses `resolution_reference`. A rebuild from this branch's DDL breaks those until the API follows; there are no governance-meeting endpoints or screens. |
| 12 | Finance (Tier 12): years, scopes, funds, heads, transactions, receipts, payments, transfers, UPI / card collection through the MOCK and Razorpay gateways, member Pranami, the approval chain for entries and transfers with the rules held as data and change-controlled (SOL-FIN-006), PDF receipts, the Bye-Law disbursement controls, the Kendra annual budget (Advisory Board referral, FIN-BR-041) and annual audit (Section G), Sinking Fund reimbursement, per-Sangha year closing | Built; merged into `develop` (`a5950a2`, `8a221ab`) and continued there (`develop` = `feature/tier12-finance`; not yet in a release). 122 endpoints in 11 routers, 25 tables, roles `NSS_ERP_SAKHA_TREASURER` / `*_FINANCE_ADMIN`; open items in `CLAUDE.md` |

`main` = `org/main` = `e4e5a7b` (tag `v0.12.0` = `6827daa`, Tier 6, 2026-11-10), on top of tag `v0.11.0` (= `c8f2c9c`; both tags and their GitHub Releases are published);
Checked 2026-12-14: `main` = `develop` = `personal/main` = `personal/develop` = `2eaa84f` (585 commits; `main` was fast-forwarded locally to `develop`, which holds Finance, the Guide and the P&E database/API layers). **There is no `v0.13.0` tag and no `docs/05_Releases/v0.13.0.md` yet** — the latest release is still `v0.12.0`. `org/main` = `e4e5a7b` is 102 commits behind `main`; `org/develop` = `abd3dc0` is 272 behind `develop`. The checked-out `feature/tier8-programmes-events` = `f6f7284` is 2 commits ahead of `develop` (P&E screens `891b9a4`, Governance meetings database layer `f6f7284`); `feature/tier12-finance` = `f76c9c4` and `feature/guide` are merged into `develop` (merges `bc6e42f` and `a83e896` are in `main`). Release notes: `docs/05_Releases/`. The
owner's last full DB run on record (2026-11-20, Python 3.15) was 55 failed (fixed since, unconfirmed), 5430 passed, 198 skipped, so the backend suites have now run against a real DB; Playwright/browser checks of the newest UI (Assets & Property, Aadhaar, live refresh, audit diagnostics, the x-show fix) have not (see `tests/README.md`). `feature/tier6-governance` was merged into `develop` on 2026-11-09 (`a83e896`: Assets & Property, Aadhaar, live-refresh marker, audit diagnostics, audit-actor FKs, post-DB-run test fixes); the x-show UI fix is committed (`f2610e4`); pending Tier 6 work is listed in `CLAUDE.md` → Open items.

## Architecture

```
Browser
  │
  ▼
Middleware: SlowAPI rate limit → CORS (only if configured) → security headers + CSP (api/middleware.py) → gzip (`GZipMiddleware`, `api/main.py`, outermost)
  │
  ├─ GET /, /login, /register, /dashboard, /admin   api/main.py::_serve_page() → frontend/*.html
  ├─ GET /assets/*                                  StaticFiles → frontend/assets/
  └─ /api/v1/<router>/...                           api/routers/*.py (33 routers)
        │  Depends: get_current_user / require_permission / require_org_in_scope
        │  helpers: api/helpers.py   services: api/services/
        ▼
  psycopg2 pools (api/database.py): read = nss_db_backend (SELECT only), write = nss_db_writer
        ▼
  PostgreSQL schema nss (database/ddl/, search_path = nss, public)
```

### Routers

All mounted in `api/main.py` with the prefix shown. Auth model is **per router**, not uniform.

| Router | Prefix | Endpoints | Gate |
|---|---|---:|---|
| `bootstrap.py` | `/api/v1/bootstrap` | 4 | Unauthenticated (health, roles, permissions) |
| `foundation.py` | `/api/v1/foundation` | 34 (33 + add-only `POST /festivals`, `EVENT_MANAGE`) | `FOUNDATION_VIEW` reads, `FOUNDATION_MANAGE` writes; `/*/propose` needs login + active Sangha Sevi |
| `organization.py` | `/api/v1/organization` | 12 | `ORGANIZATION_VIEW` |
| `person.py` | `/api/v1/person` | 9 | `PERSON_VIEW`; detail + addresses via self-or-permission; address POST/PATCH/DELETE = self or `PERSON_MANAGE` in scope |
| `family.py` | `/api/v1/family` | 16 | Ownership model (`_require_family_view/manage/head`); `FAMILY_VIEW/MANAGE` as admin override |
| `membership.py` | `/api/v1/membership` | 9 | `MEMBERSHIP_VIEW`; detail via self-or-permission |
| `auth.py` | `/api/v1/auth` | 10 | Public login/refresh/forgot/reset; rest need login |
| `admin.py` | `/api/v1/admin` | 33 | `ADMIN_*` / `ORGANIZATION_*` permissions + admin scope |
| `registration.py` | `/api/v1/register` | 13 | Public (reference data incl. `/address-types`, register, lookup-existing, claim) |
| `claim_approval.py` | `/api/v1/admin/claims` | 5 | Permission + admin scope |
| `audit.py` | `/api/v1/audit` | 5 (`/change-log`, `/events`, `/events/facets`, `/events/{pk}`, `/live-change-markers`) | `AUDIT_VIEW` (read pool) |
| `geo_approval.py` | `/api/v1/admin/geo-entries` | 4 | `FOUNDATION_MANAGE` + admin scope |
| `governance.py` | `/api/v1/governance` | 56 | `GOVERNANCE_VIEW/MANAGE` + org scope; `/public/*`, open-for-voting and `votes/self` need login only |
| `membership_change_request.py` | `/api/v1/membership/change-requests` | 5 | Member-initiated Sakha Transfer / Apply for Darshak |
| `correspondence.py` | `/api/v1/correspondence` | 19 | `CORRESPONDENCE_VIEW/MANAGE` + org scope; member-facing and approval-step endpoints |
| `attendance.py` | `/api/v1/attendance` | 26 (22 + 4 event-attendance: `/events/{pk}/register\|live\|marks\|member-lookup`) | `ATTENDANCE_VIEW/MANAGE` + scope; review actions gated by live Secretary/President seat |
| `org_reparent.py` | `/api/v1/org-reparent` | 4 | login-only; Sakha re-parent approvals decided by live President seat (no admin override) |
| `assets_property.py` | `/api/v1/assets-property` | 26 | `ASSET_VIEW/MANAGE` + admin scope on the record's EFFECTIVE custodian organization (the active one, or the last one for a DISPOSED/RETIRED record — the terminal transition ENDs the custodianship in the same transaction, GDR-010 §2F) (`ASSET_MANAGE`: Admin/Kendra/Sakha/Patha Chakra; Anchalika/Zilla view-only; Mahila none); records with no effective custodian global-authority only; transfer needs scope over both organizations; custodian must be a physical organization (422 otherwise); optional informational `belongs_to_organization_pk` and `acquisition_method_code` (master data `ACQUISITION_METHOD`, GDR-010 §2E); responses add `custodian_is_last`/`custodian_ended_at`; lists accept `include_sub_organizations`, `belongs_to_organization_pk` and `acquisition_method_code`; no member/public exposure |
| `events.py` | `/api/v1/events` | 43 | Programmes & Events (Module #21): members (login + active Sangha Sevi) see published events and register; `EVENT_VIEW`/`EVENT_MANAGE` + admin scope on the event's organizer for drafts and management; `EVENT_CONFIGURE` for programme types. Rules in `api/services/event_service.py`. Its minutes/decisions code still reads the removed `advisory_board_*` tables (see Tier status) |
| `guide.py` | `/api/v1/guide` | 1 | login only; in-app User Guide read from `guide_topic`/`guide_step`/`guide_faq`, filtered on the server (MEMBER rows for all, ADMIN topics only where the caller holds the topic's `permission_code`); page `frontend/guide.html` at `/guide`, logic `frontend/assets/js/guide.js`, build Phase 11j (`database/ddl/15_guide/`, `database/seed/15_guide/`) |
| `membership_status.py` | `/api/v1/membership-status` | 6 | login; Membership status change requests filed by a Governing Body member / admin in scope, decided by seat (`membership_status_service.py`) |
| `finance.py` + `finance_setup.py` + `finance_upi.py` + `finance_authority.py` | `/api/v1/finance` | 31 + 17 + 15 + 6 | `FINANCE_VIEW/MANAGE/APPROVE/CONFIGURE` + admin scope on the scope's organization; member `my-pranami/*` login only; Bye-Law disbursement authority by live seat |
| `finance_approval.py` + `finance_approval_rules.py` | `/api/v1/finance` | 13 + 10 | approving an entry / transfer and deciding a rule change are login-only and decided by the live governing-body SEAT (never a permission or `NSS_ERP_ADMIN`); the rule rows are `finance_approval_rule` (SOL-FIN-006) |
| `finance_receipt_pdf.py`, `finance_budget.py`, `finance_sinking.py`, `finance_closing.py`, `finance_audit.py` | `/api/v1/finance` | 3, 10, 7, 2, 8 | PDF receipts; Kendra annual budget (and a Sakha's or the central Mahila Sangha's plan); Sinking Fund reimbursement (Kendra side); closing the year Sangha by Sangha; annual audit (Kendra; central Mahila Sangha) |

Endpoint-level contract: `docs/03_Solution/api/API_CONTRACT.md`. Per-file layer reference:
`api/README.md`, `api/routers/README.md`, `api/services/README.md`.

### Layers inside `api/`

- **Routers → schemas (`api/schemas/`, Pydantic) → raw parameterized SQL.** Shared logic lives in
  `api/helpers.py` (standing rule: no duplicate SQL/Python/UI logic; check it first).
- **Services (`api/services/`):** `family_graph.py` (BFS kinship graph), `family_majority.py`,
  `family_membership.py`, `person_scope.py`, `auth_service.py` (Argon2 + JWT),
  `rbac_service.py` (`UserContext`, permission and admin-scope loading, §63 composite grants),
  `event_service.py` (Programmes & Events rules: statuses, start-by-itself, reschedule, registration, marking window, organizer rule), `seat_service.py` (live office-seat lookups incl. acting cover; shared by Correspondence and re-parent),
  `org_reparent_service.py` (Sakha re-parent chain), `membership_status_service.py`, and the Finance rules (one module per area: `finance_approval.py`, `finance_rules.py` (reads `finance_approval_rule`), `finance_rule_change.py` (how a rule may change), `finance_authority.py`, `finance_contribution.py`, `finance_budget.py`, `finance_sinking.py`, `finance_year_closing.py`, `finance_audit.py`, `upi_gateway.py`, `receipt_pdf.py` + `simple_pdf.py`); see `api/services/README.md`.
- **Dependencies (`api/dependencies/`):** `auth.py` (`get_current_user`, auditing
  `get_write_connection`) and `rbac.py` (`require_permission`, `require_any_permission`,
  `require_self_or_permission`).
- **Cross-cutting:** `config.py` (`Settings`), `database.py` (pools), `middleware.py`,
  `error_handlers.py`.

### Two DB pools and the audit actor

`api/database.py::get_connection` uses `nss_db_backend` (SELECT-only) for reads;
`get_write_connection` uses `nss_db_writer` (SELECT/INSERT/UPDATE, no DELETE, no DDL). Every
router imports the write dependency from `api/dependencies/auth.py`, **not** from `api.database`:
the former sets the `nss.actor_*` session variables on the connection the write runs on; the
latter is the non-auditing primitive and yields a NULL actor.

### Audit

Two write paths, both intentional:

1. **DB trigger `fn_audit_trigger()`** (attached to every `nss.*` table except
   `system_event_log` and `field_change_log`, created after the Phase 13 admin seed so
   bootstrap rows are unaudited) writes a row to `system_event_log` and one row per changed field
   to `field_change_log`. `field_change_log` skips the `created_at`/`updated_at` columns and the
   `id_sequence_master`/`credential_sequence_counter` tables; any new exclusion must be recorded in
   `docs/03_Solution/architecture/CROSS_MODULE_PRINCIPLES.md` §7.1.
2. **`api/helpers.py::log_audit()`** writes `system_event_log` explicitly for semantic actions
   (LOGIN, APPROVE) the trigger cannot express. Plain CRUD therefore yields two
   `system_event_log` rows of different shape — accepted.

`field_change_log` is deliberately not exposed under `/foundation` (a test enforces this); it is
read via `audit.py`. The same router serves the admin console's Audit & Diagnostics tabs: a System Event Log explorer over `system_event_log` (`#auditEvents`; default window last 24 h, count capped at 10,000, detail view joins the field-level rows of the same transaction from `/change-log`) and a Live Change Markers page over `live_change_marker` (`#liveMarkers`, 5 s own poll while visible; whitelist flag from `live.py::LIVE_FEED_TABLES`). Both gated by `AUDIT_VIEW` (`canViewAudit`), logic in `audit-diagnostics.js`.

### Middleware

Registered in `api/main.py` / `api/middleware.py`: `SlowAPIMiddleware` (one global per-IP limit,
`RATE_LIMIT`, default `300/minute`; the per-route overrides are the per-user `LIVE_ATTENDANCE_RATE_LIMIT` on the attendance `/live` poll and `LIVE_CHANGES_RATE_LIMIT` on `GET /live/changes`), `CORSMiddleware` only when
`CORS_ORIGINS` is non-empty (GET/POST/PATCH/DELETE, credentials, never a wildcard), and security
headers (`nosniff`, `X-Frame-Options: DENY`, referrer/permissions policy, `no-store` on `/api/*`,
86400s cache on `/assets/*`) plus a Content-Security-Policy from `build_csp()`. CSP `script-src`
has no `'unsafe-inline'`, so frontend code must not use inline event handlers. HSTS is left to
the edge. `GZipMiddleware` (added last, so outermost; responses under 1 KB or already encoded are left alone) compresses the large pages and assets — the HTML is `no-store`, so without it every visit re-downloads `admin.html` (~840 KB) in full. Tests: `tests/security/test_security_headers.py`, `tests/api/test_compression.py`.

### Frontend

Static pages served by `_serve_page()`, which rewrites `/assets/*.js|css` references to
`?v=<content hash>` per request (never hand-maintain `?v=`). Mounting assets at `/assets` keeps
`/docs` and `/openapi.json` unshadowed. Pages: `login`, `register`, `dashboard` (role-aware member
dashboard: personal, family tree, membership, attendance, governance, documents, change requests),
`admin` (users, organizations, registration approvals, person/member directories, reference data,
geography, geo approvals, governance, correspondence, attendance, assets & property, system settings).
Shared scripts: `auth.js` (JWT + authed fetch), `nss-config.js` (display names such as
`PROBATIONARY` → "Darshaka", badge maps), `nss-layout.js`, `org-dashboard.js` (one Alpine component,
six org-type layouts), `audit-diagnostics.js` (AUDIT_VIEW tabs System Event Log / Live Change Markers mixin installed into `admin.js`), `live-refresh.js` (live-refresh mixin installed into `admin.js` and `dashboard.js`: one `/live/changes` poll per page, per-page table→tab maps), `attendance-register.js` (one marking mixin used by `admin.js` and
`org-dashboard.js`), `assets-property.js` (Assets & Property mixin installed into `admin.js`), `nss-config.js` `NSS.aadhaar` (the one client-side Aadhaar validator, GDR-011: optional field on `register.html` and the admin Create Person / Profile Details / claim-edit forms, `aadhaar_number` sent only when non-empty, admin-only "Reveal Aadhaar" gated by `PERSON_VIEW_SENSITIVE` + `aadhaar_full_on_file`, value blanked on dialog close; not opened in a browser), plus datepicker/dialog/location/password/combobox helpers. `badges.css` owns
badge classes (never redefine inline). `tailwind.min.css` is a **committed, generated** file:
rebuild it after changing any Tailwind/DaisyUI class (`npm run css:build`). The old six
Tier 0-4 verification pages are deleted; their features live in `admin`/`dashboard`. Full file
reference: `frontend/README.md`, `frontend/assets/js/README.md`, `frontend/assets/css/README.md`.

### Data layer

Hand-written DDL under `database/ddl/` (numbered module folders `00_bootstrap` … `16_programmes_events`),
seeds under `database/seed/`, scripts under `database/scripts/`. All tables are in schema `nss`
with explicit `nss.` prefixes; extensions (pgcrypto, pg_trgm, btree_gin, postgis) live in
`public`. Table inventory by phase: `database/README.md`. Table count by module:
Bootstrap 3, Foundation 15 (incl. `system_event_log`), Organization 3 (`organization` + the 2 re-parent approval tables), Person 2, Family 6,
Membership 17, Authentication 5, Administration 2, Governance 16 (10 + 6 meeting tables), Correspondence 5, Attendance 5 (incl. `event_attendance`), Assets & Property 7, Live refresh 1, Finance 25, User Guide 3, Programmes & Events 10 = 125 (counted 2026-12-14; per-module breakdown with phases: `database/README.md`).

### Documentation corpus (`03_Solution/` detail)

- `docs/00_Project_Governance/{AUTH,GOV,GDR,STD}/` — frozen governance and engineering
  standards. Do not redesign without an explicit decision.
- `docs/01_Authoritative_References/` — source-faithful Bye-Law transcripts (NSS and Mahila
  Sangha; also CIRCULARS/NOTIFICATIONS/RESOLUTIONS). Never paraphrase or "correct"; the original
  PDFs are in `BY-LAW/`.
- `docs/03_Solution/` — per-module design (`modules/`, 22 folders), `architecture/`
  (`TECH_STACK_DECISIONS.md`, `IMPLEMENTATION_DEPENDENCY_ORDER.md`, `FK_DEPENDENCY_GRAPH.md`,
  `DDL_CREATION_ORDER.md`, `BOOTSTRAP_ARCHITECTURE.md`, `CROSS_MODULE_PRINCIPLES.md`,
  `GETTING_STARTED.md`, `DEPLOYMENT_PROCEDURE.md`), `api/`, `database/`, `security/`, `ui/`,
  `code_explanations/`, `standards/`, `infrastructure/`.
- `docs/05_Releases/` — release notes per version.
- `docs/03_Solution/architecture/DEVELOPER_REFERENCE_GUIDE.md` is the "which doc to read before
  coding" matrix.

Design docs describe the target; this repo's DDL/API are the current reality. Known divergences
are listed under Conventions & gotchas.

## Directory structure

```
NSS_ERP/
├── api/            FastAPI app: main.py, config.py, database.py, helpers.py, middleware.py,
│                   error_handlers.py, routers/ (33), schemas/, services/, dependencies/
├── frontend/       login|register|dashboard|admin|guide .html + assets/{js,css,img}
├── database/
│   ├── ddl/        00_bootstrap … 16_programmes_events (hand-written, run by 02_build)
│   ├── seed/       reference data per module; 04_admin/ admin superuser; demo/ (gitignored)
│   └── scripts/    00_create_database.sql, 01_extensions.sql, 02_build.sh/.ps1,
│                   03_validate.sh/.ps1, 04_grant_backend.sql, 05_create_writer_role.sql,
│                   06_setup_env.sh
├── scripts/        bootstrap_admin.py (Phase 13 admin seed), backfill_sibling_links.py (one-time), guide helpers (capture_guide_screenshots.py, guide_step_pictures.py, guide_gap_report.py), generate_aadhaar_keys.py, ui_inventory.py, fake_razorpay.py
├── tests/          api/ db/ security/ ui/ + conftest.py and *_support.py shared builders
├── docs/           00_Project_Governance, 01_Authoritative_References, 03_Solution, 05_Releases
├── BY-LAW/         Original Bye-Law source documents
├── render.yaml, render_build.sh   Render/Neon deployment (DEV build verified 2026-11-09)
├── deploy/         Render DEV/PROD env templates (`*.env.example`; filled `*.env` gitignored), Neon setup SQL template
├── requirements.txt, package.json, tailwind.config.js, pytest.ini
├── CLAUDE.md, README.md, NSS_ERP_PROJECT_CONTEXT.md
└── NSS LOGO/       Source logo artwork
```

Per-folder detail: [`api/README.md`](../api/README.md), [`database/README.md`](../database/README.md),
[`frontend/README.md`](../frontend/README.md), [`tests/README.md`](../tests/README.md),
[`scripts/README.md`](../scripts/README.md).

## Setup & running

Run everything from the **repository root**.

1. **Python deps:** Python **3.15** for development (`.python-version`; no virtual environment by owner choice); **Render deploys on 3.14.0** (`render.yaml` `PYTHON_VERSION`, owner decision 2026-11-09: no cp315 wheels for `pydantic_core`/`psycopg2-binary` yet, so the 3.15.2 build failed compiling `pydantic_core`): `PIP_BREAK_SYSTEM_PACKAGES=1 python3 -m pip install -r requirements.txt` (Homebrew Pythons are PEP 668 "externally managed"; Windows: `py -m pip ...`).
   Includes FastAPI, Uvicorn, psycopg2-binary, Pydantic, python-dotenv, slowapi, argon2-cffi,
   PyJWT, cryptography (Aadhaar AES-256-GCM, GDR-011; version range unverified on Python 3.15), pytest, httpx/httpx2 (needed by `TestClient`) and the Playwright stack.
2. **Database** (details: `database/README.md`, `database/scripts/README.md`,
   `docs/03_Solution/architecture/GETTING_STARTED.md`):
   1. `database/scripts/00_create_database.sql` (superuser) — database `nss_erp` and roles
      `nss_db_owner`, `nss_db_backend`, `nss_db_writer`.
   2. `01_extensions.sql` (superuser, on `nss_erp`) — extensions and the `nss` schema.
   3. `06_setup_env.sh` (superuser, bash) — sets all three role passwords and writes `api/.env`
      including a random `JWT_SECRET_KEY`. On Windows set passwords with `ALTER ROLE` and write
      `api/.env` by hand.
   4. `02_build.sh` / `02_build.ps1` (as `nss_db_owner`) — all DDL and seed in phase order
      (0 Bootstrap RBAC … 11e Attendance, 11f Sakha re-parent approval, 11g Assets & Property, 11h live refresh, 11h2 Programmes & Events, 11h3 Governance meetings, 11i Finance, 11j User Guide, 12 writer grants, 13 admin seed, 13b geo backfill, 13c audit-actor FKs,
      14 audit, optional 15 demo seed). The Foundation seed includes all-India geography, so
      Phase 2 is slow. Seeds the admin superuser via `scripts/bootstrap_admin.py` (login `SS1`/`P1`,
      password `Admin@123`; INSERT-only, never resets an existing password).
   5. `03_validate.sh` / `.ps1` — table existence, FK and row-count checks (count minimums only
      WARN; Family, Membership, `system_event_log` and `credential_sequence_counter` get existence
      checks only).
3. **Start:** `python3 -m uvicorn api.main:app --reload --port 8001`. Swagger at `/docs`
   (`DISABLE_DOCS=true` removes `/docs`, `/redoc`, `/openapi.json`). `/` redirects to `/login`.
4. **Tests:** see below. **CSS:** `npm install && npm run css:build` only after editing
   Tailwind/DaisyUI classes (`css:watch` for dev).

Build-script rules:

- `02_build.sh`/`.ps1` and `render_build.sh` are **existence-gated** per table
  (`run_ddl`/`run_seed`, `Invoke-Ddl`/`Invoke-Seed`; `to_regclass('nss.<t>')`): an existing
  table's DDL **and seed** are skipped, so only new tables get created/seeded. Editing an
  existing table's DDL or seed needs a full rebuild (or a manual `ALTER TABLE`).
- `.sh`/`.ps1` pairs must stay operationally identical (shell wrappers only). The `.ps1` port is
  untested on Windows.
- A fresh build seeds **no** Person/Family/Membership data: only reference data, 175 real Sakha
  branches and the one admin. Real data arrives via `POST /api/v1/register` → admin
  `POST /api/v1/admin/claims/{pk}/approve`.
- Grants: `nss_db_backend` read-only and `nss_db_writer` SELECT/INSERT/UPDATE on all `nss`
  tables, present and future.

### Tests

```bash
python3 -m pytest                        # all (api + db + security + ui)
python3 -m pytest -m integration         # tests/api + tests/db + tests/security
python3 -m pytest -m ui                  # Playwright; needs browsers; starts its own server
python3 -m pytest tests/api/test_organization.py    # one file
python3 -m pytest tests/api/test_bootstrap.py::TestHealth::test_health_returns_ok   # one test
```

Markers (`pytest.ini`): `integration`, `ui`, `db`. Every `tests/api|db|security` test is a real
integration test (nothing mocked) and needs a bootstrapped DB plus `api/.env`. `tests/conftest.py`
overrides both pool dependencies to yield one session-scoped writer connection and wraps each test
module in a `SAVEPOINT` rolled back at teardown — this is why the suite passes on a seed-less DB.
An autouse fixture resets the process-wide rate-limit singleton before every test. UI tests use
`NSS_UI_BASE_URL` / `NSS_UI_NO_SERVER=1` to target an external server. `python3 -m pytest --collect-only -qq`
reports 7645 items (api 4135, db 548, security 1739, ui 1223; 2026-12-02; source count of test functions 2026-12-12: api 3365, db 269, security 497, ui 1053); per-file counts are in `tests/README.md`. Tier 8 additions since that count (not in it): `tests/api/test_events.py`, `tests/api/test_event_service.py` (DB-free), `tests/security/test_events_security.py`, `tests/ui/test_ui_events.py`, `tests/db/test_programmes_events_schema.py`, `tests/db/test_governance_meetings_schema.py`; the API/UI ones that touch the removed `advisory_board_*` tables fail until the API follows SOL-GOV-006. **Use `python3 -m pytest`, not bare `pytest`**: the `pytest` launcher can resolve to an old interpreter (the project is Python 3.15, `.python-version`). The owner's last full DB run (after a rebuild): 2 failed (since fixed, unconfirmed), ~4336 passed, 47 skipped; the newest UI has not been checked in a browser. No
lint/format tooling is configured.

### Deployment (Render + Neon)

`render.yaml` defines one free-tier web service (`uvicorn api.main:app --host 0.0.0.0 --port
$PORT`); the database is an external Neon instance configured through dashboard env vars.
`render_build.sh` runs `npm install` + the Tailwind build, `pip install`, then the same
phases as `02_build.sh` on every deploy (existence-gated). `RUN_DB_BOOTSTRAP` (truthy =
`true`/`1`/`yes`/`on`, default off) gates **only** the Phase 13 admin seed. Known drift: no
`postgis`, a Phase 13 failure only warns, the demo-seed Phase 15 is not mirrored, `render.yaml`
declares an unused `DATABASE_URL`, and `npm install` in a `runtime: python` service is
untested. See `docs/03_Solution/architecture/DEPLOYMENT_PROCEDURE.md`.

Setup used for DEV and PROD (decision 2026-11-09): two Render services, each paired with its own Neon project (separate roles and secrets, so a dev build or hard rebuild never touches prod); Render builds on Python 3.14.0 because pydantic_core and psycopg2-binary had no cp315 wheel (the 3.15.2 build failed compiling pydantic_core). Per environment: create the `nss_db_owner` role and the `nss_erp` database in the Neon console (the repo's own `nss_db_owner` is `NOCREATEROLE`, so the owner must come from the console), use the direct (non-pooler) host, set the env from `deploy/render-<env>.env.example` (`RUN_DB_BOOTSTRAP=true` on the first deploy only; `RATE_LIMIT` must stay at the 300/minute default or higher), then deploy; `render_build.sh` creates the schema, extensions, remaining roles, tables and admin. A hard rebuild is `DROP SCHEMA nss CASCADE;` followed by a redeploy (steps in the `render_build.sh` header). `PGSSLMODE=require` is the effective SSL setting; `DB_SSLMODE` and `DB_CHANNEL_BINDING` are not read by any code. Forgot-password OTPs are only visible via `DEBUG_MODE` (dev only).

## Configuration

Read by `api/config.py::Settings` from `api/.env` (path is `api/.env`, not a repo-root `.env`;
UTF-8 BOM tolerated). A template is at `api/.env.example`.

| Setting | Default | Notes |
|---|---|---|
| `DB_NAME`, `DB_USER`, `DB_PASSWORD` | none (required) | `Settings.validate()` raises `RuntimeError` if missing |
| `DB_HOST`, `DB_PORT` | `localhost`, `5432` | |
| `DB_WRITE_USER`, `DB_WRITE_PASSWORD`, `JWT_SECRET_KEY` | none | `Settings.validate_auth()` raises if missing; only write/auth paths call it, so read endpoints start without them |
| `DB_READ_POOL_MIN/MAX`, `DB_WRITE_POOL_MIN/MAX` | `2/15`, `1/5` | `ThreadedConnectionPool` sizes (per uvicorn worker; Render runs 2 workers) |
| `DB_POOL_WAIT_SECONDS` | `20` | A request that finds every pooled connection in use waits this long, then gets HTTP 503 + `Retry-After` (`PoolBusyError`, `api/database.py`) instead of the old immediate 500 `connection pool exhausted` |
| `DB_POOL_PING_AFTER_SECONDS` | `30` | A pooled connection idle longer than this is tested with `SELECT 1` before reuse and replaced if dead (Neon drops idle connections) |
| `JWT_ACCESS_TOKEN_MINUTES`, `JWT_REFRESH_TOKEN_DAYS`, `JWT_ABSOLUTE_SESSION_DAYS` | `30`, `7`, `30` | Algorithm fixed `HS256`; absolute cap enforced in `decode_token()` from `session_start` |
| `CORS_ORIGINS` | empty | Comma-separated; empty means `CORSMiddleware` is never registered |
| `RATE_LIMIT` | `300/minute` | Global per-IP (`slowapi` spec) |
| `LIVE_ATTENDANCE_RATE_LIMIT` | `120/minute` | Per signed-in user (JWT `sub`; IP if no valid token); replaces `RATE_LIMIT` for `GET /attendance/pujas/{pk}/live` only |
| `AADHAAR_ENCRYPTION_KEYS` | none | GDR-011: `key_id:base64(32 bytes)` pairs, comma separated; first = active key, rest decrypt-only. Optional for startup; a capture/reveal without it is 503/500. `python3 scripts/generate_aadhaar_keys.py` |
| `AADHAAR_HASH_PEPPER` | none | GDR-011: secret for `aadhaar_hash` (HMAC-SHA256); separate from the keys; changing it orphans stored hashes |
| `AADHAAR_REVEAL_RATE_LIMIT` | `10/minute` | Per signed-in user; replaces `RATE_LIMIT` for the Aadhaar reveal route only |
| `LIVE_CHANGES_RATE_LIMIT` | `60/minute` | Per signed-in user (JWT `sub`; IP if no valid token); replaces `RATE_LIMIT` for `GET /live/changes` only |
| `CSP_ENABLED`, `CSP_REPORT_ONLY` | `true`, `false` | Report-only emits `Content-Security-Policy-Report-Only` |
| `CSP_SCRIPT_SRC_EXTRA`, `CSP_STYLE_SRC_EXTRA` | empty | Extra CSP origins without code change |
| `DISABLE_DOCS` | `false` | Truthy removes Swagger/ReDoc/OpenAPI |
| `DEBUG_MODE` | `false` | `POST /auth/forgot-password` echoes the OTP as `otp_debug`; dev-only |
| `DEV_LIVE_RELOAD` | `false` | Dev-only: registers unauthenticated `GET /__dev/frontend-version` and injects `dev-reload.js` into pages. Never set in a deployed environment |
| `API_PORT` | `8001` | Defined but unread; the port comes from the `uvicorn` command |

Hardcoded in `Settings` (not env-configurable): lockout 5 failed attempts → 30 s auto-unlock;
password length 8-128, expiry 365 days (warning at 30); reset OTP 6 digits, 15 min expiry, max 3
active tokens, 60-minute rate window. Build-time env: `RUN_DB_BOOTSTRAP` (Render),
`RUN_DEMO_SEED` (local, loads gitignored `database/seed/demo/nss_demo_seed.sql`), `PYTHON`
override in the build scripts.

## Key workflows

### 1. Self-registration → admin approval → login

1. `register.html` fills dropdowns from the public `GET /api/v1/register/reference-data`,
   `/states`, `/districts`, `/postal-codes` (thin wrappers over the shared `fetch_*()` functions;
   a prospective member has no JWT, so the permission-gated Foundation endpoints cannot be used).
   The PIN suggestions are narrowed by the chosen **district** (`/postal-codes?district_pk=`, resolved via approved
   `city_village` rows since `postal_code` has no district column); a sparsely seeded district lists few PINs, so a
   new PIN stays enterable (free text on register, propose in the dashboard address editor).
2. `POST /api/v1/register` (`registration.py`) always creates `person` (`next_id(cur, "PERSON")`).
   Only when `has_membership` is true does it also create
   `user_account(account_status='PENDING_APPROVAL')` and a `registration_claim(PENDING)` (an
   account with no path to a Sangha Sevi could never log in). No `sangha_sevi` exists yet.
3. A membership-less registrant returns via public `POST /register/lookup-existing` (person_id +
   DOB) then `POST /register/claim`.
4. A scoped admin reviews in `admin.html` → Registration Approvals (`claim_approval.py`):
   `PATCH /{pk}` corrects fields, `POST /{pk}/approve` creates `sangha_sevi`
   (`next_id(cur, "SANGHA_SEVI")`) and `membership_sakha_affiliation` and activates the account;
   `POST /{pk}/reject` requires remarks and leaves the account `PENDING_APPROVAL`. Darshaka
   (`PROBATIONARY`) claims always get a new Sangha Sevi ID; other types must supply a local Sakha
   number that either matches that person's existing ID or becomes the new ID.
5. `admin.py::update_status` refuses to activate an account whose person has no active
   `sangha_sevi` (422), or while a PENDING claim exists.
6. `POST /api/v1/auth/login`: `login_id` is tried as `sangha_sevi_id` then `person_id`;
   `PENDING_APPROVAL` accounts are refused (403) before the password check; Argon2 verification;
   5 failures lock the account for 30 s (self-clearing, no unlock endpoint). A JWT access +
   refresh pair is issued; both carry `session_start` and are rejected after 30 days.

### 2. Request authorization (permission, ownership, admin scope)

Every protected endpoint depends on `get_current_user` (decodes the Bearer JWT) and usually
`require_permission(code)`, which calls `rbac_service.load_user_context()` — a fresh DB load per
request of the union of active roles' permissions (`user_role` → `role_permission` →
`permission_master`) plus one `ScopeInfo` per role assignment (`user_role` → `admin_scope`), plus
§63 composite grants from `load_composite_grants()`. Permission alone never confers reach:
handlers additionally call `require_org_in_scope` / `actor_scope_org_pks` /
`require_person_in_scope` / `require_account_in_scope` (ADMIN-BR-076/077), so a scoped admin only
touches organizations, persons and accounts inside their own `admin_scope` subtree;
`NSS_ERP_ADMIN` and Kendra/NSS-WIDE scope are global. Person/Membership detail routes use
`require_self_or_permission()`; Family uses its ownership model. Writes then run on the
writer connection with the audit actor set (see Architecture → Audit).

### 3. Business-ID generation

`api/helpers.py::next_id(cur, sequence_code)` atomically increments `nss.id_sequence_master`
(`UPDATE ... RETURNING`) and returns `prefix + current_value` — **unpadded** (`P1`, `SS12`,
`SKH5`, `F3`). It never reads `padding_length`; the seeded padding values are dead configuration
(either wire padding in or drop the column). Callers: registration and admin (`PERSON` and
org-type sequences), `claim_approval.approve_claim()` (`SANGHA_SEVI`), `family.create_family()`
(`FAMILY`). Related generators: `next_credential_document_number()` (Kendra/Anumati numbers via
`credential_sequence_counter`), `next_correspondence_reference_number()` (per-register /
per-direction / per-financial-year), `next_sakha_local_number()`.

Member identity is three-tier: Sangha Sevi ID (`sangha_sevi`, NSS-wide, permanent), Local Sakha
Number (`membership_sakha_affiliation.local_sakha_erp_id`, per Sakha, archived on transfer and
never reassigned), Kendra Number (`parichaya_patra.document_number`, annual, e.g.
`345/2024/2025`). Associate members get a Parichaya Patra but no Anumati Patra.

**Gotcha — a Sangha Sevi must never exist without its Local Sakha ID (fixed 2026-11-01).** Before this,
`admin.py::create_user` (Create Person/User tab) and `create_sangha_sevi` only inserted the
`membership_sakha_affiliation` row `if body.local_sakha_erp_id:`, so leaving the optional Local Sakha
Number blank created a `sangha_sevi` with an `organization_pk` but no affiliation (shown as `–` in rosters).
Every enrollment path now goes through `api/helpers.py::create_sangha_sevi_with_home_affiliation()`
(typed number validated, else auto-generated via `next_sakha_local_number()` →
`nss.fn_next_sakha_local_number()`; an organization with no `short_code` is a loud 422), and
`05_membership/20_home_affiliation_guard.sql` enforces it at COMMIT. Rows created before the fix are not
repaired automatically — `03_validate` WARNs and `database/scripts/README.md` has the diagnostic SELECT.

**Legacy vs new Local Sakha Number (GDR-009, Approved 2026-11-01 on the owner's instruction; amends AUTH-BR-086 and MBR-030/030C/048).**
A member who was ALREADY a member (Regular/Associate or Darshak) before this app supplies the number on their
card; everyone else is auto-numbered by the shared allocator and must send none. The status is an explicit
flag, never inferred: `registration_claim.is_legacy_member` (home Sakha) and `darshak_is_legacy_member`
(attendance Sakha — legacy status can differ per Sakha), plus `is_legacy_member` on admin
`create_user`/`create_sangha_sevi`. One validator (`helpers.resolve_legacy_local_number()`, claims via
`validate_claim_local_numbers()`) is used by `POST /register`, `POST /register/claim`, claim PATCH/approval and
admin creation (legacy ⇒ number required, 422; non-legacy ⇒ number must be blank, 422; taken ⇒ 409). Claim
approval step 7 (cross-Sakha Darshak attendance) goes through `ensure_darshak_attendance_affiliation()`: skipped
only when the member already has an OPEN affiliation at that Sakha, else a legacy number or the next Darshak
number is inserted and any collision is a 409 rolling the approval back (the old silent `ON CONFLICT DO NOTHING`
is gone). Schema is in `ddl/06_authentication/03_registration_claim.sql` (the former patch script `06_…` was removed 2026-12-02; rebuild an existing DB)
(existing claims: legacy iff they already carried a number). The member-initiated change request keeps its own
equivalent `is_legacy_import`.

**Parichaya / Anumati Patra number (GDR-009 §2A, owner 2026-11-01).** The card ("Kendra") number follows the SAME `is_legacy_member` flag (no second flag, no schema change): a legacy member supplies the existing `<seq>/<yyyy>/<yyyy+1>` number (strict format, consecutive years, positive integer without leading zeros; 409 if already issued — Parichaya NSS-wide, Anumati per issuing Sakha), anyone else sends none (422). Validator `helpers.resolve_legacy_patra_number()` (+ `parse_legacy_patra_number()`, `patra_number_exists()`), called by register, `/register/claim`, claim PATCH/approval and admin `create_user`/`create_sangha_sevi`; the single enrolment-time credential step is `issue_credential_at_enrolment()` (wraps `issue_membership_credential(is_legacy=True)`). Every member gets exactly one credential, minted at enrolment when not legacy: the Anumati Patra (Darshaka) from a per-Sakha counter, the Parichaya Patra (Regular/Associate) from the Kendra-wide counter, with the Parichaya issue date/validity pinned to the most recent confirmed Dola Purnima (FC-DECISION-01; a missing confirmed date blocks issuance with the existing 422). `03_validate` WARNs about active members lacking the credential their type requires. `next_credential_document_number()` now skips any already-issued number (a legacy member may hold one from the current year) while keeping the per-year counter.

**Darshaka cannot attend another Sakha (GDR-009 §2B).** The cross-Sakha attendance affiliation (registration attendance Sakha, claim step 7, `DARSHAK` change request / dashboard Apply for Darshak) is Regular/Associate only; a PROBATIONARY member must do a Sakha Transfer (422 via `require_non_darshaka_for_attendance()`).

### 4. Family graph and "effective Sakha"

`family_link` stores only direct `PARENT_OF`, `SPOUSE_OF` (and `SIBLING_OF`, backfilled by
`scripts/backfill_sibling_links.py`) edges. `GET /api/v1/family/families/{pk}/graph` builds an
in-memory graph (`api/services/family_graph.py::build_family_graph()`) and
`compute_relationships()` BFS-derives every other kinship term (grandfather, aunt, in-laws) from
the viewer's perspective via the `PATH_LABELS` table — so changing the family head needs no data
re-entry. A family's "effective Sakha" follows the FAM-036 majority rule, implemented once as
`family_majority_cte()` in `api/services/family_majority.py` (ties go to the lowest `organization_pk`) and shared by organization stats and all family reads
(`/sakha-alignment` flags mismatches against members' own affiliations).

### 5. Member-assisted geography and Tier 6 workflows

- **Geography:** a logged-in member with an active Sangha Sevi proposes a missing district /
  PIN / post office / village via `POST /api/v1/foundation/{...}/propose` (stored
  `entry_status='PENDING'`); dropdowns only show `APPROVED` rows. A `FOUNDATION_MANAGE` admin
  approves or corrects in `admin.html` → Geo Approvals (`geo_approval.py`); correct
  find-or-creates the canonical row and re-points dependent `person_address` FKs. The
  `nss-combobox.js` picker is instantiated in `dashboard.html` (personal tab, Address card:
  members add/edit/remove their own addresses; district, city/village, PIN and post office are
  each select-existing or propose-new via the endpoints above).
- **Correspondence (`correspondence.py`):** per-organization register (reference format
  `<ORG_SHORT_CODE>/IN|OUT/YYYY-YY/NNN`). Status changes follow the frozen seven-row §6.2
  precondition table in `docs/03_Solution/modules/administration/08_correspondence_register_business_rules.md`;
  reopening requires remarks. An OUTWARD letter to an ORGANIZATION recipient auto-mints a linked
  INWARD row in the recipient's register (`_mint_inward_counterpart()`; `POST /{pk}/dispatch` is the
  manual retry); `POST /broadcast` sends one circular to every descendant organization of a type;
  a reply (`in_reply_to_correspondence_pk`) is an ordinary new row that links back and auto-moves
  the original to ACTIONED when under the same register; assigning a responsible party auto-moves
  REGISTERED to PENDING_ACTION. `/dispatch` and `/broadcast` are the two deliberate exceptions to
  the admin-scope rule (they write into other organizations' registers).
- **Assets & Property (`assets_property.py`, Module #22):** properties (`PROP<n>`) and assets (`AST<n>`) with a temporal
  custodianship (one ACTIVE custodian; a transfer ENDs the old row with an end reason and opens a new one — history is
  never overwritten), property-only statutory records, maintenance records and document links through Foundation
  `document_master`. Authorization is `ASSET_VIEW/MANAGE` + admin scope on the record's CURRENT custodian
  organization; a custodian-less record is global-authority only and a transfer needs scope over both organizations.
  **The custodian must be a PHYSICAL organization** (owner rule 2026-11-02, GDR-010 §2C): Sakha (incl. Sakha Asana),
  Patha Chakra, Kendra, Nilachala Kutira or Smruti Mandira — never a conceptual grouping (Anchalika/Zilla), a wing
  organization or the Advisory Board (422 naming the organization's type; DB trigger `trg_custodianship_custodian_guard`
  as backstop; one definition per layer: `ASSET_CUSTODIAN_ORG_TYPES` / `nss.fn_is_asset_custodian_org_type()` /
  `NSS.ASSET_CUSTODIAN_ORG_TYPES`). Gotchas: an Anchalika/Zilla admin sees (read-only, `ASSET_VIEW` without `ASSET_MANAGE` — owner decision 2026-11-02)
  the physical organizations beneath them through the ordinary admin-scope subtree rule (lists take
  `include_sub_organizations=true` with a custodian filter); the Mahila admin holds no `ASSET_*` permission at all
  (owner decision 2026-11-02; the 4 withdrawn grants are soft-deleted by `06_assets_property_permissions_revoke_patch.sql`);
  a custodianship stored before the rule is left as is (`03_validate` WARNs). **"Belongs to"** (owner-directed
  2026-11-02, GDR-010 §2D): `property`/`asset` carry an optional nullable `belongs_to_organization_pk` (FK `organization`,
  any ACTIVE organization type, `null` clears, list filter of the same name) for an organization that differs from the
  physical custodian (custodian Kendra, belongs to Mahila Sangha); informational only — no effect on authorization, scope,
  the custodian rule or the lifecycle, and the filter never widens visibility. The admin UI picker uses the scoped
  `/organization/organizations/in-scope` search (no type restriction), so a scoped admin can only pick organizations inside
  their own admin scope while NSS-wide admins can pick any. Column delivered by `01_property.sql`/`02_asset.sql` (former patch script `10_…` removed 2026-12-02)
  for existing databases and by `01_property.sql`/`02_asset.sql` for fresh ones. **Acquisition method** (owner decision 2026-11-03, GDR-010 §2E): optional nullable `acquisition_method_master_data_pk` (`ACQUISITION_METHOD` master data; PURCHASE/DONATION source-grounded, GIFT/BEQUEST/TRANSFER_IN/CONSTRUCTION/OTHER candidates), informational only, filterable; delivered by `01_property.sql`/`02_asset.sql` (former patch script `11_…` removed 2026-12-02). **Disposal/retirement closes custody** (owner decision 2026-11-03, GDR-010 §2F): the DISPOSED/RETIRED transition ENDs the ACTIVE custodianship in the same transaction (end reasons `DISPOSED`/`RETIRED`, reserved); the *effective custodian* (active, else the last ENDED one of a terminal record) feeds detail, lists, filters and every scope check so the record stays visible to the same admins; responses add `custodian_is_last`/`custodian_ended_at`; `12_assets_property_terminal_custody_patch.sql` repairs existing terminal records; `trg_custodianship_terminal_guard` refuses new custody on a terminal record. Lifecycle per SOL-AP-003 is enforced in the API and by DB triggers; disposal/retirement is *recorded*, not approved
  (Governance), and no financial column exists (Finance). The PENDING value sets (property/asset type, end reason,
  document relationship) are admin-extendable `master_data`; holding arrangement, location and condition are free
  text — see GDR-010 (`Proposed`). Reference data and RBAC are delivered by idempotent patches, not by editing the
  existence-gated Foundation/RBAC seeds.
- **Governance (`governance.py`):** governing bodies, seats, elections, nominations, votes and
  results. `NSS_ERP_ADVISORY_BOARD_ADMIN` and other body-derived admin roles are auto-granted by
  `rbac_service.load_composite_grants()` (§63), not via `user_role`.
- **Attendance (`attendance.py`):** weekly Sangha Puja marking, keyed on `sangha_sevi_pk`; the
  attended Sakha may differ from the member's home Sakha. Review/exception actions check the live
  Secretary/President seat (`_require_review_authority()`; `NSS_ERP_ADMIN` overrides).
  *Live register workflow (2026-10-31):* several markers of one Sakha work the same register. The UI saves
  only the rows that marker changed, each with `expected_version`; a stale overwrite of someone else's
  different mark returns 409 `detail.conflicts` and the marker chooses Overwrite / Keep theirs. The panel
  *Overriding another marker's mark (2026-11-01):* tapping P/A/E on a row another person marked asks "Marked <Status> by <Name> at <time> - change it?" (own marks never ask; bulk "Mark all" skips such rows unless confirmed once); the server also returns 409 when the version matches but the row was last changed by a different member to a different status (not named in `overwrite_sangha_sevi_pks`); requests without `expected_version` are unchanged. *Register-screen percentage (2026-11-01):* `present / (roster total - excused)`, unmarked members counted in the denominator (`registerAttendancePercentage()`, `attendance-register.js`), so 8 present, 1 absent, 3 unmarked = 67%. EXCUSED_ABSENCE stays out of the denominator because ATT-008 excludes it (frozen docs untouched). The stats endpoints (`/stats/organizations/...`, `/stats/members/...`, member leaderboard) are multi-week figures and still use present/(present+absent) over marked records; owner decision pending. The panel
  polls `GET /attendance/pujas/{pk}/live` (adaptive: 2 s active, 10 s after 60 s idle, paused when hidden, 4/8/16/30 s back-off; ETag/304) and stays open after Save. *Gotcha:* the whole test suite runs in one transaction, so
  `NOW()` is identical for every write there — tests simulate "another marker, later" by shifting
  `updated_at`. *Rate limit:* the `/live` route is limited per signed-in user
  (`LIVE_ATTENDANCE_RATE_LIMIT`, default `120/minute`, `api/rate_limit.py`) instead of the global per-IP
  `RATE_LIMIT`.
- **Sakha re-parenting (`org_reparent.py`, owner rule 2026-10-30):** moving a Sakha (SAKHA_SANGHA or
  SAKHA_ASANA — the owner treats them as the same; an Asana has its own Governing Body and President)
  under a different Anchalika/Zilla (the Assign Sakha action, incl. the initial move out of Kendra) is
  direct ONLY for Kendra Governing Body members — `UserContext.is_kendra_gb_member()`, i.e. the §63 composite
  `NSS_ERP_KENDRA_ADMIN` scope with `user_role_pk` None (an active/acting seat on the Kendra GB) — and
  for the `NSS_ERP_ADMIN` super administrator (`UserContext.is_super_admin()`, by role, never a hard-coded
  login); both through `UserContext.can_reparent_sakha_directly()`.
  A role-assigned (non-GB) Kendra admin, scoped admins and office bearers all file a request
  instead (`PATCH /admin/organizations/{pk}` answers HTTP 202; other fields in the PATCH apply now,
  the parent does not). Chain (owner 2026-10-31, 4 steps): the Sakha's own President -> the LEAVING
  Anchalika/Zilla President (`SOURCE_PARENT_PRESIDENT`; absent when the current parent is Kendra) ->
  the DESTINATION Anchalika/Zilla President -> the Kendra President (final). A step with no seated
  President (live seat incl. acting cover) or whose seat the requester holds is assigned to the Kendra
  President (never auto-approved/skipped); consecutive Kendra steps collapse into one. Any reject closes the request (remarks required); the
  requester, a Kendra GB member or NSS_ERP_ADMIN may cancel while pending; one open request per Sakha. The final
  approval re-validates (Sakha active, target active/allowed type/not a descendant, not already the
  parent) and applies the parent change in the same transaction, else cancels with a system remark.
  Presidents decide from Dashboard -> Pending Items. Seat lookups are shared in
  `api/services/seat_service.py` (also used by Correspondence); logic in
  `api/services/org_reparent_service.py`; tables `organization_reparent_request`/`_step` (build
  Phase 11f). Other org types still re-parent directly.
- **Assets & Property admin UI (Module #22, `admin.html` group "Assets & Property", 2026-11-02):** two tabs,
  Properties (`#properties`) and Assets (`#assets`), rendered by ONE panel/ONE implementation
  (`frontend/assets/js/assets-property.js`, an `NSSAssetsProperty.install()` mixin on `adminPanel()`; the
  kind is the active tab). Visible when `/auth/me` carries `ASSET_VIEW` or `ASSET_MANAGE` (`canViewAssets`);
  every write control (new/edit, lifecycle transition, archive, assign/transfer custody, maintenance,
  statutory, document attach/detach) needs `ASSET_MANAGE` (`canManageAssets`), so Auditor and Report Viewer
  are read-only. The `/admin` `init()` guard also admits a user whose only relevant permission is
  `ASSET_VIEW`/`ASSET_MANAGE` (Report Viewer: no `ADMIN_*`, `MEMBERSHIP_APPROVE` or `GOVERNANCE_*`) and
  lands them on Properties without the general loaders; the general groups stay hidden behind
  `hasGeneralAdminAccess`. Records are scoped server-side by admin scope on the CURRENT custodian, so a
  Sakha/org-scoped admin only ever receives their own records; the UI hides what the API would refuse
  (first-custodian assignment is offered to NSS-wide admins only; REGISTERED -> first state only once a
  custodian exists; archive only for REGISTERED/DISPOSED/RETIRED) and shows server errors verbatim
  (`NSS.errorMessage`). Lifecycle tables, labels and badges are `NSS.ASSET_PROPERTY_*` (`nss-config.js`) and
  `badge-ap-*` (`badges.css`); a test pins the tables to `api/routers/assets_property.py`. Disposal /
  retirement asks for a "Governance decision reference" (sent as `remarks`) plus a confirm dialog and is
  recorded, not approved. Organization pickers reuse the `corr*` type-ahead over
  `/organization/organizations/in-scope`; documents are attached by choosing an existing row of
  `GET /foundation/documents` (no upload path exists in the API). Never opened in a browser.
- **Membership change requests:** member-initiated Sakha Transfer / Apply for Darshak; the source
  Sakha releases, then the destination accepts.
- **Assign Role (`admin.html` modal -> `POST /admin/users/{pk}/roles`, `admin.py::assign_role()`):**
  roles show their friendly `role_name`; the Organization picker appears only for scope levels that need
  an org (`_scopeNeedsOrg`); roles the target cannot validly receive again are hidden
  (`assignableRoles`); a "Current roles" list shows what the member already holds; for a Sakha-level
  role the member's own Sakha is offered as a one-click suggestion (`roleSuggestedOrg`, from
  `organization_pk` = home Sakha on the user responses). Self-assignment is allowed only to a
  `NSS_ERP_KENDRA_ADMIN` holder (403 otherwise, incl. `NSS_ERP_ADMIN`).
- **Member address editor:** the dashboard personal tab drives `POST/PATCH/DELETE
  /person/persons/{pk}/addresses[/{address_pk}]` (self or `PERSON_MANAGE` in scope; ADDRESS_TYPE from the
  public `/register/address-types`; APPROVED-or-own-PENDING geography only; one primary address; soft
  delete) through `nss-combobox.js` + `nss-location.js` (`NSSLocation`: cascading country/state/district/
  PIN/city with stale-response guards). PIN is narrowed by `district_pk`. `admin.js` resets every child
  dropdown when its parent changes. `nss-password.js` (`x-pw-reveal`, shared; used on `login.html`, `register.html`, `admin.html`) wraps a
  password input in `.pw-reveal-wrap` and adds a `.pw-reveal-btn` show/hide toggle (styles in `nss-layout.css`); use the
  directive rather than hand-rolling a toggle.


### 6. Live refresh (owner decision 2026-11-03)

Pages refresh themselves instead of asking users to reload. `GET /api/v1/live/changes` (`api/routers/live.py`,
login only, read pool, per-user `LIVE_CHANGES_RATE_LIMIT`) reads the marker table `nss.live_change_marker` (one row
per watched table: `table_name`, `change_seq` from the single global sequence `nss.live_change_seq`, `changed_at`)
and answers `{changed:[{table_name, change_seq}]}` for the whitelisted tables, no data, no ids. A statement-level
trigger (`trg_live_change_marker` -> `fn_live_change_marker()`, SECURITY DEFINER, `ddl/12_live_refresh/`, build
Phase 11h) bumps the table's marker with one UPSERT, so the new number is visible exactly when the writing
transaction COMMITS and vanishes on rollback: no look-back window and no dependence on `system_event_log`. There is
deliberately no cursor: `change_seq` is taken at write time, so a global cursor could skip a slower transaction
that commits later with a smaller number; the client compares each table's number with the one it saw last
(`changedTabs()`; the first reply is only the baseline). The whitelist `LIVE_FEED_TABLES` in `live.py` is
authoritative (credential/session/counter/ballot tables never appear) and must equal the literal table list in
`02_live_change_triggers.sql` (`tests/api/test_live_changes.py::TestSqlParity`; `LIVE_FEED_TABLES` and the `watched` array both hold 92 tables on 2026-12-14; 55 after batch 2). An entry of that list may carry an ignored-column suffix, `'table!col1,col2'`: the trigger is then created `AFTER INSERT OR DELETE OR UPDATE OF <every other column>`. Only `user_account` uses it (`failed_login_attempts, locked_until, last_failed_login_at, last_login_at, updated_at` are login bookkeeping and never bump its marker; status, password, force-change and soft-delete changes do). Batch 2 (Users, Organizations, Person/Member directories, Credentials, Reference Data, Geography, Location Approvals, System Settings and the member dashboard personal/membership/family/governance tabs + admin stat tiles) was added by editing that list and the whitelist; existing databases pick up the new triggers and marker rows by re-running `02_live_change_triggers.sql` (Phase 11h, every build). The marker table is excluded from
`fn_audit_trigger()` (CROSS_MODULE_PRINCIPLES §7.1). `frontend/assets/js/live-refresh.js` runs ONE poll per
open page (policy `LIVE_FEED`: 5 s active, 15 s after 60 s idle, 4/8/16/30 s back-off with `Retry-After`, paused
while the browser tab is hidden, immediate poll on return). `admin.js` and `dashboard.js` each declare a
`LIVE_TABLE_TABS` map (table → tabs) and a `LIVE_REFRESH_CONFIG` of per-tab `reload`/`busy` hooks; a changed table
re-runs the ACTIVE tab's existing loader (`{silent:true}`: no spinner, filters/paging/selection kept; stale-response
guarded), other tabs reload when opened, `background` entries (sidebar badges) always reload. A tab that is `busy`
(form/modal/dialog/typed input open) is never reloaded — a "This view has new updates — Refresh" banner appears
instead. The reply never carries data, so permissions and admin scope are untouched: pages reload through their own
scoped endpoints. The attendance register keeps its own finer poller. Parity test:
`tests/api/test_live_changes.py::TestJsMapParity` (every table in a JS map must be on the whitelist) and `::TestSqlParity` (SQL trigger list == whitelist).

### 7. Finance approval and rule change (Tier 12; SOL-FIN-006)

1. An entry (`POST /finance/transactions`) or an inter-scope transfer is created in DRAFT; submitting a spend needs bills that add up to its amount (`finance_transaction_bill`) and, for a reimbursement head, the member named.
2. `api/services/finance_approval.py` asks `finance_rules.load_rule()` for the rule of the SENDING organization (its own rows in `finance_approval_rule`, else the default rows of its organization type; record kind `ENTRY` or `TRANSFER`). Each step names a Governing Body seat; `resolve_step()` reads who sits or acts there from Governance (`seat_service`). An empty seat blocks the step; no permission and no `NSS_ERP_ADMIN` override. One person in both seats approves once; the Treasurer alone may approve inside the head's / Sakha's limit where the rule allows it.
3. `POST /finance/transactions/{pk}/approve|reject` and `/transfers/{pk}/approve|reject` (login only) record a `finance_approval_step` / `finance_transfer_approval_step` row; the last approval approves AND posts. The member dashboard's "Finance approvals" tab lists what waits for the caller (`/my-approvals`, `/my-transfer-approvals`, `/my-rule-approvals`). The Kendra and central Mahila Sangha keep the Bye-Law disbursement controls (`finance_authority`) on top.
4. Changing a rule: `POST /finance/approval-rule-changes` (President of the organization by seat, its admin with `FINANCE_CONFIGURE`; a level default by `NSS_ERP_ADMIN`) -> the organization's President (for a default, the Kendra President) approves via `/approval-rule-changes/{pk}/approve`; `finance_rule_change.apply_steps()` supersedes the old rows (never deleted) and writes the new version. Bye-Law rows (`is_locked`) cannot change; Treasurer stays first. Admin tab "Approval Rules" (`finance-rules.js`).

Payments have no approval steps of their own (owner confirmed 2026-12-10, SOL-FIN-006 §7): a payment follows its approved entry and needs `financial_payment.deviation_note` when it exceeds it or names a different person; the Bye-Law disbursement controls (`finance_authority`) are separate.

The central Mahila Sangha (owner 2026-12-09) shares the finance code: its Treasurer/Secretary hold `NSS_ERP_MAHILA_FINANCE_ADMIN` and its President/Joint Secretary the view-only `NSS_ERP_MAHILA_FINANCE_VIEWER` by seat (§63 composite rules); its annual budget is a plain plan and its annual audit uses `finance_year_audit.audit_basis = 'MAHILA'` (APPOINTED -> REPORT_RECEIVED -> APPROVED -> PLACED_BEFORE_GENERAL_BODY, no letter to the Advisory Board; `api/services/finance_audit.py::STEP_ORDERS`), while `KENDRA` keeps the five Section G steps.

Status: written and unit-tested without a database; the DB-backed suites (`tests/api/test_finance_approval.py`, `test_finance_transfer_approval.py`) and the UI have not been run. A full rebuild is needed (two approval-step tables changed their CHECKs).

## Conventions & gotchas

### Role hierarchy by access (lowest → highest)

Derived from `database/seed/00_bootstrap/02_role_master.sql`, `03_role_permission.sql` and the idempotent
`04_role_permission_mahila_advisory_board_patch.sql` (166 `role_permission` rows) plus the idempotent `05_assets_property_permissions_patch.sql` (`ASSET_VIEW`/`ASSET_MANAGE` and their 12 grants: 178 rows, 30 permissions), whose `06_assets_property_permissions_revoke_patch.sql` soft-deletes (`is_active = FALSE`) the 4 grants an earlier version created and `07_person_view_sensitive_auditor_revoke_patch.sql` soft-deletes the Auditor's `PERSON_VIEW_SENSITIVE` grant (so 178 rows, 177 active; a database that ran the original asset patch holds 182 rows, 4 more inactive; owner decisions 2026-11-02: Anchalika/Zilla admins view-only, Mahila admin none). "Reach" is a
separate axis from permissions: an ORGANIZATIONAL role only acts inside its `admin_scope`
subtree; `NSS_ERP_ADMIN` and Kendra/NSS-WIDE scope are global (`UserContext.is_nss_wide()`). Two NULL-organization scope levels
are resolved in `rbac_service.actor_scope_root_org_pks()`: `KENDRA_MAHILA_SANGHA` -> every `MAHILA_SANGHA` organization + subtree;
`ADVISORY_BOARD` -> the singleton `ADVISORY_BOARD` organization (its own correspondence register; the Advisory Board governance *body* stays NULL-organization and is managed by the body-type rule only, `NULL_ORG_SCOPE_BODY_TYPES`).

| Rank | Role (display name) | `role_code` | Scope level | Perms | Permissions | Access relationship |
|---|---|---|---|---|---|---|
| 1 | Attendance Marker | `NSS_ERP_ATTENDANCE_MARKER` | SAKHA | 2 | `ATTENDANCE_MANAGE`, `ATTENDANCE_VIEW` | `ATTENDANCE_MANAGE` + `ATTENDANCE_VIEW` only; subset of every role below that holds attendance perms (Sakha Admin and up) |
| 2 | Report Viewer | `NSS_ERP_REPORT_VIEWER` | NSS-WIDE | 9 | `ASSET_VIEW`, `ATTENDANCE_VIEW`, `CORRESPONDENCE_VIEW`, `FAMILY_VIEW`, `FOUNDATION_VIEW`, `MEMBERSHIP_VIEW`, `ORGANIZATION_VIEW`, `PERSON_VIEW`, `REPORT_VIEW` | Read-only views + `REPORT_VIEW`; subset of Auditor |
| 3 | Auditor | `NSS_ERP_AUDITOR` | NSS-WIDE | 14 | `ADMIN_PERMISSION_VIEW`, `ADMIN_USER_VIEW`, `ASSET_VIEW`, `ATTENDANCE_VIEW`, `AUDIT_VIEW`, `BOOTSTRAP_VIEW`, `CORRESPONDENCE_VIEW`, `FAMILY_VIEW`, `FOUNDATION_VIEW`, `GOVERNANCE_VIEW`, `MEMBERSHIP_VIEW`, `ORGANIZATION_VIEW`, `PERSON_VIEW`, `REPORT_VIEW` | Read-only across modules + `AUDIT_VIEW`, admin user/permission views (`PERSON_VIEW_SENSITIVE` is soft-deleted from the Auditor by patch `07`, GDR-011); no write permission; subset of Kendra Admin and `NSS_ERP_ADMIN` |
| 4 | Anchalika / Zilla / Patha Chakra Administrator | `NSS_ERP_ANCHALIKA_ADMIN`, `_ZILLA_ADMIN`, `_PATHA_CHAKRA_ADMIN` | ANCHALIKA / ZILLA / PATHA_CHAKRA | 17 (Patha Chakra); 16 (Anchalika, Zilla: no `ASSET_MANAGE`, view-only for assets) | `ASSET_MANAGE`, `ASSET_VIEW`, `ATTENDANCE_VIEW`, `BOOTSTRAP_VIEW`, `CORRESPONDENCE_MANAGE`, `CORRESPONDENCE_VIEW`, `FAMILY_MANAGE`, `FAMILY_VIEW`, `FOUNDATION_VIEW`, `GOVERNANCE_VIEW`, `MEMBERSHIP_APPROVE`, `MEMBERSHIP_MANAGE`, `MEMBERSHIP_VIEW`, `ORGANIZATION_VIEW`, `PERSON_MANAGE`, `PERSON_VIEW`, `REPORT_VIEW` | Identical permission sets except that Anchalika and Zilla admins hold `ASSET_VIEW` but not `ASSET_MANAGE` (owner decision 2026-11-02; they see the physical organizations beneath them read-only); differ by scope; each a subset of Sakha, Mahila and Kendra Admin |
| 5a | Kendra Mahila Sangha Administrator | `NSS_ERP_KENDRA_MAHILA_SANGHA_ADMIN` | KENDRA_MAHILA_SANGHA (no org; resolves to every `MAHILA_SANGHA` organization + subtree) | 18 | all of rank 4 except `ASSET_MANAGE`/`ASSET_VIEW` (the Mahila admin holds no Assets & Property permission, owner decision 2026-11-02), plus `ATTENDANCE_MANAGE`, `GOVERNANCE_MANAGE`, `ORGANIZATION_MANAGE` | Kendra Administrator's operational set (its 28 minus `ADMIN_PERMISSION_VIEW`, `ADMIN_ROLE_MANAGE`, `ADMIN_SCOPE_MANAGE`, `ADMIN_USER_MANAGE`, `ADMIN_USER_VIEW`, `AUDIT_VIEW`, `FOUNDATION_MANAGE`, `PERSON_VIEW_SENSITIVE`); subset of Kendra Admin, **not** of Sakha Admin (`ORGANIZATION_MANAGE`). Reach is bounded to Mahila Sanghas (owner decision 2026-10-30), so every `*_MANAGE` grant acts only there; never holds `ADMIN_*` |
| 5b | Sakha Administrator | `NSS_ERP_SAKHA_ADMIN` | SAKHA | 20 | all of rank 4, plus `ATTENDANCE_MANAGE`, `GEO_ENTRY_APPROVE`, `GOVERNANCE_MANAGE` | The rank-4 set plus `ATTENDANCE_MANAGE`, `GOVERNANCE_MANAGE`, `GEO_ENTRY_APPROVE`; same size as 5a but incomparable with it; **not** a subset of Kendra Admin (`GEO_ENTRY_APPROVE` is held by no other role, including Kendra Admin and `NSS_ERP_ADMIN`) |
| 6 | Kendra Administrator | `NSS_ERP_KENDRA_ADMIN` | KENDRA (NSS-wide-equivalent, no org) | 28 | `ADMIN_PERMISSION_VIEW`, `ADMIN_ROLE_MANAGE`, `ADMIN_SCOPE_MANAGE`, `ADMIN_USER_MANAGE`, `ADMIN_USER_VIEW`, `ASSET_MANAGE`, `ASSET_VIEW`, `ATTENDANCE_MANAGE`, `ATTENDANCE_VIEW`, `AUDIT_VIEW`, `BOOTSTRAP_VIEW`, `CORRESPONDENCE_MANAGE`, `CORRESPONDENCE_VIEW`, `FAMILY_MANAGE`, `FAMILY_VIEW`, `FOUNDATION_MANAGE`, `FOUNDATION_VIEW`, `GOVERNANCE_MANAGE`, `GOVERNANCE_VIEW`, `MEMBERSHIP_APPROVE`, `MEMBERSHIP_MANAGE`, `MEMBERSHIP_VIEW`, `ORGANIZATION_MANAGE`, `ORGANIZATION_VIEW`, `PERSON_MANAGE`, `PERSON_VIEW`, `PERSON_VIEW_SENSITIVE`, `REPORT_VIEW` | Everything `NSS_ERP_ADMIN` has except `FOUNDATION_CALENDAR_MANAGE`; includes `ADMIN_ROLE_MANAGE`/`ADMIN_SCOPE_MANAGE`/`ADMIN_USER_MANAGE` |
| 7 | NSS ERP Administrator | `NSS_ERP_ADMIN` | NSS-WIDE | 29 | all of rank 6, plus `FOUNDATION_CALENDAR_MANAGE` | Superset of every other role except for `GEO_ENTRY_APPROVE` (held only by Sakha Administrator); the only holder of `FOUNDATION_CALENDAR_MANAGE` |
| — | Advisory Board Administrator | `NSS_ERP_ADVISORY_BOARD_ADMIN` | ADVISORY_BOARD (no `organization_pk`; resolves to the singleton `ADVISORY_BOARD` organization) | 8 | `CORRESPONDENCE_MANAGE`, `CORRESPONDENCE_VIEW`, `FOUNDATION_VIEW`, `GOVERNANCE_MANAGE`, `GOVERNANCE_VIEW`, `MEMBERSHIP_VIEW`, `ORGANIZATION_VIEW`, `PERSON_VIEW` | Off the ladder (subset of Sakha, Mahila, Kendra and Admin): auto-granted at runtime to the Advisory Board President/Secretary (§63, `rbac_service.load_composite_grants()`) and manually assignable. Body side: `GOVERNANCE_MANAGE` is confined server-side to ADVISORY_BOARD-type bodies (seat assignments, acting cover, removal requests — `governance.py::_require_scope_for_org_or_nss_wide(body_type_code=)`); the Sakha-nominated MEMBER seat stays with the nominating Sakha; other bodies, body-type/position catalogues and elections are refused. `MEMBERSHIP_VIEW` is the member search used to seat officers. Organization side (owner 2026-10-30, "Advisory Board should be an org type" / "needs a correspondence register"): `CORRESPONDENCE_VIEW`/`_MANAGE` bounded by admin scope to the Advisory Board organization's own register; `ORGANIZATION_VIEW` feeds the register switcher / recipient pickers; `FOUNDATION_VIEW` supplies the mandatory Medium catalogue. `PERSON_VIEW` (owner 2026-10-30) feeds the correspondence person pickers: `GET /person/persons` is scope-filtered (empty for this role), person detail is self/relative/scope-only (403), `/person/search` is the same NSS-wide trigram search the login-only `/search-selectable` already offers. Not granted: `BOOTSTRAP_VIEW`, `REPORT_VIEW`, `ORGANIZATION_MANAGE` and every `ADMIN_*` permission |

#### What each permission means

All 30 permissions (28 in `01_permission_master.sql` plus `ASSET_VIEW`/`ASSET_MANAGE` from the `05` patch), in plain language. "Held by" is from `03_role_permission.sql` (and, for the two `ASSET_*` permissions, the `05` patch minus the `06` withdrawals); Marker = Attendance Marker, Viewer = Report Viewer, Admin = NSS ERP Administrator.

| Permission | In plain language | Held by |
|---|---|---|
| `ADMIN_PERMISSION_VIEW` | See which permissions exist and which roles have them. | Auditor, Kendra, Admin |
| `ADMIN_ROLE_MANAGE` | Give roles to users and take them away. | Kendra, Admin; Sakha, Anchalika, Zilla (by seat only, their own level's roles - `role_assignment.py`) |
| `ADMIN_SCOPE_MANAGE` | Decide which organization a role applies to (e.g. which Sakha someone administers). | Kendra, Admin |
| `ADMIN_USER_MANAGE` | Create, deactivate, lock and unlock login accounts, and reset passwords. | Kendra, Admin |
| `ADMIN_USER_VIEW` | See the list of login accounts and their details (no changes). | Auditor, Kendra, Admin |
| `ASSET_MANAGE` | Register and edit properties and assets, record lifecycle events, assign/transfer custody, and record statutory obligations, maintenance and documents — only for records whose current custodian organization is in one's own admin scope. Approval of acquisition/disposal stays with Governance; payments with Finance. | Patha Chakra, Sakha, Kendra, Admin |
| `ASSET_VIEW` | See properties, assets, custody history, statutory records, maintenance and documents within one's admin scope (no changes). | Viewer, Auditor, Anchalika/Zilla/Patha Chakra, Sakha, Kendra, Admin |
| `ATTENDANCE_MANAGE` | Create the weekly Sangha Puja and mark each member present, absent or excused. Does not allow reviewing or closing attendance cases; that belongs to the Sakha Secretary/President seats. | Marker, Sakha, Mahila, Kendra, Admin |
| `ATTENDANCE_VIEW` | See weekly puja events, attendance records, exceptions and reviews (no changes). | Marker, Viewer, Auditor, Anchalika/Zilla/Patha Chakra/Mahila, Sakha, Kendra, Admin |
| `AUDIT_VIEW` | See the audit trail: who changed what, and when. | Auditor, Kendra, Admin |
| `BOOTSTRAP_VIEW` | See the built-in lists of roles and permissions. | Auditor, Anchalika/Zilla/Patha Chakra/Mahila, Sakha, Kendra, Admin |
| `CORRESPONDENCE_MANAGE` | Register letters, update them, move them through their statuses and attach documents, for the organization's own register only. | Anchalika/Zilla/Patha Chakra/Mahila, Advisory Board, Sakha, Kendra, Admin |
| `CORRESPONDENCE_VIEW` | Read the letters in the organization's own register (no changes). | Viewer, Auditor, Anchalika/Zilla/Patha Chakra/Mahila, Advisory Board, Sakha, Kendra, Admin |
| `FAMILY_MANAGE` | Create and edit families and who belongs to them. | Anchalika/Zilla/Patha Chakra/Mahila, Sakha, Kendra, Admin |
| `FAMILY_VIEW` | See families, their members and relationships (no changes). | Viewer, Auditor, Anchalika/Zilla/Patha Chakra/Mahila, Sakha, Kendra, Admin |
| `FOUNDATION_CALENDAR_MANAGE` | Create and edit festivals and their dates (e.g. Dola Purnima). System administrator only. | Admin |
| `FOUNDATION_MANAGE` | Edit the shared reference data and system settings (lists, locations, etc.). | Kendra, Admin |
| `FOUNDATION_VIEW` | See the shared reference data, settings and locations (no changes). | Viewer, Auditor, Anchalika/Zilla/Patha Chakra/Mahila, Advisory Board, Sakha, Kendra, Admin |
| `GEO_ENTRY_APPROVE` | Approve or correct districts, PIN codes, post offices and villages that members have proposed, within one's own area. | Sakha |
| `GOVERNANCE_MANAGE` | Create and edit governing bodies, positions, office-holders, elections, nominations, votes and results. | Sakha, Mahila, Advisory Board (its own bodies only), Kendra, Admin |
| `GOVERNANCE_VIEW` | See governing bodies, office-holders and elections (no changes). | Auditor, Anchalika/Zilla/Patha Chakra/Mahila, Advisory Board, Sakha, Kendra, Admin |
| `MEMBERSHIP_APPROVE` | Approve new enrolments, renewals and membership changes within one's area. | Anchalika/Zilla/Patha Chakra/Mahila, Sakha, Kendra, Admin |
| `MEMBERSHIP_MANAGE` | Create and edit memberships, Sakha affiliations and membership cards/credentials. | Anchalika/Zilla/Patha Chakra/Mahila, Sakha, Kendra, Admin |
| `MEMBERSHIP_VIEW` | See memberships, affiliations, credentials and membership history (no changes). | Viewer, Auditor, Anchalika/Zilla/Patha Chakra/Mahila, Advisory Board, Sakha, Kendra, Admin |
| `ORGANIZATION_MANAGE` | Create, edit and deactivate organizations (Sakhas, Zillas, etc.). | Mahila (Mahila Sanghas only), Kendra, Admin |
| `ORGANIZATION_VIEW` | See organizations, their hierarchy and statistics (no changes). | Viewer, Auditor, Anchalika/Zilla/Patha Chakra/Mahila, Advisory Board, Sakha, Kendra, Admin |
| `PERSON_MANAGE` | Create, edit and deactivate person records. | Anchalika/Zilla/Patha Chakra/Mahila, Sakha, Kendra, Admin |
| `PERSON_VIEW` | See person records, except sensitive details (no changes). | Viewer, Auditor, Anchalika/Zilla/Patha Chakra/Mahila, Sakha, Advisory Board, Kendra, Admin |
| `PERSON_VIEW_SENSITIVE` | See sensitive identity details: `aadhaar_last4` (and `aadhaar_full_on_file`) of a person in admin scope, and the audited full-number reveal `GET /person/persons/{pk}/aadhaar` (GDR-011, Proposed). Enforced since 2026-11-04. | Kendra, Admin (the Auditor grant is soft-deleted by `seed/00_bootstrap/07_person_view_sensitive_auditor_revoke_patch.sql`) |
| `REPORT_VIEW` | See reports and dashboards. | Viewer, Auditor, Anchalika/Zilla/Patha Chakra/Mahila, Sakha, Kendra, Admin |

`NSS_ERP_ADMIN` and `NSS_ERP_KENDRA_ADMIN` hold `ADMIN_ROLE_MANAGE` with full reach. Since 20-12-2026 (owner:
"every sakha specific roles"; "only the person who has received the role via seat can assign - everywhere")
`NSS_ERP_SAKHA_ADMIN`, `NSS_ERP_ANCHALIKA_ADMIN` and `NSS_ERP_ZILLA_ADMIN` hold it too (rows in
`seed/00_bootstrap/03_role_permission.sql`; existence-gated, so a full rebuild or a one-row INSERT per role applies it to an
existing database), bounded server-side by `api/services/role_assignment.py`. An office bearer assigns only through the admin
role his SEAT gives (§63 composite grant; an admin role given by hand assigns nothing): a Sakha Governing Body seat (Sakha Sangha /
Sakha Asana only, never a wing) -> `NSS_ERP_SAKHA_ADMIN`, `NSS_ERP_ATTENDANCE_MARKER`, `NSS_ERP_SAKHA_FINANCE_ADMIN` for that Sakha, to
members whose home Sakha it is; an Anchalika / Zilla Governing Body seat -> only that same role, for that Anchalika / Zilla, to members
whose home Sakha is directly under it, never a Sakha role; the central Mahila Parichalana Mandali -> `NSS_ERP_KENDRA_MAHILA_SANGHA_ADMIN`
to women members; the Advisory Board -> `NSS_ERP_ADVISORY_BOARD_ADMIN` to any member (these two are ready on the server but carry no
`ADMIN_ROLE_MANAGE` yet: their admins cannot open a member's account, a screen of their own is pending); a Patha Chakra -> nothing
until Patha Chakra membership exists. 403 with the reason otherwise; seat-only roles stay unassignable by anyone.
`GET /auth/me` marks each scope `by_seat`. Both reach `POST /admin/users/{pk}/roles` (`admin.py::assign_role()`). Self-assignment is blocked (403) for
everyone except a Kendra Administrator (`NSS_ERP_KENDRA_ADMIN`, incl. the §63 auto-granted one) —
owner decision 2026-10-30; this includes `NSS_ERP_ADMIN`. A Kendra Administrator may assign `NSS_ERP_ADMIN`: by design, not a
gap (owner 20-12-2026: the Kendra Administrator, held by the Kendra Governing Body members, ranks above the NSS ERP Administrator).
Where the ladder and a role's runtime reach disagree, the seed rows above
are the source of truth for permissions; the §63 rules are the source of truth for auto-granted roles.

### Conventions

- **Naming:** tables `snake_case`; internal PK `<entity>_pk` (UUID); FKs reference PKs, never
  business IDs; system-generated business IDs are `<entity>_id` (`person_id`, `sangha_sevi_id`,
  `family_id`, `organization_id`); short reference codes are `<entity>_code`. Business IDs are
  unpadded (`P1`, `SS1`, `SKH1`, `F1`). `docs/03_Solution/database/DATABASE_DESIGN_STANDARDS.md`
  uses `_id` in its own examples for what the DDL calls `_code` — a doc-side inconsistency; follow
  the DDL pattern.
- **Audit columns:** `created_/updated_/deleted_at`, `*_by_sangha_sevi_pk`, `is_active` (soft
  delete; history is never hard-deleted). Never strip audit columns from DDL; add missing ones.
- **Two role namespaces:** `nss_db_*` are PostgreSQL roles (lowercase); `NSS_ERP_*` are
  application RBAC roles in `role_master` (uppercase). `nss_db_owner` is not `NSS_ERP_ADMIN`, and
  `NSS_ERP_ADMIN` does not bypass permission checks.
- **No duplicate code (standing rule):** SQL, Python or UI logic needed twice goes into one
  helper. Check `api/helpers.py` first (catalogued in `api/README.md`).
- **Frozen principles:** Person ≠ Member · Family First · History Never Deleted · Master Data
  Driven · By-Law Supremacy · Documentation First · Configuration Over Hardcoding · Permanent
  Business Identifiers · Soft Delete + Audit Trail · Unified Body Governance · One Person = One
  Membership = One Sangha Sevi ID. Governance (`docs/00_Project_Governance/`) and the Bye-Law
  transcripts (`docs/01_Authoritative_References/`) are frozen.
- **Git:** `feature/<work>` → verify → commit → merge into `develop` → only then branch again.
  `main` advances only via a documented release (tag + `docs/05_Releases/vX.Y.Z.md` + GitHub
  Release). Remotes: `personal` (daily dev) → PR → `org` (deploy source). No `Co-Authored-By`
  trailers.

### Gotchas

- **Alpine `x-show` and inline `display`:** `x-show` hides with inline `display:none` and REMOVES the inline `display` property when showing, so never put `display:flex|grid` in the inline `style` of an `x-show` element; use the Tailwind class `flex`/`grid` (the admin dashboard stat tiles collapsed into stacked boxes; ~75 elements in `admin.html`/`dashboard.html` were fixed in `f2610e4`). Guard: `tests/ui/test_ui_xshow_display.py`.
- **Alpine `<template x-if>` renders only its FIRST root element:** multi-sibling content inside it silently drops everything after the first node, so wrap it in ONE root `<div>`. Fixed in `frontend/register.html` (legacy-member fields, commit `8dc993e`).
- **Effective custodian tie-break (Assets & Property):** `assets_property.py::_effective_custodian_join()` orders the candidate custodianships ACTIVE first, then latest `effective_to`, latest `effective_from`, the one ended by the reserved terminal end reason (so a transfer and the disposal on the same day resolve to the LAST custodian), then `created_at`; never re-derive it.
- **Live refresh is table-level and commit-visible.** `/live/changes` returns every watched table's `change_seq` (marker table, bumped by a statement-level trigger); there is no cursor and no look-back. Concurrent writers to one table queue on its marker row until commit; a transaction that touches several watched tables in opposite orders can deadlock on marker rows (PostgreSQL aborts one with 40P01) - keep write transactions short. Adding a table to a page's `LIVE_TABLE_TABS` requires adding it to `LIVE_FEED_TABLES` AND to the `watched` list in `02_live_change_triggers.sql` (parity tests), then re-running the build. Election ballot tables stay off the feed (ballot timing is private); attendance tables stay off it (own poller).

- **Tier 5 gating is per router** (see the router table). `bootstrap.py` and the public
  registration/auth endpoints are the only ones reachable without a JWT. Family's ownership model
  is deliberate, not a missing gate.
- **Organization type/status come from Foundation `master_data`** (categories `ORGANIZATION_TYPE`,
  `STATUS`), not the dedicated `organization_type_master`/`organization_status_master` tables the
  frozen Organization design (v1.1.0) and several architecture docs still describe. Likewise
  Person's gender/marital status/address type. Treat the design docs as the historical target.
- **The Advisory Board is both a governance body and an organization type (owner 2026-10-30).** `ORGANIZATION_TYPE` has 14 values: the 13 frozen ones plus the singleton `ADVISORY_BOARD` (seeded by the idempotent `seed/02_organization/07_advisory_board_organization_patch.sql`, parent = Kendra, `ADB` / short_code `NSSAB`; `admin.py::_SINGLETON_ORG_TYPES` (= `helpers.SINGLETON_ORG_TYPES`) refuses a second one like the other singletons, the DB trigger `fn_enforce_organization_singleton` enforces KENDRA/NILACHALA_KUTIRA/SMRUTI_MANDIRA/ADVISORY_BOARD and the central Kendra-parented Mahila Sangha, and it mints no sequence code). It exists to own the Advisory Board's correspondence register (reference numbers `NSSAB/{IN|OUT}/<FY>/<seq>`). The `ADVISORY_BOARD` governance *body* (`body_master`, `organization_pk` NULL, one seat per Sakha, §63 auto-grant) is deliberately NOT linked to that organization — the composite rule and nomination logic depend on it staying NULL-organization.
- **Sakha re-parent gotchas:** (1) the dev admin `SS1` holds NSS_ERP_ADMIN and is therefore EXEMPT and re-parents
  directly (decided by role, not by login — a manually-assigned non-GB Kendra Administrator still files a request); (2) a request needs a
  seated Kendra President or filing returns 422 (the final step is never skipped); (3) `create_organization`
  still sets a NEW Sakha's initial parent directly (there is no prior parent to move from); (4) a direct
  Kendra GB change cancels any open request for that Sakha as superseded; (5) the approval authority is
  recomputed live from the seat at decision time — the captured `assigned_person_pk` is display only.
- **Sakha Asana is a full Sakha** (owner 2026-10-31): `SAKHA_LIKE_ORG_TYPES` (`api/helpers.py`; SQL
  `nss.fn_is_sakha_like_org_type()` in `ddl/02_organization/10_`; JS `NSS.SAKHA_LIKE_ORG_TYPES`) covers
  SAKHA_SANGHA + SAKHA_ASANA for governing body, President, members, attendance, correspondence and
  re-parenting; never hard-code `'SAKHA_SANGHA'` (`tests/api/test_sakha_asana_parity.py` enforces an
  allow-list). The wing parents (Kumari, Sevak, local Mahila Sangha, Paribarik Asana) are the same
  Sakha-like set in `ALLOWED_PARENT_TYPES` (owner 2026-10-31, GDR-008 `Approved`; amends ORG-BR-091/092/094);
  the Kumari/Sevak one-per-parent trigger needed no change. Still SAKHA_SANGHA-specific on purpose: ORG-BR-096
  (an Asana is never created via `create_organization`), ORG-BR-098 premises, id-sequence/code generation.
- **Null-organization scopes:** `rbac_service.NULL_ORG_SCOPE_ORG_TYPE` / `NULL_ORG_SCOPE_BODY_TYPES` map
  `KENDRA_MAHILA_SANGHA` and `ADVISORY_BOARD` to organizations/bodies; `ADVISORY_BOARD` org
  `organization_name` is immutable (`helpers.require_org_name_mutable`). Decisions are recorded in
  GDR-005..009, all status `Approved` (2026-11-01, on the project owner's instruction; no separate NSS Governing Body minutes in the repo).
- **ORG-BR-099:** Anchalika/Zilla/Patha Chakra organizations may carry country/state/district but
  never a premises address (DB-trigger enforced).
- **Search:** member search is 7-field, person search 4-field, trigram threshold 0.45;
  email-shaped input is reduced with `re.split(r'[.@]', q)[0]`.
- **Aadhaar** (GDR-011, Proposed; legal confirmation outstanding): the full 12-digit number is optionally captured (`aadhaar_number` on registration, admin create/edit person, claim edit) and stored by `aadhaar_service.set_person_aadhaar()` as AES-256-GCM ciphertext (+ HMAC-SHA256 hash with a separate pepper, + derived last-4); keys only in the environment. `aadhaar_encrypted`/`aadhaar_hash` are never returned; `aadhaar_last4`/`aadhaar_full_on_file` only to the person or a scoped `PERSON_VIEW_SENSITIVE` holder; the decrypted number only from the audited, rate-limited `GET /person/persons/{pk}/aadhaar`. Without keys a capture is 503. The audit trigger redacts the columns' values.
- **Sangha Sevi creation has one owner:** every runtime path (claim approval, `admin.py::create_user()`,
  `create_sangha_sevi()`) calls `helpers.create_sangha_sevi_with_home_affiliation()`, the only
  `INSERT INTO nss.sangha_sevi` under `api/` (enforced by `tests/api/test_sangha_sevi_insert_parity.py`).
- **Role assignment guard:** only `NSS_ERP_ADMIN` and `NSS_ERP_KENDRA_ADMIN` hold
  `ADMIN_ROLE_MANAGE`; see the self-assignment paragraph above.
- **Admin bootstrap** runs after the schema exists but before the audit trigger, so the admin and
  seed rows have no audit history. `bootstrap_admin.py` needs a runtime Argon2 hash, which is why it
  is Python, not SQL.
- **Attendance:** Membership Sakha ≠ Attendance Sakha; Attendance Review is not permission-gated
  but seat-gated (see Key workflows #5).
- **CSP:** no inline event handlers anywhere in `frontend/`; add third-party origins via
  `CSP_SCRIPT_SRC_EXTRA`/`CSP_STYLE_SRC_EXTRA`.
- **Password reset OTPs are never delivered** (`api/routers/auth.py` TODO); they are visible only
  via `otp_debug` when `DEBUG_MODE` is set. There is deliberately no `/forgot-password` page — the
  flow is inline on `/login`.
- **Recursive CTEs (2026-11-04):** every `WITH RECURSIVE` in `api/` (organization subtrees/ancestors, admin-scope resolution, membership/governance subtree checks, correspondence reply threads) carries a depth cap driven by the single constant `api/helpers.py::MAX_RECURSION_DEPTH` (20; the real hierarchy is ~5 levels) plus, for organization walks, a visited-path cycle guard, built from `recursive_anchor_cols`/`recursive_step_cols`/`recursive_guard`; the subtree walk used by `rbac_service` and the membership/governance checks exists once as `org_subtree_cte_sql()`. `/organization/hierarchy` keeps its documented UI cap of 10 (`HIERARCHY_MAX_DEPTH`). Legitimate trees return identical results. `tests/api/test_recursive_cte_guard.py` fails if a new `WITH RECURSIVE` lacks the guard.
- **Audit-actor FKs (2026-11-04):** every `*_by_sangha_sevi_pk` column of every `nss` table has a foreign key to `nss.sangha_sevi` via the catalog-driven patch `database/ddl/13_audit_actor_fk/01_audit_actor_fk_patch.sql` (build Phase 13c; `fk_<table>_<column>`, NOT VALID first then a VALIDATE attempt that only warns). A bogus actor uuid is rejected for every new/updated row; non-Sangha-Sevi actors must write NULL. `03_validate` warns on missing/NOT VALID actor FKs; dangling-value diagnostic SELECT: `database/scripts/README.md`. `system_event_log.actor_sangha_sevi_pk` is out of scope. Tests: `tests/db/test_audit_actor_fk.py` (never run against a DB).
- **Design-doc divergences** (not drift in code): the implemented `organization` table has
  `organization_code VARCHAR(10) NULL` and `short_code VARCHAR(5) NULL`, whereas
  `ORG-PENDING-001` froze `organization_short_code VARCHAR(5) NOT NULL`; seeded org-type codes are
  `ANCHALIKA_SANGHA`/`ZILLA_SANGHA`/`SAKHA_SANGHA` while the business rules use the short forms; the
  seeded `STATUS` category includes `SUSPENDED`, which ORG-BR-059 says is not an approved state;
  Family and Membership design docs are still `Version 1.0 DRAFT`.
- **Governance doc conflicts** (decide before implementing): Mahila Parichalana Mandali term is
  3 years in `governance/04_governance_business_rules.md` but 2 years in
  `mahila/04_mahila_business_rules.md`, and their lifecycle docs disagree on the reconstitution
  process; a `GOV-ORG-00X` rule-ID collision exists in the governance layer; two files are
  numbered `06` in `docs/03_Solution/modules/administration/`
  (`06_bootstrap_rbac_table_design.md`, `06_correspondence_register_erd.md`).
- **Programmes & Events (Module #21):** its owner decisions SOL-MOD21-006 are frozen (2026-12-12); the older SOL-MOD21-001..005 carry "Replaced" notes.
  `docs/03_Solution/modules/foundation/` describes 10 tables; Foundation implements more
  (e.g. `postal_code`, `city_village_postal_code_map`).

## Open questions / TODOs

- **`system_event_log` retention/growth:** append-only with no retention policy today (independent of the live-refresh feed, which no longer reads it). Owner decision needed if it grows large. Live refresh scope (batches 1 and 2) and what stays off the feed (election tally/ballots, attendance tables, id/credential counters, sessions): see CLAUDE.md Open items.

**Release / process**
- Tier 6 is released (`v0.12.0`, 2026-11-10: pushed, tagged, GitHub Release); the next release follows the same steps (tag, `docs/05_Releases/vX.Y.Z.md`, GitHub Release).
- Add the NSS Governing Body's own approval reference to GDR-005..009 if its minutes exist (the records are `Approved` on the project owner's instruction).
- Advisory Board meetings and decisions: decided 2026-12-14 (SOL-MOD21-006 §19, SOL-GOV-006: a meeting is a Governance record, not an event); only the database layer exists. **To do: adapt the API and UI** (`events.py` minutes/decisions, `event_service.can_see_minutes`, `finance_budget.py` / `finance_audit.py` references, `programme_type.is_system`, the event screens, the tests that still name `advisory_board_*`) and build the Governance meetings endpoints and screens.
- Existing DBs: run the diagnostic SELECT in `database/scripts/README.md` for duplicate singleton
  organizations before the next build (the singleton trigger never scans existing rows).
- Re-run the full suite (`python3 -m pytest`) on the post-fix tree to confirm the 2 failures from the owner's last DB run are gone, and open the newest UI (Assets & Property, Aadhaar, live refresh, audit diagnostics) in a browser/Playwright.
- Tags `v0.11.0`/`v0.12.0` are pushed and the GitHub Release is published (owner-confirmed 2026-11-10, as recorded in `CLAUDE.md`).
- Local Mahila Sangha now has a creation path (owner 2026-12-09, ORG-BR-096 amendment): automatic when a FEMALE member's Sakha affiliation is recorded (`helpers.insert_sakha_affiliation()` -> `api/services/local_mahila_service.py::ensure_for_affiliation()`, which also creates its empty Mahila Parichalana Mandali body) or manually via `POST /admin/organizations` type `MAHILA_SANGHA`; trigger `trg_enforce_kumari_sevak_one_per_sakha` (`ddl/02_organization/05_...sql`) allows one per Sakha and leaves the central (Kendra-parented) one to the singleton trigger; no back-fill for existing Sakhas; tests `tests/api/test_local_mahila*.py` (service file DB-free, API file never run). Paribarik Asana still has no creation path: owner to decide.
- Stale test fixture: `tests/api/test_membership.py:1193` calls undefined `_get_member_by_id` inside `test_kumari_transition_has_event`; it is `@pytest.mark.skip`-ped, so it never fails, but it predates and is unrelated to the 2026-10-30/31 work.

**Code**
- Share one helper for the three `INSERT INTO nss.sangha_sevi` paths, or decide they stay separate.
- Either apply `padding_length` in `next_id()` or drop the column.
- Assigning a role above the caller's own is unguarded (a Kendra Administrator can assign
  `NSS_ERP_ADMIN`).
- Deliver forgot-password OTPs (email/SMS).
- GDR-011 (Aadhaar capture + gated reveal): owner approval, legal/compliance confirmation, key management, retention and a browser check of the built forms / Reveal dialog are open; generate keys with `scripts/generate_aadhaar_keys.py` and set them locally/on Render.
- Correspondence: the `correspondence_finance_reference.financial_transaction_pk` FK is deferred
  until Finance; `CORR-BR-018` relationship types are PENDING; there is no reverse "replies to
  this" listing.
- `03_validate.sh`/`.ps1` stay existence-only for Family/Membership (intentional). `02_build.ps1` and `03_validate.ps1` have not been run on Windows.
- Keep `render_build.sh` in sync with `02_build.sh`: phase/file order is currently identical (checked 2026-10-30); remaining differences are intentional (see Setup).

**Design / governance decisions**
- Reconcile `organization_code`/`short_code`, org-type short forms and `SUSPENDED` with the frozen
  Organization docs, or update those docs (see Gotchas).
- Reconcile frozen docs that still describe `organization_type_master`/`organization_status_master`
  (`FK_DEPENDENCY_GRAPH.md`, `DDL_CREATION_ORDER.md`, `STD/02_naming_conventions.md`,
  `STD/03_master_data_catalog.md`) and Person's per-domain master tables with the `master_data`
  implementation.
- Freeze Family and Membership design docs against their implemented DDL.
- Decide the authoritative business-identifier suffix for `DATABASE_DESIGN_STANDARDS.md`.
- Resolve the Mahila term-length conflict, the `GOV-ORG-00X` collision and the duplicate `06`
  filename.
- Pending rules: `MEM-PENDING-001` (local Sakha number format / identity chain),
  `ATT-PENDING-001` (Visitor vs. approved Darshak threshold), `AP-066` (sacred articles:
  Assets vs. Heritage) — still PENDING after the Assets & Property implementation; owner decisions for
  GDR-010 (`Proposed`) are listed in its §7.
- Review/approve GDR-010 (the Assets & Property admin tabs are built, but never opened in a browser).
- Release the P&E work: no `v0.13.0` tag or release notes yet.
- Add `SOL-LIFE-001`/`SOL-LIFE-002` cross-references to the six lifecycle docs that restate the
  death-cascade rules.
- Deferred to later tiers: mobile/email verification, Organization contact-format CHECKs,
  inactive-person search, i18n, Kumari/Kishor/Sevak (Tier 9), Mahila (Tier 10).
