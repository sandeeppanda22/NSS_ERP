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
    --only core|screens|forms|all
                         core    = the task pictures named in the guide steps (the steps above);
                         screens = ONE picture of EVERY screen of the chosen tier(s): all member
                                   screens, then all Admin Console screens, in a single run;
                         forms   = the form that opens when an administrator presses "+ New ..." / "+ Add ..."
                                   on each Admin Console screen (FORM_SHOTS), the dummy member's family and its
                                   Add Member window, its three-dot menu with the Make Head / Assign Admin windows (a second dummy member, "Guide Relative", is added to the family), the sample property with its record page, add forms and disposal window, and the family attendance card (drawn from invented
                                   sample figures, see SAMPLE_FAMILY_ATTENDANCE; nothing is stored);
                         all     = everything (default).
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
FORCE = False   # --force: retake pictures that already exist (by default only the MISSING ones are taken)

# The pictures of each part, so a run can tell what is missing and leave everything else alone. A picture that can be taken only
# on a fresh database (the registration-approval pictures, the Create My Family window) is not listed: it is never "missing".
CORE_PICTURES = [
    "member-sign-in-1.png", "member-sign-in-2.png", "member-sign-in-3.png", "member-forgot-password-1.png",
    "admin-short-code-1.png", "admin-short-code-2.png", "admin-short-code-3.png",
    "admin-user-accounts-1.png", "admin-create-account-1.png", "admin-user-detail-1.png",
    "admin-reset-password-1.png", "admin-assign-role-1.png", "member-dashboard-1.png", "member-personal-1.png",
    "member-membership-1.png", "member-personal-edit-1.png", "member-address-form-1.png", "member-sessions-1.png",
    "member-apply-darshak-1.png", "member-sakha-transfer-1.png",
]
MEMBER_EXTRAS_PICTURES = ["member-family-1.png", "member-family-add-1.png", "member-attendance-family-1.png"]
FAMILY_ROLES_PICTURES = ["member-family-menu-1.png", "member-family-make-head-1.png", "member-family-assign-admin-1.png"]
ASSET_PICTURES = ["admin-property-detail-1.png", "admin-asset-maintenance-form-1.png", "admin-asset-statutory-form-1.png",
                  "admin-asset-attach-document-1.png", "admin-asset-record-disposal-1.png"]
CORRESPONDENCE_PICTURES = ["admin-corr-record-1.png", "admin-corr-responsible-1.png", "admin-corr-reopen-1.png"]
FINANCE_PICTURES = ["admin-fin-txn-record-1.png", "admin-fin-move-window-1.png", "admin-fin-receipt-form-1.png",
                    "admin-fin-receipt-issue-1.png", "admin-fin-fund-status-1.png"]
ELECTION_PICTURES = ["admin-gov-election-page-1.png", "admin-gov-nomination-add-1.png", "admin-gov-result-declare-1.png",
                     "admin-gov-reset-ballots-1.png"]
AADHAAR_PICTURES = ["admin-aadhaar-confirm-1.png", "admin-aadhaar-reveal-1.png"]


def missing(out, names):
    """The pictures of `names` that are not on disk yet (all of them with --force)."""
    return [n for n in names if FORCE or not (Path(out) / n).exists()]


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


def register_dummy_member(base, sakha, first_name="Guide", last_name="Sample", email=MEMBER_EMAIL):
    """Register a sample member in the test Sakha's own country / state / district."""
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
        "first_name": first_name, "last_name": last_name, "date_of_birth": "1960-01-15",
        "gender_master_data_pk": gender, "email": email,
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


def find_sample_claim(base, token, claim_status, name="guide sample"):
    status, body = call(base, "GET", f"/api/v1/admin/claims?claim_status={claim_status}&page_size=100", token=token)
    for row in (body.get("claims") or []) if status == 200 and isinstance(body, dict) else []:
        if row.get("person_name", "").strip().lower() == name:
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


def approve_pending_claim(base, token, name="guide sample"):
    claim = find_sample_claim(base, token, "PENDING", name)
    if claim is None:
        sys.exit(f"Could not find the pending claim of '{name}'.")
    status, body = call(base, "POST",
                        f"/api/v1/admin/claims/{claim['registration_claim_pk']}/approve", {}, token=token)
    if status != 200:
        sys.exit(f"Approval failed ({status}): {body}")
    print(f"  approved the claim of '{name}'")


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
    # Look inside the Sakha's own card, for the whole text: a page-wide "text=GSS" also matches hidden copies in other tabs
    # (the Users table shows the local Sakha number "GSS2"), and Playwright then waits on that hidden one.
    card.get_by_text(TEST_SHORT_CODE, exact=True).first.wait_for(timeout=15000)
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
                    # A real check, not a printout: the form must open filled in, wired to the page, with a date box.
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
        click_nav(page, "Family")
        settle(page)
        if page.locator("button:visible").filter(has_text=re.compile(r"^\s*Create My Family")).count():
            task_shot("member-create-family-1.png", "Family", "Create My Family")
        else:
            SKIPPED.append("member-create-family-1.png (the sample member already has a family from an earlier run)")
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


# ── Forms and windows: the picture that follows "press + New …" ─────────────────
# (picture file, Admin Console tab, exact button label). The guide step that shows each picture is named in the seed
# file (database/seed/15_guide/); the button labels are the ones the guide steps quote from the page. Every shot opens a
# FRESH page on the tab, presses the button and photographs the form it opens. Nothing is typed and nothing is saved.
FORM_SHOTS = [
    ("admin-refdata-add-1.png", "refData", "+ Add Value"),
    ("admin-setting-add-1.png", "sysSettings", "+ Add Setting"),
    ("admin-sequence-add-1.png", "sysSettings", "+ Add Sequence"),
    ("admin-festival-add-1.png", "sysSettings", "+ Add Date"),
    ("admin-gov-body-type-add-1.png", "govCatalog", "+ Add Body Type"),
    ("admin-gov-position-add-1.png", "govCatalog", "+ Add Position"),
    ("admin-gov-body-add-1.png", "govBodies", "+ Add Body"),
    ("admin-gov-assignment-add-1.png", "govAssignments", "+ Add Assignment"),
    ("admin-gov-acting-add-1.png", "govAssignments", "+ Add Acting Cover"),
    ("admin-gov-election-new-1.png", "govElections", "+ New Election"),
    ("admin-corr-send-1.png", "correspondence", "+ Send Application"),
    ("admin-corr-receive-1.png", "correspondence", "+ Receive Application"),
    ("admin-att-new-puja-1.png", "attPujas", "+ New Weekly Sangha Puja"),
    ("admin-property-new-1.png", "properties", "+ New property"),
    ("admin-asset-new-1.png", "assets", "+ New asset"),
    ("admin-fin-scope-new-1.png", "finStructure", "+ New scope"),
    ("admin-fin-fund-new-1.png", "finFunds", "+ New fund"),
    ("admin-fin-budget-start-1.png", "finBudget", "+ Start a budget"),
    ("admin-fin-audit-start-1.png", "finAudit", "+ Appoint the Auditor"),
    ("admin-fin-transaction-new-1.png", "finTransactions", "+ New transaction"),
    ("admin-fin-transfer-new-1.png", "finTransfers", "+ New transfer"),
    ("admin-fin-payment-ask-1.png", "finCollections", "+ Ask for a payment"),
    ("admin-fin-head-create-1.png", "finSetup", "+ Create head"),
]

