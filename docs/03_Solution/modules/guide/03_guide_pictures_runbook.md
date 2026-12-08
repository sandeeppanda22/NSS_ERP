# User Guide pictures: how to make and refresh them

Document ID: SOL-GUIDE-003 (runbook). Module: User Guide (`docs/03_Solution/modules/guide/`). Written 2026-12-08.
Related: `01_user_guide_solution.md` (design), `02_content_writing_rules.md` (how to write the text).

The guide text lives in the database (seed files in `database/seed/15_guide/`). The pictures are files in
`frontend/assets/img/guide/`. Two scripts make them. Both need the app to be running, and both are **incremental**: they take only
what is missing or changed.

## 1. What makes the pictures

| Script | Makes | Where it writes |
|---|---|---|
| `scripts/capture_guide_screenshots.py` | The pictures that the guide text names (about 123): every screen, the sign-in and registration pages, the forms behind "+ New" / "+ Add" buttons, the family menu and windows, the property, letter, finance and election windows, the Aadhaar windows | `frontend/assets/img/guide/*.png` |
| `scripts/guide_step_pictures.py` | One small picture for each step that has none written in the guide text (about 1,800), with a red frame round what the step names | `frontend/assets/img/guide/auto/*.jpg`, plus `auto/manifest.json` (which step has which picture) and `auto/state.json` (what was photographed) |

The guide page shows a picture written in the guide text first. If a step has none, it shows the picture from `auto/manifest.json`.
No database change and no rebuild is needed for the second kind.

## 2. The steps

Run everything from the repository root.

1. **Rebuild the database** (your usual full rebuild). This loads the guide text. Skip it if the text did not change.
2. **Start the app** on a port you will use for the scripts, for example:
   `python3 -m uvicorn api.main:app --port 8001`
3. **Optional, for the two Aadhaar pictures (development machine only):**
   `python3 scripts/generate_aadhaar_keys.py` prints two lines. Paste them into `api/.env` and restart the app. Without keys the app
   refuses to store the invented number (503) and those two pictures are skipped. The legal review (GDR-011) is still open and a lost
   key makes stored numbers unreadable, so do this only on your own machine.
4. **Make the main pictures** (in a second terminal):
   `python3 scripts/capture_guide_screenshots.py --base-url http://127.0.0.1:8001`
5. **Make the step pictures** (after step 4: it uses the sample member and Sakha that step 4 creates):
   `python3 scripts/guide_step_pictures.py --base-url http://127.0.0.1:8001`
6. **Check:** open `/guide` as the member (for example `P2`) and as an administrator (`SS1`). Read a few topics. Reload the page once
   after a new run.
7. **Send back** any line that starts with `FAILED` or `note:` so the script can be fixed.

## 3. Options

| Need | Command |
|---|---|
| Retake every main picture | `python3 scripts/capture_guide_screenshots.py --base-url ... --force` |
| Only one part of the main pictures | `--only core`, `--only screens` or `--only forms` |
| Retake the short-code pictures | `--reset-short-code` |
| Retake every step picture | `python3 scripts/guide_step_pictures.py --base-url ... --force` |
| Retake one topic | `python3 scripts/guide_step_pictures.py --base-url ... --only TOPIC_CODE --force` (repeat `--only` for several) |
| See which topic is on which screen, without a browser | `python3 scripts/guide_step_pictures.py --list` |

## 4. What "incremental" means

* `capture_guide_screenshots.py`: a picture that is already on disk is left alone. A part whose pictures are all there is skipped
  without opening a browser. A new screen or a new form added to its list is photographed alone. The first part runs anyway while the
  sample member is still waiting for approval (a new database).
* `guide_step_pictures.py`: a topic is retaken only when it is new, when its text or its screen changed, or when one of its pictures
  is missing. Unchanged topics are skipped without opening the screen. A retaken topic has its old pictures removed first.
* A rebuild of the database removes the sample data (the test Sakha, the sample members, family, property, letter, election and
  finance entries). The pictures stay. The scripts recreate the sample data only when a picture is missing and needs it.

