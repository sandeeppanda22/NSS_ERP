#!/usr/bin/env python3
"""
One picture for EVERY step of the User Guide (owner request 2026-12-06: "images for every step of every feature").

How it works (nothing here changes the app or the database):
  * Each guide topic belongs to one screen (tour mapping + prefix rule + OVERRIDES below).
  * For each step the script opens that screen in a real browser, finds the buttons / fields / headings the step names
    (the words in quotes, and the word after "Press ...") and draws a RED FRAME around them, then saves a small JPEG
    to frontend/assets/img/guide/auto/<topic>-<step>.jpg.
  * A step that names a button which only OPENS something (a "+ New ..." / "Add ..." / "Edit" button) is followed by a real
    click, so the next steps are photographed with the form or window open. Buttons that would SAVE, SEND, DELETE, APPROVE or
    change anything are never clicked (BLOCKED below). Nothing is ever typed or saved.
  * A step whose words were not found on the screen still gets the screen's own picture (admin-screen-<key>.png /
    member-screen-<key>.png), so no step is left without a picture.
  * manifest.json (same folder) says which file belongs to which step; api/routers/guide.py reads it, so NO database
    change or rebuild is needed to show the pictures. A picture written in the guide text itself always wins.

Usage (the app must be running; run scripts/capture_guide_screenshots.py first so the sample Sakha and member exist):
    python3 scripts/guide_step_pictures.py --base-url http://127.0.0.1:8010
Options: --only TOPIC_CODE (repeatable) to redo one topic; --force to retake pictures that exist; --list to print the
topic -> screen mapping without opening a browser.
"""

import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
IMG = REPO / "frontend" / "assets" / "img" / "guide"
AUTO = IMG / "auto"
MANIFEST = AUTO / "manifest.json"
SEED_DIR = REPO / "database" / "seed" / "15_guide"

sys.path.insert(0, str(REPO))

# Topics whose screen cannot be read from their code. ("admin"|"member", screen key) or None = no screen of its own
# (the topic is about signing in, the guide itself, ...): those steps get no automatic picture.
OVERRIDES = {
    "ADMIN_ACCESS_EXPLAINED": None,
    "ADMIN_SET_SAKHA_SHORT_CODE": ("admin", "organizations"),
    # accounts (the windows are opened from the Users list)
    "ADMIN_ACCOUNT_STATUS": ("admin", "users"),
    "ADMIN_ASSIGN_ROLE": ("admin", "users"),
    "ADMIN_CREATE_ACCOUNT": ("admin", "users"),
    "ADMIN_RESET_PASSWORD": ("admin", "users"),
    # governance
    "ADMIN_GOV_ACTING_ADD": ("admin", "govAssignments"),
    "ADMIN_GOV_ACTING_END": ("admin", "govAssignments"),
    "ADMIN_GOV_BODY_ADD": ("admin", "govBodies"),
    "ADMIN_GOV_BODY_EDIT": ("admin", "govBodies"),
    "ADMIN_GOV_BODY_TYPE": ("admin", "govCatalog"),
    "ADMIN_GOV_POSITION": ("admin", "govCatalog"),
    # attendance, finance
    "ADMIN_ATT_REVIEW_ACTIONS": ("admin", "attReviews"),
    "ADMIN_FIN_ACCOUNT": ("admin", "finSetup"),
    "ADMIN_FIN_GATEWAY": ("admin", "finSetup"),
    "ADMIN_FIN_BYELAW": ("admin", "finTransactions"),
    # organization dashboards: opened from the sidebar group "Dashboards" ("nav:<label>")
    "ADMIN_DASH_KENDRA": ("admin", "nav:Kendra"),
    "ADMIN_DASH_ANCHALIKA_ZILLA": ("admin", "nav:Anchalika"),
    "ADMIN_DASH_PATHA_MAHILA": ("admin", "nav:Sakha"),
    # member side
    "MEMBER_ADDRESS": ("member", "personal"),
    "MEMBER_SESSIONS": ("member", "personal"),
    "MEMBER_APPLY_DARSHAK": ("member", "membership"),
    "MEMBER_SAKHA_TRANSFER": ("member", "membership"),
    "MEMBER_APPLICATION_DECIDE": ("member", "sendApplication"),
    "MEMBER_APPLICATION_WRITE": ("member", "sendApplication"),
    "MEMBER_SIGN_IN": None,
    "MEMBER_FORGOT_PASSWORD": None,
    "MEMBER_REGISTER": None,
}
# Any other ADMIN_DASH_* / MEMBER_DASH* topic: the Sakha dashboard (admin) or the first screen after sign-in (member).
PREFIX_DEFAULTS = (
    ("ADMIN_DASH_", ("admin", "nav:Sakha")),
    ("MEMBER_DASH", ("member", "pendingItems")),
    ("MEMBER_DASHBOARD", ("member", "pendingItems")),
)

