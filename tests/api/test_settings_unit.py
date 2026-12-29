"""
NSS ERP — Settings page, server side: DB-free unit tests (owner decisions 2026-12-28).

    python3 -m pytest tests/api/test_settings_unit.py --noconftest

No database: a small stand-in cursor answers the queries; the encryption runs for real.
"""

import inspect
from pathlib import Path

import pytest
from fastapi import HTTPException

from api.config import settings
from api.services import settings_service as SS

ROOT = Path(__file__).resolve().parents[2]


class FakeCur:
    """Answers each execute() from a queue: fetchone / fetchall read the next row set."""

    def __init__(self, *results):
        self.results = list(results)
        self.executed = []

    def execute(self, sql, params=None):
        self.executed.append((" ".join(sql.split()), params))
        self._res = self.results.pop(0) if self.results else []

    def fetchall(self):
        return list(self._res) if isinstance(self._res, list) else [self._res]

    def fetchone(self):
        if isinstance(self._res, list):
            return self._res[0] if self._res else None
        return self._res


@pytest.fixture
def key(monkeypatch):
    monkeypatch.setenv("SETTINGS_ENCRYPTION_KEY", "unit-test-settings-key")


class TestTheList:

    def test_every_setting_is_on_the_config_or_is_a_payment_key(self):
        for d in SS.SETTINGS:
            assert hasattr(settings, d.key), d.key            # value() falls back to settings.<KEY>
            assert d.group in {g for g, _l in SS.GROUPS}

    def test_secrets(self):
        secret = {d.key for d in SS.SETTINGS if d.secret}
        assert secret == {"SMTP_PASSWORD", "BREVO_API_KEY"}

    def test_what_never_moves_to_the_page(self):
        keys = {d.key for d in SS.SETTINGS}
        for stays in ("DB_PASSWORD", "DB_WRITE_PASSWORD", "JWT_SECRET_KEY", "AADHAAR_ENCRYPTION_KEYS",
                      "AADHAAR_HASH_PEPPER", "SETTINGS_ENCRYPTION_KEY"):
            assert stays not in keys

    def test_payment_keys_exist_only_for_known_accounts(self):
        d = SS.definition("UPI_SAKHA_A_KEY_SECRET", {"SAKHA_A"})
        assert d.secret and d.group == "PAYMENTS"
        assert SS.definition("UPI_SAKHA_A_KEY_ID", {"SAKHA_A"}).secret is False
        assert SS.definition("UPI_OTHER_KEY_SECRET", {"SAKHA_A"}) is None
        assert SS.definition("NOT_A_SETTING") is None


class TestEncryption:

    def test_round_trip(self, key):
        blob = SS.encrypt("SMTP_PASSWORD", "abcd efgh ijkl mnop")
        assert blob.startswith("v1:") and "abcd" not in blob
        assert SS.decrypt("SMTP_PASSWORD", blob) == "abcd efgh ijkl mnop"

    def test_a_value_cannot_be_moved_to_another_setting(self, key):
        blob = SS.encrypt("SMTP_PASSWORD", "x")
        with pytest.raises(ValueError):
            SS.decrypt("BREVO_API_KEY", blob)

    def test_a_changed_key_cannot_read_it(self, key, monkeypatch):
        blob = SS.encrypt("SMTP_PASSWORD", "x")
        monkeypatch.setenv("SETTINGS_ENCRYPTION_KEY", "a-different-key")
        with pytest.raises(ValueError):
            SS.decrypt("SMTP_PASSWORD", blob)

    def test_no_key(self, monkeypatch):
        monkeypatch.delenv("SETTINGS_ENCRYPTION_KEY", raising=False)
        monkeypatch.setattr(settings, "SETTINGS_ENCRYPTION_KEY", "")
        assert SS.encryption_ready() is False
        with pytest.raises(SS.SettingsKeyError):
            SS.encrypt("SMTP_PASSWORD", "x")

    def test_tampering_is_refused(self, key):
        blob = SS.encrypt("SMTP_PASSWORD", "x")
        v, n, c = blob.split(":")
        with pytest.raises(ValueError):
            SS.decrypt("SMTP_PASSWORD", ":".join((v, n, c[:-4] + "AAAA")))


