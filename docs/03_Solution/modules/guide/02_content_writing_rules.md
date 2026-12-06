# User Guide — how to write a guide area (rules for writers)

Status: in force from 2026-12-05 (owner request: the guide must cover every screen, button and feature, for readers with no
technical background). Companion to `01_user_guide_solution.md` (SOL-GUIDE-001). Everything here is checked by tests; if a
rule and a test disagree, fix the text, not the test.

## 1. What you write

One seed file per area in `database/seed/15_guide/`, named `NN_guide_content_en_<area>.sql`. **Copy
`06_guide_content_en_admin_accounts.sql` exactly** (header comment, then three INSERT statements: topics, steps, FAQs; each ends
`ON CONFLICT (...) DO NOTHING;`). For every screen of your area write:

1. **One tour topic**, titled "<Screen name> section by section": every heading, filter, field, column, button, tag and message
   on the screen, in screen order, one step per part, with what each does and who sees it.
2. **One task topic for every action** that opens a form or window or changes data (create, edit, approve, reject, delete,
   assign, close, download ...), in the order the person does it, with every message exactly as the code shows it.
3. **3 to 6 FAQs** per area: the questions a person is likely to ask ("Why can I not ...?", "What does ... mean?").

## 2. Where the facts come from (never from memory, never guessed)

- The screen's template. Find its container with Grep: `x-show="activeTab === 'KEY'"` in `frontend/admin.html`, or
  `x-show="tab === 'KEY'"` in `frontend/dashboard.html`. Windows (modals) are often outside the container: search for the
  heading text or the opening flag (`x-if="showXModal"`).
- The checklist: `python3 scripts/ui_inventory.py --screen KEY` lists every button, field (with choices), column, heading and
  the permission flag that shows it (`needs`). Everything it lists must be covered. Parts built by scripts at run time are
  listed under `script_rendered`: read the named script in `frontend/assets/js/` (for example `nss-person-info.js`).
- The page's script (`admin.js`, `dashboard.js`, `finance*.js`, `assets-property.js`, `org-dashboard.js` ...) for what each
  button does: confirmation texts, error messages, disabled conditions, defaults.
- The API router for the rules (who may do it, what is refused, limits): `api/routers/*.py`, `api/services/*.py`.
- If you cannot confirm a label, a message or a rule, **leave it out** and list it as "unverified" in your report. Never
  write "usually", "most members", "probably". A sentence that is not backed by the code is worse than a missing one.
- Do not copy developer words into the text (endpoint names, table names, flag names such as `canEditOrg`). Say who it is for
  in plain words ("only an administrator who may manage users sees this button").

## 3. How it reads (readers are senior, non-technical people)

- Plain English, short sentences, one action per step ("Press Save." not "Save and confirm").
- Name every button and field exactly as it appears on screen. Put a button name as written ("Press Approve & Activate."),
  messages in quotes exactly as shown.
- Say what the person will see afterwards (a green message, the window closing, a number changing).
- Say who can do it and who cannot, from the `needs` flags and the router. Say what a refusal looks like.
- Do not describe things a screen cannot do ("no button to download") unless the person might expect it and the code confirms it.
- No jokes, no praise, no exclamation marks. No marketing words.

## 4. File format rules (the shape test enforces these)

- Topic: `('CODE', 'AUDIENCE', 'Section title', 'Title', $t$summary$t$, 'PERMISSION_OR_NULL', 'en', sort_order)`.
  `AUDIENCE` is `ADMIN` or `MEMBER`; the code starts with it. A MEMBER topic or FAQ has permission NULL.
  An ADMIN topic names ONE permission that exists in `database/seed/00_bootstrap/01_permission_master.sql`: the one that
  best identifies who gets the screen (look at the page's `can...` getter and at the router's `require_permission`); NULL
  means every admin sees it.
- Step: `('CODE', n, $s$text$s$, 'picture.png' or NULL, 'alt text' or NULL)`. Numbers run 1, 2, 3 ... with no gap, per topic.
  Text may not contain the characters `$s$`.
- FAQ: `('CODE', 'AUDIENCE', 'PERMISSION_OR_NULL', $q$question$q$, $a$answer$a$, 'en', sort_order)`.
- A single apostrophe inside a single-quoted title is doubled (`'An account''s details page'`).
- Codes: topics `ADMIN_<AREA>_<NAME>` or `MEMBER_<AREA>_<NAME>`; FAQs `ADMIN_FAQ_<NAME>` / `MEMBER_FAQ_<NAME>`. Codes must be
  unique across ALL files in the folder (the shape test checks), so keep your area prefix.
- `sort_order`: use only your assigned range; unique within the audience across all files (the shape test checks), topics and
  FAQs counted separately. Put each screen's tour first, then its tasks, in that screen's block of numbers.
- Pictures: the **first step of a tour** uses the screen's picture, exactly `admin-screen-<KEY>.png` or
  `member-screen-<KEY>.png`, with alt text. Use NULL for every other step. Do not invent other picture names.
- Section title = the area name, the same on every topic of the area.

## 5. What you must not touch

Write only your own seed file. Do not edit the build scripts, tests, READMEs, other seed files, the capture script or any
application code. If the app has a bug or an odd behaviour you notice, do not fix it: report it. Do not start servers or the
database and do not commit. Use only read-only shell commands (one command per call, no newlines), plus the two checks below.

## 6. Checks before you report

1. `python3 -m pytest tests/db/test_guide_seed_shape.py --noconftest -q -p no:cacheprovider` must pass (it reads all seed files,
   including those other writers are working on; if only a failure in someone else's file remains, say so).
2. `python3 -I scripts/guide_gap_report.py --screen KEY` for each of your screens: read the "not in the guide" lists and cover
   every real button and field. (Loading-state labels such as "Saving..." are false gaps.)
3. Re-read every message and label against the source once more.

## 7. Report back

List: the file written; for each screen KEY the code of its tour topic and its task topics; counts (topics, steps, FAQs);
everything you left out as unverified; app bugs or oddities found; anything that needs an owner decision.
