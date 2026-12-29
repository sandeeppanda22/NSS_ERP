"""
NSS ERP — temporary passwords an administrator emails: DB-free unit tests (owner 2026-12-28).

    python3 -m pytest tests/api/test_temp_password_unit.py --noconftest

Nothing is sent and no database is used: the cursor is a small stand-in and the mail senders are replaced.
"""

import json
import shutil
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi import HTTPException

from api.config import settings
from api.services import mailer
from api.services import temp_password_service as TP
from api.services.auth_service import validate_password_policy, verify_password

ROOT = Path(__file__).resolve().parents[2]


class FakeCur:
    """Answers fetchone() from a queue of rows, one per execute()."""

    def __init__(self, *rows):
        self.rows = list(rows)
        self.executed = []

    def execute(self, sql, params=None):
        self.executed.append((sql, params))
        self._row = self.rows.pop(0) if self.rows else None

    def fetchone(self):
        return self._row


@pytest.fixture
def mail_on(monkeypatch):
    monkeypatch.setattr(settings, "MAIL_PROVIDERS", ["SMTP"])
    monkeypatch.setattr(settings, "MAIL_FROM_ADDRESS", "nss.erp@example.com")
    monkeypatch.setattr(settings, "SMTP_USERNAME", "nss.erp@example.com")
    monkeypatch.setattr(settings, "SMTP_PASSWORD", "abcdabcdabcdabcd")
    sent = []
    monkeypatch.setitem(mailer._SENDERS, "SMTP", lambda to, subject, text, html: sent.append((to, subject, text, html)))
    return sent


class TestTheTemporaryPassword:

    def test_it_always_passes_the_password_policy(self):
        for _ in range(500):
            p = TP.make_temporary_password()
            assert len(p) == TP.TEMP_PASSWORD_LENGTH and validate_password_policy(p) == []

    def test_it_never_has_look_alike_characters(self):
        joined = "".join(TP.make_temporary_password() for _ in range(300))
        assert not set("0O1lI") & set(joined)

    def test_they_are_all_different(self):
        assert len({TP.make_temporary_password() for _ in range(300)}) == 300

    def test_it_works_for_the_configured_days(self, monkeypatch):
        monkeypatch.setattr(settings, "TEMP_PASSWORD_VALID_DAYS", 7)
        now = datetime(2026, 12, 28, 10, 0, tzinfo=timezone.utc)
        assert TP.temporary_expiry(now) == now + timedelta(days=7)


class TestPlanTyped:

    def test_a_typed_password_is_checked_and_hashed(self):
        plan = TP.plan_password(FakeCur(), person_pk="p", delivery="TYPED", typed_password="Typed1234",
                                force_password_change=False)
        assert plan.delivery == "TYPED" and plan.plain is None and plan.force_password_change is False
        assert verify_password(plan.password_hash, "Typed1234")

    def test_default_delivery_is_typed(self):
        plan = TP.plan_password(FakeCur(), person_pk="p", delivery=None, typed_password="Typed1234")
        assert plan.delivery == "TYPED"

    def test_no_password_is_422(self):
        with pytest.raises(HTTPException) as e:
            TP.plan_password(FakeCur(), person_pk="p", delivery="TYPED", typed_password=None)
        assert e.value.status_code == 422

    def test_a_weak_password_is_422(self):
        with pytest.raises(HTTPException) as e:
            TP.plan_password(FakeCur(), person_pk="p", delivery="TYPED", typed_password="weak")
        assert e.value.status_code == 422

    def test_an_unknown_delivery_is_422(self):
        with pytest.raises(HTTPException) as e:
            TP.plan_password(FakeCur(), person_pk="p", delivery="PIGEON", typed_password="Typed1234")
        assert e.value.status_code == 422


