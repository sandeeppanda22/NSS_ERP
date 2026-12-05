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
    """Sidebar entries are <a> elements without an address, so they are not 'links' to Playwright."""
    page.locator("a.nav-item").filter(has_text=re.compile(rf"^\s*{re.escape(label)}\s*$")).first.click()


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
        page.close()
        ctx.close()

        # The dummy member
        ctx = browser.new_context(viewport=VIEWPORT)
        page = ctx.new_page()
        sign_in(page, base, person_id, MEMBER_PASSWORD)
        page.goto(base + "/dashboard")
        click_nav(page, "Personal")
        page.get_by_text("Full Name").first.wait_for(timeout=20000)  # the cards, not the loading placeholders
        shot(page, out, "member-dashboard-1.png")
        shot(page, out, "member-personal-1.png")
        click_nav(page, "Membership")
        page.get_by_text("Sakha Affiliations").first.wait_for(timeout=20000)
        shot(page, out, "member-membership-1.png")
        ctx.close()
        browser.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--base-url", default="http://127.0.0.1:8010")
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    parser.add_argument("--reset-short-code", action="store_true",
                        help="clear the test Sakha's short code first so its three pictures can be retaken")
    args = parser.parse_args()

    base = args.base_url.rstrip("/")
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    print("Setting up the test Sakha and the dummy member")
    token = admin_token(base)  # fails early with a clear message when the admin cannot sign in
    sakha = ensure_test_sakha(base, token)
    person_id, is_pending = ensure_sample_member(base, token, sakha)
    print("Taking the pictures")
    capture(base, out, person_id, is_pending, sakha, args.reset_short_code)
    print(f"Done. {len(TAKEN)} pictures saved in {out}")
    for line in SKIPPED:
        print(f"  skipped: {line}")


if __name__ == "__main__":
    main()
