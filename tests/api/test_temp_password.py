"""
NSS ERP — temporary passwords an administrator emails: integration tests (owner 2026-12-28).

Needs the project database:  python3 -m pytest tests/api/test_temp_password.py

Nothing is really sent: the SMTP sender only records what it was handed. Every write is rolled back by
the conftest SAVEPOINT.

Covers the three endpoints behind the five admin forms (POST /admin/users, POST /admin/sangha-sevi,
POST /admin/users/{pk}/reset-password), the lookup the forms call, and the two sign-in rules: a temporary
password stops working after its 7 days, and a member who must change their password can do nothing else.
"""

import re
from datetime import datetime, timedelta, timezone

import pytest

from api.config import settings
from api.services import mailer
from api.services.auth_service import verify_password
from tests.api.test_admin import admin_headers, admin_tokens, admin_user  # noqa: F401 (fixtures)
from tests.registration_support import create_person_with_sangha_sevi

pytestmark = [pytest.mark.integration]


@pytest.fixture
def mail_on(monkeypatch):
    monkeypatch.setattr(settings, "MAIL_PROVIDERS", ["SMTP"])
    monkeypatch.setattr(settings, "MAIL_FROM_ADDRESS", "nss.erp@example.com")
    monkeypatch.setattr(settings, "SMTP_USERNAME", "nss.erp@example.com")
    monkeypatch.setattr(settings, "SMTP_PASSWORD", "abcdabcdabcdabcd")
    monkeypatch.setattr(settings, "PUBLIC_BASE_URL", "")
    sent = []
    monkeypatch.setitem(mailer._SENDERS, "SMTP", lambda to, subject, text, html: sent.append((to, subject, text)))
    return sent


@pytest.fixture
def mail_off(monkeypatch):
    monkeypatch.setattr(settings, "MAIL_PROVIDERS", [])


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
def member(write_conn, sakha_pk):
    """A new person with an email, an active Sangha Sevi ID and NO login."""
    person_pk, sevi_id = create_person_with_sangha_sevi(write_conn, sakha_pk, id_prefix="TTP")
    return {"person_pk": person_pk, "sangha_sevi_id": sevi_id}


def _set_email(write_conn, person_pk, email):
    write_conn.cursor().execute("UPDATE nss.person SET email = %s WHERE person_pk = %s", (email, str(person_pk)))


def _temp_password_from(mail):
    to, subject, text = mail
    return re.search(r"Temporary password: (\S+)", text).group(1)


def _account(write_conn, person_pk):
    cur = write_conn.cursor()
    cur.execute("SELECT user_account_pk, password_hash, force_password_change, password_expires_at "
                "FROM nss.user_account WHERE person_pk = %s", (str(person_pk),))
    return cur.fetchone()


# ── The lookup the forms call ──────────────────────────────────────────

class TestWhatTheFormsAsk:

    def test_email_is_offered_with_a_masked_address(self, client, admin_headers, member, mail_on):
        res = client.get(f"/api/v1/admin/password-delivery?person_pk={member['person_pk']}", headers=admin_headers)
        assert res.status_code == 200, res.text
        data = res.json()
        assert data["email_available"] is True and "@example.test" in data["masked_email"] and "*" in data["masked_email"]
        assert data["valid_days"] == 7

    def test_not_offered_without_an_email(self, client, admin_headers, member, write_conn, mail_on):
        _set_email(write_conn, member["person_pk"], None)
        data = client.get(f"/api/v1/admin/password-delivery?person_pk={member['person_pk']}", headers=admin_headers).json()
        assert data["email_available"] is False and "no email" in data["reason"]

    def test_not_offered_when_mail_is_not_set_up(self, client, admin_headers, member, mail_off):
        data = client.get(f"/api/v1/admin/password-delivery?person_pk={member['person_pk']}", headers=admin_headers).json()
        assert data["email_available"] is False and "not set up" in data["reason"]

    def test_reset_password_asks_by_account(self, client, admin_headers, member, mail_on):
        created = client.post("/api/v1/admin/users", headers=admin_headers,
                              json={"person_pk": member["person_pk"], "password_delivery": "EMAIL"}).json()
        data = client.get(f"/api/v1/admin/password-delivery?user_account_pk={created['user_account_pk']}",
                          headers=admin_headers).json()
        assert data["email_available"] is True

    def test_exactly_one_id_is_needed(self, client, admin_headers):
        assert client.get("/api/v1/admin/password-delivery", headers=admin_headers).status_code == 422


# ── POST /admin/users (Create Person & Account, Create Account, Reactivate) ──

