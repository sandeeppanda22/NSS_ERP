"""
"Remember me" on the sign-in page (owner 2026-12-26: "implement all").

  ticked     - the sign-in survives closing the browser, and the Person ID / Sangha Sevi ID is filled in next time
  not ticked - the sign-in lasts only until the browser is closed; the ID is not kept
  no mark    - a sign-in made before this change (or seeded by the UI tests) is kept, as before

DB-free and server-free: a headless browser runs the real login.html / auth.js / login.js against a pretend API
(page.route), and "closing the browser" is a new browser context that keeps localStorage but no session cookies -
exactly what a real browser keeps after a restart. Run: python3 -m pytest --noconftest tests/ui/test_ui_remember_me.py
"""
import base64
import json
import time
from pathlib import Path
from urllib.parse import urlparse

import pytest

ROOT = Path(__file__).resolve().parents[2]
FRONT = ROOT / "frontend"
AUTH_JS = (FRONT / "assets" / "js" / "auth.js").read_text(encoding="utf-8")
LOGIN_JS = (FRONT / "assets" / "js" / "login.js").read_text(encoding="utf-8")
LOGIN_HTML = (FRONT / "login.html").read_text(encoding="utf-8")
ORIGIN = "http://nss.test"


# ── the wiring, read from the source ─────────────────────────────────────

def test_the_box_is_bound_and_used_at_sign_in():
    assert '<input type="checkbox" class="nss-checkbox" x-model="remember">' in LOGIN_HTML
    login = LOGIN_JS.split("async login()", 1)[1].split("async changePassword()", 1)[0]
    # feature/sso-signin: the session step is shared by the password login and Google sign-in
    assert "this.finishSignIn(data, this.login_id.trim(), this.password)" in login
    finish = LOGIN_JS.split("async finishSignIn(", 1)[1].split("async signInWithGoogle(", 1)[0]
    assert "NSSAuth.startSession(this.remember, loginId)" in finish
    assert finish.index("NSSAuth.startSession(") < finish.index("NSSAuth.setTokens(")
    # Google sign-in keeps the ID box's value, so "Remember me" does not forget the saved ID
    google = LOGIN_JS.split("async signInWithGoogle(", 1)[1].split("async login()", 1)[0]
    assert "this.finishSignIn(data, this.login_id.trim()," in google


def test_the_saved_id_is_filled_in_and_the_password_gets_the_focus():
    init = LOGIN_JS.split("init() {", 1)[1].split("async login()", 1)[0]
    assert "NSSAuth.rememberedLoginId()" in init and "this.remember = true" in init and "$refs.password" in init
    assert 'x-ref="password"' in LOGIN_HTML


def test_every_page_checks_whether_the_browser_was_closed():
    assert AUTH_JS.rstrip().endswith("NSSAuth._endIfBrowserWasClosed();")
    end = AUTH_JS.split("_endIfBrowserWasClosed() {", 1)[1].split("},", 1)[0]
    assert '=== "0"' in end and "_browserSessionOpen()" in end         # only a sign-in marked "not remembered" is ended
    clear = AUTH_JS.split("clearTokens() {", 1)[1].split("},", 1)[0]
    assert "this.REMEMBER_KEY" in clear and "this.LOGIN_ID_KEY" not in clear   # signing out keeps the remembered ID


# ── the behaviour, in a headless browser ─────────────────────────────────

def _jwt(minutes=30):
    def part(obj):
        return base64.urlsafe_b64encode(json.dumps(obj).encode()).decode().rstrip("=")
    return f"{part({'alg': 'HS256'})}.{part({'sub': 'u1', 'exp': int(time.time()) + minutes * 60})}.sig"


CT = {"css": "text/css", "js": "application/javascript", "html": "text/html", "png": "image/png", "jpg": "image/jpeg"}


def _route(r):
    u = urlparse(r.request.url)
    if u.hostname != "nss.test":
        # the page's own Alpine.js comes from the CDN (login.html); nothing else may leave the test
        return r.continue_() if u.hostname == "cdn.jsdelivr.net" else r.abort()
    if u.path == "/api/v1/auth/login":
        return r.fulfill(status=200, content_type="application/json",
                         body=json.dumps({"access_token": _jwt(), "refresh_token": "refresh-1", "force_password_change": False}))
    if u.path.startswith("/api/"):
        return r.fulfill(status=200, content_type="application/json", body="{}")
    if u.path == "/dashboard":   # a stand-in page that, like every real page, loads auth.js
        return r.fulfill(status=200, content_type="text/html", body='<html><body>dash<script src="/assets/js/auth.js"></script></body></html>')
    f = FRONT / ("login.html" if u.path in ("/", "/login") else u.path.lstrip("/"))
    if f.is_file():
        return r.fulfill(status=200, content_type=CT.get(f.suffix.lstrip("."), "application/octet-stream"), body=f.read_bytes())
    return r.fulfill(status=404, body="")


@pytest.fixture(scope="module")
def browser():
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        try:
            b = p.chromium.launch()
        except Exception as e:   # no browser installed here
            pytest.skip(f"chromium is not available: {e}")
        yield b
        b.close()


def _context(browser, storage_state=None):
    ctx = browser.new_context(storage_state=storage_state) if storage_state else browser.new_context()
    ctx.route("**/*", _route)
    return ctx


def _sign_in(page, login_id, remember):
    page.goto(f"{ORIGIN}/login")
    page.wait_for_function("() => window.Alpine && document.querySelector('[x-model=login_id]')")
    page.fill("[x-model=login_id]", login_id)
    page.fill("[x-model=password]", "Secret123")
    page.set_checked("[x-model=remember]", remember)   # a remembered ID comes back with the box ticked; the person decides
    page.click("button:has-text('Sign In')")
    page.wait_for_url("**/dashboard")


