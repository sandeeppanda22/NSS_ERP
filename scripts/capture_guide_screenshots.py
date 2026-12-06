#!/usr/bin/env python3
"""
Capture the User Guide screenshots (SOL-GUIDE-001, section 7).

Writes the PNG files named in database/seed/15_guide/*.sql into
frontend/assets/img/guide/. Re-run it after a UI change to refresh the pictures.

What it does, in order:
  1. Signs in as the seeded administrator (API).
  2. Makes sure a separate TEST Sakha exists ("Guide Sample Sakha", created through the
     normal admin endpoint under the same parent as an existing Sakha), so no real Sakha
     record is changed.
  3. Makes sure ONE dummy member ("Guide Sample", @example.com, invented details, no
     Aadhaar number) is registered for the test Sakha, through the public registration
     endpoint. Re-runnable: an existing pending or approved sample member is reused, and a
     pending claim sitting on another Sakha is moved to the test Sakha.
  4. Takes the pre-sign-in pictures (sign-in page, forgot password).
  5. In the Admin Console (real browser, Playwright): sets the test Sakha's short code the
     way an administrator does (Organizations > Short Code), then takes the Registration
     Approvals pictures, approves the claim, and takes the Member Directory and User
     Accounts pictures.
  6. Signs in as the dummy member and takes the member dashboard pictures.

The dummy rows stay in the database (the app has no hard delete). They are tagged
@example.com / "Guide Sample"; rebuilding the database removes them.

Usage (the app must already be running; use a spare port so it never clashes):
    python3 -m uvicorn api.main:app --port 8010
    python3 scripts/capture_guide_screenshots.py --base-url http://127.0.0.1:8010

Options:
    --reset-short-code   clear the test Sakha's short code first, so the three
                         "set a short code" pictures can be retaken.
    --only core|screens|all
                         core    = the task pictures named in the guide steps (the steps above);
                         screens = ONE picture of EVERY screen of the chosen tier(s): all member
                                   screens, then all Admin Console screens, in a single run;
                         all     = both (default).
    --tier N             which screen-survey tier(s) to photograph (repeatable; default: every tier
                         defined in SCREEN_TIERS). A later tier is added by listing its screens there.
A picture that cannot be taken is reported at the end (the run goes on) and the exit code is 1.

The seeded administrator is SS1 / Admin@123 unless NSS_ADMIN_LOGIN / NSS_ADMIN_PASSWORD say
otherwise. Needs Playwright with Chromium (pip install playwright && playwright install
chromium). The API calls use the standard library only.
"""

import argparse
import json
import os
import random
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
DEFAULT_OUT = REPO / "frontend" / "assets" / "img" / "guide"

ADMIN_LOGIN = os.environ.get("NSS_ADMIN_LOGIN", "SS1")
ADMIN_PASSWORD = os.environ.get("NSS_ADMIN_PASSWORD", "Admin@123")
MEMBER_PASSWORD = "GuideTest1x"
MEMBER_EMAIL = "guide.sample@example.com"
TEST_SAKHA_NAME = "Guide Sample Sakha"
TEST_SHORT_CODE = "GSS"  # 3-5 uppercase letters or digits
VIEWPORT = {"width": 1280, "height": 800}

TAKEN: list[str] = []
SKIPPED: list[str] = []
FAILED: list[str] = []


# ── small HTTP helpers (standard library) ──────────────────────────────

def call(base, method, path, body=None, token=None):
    data = json.dumps(body).encode() if body is not None else None
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(base + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read()
            return resp.status, (json.loads(raw) if raw else None)
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw)
        except ValueError:
            return e.code, {"detail": raw.decode(errors="replace")[:300]}


def first_pk(item, *prefer):
    """The uuid of a row whatever the exact key is called (…_pk)."""
    for key in prefer:
        if item.get(key):
            return str(item[key])
    for key, value in item.items():
        if key.endswith("_pk") and value:
            return str(value)
    raise RuntimeError(f"no *_pk key in {sorted(item)}")


# ── set-up through the real flows ──────────────────────────────────────

def admin_token(base):
    status, body = call(base, "POST", "/api/v1/auth/login",
                        {"login_id": ADMIN_LOGIN, "password": ADMIN_PASSWORD})
    if status != 200:
        sys.exit(f"Admin sign-in failed ({status}). Set NSS_ADMIN_PASSWORD if it was changed.")
    if body.get("force_password_change"):
        sys.exit("The administrator must change the password first (sign in once by hand), then re-run.")
    return body["access_token"]


