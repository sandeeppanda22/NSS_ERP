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
    "ADMIN_ACCESS_EXPLAINED": ("admin", "users"),     # photographed on the account page of the sample officer (role + scope)
    "MEMBER_ATT_REG_CREATE": ("member", "attendanceRegister"),
    "MEMBER_ATT_REG_MARK": ("member", "attendanceRegister"),
    "MEMBER_ATT_REG_CONFLICTS": ("member", "attendanceRegister"),
    "MEMBER_FIN_APPROVE": ("member", "finApprovals"),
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
    "MEMBER_SIGN_IN": ("public", "login"),
    "MEMBER_FORGOT_PASSWORD": ("public", "login"),
    "MEMBER_REGISTER": ("public", "register"),
    # topics about ONE record start on the LIST that holds it (PRE_CLICK then opens the sample row). Without these the
    # words-in-common rule picked the wrong screen: the election topics landed on the governance catalog, and the user
    # detail topic on #detail (the record page itself, which has no list to click a row in).
    "ADMIN_USER_DETAIL": ("admin", "users"),
    "ADMIN_GOV_ELECTION_STATUS": ("admin", "govElections"),
    "ADMIN_GOV_NOMINATIONS": ("admin", "govElections"),
    "ADMIN_GOV_RESET": ("admin", "govElections"),
    "ADMIN_GOV_RESULTS": ("admin", "govElections"),
}
OFFICER_SCREENS = {"attendanceRegister": "Attendance Register", "finApprovals": "Finance approvals"}   # key -> menu name

# Topics about ONE record: the sample record is opened first (a row of the screen's list), so the steps are photographed
# on the record's own page. (topic-code pattern, the text of the row to press).
PRE_CLICK = (
    (r"^ADMIN_ACCESS_EXPLAINED$", "Guide Officer"),
    (r"^ADMIN_USER_DETAIL$", "Guide Sample"),
    (r"^ADMIN_ASSET_(ACCESS|ARCHIVE|ASSIGN_CUSTODIAN|DOCUMENTS|EDIT|LIFECYCLE|MAINTENANCE|STATUTORY|TRANSFER_CUSTODY)$",
     "Guide Sample Property"),
    (r"^ADMIN_CORR_(RECORD|STATUS|RESPONSIBLE|HISTORY|REPLY|DOCUMENT|FINANCE|DISPATCH)$", "Guide sample letter"),
    (r"^ADMIN_GOV_(NOMINATIONS|RESULTS|RESET|ELECTION_STATUS)$", "Guide sample election"),
    (r"^ADMIN_DIR_PERSON_(EDIT|AADHAAR)$", "Guide Sample"),
)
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
    r"declare|nominate|apply →|override|escalate|defer|dispatch|register|detach|attach|overwrite|keep|"
    # a button whose WHOLE label is just "Reset" / "Add" / "Assign" is the window's own SAVE button ("Press Reset.",
    # "Press Add.", "Press Assign."), never an opener ("Reset…", "+ Add Value", "Reset Password" stay openers)
    r"^\s*(?:reset|add|assign)\s*$)", re.I)

QUOTED = re.compile(r"\"([^\"\n]{2,90})\"|“([^”\n]{2,90})”")
PRESS_WORD = re.compile(r"\b(?:Press|Click|Open|Choose|Tick)\s+([A-Z][\w&/+'’-]*(?:\s+[A-Z][\w&/+'’-]*){0,4})")
# A name of something on the screen written WITHOUT quotes: "Scope name", "Search Person", "Date paid".
PHRASE = re.compile(r"[A-Z][A-Za-z'’/&-]+(?:\s+[A-Za-z][A-Za-z'’/&-]*){0,3}")
START_WORDS = {
    "The", "A", "An", "Press", "Click", "Open", "Choose", "Type", "Then", "You", "Your", "If", "This", "That", "It", "Only",
    "Next", "After", "Before", "Each", "Every", "Any", "When", "While", "Use", "Look", "See", "Fill", "Tick", "Leave", "Write",
    "Pick", "Select", "Check", "Now", "Here", "There", "These", "Those", "Do", "Does", "Is", "Are", "No", "Not", "One", "Two",
    "Both", "All", "Some", "Many", "Also", "Once", "Until", "Under", "Above", "Below", "For", "In", "On", "At", "To", "Or", "And",
    "But", "So", "As", "Do", "Please", "Make", "Choose", "Enter", "Find", "Go", "Move", "Set", "Show", "Shows", "Say", "Says",
}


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


