"""
NSS ERP — Register with Google: DB-free unit tests (feature/sso-signin, owner 2026-12-26).

    python3 -m pytest tests/api/test_google_registration_unit.py --noconftest

Covers reading Google's replies (pure functions, no network), the registration
ticket, and that the pieces are wired into register / approval / rejection.
"""

from datetime import date, timedelta
from pathlib import Path

import pytest

from api.config import settings
from api.services import google_sign_in as G
from api.services.google_sign_in import GoogleTokenError

ROOT = Path(__file__).resolve().parents[2]
CLIENT_ID = "abc.apps.googleusercontent.com"


@pytest.fixture
def configured(monkeypatch):
    monkeypatch.setattr(settings, "GOOGLE_CLIENT_ID", CLIENT_ID)
    if not settings.JWT_SECRET_KEY:
        monkeypatch.setattr(settings, "JWT_SECRET_KEY", "unit-test-secret-at-least-32-bytes-long")


# ── The access token check (Google's tokeninfo reply) ──────────────────

class TestAccessTokenCheck:

    def test_a_token_for_this_app_is_accepted(self, configured):
        sub, email, verified = G.check_access_token(
            {"aud": CLIENT_ID, "sub": "123", "email": "A@Example.com", "email_verified": "true", "expires_in": "3599"}
        )
        assert (sub, email, verified) == ("123", "a@example.com", True)

    def test_azp_match_is_enough(self, configured):
        assert G.check_access_token({"azp": CLIENT_ID, "aud": "other", "sub": "1", "expires_in": 10})[0] == "1"

    def test_a_token_for_another_app_is_refused(self, configured):
        with pytest.raises(GoogleTokenError):
            G.check_access_token({"aud": "someone-else", "azp": "someone-else", "sub": "1", "expires_in": 100})

    def test_an_expired_token_is_refused(self, configured):
        with pytest.raises(GoogleTokenError):
            G.check_access_token({"aud": CLIENT_ID, "sub": "1", "expires_in": "0"})

    def test_a_token_without_a_user_is_refused(self, configured):
        with pytest.raises(GoogleTokenError):
            G.check_access_token({"aud": CLIENT_ID, "expires_in": 100})

    def test_nothing_is_accepted_without_a_client_id(self, monkeypatch):
        monkeypatch.setattr(settings, "GOOGLE_CLIENT_ID", "")
        with pytest.raises(GoogleTokenError):
            G.check_access_token({"aud": "", "sub": "1", "expires_in": 100})


# ── Reading the People API reply ───────────────────────────────────────

def _people(**over):
    base = {
        "resourceName": "people/123",
        "names": [{"givenName": "Sandeep", "familyName": "Panda", "metadata": {"primary": True}}],
        "emailAddresses": [{"value": "Sandeep@Example.com", "metadata": {"primary": True}}],
        "birthdays": [{"date": {"year": 1990, "month": 4, "day": 15}, "metadata": {"primary": True}}],
        "genders": [{"value": "male", "metadata": {"primary": True}}],
    }
    base.update(over)
    return base