class TestReading:

    def test_the_environment_applies_when_nothing_is_saved(self, monkeypatch):
        monkeypatch.setattr(settings, "SMTP_HOST", "smtp.example.com")
        assert SS.value("SMTP_HOST", cur=FakeCur([])) == "smtp.example.com"

    def test_a_saved_value_wins_and_is_typed_like_the_config(self, key, monkeypatch):
        monkeypatch.setattr(settings, "SMTP_PORT", 587)
        monkeypatch.setattr(settings, "MAIL_PROVIDERS", [])
        rows = [("SMTP_PORT", False, "465", None), ("MAIL_PROVIDERS", False, "brevo, smtp", None),
                ("SMTP_PASSWORD", True, None, SS.encrypt("SMTP_PASSWORD", "abcd efgh ijkl mnop"))]
        assert SS.value("SMTP_PORT", cur=FakeCur(rows)) == 465
        assert SS.value("MAIL_PROVIDERS", cur=FakeCur(rows)) == ["BREVO", "SMTP"]
        assert SS.value("SMTP_PASSWORD", cur=FakeCur(rows)) == "abcdefghijklmnop"     # App-password spaces dropped

    def test_an_unreadable_secret_falls_back_to_the_environment(self, key, monkeypatch):
        blob = SS.encrypt("BREVO_API_KEY", "page-key")
        monkeypatch.setenv("SETTINGS_ENCRYPTION_KEY", "changed")
        monkeypatch.setattr(settings, "BREVO_API_KEY", "env-key")
        assert SS.value("BREVO_API_KEY", cur=FakeCur([("BREVO_API_KEY", True, None, blob)])) == "env-key"

    def test_payment_keys_read_the_page_then_the_environment(self, monkeypatch):
        monkeypatch.setenv("UPI_SAKHA_A_KEY_ID", "env-id")
        assert SS.env_string("UPI_SAKHA_A_KEY_ID", cur=FakeCur([])) == "env-id"
        assert SS.env_string("UPI_SAKHA_A_KEY_ID", cur=FakeCur([("UPI_SAKHA_A_KEY_ID", False, "page-id", None)])) == "page-id"

    def test_tests_never_read_the_real_saved_settings(self):
        assert SS._store_in_use() is False                 # inside pytest
        assert SS._saved() == {}


class TestSaving:

    def _cur(self):
        # payment_refs(), then the soft-delete of the old row (RETURNING nothing), then the insert
        return FakeCur([], [], [])

    def test_a_secret_is_saved_only_encrypted(self, key):
        cur = self._cur()
        SS.save(cur, "SMTP_PASSWORD", "abcd efgh ijkl mnop")
        sql, params = cur.executed[-1]
        assert sql.startswith("INSERT INTO nss.runtime_setting")
        assert params[1] is True and params[2] is None and params[3].startswith("v1:")
        assert "abcd" not in str(params)

    def test_a_plain_setting_is_saved_as_text(self, key):
        cur = self._cur()
        SS.save(cur, "SMTP_HOST", " smtp.gmail.com ")
        params = cur.executed[-1][1]
        assert params[1] is False and params[2] == "smtp.gmail.com" and params[3] is None

    def test_a_secret_needs_the_key(self, monkeypatch):
        monkeypatch.delenv("SETTINGS_ENCRYPTION_KEY", raising=False)
        monkeypatch.setattr(settings, "SETTINGS_ENCRYPTION_KEY", "")
        with pytest.raises(HTTPException) as e:
            SS.save(self._cur(), "BREVO_API_KEY", "xkeysib-123")
        assert e.value.status_code == 503

    @pytest.mark.parametrize("key_, raw", [
        ("SMTP_PORT", "five"), ("SMTP_PORT", "0"), ("MAIL_FROM_ADDRESS", "not-an-email"),
        ("PUBLIC_BASE_URL", "nss.example.com"), ("MAIL_PROVIDERS", "SMTP,PIGEON"), ("MAIL_PROVIDERS", "SMTP,SMTP"),
        ("SMTP_HOST", "   "),
    ])
    def test_bad_values_are_422(self, key, key_, raw):
        with pytest.raises(HTTPException) as e:
            SS.save(self._cur(), key_, raw)
        assert e.value.status_code == 422

    def test_providers_and_urls_are_tidied(self, key):
        cur = self._cur()
        SS.save(cur, "MAIL_PROVIDERS", "brevo, smtp")
        assert cur.executed[-1][1][2] == "BREVO,SMTP"
        cur = self._cur()
        SS.save(cur, "PUBLIC_BASE_URL", "https://nss-erp.onrender.com/")
        assert cur.executed[-1][1][2] == "https://nss-erp.onrender.com"

    def test_an_unknown_setting_is_404(self, key):
        with pytest.raises(HTTPException) as e:
            SS.save(self._cur(), "DB_PASSWORD", "x")
        assert e.value.status_code == 404


