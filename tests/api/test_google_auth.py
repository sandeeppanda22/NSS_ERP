"""
NSS ERP — Google sign-in API tests (feature/sso-signin, option A: login only).

Integration tests against the local PostgreSQL. The Google token check is replaced by a
test double (tests never call Google): `verify_credential` is monkeypatched to read a
dict of fake credentials. Everything else is real: the router, the link table, the
password check, lockout, membership bar, audit, sessions and tokens.

The conftest SAVEPOINT rolls every write back at teardown.
"""

import pytest
from fastapi.testclient import TestClient  # noqa: F401 (documentation of the client type)

from api.config import settings
from api.services import google_sign_in
from api.services.google_sign_in import GoogleIdentity, GoogleTokenError


pytestmark = [pytest.mark.integration]

CLIENT_ID = "test-client-id.apps.googleusercontent.com"
PASSWORD = "GoogleTest1"
SUB_ONE = "google-subject-test-0001"
SUB_TWO = "google-subject-test-0002"


@pytest.fixture
def google_on(monkeypatch):
    """Turn Google sign-in on for the test and replace the token check with a fake."""
    monkeypatch.setattr(settings, "GOOGLE_CLIENT_ID", CLIENT_ID)
    fake = {
        "good-one-fake-credential-0001": GoogleIdentity(subject=SUB_ONE, email="member.one@example.com", email_verified=True),
        "good-two-fake-credential-0002": GoogleIdentity(subject=SUB_TWO, email="member.two@example.com", email_verified=True),
    }

    def _verify(credential):
        if credential in fake:
            return fake[credential]
        raise GoogleTokenError("Google sign-in could not be verified.")

    monkeypatch.setattr(google_sign_in, "verify_credential", _verify)
    # The Personal tab links with an ACCESS token from Google's popup: the same fake answers.
    monkeypatch.setattr(google_sign_in, "verify_access_token", _verify)
    return fake


@pytest.fixture
def ga_user(write_conn):
    """A login with a known password and an active Sangha Sevi, created inside the test savepoint."""
    from api.services.auth_service import hash_password

    cur = write_conn.cursor()
    cur.execute("""
        SELECT p.person_pk, ss.sangha_sevi_id
        FROM nss.person p
        JOIN nss.sangha_sevi ss ON ss.person_pk = p.person_pk AND ss.is_active = TRUE
        LEFT JOIN nss.user_account ua ON ua.person_pk = p.person_pk AND ua.is_active = TRUE
        WHERE p.is_active = TRUE
          AND ua.user_account_pk IS NULL
        LIMIT 1
    """)
    row = cur.fetchone()
    if row is None:
        pytest.skip("No available person for Google sign-in tests.")
    person_pk, sangha_sevi_id = row

    cur.execute(
        """
        INSERT INTO nss.user_account (person_pk, password_hash, account_status)
        VALUES (%s, %s, 'ACTIVE')
        RETURNING user_account_pk
        """,
        (str(person_pk), hash_password(PASSWORD)),
    )
    user_account_pk = cur.fetchone()[0]
    return {"person_pk": person_pk, "user_account_pk": user_account_pk, "sangha_sevi_id": sangha_sevi_id}


def _password_login(anon_client, sevi_id):
    res = anon_client.post("/api/v1/auth/login", json={"login_id": sevi_id, "password": PASSWORD})
    assert res.status_code == 200, res.text
    return res.json()["access_token"]


def _bearer(token):
    return {"Authorization": f"Bearer {token}"}


# ── Off by default ──────────────────────────────────────────────────────

class TestOffWhenNotConfigured:

    def test_config_says_disabled(self, anon_client, monkeypatch):
        monkeypatch.setattr(settings, "GOOGLE_CLIENT_ID", "")
        res = anon_client.get("/api/v1/auth/google/config")
        assert res.status_code == 200
        assert res.json() == {"enabled": False, "client_id": None}

    def test_google_login_is_404_when_not_configured(self, anon_client, monkeypatch):
        monkeypatch.setattr(settings, "GOOGLE_CLIENT_ID", "")
        res = anon_client.post("/api/v1/auth/google/login", json={"credential": "x" * 40})
        assert res.status_code == 404


# ── Sign in with a linked Google account ────────────────────────────────

class TestSignInWithGoogle:

    def test_config_says_enabled(self, anon_client, google_on):
        res = anon_client.get("/api/v1/auth/google/config")
        assert res.json() == {"enabled": True, "client_id": CLIENT_ID}

    def test_unlinked_google_account_is_refused(self, anon_client, google_on, ga_user):
        res = anon_client.post("/api/v1/auth/google/login", json={"credential": "good-one-fake-credential-0001"})
        assert res.status_code == 401
        assert "not linked" in res.json()["detail"]

    def test_bad_token_is_refused(self, anon_client, google_on):
        res = anon_client.post("/api/v1/auth/google/login", json={"credential": "forged-token-value-xx"})
        assert res.status_code == 401
        assert res.json()["detail"] == "Google sign-in could not be verified. Please try again."

    def test_link_then_sign_in_then_unlink(self, anon_client, google_on, ga_user):
        token = _password_login(anon_client, ga_user["sangha_sevi_id"])

        linked = anon_client.post(
            "/api/v1/auth/google/link",
            json={"credential": "good-one-fake-credential-0001", "password": PASSWORD},
            headers=_bearer(token),
        )
        assert linked.status_code == 201, linked.text
        assert linked.json()["google_email"] == "member.one@example.com"

        status = anon_client.get("/api/v1/auth/google/link", headers=_bearer(token)).json()
        assert status["linked"] is True
        assert status["google_email"] == "member.one@example.com"

        signed_in = anon_client.post("/api/v1/auth/google/login", json={"credential": "good-one-fake-credential-0001"})
        assert signed_in.status_code == 200, signed_in.text
        assert signed_in.json()["access_token"]
        assert signed_in.json()["refresh_token"]

        unlinked = anon_client.delete("/api/v1/auth/google/link", headers=_bearer(token))
        assert unlinked.status_code == 200
        assert unlinked.json()["linked"] is False

        again = anon_client.post("/api/v1/auth/google/login", json={"credential": "good-one-fake-credential-0001"})
        assert again.status_code == 401

    def test_password_still_works_after_linking(self, anon_client, google_on, ga_user):
        token = _password_login(anon_client, ga_user["sangha_sevi_id"])
        anon_client.post(
            "/api/v1/auth/google/link",
            json={"credential": "good-one-fake-credential-0001", "password": PASSWORD},
            headers=_bearer(token),
        )
        assert _password_login(anon_client, ga_user["sangha_sevi_id"])


