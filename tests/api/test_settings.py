"""
NSS ERP — Settings page, server side: integration tests (owner decisions 2026-12-28).

Needs the project database:  python3 -m pytest tests/api/test_settings.py

Every write is rolled back by the conftest SAVEPOINT. No real email is sent (the SMTP sender only records).
The admin is the NSS ERP Administrator from tests/api/test_admin.py; the "member" is a new person with a
login and no role (tests/registration_support.py).
"""

import pytest

from api.config import settings
from api.services import mailer
from api.services import settings_service as SS
from tests.api.test_admin import admin_headers, admin_tokens, admin_user  # noqa: F401 (fixtures)
from tests.registration_support import add_user_account, create_person_with_sangha_sevi

pytestmark = [pytest.mark.integration]

MEMBER_PASSWORD = "MemberPass1"


@pytest.fixture
def key(monkeypatch):
    monkeypatch.setenv("SETTINGS_ENCRYPTION_KEY", "integration-test-settings-key")


@pytest.fixture
def mail_on(monkeypatch):
    monkeypatch.setattr(settings, "MAIL_PROVIDERS", ["SMTP"])
    monkeypatch.setattr(settings, "MAIL_FROM_ADDRESS", "nss.erp@example.com")
    monkeypatch.setattr(settings, "SMTP_USERNAME", "nss.erp@example.com")
    monkeypatch.setattr(settings, "SMTP_PASSWORD", "abcdabcdabcdabcd")
    sent = []
    monkeypatch.setitem(mailer._SENDERS, "SMTP", lambda to, s, t, h: sent.append((to, s, t)))
    return sent


@pytest.fixture
def sakha_pk(write_conn):
    cur = write_conn.cursor()
    cur.execute("""
        SELECT o.organization_pk FROM nss.organization o
        JOIN nss.master_data t ON t.master_data_pk = o.organization_type_master_data_pk
        WHERE nss.fn_is_sakha_like_org_type(t.value_code) AND o.is_active = TRUE LIMIT 1
    """)
    row = cur.fetchone()
    if row is None:
        pytest.skip("No Sakha seeded.")
    return str(row[0])


@pytest.fixture
def member(client, write_conn, sakha_pk):
    """A member with a login and NO role."""
    person_pk, sevi_id = create_person_with_sangha_sevi(write_conn, sakha_pk, id_prefix="TST")
    add_user_account(write_conn, person_pk, MEMBER_PASSWORD, status="ACTIVE")
    token = client.post("/api/v1/auth/login", json={"login_id": sevi_id, "password": MEMBER_PASSWORD}).json()["access_token"]
    return {"person_pk": person_pk, "headers": {"Authorization": f"Bearer {token}"}}


# ── Which sections ─────────────────────────────────────────────────────

class TestSections:

    def test_a_member_sees_only_their_own(self, client, member):
        data = client.get("/api/v1/settings", headers=member["headers"]).json()
        assert data["sections"] == ["security", "notifications"] and data["is_super_admin"] is False

    def test_the_nss_erp_administrator_sees_everything(self, client, admin_headers):
        data = client.get("/api/v1/settings", headers=admin_headers).json()
        assert {"security", "notifications", "members", "app"} <= set(data["sections"])

    def test_anonymous_is_401(self, client):
        assert client.get("/api/v1/settings").status_code == 401


# ── My notification choices ────────────────────────────────────────────

class TestMyChoices:

    def test_notices_can_be_switched_off_and_on(self, client, member, mail_on):
        off = client.put("/api/v1/settings/notifications", headers=member["headers"],
                         json={"category": "NOTICES", "channel": "EMAIL", "enabled": False})
        assert off.status_code == 200, off.text
        row = next(r for r in off.json()["preferences"] if r["category"] == "NOTICES" and r["channel"] == "EMAIL")
        assert row["enabled"] is False
        back = client.put("/api/v1/settings/notifications", headers=member["headers"],
                          json={"category": "NOTICES", "channel": "EMAIL", "enabled": True}).json()
        assert next(r for r in back["preferences"] if r["category"] == "NOTICES" and r["channel"] == "EMAIL")["enabled"]

    def test_receipts_cannot_be_switched_off(self, client, member, mail_on):
        res = client.put("/api/v1/settings/notifications", headers=member["headers"],
                         json={"category": "RECEIPTS", "channel": "EMAIL", "enabled": False})
        assert res.status_code == 422

    def test_history_is_kept(self, client, member, write_conn, mail_on):
        for enabled in (False, True, False):
            client.put("/api/v1/settings/notifications", headers=member["headers"],
                       json={"category": "NOTICES", "channel": "EMAIL", "enabled": enabled})
        cur = write_conn.cursor()
        cur.execute("SELECT COUNT(*), COUNT(*) FILTER (WHERE is_active) FROM nss.notification_preference WHERE person_pk = %s",
                    (member["person_pk"],))
        assert cur.fetchone() == (3, 1)