class TestCreateUser:

    def test_the_temporary_password_is_emailed_and_never_returned(self, client, admin_headers, member, write_conn, mail_on):
        res = client.post("/api/v1/admin/users", headers=admin_headers,
                          json={"person_pk": member["person_pk"], "password_delivery": "EMAIL", "force_password_change": False})
        assert res.status_code == 201, res.text
        data = res.json()
        assert data["force_password_change"] is True                       # always, for a temporary password
        assert data["temporary_password_sent_to"] and "*" in data["temporary_password_sent_to"]
        assert len(mail_on) == 1
        password = _temp_password_from(mail_on[0])
        assert password not in res.text                                    # the administrator never sees it
        _ua, pw_hash, force, expires = _account(write_conn, member["person_pk"])
        assert verify_password(pw_hash, password) and force is True
        assert timedelta(days=6) < expires - datetime.now(timezone.utc) <= timedelta(days=7, minutes=1)
        assert mail_on[0][2].startswith("Jayaguru")                        # the greeting
        assert member["sangha_sevi_id"] in mail_on[0][2]                   # their ID is in the email

    def test_typing_still_works_and_sends_nothing(self, client, admin_headers, member, mail_on):
        res = client.post("/api/v1/admin/users", headers=admin_headers,
                          json={"person_pk": member["person_pk"], "password": "Typed12345", "password_delivery": "TYPED"})
        assert res.status_code == 201, res.text
        assert res.json()["temporary_password_sent_to"] is None and mail_on == []

    def test_no_email_on_record_is_422_and_creates_nothing(self, client, admin_headers, member, write_conn, mail_on):
        _set_email(write_conn, member["person_pk"], None)
        res = client.post("/api/v1/admin/users", headers=admin_headers,
                          json={"person_pk": member["person_pk"], "password_delivery": "EMAIL"})
        assert res.status_code == 422 and "no email" in res.text
        assert _account(write_conn, member["person_pk"]) is None and mail_on == []

    def test_mail_not_set_up_is_422(self, client, admin_headers, member, mail_off):
        res = client.post("/api/v1/admin/users", headers=admin_headers,
                          json={"person_pk": member["person_pk"], "password_delivery": "EMAIL"})
        assert res.status_code == 422 and "not set up" in res.text

    def test_a_failed_send_is_503_and_creates_nothing(self, client, admin_headers, member, write_conn, mail_on, monkeypatch):
        def fails(*a):
            raise OSError("blocked")

        monkeypatch.setitem(mailer._SENDERS, "SMTP", fails)
        res = client.post("/api/v1/admin/users", headers=admin_headers,
                          json={"person_pk": member["person_pk"], "password_delivery": "EMAIL"})
        assert res.status_code == 503
        assert _account(write_conn, member["person_pk"]) is None

    def test_typed_without_a_password_is_422(self, client, admin_headers, member):
        res = client.post("/api/v1/admin/users", headers=admin_headers,
                          json={"person_pk": member["person_pk"], "password_delivery": "TYPED"})
        assert res.status_code == 422

    def test_an_emailed_request_with_a_typed_password_is_422(self, client, admin_headers, member, mail_on):
        res = client.post("/api/v1/admin/users", headers=admin_headers,
                          json={"person_pk": member["person_pk"], "password_delivery": "EMAIL", "password": "Typed12345"})
        assert res.status_code == 422


# ── POST /admin/sangha-sevi with a bundled login ───────────────────────

class TestCreateSanghaSeviWithALogin:

    def _body(self, person_pk, sakha_pk, membership_type_pk, **extra):
        return {"person_pk": person_pk, "membership_type_pk": membership_type_pk, "organization_pk": sakha_pk,
                "create_user_account": True, **extra}

    def test_a_bundled_login_gets_a_temporary_password(self, client, admin_headers, sakha_pk, write_conn, mail_on):
        cur = write_conn.cursor()
        cur.execute("INSERT INTO nss.person (person_id, first_name, last_name, email) VALUES (%s, 'Tt', 'Ss', 'tt.ss@example.test') "
                    "RETURNING person_pk", ("TTSS" + datetime.now().strftime("%H%M%S%f"),))
        person_pk = str(cur.fetchone()[0])
        cur.execute("SELECT md.master_data_pk FROM nss.master_data md JOIN nss.master_category mc "
                    "ON mc.master_category_pk = md.master_category_pk "
                    "WHERE mc.category_code = 'MEMBERSHIP_TYPE' AND md.value_code = 'REGULAR' LIMIT 1")
        mtype = str(cur.fetchone()[0])
        res = client.post("/api/v1/admin/sangha-sevi", headers=admin_headers,
                          json=self._body(person_pk, sakha_pk, mtype, password_delivery="EMAIL"))
        assert res.status_code == 201, res.text
        data = res.json()
        assert data["temporary_password_sent_to"] and data["user_account_pk"]
        assert len(mail_on) == 1 and data["sangha_sevi_id"] in mail_on[0][2]   # the NEW ID is in the email