def _storage(page):
    return page.evaluate("() => Object.fromEntries(Object.keys(localStorage).map(k => [k, localStorage.getItem(k)]))")


def _close_and_reopen(browser, ctx):
    """A browser restart: localStorage stays, session cookies are gone."""
    state = ctx.storage_state()
    state["cookies"] = [c for c in state["cookies"] if c.get("expires", -1) not in (-1, None)]
    ctx.close()
    return _context(browser, state)


def test_ticked_the_sign_in_survives_closing_the_browser(browser):
    ctx = _context(browser)
    page = ctx.new_page()
    _sign_in(page, "SS2", remember=True)
    s = _storage(page)
    assert s["nss_remember"] == "1" and s["nss_login_id"] == "SS2" and s.get("nss_access_token")
    assert "nss_browser_session" not in {c["name"] for c in ctx.cookies()}

    ctx = _close_and_reopen(browser, ctx)
    page = ctx.new_page()
    page.goto(f"{ORIGIN}/dashboard")
    assert _storage(page).get("nss_access_token"), "a remembered sign-in must outlast the browser"
    ctx.close()


def test_ticked_the_id_is_filled_in_next_time(browser):
    ctx = _context(browser)
    page = ctx.new_page()
    _sign_in(page, "SS2", remember=True)
    page.evaluate("() => NSSAuth.clearTokens()")          # signed out (logout() ends in clearTokens)
    page.goto(f"{ORIGIN}/login")
    page.wait_for_function("() => document.querySelector('[x-model=login_id]').value === 'SS2'")
    assert page.is_checked("[x-model=remember]")
    assert page.evaluate("() => document.activeElement && document.activeElement.getAttribute('x-model')") == "password"
    ctx.close()


def test_not_ticked_the_sign_in_ends_when_the_browser_is_closed(browser):
    ctx = _context(browser)
    page = ctx.new_page()
    _sign_in(page, "SS3", remember=False)
    s = _storage(page)
    assert s["nss_remember"] == "0" and "nss_login_id" not in s and s.get("nss_access_token")
    assert "nss_browser_session" in {c["name"] for c in ctx.cookies()}

    # still open: a reload or another tab stays signed in
    page.goto(f"{ORIGIN}/dashboard")
    assert _storage(page).get("nss_access_token")
    other = ctx.new_page()
    other.goto(f"{ORIGIN}/dashboard")
    assert _storage(other).get("nss_access_token"), "a new tab of the same open browser stays signed in"

    ctx = _close_and_reopen(browser, ctx)
    page = ctx.new_page()
    page.goto(f"{ORIGIN}/dashboard")
    s = _storage(page)
    assert not s.get("nss_access_token") and not s.get("nss_refresh_token") and not s.get("nss_user")
    page.goto(f"{ORIGIN}/login")
    page.wait_for_function("() => window.Alpine && document.querySelector('[x-model=login_id]')")
    assert page.input_value("[x-model=login_id]") == "" and not page.is_checked("[x-model=remember]")
    ctx.close()


def test_not_ticked_forgets_an_id_remembered_earlier(browser):
    ctx = _context(browser)
    page = ctx.new_page()
    _sign_in(page, "SS2", remember=True)
    page.evaluate("() => NSSAuth.clearTokens()")
    _sign_in(page, "SS4", remember=False)                 # someone else signs in on this computer without the box
    assert "nss_login_id" not in _storage(page)
    ctx.close()


def test_a_sign_in_with_no_mark_is_kept_as_before(browser):
    # made before this change, or seeded by the UI tests' session replay (tests/ui/conftest.py SESSION_KEYS)
    state = {"cookies": [], "origins": [{"origin": ORIGIN, "localStorage": [
        {"name": "nss_access_token", "value": _jwt()}, {"name": "nss_refresh_token", "value": "r"}]}]}
    ctx = _context(browser, state)
    page = ctx.new_page()
    page.goto(f"{ORIGIN}/dashboard")
    assert _storage(page).get("nss_access_token")
    ctx.close()


# ── The ID boxes show capitals as the person types (owner 2026-12-26) ────

REGISTER_HTML = (FRONT / "register.html").read_text(encoding="utf-8")
CONFIG_JS = (FRONT / "assets" / "js" / "nss-config.js").read_text(encoding="utf-8")


@pytest.mark.parametrize("page_html, field", [(LOGIN_HTML, "login_id"), (LOGIN_HTML, "forgotLoginId"),
                                              (REGISTER_HTML, "lookup.person_id")])
def test_every_id_box_uses_the_one_capitals_helper(page_html, field):
    assert f'@input="{field} = NSS.upperCaseInput($event.target)" autocapitalize="characters"' in page_html
    assert CONFIG_JS.count("upperCaseInput(el) {") == 1


def test_typing_small_letters_shows_capitals_and_the_cursor_stays(browser):
    ctx = _context(browser)
    page = ctx.new_page()
    page.goto(f"{ORIGIN}/login")
    page.wait_for_function("() => window.Alpine && document.querySelector('[x-model=login_id]')")
    box = page.locator("[x-model=login_id]")
    box.click()
    box.press_sequentially("ss12")
    assert box.input_value() == "SS12"
    # go back two places and type in the middle: the letter lands there, not at the end
    page.keyboard.press("ArrowLeft")
    page.keyboard.press("ArrowLeft")
    page.keyboard.type("x")
    assert box.input_value() == "SSX12"
    # Alpine's copy is the capitals too - that is what is sent and remembered
    assert page.evaluate("() => Alpine.$data(document.querySelector('[x-data]')).login_id") == "SSX12"
    ctx.close()