class TestThePageList:

    def test_a_secret_is_only_set_or_not_set(self, key, monkeypatch):
        monkeypatch.setattr(settings, "BREVO_API_KEY", "")
        rows = [("SMTP_PASSWORD", True, None, SS.encrypt("SMTP_PASSWORD", "topsecret1"))]
        cur = FakeCur(rows, [("SAKHA_A",)])
        page = SS.list_for_page(cur)
        by_key = {s["key"]: s for s in page["settings"]}
        assert by_key["SMTP_PASSWORD"]["value"] is None and by_key["SMTP_PASSWORD"]["source"] == "PAGE"
        assert by_key["BREVO_API_KEY"]["source"] == "NONE"
        assert "topsecret1" not in str(page)
        assert "UPI_SAKHA_A_KEY_SECRET" in by_key and page["payment_refs"] == ["SAKHA_A"]

    def test_an_unreadable_secret_is_flagged(self, key, monkeypatch):
        blob = SS.encrypt("SMTP_PASSWORD", "x")
        monkeypatch.setenv("SETTINGS_ENCRYPTION_KEY", "changed")
        page = SS.list_for_page(FakeCur([("SMTP_PASSWORD", True, None, blob)], []))
        row = next(s for s in page["settings"] if s["key"] == "SMTP_PASSWORD")
        assert row["unreadable"] is True and row["saved_on_page"] is True


class TestNotificationChoices:

    def test_only_notices_can_be_switched_off(self):
        assert [c["code"] for c in SS.NOTIFICATION_CATEGORIES if c["can_turn_off"]] == ["NOTICES"]

    def test_an_always_on_kind_cannot_be_switched_off(self, monkeypatch):
        monkeypatch.setattr(SS, "channel_available", lambda ch, phone="SMS": True)
        for code in ("PERSONAL", "RECEIPTS", "SECURITY"):
            with pytest.raises(HTTPException):
                SS.set_preference(FakeCur(), "p", code, "EMAIL", False)

    def test_the_channels_are_email_and_phone(self):
        assert [c["code"] for c in SS.CHANNELS] == ["EMAIL", "PHONE"]
        assert [c["code"] for c in SS.PHONE_CHANNELS] == ["SMS", "WHATSAPP"]
        assert SS.DEFAULT_PHONE_CHANNEL == "SMS"
        with pytest.raises(HTTPException):
            SS.set_preference(FakeCur(), "p", "NOTICES", "WHATSAPP", True)      # a route, not a channel

    def test_the_phone_cannot_be_chosen_until_texts_or_whatsapp_are_set_up(self):
        with pytest.raises(HTTPException) as e:
            SS.set_preference(FakeCur([]), "p", "NOTICES", "PHONE", True)
        assert "not available" in e.value.detail

    def test_no_choice_saved_means_on_and_text_messages(self, monkeypatch):
        monkeypatch.setattr(SS, "delivery_available", lambda code: code == "EMAIL")
        prefs = SS.preferences(FakeCur([], [], [(True,)]), "p")       # no choices, no phone switch, has a mobile
        notices_email = next(r for r in prefs["preferences"] if r["category"] == "NOTICES" and r["channel"] == "EMAIL")
        assert notices_email["enabled"] is True and notices_email["can_change"] is True
        security = next(r for r in prefs["preferences"] if r["category"] == "SECURITY" and r["channel"] == "EMAIL")
        assert security["enabled"] is True and security["can_change"] is False
        phone = next(c for c in prefs["channels"] if c["code"] == "PHONE")
        assert phone["label"] == "Text message" and phone["available"] is False
        assert prefs["phone"]["channel"] == "SMS" and prefs["phone"]["use_whatsapp"] is False
        assert prefs["phone"]["has_mobile"] is True

    def test_the_phone_column_follows_the_switch(self, monkeypatch):
        monkeypatch.setattr(SS, "delivery_available", lambda code: code in ("EMAIL", "WHATSAPP"))
        prefs = SS.preferences(FakeCur([], [("WHATSAPP",)], [(False,)]), "p")
        phone = next(c for c in prefs["channels"] if c["code"] == "PHONE")
        assert phone["label"] == "WhatsApp" and phone["available"] is True
        assert prefs["phone"]["use_whatsapp"] is True and prefs["phone"]["has_mobile"] is False

    def test_the_switch_keeps_history_and_ignores_no_change(self):
        cur = FakeCur([])                                           # no row = SMS already
        SS.set_phone_channel(cur, "p", False)
        assert len(cur.executed) == 1                               # only the read: nothing to change
        cur = FakeCur([], [], [])
        SS.set_phone_channel(cur, "p", True, actor_sangha_sevi_pk="a")
        assert cur.executed[1][0].startswith("UPDATE nss.notification_phone_channel SET is_active = FALSE")
        assert cur.executed[2][0].startswith("INSERT INTO nss.notification_phone_channel")
        assert cur.executed[2][1] == ("p", "WHATSAPP", "a")

    def test_wants(self):
        assert SS.wants(FakeCur(), "p", "SECURITY", "EMAIL") is True            # never asks the database
        assert SS.wants(FakeCur([]), "p", "NOTICES", "EMAIL") is True            # no choice = on
        assert SS.wants(FakeCur([(False,)]), "p", "NOTICES", "EMAIL") is False

    def test_never_both_a_text_and_a_whatsapp(self):
        # no switch saved = text messages: SMS yes, WhatsApp no - even for messages that are always sent
        assert SS.wants(FakeCur([]), "p", "SECURITY", "SMS") is True
        assert SS.wants(FakeCur([]), "p", "SECURITY", "WHATSAPP") is False
        # WhatsApp switched on: the opposite
        assert SS.wants(FakeCur([("WHATSAPP",)]), "p", "RECEIPTS", "WHATSAPP") is True
        assert SS.wants(FakeCur([("WHATSAPP",)]), "p", "RECEIPTS", "SMS") is False
        # a kind switched off for the phone stays off whichever route
        assert SS.wants(FakeCur([("WHATSAPP",)], [(False,)]), "p", "NOTICES", "WHATSAPP") is False


