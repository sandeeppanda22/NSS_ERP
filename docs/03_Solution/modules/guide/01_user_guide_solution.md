# SOL-GUIDE-001 — In-app User Guide

Status: **Built for Tier 1 (not yet applied to the dev database, not yet tested in a browser, no screenshots yet)**
Branch: `feature/guide` (from `develop`). Owner request 2026-12-04.

## 1. Purpose

A plain-language guide inside the app, for members and admins with no technical background. It explains, step by step with pictures, how to do the common tasks, and answers the questions people ask most often.

- **Members** see the **Member Guide** to everyone who is signed in.
- **Admins** also see the **Admin Guide**, but only the topics for the roles and areas they hold.
- The guide is reached from the **User Guide** link in the sidebar of the member dashboard and of the admin console, and directly at `/guide`.

## 2. Who sees what

| Part | Who sees it | Rule (enforced on the server) |
|---|---|---|
| Member topics and questions | Every signed-in user | `audience = 'MEMBER'` |
| Admin intro ("How your admin access works") | Anyone with admin access | `audience = 'ADMIN'`, `permission_code` empty |
| Other admin topics | Only people who hold the named permission | `audience = 'ADMIN'`, `permission_code` = the permission |

**Admin access** = the user holds at least one permission named by an active ADMIN topic. This is data-driven: adding an admin topic with a new permission makes that permission count as admin access, with no code change.

The filtering happens in `api/routers/guide.py`, not in the page. A member who calls the API directly still receives no admin text. The guide describes access; it never grants any.

## 3. Admin role vs admin scope (the explanation given in the guide)

- **Role** = what you may do (for example, approve registrations).
- **Scope** = where you may do it (for example, one Sakha only).
- A role is always held *for* a scope. Only the NSS ERP Administrator acts across every Sangha. The Kendra Governing Body roles also reach across NSS (the app treats KENDRA scope as NSS-wide, owner decision 2026-10-22). Every other admin acts only inside their own scope.

## 4. Data model (`database/ddl/15_guide/`)

| Table | Purpose |
|---|---|
| `nss.guide_topic` | One screen task: audience, section, title, one-line summary, permission needed, language, order |
| `nss.guide_step` | The numbered steps of a topic, each with an optional screenshot file name and alt text |
| `nss.guide_faq` | Questions and answers, with the same audience/permission rule |

All three carry the audit columns, soft delete (`is_active`) and `*_by_sangha_sevi_pk` actor columns. `permission_code` is a real foreign key to `nss.permission_master`.

The English content is **data**, seeded by `database/seed/15_guide/01_guide_content_en.sql`. It runs as an idempotent patch (`ON CONFLICT ... DO NOTHING`) on every build, so new rows reach existing databases and an admin's later edits in the database are not overwritten. Adding a language later is new rows with another `language_code`, not a code change.

Build wiring: Phase 11j in `02_build.sh`, `02_build.ps1` and `render_build.sh`, after the live-refresh triggers. The guide tables are **not** on the live-refresh feed (static content).

## 5. API and page

- `GET /api/v1/guide` — login only, no module permission (the guide describes access, it does not grant it). Returns `show_admin_guide`, `member_topics`, `admin_topics`, `member_faqs`, `admin_faqs`. Schemas in `api/schemas/guide.py`.
- `GET /guide` — static page `frontend/guide.html` with `frontend/assets/js/guide.js` and `frontend/assets/css/guide.css`. It contains no guide text; the text arrives from the API after sign-in.
- Page features: large text switch (remembered on the device), search across titles, steps, questions and answers, numbered steps, one topic open at a time, native questions-and-answers, Print button, "Picture coming soon" when a screenshot file is missing.
- No inline event handlers (CSP). Text is inserted as text, never as HTML.

## 6. Content plan

- **Tier 1 (built):** signing in, forgot password, registering, finding your way around the dashboard, personal details, membership and Patra cards, family, documents, sending a request. Admin: how access works, approving registrations, finding a member or a person, user accounts, organization hierarchy.
- **Tier 2 onwards:** Governance, Correspondence, Attendance, Assets & Property, then Finance (owner choice: tier by tier).
- **Wording rule:** every step names only what is on the screen today; checked against the templates (`dashboard.html`, `admin.html`, `login.html`, `register.html`). Where a label could not be confirmed, the step says so in plain words rather than guessing.

## 7. Screenshots