class TestPlanEmail:

    def test_a_temporary_password_is_made(self, mail_on):
        cur = FakeCur(("m@example.com", "Ram", "MALE"))
        plan = TP.plan_password(cur, person_pk="p", delivery="EMAIL", typed_password=None, force_password_change=False)
        assert plan.delivery == "EMAIL" and plan.plain and verify_password(plan.password_hash, plan.plain)
        assert plan.force_password_change is True                      # whatever the form said
        assert plan.password_expires_at > datetime.now(timezone.utc) + timedelta(days=6)

    def test_typing_one_as_well_is_refused(self, mail_on):
        with pytest.raises(HTTPException) as e:
            TP.plan_password(FakeCur(("m@example.com", "Ram", "MALE")), person_pk="p", delivery="EMAIL",
                             typed_password="Typed1234")
        assert e.value.status_code == 422

    def test_mail_not_set_up_is_422_before_anything_is_written(self, monkeypatch):
        monkeypatch.setattr(settings, "MAIL_PROVIDERS", [])
        with pytest.raises(HTTPException) as e:
            TP.plan_password(FakeCur(), person_pk="p", delivery="EMAIL", typed_password=None)
        assert e.value.status_code == 422 and e.value.detail == TP.NO_MAIL

    def test_no_email_on_record_is_422(self, mail_on):
        with pytest.raises(HTTPException) as e:
            TP.plan_password(FakeCur((None, "Ram", "MALE")), person_pk="p", delivery="EMAIL", typed_password=None)
        assert e.value.status_code == 422 and e.value.detail == TP.NO_EMAIL_ON_RECORD

    def test_a_blank_email_counts_as_none(self, mail_on):
        with pytest.raises(HTTPException):
            TP.plan_password(FakeCur(("   ", "Ram", "MALE")), person_pk="p", delivery="EMAIL", typed_password=None)


class TestDeliveryOptions:

    def test_offered(self, mail_on):
        o = TP.delivery_options(FakeCur(("member.name@example.com", "Sandeep", "MALE")), "p")
        assert o["email_available"] is True and o["masked_email"] == "me*********@example.com" and o["reason"] is None
        assert "member.name" not in json.dumps(o)                   # only the masked address ever leaves

    def test_not_offered_without_an_email(self, mail_on):
        o = TP.delivery_options(FakeCur((None, "Sandeep", None)), "p")
        assert o["email_available"] is False and o["reason"] == TP.NO_EMAIL_ON_RECORD

    def test_not_offered_without_mail(self, monkeypatch):
        monkeypatch.setattr(settings, "MAIL_PROVIDERS", [])
        o = TP.delivery_options(FakeCur(("a@b.com", "A", None)), "p")
        assert o["email_available"] is False and o["reason"] == TP.NO_MAIL


class TestDeliver:

    def _plan(self):
        return TP.PasswordPlan("EMAIL", "hash", datetime.now(timezone.utc), True, "Abc23456xy")

    def test_the_email_carries_the_id_the_password_and_the_link(self, mail_on, monkeypatch):
        monkeypatch.setattr(TP, "log_audit", lambda *a, **k: None)
        cur = FakeCur(("member.name@example.com", "Sandeep", "MALE"), ("SS12",))
        masked = TP.deliver(cur, self._plan(), person_pk="p", user_account_pk="u", base_url="http://localhost:8001/")
        assert masked == "me*********@example.com"
        to, subject, text, html = mail_on[0]
        assert to == "member.name@example.com" and subject == "Your NSS ERP login"
        assert "SS12" in text and "Abc23456xy" in text and "http://localhost:8001/login" in text
        assert text.startswith("Jayaguru 🙏🏻 Sandeep Bhai,") and "7 days" in text

    def test_a_typed_password_is_never_emailed(self, mail_on):
        plan = TP.PasswordPlan("TYPED", "hash", datetime.now(timezone.utc), True, None)
        assert TP.deliver(FakeCur(), plan, person_pk="p", user_account_pk="u", base_url="http://x") is None
        assert mail_on == []

    def test_a_failed_send_is_503_so_the_transaction_rolls_back(self, mail_on, monkeypatch):
        monkeypatch.setattr(TP, "log_audit", lambda *a, **k: None)

        def fails(*a):
            raise OSError("port blocked")

        monkeypatch.setitem(mailer._SENDERS, "SMTP", fails)
        with pytest.raises(HTTPException) as e:
            TP.deliver(FakeCur(("a@b.com", "A", None), ("SS1",)), self._plan(), person_pk="p",
                       user_account_pk="u", base_url="http://x")
        assert e.value.status_code == 503 and e.value.detail == TP.SEND_FAILED

    def test_the_audit_row_never_holds_the_password(self, mail_on, monkeypatch):
        seen = []
        monkeypatch.setattr(TP, "log_audit", lambda cur, **k: seen.append(k))
        TP.deliver(FakeCur(("a@b.com", "A", None), ("SS1",)), self._plan(), person_pk="p",
                   user_account_pk="u", base_url="http://x")
        assert seen and "Abc23456xy" not in json.dumps(seen, default=str)

    def test_login_link_prefers_the_public_address(self, monkeypatch):
        monkeypatch.setattr(settings, "PUBLIC_BASE_URL", "https://nss-erp.onrender.com")
        assert TP.login_url("http://127.0.0.1:8001/") == "https://nss-erp.onrender.com/login"
        monkeypatch.setattr(settings, "PUBLIC_BASE_URL", "")
        assert TP.login_url("http://127.0.0.1:8001/") == "http://127.0.0.1:8001/login"