# Buttons that only OPEN something: the script may press them so the following steps show the opened box.
OPENERS = re.compile(
    r"^\s*(\+|add\b|new\b|edit\b|reopen|request\b|reset|propose|change status|assign\b|apply for|create my|own family|"
    r"reveal aadhaar|short code|mark attendance|edit attendance|\+ new|more options)", re.I)
# Buttons that must NEVER be pressed by this script (they save, send, delete, approve or change something).
BLOCKED = re.compile(
    r"(save|submit|confirm|delete|remove|approve|reject|send|issue|record|switch|activate|deactivate|close|cancel|"
    r"create (head|event|family|organization|person|account|election)|post\b|settle|archive|dispose|retire|revoke|"
    r"declare|nominate|apply →|override|escalate|defer|dispatch|register|detach|attach|overwrite|keep)", re.I)

QUOTED = re.compile(r"\"([^\"\n]{2,90})\"|“([^”\n]{2,90})”")
PRESS_WORD = re.compile(r"\b(?:Press|Click|Open|Choose|Tick)\s+([A-Z][\w&/+'’-]*(?:\s+[A-Z][\w&/+'’-]*){0,4})")


def extract_labels(text):
    """The words of a step that name something on the screen: quoted words first, then the word after 'Press ...'."""
    found = []
    for a, b in QUOTED.findall(text or ""):
        label = (a or b).strip().rstrip(".…:,")
        if label and label not in found:
            found.append(label)
    for m in PRESS_WORD.finditer(text or ""):
        label = m.group(1).strip()
        if label and label not in found:
            found.append(label)
    return found[:4]


def is_opener(label):
    return bool(OPENERS.search(label)) and not BLOCKED.search(label)


def topic_screens(topic_codes):
    """{topic_code: ('admin'|'member', screen_key) or None} from the tour mapping, the prefix rule and OVERRIDES."""
    from tests.ui.test_ui_guide_coverage import ADMIN_HAS_A_TOPIC, MEMBER_HAS_A_TOPIC

    tours = [(code, ("admin", key)) for key, code in ADMIN_HAS_A_TOPIC.items()]
    tours += [(code, ("member", key)) for key, code in MEMBER_HAS_A_TOPIC.items()]
    result = {}
    for code in topic_codes:
        if code in OVERRIDES:
            result[code] = OVERRIDES[code]
            continue
        default = next((screen for prefix, screen in PREFIX_DEFAULTS if code.startswith(prefix)), None)
        if default:
            result[code] = default
            continue
        tokens = code.split("_")
        best, best_len = None, 0
        for tour_code, screen in tours:
            shared = 0
            for a, b in zip(tokens, tour_code.split("_")):
                if a != b:
                    break
                shared += 1
            if shared > best_len or (shared == best_len and best is not None and tour_code == code):
                best, best_len = screen, shared
        # ADMIN_<AREA>_... must agree at least on the area; on a tie the first tour of the area wins
        result[code] = best if best_len >= 2 else "UNMAPPED"
    return result


def read_seed():
    """({topic_code: audience}, [(topic_code, step_no, text)]) from the seed files, by the repo's own parser."""
    from tests.db.test_guide_seed_shape import FILES, parse_file

    audiences, steps = {}, []
    for path in FILES:
        data = parse_file(path)
        for row in data["topics"]:
            audiences[row[0]] = row[1]
        for row in data["steps"]:
            steps.append((row[0], row[1], row[2], row[3]))
    return audiences, steps


def base_picture(screen):
    """The screen's own survey picture (made by capture_guide_screenshots.py), or None."""
    if not screen or screen == "UNMAPPED":
        return None
    name = f"{screen[0]}-screen-{screen[1]}.png"
    return name if (IMG / name).exists() else None