class TestReadingThePeopleReply:

    def test_everything_is_read(self):
        f = G.parse_people(_people(), "123")
        assert f == {
            "first_name": "Sandeep", "last_name": "Panda", "email": "sandeep@example.com",
            "date_of_birth": date(1990, 4, 15), "gender_code": "MALE",
        }

    def test_female(self):
        assert G.parse_people(_people(genders=[{"value": "female"}]), "123")["gender_code"] == "FEMALE"

    @pytest.mark.parametrize("value", ["unspecified", "other", "", None])
    def test_any_other_gender_is_left_for_the_member(self, value):
        assert G.parse_people(_people(genders=[{"value": value}]), "123")["gender_code"] is None

    def test_a_birthday_without_a_year_is_not_used(self):
        f = G.parse_people(_people(birthdays=[{"date": {"month": 4, "day": 15}}]), "123")
        assert f["date_of_birth"] is None

    def test_a_birthday_in_the_future_is_not_used(self):
        future = date.today() + timedelta(days=400)
        f = G.parse_people(_people(birthdays=[{"date": {"year": future.year, "month": future.month, "day": future.day}}]), "123")
        assert f["date_of_birth"] is None

    def test_an_impossible_date_is_not_used(self):
        f = G.parse_people(_people(birthdays=[{"date": {"year": 1990, "month": 2, "day": 31}}]), "123")
        assert f["date_of_birth"] is None

    def test_the_full_birthday_wins_over_a_year_less_one(self):
        f = G.parse_people(_people(birthdays=[
            {"date": {"month": 1, "day": 2}, "metadata": {"primary": True}},
            {"date": {"year": 1985, "month": 3, "day": 4}},
        ]), "123")
        assert f["date_of_birth"] == date(1985, 3, 4)

    def test_missing_sections_give_none(self):
        f = G.parse_people({"resourceName": "people/123"}, "123")
        assert all(v is None for v in f.values())

    def test_a_reply_about_someone_else_is_refused(self):
        with pytest.raises(GoogleTokenError):
            G.parse_people(_people(resourceName="people/999"), "123")


# ── The registration ticket ────────────────────────────────────────────