# ── POST /admin/users/{pk}/reset-password ──────────────────────────────

class TestResetPassword:

    def _account_for(self, client, admin_headers, member):
        created = client.post("/api/v1/admin/users", headers=admin_headers,
                              json={"person_pk": member["person_pk"], "password": "Typed12345"}).json()
        return created["user_account_pk"]

    def test_reset_by_email(self, client, admin_headers, member, write_conn, mail_on):
        ua = self._account_for(client, admin_headers, member)
        res = client.post(f"/api/v1/admin/users/{ua}/reset-password", headers=admin_headers,
                          json={"password_delivery": "EMAIL"})
        assert res.status_code == 200, res.text
        assert "emailed to" in res.json()["message"]
        password = _temp_password_from(mail_on[0])
        _ua, pw_hash, force, _exp = _account(write_conn, member["person_pk"])
        assert verify_password(pw_hash, password) and force is True

    def test_reset_typed_still_works(self, client, admin_headers, member, mail_on):
        ua = self._account_for(client, admin_headers, member)
        res = client.post(f"/api/v1/admin/users/{ua}/reset-password", headers=admin_headers,
                          json={"new_password": "Another12345", "password_delivery": "TYPED"})
        assert res.status_code == 200 and mail_on == []

    def test_reset_by_email_with_no_email_is_422(self, client, admin_headers, member, write_conn, mail_on):
        ua = self._account_for(client, admin_headers, member)
        _set_email(write_conn, member["person_pk"], None)
        res = client.post(f"/api/v1/admin/users/{ua}/reset-password", headers=admin_headers,
                          json={"password_delivery": "EMAIL"})
        assert res.status_code == 422


# ── Signing in with it ─────────────────────────────────────────────────