## 5. When to rerun

| What changed | Run |
|---|---|
| A guide sentence | `guide_step_pictures.py` (the changed topic is retaken) |
| A new guide topic or step | `guide_step_pictures.py` |
| A new screen in the app | add it to `SCREEN_TIERS` in `capture_guide_screenshots.py`, then run it; then `guide_step_pictures.py` |
| A screen looks different (new buttons, new layout) | `capture_guide_screenshots.py --force`, then `guide_step_pictures.py --force` |
| A new button that opens a form | add it to `FORM_SHOTS` in `capture_guide_screenshots.py`, name the picture on its guide step, run it |
| A new picture inside a record-based part (family, property, letter, finance, election, Aadhaar) | write it in the part's function, add its file name to that part's list (`FAMILY_ROLES_PICTURES`, `ASSET_PICTURES`, ...) and to the guide step. A test checks that every listed picture is named by a guide step |
| A topic's screen is wrong or missing | `OVERRIDES` or `PRE_CLICK` in `guide_step_pictures.py` |

## 6. What the scripts will and will not do

* They open a real browser (Playwright) and use the application's own endpoints to create **clearly labelled sample data** ("Guide
  Sample", `@example.com`). They never change a real Sakha or member.
* They press only buttons that merely **open** something ("+ New ...", "Add", "Edit", "Reopen…", "Request ..."). They never press a
  button that saves, sends, deletes, approves or changes something, and they type nothing into forms.
* A window is photographed and then closed, never confirmed.
* The family attendance picture is drawn from **invented figures** (the page's own request is answered with them; nothing is stored).
* The invented Aadhaar number is stored for the sample member only when the Aadhaar keys are set. A rebuild removes it.

## 7. Known gaps

* The member **Attendance Register** and **Finance approvals** screens open only for a member who holds a task. The step-picture
  script makes a third dummy member, **"Guide Officer"**, for them (`ensure_officer_setup` in `capture_guide_screenshots.py`): the
  attendance-marker role for the test Sakha, the Treasurer seat of the test Sakha's Governing Body, and one sample expense
  (with its bill) submitted so that it waits for the Treasurer. Those topics are photographed signed in as the officer; the
  ordinary sample member (`P2`) is never given a role. The officer is also the person shown on the account page for the topic
  **How your admin access works**. A rebuild removes the officer; the script makes them again when a picture is missing.
* The "+ New year" form of Finance cannot be photographed while the current financial year is open (the button is hidden by design).
* A step that names nothing on the screen (an explanation) shows the screen as it is at that moment, with no red frame.
* A picture frame can still land on the wrong thing now and then: send the topic code and step number and it is fixed in
  `guide_step_pictures.py`.

## 8. The pictures in git

The main pictures (about 16 MB) and the step pictures (about 53 MB, `auto/*.jpg`) are committed with the application, together with
`auto/manifest.json` (the guide page needs it to find each step's picture) and `auto/state.json` (it tells the next incremental run
which topics are up to date). Only `auto/report.json`, the script's debug log, is ignored (`.gitignore`). A full retake rewrites about
1,000 files, so commit it only when the screens really changed: every committed version stays in the history. Nothing is committed by
the scripts.

## 9. Troubleshooting

| What you see | Meaning |
|---|---|
| `FAILED ...: button '...' on <tab> (TimeoutError)` | That button is not on the screen for the sample data (hidden by a rule). The picture is skipped. |
| `skipped the Aadhaar pictures (503)` | The Aadhaar keys are not set in `api/.env` (step 3). |
| `note: <TOPIC>: could not open the screen ...` | The screen could not be opened: wrong port, the app is not running, or the sample member lacks the role. |
| A picture looks stale in the browser | Reload `/guide`. Picture addresses carry the file's time, so a retaken file loads new. |
| `The sample member is still pending` | Run `capture_guide_screenshots.py` once first (it approves the sample member). |
