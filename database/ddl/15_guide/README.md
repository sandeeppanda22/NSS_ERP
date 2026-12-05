# database/ddl/15_guide/

The in-app User Guide (owner request 2026-12-04, SOL-GUIDE-001). Built as Phase 11j of `02_build.sh`/`.ps1` and
`render_build.sh`, after the live-refresh triggers and before the Phase 12 writer grant, so the writer grant and the
Phase 14 audit trigger cover these tables too. The API side is `api/routers/guide.py` (`GET /api/v1/guide`); the page
is `frontend/guide.html`. The guide text itself is data: see `database/seed/15_guide/`.

| File | Contents |
|---|---|
| `01_guide_topic.sql` | `nss.guide_topic`: one guide topic (a task or a screen tour). `audience` MEMBER or ADMIN, `section_title`, `title`, `summary`, `permission_code` (FK `permission_master`; NULL for every MEMBER topic, enforced by a CHECK), `language_code` (`en` now), `sort_order`. Unique per (`topic_code`, `language_code`). |
| `02_guide_step.sql` | `nss.guide_step`: the numbered steps of a topic (`step_no` from 1, unique per topic), `step_text`, and an optional `screenshot_file` / `screenshot_alt` (a file in `frontend/assets/img/guide/`). |
| `03_guide_faq.sql` | `nss.guide_faq`: questions and answers, same audience / permission / language rules as a topic. |

All three tables are existence-gated (`run_ddl`/`Invoke-Ddl`), carry the audit columns, `*_by_sangha_sevi_pk` actors and soft
delete (`is_active` + `deleted_at`, with a CHECK), and are audited by `fn_audit_trigger()`. They are not on the live-refresh
feed: the text is static between builds.

Visibility is decided on the server (`api/routers/guide.py`): a member sees the MEMBER rows; a person who holds the
`permission_code` of at least one ADMIN topic also sees the ADMIN rows whose permission they hold.

Tests: `tests/db/test_guide_schema.py`, `tests/api/test_guide.py`, `tests/security/test_guide_security.py`.
Validation: the "User Guide (Phase 11j)" section of `database/scripts/03_validate.sh`/`.ps1`.