class TestSevenDaysAndTheForcedChange:

    NOW = datetime(2026, 12, 28, tzinfo=timezone.utc)

    @pytest.mark.parametrize("force, expires, lapsed", [
        (True, NOW - timedelta(seconds=1), True),       # temporary password after its 7 days
        (True, NOW + timedelta(days=1), False),
        (False, NOW - timedelta(days=400), False),      # a password the member chose: never refused for age
        (True, None, False),
    ])
    def test_lapsed(self, force, expires, lapsed):
        assert TP.password_has_lapsed(force, expires, self.NOW) is lapsed

    @pytest.mark.parametrize("path, force, blocked", [
        ("/api/v1/auth/change-password", True, False),
        ("/api/v1/auth/change-password/", True, False),
        ("/api/v1/auth/logout", True, False),
        ("/api/v1/auth/me", True, True),
        ("/api/v1/admin/users", True, True),
        ("/api/v1/auth/me", False, False),
        ("/api/v1/admin/users", False, False),
    ])
    def test_change_required(self, path, force, blocked):
        assert TP.change_required_for(path, force) is blocked

    def test_the_server_applies_both_rules(self):
        dep = (ROOT / "api" / "dependencies" / "auth.py").read_text(encoding="utf-8")
        assert "temp_password_service.change_required_for(request.url.path, user_ctx.force_password_change)" in dep
        assert '"code": temp_password_service.CHANGE_REQUIRED_CODE' in dep
        auth = (ROOT / "api" / "routers" / "auth.py").read_text(encoding="utf-8")
        shared = auth.split("def complete_sign_in(", 1)[1]
        assert "temp_password_service.password_has_lapsed(force_pw_change, password_expires_at)" in shared

    def test_the_page_sends_the_member_back_to_sign_in(self):
        js = (ROOT / "frontend" / "assets" / "js" / "auth.js").read_text(encoding="utf-8")
        assert 'data.detail.code === "PASSWORD_CHANGE_REQUIRED"' in js
        assert "res.status === 403 && await this._passwordChangeRequired(res)" in js

    def test_after_google_sign_in_the_box_asks_for_the_temporary_password(self):
        """Owner 2026-12-28: a member who got the email but signs in with Google is asked for the
        TEMPORARY password by that name, then the new one twice."""
        auth = (ROOT / "api" / "routers" / "auth.py").read_text(encoding="utf-8")
        shared = auth.split("def complete_sign_in(", 1)[1]
        assert "temp_password_service.temporary_password_pending(cur, user_account_pk, force_pw_change)" in shared
        assert "temporary_password=temporary," in shared
        js = (ROOT / "frontend" / "assets" / "js" / "login.js").read_text(encoding="utf-8")
        assert "this.changeIsTemporary = !!data.temporary_password;" in js
        html = (ROOT / "frontend" / "login.html").read_text(encoding="utf-8")
        assert "changeIsTemporary ? 'Temporary Password (from your email)' : 'Current Password'" in html
        assert "Enter the temporary password from your email, then choose your own password." in html

    def test_a_wrong_current_password_is_403(self):
        auth = (ROOT / "api" / "routers" / "auth.py").read_text(encoding="utf-8")
        change = auth.split("def change_password(", 1)[1].split("\ndef ", 1)[0]
        assert "status_code=status.HTTP_403_FORBIDDEN,\n            detail=\"Current password is incorrect.\"" in change