def list_orgs(base, token, **params):
    query = urllib.parse.urlencode(params, doseq=True)
    status, body = call(base, "GET", f"/api/v1/admin/organizations?{query}", token=token)
    if status != 200:
        sys.exit(f"Could not list organizations ({status}): {body}")
    return body.get("organizations") or []


def find_test_sakha(base, token):
    for org in list_orgs(base, token, search=TEST_SAKHA_NAME, page_size=20):
        if org.get("organization_name") == TEST_SAKHA_NAME:
            return org
    return None


TEST_ANCHALIKA_NAME = "Guide Sample Anchalika"


def ensure_sakha_parent(base, token, location):
    """
    A Sakha must sit under an Anchalika or Zilla Sangha. Use an existing one; only when the
    database has none, create a clearly named test Anchalika (its parent, the Kendra, is
    resolved by the app; an Anchalika carries a state/district but no street address).
    """
    parents = list_orgs(base, token, type_code=["ANCHALIKA_SANGHA", "ZILLA_SANGHA"], page_size=50)
    if parents:
        print(f"  parent for the test Sakha: existing '{parents[0]['organization_name']}'")
        return parents[0]["organization_pk"]
    payload = {
        "organization_name": TEST_ANCHALIKA_NAME,
        "organization_type_code": "ANCHALIKA_SANGHA",
        "country_pk": location.get("country_pk"),
        "state_pk": location.get("state_pk"),
        "district_pk": location.get("district_pk"),
    }
    status, body = call(base, "POST", "/api/v1/admin/organizations", payload, token=token)
    if status != 201:
        sys.exit(f"No Anchalika/Zilla exists and creating a test one failed ({status}): {body}")
    print(f"  no Anchalika/Zilla existed: created the test '{TEST_ANCHALIKA_NAME}' (removed by a rebuild)")
    found = list_orgs(base, token, search=TEST_ANCHALIKA_NAME, page_size=20)
    return next(o["organization_pk"] for o in found if o["organization_name"] == TEST_ANCHALIKA_NAME)


def ensure_test_sakha(base, token):
    """The separate test Sakha, placed under an Anchalika/Zilla Sangha, copying a Sakha's location."""
    existing = find_test_sakha(base, token)
    if existing:
        print(f"  reusing the test Sakha ({existing.get('short_code') or 'no short code yet'})")
        return existing
    siblings = list_orgs(base, token, type_code="SAKHA_SANGHA", page_size=50)
    sib = next((o for o in siblings if o.get("state_pk") and o.get("district_pk")), None)
    if sib is None:
        sys.exit("No existing Sakha with a state and district was found to copy the location from.")
    payload = {
        "organization_name": TEST_SAKHA_NAME,
        "organization_type_code": "SAKHA_SANGHA",
        "parent_organization_pk": ensure_sakha_parent(base, token, sib),
        "address_line_1": "1 Sample Road",
        "country_pk": sib.get("country_pk"),
        "state_pk": sib.get("state_pk"),
        "district_pk": sib.get("district_pk"),
        "city_village_name": sib.get("city_village_name") or "Sampletown",
        "postal_code_value": sib.get("postal_code") or str(random.randint(100000, 999999)),
        "has_own_premises": True,
    }
    status, body = call(base, "POST", "/api/v1/admin/organizations", payload, token=token)
    if status != 201:
        sys.exit(f"Could not create the test Sakha ({status}): {body}")
    print(f"  created the test Sakha '{TEST_SAKHA_NAME}'")
    return find_test_sakha(base, token) or sys.exit("The test Sakha was created but cannot be found.")


def set_short_code(base, token, org_pk, code):
    status, body = call(base, "PATCH", f"/api/v1/admin/organizations/{org_pk}/short-code",
                        {"short_code": code}, token=token)
    if status != 200:
        sys.exit(f"Could not change the short code ({status}): {body}")