def extract_phrases(text, exclude=()):
    """Unquoted names (field and button names written as plain words), each with its shorter forms: longest first."""
    plain = QUOTED.sub(" ", text or "")
    groups = []
    for m in PHRASE.finditer(plain):
        words = m.group(0).split()
        while words and (words[0] in START_WORDS or words[0][0].islower()):
            words.pop(0)
        if not words:
            continue
        variants = []
        for n in range(min(len(words), 4), 0, -1):
            phrase = " ".join(words[:n])
            if len(phrase) >= 4 and phrase not in exclude and phrase not in variants:
                variants.append(phrase)
        if variants and variants not in groups:
            groups.append(variants)
    return groups[:6]


def search_items(text):
    """What to look for on the screen for one step: quoted words and 'Press X' (loose match), then plain names (strict)."""
    labels = extract_labels(text)
    items = [{"v": [label], "strict": False} for label in labels]
    items += [{"v": variants, "strict": True} for variants in extract_phrases(text, exclude=labels)]
    return items[:10]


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
    # Two member screens open only for a member who holds a task (the attendance marker; the approver with an entry waiting):
    # they are photographed as the sample OFFICER, never as the ordinary sample member.
    for code, screen in list(result.items()):
        if screen and screen != "UNMAPPED" and screen[0] == "member" and screen[1] in OFFICER_SCREENS:
            result[code] = ("officer", screen[1])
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


STATE = AUTO / "state.json"


def load_state():
    """{topic_code: fingerprint} of the topics already photographed: what tells a CHANGED topic from an unchanged one."""
    try:
        return json.loads(STATE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save_state(data):
    AUTO.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(data, indent=1, sort_keys=True), encoding="utf-8")


def topic_fingerprint(code, screen, rows):
    """A short code that changes when the topic's steps (text or picture names) or its screen change."""
    import hashlib

    material = json.dumps([code, list(screen) if screen else None, [[no, text, pic] for no, text, pic in sorted(rows)]],
                          ensure_ascii=False, sort_keys=True)
    return hashlib.sha1(material.encode("utf-8")).hexdigest()[:16]


# ── the browser part ────────────────────────────────────────────────────────────────

