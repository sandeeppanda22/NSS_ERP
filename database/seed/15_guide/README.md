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

Rules for the text: plain words for readers with no technical background; every label, button and message read from the
page source (`frontend/dashboard.html`, `admin.html` and their scripts), never from memory; a screenshot file name is a
file in `frontend/assets/img/guide/`, made by `scripts/capture_guide_screenshots.py`. Progress: `scripts/guide_gap_report.py`.
Which app screens have a topic: `tests/ui/test_ui_guide_coverage.py`.