def register_dummy_member(base, sakha):
    """Register the sample member in the test Sakha's own country / state / district."""
    sakha_pk = sakha["organization_pk"]
    _, ref = call(base, "GET", "/api/v1/register/reference-data")
    gender = first_pk(ref["genders"][0], "master_data_pk")
    types = [t for t in ref["membership_types"] if t.get("value_code") != "PROBATIONARY"]
    if not types:
        sys.exit("No non-Darshaka membership type found in the reference data.")
    membership_type = first_pk(types[0], "master_data_pk")

    country, state, district = sakha.get("country_pk"), sakha.get("state_pk"), sakha.get("district_pk")
    if not (country and state and district):
        country = first_pk(ref["countries"][0], "country_pk")
        _, states = call(base, "GET", f"/api/v1/register/states?country_pk={country}")
        state = first_pk(states[0], "state_pk")
        _, districts = call(base, "GET", f"/api/v1/register/districts?state_pk={state}")
        district = first_pk(districts[0], "district_pk")

    payload = {
        "first_name": "Guide", "last_name": "Sample", "date_of_birth": "1960-01-15",
        "gender_master_data_pk": gender, "email": MEMBER_EMAIL,
        "country_pk": country, "state_pk": state, "district_pk": district,
        "city_village_name": "Sampletown", "postal_code_value": str(random.randint(100000, 999999)),
        "address_line_1": "1 Sample Road",
        "has_membership": True, "membership_type_master_data_pk": membership_type,
        "organization_pk": sakha_pk, "is_legacy_member": False,
        "password": MEMBER_PASSWORD,
    }
    status, body = call(base, "POST", "/api/v1/register", payload)
    if status != 201:
        sys.exit(f"Registration failed ({status}): {body}")
    print(f"  registered dummy member {body['person_id']} (pending approval)")
    return body["person_id"]


def find_sample_claim(base, token, claim_status):
    status, body = call(base, "GET", f"/api/v1/admin/claims?claim_status={claim_status}&page_size=100", token=token)
    for row in (body.get("claims") or []) if status == 200 and isinstance(body, dict) else []:
        if row.get("person_name", "").strip().lower() == "guide sample":
            return row
    return None


def ensure_sample_member(base, token, sakha):
    """Returns (person_id, is_pending). Re-runnable; moves a pending claim to the test Sakha."""
    sakha_pk = sakha["organization_pk"]
    pending = find_sample_claim(base, token, "PENDING")
    if pending:
        if str(pending.get("claimed_organization_pk")) != str(sakha_pk):
            status, body = call(base, "PATCH", f"/api/v1/admin/claims/{pending['registration_claim_pk']}",
                                {"claimed_organization_pk": sakha_pk}, token=token)
            if status != 200:
                sys.exit(f"Could not move the pending claim to the test Sakha ({status}): {body}")
            print("  moved the pending sample claim to the test Sakha")
        print(f"  reusing the pending sample member {pending['person_id']}")
        return pending["person_id"], True
    approved = find_sample_claim(base, token, "APPROVED")
    if approved:
        print(f"  reusing the approved sample member {approved['person_id']}")
        return approved["person_id"], False
    return register_dummy_member(base, sakha), True


def approve_pending_claim(base, token):
    claim = find_sample_claim(base, token, "PENDING")
    if claim is None:
        sys.exit("Could not find the sample member's pending claim.")
    status, body = call(base, "POST",
                        f"/api/v1/admin/claims/{claim['registration_claim_pk']}/approve", {}, token=token)
    if status != 200:
        sys.exit(f"Approval failed ({status}): {body}")
    print("  approved the dummy claim")


# ── browser helpers ────────────────────────────────────────────────────

def sign_in(page, base, login_id, password):
    page.goto(base + "/login")
    page.get_by_placeholder("e.g. P1 or SS1").first.fill(login_id)
    page.get_by_placeholder("Enter your password").first.fill(password)
    page.get_by_role("button", name="Sign In").click()
    page.wait_for_url(lambda url: "/login" not in url, timeout=15000)


def open_admin_tab(ctx, base, tab):
    """A fresh page on /admin#<tab>: the page reads the tab from the address only when it loads."""
    page = ctx.new_page()
    page.goto(f"{base}/admin#{tab}")
    return page


def visible_text(page, text):
    """First VISIBLE element showing `text`. The admin page renders every tab's rows at load (the Users table, for one,
    already holds the sample member while another tab is open), and plain text matching finds those hidden copies first."""
    return page.locator(f"text={text} >> visible=true").first


def click_nav(page, label):
    """Sidebar entries are <a> elements without an address, so they are not 'links' to Playwright.
    Some entries carry a count badge after the name (Pending Items 3), so the match is on the opening words."""
    page.locator("a.nav-item").filter(has_text=re.compile(rf"^\s*{re.escape(label)}\b")).first.click()


