"""
NSS ERP — Google sign-in: DB-free unit tests (feature/sso-signin).

Run with --noconftest (no database needed):
    python3 -m pytest tests/api/test_google_sign_in_unit.py --noconftest

Covers: the Content-Security-Policy grows only when Google is configured, the
token check refuses everything when no Client ID is set, the shared sign-in helper
is the one the password login calls, and the new table is wired into all three
build scripts.
"""

from pathlib import Path

import pytest

from api import middleware
from api.config import settings
from api.services import google_sign_in
from api.services.google_sign_in import GoogleTokenError

ROOT = Path(__file__).resolve().parents[2]


def _directive(csp: str, name: str) -> list[str]:
    for part in csp.split(";"):
        part = part.strip()
        if part.startswith(name + " "):
            return part.split()[1:]
    return []


class TestContentSecurityPolicy:

    def test_unchanged_when_google_is_not_configured(self, monkeypatch):
        monkeypatch.setattr(settings, "GOOGLE_CLIENT_ID", "")
        csp = middleware.build_csp()
        assert _directive(csp, "connect-src") == ["'self'"]
        assert "accounts.google.com" not in csp
        assert "frame-src" not in csp

    def test_google_origin_added_when_configured(self, monkeypatch):
        monkeypatch.setattr(settings, "GOOGLE_CLIENT_ID", "abc.apps.googleusercontent.com")
        csp = middleware.build_csp()
        assert "https://accounts.google.com" in _directive(csp, "script-src")
        assert "https://accounts.google.com" in _directive(csp, "style-src")
        assert "https://accounts.google.com" in _directive(csp, "connect-src")
        assert _directive(csp, "frame-src") == ["https://accounts.google.com"]

    def test_still_no_inline_scripts(self, monkeypatch):
        monkeypatch.setattr(settings, "GOOGLE_CLIENT_ID", "abc.apps.googleusercontent.com")
        assert "'unsafe-inline'" not in _directive(middleware.build_csp(), "script-src")


class TestTokenCheck:

    def test_refuses_everything_without_a_client_id(self, monkeypatch):
        monkeypatch.setattr(settings, "GOOGLE_CLIENT_ID", "")
        with pytest.raises(GoogleTokenError):
            google_sign_in.verify_credential("eyJhbGciOiJSUzI1NiJ9.e30.sig")

    def test_a_forged_token_is_refused(self, monkeypatch):
        """No network call is needed: a token that is not a signed JWT fails at the decode step."""
        import jwt

        class _NoKeys:
            def get_signing_key_from_jwt(self, token):
                raise jwt.DecodeError("no key in unit test")

        monkeypatch.setattr(settings, "GOOGLE_CLIENT_ID", "abc.apps.googleusercontent.com")
        monkeypatch.setattr(google_sign_in, "_signing_keys", lambda: _NoKeys())
        with pytest.raises(GoogleTokenError):
            google_sign_in.verify_credential("not-a-jwt-at-all-just-text")


class TestOneSignInPath:

    def test_password_login_and_google_share_the_helper(self):
        src = (ROOT / "api" / "routers" / "auth.py").read_text(encoding="utf-8")
        assert src.count("def complete_sign_in(") == 1
        assert src.count("return complete_sign_in(") == 1
        google = (ROOT / "api" / "routers" / "google_auth.py").read_text(encoding="utf-8")
        assert "from api.routers.auth import complete_sign_in" in google
        assert "INSERT INTO nss.user_session" not in google

    def test_router_answers_404_without_client_id(self):
        src = (ROOT / "api" / "routers" / "google_auth.py").read_text(encoding="utf-8")
        assert "def _require_enabled" in src
        assert "HTTP_404_NOT_FOUND" in src


class TestBuildWiring:

    @pytest.mark.parametrize("script", ["database/scripts/02_build.sh", "database/scripts/02_build.ps1", "render_build.sh"])
    def test_build_creates_the_table(self, script):
        text = (ROOT / script).read_text(encoding="utf-8")
        assert "06_user_google_link.sql" in text
        assert "user_google_link" in text

    def test_ddl_file_exists_and_names_the_table(self):
        ddl = (ROOT / "database" / "ddl" / "06_authentication" / "06_user_google_link.sql").read_text(encoding="utf-8")
        assert "CREATE TABLE IF NOT EXISTS nss.user_google_link" in ddl
        assert "uq_user_google_link_active_subject" in ddl
        assert "uq_user_google_link_active_account" in ddl