# Sample figures for the family attendance picture. The dummy member has no relative with marks, so the card is drawn
# from this INVENTED reply (the page's own request for it is answered with it; nothing is stored anywhere).
SAMPLE_FAMILY_ATTENDANCE = {"members": [
    {"sangha_sevi_id": "SS-SAMPLE-1", "person_name": "Sample Relative One", "total_records": 10, "present_count": 8,
     "absent_count": 1, "excused_count": 1, "attendance_percentage": 88.9,
     "recent": [{"puja_date": "2026-11-29", "attendance_status_code": "PRESENT", "attendance_status_name": "Present"},
                {"puja_date": "2026-11-22", "attendance_status_code": "PRESENT", "attendance_status_name": "Present"},
                {"puja_date": "2026-11-15", "attendance_status_code": "ABSENT", "attendance_status_name": "Absent"},
                {"puja_date": "2026-11-08", "attendance_status_code": "PRESENT", "attendance_status_name": "Present"}]},
    {"sangha_sevi_id": "SS-SAMPLE-2", "person_name": "Sample Relative Two", "total_records": 4, "present_count": 2,
     "absent_count": 2, "excused_count": 0, "attendance_percentage": 50.0,
     "recent": [{"puja_date": "2026-11-29", "attendance_status_code": "ABSENT", "attendance_status_name": "Absent"},
                {"puja_date": "2026-11-22", "attendance_status_code": "PRESENT", "attendance_status_name": "Present"}]},
]}


def capture_forms(base, out):
    """The 'press + New ...' pictures of the Admin Console. A failure is recorded and the run goes on."""
    from playwright.sync_api import sync_playwright

    todo = [s for s in FORM_SHOTS if missing(out, [s[0]])]
    if not todo:
        print("  the Admin Console form pictures are all there")
        return
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": VIEWPORT["width"], "height": 1300})
        page = ctx.new_page()
        sign_in(page, base, ADMIN_LOGIN, ADMIN_PASSWORD)
        page.close()
        for name, tab, label in todo:
            page = None
            try:
                page = open_admin_tab(ctx, base, tab)
                settle(page)
                page.locator("button:visible").filter(
                    has_text=re.compile(rf"^\s*{re.escape(label)}\s*$")).first.click(timeout=15000)
                page.wait_for_timeout(1200)
                page.screenshot(path=str(out / name))
                TAKEN.append(name)
                print(f"  saved {name}")
            except Exception as exc:  # noqa: BLE001 - report every failure, never stop
                FAILED.append(f"{name}: button '{label}' on {tab} ({type(exc).__name__})")
                print(f"  FAILED {name}: button '{label}' on {tab} ({type(exc).__name__})")
            finally:
                if page is not None:
                    page.close()
        ctx.close()
        browser.close()


def capture_member_extras(base, out, person_id, sakha):
    """Member-side pictures that need data: the family (made through the API for the dummy member), the Add Member
    window, and the family attendance card (drawn from SAMPLE_FAMILY_ATTENDANCE)."""
    from playwright.sync_api import sync_playwright

    status, login = call(base, "POST", "/api/v1/auth/login", {"login_id": person_id, "password": MEMBER_PASSWORD})
    member_token = login.get("access_token") if status == 200 and isinstance(login, dict) else None
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": VIEWPORT["width"], "height": 1300})
        page = ctx.new_page()
        sign_in(page, base, person_id, MEMBER_PASSWORD)
        page.goto(base + "/dashboard")

        # The family and its Add Member window
        try:
            click_nav(page, "Family")
            settle(page)
            has_create = page.locator("button:visible").filter(has_text=re.compile(r"^\s*Create My Family")).count() > 0
            if has_create:
                if not member_token:
                    raise RuntimeError("could not sign the dummy member in through the API")
                code, body = call(base, "POST", "/api/v1/family/families",
                                  {"family_name": "Guide Sample Paribara", "sakha_organization_pk": sakha["organization_pk"]},
                                  token=member_token)
                if code != 201:
                    raise RuntimeError(f"creating the sample family answered {code}: {str(body)[:150]}")
                page.reload()
                click_nav(page, "Family")
                settle(page)
            shot(page, out, "member-family-1.png")
            page.locator("button:visible").filter(has_text=re.compile(r"^\s*Add\s*$")).first.click(timeout=15000)
            page.wait_for_timeout(1200)
            shot(page, out, "member-family-add-1.png")
            page.keyboard.press("Escape")
        except Exception as exc:  # noqa: BLE001
            FAILED.append(f"member-family-1.png / member-family-add-1.png: {type(exc).__name__}: {str(exc)[:120]}")
            print(f"  FAILED member-family pictures: {type(exc).__name__}: {str(exc)[:120]}")
        page.close()

        # The family attendance card, from the invented reply
        page = ctx.new_page()
        try:
            page.route("**/api/v1/attendance/my-family",
                       lambda route: route.fulfill(status=200, content_type="application/json",
                                                   body=json.dumps(SAMPLE_FAMILY_ATTENDANCE)))
            page.goto(base + "/dashboard")
            click_nav(page, "Attendance")
            page.get_by_text("My Family's Attendance").first.wait_for(timeout=20000)
            settle(page)
            card = (page.locator(".data-card:visible")
                    .filter(has=page.locator("h2", has_text="My Family's Attendance")).last)
            shot(page, out, "member-attendance-family-1.png", card)
        except Exception as exc:  # noqa: BLE001
            FAILED.append(f"member-attendance-family-1.png: {type(exc).__name__}")
            print(f"  FAILED member-attendance-family-1.png: {type(exc).__name__}")
        page.close()
        ctx.close()
        browser.close()