def shot(page, out, name, locator=None):
    target = out / name
    if locator is not None:
        locator.screenshot(path=str(target))
    else:
        page.screenshot(path=str(target))
    TAKEN.append(name)
    print(f"  saved {name}")


def capture_short_code_pictures(ctx, base, out):
    page = open_admin_tab(ctx, base, "organizations")
    page.get_by_placeholder("Search by name, code, or short code...").fill(TEST_SAKHA_NAME)
    page.get_by_role("button", name="Search").click()
    # Only VISIBLE cards that carry the Sakha's own title: has_text alone also matches hidden cards of other tabs
    # (their dropdown options contain the name too), and .last then picked one of those. The outer list card is
    # visible and matches as well, but the Sakha's own card comes after it in the page, so .last is the right one.
    card = (page.locator(".data-card:visible")
            .filter(has=page.locator("h3.data-card-title", has_text=TEST_SAKHA_NAME))
            .last)
    card.wait_for()
    shot(page, out, "admin-short-code-1.png")
    card.get_by_role("button", name="Short Code").click()
    box = card.locator("input[maxlength='5']")
    box.fill(TEST_SHORT_CODE)
    shot(page, out, "admin-short-code-2.png")
    card.get_by_role("button", name="Save").click()
    page.wait_for_selector(f"text={TEST_SHORT_CODE}")
    shot(page, out, "admin-short-code-3.png")
    page.close()


