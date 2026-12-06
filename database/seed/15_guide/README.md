# database/seed/15_guide/

English text of the in-app User Guide (owner request 2026-12-04, SOL-GUIDE-001): topics, numbered steps and
frequently asked questions. Table design: `database/ddl/15_guide/README.md`. Run as Phase 11j of `02_build.sh`/`.ps1`
and `render_build.sh`, after the three guide tables exist.

Only idempotent patches: each file is run by `run_sql` / `Invoke-Sql` on EVERY build, and every `INSERT` ends in
`ON CONFLICT (...) DO NOTHING`, so a re-run never duplicates a row and never overwrites text an administrator edited.
The consequence to remember: **editing a sentence in one of these files does not change an existing database.** A
database is updated by a rebuild (the project's way: hard rebuild from the DDL, no fix scripts) or by editing the row.

One file per area, so a new area is a new file. Every file in this folder must be listed in all three build scripts
(`tests/db/test_guide_schema.py` checks that, and that every `INSERT` is idempotent).

| File | Area |
|---|---|
| `01_guide_content_en.sql` | Member: getting started, your details (Personal, Membership, Family tours), documents, applications; Admin: how access works and the basics (registrations, directories, user accounts, hierarchy) |
| `02_guide_content_en_organizations.sql` | Admin: Organizations (setting a Sakha's short code) |
| `03_guide_content_en_member_profile.sql` | Member: Personal and Membership tasks (details, addresses, sessions, Darshak, Sakha transfer) |
| `04_guide_content_en_member_lookup.sql` | Member: Find a Sakha, Member Directory |
| `05_guide_content_en_member_family_apps.sql` | Member: Pending Items, Family tasks, Applications tasks |
| `06_guide_content_en_admin_accounts.sql` | Admin: User Accounts list, an account's details page, reset password, create or restore a login, activate / lock / delete / reactivate, assign and revoke roles |
| `07_guide_content_en_admin_people_a.sql` | Admin: Registration Approvals, Sakha Transfer / Darshak, Member Credentials, Create Person, Create Sangha Sevi, Change Password |
| `08_guide_content_en_admin_people_b.sql` | Admin: Person Directory, Member Directory, Organization Hierarchy, Assign Sakhas, Organizations, Create Organization |
| `09_guide_content_en_admin_settings.sql` | Admin: Reference Data, Geography, Location Approvals, System Settings and Festival Calendar |
| `10_guide_content_en_governance.sql` | Governance, admin side (Body Types & Positions, Bodies, Assignments, Elections) and member side (Governance, Advisory Board) |
| `11_guide_content_en_correspondence.sql` | Admin: the Correspondence register |
| `12_guide_content_en_attendance.sql` | Attendance, admin side (Weekly Sangha Puja, Reviews, Watch List) and member side (Attendance, Attendance Register) |
| `13_guide_content_en_assets.sql` | Admin: Properties and Assets |
| `14_guide_content_en_finance_a.sql` | Admin Finance: Overview, Years & Scopes, Funds, Annual Budget, Annual Audit, Approval Rules, Sinking Fund Dues |
| `15_guide_content_en_finance_b.sql` | Finance: Transactions, Transfers, UPI Collections, Heads (admin) and Pranami, Finance approvals (member) |
| `16_guide_content_en_audit.sql` | Admin: System Event Log, Live Change Markers |
| `17_guide_content_en_dashboards.sql` | Organization dashboards (admin and member) |

Checks, all in `tests/`: `db/test_guide_seed_shape.py` (the text parses, codes and sort orders are unique, every step belongs to a topic,
permissions exist), `db/test_guide_seed_applies.py` (runs every file on PostgreSQL and rolls back), `db/test_guide_schema.py` (wiring in the
three build scripts), `ui/test_ui_guide_coverage.py` (every app screen has a tour), `ui/test_ui_guide.py` (every picture named exists).
How to write an area: `docs/03_Solution/modules/guide/02_content_writing_rules.md`.

Rules for the text: plain words for readers with no technical background; every label, button and message read from the
page source (`frontend/dashboard.html`, `admin.html` and their scripts), never from memory; a screenshot file name is a
file in `frontend/assets/img/guide/`, made by `scripts/capture_guide_screenshots.py`. Progress: `scripts/guide_gap_report.py`.
Which app screens have a topic: `tests/ui/test_ui_guide_coverage.py`.