def capture_screens(base, out, person_id, tiers):
    """Every screen of the chosen tiers, in one browser run: all member screens, then all admin screens."""
    from playwright.sync_api import sync_playwright

    wanted = []
    for tier in tiers:
        wanted += [f"member-screen-{k}.png" for k, _ in SCREEN_TIERS[tier]["member"]]
        wanted += [f"admin-screen-{k}.png" for k, _ in SCREEN_TIERS[tier]["admin"]]
    if not missing(out, wanted):
        print("  the screen pictures are all there")
        return
    with sync_playwright() as pw:
        browser = pw.chromium.launch()

        ctx = browser.new_context(viewport=VIEWPORT)
        page = ctx.new_page()
        sign_in(page, base, person_id, MEMBER_PASSWORD)
        page.goto(base + "/dashboard")
        for tier in tiers:
            for key, label in SCREEN_TIERS[tier]["member"]:
                if not missing(out, [f"member-screen-{key}.png"]):
                    continue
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
                if not missing(out, [f"admin-screen-{key}.png"]):
                    continue
                try:
                    page = open_admin_tab(ctx, base, key)
                except Exception as exc:  # noqa: BLE001
                    FAILED.append(f"admin-screen-{key}.png: {type(exc).__name__}")
                    continue
                take_screen(page, out, f"admin-screen-{key}.png", full_page)
                page.close()
        ctx.close()
        browser.close()


# ── Pictures that need records: the family menu, and the property / asset windows ───────────────────
# Setup goes through the same endpoints the pages use (a second dummy member, the family, one sample property); the
# windows are opened and photographed but never confirmed, so nothing is changed by the pictures themselves.
SAMPLE_FAMILY_NAME = "Guide Sample Paribara"
SAMPLE_PROPERTY_NAME = "Guide Sample Property"


def ensure_sample_relative(base, token, sakha):
    """person_pk of the second dummy member ('Guide Relative'), registered and approved. Re-runnable."""
    pending = find_sample_claim(base, token, "PENDING", "guide relative")
    if pending is None and find_sample_claim(base, token, "APPROVED", "guide relative") is None:
        register_dummy_member(base, sakha, "Guide", "Relative", "guide.relative@example.com")
        pending = find_sample_claim(base, token, "PENDING", "guide relative")
    if pending is not None:
        approve_pending_claim(base, token, "guide relative")
    approved = find_sample_claim(base, token, "APPROVED", "guide relative")
    return approved["person_pk"] if approved else None


def ensure_relative_in_family(base, token, sakha, member_token, relative_pk):
    """Add the second dummy member to the sample member's family (the member, as Head, does it). True when in."""
    status, families = call(base, "GET", f"/api/v1/family/families?sakha_organization_pk={sakha['organization_pk']}&limit=500",
                            token=token)
    family = next((f for f in (families or []) if status == 200 and f.get("family_name") == SAMPLE_FAMILY_NAME), None)
    if family is None:
        return False
    status, body = call(base, "POST", f"/api/v1/family/families/{family['family_group_pk']}/members",
                        {"person_pk": relative_pk, "relationship_type_code": "BROTHER"}, token=member_token)
    return status in (201, 409)   # 409 = already in the family from an earlier run


def capture_family_roles(base, out, token, person_id, sakha):
    """The three-dot menu of a family member, and the Make Head / Assign Admin windows (opened, never confirmed)."""
    from playwright.sync_api import sync_playwright

    relative_pk = ensure_sample_relative(base, token, sakha)
    status, login = call(base, "POST", "/api/v1/auth/login", {"login_id": person_id, "password": MEMBER_PASSWORD})
    member_token = login.get("access_token") if status == 200 and isinstance(login, dict) else None
    if not (relative_pk and member_token and ensure_relative_in_family(base, token, sakha, member_token, relative_pk)):
        FAILED.append("member-family-menu-1.png / -make-head-1.png / -assign-admin-1.png: could not put a second "
                      "member in the sample family (run once with --only forms first so the family exists)")
        print("  FAILED the family menu pictures: no second member in the sample family")
        return
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": VIEWPORT["width"], "height": 1300})
        page = ctx.new_page()
        try:
            sign_in(page, base, person_id, MEMBER_PASSWORD)
            page.goto(base + "/dashboard")

            def open_menu():
                click_nav(page, "Family")
                settle(page)
                page.locator("label[title='Actions']:visible").first.click(timeout=15000)
                page.wait_for_timeout(500)

            open_menu()
            shot(page, out, "member-family-menu-1.png")
            page.locator("a:visible").filter(has_text=re.compile(r"^\s*Make Head\s*$")).first.click()
            page.wait_for_timeout(900)
            shot(page, out, "member-family-make-head-1.png")
            page.locator("button:visible").filter(has_text=re.compile(r"^\s*Cancel\s*$")).first.click()
            page.wait_for_timeout(500)
            open_menu()
            page.locator("a:visible").filter(has_text=re.compile(r"^\s*Assign Admin\s*$")).first.click()
            page.wait_for_timeout(900)
            shot(page, out, "member-family-assign-admin-1.png")
            page.locator("button:visible").filter(has_text=re.compile(r"^\s*Cancel\s*$")).first.click()
        except Exception as exc:  # noqa: BLE001
            FAILED.append(f"family menu pictures: {type(exc).__name__}: {str(exc)[:140]}")
            print(f"  FAILED family menu pictures: {type(exc).__name__}: {str(exc)[:140]}")
        ctx.close()
        browser.close()


def ensure_sample_property(base, token, sakha):
    """The sample property, held by the test Sakha (so it is Active and has a custodian). True when it exists."""
    status, body = call(base, "GET", f"/api/v1/assets-property/properties?q={urllib.parse.quote(SAMPLE_PROPERTY_NAME)}",
                        token=token)
    if status == 200 and isinstance(body, dict) and (body.get("items") or []):
        return True
    status, body = call(base, "POST", "/api/v1/assets-property/properties", {
        "property_name": SAMPLE_PROPERTY_NAME, "property_type_code": "LAND",
        "location_description": "Sampletown (sample record for the User Guide)",
        "custodian_organization_pk": sakha["organization_pk"],
    }, token=token)
    if status != 201:
        FAILED.append(f"the sample property could not be created ({status}): {str(body)[:150]}")
        print(f"  FAILED creating the sample property ({status}): {str(body)[:150]}")
        return False
    print("  created the sample property")
    return True