def load_manifest():
    try:
        return json.loads(MANIFEST.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save_manifest(data):
    AUTO.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(data, indent=1, sort_keys=True), encoding="utf-8")


# ── the browser part ────────────────────────────────────────────────────────────────

_FIND_AND_FRAME = """
([labels]) => {
  const norm = s => (s || '').replace(/\\s+/g, ' ').trim().toLowerCase();
  const visible = el => { const r = el.getBoundingClientRect(); const st = getComputedStyle(el);
    return r.width > 4 && r.height > 4 && st.visibility !== 'hidden' && st.display !== 'none'; };
  const pool = [...document.querySelectorAll('button, a, label, th, h1, h2, h3, h4, summary, option, input, select, textarea, [role=tab], .tab-pill, .nav-item, .btn-action, .data-label, .form-label')]
    .filter(visible);
  document.querySelectorAll('[data-guide-frame]').forEach(el => { el.style.outline = el.dataset.guideOutline || ''; el.style.boxShadow = el.dataset.guideShadow || ''; el.removeAttribute('data-guide-frame'); });
  const hits = [];
  for (const label of labels) {
    const want = norm(label);
    if (want.length < 2) continue;
    let el = pool.find(e => norm(e.innerText || e.textContent) === want || norm(e.placeholder) === want || norm(e.getAttribute('aria-label')) === want);
    if (!el) el = pool.find(e => { const t = norm(e.innerText || e.textContent); return t.length < 140 && (t.startsWith(want) || (want.length > 5 && t.includes(want))); });
    if (el && !hits.includes(el)) hits.push(el);
  }
  const boxes = [];
  for (const el of hits) {
    el.dataset.guideFrame = '1'; el.dataset.guideOutline = el.style.outline; el.dataset.guideShadow = el.style.boxShadow;
    el.style.outline = '3px solid #e11d48'; el.style.boxShadow = '0 0 0 6px rgba(225,29,72,0.25)';
    boxes.push(el);
  }
  if (!boxes.length) return null;
  boxes[0].scrollIntoView({block: 'center', inline: 'nearest'});
  const rs = boxes.map(e => e.getBoundingClientRect());
  return {x: Math.min(...rs.map(r => r.left)), y: Math.min(...rs.map(r => r.top)),
          x2: Math.max(...rs.map(r => r.right)), y2: Math.max(...rs.map(r => r.bottom)),
          opener: hits.map(e => (e.innerText || e.value || '').trim().slice(0, 60)), tags: hits.map(e => e.tagName)};
}
"""

_CLEAR = """
() => document.querySelectorAll('[data-guide-frame]').forEach(el => { el.style.outline = el.dataset.guideOutline || ''; el.style.boxShadow = el.dataset.guideShadow || ''; el.removeAttribute('data-guide-frame'); })
"""


def _clip(box, vw, vh, width=1000, height=620):
    """A crop of the page around the framed things, kept inside the window."""
    cx, cy = (box["x"] + box["x2"]) / 2, (box["y"] + box["y2"]) / 2
    w, h = min(width, vw), min(height, vh)
    x = max(0, min(cx - w / 2, vw - w))
    y = max(0, min(cy - h / 2, vh - h))
    return {"x": x, "y": y, "width": w, "height": h}