class TestEverySettingReadsThroughTheService:

    @pytest.mark.parametrize("path, keys", [
        ("api/services/mailer.py", ["MAIL_PROVIDERS", "MAIL_FROM_ADDRESS", "MAIL_FROM_NAME", "SMTP_HOST",
                                    "SMTP_PORT", "SMTP_USERNAME", "SMTP_PASSWORD", "BREVO_API_KEY"]),
        ("api/services/temp_password_service.py", ["TEMP_PASSWORD_VALID_DAYS", "PUBLIC_BASE_URL"]),
        ("api/services/google_sign_in.py", ["GOOGLE_CLIENT_ID"]),
        ("api/routers/google_auth.py", ["GOOGLE_CLIENT_ID"]),
        ("api/routers/registration.py", ["GOOGLE_CLIENT_ID"]),
        ("api/middleware.py", ["GOOGLE_CLIENT_ID"]),
    ])
    def test_no_direct_reads_left(self, path, keys):
        src = (ROOT / path).read_text(encoding="utf-8")
        for k in keys:
            assert f"settings.{k}" not in src.replace("settings_service.value", ""), (path, k)

    def test_payment_keys_read_through_the_service(self):
        src = (ROOT / "api" / "services" / "upi_gateway.py").read_text(encoding="utf-8")
        body = src.split("def credentials_for(", 1)[1].split("\ndef ", 1)[0]
        assert 'env_string(prefix + "KEY_SECRET")' in body and "os.environ" not in body


class TestTheRouter:

    def test_who_sees_which_section(self):
        src = (ROOT / "api" / "routers" / "settings.py").read_text(encoding="utf-8")
        assert 'sections = ["security", "notifications"]' in src
        assert 'sections.append("members")' in src and 'sections.append("app")' in src
        assert 'user.has_any_permission("FOUNDATION_VIEW", "FOUNDATION_MANAGE")' in src

    def test_every_app_route_is_for_the_nss_erp_administrator(self):
        from api.routers import settings as R
        for fn in (R.app_settings, R.save_app_setting, R.clear_app_setting, R.send_test_email):
            assert "_require_super_admin(user)" in inspect.getsource(fn), fn.__name__

    def test_a_sakha_admin_reaches_only_members_in_scope(self):
        from api.routers import settings as R
        assert 'require_person_in_scope(cur, user, str(person_pk), "change the settings of members")' in \
            inspect.getsource(R._require_member_admin)

    def test_the_audit_never_holds_a_value(self):
        from api.routers import settings as R
        for fn in (R.save_app_setting, R.clear_app_setting):
            src = inspect.getsource(fn)
            assert 'detail={"setting": key}' in src and "body.value" not in src.split("log_audit", 1)[1]