def capture_asset_windows(base, out, token, sakha):
    """The record page of the sample property, its three 'add' forms and the disposal window."""
    from playwright.sync_api import sync_playwright

    if not ensure_sample_property(base, token, sakha):
        return
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": VIEWPORT["width"], "height": 1300})
        page = ctx.new_page()
        sign_in(page, base, ADMIN_LOGIN, ADMIN_PASSWORD)
        page.close()
        page = open_admin_tab(ctx, base, "properties")
        try:
            settle(page)
            visible_text(page, SAMPLE_PROPERTY_NAME).click(timeout=20000)
            page.get_by_text("Lifecycle").first.wait_for(timeout=20000)
            settle(page)
            page.screenshot(path=str(out / "admin-property-detail-1.png"), full_page=True)
            TAKEN.append("admin-property-detail-1.png")
            print("  saved admin-property-detail-1.png")

            def cancel_form():
                page.locator("a:visible, button:visible").filter(has_text=re.compile(r"^\s*Cancel\s*$")).first.click()
                page.wait_for_timeout(400)

            # The two '+ Add record' forms: which one it is is read from the form itself, never assumed from the order.
            add_buttons = page.locator("a:visible, button:visible").filter(has_text=re.compile(r"^\s*\+ Add record\s*$"))
            for i in range(add_buttons.count()):
                add_buttons.nth(i).click()
                page.wait_for_timeout(700)
                if page.get_by_text("Maintenance type").first.is_visible():
                    name = "admin-asset-maintenance-form-1.png"
                elif page.get_by_text("Obligation type").first.is_visible():
                    name = "admin-asset-statutory-form-1.png"
                else:
                    name = None
                if name:
                    page.screenshot(path=str(out / name), full_page=True)
                    TAKEN.append(name)
                    print(f"  saved {name}")
                cancel_form()

            page.locator("a:visible, button:visible").filter(
                has_text=re.compile(r"^\s*\+ Attach document\s*$")).first.click()
            page.wait_for_timeout(700)
            page.screenshot(path=str(out / "admin-asset-attach-document-1.png"), full_page=True)
            TAKEN.append("admin-asset-attach-document-1.png")
            print("  saved admin-asset-attach-document-1.png")
            cancel_form()

            page.locator("button:visible").filter(has_text=re.compile(r"^\s*Record disposal\s*$")).first.click()
            page.wait_for_timeout(900)
            page.screenshot(path=str(out / "admin-asset-record-disposal-1.png"))
            TAKEN.append("admin-asset-record-disposal-1.png")
            print("  saved admin-asset-record-disposal-1.png")
            page.keyboard.press("Escape")
        except Exception as exc:  # noqa: BLE001
            FAILED.append(f"property pictures: {type(exc).__name__}: {str(exc)[:140]}")
            print(f"  FAILED property pictures: {type(exc).__name__}: {str(exc)[:140]}")
        page.close()
        ctx.close()
        browser.close()



# ── A sample letter in the Correspondence register ───────────────────────────────────────────────────
SAMPLE_LETTER_SUBJECT = "Guide sample letter"


def ensure_sample_letter(base, token, sakha):
    """One INWARD letter in the test Sakha's register, answered by an OUTWARD reply (so the letter is ACTIONED and its
    page shows 'Close or reopen'). Re-runnable. True when the letter exists."""
    org = sakha["organization_pk"]
    status, body = call(base, "GET", f"/api/v1/correspondence?register_organization_pk={org}&page_size=100", token=token)
    if status == 200 and any(i.get("subject") == SAMPLE_LETTER_SUBJECT for i in (body.get("items") or [])):
        return True
    today = __import__("datetime").date.today().isoformat()
    status, letter = call(base, "POST", "/api/v1/correspondence", {
        "register_organization_pk": org, "direction": "INWARD",
        "correspondence_date": today, "received_or_sent_date": today,
        "subject": SAMPLE_LETTER_SUBJECT, "remarks": "A sample letter for the User Guide pictures.",
        "sender_type": "EXTERNAL", "sender_external_name": "Sample Sender",
        "recipient_type": "ORGANIZATION", "recipient_organization_pk": org,
        "medium": "HAND_DELIVERY",
    }, token=token)
    if status != 201:
        FAILED.append(f"the sample letter could not be filed ({status}): {str(letter)[:150]}")
        print(f"  FAILED filing the sample letter ({status}): {str(letter)[:150]}")
        return False
    status, reply = call(base, "POST", "/api/v1/correspondence", {
        "register_organization_pk": org, "direction": "OUTWARD",
        "correspondence_date": today, "received_or_sent_date": today,
        "subject": "Re: " + SAMPLE_LETTER_SUBJECT,
        "sender_type": "ORGANIZATION", "sender_organization_pk": org,
        "recipient_type": "EXTERNAL", "recipient_external_name": "Sample Sender",
        "in_reply_to_correspondence_pk": letter["correspondence_pk"],
        "medium": "HAND_DELIVERY",
    }, token=token)
    if status != 201:
        FAILED.append(f"the reply to the sample letter could not be filed ({status}): {str(reply)[:150]}")
        print(f"  FAILED filing the reply ({status}): {str(reply)[:150]}")
        return False
    print("  filed the sample letter and its reply")
    return True


def ensure_sample_letter_actioned(base, token, sakha):
    """The 'Close or reopen' controls only show for an ACTIONED or CLOSED letter. The reply filed with the sample letter moves it
    to ACTIONED by itself, so this only REPORTS the real status (the response field is status_value_code). It does not try
    to change it: the transition endpoint accepts only the people a letter is directed at, not an admin login (403).
    Returns True when the controls will be on the page."""
    org = sakha["organization_pk"]
    status, body = call(base, "GET", f"/api/v1/correspondence?register_organization_pk={org}&page_size=100", token=token)
    letters = [i for i in (body.get("items") or []) if i.get("subject") == SAMPLE_LETTER_SUBJECT] if status == 200 else []
    if not letters:
        print(f"  could not read the sample letter's status ({status})")
        return False
    letter = letters[0]
    print(f"  the sample letter {letter.get('reference_number')} is {letter.get('status_value_code')}")
    return letter.get("status_value_code") in ("ACTIONED", "CLOSED")


