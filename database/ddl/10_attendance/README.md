# database/ddl/10_attendance/

Attendance module DDL — 4 tables (Tier 6, merged into `develop`), plus `event_attendance` (Tier 8, built in Phase 11h2; see below). Weekly Sangha Puja attendance, attendance
exceptions and the Attendance Review workflow. Built as Phase 11e of `02_build.sh`/`.ps1` and
`render_build.sh` (after Governance/Correspondence, before the Phase 12 writer grant and Phase 14
audit trigger, so both cover these tables). Design authority: `docs/03_Solution/modules/attendance/`
(frozen 2026-10-27).

| File | Table | Notes |
|---|---|---|
| `01_weekly_sangha_puja.sql` | `weekly_sangha_puja` | One event per Sakha per date (`UNIQUE (sakha_pk, puja_date)`). `sakha_pk` is a generic FK to `organization`; "Sakha only" (ATT-004) is enforced in the API, not the schema. SCHEDULED/CONDUCTED is derived from `puja_date`, never stored. |
| `02_weekly_sangha_puja_attendance.sql` | `weekly_sangha_puja_attendance` | One row per (puja, member), keyed on `sangha_sevi_pk`. `attendance_sakha_pk` is separate from the member's home Sakha (cross-Sakha / Darshak attendance); no `is_darshak` flag is stored. Status is a `master_data` FK (`ATTENDANCE_STATUS`). |
| `03_attendance_exception.sql` | `attendance_exception` | Date-ranged exception per member; type is a `master_data` FK (`ATTENDANCE_EXCEPTION_TYPE`); `to_date >= from_date` CHECK. |
| `04_attendance_review.sql` | `attendance_review` | Opened after 3 consecutive ABSENT; `assigned_to_role` CHECK (SECRETARY/PRESIDENT/PARICHALAK); status is a `master_data` FK. "One OPEN review per member" is enforced in the API, not by an index. |
| `05_attendance_live_version_index_patch.sql` | (index only) | Idempotent patch (not a table; run with `run_sql`/`Invoke-Sql` by `02_build.sh`/`.ps1` and `render_build.sh`): `idx_wspa_puja_last_change` on `weekly_sangha_puja_attendance (weekly_sangha_puja_pk, GREATEST(created_at, COALESCE(updated_at, created_at)))` serving the live-register cursor (`GET /attendance/pujas/{pk}/live`). `03_validate.sh`/`.ps1` check it exists. |
| `06_event_attendance.sql` | `event_attendance` | **Event attendance** (Tier 8, SOL-MOD21-006 §7; Attendance owns it under the frozen P&E BR-029). Records who was PRESENT at a Programmes & Events event, either for the WHOLE event (`event_day_pk` NULL) or for one `event_day`. Both kinds may be used at the same event (owner 12-12-2026). There is no ABSENT row. Walk-ins are allowed (no registration needed). One live row per (day, member) and one whole-event row per (event, member); a mistaken row is soft deleted; `created_by_sangha_sevi_pk` is the marker. **Built in Phase 11h2, NOT 11e**, because it points at `event` / `event_day`. Separate from the weekly Puja (Gate F). Kept off the live-refresh feed, like every attendance table. Instead it is marked LIVE like the weekly Puja register (owner 12-12-2026): it has its own poll `GET /attendance/events/{pk}/live` (since + ETag, per-row version), served by the index `idx_event_attendance_last_change`, the same expression as `idx_wspa_puja_last_change`. |
| `07_event_attendance_guard.sql` | (trigger only) | Idempotent: `trg_event_attendance_day_guard`, so a day, when given, belongs to the row's own event. It reuses `nss.fn_event_day_matches_event()` from `ddl/16_programmes_events/13_programmes_events_guards.sql`, so it runs after that file. |

Reference data (`ATTENDANCE_STATUS`, `ATTENDANCE_EXCEPTION_TYPE`, review statuses) is seeded in
`database/seed/01_foundation/02_master_data.sql`; RBAC (`ATTENDANCE_VIEW`/`ATTENDANCE_MANAGE`,
`NSS_ERP_ATTENDANCE_MARKER`) in `database/seed/00_bootstrap/`.

API: `api/routers/attendance.py` + `api/schemas/attendance.py`. `03_validate.sh`/`.ps1` run
existence checks for these tables (no seed). API/security pytest coverage: `tests/api/test_attendance.py`, `tests/security/test_attendance_security.py` (fixtures in `tests/attendance_support.py`; first exercised in the owner's full DB run of 2026-11; per-test results not recorded here). There is no `tests/db` schema test for these tables.

Folder index: [`../README.md`](../README.md). Deep doc: `docs/PROJECT_DOCUMENTATION.md`.