def capture(base, out, person_id, is_pending, sakha, reset_code):
    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        browser = pw.chromium.launch()

        # Before signing in
        ctx = browser.new_context(viewport=VIEWPORT)
        page = ctx.new_page()
        page.goto(base + "/login")
        page.wait_for_selector("text=Sign In")
        shot(page, out, "member-sign-in-1.png")
        shot(page, out, "member-sign-in-2.png", page.get_by_placeholder("e.g. P1 or SS1").first)
        shot(page, out, "member-sign-in-3.png", page.get_by_placeholder("Enter your password").first)
        page.get_by_text("Forgot Password?").first.click()
        page.wait_for_selector("text=Back to Sign In")
        shot(page, out, "member-forgot-password-1.png")
        ctx.close()

        # Administrator
        ctx = browser.new_context(viewport=VIEWPORT)
        page = ctx.new_page()
        sign_in(page, base, ADMIN_LOGIN, ADMIN_PASSWORD)
        page.close()

        token = admin_token(base)
        if reset_code and sakha.get("short_code"):
            set_short_code(base, token, sakha["organization_pk"], None)
            sakha["short_code"] = None
            print("  cleared the test Sakha's short code")
        if not sakha.get("short_code"):
            capture_short_code_pictures(ctx, base, out)
        else:
            SKIPPED.append("admin-short-code-1..3 (the test Sakha already has a short code; use --reset-short-code)")

        if is_pending:
            page = open_admin_tab(ctx, base, "claims")
            visible_text(page, "Guide Sample").wait_for(timeout=20000)
            shot(page, out, "admin-registration-approvals-1.png")
            visible_text(page, "Guide Sample").click()
            page.wait_for_selector("text=Approve & Activate")
            shot(page, out, "admin-registration-approvals-2.png")
            page.close()
            approve_pending_claim(base, token)
        else:
            SKIPPED.append("admin-registration-approvals-1..2 (no pending claim)")

        page = open_admin_tab(ctx, base, "memberDir")
        # Wait for the sample member's own VISIBLE row: the sidebar also contains the words "User Guide", and the
        # Users table (hidden on this tab) already holds the same name.
        visible_text(page, "Guide Sample").wait_for(timeout=20000)
        shot(page, out, "admin-member-directory-1.png")
        page.close()
        page = open_admin_tab(ctx, base, "users")
        visible_text(page, "Guide Sample").wait_for(timeout=20000)
        shot(page, out, "admin-user-accounts-1.png")

        # Account windows and the details page (the guide topics "Creating a login...", "An account's details page",
        # "Resetting a password" and "Giving or taking away a role"). Each opens, is photographed, and is closed again.
        def press(label):
            page.locator("button:visible").filter(has_text=re.compile(rf"^\s*{re.escape(label)}\s*$")).first.click()

        def window_shot(name, open_label, close_label="Cancel"):
            try:
                press(open_label)
                page.wait_for_timeout(1200)
                shot(page, out, name)
                press(close_label)
                page.wait_for_timeout(400)
            except Exception as exc:  # noqa: BLE001 - report it, keep going
                FAILED.append(f"{name}: {type(exc).__name__}")
                print(f"  FAILED {name}: {type(exc).__name__}")
                page.keyboard.press("Escape")

        window_shot("admin-create-account-1.png", "+ Create Account")
        try:
            visible_text(page, "Guide Sample").click()
            page.get_by_text("Account Details").first.wait_for(timeout=20000)
            page.wait_for_timeout(600)
            shot(page, out, "admin-user-detail-1.png")
            window_shot("admin-reset-password-1.png", "Reset Password")
            window_shot("admin-assign-role-1.png", "Assign Role")
        except Exception as exc:  # noqa: BLE001
            FAILED.append(f"admin-user-detail-1.png and its windows: {type(exc).__name__}")
            print(f"  FAILED admin-user-detail-1.png and its windows: {type(exc).__name__}")
        page.close()
        ctx.close()

        # The dummy member
        ctx = browser.new_context(viewport=VIEWPORT)
        page = ctx.new_page()
        # Show what the browser itself complains about while the member's pages load and are used.
        page.on("pageerror", lambda err: print(f"  page error: {str(err)[:300]}"))
        page.on("console", lambda msg: print(f"  console {msg.type}: {msg.text[:300]}")
                if msg.type in ("error", "warning") else None)
        sign_in(page, base, person_id, MEMBER_PASSWORD)
        page.goto(base + "/dashboard")
        click_nav(page, "Personal")
        page.get_by_text("Full Name").first.wait_for(timeout=20000)  # the cards, not the loading placeholders
        shot(page, out, "member-dashboard-1.png")
        shot(page, out, "member-personal-1.png")
        click_nav(page, "Membership")
        page.get_by_text("Sakha Affiliations").first.wait_for(timeout=20000)
        shot(page, out, "member-membership-1.png")

        # Task pictures for Personal and Membership: each opens a form or window, takes the picture, and closes it again.
        def task_shot(name, nav, open_label, cancel_label="Cancel", card_title=None, report_fields=False):
            """Open a form or window, photograph it (the whole card when card_title is given, so a long form is not
            cut at the screen edge), optionally print what its fields hold, then close it again."""
            try:
                click_nav(page, nav)
                settle(page)
                page.locator("button:visible").filter(has_text=re.compile(rf"^\s*{re.escape(open_label)}")).first.click()
                page.wait_for_timeout(1500)
                if report_fields:
                    values = page.eval_on_selector_all(
                        "input:visible, textarea:visible, select:visible",
                        "els => els.map(e => [e.tagName.toLowerCase(), e.placeholder || e.name || '', e.value || ''])")
                    print(f"  fields shown after '{open_label}': {values}")
                    # What the page itself holds at this moment: is the form's data filled, and are its boxes wired to it?
                    info = page.evaluate("""() => {
                        const host = document.querySelector('[x-person-form]');
                        const data = (window.Alpine && host) ? Alpine.$data(host) : null;
                        const input = host ? host.querySelector('input') : null;
                        return {
                            formHostFound: !!host,
                            pageDataFound: !!data,
                            editingProfile: data ? data.editingProfile : null,
                            profileForm: data ? JSON.parse(JSON.stringify(data.profileForm || null)) : null,
                            personEmailOnRecord: data && data.person ? data.person.email : null,
                            inputsInForm: host ? host.querySelectorAll('input').length : 0,
                            firstInputWiredToAlpine: input ? ('_x_model' in input) : null,
                            datePickerInside: host ? !!host.querySelector('[x-data]') : null,
                            datePickerHasInput: host ? !!host.querySelector('[x-data] input') : null,
                            formHtmlStart: host ? host.innerHTML.slice(0, 260) : null,
                        };
                    }""")
                    print(f"  edit-form probe: {info}")
                    # A real check, not only a printout: the form must open filled in, wired to the page, with a date box.
                    problems = []
                    if not info.get("firstInputWiredToAlpine"):
                        problems.append("its boxes are not wired to the page's data")
                    email = info.get("personEmailOnRecord")
                    if email and not any(v[2] == email for v in values):
                        problems.append(f"the email on record ({email}) is not in the Email box")
                    if not any(v[1] == "DD/MM/YYYY" for v in values):
                        problems.append("there is no Date of Birth box")
                    elif (info.get("profileForm") or {}).get("date_of_birth") and not any(
                            v[1] == "DD/MM/YYYY" and v[2] for v in values):
                        problems.append("the Date of Birth box is empty although a date of birth is on record")
                    if problems:
                        FAILED.append("Personal > Edit form: " + "; ".join(problems))
                        print("  FAILED: Personal > Edit form: " + "; ".join(problems))
                target = None
                if card_title:
                    # A tall screen, so a long card fits without scrolling: scrolling it into view would slide it under the
                    # page's fixed top bar and hide its heading.
                    page.set_viewport_size({"width": VIEWPORT["width"], "height": 1900})
                    page.evaluate("document.querySelectorAll('*').forEach(e => { if (e.scrollTop) e.scrollTop = 0; })")
                    page.wait_for_timeout(400)
                    target = (page.locator(".data-card:visible")
                              .filter(has=page.locator("h2", has_text=card_title)).last)
                shot(page, out, name, target)
                if card_title:
                    page.set_viewport_size(VIEWPORT)
                page.locator("button:visible").filter(has_text=re.compile(rf"^\s*{re.escape(cancel_label)}\s*$")).first.click()
            except Exception as exc:  # noqa: BLE001 - report it, keep going
                FAILED.append(f"{name}: {type(exc).__name__}")
                print(f"  FAILED {name}: {type(exc).__name__}")
                page.keyboard.press("Escape")

        task_shot("member-personal-edit-1.png", "Personal", "Edit", card_title="Personal Information", report_fields=True)
        task_shot("member-address-form-1.png", "Personal", "Add address", card_title="Address")
        try:
            click_nav(page, "Personal")
            settle(page)
            shot(page, out, "member-sessions-1.png", page.locator(".data-card:visible").filter(has=page.locator("h2", has_text="Active Sessions")).last)
        except Exception as exc:  # noqa: BLE001
            FAILED.append(f"member-sessions-1.png: {type(exc).__name__}")
            print(f"  FAILED member-sessions-1.png: {type(exc).__name__}")
        task_shot("member-apply-darshak-1.png", "Membership", "Apply for Darshak")
        task_shot("member-sakha-transfer-1.png", "Membership", "Request Sakha Transfer")
        # The sample member has no family, so the Family page offers Create My Family. Open the window and close it again
        # without creating anything. (The Add member / Head / Admin windows need a family; they have no pictures yet.)
        task_shot("member-create-family-1.png", "Family", "Create My Family")
        ctx.close()
        browser.close()