def capture_correspondence_record(base, out, token, sakha):
    """The record page of the sample letter, its Reassign Responsible Party card and the Reopen box (not confirmed)."""
    from playwright.sync_api import sync_playwright

    if not ensure_sample_letter(base, token, sakha):
        return
    ensure_sample_letter_actioned(base, token, sakha)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": VIEWPORT["width"], "height": 1300})
        page = ctx.new_page()
        sign_in(page, base, ADMIN_LOGIN, ADMIN_PASSWORD)
        page.close()
        page = open_admin_tab(ctx, base, "correspondence")
        try:
            settle(page)
            # EXACT subject: the sample reply is "Re: <subject>", and a substring match can open that one instead. The reply is
            # a plain REGISTERED letter; only the original is moved to ACTIONED by the reply, and only an ACTIONED / CLOSED
            # letter shows "Close or reopen".
            page.locator(f'text="{SAMPLE_LETTER_SUBJECT}" >> visible=true').first.click(timeout=20000)
            visible_text(page, "Back to list").wait_for(timeout=20000)
            settle(page)
            page.screenshot(path=str(out / "admin-corr-record-1.png"), full_page=True)
            TAKEN.append("admin-corr-record-1.png")
            print("  saved admin-corr-record-1.png")

            # The title is an <h4> on a .form-section (admin.html "Reassign Responsible Party"), not a card heading.
            card = (page.locator(".form-section:visible")
                    .filter(has=page.locator("h4", has_text="Reassign Responsible Party")).last)
            shot(page, out, "admin-corr-responsible-1.png", card)

            page.locator("button:visible").filter(has_text=re.compile(r"^\s*Reopen…\s*$")).first.click(timeout=15000)
            page.wait_for_timeout(700)
            page.screenshot(path=str(out / "admin-corr-reopen-1.png"), full_page=True)
            TAKEN.append("admin-corr-reopen-1.png")
            print("  saved admin-corr-reopen-1.png")
        except Exception as exc:  # noqa: BLE001
            FAILED.append(f"correspondence record pictures: {type(exc).__name__}: {str(exc)[:140]}")
            print(f"  FAILED correspondence record pictures: {type(exc).__name__}: {str(exc)[:140]}")
        page.close()
        ctx.close()
        browser.close()



# ── Finance, election and Aadhaar windows (setup through the API, windows opened and never confirmed) ───────────────
def _today():
    return __import__("datetime").date.today().isoformat()


def _plus_days(n):
    d = __import__("datetime")
    return (d.date.today() + d.timedelta(days=n)).isoformat()


def _press(page, label, timeout=15000):
    """Click the first VISIBLE button or link whose whole text is `label`."""
    page.locator("button:visible, a:visible").filter(
        has_text=re.compile(rf"^\s*{re.escape(label)}\s*$")).first.click(timeout=timeout)


def _cancel(page):
    try:
        _press(page, "Cancel", timeout=4000)
    except Exception:  # noqa: BLE001
        page.keyboard.press("Escape")
    page.wait_for_timeout(400)


def _ok(page, out, name, locator=None, full_page=False):
    target = out / name
    if locator is not None:
        locator.screenshot(path=str(target))
    else:
        page.screenshot(path=str(target), full_page=full_page)
    TAKEN.append(name)
    print(f"  saved {name}")


def _fail(label, exc):
    FAILED.append(f"{label}: {type(exc).__name__}: {str(exc)[:150]}")
    print(f"  FAILED {label}: {type(exc).__name__}: {str(exc)[:150]}")


def ensure_finance_records(base, token, sakha, make_entry=True):
    """The scope, a head, a DRAFT income and a DRAFT fund for the test Sakha. Returns a dict or None.
    make_entry=False: only the OPEN year and the scope (what an expense of the sample officer needs)."""
    org = sakha["organization_pk"]
    status, years = call(base, "GET", "/api/v1/finance/years", token=token)
    year = next((y for y in (years or {}).get("items", []) if y.get("status") == "OPEN"), None) if status == 200 else None
    if year is None:
        FAILED.append("finance pictures: no OPEN financial year")
        return None
    year_pk = first_pk(year, "financial_year_pk")
    status, scopes = call(base, "GET", f"/api/v1/finance/scopes?organization_pk={org}&page_size=100", token=token)
    scope = next((s for s in (scopes or {}).get("items", []) if s.get("scope_name") == "Guide Sample Scope"), None) \
        if status == 200 else None
    if scope is None:
        status, scope = call(base, "POST", "/api/v1/finance/scopes", {
            "scope_name": "Guide Sample Scope", "scope_type": "ORGANIZATION", "organization_pk": org,
            "financial_year_pk": year_pk, "activate": True}, token=token)
        if status != 201:
            FAILED.append(f"finance pictures: scope not created ({status}): {str(scope)[:150]}")
            return None
    scope_pk = first_pk(scope, "financial_scope_pk")
    if not make_entry:
        return {"year_pk": year_pk, "scope_pk": scope_pk}
    status, heads = call(base, "GET", f"/api/v1/finance/heads?organization_pk={org}&page_size=100", token=token)
    head = next((h for h in (heads or {}).get("items", []) if h.get("head_name") == "Guide sample contribution"), None) \
        if status == 200 else None
    if head is None:
        status, made = call(base, "POST", "/api/v1/finance/contributions", {
            "organization_pk": org, "head_name": "Guide sample contribution", "fixed_amount": 500,
            "due_period": "YEARLY", "open_portal": False, "collection_scope_pk": scope_pk}, token=token)
        if status != 201:
            FAILED.append(f"finance pictures: head not created ({status}): {str(made)[:150]}")
            return None
        head = made["head"]
    head_pk = first_pk(head, "finance_head_pk")
    status, txn = call(base, "POST", "/api/v1/finance/transactions", {
        "financial_year_pk": year_pk, "financial_scope_pk": scope_pk, "transaction_type": "INCOME",
        "finance_head_pk": head_pk, "amount": 500, "transaction_date": _today(),
        "description": "Guide sample entry"}, token=token)
    if status != 201:
        FAILED.append(f"finance pictures: transaction not created ({status}): {str(txn)[:150]}")
        return None
    status, fund = call(base, "POST", "/api/v1/finance/funds", {
        "fund_name": "Guide sample fund", "fund_type": "GENERAL", "financial_scope_pk": scope_pk,
        "activate": False}, token=token)
    return {"txn_pk": first_pk(txn, "financial_transaction_pk"), "txn_ref": txn.get("transaction_reference"),
            "fund_ok": status == 201}