# ── Linking rules ───────────────────────────────────────────────────────

class TestLinking:

    def test_wrong_password_is_403_not_401(self, anon_client, google_on, ga_user):
        """403 on purpose: a 401 on an authenticated call would look like an expired session."""
        token = _password_login(anon_client, ga_user["sangha_sevi_id"])
        res = anon_client.post(
            "/api/v1/auth/google/link",
            json={"credential": "good-one-fake-credential-0001", "password": "not-the-password"},
            headers=_bearer(token),
        )
        assert res.status_code == 403
        assert res.json()["detail"] == "Your password is not correct."

    def test_second_link_on_same_login_is_409(self, anon_client, google_on, ga_user):
        token = _password_login(anon_client, ga_user["sangha_sevi_id"])
        first = anon_client.post(
            "/api/v1/auth/google/link", json={"credential": "good-one-fake-credential-0001", "password": PASSWORD},
            headers=_bearer(token),
        )
        assert first.status_code == 201
        second = anon_client.post(
            "/api/v1/auth/google/link", json={"credential": "good-two-fake-credential-0002", "password": PASSWORD},
            headers=_bearer(token),
        )
        assert second.status_code == 409
        assert "Unlink it first" in second.json()["detail"]

    def test_google_account_cannot_be_linked_to_two_logins(self, anon_client, google_on, ga_user, write_conn):
        token = _password_login(anon_client, ga_user["sangha_sevi_id"])
        first = anon_client.post(
            "/api/v1/auth/google/link", json={"credential": "good-one-fake-credential-0001", "password": PASSWORD},
            headers=_bearer(token),
        )
        assert first.status_code == 201

        # A second login (another person) tries the same Google account.
        cur = write_conn.cursor()
        cur.execute("""
            SELECT p.person_pk, ss.sangha_sevi_id
            FROM nss.person p
            JOIN nss.sangha_sevi ss ON ss.person_pk = p.person_pk AND ss.is_active = TRUE
            LEFT JOIN nss.user_account ua ON ua.person_pk = p.person_pk AND ua.is_active = TRUE
            WHERE p.is_active = TRUE AND ua.user_account_pk IS NULL
              AND p.person_pk <> %s
            LIMIT 1
        """, (str(ga_user["person_pk"]),))
        other = cur.fetchone()
        if other is None:
            pytest.skip("No second person available.")
        from api.services.auth_service import hash_password
        cur.execute(
            "INSERT INTO nss.user_account (person_pk, password_hash, account_status) VALUES (%s, %s, 'ACTIVE')",
            (str(other[0]), hash_password(PASSWORD)),
        )
        other_token = _password_login(anon_client, other[1])

        clash = anon_client.post(
            "/api/v1/auth/google/link", json={"credential": "good-one-fake-credential-0001", "password": PASSWORD},
            headers=_bearer(other_token),
        )
        assert clash.status_code == 409
        assert "another NSS ERP login" in clash.json()["detail"]

    def test_link_needs_a_login(self, anon_client, google_on):
        res = anon_client.post(
            "/api/v1/auth/google/link", json={"credential": "good-one-fake-credential-0001", "password": PASSWORD},
        )
        assert res.status_code == 401

    def test_unlink_when_nothing_linked_is_404(self, anon_client, google_on, ga_user):
        token = _password_login(anon_client, ga_user["sangha_sevi_id"])
        res = anon_client.delete("/api/v1/auth/google/link", headers=_bearer(token))
        assert res.status_code == 404

    def test_link_with_an_access_token_from_the_popup(self, anon_client, google_on, ga_user):
        token = _password_login(anon_client, ga_user["sangha_sevi_id"])
        res = anon_client.post(
            "/api/v1/auth/google/link",
            json={"access_token": "good-one-fake-credential-0001", "password": PASSWORD},
            headers=_bearer(token),
        )
        assert res.status_code == 201, res.text

    def test_a_bad_google_token_on_link_is_422_not_401(self, anon_client, google_on, ga_user):
        """A 401 on a logged-in call would read as 'session expired' to the page."""
        token = _password_login(anon_client, ga_user["sangha_sevi_id"])
        res = anon_client.post(
            "/api/v1/auth/google/link",
            json={"access_token": "forged-access-token-xx", "password": PASSWORD},
            headers=_bearer(token),
        )
        assert res.status_code == 422

    def test_link_needs_exactly_one_kind_of_token(self, anon_client, google_on, ga_user):
        token = _password_login(anon_client, ga_user["sangha_sevi_id"])
        res = anon_client.post("/api/v1/auth/google/link", json={"password": PASSWORD}, headers=_bearer(token))
        assert res.status_code == 422
