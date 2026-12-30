"""
NSS ERP - agreement to the Terms of Service and the Privacy Policy (owner 2026-12-29): the rules in
api/services/policy_service.py, the setting, the schemas and the page wiring. DB-free (run with --noconftest).
The recorded rows, sign-in and /auth/accept-policies are in tests/api/test_policy_acceptance.py (needs a DB).
"""
import re
from pathlib import Path

import pytest
from fastapi import HTTPException

ROOT = Path(__file__).resolve().parents[2]


def _read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


class _Cur:
    """Records what a policy_service function sends to the database."""
    def __init__(self, rows=None):
        self.sql, self.params, self.rows = [], [], list(rows or [])

    def execute(self, sql, params=None):
        self.sql.append(sql)
        self.params.append(params)

    def fetchone(self):
        return self.rows.pop(0) if self.rows else None


@pytest.fixture()
def version(monkeypatch):
    from api.services import settings_service
    monkeypatch.setattr(settings_service, "value", lambda key, cur=None: "29-12-2026" if key == "POLICY_VERSION" else None)
    return "29-12-2026"


class TestTheVersion:
    def test_the_default_is_the_pages_last_updated_date(self):
        from api.config import settings
        assert settings.POLICY_VERSION == "29-12-2026"
        for page in ("frontend/privacy.html", "frontend/terms.html"):
            assert f"Last updated {settings.POLICY_VERSION}" in _read(page), page

    def test_a_badly_shaped_saved_value_falls_back_to_the_default(self, monkeypatch):
        from api.config import settings
        from api.services import policy_service, settings_service
        monkeypatch.setattr(settings_service, "value", lambda key, cur=None: "2026-12-29")
        assert policy_service.current_version() == settings.POLICY_VERSION

    def test_a_saved_value_wins(self, monkeypatch):
        from api.services import policy_service, settings_service
        monkeypatch.setattr(settings_service, "value", lambda key, cur=None: "01-04-2027")
        assert policy_service.current_version() == "01-04-2027"

    def test_the_setting_is_on_the_settings_page_as_a_date(self):
        from api.services import settings_service as S
        d = S.definition("POLICY_VERSION")
        assert d is not None and d.group == "ACCOUNT" and d.kind == "date" and not d.secret

    @pytest.mark.parametrize("good", ["29-12-2026", "01-04-2027"])
    def test_the_settings_page_takes_a_dd_mm_yyyy_date(self, good):
        from api.services import settings_service as S
        assert S._clean(S.definition("POLICY_VERSION"), good) == good

    @pytest.mark.parametrize("bad", ["2026-12-29", "29/12/2026", "31-02-2026", "9-1-2026", "soon"])
    def test_the_settings_page_refuses_anything_else(self, bad):
        from api.services import settings_service as S
        with pytest.raises(HTTPException) as e:
            S._clean(S.definition("POLICY_VERSION"), bad)
        assert e.value.status_code == 422


class TestRecording:
    def test_record_inserts_once_for_the_current_version(self, version):
        from api.services import policy_service
        cur = _Cur()
        assert policy_service.record(cur, "p-1", "SIGN_IN") == version
        sql = cur.sql[-1]
        assert "INSERT INTO nss.policy_acceptance" in sql and "WHERE NOT EXISTS" in sql
        assert cur.params[-1][:3] == ("p-1", version, "SIGN_IN")

    def test_record_refuses_an_unknown_way(self, version):
        from api.services import policy_service
        with pytest.raises(ValueError):
            policy_service.record(_Cur(), "p-1", "EMAIL")

    def test_the_ways_match_the_table_check(self):
        from api.services import policy_service
        ddl = _read("database/ddl/06_authentication/08_policy_acceptance.sql")
        listed = re.search(r"accepted_via IN \(([^)]*)\)", ddl).group(1)
        assert tuple(v.strip().strip("'") for v in listed.split(",")) == policy_service.VIA

    def test_needs_acceptance_reads_the_current_version(self, version):
        from api.services import policy_service
        assert policy_service.needs_acceptance(_Cur(rows=[None]), "p-1") is True
        assert policy_service.needs_acceptance(_Cur(rows=[(1,)]), "p-1") is False
        assert policy_service.needs_acceptance(_Cur(), None) is False   # no person: nothing to ask