def capture_finance_windows(base, out, token, sakha):
    """The transaction page, the step window, the receipt form, the Issue receipt window and the fund status window."""
    from playwright.sync_api import sync_playwright

    rec = ensure_finance_records(base, token, sakha)
    if rec is None:
        return
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": VIEWPORT["width"], "height": 1300})
        page = ctx.new_page()
        sign_in(page, base, ADMIN_LOGIN, ADMIN_PASSWORD)
        page.close()

        def open_txn():
            pg = open_admin_tab(ctx, base, "finTransactions")
            settle(pg)
            visible_text(pg, rec["txn_ref"]).click(timeout=20000)
            settle(pg)
            return pg

        # 1. the draft: record page and the "Submit for approval" window
        page = None
        try:
            page = open_txn()
            _ok(page, out, "admin-fin-txn-record-1.png", full_page=True)
            _press(page, "Submit for approval")
            page.wait_for_timeout(900)
            _ok(page, out, "admin-fin-move-window-1.png")
            _cancel(page)
        except Exception as exc:  # noqa: BLE001
            _fail("finance transaction pictures", exc)
        finally:
            if page:
                page.close()

        # 2. post it through the API, then the receipt form and the Issue receipt window
        status, moved = call(base, "POST", f"/api/v1/finance/transactions/{rec['txn_pk']}/transition",
                             {"status": "PENDING_APPROVAL"}, token=token)
        if status == 200 and moved.get("status") != "POSTED":
            for step in ("APPROVED", "POSTED"):
                status, moved = call(base, "POST", f"/api/v1/finance/transactions/{rec['txn_pk']}/transition",
                                     {"status": step}, token=token)
                if status != 200:
                    break
        if status != 200 or moved.get("status") != "POSTED":
            FAILED.append(f"receipt pictures: the sample entry could not be posted ({status}): {str(moved)[:150]}")
        else:
            page = None
            try:
                page = open_txn()
                _press(page, "+ New receipt")
                page.wait_for_timeout(900)
                _ok(page, out, "admin-fin-receipt-form-1.png", full_page=True)
                _cancel(page)
            except Exception as exc:  # noqa: BLE001
                _fail("receipt form picture", exc)
            finally:
                if page:
                    page.close()
            call(base, "POST", f"/api/v1/finance/transactions/{rec['txn_pk']}/receipts",
                 {"receipt_date": _today(), "amount": 200, "payment_method_code": "UPI"}, token=token)
            page = None
            try:
                page = open_txn()
                _press(page, "Issue receipt")
                page.wait_for_timeout(900)
                _ok(page, out, "admin-fin-receipt-issue-1.png")
                _cancel(page)
            except Exception as exc:  # noqa: BLE001
                _fail("Issue receipt window picture", exc)
            finally:
                if page:
                    page.close()

        # 3. the Draft fund's Activate window
        if rec["fund_ok"]:
            page = None
            try:
                page = open_admin_tab(ctx, base, "finFunds")
                settle(page)
                _press(page, "Activate")
                page.wait_for_timeout(900)
                _ok(page, out, "admin-fin-fund-status-1.png")
                _cancel(page)
            except Exception as exc:  # noqa: BLE001
                _fail("fund status window picture", exc)
            finally:
                if page:
                    page.close()
        ctx.close()
        browser.close()


def ensure_sample_election(base, token, sakha):
    """The sample election of the test Sakha, moved to NOMINATION. Returns its name, or None."""
    org = sakha["organization_pk"]
    name = "Guide sample election"
    status, listed = call(base, "GET", "/api/v1/governance/elections?page_size=100", token=token)
    existing = next((e for e in (listed or {}).get("items", []) if e.get("election_name") == name), None) \
        if status == 200 and isinstance(listed, dict) else None
    if existing is None:
        body = ensure_sakha_body(base, token, sakha)
        if body is None:
            return None
        status, election = call(base, "POST", "/api/v1/governance/elections", {
            "election_code": "GSS-GUIDE-2026", "body_master_pk": first_pk(body, "body_master_pk"),
            "organization_pk": org, "election_name": name, "election_type": "ELECTION",
            "election_date": _plus_days(30), "nomination_start_date": _today(), "nomination_end_date": _plus_days(7),
            "voting_start_date": _plus_days(8), "voting_end_date": _plus_days(10), "is_secret_ballot": True},
            token=token)
        if status != 201:
            FAILED.append(f"election pictures: election not created ({status}): {str(election)[:150]}")
            return None
        existing = election
    pk = first_pk(existing, "election_pk")
    if existing.get("election_status", "SCHEDULED") == "SCHEDULED":
        call(base, "PATCH", f"/api/v1/governance/elections/{pk}/status", {"election_status": "NOMINATION"}, token=token)
    return name


def capture_election_windows(base, out, token, sakha):
    """The election page, the Add Nomination and Declare Result boxes, and the Reset ballots card (none confirmed)."""
    from playwright.sync_api import sync_playwright

    name = ensure_sample_election(base, token, sakha)
    if name is None:
        return
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": VIEWPORT["width"], "height": 1500})
        page = ctx.new_page()
        sign_in(page, base, ADMIN_LOGIN, ADMIN_PASSWORD)
        page.close()
        page = open_admin_tab(ctx, base, "govElections")
        try:
            settle(page)
            visible_text(page, name).click(timeout=20000)
            page.get_by_text("Advance status").first.wait_for(timeout=20000)
            settle(page)
            _ok(page, out, "admin-gov-election-page-1.png", full_page=True)
            for label, picture in (("+ Add Nomination", "admin-gov-nomination-add-1.png"),
                                   ("+ Declare Result", "admin-gov-result-declare-1.png")):
                try:
                    _press(page, label)
                    page.wait_for_timeout(800)
                    _ok(page, out, picture, full_page=True)
                    _cancel(page)
                except Exception as exc:  # noqa: BLE001
                    _fail(picture, exc)
            try:
                _press(page, "Reset…")
                page.wait_for_timeout(800)
                card = (page.locator(".data-card:visible")
                        .filter(has=page.locator("h3", has_text="Reset ballots")).last)
                _ok(page, out, "admin-gov-reset-ballots-1.png", locator=card)
            except Exception as exc:  # noqa: BLE001
                _fail("admin-gov-reset-ballots-1.png", exc)
        except Exception as exc:  # noqa: BLE001
            _fail("election page", exc)
        page.close()
        ctx.close()
        browser.close()


def _sample_aadhaar_number():
    """An INVENTED 12-digit number that passes the app's own checksum (the app's validator is imported, not copied)."""
    sys.path.insert(0, str(REPO))
    from api.services.aadhaar_service import verhoeff_valid
    base11 = "29876543210"
    return next(base11 + str(d) for d in range(10) if verhoeff_valid(base11 + str(d)))