_FIND_AND_FRAME = """
([items, allowNav]) => {
  const norm = s => (s || '').replace(/\\s+/g, ' ').trim().toLowerCase();
  const visible = el => { const r = el.getBoundingClientRect(); const st = getComputedStyle(el);
    return r.width > 4 && r.height > 4 && st.visibility !== 'hidden' && st.display !== 'none'; };
  // The left menu and the top bar are framed ONLY when the step talks about the menu: a word such as "Membership" in a
  // Finance step must never land on the menu entry of the same name.
  const pool = [...document.querySelectorAll('button, a, label, th, h1, h2, h3, h4, summary, option, input, select, textarea, [role=tab], .tab-pill, .nav-item, .btn-action, .data-label, .form-label, .data-card-title')]
    .filter(visible)
    .filter(e => allowNav || !e.closest('.sidebar, .topbar'));
  document.querySelectorAll('[data-guide-frame]').forEach(el => { el.style.outline = el.dataset.guideOutline || ''; el.style.boxShadow = el.dataset.guideShadow || ''; el.removeAttribute('data-guide-frame'); });
  const hits = [];
  for (const item of items) {
    let el = null;
    for (const label of item.v) {
      const want = norm(label);
      if (want.length < 2) continue;
      el = pool.find(e => norm(e.innerText || e.textContent) === want || norm(e.placeholder) === want || norm(e.getAttribute('aria-label')) === want);
      // A name that merely STARTS a longer one counts only when it is long enough to be specific ("Date" must not frame "Date of Birth").
      if (!el) el = pool.find(e => { const t = norm(e.innerText || e.textContent); return t.length < 140 && ((want.length >= 7 && t.startsWith(want)) || (!item.strict && want.length > 8 && t.includes(want))); });
      if (el) break;
    }
    if (el && !hits.includes(el)) hits.push(el);
  }
  const boxes = [];
  for (const el of hits.slice(0, 4)) {
    el.dataset.guideFrame = '1'; el.dataset.guideOutline = el.style.outline; el.dataset.guideShadow = el.style.boxShadow;
    el.style.outline = '3px solid #e11d48'; el.style.boxShadow = '0 0 0 6px rgba(225,29,72,0.25)';
    boxes.push(el);
  }
  if (!boxes.length) return null;
  boxes[0].scrollIntoView({block: 'center', inline: 'nearest'});
  const rs = boxes.map(e => e.getBoundingClientRect());
  return {x: Math.min(...rs.map(r => r.left)), y: Math.min(...rs.map(r => r.top)),
          x2: Math.max(...rs.map(r => r.right)), y2: Math.max(...rs.map(r => r.bottom)),
          opener: boxes.map(e => (e.innerText || e.value || '').trim().slice(0, 60)), tags: boxes.map(e => e.tagName),
          framed: boxes.map(e => (e.innerText || e.value || e.placeholder || '').trim().slice(0, 40))};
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

    # A full retake (--force without --only) starts from an empty list; retaking some topics keeps the others' entries.
    manifest = {} if (force and not only) else load_manifest()
    state = {} if (force and not only) else load_state()
    skipped_topics = 0
    AUTO.mkdir(parents=True, exist_ok=True)
    if force and not only:
        for old in AUTO.glob("*.jpg"):                # a full retake starts clean: no picture of an older run is left unused
            old.unlink()
    stats = {"framed": 0, "state": 0, "screen": 0, "none": 0}
    report = {}
    failed = []

    token = cap.admin_token(base)
    sakha = cap.ensure_test_sakha(base, token)
    person_id, is_pending = cap.ensure_sample_member(base, token, sakha)
    if is_pending:
        sys.exit("The sample member is still pending: run scripts/capture_guide_screenshots.py once first.")

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        sessions = {}
        officer = {"id": None}

        def officer_login():
            """The sample officer (marker role, Treasurer seat, an expense waiting), made on first use."""
            if officer["id"] is None:
                officer["id"] = cap.ensure_officer_setup(base, token, sakha) or ""
            return officer["id"]

        def session(kind):
            if kind not in sessions:
                ctx = browser.new_context(viewport=cap.VIEWPORT)
                if kind != "public":
                    who = {"admin": cap.ADMIN_LOGIN, "member": person_id, "officer": None}[kind] or officer_login()
                    if not who:
                        ctx.close()
                        raise RuntimeError("the sample officer could not be prepared")
                    page = ctx.new_page()
                    cap.sign_in(page, base, who, cap.ADMIN_PASSWORD if kind == "admin" else cap.MEMBER_PASSWORD)
                    page.close()
                sessions[kind] = ctx
            return sessions[kind]

        def press_nav(page, label):
            """A sidebar entry by its WHOLE name (the entry "Sakha" must not be mistaken for "Sakha Transfer")."""
            page.locator("a.nav-item").filter(has_text=re.compile(rf"^\s*{re.escape(label)}\s*\d*\s*$")).first.click(timeout=8000)

        for code in sorted(by_topic):
            if only and code not in only:
                continue
            screen = screens.get(code)
            if not screen or screen == "UNMAPPED":
                stats["none"] += len(by_topic[code])
                if screen == "UNMAPPED":
                    failed.append(f"{code}: no screen could be worked out (add it to OVERRIDES)")
                continue
            kind, key = screen
            entry = manifest.setdefault(code, {})
            base_name = base_picture(screen)
            # A topic is retaken only when it is NEW or CHANGED (its text or its screen), when a picture of it is missing,
            # or when asked (--force / --only). Everything else is left exactly as it is, without even opening the screen.
            fingerprint = topic_fingerprint(code, screen, by_topic[code])
            wanted = [str(no) for no, text, pic in by_topic[code] if not pic]
            unchanged = (
                state.get(code) == fingerprint
                and all(n in entry and (IMG / entry[n]).exists() for n in wanted)
            )
            if unchanged and not (force or code in only):
                skipped_topics += 1
                for n in wanted:
                    stats["framed"] += 1
                continue
            for old in AUTO.glob(f"{code}-*.jpg"):     # the topic is taken afresh: no picture of an older text is left unused
                old.unlink()
            entry.clear()
            page = None
            try:
                if any(re.match(pattern, code) and row_text == "Guide Officer" for pattern, row_text in PRE_CLICK):
                    officer_login()                       # the account page of the sample officer must exist first
                page = session(kind).new_page()
                page.on("dialog", lambda d: d.dismiss())
                if kind == "public":
                    page.goto(f"{base}/{key}")
                elif kind == "officer":
                    page.goto(base + "/dashboard")
                    cap.settle(page)
                    press_nav(page, OFFICER_SCREENS[key])
                elif kind == "admin" and key.startswith("nav:"):
                    page.goto(f"{base}/admin")
                    press_nav(page, key[4:])
                elif kind == "admin":
                    page.goto(f"{base}/admin#{key}")
                else:
                    page.goto(base + "/dashboard")
                    cap.click_nav(page, member_labels.get(key, key))
                cap.settle(page)
                for pattern, row_text in PRE_CLICK:       # a topic about ONE record: open the sample record first
                    if re.match(pattern, code):
                        try:
                            cap.visible_text(page, row_text).click(timeout=20000)
                            cap.settle(page)
                        except Exception as exc:  # noqa: BLE001
                            failed.append(f"{code}: could not open the sample record '{row_text}' ({type(exc).__name__})")
                        break
            except Exception as exc:  # noqa: BLE001
                failed.append(f"{code}: could not open the screen {key} ({type(exc).__name__})")
                if page:
                    page.close()
                for no, text, pic in by_topic[code]:
                    if not pic and base_name:
                        entry[str(no)] = base_name
                        stats["screen"] += 1
                    elif not pic:
                        stats["none"] += 1
                continue

            seen = {}                                     # picture bytes -> file already written for this topic
            vw, vh = cap.VIEWPORT["width"], cap.VIEWPORT["height"]
            for no, text, pic in by_topic[code]:
                if pic:                                   # the guide text names its own picture: that one wins
                    entry.pop(str(no), None)
                    continue
                name = f"{code}-{no}.jpg"
                try:
                    items = search_items(text)
                    allow_nav = bool(re.search(r"\b(menu|sidebar|left side)\b", text, re.I))
                    box = page.evaluate(_FIND_AND_FRAME, [items, allow_nav]) if items else None
                    clip = _clip(box, vw, vh) if box else {"x": 0, "y": 0, "width": vw, "height": vh}
                    data = page.screenshot(type="jpeg", quality=70, clip=clip)
                    page.evaluate(_CLEAR)
                    if data in seen:                      # the same picture as an earlier step: one file, shared
                        entry[str(no)] = seen[data]
                    else:
                        (AUTO / name).write_bytes(data)
                        seen[data] = entry[str(no)] = f"auto/{name}"
                    stats["framed" if box else "state"] += 1
                    report[f"{code}-{no}"] = {"framed": box["framed"] if box else [], "looked_for": [i["v"][0] for i in items]}
                    # open what the step tells the reader to press, if (and only if) it merely opens something
                    if box and re.search(r"\b(press|click)\b", text, re.I):
                        for label, tag in zip(box["opener"], box["tags"]):
                            if tag in ("BUTTON", "A") and is_opener(label):
                                # A button with a title and a small subtitle ("Apply for Darshak" over "Attend at another
                                # Sangha") has two lines in innerText, but its raw text has NO gap between them
                                # ("...DarshakAttend..."), and a regular expression is tested against the raw text. So match
                                # the FIRST line only, as a prefix, when there is more than one line; a one-line label
                                # must still match in full. Any run of white space inside a line is accepted.
                                lines = [ln for ln in label.splitlines() if ln.strip()]
                                head_re = r"\s+".join(re.escape(word) for word in lines[0].split())
                                pattern = rf"^\s*{head_re}" + (r"\s*$" if len(lines) == 1 else "")
                                page.locator("button:visible, a:visible").filter(
                                    has_text=re.compile(pattern)).first.click(timeout=3000)
                                page.wait_for_timeout(700)
                                break
                except Exception as exc:  # noqa: BLE001
                    first_line = (str(exc).strip().splitlines() or [""])[0][:140]
                    failed.append(f"{code} step {no}: {type(exc).__name__}: {first_line}")
                    if base_name:
                        entry[str(no)] = base_name
                        stats["screen"] += 1
                    try:
                        page.evaluate(_CLEAR)
                    except Exception:  # noqa: BLE001
                        pass
            page.close()
            state[code] = fingerprint
            save_manifest(manifest)
            save_state(state)
        for ctx in sessions.values():
            ctx.close()
        browser.close()

    save_manifest(manifest)
    save_state(state)
    # What the setup helpers of capture_guide_screenshots.py could not do (the sample officer, the sample expense ...): they
    # record their reasons in that module's own list, which would otherwise never be shown here.
    for line in cap.FAILED:
        failed.append(f"setup: {line}")
    (AUTO / "report.json").write_text(json.dumps(report, indent=1, sort_keys=True), encoding="utf-8")
    print(f"Done: {skipped_topics} topics were already up to date and left alone. "
          f"{stats['framed']} steps with a red frame on what the step names, {stats['state']} steps showing the "
          f"screen as it is at that step, {stats['screen']} steps with the screen's own picture, {stats['none']} steps without a screen.")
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