class TestRegistrationTicket:

    def test_round_trip(self, configured):
        ticket = G.make_registration_ticket("123", "a@example.com")
        assert G.read_registration_ticket(ticket) == ("123", "a@example.com")

    def test_a_tampered_ticket_is_refused(self, configured):
        ticket = G.make_registration_ticket("123", None)
        with pytest.raises(GoogleTokenError):
            G.read_registration_ticket(ticket[:-3] + ("aaa" if not ticket.endswith("aaa") else "bbb"))

    def test_an_expired_ticket_is_refused_with_a_clear_message(self, configured):
        import jwt
        from datetime import datetime, timezone
        old = datetime.now(timezone.utc) - timedelta(hours=2)
        ticket = jwt.encode({"purpose": G.REGISTRATION_TICKET_PURPOSE, "sub": "1", "iat": old,
                             "exp": old + timedelta(minutes=30)},
                            settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
        with pytest.raises(GoogleTokenError, match="expired"):
            G.read_registration_ticket(ticket)

    def test_a_login_token_is_not_a_ticket(self, configured):
        import jwt
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc)
        token = jwt.encode({"sub": "1", "token_type": "access", "iat": now, "exp": now + timedelta(minutes=5)},
                           settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
        with pytest.raises(GoogleTokenError):
            G.read_registration_ticket(token)

    def test_a_ticket_is_not_a_login_token(self, configured):
        """get_current_user accepts only token_type == 'access'; a ticket carries none."""
        import jwt
        claims = jwt.decode(G.make_registration_ticket("1", None), settings.JWT_SECRET_KEY,
                            algorithms=[settings.JWT_ALGORITHM])
        assert "token_type" not in claims
        src = (ROOT / "api" / "dependencies" / "auth.py").read_text(encoding="utf-8")
        assert 'payload.get("token_type") != "access"' in src


# ── Mobile and address are NOT asked of Google (owner 2026-12-29) ──────

class TestNoMobileOrAddressFromGoogle:
    """Google never shares a member's sign-in / recovery number and few profiles hold either, so the member
    types the mobile on page 2 (optional) and the address on page 1 (optional with Google)."""

    def test_the_scopes_and_the_people_fields_ask_for_neither(self):
        assert "user.addresses.read" not in G.REGISTRATION_SCOPES
        assert "user.phonenumbers.read" not in G.REGISTRATION_SCOPES
        assert "addresses" not in G._PEOPLE_URL and "phoneNumbers" not in G._PEOPLE_URL
        assert set(G.OPTIONAL_SCOPE_DETAILS.values()) == {"date of birth", "gender"}

    def test_the_reply_carries_neither(self):
        f = G.parse_people(_people(addresses=[{"city": "Puri"}], phoneNumbers=[{"canonicalForm": "+919876543210"}]), "123")
        assert "address" not in f and "phone" not in f
        assert not hasattr(G, "parse_address") and not hasattr(G, "parse_phone")
        assert not (ROOT / "api" / "services" / "google_address.py").exists()

    def test_unticked_permissions_are_named(self):
        info = {"scope": "openid email profile https://www.googleapis.com/auth/user.birthday.read"}
        assert G.not_allowed_details(info) == ("gender",)

    def test_everything_allowed_names_nothing(self):
        assert G.not_allowed_details({"scope": G.REGISTRATION_SCOPES}) == ()

    def test_the_page_is_told_what_was_not_allowed(self):
        router = (ROOT / "api" / "routers" / "google_auth.py").read_text(encoding="utf-8")
        assert "you did not allow Google to share it" in router and "not_shared=notes" in router
        assert "google_address" not in router and "mobile_number=" not in router
        html = (ROOT / "frontend" / "register.html").read_text(encoding="utf-8")
        assert 'x-for="note in googleNotShared"' in html

    def test_page_2_has_an_optional_mobile_box_the_browser_can_fill(self):
        html = (ROOT / "frontend" / "register.html").read_text(encoding="utf-8")
        step2 = html.split('x-show="step === 2"', 1)[1]
        box = step2.split("Mobile when registering with Google", 1)[1].split("Not Applicable toggle", 1)[0]
        assert '<template x-if="withGoogle()">' in box
        assert 'x-model="form.mobile_number"' in box and 'autocomplete="tel-national"' in box
        assert 'x-model="form.country_phone_code"' in box and 'autocomplete="tel-country-code"' in box
        assert "Mobile number (optional)" in box

    def test_a_typed_mobile_is_checked_like_page_1(self):
        js = (ROOT / "frontend" / "assets" / "js" / "register.js").read_text(encoding="utf-8")
        assert "if (withGoogle && (this.form.mobile_number || \"\").trim()) {" in js
        assert "data.mobile_number" not in js and "data.address_line_1" not in js


class TestNoPasswordAndOptionalAddress:

    def test_register_needs_a_password_and_an_address_only_without_google(self):
        src = (ROOT / "api" / "routers" / "registration.py").read_text(encoding="utf-8")
        assert 'detail="Password is required."' in src
        assert "password_value = GL.unusable_password()" in src
        assert "if not with_google:" in src
        assert "if body.address_line_1 and body.address_line_1.strip():" in src
        # the ticket is read before the password / address rules that depend on it
        assert src.index("read_registration_ticket(body.google_ticket)") < src.index("validate_password_policy(password_value)")

    def test_the_unusable_password_passes_the_policy(self):
        from api.services.auth_service import validate_password_policy
        from api.services.google_link_service import unusable_password
        pw = unusable_password()
        assert validate_password_policy(pw) == [] and unusable_password() != pw

    def test_one_definition_of_no_password_of_own(self):
        hits = [p.relative_to(ROOT).as_posix() for p in (ROOT / "api").rglob("*.py")
                if "def has_no_password_of_own" in p.read_text(encoding="utf-8")]
        assert hits == ["api/services/google_link_service.py"]
        router = (ROOT / "api" / "routers" / "google_auth.py").read_text(encoding="utf-8")
        assert "GL.SET_A_PASSWORD_FIRST" in router                 # unlink is refused
        assert '"/set-password"' in router
        auth = (ROOT / "api" / "routers" / "auth.py").read_text(encoding="utf-8")
        assert "google_link_service.has_no_password_of_own(cur, user_account_pk)" in auth   # no expiry warning

    def test_register_page_skips_page_one_and_the_password_page(self):
        js = (ROOT / "frontend" / "assets" / "js" / "register.js").read_text(encoding="utf-8")
        cont = js.split("async continueWithGoogle()", 1)[1].split("forgetGoogle()", 1)[0]
        assert "await this.goStep2();" in cont                     # straight to page 2
        step3 = js.split("goStep3() {", 1)[1].split("withGoogle() {", 1)[0]
        assert "if (this.withGoogle()) {" in step3 and "return this.register();" in step3
        submit = js.split("async submitNewRegistration()", 1)[1].split("const res = await fetch", 1)[0]
        assert "if (!withGoogle) payload.password = this.form.password;" in submit
        html = (ROOT / "frontend" / "register.html").read_text(encoding="utf-8")
        assert ':disabled="step1Incomplete()"' in html


# ── Already registered with this Google account ───────────────────────

class TestAlreadyRegistered:

    class _Cur:
        """A stand-in cursor: answers 'is linked?' then 'is pending?' from two flags."""
        def __init__(self, linked, pending):
            self._answers = [linked, pending]
        def execute(self, *_a):
            self._row = (1,) if self._answers.pop(0) else None
        def fetchone(self):
            return self._row

    def test_a_linked_google_account_is_already_a_member(self):
        from api.services import google_link_service as GL
        code, msg = GL.registration_problem(self._Cur(True, False), "s")
        assert code == "ALREADY_MEMBER" and "Sign in with Google" in msg

    def test_a_waiting_registration(self):
        from api.services import google_link_service as GL
        code, _msg = GL.registration_problem(self._Cur(False, True), "s")
        assert code == "ALREADY_REGISTERING"

    def test_a_new_google_account_has_no_problem(self):
        from api.services import google_link_service as GL
        assert GL.registration_problem(self._Cur(False, False), "s") is None

    def test_the_page_offers_sign_in(self):
        router = (ROOT / "api" / "routers" / "google_auth.py").read_text(encoding="utf-8")
        assert 'detail={"msg": message, "code": code, "email": profile.email}' in router
        html = (ROOT / "frontend" / "register.html").read_text(encoding="utf-8")
        card = html.split('class="google-info-card"', 1)[1].split("</div>\n\n", 1)[0]
        assert "You are already registered" in card and 'href="/login"' in card
        assert "Use a different Google account" in card
        # the card replaces the Continue button instead of sitting under it
        assert "x-show=\"googleErrorCode === 'ALREADY_MEMBER'\" class=\"google-info-card\"" in html
        assert "x-show=\"googleErrorCode !== 'ALREADY_MEMBER'\"" in html
        js = (ROOT / "frontend" / "assets" / "js" / "google-sign-in.js").read_text(encoding="utf-8")
        assert 'prompt: "select_account consent"' in js


# ── Wiring ─────────────────────────────────────────────────────────────

class TestWiring:

    def test_scopes_ask_for_birthday_and_gender(self):
        assert "user.birthday.read" in G.REGISTRATION_SCOPES
        assert "user.gender.read" in G.REGISTRATION_SCOPES

    def test_register_checks_the_ticket_and_records_the_identity(self):
        src = (ROOT / "api" / "routers" / "registration.py").read_text(encoding="utf-8")
        assert "read_registration_ticket(body.google_ticket)" in src
        assert "GL.registration_problem(cur, google_subject)" in src
        assert "GL.record_registration_identity(" in src

    def test_approval_links_and_rejection_frees(self):
        src = (ROOT / "api" / "routers" / "claim_approval.py").read_text(encoding="utf-8")
        assert "GL.link_on_approval(" in src
        assert "GL.close_on_rejection(" in src

    def test_one_place_makes_a_link(self):
        """Only google_link_service inserts into user_google_link."""
        hits = [p.relative_to(ROOT).as_posix() for p in (ROOT / "api").rglob("*.py")
                if "INSERT INTO nss.user_google_link" in p.read_text(encoding="utf-8")]
        assert hits == ["api/services/google_link_service.py"]

    @pytest.mark.parametrize("script", ["database/scripts/02_build.sh", "database/scripts/02_build.ps1", "render_build.sh"])
    def test_build_creates_the_table(self, script):
        assert "07_registration_google_identity.sql" in (ROOT / script).read_text(encoding="utf-8")

    def test_register_page(self):
        html = (ROOT / "frontend" / "register.html").read_text(encoding="utf-8")
        assert '@click="continueWithGoogle()"' in html
        assert html.index("google-sign-in.js") < html.index("register.js")
        js = (ROOT / "frontend" / "assets" / "js" / "register.js").read_text(encoding="utf-8")
        assert "payload.google_ticket = this.form.google_ticket" in js
        assert "/api/v1/auth/google/registration-profile" in js