def capture_aadhaar_window(base, out, token):
    """Store an invented number for the dummy member, then open Profile Details > Reveal Aadhaar (reveal window)."""
    from playwright.sync_api import sync_playwright

    claim = find_sample_claim(base, token, "APPROVED")
    if claim is None:
        FAILED.append("Aadhaar pictures: the sample member is not approved")
        return
    status, body = call(base, "PATCH", f"/api/v1/admin/persons/{claim['person_pk']}",
                        {"aadhaar_number": _sample_aadhaar_number()}, token=token)
    if status != 200:
        SKIPPED.append(f"admin-aadhaar-confirm-1.png / admin-aadhaar-reveal-1.png (storing the invented number "
                       f"answered {status}: {str(body)[:120]}; the Aadhaar keys are probably not set in api/.env)")
        print(f"  skipped the Aadhaar pictures ({status})")
        return
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": VIEWPORT["width"], "height": 1300})
        page = ctx.new_page()
        sign_in(page, base, ADMIN_LOGIN, ADMIN_PASSWORD)
        page.close()
        page = open_admin_tab(ctx, base, "personDir")
        try:
            settle(page)
            visible_text(page, "Guide Sample").click(timeout=20000)
            settle(page)
            _press(page, "Edit details")
            visible_text(page, "Profile Details").wait_for(timeout=20000)
            settle(page)
            # Two "Reveal Aadhaar" buttons exist: the directory's detail card (behind the window) and the one inside the
            # Profile Details window. Click the window's: the card's sits under the window's overlay and cannot be clicked.
            page.locator(".modal-card button:visible").filter(has_text="Reveal Aadhaar").first.click(timeout=15000)
            page.wait_for_timeout(900)
            _ok(page, out, "admin-aadhaar-confirm-1.png")
            _press(page, "Reveal")
            visible_text(page, "Aadhaar number").wait_for(timeout=15000)
            page.wait_for_timeout(700)
            _ok(page, out, "admin-aadhaar-reveal-1.png")
            # No "Close" press: both pictures are taken and the page is closed right below. The old press timed out (after the
            # pictures were saved); why was not investigated, as nothing after this needs the window closed.
        except Exception as exc:  # noqa: BLE001
            _fail("Aadhaar pictures", exc)
        page.close()
        ctx.close()
        browser.close()



# ── The "Guide Officer": a member who holds a role, a seat and has a task waiting ─────────────────────────────────
# The member screens "Attendance Register" (needs the marker role) and "Finance approvals" (appears only when an entry waits
# for the member's own approval) never open for the ordinary sample member. A third dummy member, "Guide Officer", gets exactly
# what they need, so those two screens (and the "How your admin access works" account page) can be photographed. Nothing here
# touches P2 / P3, so their pictures keep showing an ordinary member.
OFFICER_EMAIL = "guide.officer@example.com"


def ensure_sakha_body(base, token, sakha):
    """The test Sakha's Governing Body (created when it has none). Returns the body, or None."""
    org = sakha["organization_pk"]
    status, bodies = call(base, "GET", f"/api/v1/governance/bodies?organization_pk={org}&page_size=100", token=token)
    items = (bodies or {}).get("items", []) if status == 200 and isinstance(bodies, dict) else []
    body = next((b for b in items if b.get("body_type_code") == "SAKHA_GOVERNING_BODY"), None) or next(iter(items), None)
    if body is not None:
        return body
    status, types = call(base, "GET", "/api/v1/governance/body-types", token=token)
    btype = next((t for t in (types or []) if t.get("body_type_code") == "SAKHA_GOVERNING_BODY"), None) if status == 200 else None
    if btype is None:
        FAILED.append("no SAKHA_GOVERNING_BODY body type")
        return None
    status, body = call(base, "POST", "/api/v1/governance/bodies", {
        "body_type_master_pk": first_pk(btype, "body_type_master_pk"), "body_code": "GSS-GB",
        "body_name": "Guide Sample Sakha Governing Body", "organization_pk": org}, token=token)
    if status != 201:
        FAILED.append(f"the Sakha's body was not created ({status}): {str(body)[:150]}")
        return None
    return body


def ensure_officer_setup(base, token, sakha):
    """Register and approve 'Guide Officer'; give the attendance-marker role for the test Sakha; seat them as its Treasurer;
    leave one expense waiting for their approval. Re-runnable. Returns the officer's login id (person id), or None."""
    org = sakha["organization_pk"]
    pending = find_sample_claim(base, token, "PENDING", "guide officer")
    if pending is None and find_sample_claim(base, token, "APPROVED", "guide officer") is None:
        register_dummy_member(base, sakha, "Guide", "Officer", OFFICER_EMAIL)
        pending = find_sample_claim(base, token, "PENDING", "guide officer")
    if pending is not None:
        approve_pending_claim(base, token, "guide officer")
    claim = find_sample_claim(base, token, "APPROVED", "guide officer")
    if claim is None:
        FAILED.append("the sample officer could not be registered and approved")
        return None
    person_pk, login_id = claim["person_pk"], claim["person_id"]

    # The user list searches a first OR a last name (not "First Last"), so ask by the last name and pick the person by their key.
    status, users = call(base, "GET", "/api/v1/admin/users?search=Officer&page_size=100", token=token)
    account = next((u for u in (users or {}).get("users", []) if str(u.get("person_pk")) == str(person_pk)), None) \
        if status == 200 and isinstance(users, dict) else None
    if account is None:
        FAILED.append(f"the sample officer's account was not found (the user list answered {status}: "
                      f"{str(users)[:120] if status != 200 else str((users or {}).get('total')) + ' accounts matched'})")
        return None
    status, body = call(base, "POST", f"/api/v1/admin/users/{account['user_account_pk']}/roles",
                        {"role_code": "NSS_ERP_ATTENDANCE_MARKER", "scope_level": "SAKHA", "organization_pk": org}, token=token)
    if status not in (200, 201, 409):
        FAILED.append(f"the marker role was not given ({status}): {str(body)[:150]}")

    # the Treasurer seat of the test Sakha's Governing Body
    status, found = call(base, "GET", f"/api/v1/membership/search?q={urllib.parse.quote(login_id)}&limit=50", token=token)
    member = next((m for m in (found or {}).get("members", []) if str(m.get("person_pk")) == str(person_pk)), None) \
        if status == 200 and isinstance(found, dict) else None
    if member is None:
        status, found = call(base, "GET", "/api/v1/membership/search?q=Officer&limit=50", token=token)
        member = next((m for m in (found or {}).get("members", []) if str(m.get("person_pk")) == str(person_pk)), None) \
            if status == 200 and isinstance(found, dict) else None
    body_row = ensure_sakha_body(base, token, sakha)
    status, positions = call(base, "GET", "/api/v1/governance/positions", token=token)
    treasurer = next((p for p in (positions or []) if p.get("position_code") == "TREASURER"), None) if status == 200 else None
    if member and body_row and treasurer:
        status, body = call(base, "POST", f"/api/v1/governance/bodies/{first_pk(body_row, 'body_master_pk')}/assignments", {
            "position_master_pk": first_pk(treasurer, "position_master_pk"), "person_pk": person_pk,
            "sangha_sevi_pk": first_pk(member, "sangha_sevi_pk"), "effective_from": _today()}, token=token)
        if status not in (200, 201, 409):
            FAILED.append(f"the Treasurer seat was not given ({status}): {str(body)[:150]}")
    else:
        FAILED.append("the Treasurer seat could not be prepared (member, body or position not found)")

    ensure_waiting_expense(base, token, sakha)
    return login_id