`scripts/capture_guide_screenshots.py` (Playwright, standard-library HTTP) writes the pictures named in the seed files into `frontend/assets/img/guide/`. It never changes a real Sakha: it creates a separate test Sakha ("Guide Sample Sakha"), registers one dummy member (`Guide Sample`, `@example.com`, no Aadhaar), sets the test Sakha's short code the way an administrator does (this also produces the pictures for the "Setting a Sakha's short code" topic), approves the member, and photographs the member and admin screens. Re-runnable; `--reset-short-code` retakes the short-code pictures. The dummy rows stay until the database is rebuilt (the app has no hard delete).

## 7a. Scope (owner decision 2026-12-05): everything

Status 2026-12-06: **every screen of the app has a tour topic** (13 member screens, 41 admin screens, plus the organization dashboards), with task topics and FAQs: 17 content files, about 245 topics, 1,950 steps, 140 FAQs (counted by `tests/db/test_guide_seed_shape.py`'s parser). The pictures of the screens are made (75). **Form pictures (2026-12-06, `--only forms`):** 24 "press + New / + Add" forms of the Admin Console (`FORM_SHOTS` in the capture script), the dummy member's family page and Add Member window (the family is created for the dummy member through the API), and the family attendance card drawn from INVENTED sample figures (`SAMPLE_FAMILY_ATTENDANCE`, answered to the page's own request, nothing stored). Their names are on the guide steps, so `test_every_picture_named_in_the_guide_content_exists` fails until the script has run. **Pictures that need records (2026-12-06, same `--only forms` run):** a second dummy member ("Guide Relative") is registered, approved and added to the sample family, for the family three-dot menu and the Make Head / Assign Admin windows; one sample property ("Guide Sample Property", held by the test Sakha) gives its record page, the maintenance, statutory and Attach document forms and the Record disposal window. Windows are opened and photographed, never confirmed. A sample letter ("Guide sample letter", filed in the test Sakha's register and answered by a reply, so it is Actioned) gives the record page, the Reassign Responsible Party card and the Reopen box. **Finance, election and Aadhaar pictures (2026-12-06, same run):** the script sets up a sample scope, head, income, fund, election and an INVENTED Aadhaar number for the dummy member (the app's own validator is imported to make it pass the checksum; it is stored only if the Aadhaar keys are set, otherwise the two Aadhaar pictures are skipped and reported) and photographs the transaction page, the step window, the receipt form, the Issue receipt window, the fund Activate window, the election page, the Add Nomination / Declare Result boxes, the Reset ballots card and the Reveal Aadhaar boxes; windows are never confirmed. Still without pictures: windows of the Kendra-only procedures (annual budget lines, audit, sinking fund), transfers and their approvals, UPI request cancellation, review decisions in Attendance, and Correspondence approval steps. The admin editor and Odia are not started.

The guide must cover every screen, button and feature: about 13 member screens and about 40 admin screens, built area by area (members, people and organizations, reference data, governance / correspondence / attendance, assets, finance, audit). Per screen: a "screen tour" topic naming every button and field as shown, plus how-to topics for each task, plus questions and pictures. Two rules keep it honest:

- **One seed file per area** in `database/seed/15_guide/` (`01_…` members and admin basics, `02_…` organizations, …). Every file is wired into all three build scripts; `tests/db/test_guide_schema.py` checks every file in the folder automatically.
- **Coverage test** `tests/ui/test_ui_guide_coverage.py`: every screen in `ADMIN_TAB_LABELS` / `TAB_LABELS` must have a guide topic or be on its "still to write" list, so a new screen cannot ship undocumented and the list only shrinks. "Has a topic" does not yet mean every button is covered; the screen tours come next.

Pace: one area per round, shown to the owner before the next.

### Tooling for "everything" (owner approved 2026-12-05)

- `scripts/ui_inventory.py` reads `admin.html` / `dashboard.html` and lists, per screen, every button, link, clickable row or chip, field (with its choices), table column, heading and helper text, each with the permission / role flags that show it (`needs`) and whether it repeats per row. `--screen <key>` prints one screen; `--json FILE` writes all. **Limit:** a few areas are drawn by scripts at run time (shared directives such as `x-person-form`); the inventory lists those under `script_rendered` and the matching script in `frontend/assets/js` must be read for that part. Tests: `tests/ui/test_ui_inventory.py` (every app screen must be found).
- `scripts/guide_gap_report.py` compares that inventory with the guide text and reports, per screen, which buttons and fields the guide does not mention yet. The match is by words, so common labels (Edit, Save, Cancel) are counted as covered anywhere: treat the figure as an upper bound, not proof.
- `scripts/capture_guide_screenshots.py --only screens` photographs every screen of a tier in one run (`SCREEN_TIERS`), the base picture of each screen's tour topic.

Method per area: run the inventory and the gap report, read the screen's code for the rules behind each button (who may use it), look at its picture, write the topic from those, then re-run the gap report.

## 8. Known gaps and decisions

- **The page matches the app (owner 2026-12-06: "redo the guide page, it should match our app"):** `frontend/guide.html` now uses the app's own shell (sidebar with "Go back to" links, "User Guide" tabs and the sections as menu items with counts; the same top bar with the user; the content area with `data-card` cards, `btn-action` buttons and `form-input`), through `NSSLayout.mixin()` / `initAuth` like the dashboard. ONE piece of markup serves the member and the admin guide (`visibleSections()`); the sidebar filters by section or shows only the questions; a picture opens full size when pressed (Esc or a press closes it). `guide.css` holds only what is specific to the guide. Tests: `tests/ui/test_ui_guide.py`. Not opened in a browser.
- **Plain words and a picture for every step (owner 2026-12-06: "images for every step ... a user guide which a 5 year old should understand"):** (1) ALL guide text (topic summaries, steps, questions, answers) was rewritten in very short, plain sentences, with every quoted screen label, code, number, permission, picture name and section title unchanged (a checker compared each file with the original: `/tmp/guide_check.py` during the rewrite). Topic TITLES were left as they were because steps quote them as cross-references. (2) `scripts/guide_step_pictures.py` makes one small JPEG per step in `frontend/assets/img/guide/auto/` plus `auto/manifest.json`: it opens the topic's screen, draws a red frame around what the step names, and presses only buttons that merely OPEN something (`OPENERS` / `BLOCKED`), so later steps show the opened form; a step whose words it cannot find gets the screen's own picture. `api/routers/guide.py` reads the manifest (no database change, no rebuild) and uses it ONLY when the guide text names no picture of its own. Tests: `tests/ui/test_ui_guide_step_pictures.py`. Not run in a browser yet; the pictures appear after `python3 scripts/guide_step_pictures.py --base-url ...`.
- **App fixes made from the writers' report (owner "go", 2026-12-06):** Registration Approvals menu now needs `MEMBERSHIP_APPROVE` or `ADMIN_USER_MANAGE` (`canOpenClaims`); Create Organization offers a Sakha administrator only Kumari / Sevak Sangha; Reset ballots wording says the ballots are kept (soft delete); Correspondence "Close or reopen" row (uses the unchanged `/transition`); Reference Data "Switch off / Switch on" (`PATCH /foundation/master-data/{pk}` accepts `is_active`, sets/clears `deleted_at`; `GET ...?include_inactive=true` for `FOUNDATION_MANAGE`; a switched-off value is not editable until switched on); Governance "Request removal / Approve removal / Reject removal" on the Assignments rows; plain words for PK / UUID / JSON labels; a Sakha's budget plan has its own "started" message. **Not changed on purpose:** the Finance "New event" form stays off the Heads page (owner decision, `tests/ui/test_ui_finance.py` — events have their own module); organization dashboards stay for people with an admin or office scope; Create Person's menu rule is unchanged. Tests: `tests/ui/test_ui_owner_fixes_2026_12_06.py`, `TestMasterDataSwitchOffAndOn` in `tests/api/test_foundation_writes.py`. Nothing here has been opened in a browser.
- **Password reset code is not delivered.** CLAUDE.md records that forgot-password OTPs are never sent. The guide therefore tells members to ask the Sangha office for a reset, and does not promise a code. Fix the delivery, then update the topic.
- **Admin editor (not built).** A screen in the admin console to edit topics, steps and questions without a developer. Planned after Tier 1 content is in and reviewed.
- **Odia.** Not started. Needs a translation pass; the schema already supports it.
- **Not applied yet.** The three tables and the seed have not been applied to the dev database in this session (no owner-role credentials available to the build), and the page has not been opened in a browser.

## 9. Tests

- `tests/api/test_guide.py` — member vs admin visibility, step order, the admin topics a permission unlocks (integration, needs DB).
- `tests/security/test_guide_security.py` — route matrix, anonymous 401, no admin text to members, exact response fields (integration).
- `tests/db/test_guide_schema.py` — tables, constraints, seeded content complete, permissions valid, idempotent seed, build-script wiring (the wiring and file checks run DB-free).
- `tests/ui/test_ui_guide.py` — the page loads its script and stylesheet, no inline handlers, no raw HTML insertion, sidebar links, route registration (DB-free).