# ── Screen survey: one picture of EVERY screen, per guide tier ─────────────────
# Each entry is (screen key, sidebar label) for the member side and (tab key, full-page?) for the Admin Console.
# Keys are the ones in dashboard.js TAB_LABELS / admin.js ADMIN_TAB_LABELS (tests/ui/test_ui_guide_coverage.py reads
# the same lists). A later tier adds its screens here and is captured by the same command.
# Files: member-screen-<key>.png and admin-screen-<key>.png, the base picture of each screen's "tour" topic.
SCREEN_TIERS = {
    1: {
        "member": [
            ("pendingItems", "Pending Items"), ("personal", "Personal"), ("membership", "Membership"),
            ("family", "Family"), ("findOrg", "Find a Sakha"), ("memberDirectory", "Member Directory"),
            ("attendance", "Attendance"), ("governance", "Governance"), ("pranami", "Pranami"),
            ("documents", "Documents"), ("sendApplication", "Applications"),
        ],
        "admin": [
            ("users", False), ("create", True), ("createSS", True), ("claims", False), ("changeRequests", False),
            ("credentials", False), ("organizations", False), ("createOrg", True), ("assignSakha", False),
            ("personDir", False), ("memberDir", False), ("orgHierarchy", False), ("password", False),
        ],
    },
    # Later tiers: Admin Console screens only (the member screens of these areas are in tier 1's list or need a special
    # role, so they have no survey picture). Each is one picture of the screen as the seeded administrator sees it.
    2: {"member": [], "admin": [("refData", False), ("geography", False), ("geoApprovals", False), ("sysSettings", False)]},
    3: {"member": [], "admin": [("govCatalog", False), ("govBodies", False), ("govAssignments", False), ("govElections", False)]},
    4: {"member": [], "admin": [("correspondence", False)]},
    5: {"member": [], "admin": [("attPujas", False), ("attReviews", False), ("attWatchList", False)]},
    6: {"member": [], "admin": [("properties", False), ("assets", False)]},
    7: {"member": [], "admin": [("finOverview", False), ("finStructure", False), ("finFunds", False), ("finBudget", False),
                                ("finAudit", False), ("finRules", False), ("finSinking", False), ("finTransactions", False),
                                ("finTransfers", False), ("finCollections", False), ("finSetup", False)]},
    8: {"member": [], "admin": [("auditEvents", False), ("liveMarkers", False)]},
}