def ensure_waiting_expense(base, token, sakha):
    """One EXPENSE of the test Sakha, with its bill, submitted: it now waits for the seated Treasurer."""
    org = sakha["organization_pk"]
    rec = ensure_finance_records(base, token, sakha, make_entry=False)
    if rec is None:
        return
    status, heads = call(base, "GET", f"/api/v1/finance/heads?organization_pk={org}&page_size=100", token=token)
    head = next((h for h in (heads or {}).get("items", []) if h.get("head_code") == "GUIDE_SAMPLE_EXPENSE"), None) \
        if status == 200 else None
    if head is None:
        status, head = call(base, "POST", "/api/v1/finance/heads", {
            "organization_pk": org, "head_code": "GUIDE_SAMPLE_EXPENSE", "head_name": "Guide sample expense",
            "direction": "EXPENSE"}, token=token)
        if status != 201:
            FAILED.append(f"the sample expense head was not created ({status}): {str(head)[:150]}")
            return
    status, txn = call(base, "POST", "/api/v1/finance/transactions", {
        "financial_year_pk": rec["year_pk"], "financial_scope_pk": rec["scope_pk"], "transaction_type": "EXPENSE",
        "finance_head_pk": first_pk(head, "finance_head_pk"), "amount": 300, "transaction_date": _today(),
        "description": "Guide sample expense waiting for approval"}, token=token)
    if status != 201:
        FAILED.append(f"the sample expense was not created ({status}): {str(txn)[:150]}")
        return
    pk = first_pk(txn, "financial_transaction_pk")
    call(base, "POST", f"/api/v1/finance/transactions/{pk}/bills", {
        "vendor_name": "Sample Shop", "bill_number": "GS-1", "bill_date": _today(), "amount": 300}, token=token)
    status, moved = call(base, "POST", f"/api/v1/finance/transactions/{pk}/transition",
                         {"status": "PENDING_APPROVAL"}, token=token)
    if status != 200:
        FAILED.append(f"the sample expense could not be submitted ({status}): {str(moved)[:150]}")



def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--base-url", default="http://127.0.0.1:8010")
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    parser.add_argument("--reset-short-code", action="store_true",
                        help="clear the test Sakha's short code first so its three pictures can be retaken")
    parser.add_argument("--only", choices=["all", "core", "screens", "forms"], default="all",
                        help="core = the task pictures named in the guide steps; screens = one picture of every "
                             "screen of the chosen tiers; forms = the 'press + New ...' forms of the Admin Console, "
                             "the family windows and the family attendance card; all = everything (default)")
    parser.add_argument("--tier", type=int, action="append", choices=sorted(SCREEN_TIERS),
                        help="screen-survey tier(s) to photograph; repeat for several; default every tier defined")
    parser.add_argument("--force", action="store_true",
                        help="retake pictures that already exist (by default only the MISSING ones are taken)")
    args = parser.parse_args()
    global FORCE
    FORCE = args.force

    base = args.base_url.rstrip("/")
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    tiers = args.tier or sorted(SCREEN_TIERS)

    print("Setting up the test Sakha and the dummy member")
    token = admin_token(base)  # fails early with a clear message when the admin cannot sign in
    sakha = ensure_test_sakha(base, token)
    person_id, is_pending = ensure_sample_member(base, token, sakha)
    if args.only in ("all", "core"):
        # A pending sample member must be approved by this part, so it runs then even if every picture exists.
        if is_pending or args.reset_short_code or missing(out, CORE_PICTURES):
            print("Taking the task pictures")
            capture(base, out, person_id, is_pending, sakha, args.reset_short_code)
        else:
            print("The task pictures are all there")
    if args.only in ("all", "screens"):
        if args.only == "screens" and is_pending:
            sys.exit("The sample member is still pending: run once without --only screens so it is approved first.")
        print(f"Taking one picture of every screen (tier {', '.join(map(str, tiers))})")
        capture_screens(base, out, person_id, tiers)
    if args.only in ("all", "forms"):
        if args.only == "forms" and is_pending:
            sys.exit("The sample member is still pending: run once without --only forms so it is approved first.")
        print("Taking the form and window pictures")
        capture_forms(base, out)
        parts = (
            ("the family and the family attendance card", MEMBER_EXTRAS_PICTURES,
             lambda: capture_member_extras(base, out, person_id, sakha)),
            ("the family menu", FAMILY_ROLES_PICTURES, lambda: capture_family_roles(base, out, token, person_id, sakha)),
            ("the property windows", ASSET_PICTURES, lambda: capture_asset_windows(base, out, token, sakha)),
            ("the letter record", CORRESPONDENCE_PICTURES, lambda: capture_correspondence_record(base, out, token, sakha)),
            ("the finance windows", FINANCE_PICTURES, lambda: capture_finance_windows(base, out, token, sakha)),
            ("the election windows", ELECTION_PICTURES, lambda: capture_election_windows(base, out, token, sakha)),
            ("the Aadhaar windows", AADHAAR_PICTURES, lambda: capture_aadhaar_window(base, out, token)),
        )
        for label, pictures, run_part in parts:
            if missing(out, pictures):
                print(f"Taking the pictures of {label}")
                run_part()
            else:
                print(f"The pictures of {label} are all there")
    print(f"Done. {len(TAKEN)} pictures saved in {out}")
    for line in SKIPPED:
        print(f"  skipped: {line}")
    for line in FAILED:
        print(f"  FAILED: {line}")
    if FAILED:
        sys.exit(1)


if __name__ == "__main__":
    main()