def run(base, only, force):
    from playwright.sync_api import sync_playwright

    spec = importlib.util.spec_from_file_location("capture_guide_screenshots", REPO / "scripts" / "capture_guide_screenshots.py")
    cap = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cap)

    audiences, steps = read_seed()
    screens = topic_screens(sorted(audiences))
    by_topic = {}
    for code, no, text, picture in steps:
        by_topic.setdefault(code, []).append((no, text, picture))
    member_labels = {key: label for tier in cap.SCREEN_TIERS.values() for key, label in tier["member"]}

    manifest = load_manifest()
    AUTO.mkdir(parents=True, exist_ok=True)
    made = shared = skipped = 0
    failed = []

    token = cap.admin_token(base)
    sakha = cap.ensure_test_sakha(base, token)
    person_id, is_pending = cap.ensure_sample_member(base, token, sakha)
    if is_pending:
        sys.exit("The sample member is still pending: run scripts/capture_guide_screenshots.py once first.")

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        sessions = {}

        def session(kind):
            if kind not in sessions:
                ctx = browser.new_context(viewport=cap.VIEWPORT)
                page = ctx.new_page()
                cap.sign_in(page, base, cap.ADMIN_LOGIN if kind == "admin" else person_id,
                            cap.ADMIN_PASSWORD if kind == "admin" else cap.MEMBER_PASSWORD)
                page.close()
                sessions[kind] = ctx
            return sessions[kind]

        for code in sorted(by_topic):
            if only and code not in only:
                continue
            screen = screens.get(code)
            if not screen or screen == "UNMAPPED":
                skipped += len(by_topic[code])
                if screen == "UNMAPPED":
                    failed.append(f"{code}: no screen could be worked out (add it to OVERRIDES)")
                continue
            kind, key = screen
            todo = [(no, text, pic) for no, text, pic in by_topic[code]
                    if force or not (AUTO / f"{code}-{no}.jpg").exists()]
            entry = manifest.setdefault(code, {})
            base_name = base_picture(screen)
            # steps that already have a picture of their own in the guide text keep it
            for no, text, pic in by_topic[code]:
                if pic:
                    entry.pop(str(no), None)
                elif str(no) not in entry and base_name:
                    entry[str(no)] = base_name
                    shared += 1
            if not [t for t in todo if not t[2]]:
                continue
            page = None
            try:
                page = session(kind).new_page()
                page.on("dialog", lambda d: d.dismiss())
                if kind == "admin" and key.startswith("nav:"):
                    page.goto(f"{base}/admin")
                    cap.click_nav(page, key[4:])
                elif kind == "admin":
                    page.goto(f"{base}/admin#{key}")
                else:
                    page.goto(base + "/dashboard")
                    cap.click_nav(page, member_labels.get(key, key))
                cap.settle(page)
            except Exception as exc:  # noqa: BLE001
                failed.append(f"{code}: could not open the screen {key} ({type(exc).__name__})")
                if page:
                    page.close()
                continue
            for no, text, pic in by_topic[code]:
                if pic or (no, text, pic) not in todo:
                    continue
                labels = extract_labels(text)
                try:
                    box = page.evaluate(_FIND_AND_FRAME, [labels]) if labels else None
                    if box:
                        vw, vh = cap.VIEWPORT["width"], cap.VIEWPORT["height"]
                        name = f"{code}-{no}.jpg"
                        page.screenshot(path=str(AUTO / name), type="jpeg", quality=72, clip=_clip(box, vw, vh))
                        entry[str(no)] = f"auto/{name}"
                        made += 1
                        page.evaluate(_CLEAR)
                        # open what the step tells the reader to press, if (and only if) it merely opens something
                        if re.match(r"^\s*(press|click|open)\b", text, re.I):
                            for label, tag in zip(box["opener"], box["tags"]):
                                if tag in ("BUTTON", "A") and is_opener(label):
                                    page.locator("button:visible, a:visible").filter(
                                        has_text=re.compile(rf"^\s*{re.escape(label)}\s*$")).first.click(timeout=3000)
                                    page.wait_for_timeout(700)
                                    break
                except Exception as exc:  # noqa: BLE001
                    failed.append(f"{code} step {no}: {type(exc).__name__}")
                    try:
                        page.evaluate(_CLEAR)
                    except Exception:  # noqa: BLE001
                        pass
            page.close()
            save_manifest(manifest)
        for ctx in sessions.values():
            ctx.close()
        browser.close()

    save_manifest(manifest)
    print(f"Done: {made} step pictures made, {shared} steps share their screen's picture, {skipped} steps have no screen.")
    for line in failed:
        print("  note:", line)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--base-url", default="http://127.0.0.1:8010")
    parser.add_argument("--only", action="append", help="topic code to (re)do; repeatable")
    parser.add_argument("--force", action="store_true", help="retake pictures that already exist")
    parser.add_argument("--list", action="store_true", help="print the topic -> screen mapping and exit")
    args = parser.parse_args()
    if args.list:
        audiences, _ = read_seed()
        for code, screen in sorted(topic_screens(sorted(audiences)).items()):
            print(f"{code:48s} {screen}")
        return
    run(args.base_url.rstrip("/"), set(args.only or []), args.force)


if __name__ == "__main__":
    main()