# ── Text message or WhatsApp: one switch per member (owner 2026-12-29) ──

class TestThePhoneSwitch:

    def test_text_messages_are_the_default(self, client, member):
        prefs = client.get("/api/v1/settings/notifications", headers=member["headers"]).json()
        assert prefs["phone"]["channel"] == "SMS" and prefs["phone"]["use_whatsapp"] is False
        assert [c["code"] for c in prefs["channels"]] == ["EMAIL", "PHONE"]
        assert next(c for c in prefs["channels"] if c["code"] == "PHONE")["label"] == "Text message"

    def test_whatsapp_can_be_switched_on_and_off_and_history_is_kept(self, client, member, write_conn):
        on = client.put("/api/v1/settings/notifications/phone", headers=member["headers"], json={"use_whatsapp": True})
        assert on.status_code == 200, on.text
        assert on.json()["phone"]["use_whatsapp"] is True
        assert next(c for c in on.json()["channels"] if c["code"] == "PHONE")["label"] == "WhatsApp"
        again = client.put("/api/v1/settings/notifications/phone", headers=member["headers"], json={"use_whatsapp": True})
        assert again.status_code == 200                                    # the same choice changes nothing
        off = client.put("/api/v1/settings/notifications/phone", headers=member["headers"], json={"use_whatsapp": False})
        assert off.json()["phone"]["channel"] == "SMS"
        cur = write_conn.cursor()
        cur.execute("SELECT COUNT(*), COUNT(*) FILTER (WHERE is_active) FROM nss.notification_phone_channel WHERE person_pk = %s",
                    (member["person_pk"],))
        assert cur.fetchone() == (2, 1)

    def test_never_a_text_and_a_whatsapp_together(self, client, member, write_conn):
        from api.services import settings_service as SS
        client.put("/api/v1/settings/notifications/phone", headers=member["headers"], json={"use_whatsapp": True})
        cur = write_conn.cursor()
        assert SS.wants(cur, member["person_pk"], "RECEIPTS", "WHATSAPP") is True
        assert SS.wants(cur, member["person_pk"], "RECEIPTS", "SMS") is False

    def test_an_admin_sets_a_members_switch(self, client, admin_headers, member):
        res = client.put(f"/api/v1/settings/members/{member['person_pk']}/notifications/phone", headers=admin_headers,
                         json={"use_whatsapp": True})
        assert res.status_code == 200, res.text
        mine = client.get("/api/v1/settings/notifications", headers=member["headers"]).json()
        assert mine["phone"]["use_whatsapp"] is True

    def test_a_member_cannot_set_another_members_switch(self, client, member, write_conn, sakha_pk):
        other_pk, _ = create_person_with_sangha_sevi(write_conn, sakha_pk, id_prefix="TSP")
        res = client.put(f"/api/v1/settings/members/{other_pk}/notifications/phone", headers=member["headers"],
                         json={"use_whatsapp": True})
        assert res.status_code == 403

    def test_anonymous_is_401(self, client):
        assert client.put("/api/v1/settings/notifications/phone", json={"use_whatsapp": True}).status_code == 401


# ── A Sakha admin for their members ────────────────────────────────────

class TestForAMember:

    def test_an_admin_changes_a_members_choice(self, client, admin_headers, member, mail_on):
        res = client.put(f"/api/v1/settings/members/{member['person_pk']}/notifications", headers=admin_headers,
                         json={"category": "NOTICES", "channel": "EMAIL", "enabled": False})
        assert res.status_code == 200, res.text
        mine = client.get("/api/v1/settings/notifications", headers=member["headers"]).json()
        assert next(r for r in mine["preferences"] if r["category"] == "NOTICES" and r["channel"] == "EMAIL")["enabled"] is False

    def test_a_member_cannot_change_another_member(self, client, member, write_conn, sakha_pk):
        other_pk, _ = create_person_with_sangha_sevi(write_conn, sakha_pk, id_prefix="TSO")
        res = client.get(f"/api/v1/settings/members/{other_pk}/notifications", headers=member["headers"])
        assert res.status_code == 403


# ── App settings (NSS ERP Administrator) ───────────────────────────────