class TestTheMemberSignsIn:

    def _emailed_login(self, client, admin_headers, member, mail_on):
        client.post("/api/v1/admin/users", headers=admin_headers,
                    json={"person_pk": member["person_pk"], "password_delivery": "EMAIL"})
        return _temp_password_from(mail_on[0])

    def test_the_login_says_the_password_to_replace_is_the_temporary_one(self, client, admin_headers, member, mail_on):
        password = self._emailed_login(client, admin_headers, member, mail_on)
        login = client.post("/api/v1/auth/login", json={"login_id": member["sangha_sevi_id"], "password": password})
        assert login.json()["temporary_password"] is True

    def test_a_typed_reset_is_not_called_temporary(self, client, admin_headers, member, mail_on):
        client.post("/api/v1/admin/users", headers=admin_headers,
                    json={"person_pk": member["person_pk"], "password": "Typed12345", "force_password_change": True})
        login = client.post("/api/v1/auth/login", json={"login_id": member["sangha_sevi_id"], "password": "Typed12345"})
        assert login.json()["force_password_change"] is True and login.json()["temporary_password"] is False

    def test_after_the_change_it_is_no_longer_temporary(self, client, admin_headers, member, write_conn, mail_on):
        from api.services import temp_password_service as TP
        password = self._emailed_login(client, admin_headers, member, mail_on)
        headers = {"Authorization": "Bearer " + client.post(
            "/api/v1/auth/login", json={"login_id": member["sangha_sevi_id"], "password": password}).json()["access_token"]}
        client.post("/api/v1/auth/change-password", headers=headers,
                    json={"current_password": password, "new_password": "MyOwnPass123"})
        ua = _account(write_conn, member["person_pk"])[0]
        assert TP.temporary_password_pending(write_conn.cursor(), ua, True) is False

    def test_replacing_the_temporary_password_sends_a_confirmation(self, client, admin_headers, member, mail_on):
        """Owner 2026-12-28: a "password changed" email after every change - here, the first sign-in."""
        password = self._emailed_login(client, admin_headers, member, mail_on)
        headers = {"Authorization": "Bearer " + client.post(
            "/api/v1/auth/login", json={"login_id": member["sangha_sevi_id"], "password": password}).json()["access_token"]}
        client.post("/api/v1/auth/change-password", headers=headers,
                    json={"current_password": password, "new_password": "MyOwnPass123"})
        assert len(mail_on) == 2 and mail_on[1][1] == "Your NSS ERP password has been changed"
        assert "replaced the temporary password" in mail_on[1][2] and "MyOwnPass123" not in mail_on[1][2]

    def test_a_typed_admin_reset_tells_the_member(self, client, admin_headers, member, mail_on):
        created = client.post("/api/v1/admin/users", headers=admin_headers,
                              json={"person_pk": member["person_pk"], "password": "Typed12345"}).json()
        client.post(f"/api/v1/admin/users/{created['user_account_pk']}/reset-password", headers=admin_headers,
                    json={"new_password": "Another12345", "password_delivery": "TYPED"})
        assert len(mail_on) == 1 and "Sakha administrator reset it" in mail_on[0][2]
        assert "Another12345" not in mail_on[0][2]

    def test_an_emailed_admin_reset_sends_only_the_temporary_password_email(self, client, admin_headers, member, mail_on):
        created = client.post("/api/v1/admin/users", headers=admin_headers,
                              json={"person_pk": member["person_pk"], "password": "Typed12345"}).json()
        client.post(f"/api/v1/admin/users/{created['user_account_pk']}/reset-password", headers=admin_headers,
                    json={"password_delivery": "EMAIL"})
        assert [m[1] for m in mail_on] == ["Your NSS ERP login"]

    def test_a_mistyped_temporary_password_is_403_not_a_sign_out(self, client, admin_headers, member, mail_on):
        """401 would make the page sign the member out; 403 lets it say "incorrect" (owner 2026-12-28)."""
        password = self._emailed_login(client, admin_headers, member, mail_on)
        headers = {"Authorization": "Bearer " + client.post(
            "/api/v1/auth/login", json={"login_id": member["sangha_sevi_id"], "password": password}).json()["access_token"]}
        res = client.post("/api/v1/auth/change-password", headers=headers,
                          json={"current_password": "NotTheTemp99", "new_password": "MyOwnPass123"})
        assert res.status_code == 403

    def test_sign_in_then_nothing_else_until_the_password_is_changed(self, client, admin_headers, member, mail_on):
        password = self._emailed_login(client, admin_headers, member, mail_on)
        login = client.post("/api/v1/auth/login", json={"login_id": member["sangha_sevi_id"], "password": password})
        assert login.status_code == 200, login.text
        assert login.json()["force_password_change"] is True
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

        blocked = client.get("/api/v1/auth/me", headers=headers)
        assert blocked.status_code == 403
        assert blocked.json()["detail"]["code"] == "PASSWORD_CHANGE_REQUIRED"
        assert client.get("/api/v1/admin/users", headers=headers).status_code == 403

        changed = client.post("/api/v1/auth/change-password", headers=headers,
                              json={"current_password": password, "new_password": "MyOwnPass123"})
        assert changed.status_code == 200, changed.text
        assert client.get("/api/v1/auth/me", headers=headers).status_code == 200

    def test_the_temporary_password_stops_working_after_its_days(self, client, admin_headers, member, write_conn, mail_on):
        password = self._emailed_login(client, admin_headers, member, mail_on)
        write_conn.cursor().execute(
            "UPDATE nss.user_account SET password_expires_at = NOW() - INTERVAL '1 minute' WHERE person_pk = %s",
            (member["person_pk"],))
        res = client.post("/api/v1/auth/login", json={"login_id": member["sangha_sevi_id"], "password": password})
        assert res.status_code == 401 and "expired" in res.json()["detail"]

    def test_a_wrong_password_says_nothing_about_expiry(self, client, admin_headers, member, write_conn, mail_on):
        self._emailed_login(client, admin_headers, member, mail_on)
        write_conn.cursor().execute(
            "UPDATE nss.user_account SET password_expires_at = NOW() - INTERVAL '1 minute' WHERE person_pk = %s",
            (member["person_pk"],))
        res = client.post("/api/v1/auth/login", json={"login_id": member["sangha_sevi_id"], "password": "WrongPass123"})
        assert res.status_code == 401 and "expired" not in res.json()["detail"]

    def test_a_password_the_member_chose_is_never_refused_for_its_age(self, client, admin_headers, member, write_conn, mail_on):
        password = self._emailed_login(client, admin_headers, member, mail_on)
        headers = {"Authorization": "Bearer " + client.post(
            "/api/v1/auth/login", json={"login_id": member["sangha_sevi_id"], "password": password}).json()["access_token"]}
        client.post("/api/v1/auth/change-password", headers=headers,
                    json={"current_password": password, "new_password": "MyOwnPass123"})
        write_conn.cursor().execute(
            "UPDATE nss.user_account SET password_expires_at = NOW() - INTERVAL '5 days' WHERE person_pk = %s",
            (member["person_pk"],))
        res = client.post("/api/v1/auth/login", json={"login_id": member["sangha_sevi_id"], "password": "MyOwnPass123"})
        assert res.status_code == 200