class TestOneSharedImplementation:

    def test_all_three_endpoints_use_the_one_service(self):
        src = (ROOT / "api" / "routers" / "admin.py").read_text(encoding="utf-8")
        assert src.count("TP.plan_password(") == 3 and src.count("TP.deliver(") == 3
        assert "validate_and_hash_password" not in src                  # the old per-endpoint copies are gone
        assert "def password_delivery_options(" in src

    def test_only_the_service_makes_a_temporary_password(self):
        hits = [p.relative_to(ROOT).as_posix() for p in (ROOT / "api").rglob("*.py")
                if "def make_temporary_password" in p.read_text(encoding="utf-8")]
        assert hits == ["api/services/temp_password_service.py"]

    def test_the_email_masking_has_one_definition(self):
        hits = [p.relative_to(ROOT).as_posix() for p in (ROOT / "api").rglob("*.py")
                if "def mask_email" in p.read_text(encoding="utf-8") or "def _mask_email" in p.read_text(encoding="utf-8")]
        assert hits == ["api/services/mailer.py"]

    def test_the_deploy_template_lists_the_settings(self):
        assert "TEMP_PASSWORD_VALID_DAYS" in (ROOT / "api" / "config.py").read_text(encoding="utf-8")


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
class TestTheScreenHelpers:
    """password-delivery.js run in node (no browser): the rules every one of the five forms shares."""

    def _run(self, expr):
        js = (ROOT / "frontend" / "assets" / "js" / "password-delivery.js").read_text(encoding="utf-8")
        code = "const document = { addEventListener() {} };\n" + js + f"\nconsole.log(JSON.stringify({expr}));"
        out = subprocess.run(["node", "-e", code], capture_output=True, text=True, timeout=30)
        assert out.returncode == 0, out.stderr
        return json.loads(out.stdout)

    def test_emailing_sends_no_password_and_always_forces_the_change(self):
        got = self._run("NSSPasswordDelivery.fields({password_delivery:'EMAIL', password:'leftover1A', force_password_change:false}, 'password')")
        assert got == {"password_delivery": "EMAIL", "force_password_change": True}

    def test_typing_sends_the_password_under_the_forms_own_name(self):
        got = self._run("NSSPasswordDelivery.fields({password_delivery:'TYPED', new_password:'Typed1234', force_password_change:true}, 'new_password')")
        assert got == {"password_delivery": "TYPED", "new_password": "Typed1234", "force_password_change": True}

    @pytest.mark.parametrize("form, ready", [
        ({"password_delivery": "EMAIL"}, True),
        ({"password_delivery": "TYPED", "password": ""}, False),
        ({"password_delivery": "TYPED", "password": "x"}, True),
        ({"password_delivery": ""}, False),
        ({}, False),
    ])
    def test_ready(self, form, ready):
        assert self._run(f"NSSPasswordDelivery.ready({json.dumps(form)}, 'password')") is ready

    def test_the_sent_note(self):
        assert self._run("NSSPasswordDelivery.sentNote({temporary_password_sent_to:'sa***@gmail.com'})") == \
            " Temporary password emailed to sa***@gmail.com."
        assert self._run("NSSPasswordDelivery.sentNote({})") == ""


class TestTheFiveForms:

    def test_each_form_uses_the_shared_piece_and_no_longer_has_its_own_password_box(self):
        html = (ROOT / "frontend" / "admin.html").read_text(encoding="utf-8")
        for model, field in (("createForm", "password"), ("ssForm", "password"), ("cazForm", "password"),
                             ("resetForm", "new_password"), ("reactivateForm", "password")):
            assert f"x-password-delivery=\"'{model}'\" data-field=\"{field}\"" in html, model
            assert f'x-model="{model}.{field}"' not in html, model        # the old typed box is gone
            assert f"NSSPasswordDelivery.ready({model}, '{field}')" in html, model
        # the five forms, plus the Settings tab's "Members of my Sakha" (its shared block, on both pages; owner 2026-12-29)
        outside = html.split("<!-- SETTINGS:begin -->")[0] + html.split("<!-- SETTINGS:end -->")[1]
        assert outside.count("x-password-delivery=") == 5
        assert html.count("x-password-delivery=") == 6
        assert '<script src="/assets/js/password-delivery.js"></script>' in html

    def test_each_request_is_built_by_the_shared_helper(self):
        js = (ROOT / "frontend" / "assets" / "js" / "admin.js").read_text(encoding="utf-8")
        assert js.count("NSSPasswordDelivery.fields(") == 5
        assert js.count("NSSPasswordDelivery.sentNote(") >= 4
        assert js.count('password_delivery: ""') >= 8                     # every form (and every reset of it) has the key