class TestAppSettings:

    def test_a_member_cannot_see_them(self, client, member):
        assert client.get("/api/v1/settings/app", headers=member["headers"]).status_code == 403
        assert client.put("/api/v1/settings/app/SMTP_HOST", headers=member["headers"],
                          json={"value": "x.example.com"}).status_code == 403

    def test_a_secret_is_saved_encrypted_and_never_sent_back(self, client, admin_headers, write_conn, key):
        res = client.put("/api/v1/settings/app/BREVO_API_KEY", headers=admin_headers, json={"value": "xkeysib-secret-123"})
        assert res.status_code == 200, res.text
        assert "xkeysib-secret-123" not in res.text
        row = next(s for s in res.json()["settings"] if s["key"] == "BREVO_API_KEY")
        assert row["source"] == "PAGE" and row["value"] is None
        cur = write_conn.cursor()
        cur.execute("SELECT value_text, value_encrypted FROM nss.runtime_setting WHERE setting_key = 'BREVO_API_KEY' AND is_active")
        text, blob = cur.fetchone()
        assert text is None and blob.startswith("v1:") and "xkeysib" not in blob
        assert SS.value("BREVO_API_KEY", cur=cur) == "xkeysib-secret-123"     # the app reads it back

    def test_the_audit_log_never_holds_the_secret(self, client, admin_headers, write_conn, key):
        client.put("/api/v1/settings/app/SMTP_PASSWORD", headers=admin_headers, json={"value": "neverlogged99"})
        cur = write_conn.cursor()
        cur.execute("SELECT COUNT(*) FROM nss.system_event_log WHERE detail::text LIKE '%%neverlogged99%%'")
        assert cur.fetchone()[0] == 0
        cur.execute("SELECT COUNT(*) FROM nss.field_change_log WHERE COALESCE(old_value, '') || COALESCE(new_value, '') LIKE '%%neverlogged99%%'")
        assert cur.fetchone()[0] == 0

    def test_a_plain_setting_shows_its_value_and_clear_brings_back_the_environment(self, client, admin_headers,
                                                                                   write_conn, monkeypatch):
        monkeypatch.setattr(settings, "SMTP_HOST", "smtp.env.example.com")
        saved = client.put("/api/v1/settings/app/SMTP_HOST", headers=admin_headers, json={"value": "smtp.page.example.com"}).json()
        assert next(s for s in saved["settings"] if s["key"] == "SMTP_HOST")["value"] == "smtp.page.example.com"
        cleared = client.delete("/api/v1/settings/app/SMTP_HOST", headers=admin_headers)
        assert cleared.status_code == 200
        row = next(s for s in cleared.json()["settings"] if s["key"] == "SMTP_HOST")
        assert row["source"] == "ENV" and row["value"] == "smtp.env.example.com"

    def test_clear_with_nothing_saved_is_404(self, client, admin_headers):
        assert client.delete("/api/v1/settings/app/MAIL_FROM_NAME", headers=admin_headers).status_code == 404

    def test_a_bad_value_is_422(self, client, admin_headers):
        assert client.put("/api/v1/settings/app/SMTP_PORT", headers=admin_headers, json={"value": "abc"}).status_code == 422

    def test_a_setting_that_must_stay_in_the_environment_is_404(self, client, admin_headers):
        assert client.put("/api/v1/settings/app/JWT_SECRET_KEY", headers=admin_headers, json={"value": "x"}).status_code == 404

    def test_a_secret_without_the_encryption_key_is_503(self, client, admin_headers, monkeypatch):
        monkeypatch.delenv("SETTINGS_ENCRYPTION_KEY", raising=False)
        monkeypatch.setattr(settings, "SETTINGS_ENCRYPTION_KEY", "")
        res = client.put("/api/v1/settings/app/SMTP_PASSWORD", headers=admin_headers, json={"value": "x"})
        assert res.status_code == 503 and "SETTINGS_ENCRYPTION_KEY" in res.text


class TestTestEmail:

    def test_sent(self, client, admin_headers, mail_on):
        res = client.post("/api/v1/settings/app/test-email", headers=admin_headers, json={"to": "admin.test@example.com"})
        assert res.status_code == 200, res.text
        assert res.json()["provider"] == "SMTP" and mail_on[0][0] == "admin.test@example.com"

    def test_not_ready_says_why(self, client, admin_headers, monkeypatch):
        monkeypatch.setattr(settings, "MAIL_PROVIDERS", ["SMTP"])
        monkeypatch.setattr(settings, "SMTP_PASSWORD", "")
        res = client.post("/api/v1/settings/app/test-email", headers=admin_headers, json={"to": "admin.test@example.com"})
        assert res.status_code == 422 and "SMTP" in res.text

    def test_a_failed_send_is_502(self, client, admin_headers, mail_on, monkeypatch):
        def fails(*a):
            raise OSError("port blocked")

        monkeypatch.setitem(mailer._SENDERS, "SMTP", fails)
        res = client.post("/api/v1/settings/app/test-email", headers=admin_headers, json={"to": "admin.test@example.com"})
        assert res.status_code == 502