class TestTheApi:
    def test_the_two_registration_forms_take_the_tick_box(self):
        from api.routers.registration import ClaimExistingRequest, RegisterRequest
        assert RegisterRequest.model_fields["accept_policies"].default is False
        assert ClaimExistingRequest.model_fields["accept_policies"].default is False

    def test_sign_in_and_me_say_whether_to_ask(self):
        from api.schemas.auth import LoginResponse, MeResponse
        for model in (LoginResponse, MeResponse):
            assert "needs_policy_acceptance" in model.model_fields and "policy_version" in model.model_fields

    def test_the_accept_route_exists_and_is_allowed_before_a_forced_password_change(self):
        import api.main  # noqa: F401
        from api.main import app
        from api.services import temp_password_service as T
        assert ("POST", "/api/v1/auth/accept-policies") in {(m, r.path) for r in app.routes for m in getattr(r, "methods", ())}
        assert not T.change_required_for("/api/v1/auth/accept-policies", True)
        assert T.change_required_for("/api/v1/auth/me", True)

    def test_every_way_to_record_goes_through_the_service(self):
        for rel in ("api/routers/registration.py", "api/routers/auth.py"):
            src = _read(rel)
            assert "policy_service.record(" in src, rel
            assert "INSERT INTO nss.policy_acceptance" not in src, f"{rel}: write through policy_service, not SQL"

    def test_the_table_is_in_every_build_and_validate_script(self):
        for script in ("database/scripts/02_build.sh", "database/scripts/02_build.ps1", "render_build.sh"):
            assert "08_policy_acceptance.sql" in _read(script), script
        for script in ("database/scripts/03_validate.sh", "database/scripts/03_validate.ps1"):
            assert "policy_acceptance" in _read(script), script


class TestThePages:
    def test_register_has_one_tick_box_on_page_two_and_blocks_without_it(self):
        html = _read("frontend/register.html")
        assert html.count('x-model="form.accept_policies"') == 1
        step2 = html[html.index('x-show="step === 2"'):html.index('x-show="step === 3"')]
        assert 'x-model="form.accept_policies"' in step2
        assert "!form.accept_policies" in step2
        js = _read("frontend/assets/js/register.js")
        assert js.count("accept_policies: !!this.form.accept_policies") == 2       # new registration + existing claim
        assert "accept_policies: false });" in js                               # a restored draft never keeps the tick

    def test_sign_in_asks_first_and_offers_sign_out(self):
        html = _read("frontend/login.html")
        assert 'x-show="showAcceptPolicies"' in html and 'x-model="acceptChecked"' in html
        assert "!showAcceptPolicies" in html                                     # the sign-in card hides meanwhile
        js = _read("frontend/assets/js/login.js")
        assert "data.needs_policy_acceptance" in js and "/api/v1/auth/accept-policies" in js
        assert js.index("data.needs_policy_acceptance") < js.index("data.force_password_change")   # terms first
        assert 'get("accept") === "terms"' in js

    def test_a_signed_in_page_sends_the_member_to_accept(self):
        js = _read("frontend/assets/js/nss-layout.js")
        assert "needs_policy_acceptance" in js and '"/login?accept=terms"' in js

    def test_the_tick_box_style_is_shared(self):
        css = _read("frontend/assets/css/nss-auth.css")
        assert ".auth-agree {" in css
        for page in ("frontend/login.html", "frontend/register.html"):
            assert 'class="auth-agree"' in _read(page) and ".auth-agree {" not in _read(page)