def settle(page):
    """Let the screen finish loading: no requests for a moment, then a short pause for the cards to draw."""
    try:
        page.wait_for_load_state("networkidle", timeout=15000)
    except Exception:
        pass  # a page that keeps polling never goes fully idle; the pause below still lets it draw
    page.wait_for_timeout(900)


def take_screen(page, out, name, full_page=False):
    """One screen picture; a failure is recorded and the run goes on."""
    try:
        settle(page)
        page.screenshot(path=str(out / name), full_page=full_page)
        TAKEN.append(name)
        print(f"  saved {name}")
    except Exception as exc:  # noqa: BLE001 - report every failure, never stop the survey
        FAILED.append(f"{name}: {type(exc).__name__}")
        print(f"  FAILED {name}: {type(exc).__name__}")


def capture_screens(base, out, person_id, tiers):
    """Every screen of the chosen tiers, in one browser run: all member screens, then all admin screens."""
    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        browser = pw.chromium.launch()

        ctx = browser.new_context(viewport=VIEWPORT)
        page = ctx.new_page()
        sign_in(page, base, person_id, MEMBER_PASSWORD)
        page.goto(base + "/dashboard")
        for tier in tiers:
            for key, label in SCREEN_TIERS[tier]["member"]:
                try:
                    click_nav(page, label)
                except Exception as exc:  # noqa: BLE001
                    FAILED.append(f"member-screen-{key}.png: menu '{label}' not found ({type(exc).__name__})")
                    print(f"  FAILED member-screen-{key}.png: menu '{label}' not found")
                    continue
                take_screen(page, out, f"member-screen-{key}.png")
        ctx.close()

        ctx = browser.new_context(viewport=VIEWPORT)
        page = ctx.new_page()
        sign_in(page, base, ADMIN_LOGIN, ADMIN_PASSWORD)
        page.close()
        for tier in tiers:
            for key, full_page in SCREEN_TIERS[tier]["admin"]:
                try:
                    page = open_admin_tab(ctx, base, key)
                except Exception as exc:  # noqa: BLE001
                    FAILED.append(f"admin-screen-{key}.png: {type(exc).__name__}")
                    continue
                take_screen(page, out, f"admin-screen-{key}.png", full_page)
                page.close()
        ctx.close()
        browser.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--base-url", default="http://127.0.0.1:8010")
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    parser.add_argument("--reset-short-code", action="store_true",
                        help="clear the test Sakha's short code first so its three pictures can be retaken")
    parser.add_argument("--only", choices=["all", "core", "screens"], default="all",
                        help="core = the task pictures named in the guide steps; screens = one picture of every "
                             "screen of the chosen tiers; all = both (default)")
    parser.add_argument("--tier", type=int, action="append", choices=sorted(SCREEN_TIERS),
                        help="screen-survey tier(s) to photograph; repeat for several; default every tier defined")
    args = parser.parse_args()

    base = args.base_url.rstrip("/")
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    tiers = args.tier or sorted(SCREEN_TIERS)

    print("Setting up the test Sakha and the dummy member")
    token = admin_token(base)  # fails early with a clear message when the admin cannot sign in
    sakha = ensure_test_sakha(base, token)
    person_id, is_pending = ensure_sample_member(base, token, sakha)
    if args.only in ("all", "core"):
        print("Taking the task pictures")
        capture(base, out, person_id, is_pending, sakha, args.reset_short_code)
    if args.only in ("all", "screens"):
        if args.only == "screens" and is_pending:
            sys.exit("The sample member is still pending: run once without --only screens so it is approved first.")
        print(f"Taking one picture of every screen (tier {', '.join(map(str, tiers))})")
        capture_screens(base, out, person_id, tiers)
    print(f"Done. {len(TAKEN)} pictures saved in {out}")
    for line in SKIPPED:
        print(f"  skipped: {line}")
    for line in FAILED:
        print(f"  FAILED: {line}")
    if FAILED:
        sys.exit(1)


if __name__ == "__main__":
    main()