class TestFrontendWiring:

    def test_login_page_listens_for_the_google_event(self):
        html = (ROOT / "frontend" / "login.html").read_text(encoding="utf-8")
        assert "@nss-google-credential.window" in html
        assert "/assets/js/google-sign-in.js" in html
        assert "onclick=" not in html

    def test_dashboard_card_is_its_own_scope(self):
        html = (ROOT / "frontend" / "dashboard.html").read_text(encoding="utf-8")
        assert 'x-data="googleLinkCard()"' in html
        assert "/assets/js/google-link.js" in html
        assert "x-init=\"init()\"" not in html.split("googleLinkCard()")[1][:200]

    def test_linking_happens_on_the_settings_tab_with_its_own_button(self):
        """Owner 2026-12-29: linking / unlinking / a first password are on the Settings tab, Sign-in & security (the same
        block on the dashboard and the Admin Console). Still the page's own button, not a Google-drawn one (Google cannot
        draw inside a hidden tab, 2026-12-27)."""
        html = (ROOT / "frontend" / "dashboard.html").read_text(encoding="utf-8")
        admin = (ROOT / "frontend" / "admin.html").read_text(encoding="utf-8")
        assert '<script src="/assets/js/google-sign-in.js"></script>' in admin and '<script src="/assets/js/google-link.js"></script>' in admin
        security = html.split("SECTION: Sign-in & security", 1)[1].split("SECTION: Members of my Sakha", 1)[0]
        assert 'x-data="googleLinkCard()"' in security and 'id="google-link-button"' not in security
        assert '@click="startLink()"' in security and '@click="linkWithGoogle()"' in security and '@click="unlink()"' in security
        # every password box can be shown: the shared x-pw-reveal toggle (whatever the attribute order)
        import re
        boxes = re.findall(r'<input type="password"[^>]*>', security)
        assert len(boxes) >= 6 and all("x-pw-reveal" in b for b in boxes), boxes
        assert '<script src="/assets/js/nss-password.js"></script>' in html
        js = (ROOT / "frontend" / "assets" / "js" / "google-link.js").read_text(encoding="utf-8")
        assert "NSSGoogle.requestLinkAccess()" in js and "access_token: accessToken" in js
        assert "toggleGoogle" not in js                                 # the dashboard's G only opens Settings now
        router = (ROOT / "api" / "routers" / "google_auth.py").read_text(encoding="utf-8")
        assert "google_sign_in.verify_access_token(body.access_token)" in router

    def test_the_g_beside_the_email_shows_the_status_and_opens_settings(self):
        """Owner 2026-12-27 / 12-29: a G in colour when linked, crossed out when not; pressing it opens the Settings tab."""
        html = (ROOT / "frontend" / "dashboard.html").read_text(encoding="utf-8")
        personal = html.split('<h2 class="data-card-title">Personal Information</h2>', 1)[1].split("<!-- Edit mode -->", 1)[0]
        assert 'x-data="googleLinkCard()"' in personal
        assert '<span class="data-label">Email</span>' in personal
        assert '<a class="gsi-g-toggle" href="#settings" @click.prevent="stWant(\'security\'); switchTab(\'settings\')"' in personal
        assert ":class=\"googleLinked() ? 'gsi-g-on' : 'gsi-g-off'\"" in personal
        assert '<span class="gsi-g-slash" x-show="!googleLinked()"></span>' in personal
        assert 'type="password"' not in personal and "linkWithGoogle" not in personal    # no panels left here
        # the shared rows are drawn in two parts around it, the email row itself NOT drawn twice
        assert 'data-rows="name,code,dob,gender,marital,blood,mobile"' in personal
        assert 'data-rows="emergency,remarks"' in personal
        assert "Active Sessions" not in html.split("<div x-show=\"tab === 'personal'\">", 1)[1].split("<div x-show=\"tab === 'membership'\">", 1)[0]
        outside = html.split("<!-- SETTINGS:begin -->")[0] + html.split("<!-- SETTINGS:end -->")[1]
        assert outside.count('x-data="googleLinkCard()"') == 1               # the G; the Settings tab has its own

    def test_the_shared_rows_can_be_chosen(self):
        js = (ROOT / "frontend" / "assets" / "js" / "nss-person-info.js").read_text(encoding="utf-8")
        assert 'const ROW_KEYS = ["name", "code", "dob", "gender", "marital", "blood", "mobile", "email", "emergency", "remarks"];' in js
        assert 'el.getAttribute("data-rows")' in js and "unknown row(s)" in js
