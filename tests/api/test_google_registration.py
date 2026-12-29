"""
NSS ERP — Register with Google: integration tests (feature/sso-signin, owner 2026-12-26).

Needs the project database (python3 -m pytest tests/api/test_google_registration.py).
Google is never called: `fetch_registration_profile` is replaced by a fake. Every write is
rolled back by the conftest SAVEPOINT.

Flow under test:
  1. POST /auth/google/registration-profile -> pre-fill fields + a ticket
  2. POST /register with the ticket -> a PENDING registration_google_identity row
  3. approval -> a user_google_link row (LINKED); rejection -> REJECTED (Google account freed)
"""

import pytest

from api.config import settings
from api.services import google_link_service as GL
from api.services import google_sign_in
from api.services.google_sign_in import GoogleProfile, GoogleTokenError
from tests.registration_support import registration_address

pytestmark = [pytest.mark.integration]

CLIENT_ID = "test-client-id.apps.googleusercontent.com"
PASSWORD = "GoogleReg1x"
SUB = "google-registration-subject-0001"


@pytest.fixture
def google_on(monkeypatch):
    monkeypatch.setattr(settings, "GOOGLE_CLIENT_ID", CLIENT_ID)
    profiles = {
        "full-access-token": GoogleProfile(
            subject=SUB, email="greg.member@example.com", email_verified=True,
            first_name="Greg", last_name="Member", date_of_birth=__import__("datetime").date(1990, 4, 15),
            gender_code="MALE",
        ),
        "bare-access-token": GoogleProfile(
            subject=SUB + "-bare", email="bare@example.com", email_verified=True,
            first_name="Bare", last_name=None, date_of_birth=None, gender_code=None,
        ),
    }

    def _fetch(token):
        if token in profiles:
            return profiles[token]
        raise GoogleTokenError("Google sign-in could not be verified.")

    monkeypatch.setattr(google_sign_in, "fetch_registration_profile", _fetch)
    return profiles


@pytest.fixture
def claim_parts(write_conn):
    """A Sakha and a membership type for a NEW (not legacy) member's claim."""
    cur = write_conn.cursor()
    cur.execute("""
        SELECT o.organization_pk
        FROM nss.organization o
        JOIN nss.master_data t ON t.master_data_pk = o.organization_type_master_data_pk
        WHERE nss.fn_is_sakha_like_org_type(t.value_code) AND o.is_active = TRUE
        LIMIT 1
    """)
    org = cur.fetchone()
    cur.execute("""
        SELECT md.master_data_pk
        FROM nss.master_data md
        JOIN nss.master_category mc ON mc.master_category_pk = md.master_category_pk
        WHERE mc.category_code = 'MEMBERSHIP_TYPE' AND md.is_active = TRUE
        ORDER BY md.value_code
        LIMIT 1
    """)
    mtype = cur.fetchone()
    if org is None or mtype is None:
        pytest.skip("No Sakha or membership type seeded.")
    return {"organization_pk": str(org[0]), "membership_type_master_data_pk": str(mtype[0]),
            "address": registration_address(cur)}


def _profile(client, token="full-access-token"):
    return client.post("/api/v1/auth/google/registration-profile", json={"access_token": token})


def _register(client, parts, data, *, email="greg.member@example.com", ticket=None, has_membership=True,
              with_password=True, with_address=True):
    body = {
        "first_name": data.get("first_name") or "Greg",
        "last_name": data.get("last_name") or "Member",
        "date_of_birth": data.get("date_of_birth") or "1990-04-15",
        "gender_master_data_pk": data.get("gender_master_data_pk"),
        "email": email,
        "has_membership": has_membership,
    }
    if with_password:
        body["password"] = PASSWORD
    if with_address:
        body.update(parts["address"])
    if has_membership:
        body.update({
            "membership_type_master_data_pk": parts["membership_type_master_data_pk"],
            "organization_pk": parts["organization_pk"],
            "is_legacy_member": False,
        })
    if ticket is not None:
        body["google_ticket"] = ticket
    return client.post("/api/v1/register", json=body)


def _identity_of(cur, person_pk):
    cur.execute("""
        SELECT rgi.registration_claim_pk, rgi.google_subject, rgi.outcome, rc.user_account_pk
        FROM nss.registration_google_identity rgi
        JOIN nss.registration_claim rc ON rc.registration_claim_pk = rgi.registration_claim_pk
        WHERE rc.person_pk = %s
    """, (str(person_pk),))
    return cur.fetchone()


# ── 1. Pre-fill ────────────────────────────────────────────────────────

class TestPrefill:

    def test_off_without_a_client_id(self, client, monkeypatch):
        monkeypatch.setattr(settings, "GOOGLE_CLIENT_ID", "")
        assert _profile(client).status_code == 404

    def test_config_offers_the_registration_scopes(self, client, google_on):
        cfg = client.get("/api/v1/auth/google/config").json()
        assert "user.birthday.read" in cfg["registration_scopes"]

    def test_everything_google_has_is_returned(self, client, google_on, write_conn):
        res = _profile(client)
        assert res.status_code == 200, res.text
        data = res.json()
        assert data["first_name"] == "Greg"
        assert data["last_name"] == "Member"
        assert data["email"] == "greg.member@example.com"
        assert data["date_of_birth"] == "1990-04-15"
        assert data["gender_master_data_pk"]
        assert data["google_ticket"]
        assert data["missing"] == []

    def test_mobile_and_address_are_never_part_of_the_reply(self, client, google_on):
        """Owner 2026-12-29: not asked of Google; the member types them (optional with Google)."""
        data = _profile(client).json()
        for key in ("mobile_number", "country_phone_code", "address_line_1", "country_pk", "postal_code_value"):
            assert key not in data, key
        assert "user.phonenumbers.read" not in client.get("/api/v1/auth/google/config").json()["registration_scopes"]

    def test_what_google_lacks_is_listed(self, client, google_on):
        data = _profile(client, "bare-access-token").json()
        assert data["date_of_birth"] is None and data["gender_master_data_pk"] is None
        assert set(data["missing"]) == {"last name", "date of birth", "gender"}

    def test_a_bad_token_is_401(self, client, google_on):
        assert _profile(client, "forged-access-token").status_code == 401

    def test_nothing_is_written(self, client, google_on, write_conn):
        cur = write_conn.cursor()
        cur.execute("SELECT COUNT(*) FROM nss.registration_google_identity")
        before = cur.fetchone()[0]
        _profile(client)
        cur.execute("SELECT COUNT(*) FROM nss.registration_google_identity")
        assert cur.fetchone()[0] == before


# ── 2. Register with the ticket ────────────────────────────────────────

class TestRegisterWithGoogle:

    def test_the_google_account_waits_with_the_claim(self, client, google_on, claim_parts, write_conn):
        data = _profile(client).json()
        res = _register(client, claim_parts, data, ticket=data["google_ticket"])
        assert res.status_code == 201, res.text
        assert "sign in with Google" in res.json()["message"]
        row = _identity_of(write_conn.cursor(), res.json()["person_pk"])
        assert row is not None
        assert row[1] == SUB and row[2] == "PENDING"

    def test_no_link_exists_before_approval(self, client, google_on, claim_parts, write_conn):
        data = _profile(client).json()
        _register(client, claim_parts, data, ticket=data["google_ticket"])
        cur = write_conn.cursor()
        assert GL.subject_is_linked(cur, SUB) is False

    def test_a_bad_ticket_writes_nothing(self, client, google_on, claim_parts, write_conn):
        cur = write_conn.cursor()
        cur.execute("SELECT COUNT(*) FROM nss.person")
        before = cur.fetchone()[0]
        res = _register(client, claim_parts, {}, ticket="not-a-ticket")
        assert res.status_code == 422
        cur.execute("SELECT COUNT(*) FROM nss.person")
        assert cur.fetchone()[0] == before

    def test_the_same_google_account_cannot_register_twice_while_waiting(self, client, google_on, claim_parts):
        data = _profile(client).json()
        first = _register(client, claim_parts, data, ticket=data["google_ticket"])
        assert first.status_code == 201, first.text
        again = _profile(client)
        assert again.status_code == 409
        second = _register(client, claim_parts, data, email="other.greg@example.com", ticket=data["google_ticket"])
        assert second.status_code == 409

    def test_without_membership_no_link_is_remembered(self, client, google_on, claim_parts, write_conn):
        data = _profile(client).json()
        res = _register(client, claim_parts, data, ticket=data["google_ticket"], has_membership=False)
        assert res.status_code == 201, res.text
        assert _identity_of(write_conn.cursor(), res.json()["person_pk"]) is None

    def test_registering_without_google_still_works(self, client, google_on, claim_parts, write_conn):
        res = _register(client, claim_parts, {"gender_master_data_pk": _profile(client).json()["gender_master_data_pk"]},
                        email="plain.member@example.com")
        assert res.status_code == 201, res.text
        assert _identity_of(write_conn.cursor(), res.json()["person_pk"]) is None


# ── 2b. With Google: no password page, address optional (owner 2026-12-27) ──

class TestNoPasswordAndOptionalAddress:

    def test_google_registration_needs_neither(self, client, google_on, claim_parts, write_conn):
        data = _profile(client).json()
        res = _register(client, claim_parts, data, ticket=data["google_ticket"],
                        with_password=False, with_address=False)
        assert res.status_code == 201, res.text
        cur = write_conn.cursor()
        cur.execute("SELECT COUNT(*) FROM nss.person_address WHERE person_pk = %s", (res.json()["person_pk"],))
        assert cur.fetchone()[0] == 0                       # no house/street given -> no address row
        claim_pk, _sub, _outcome, account_pk = _identity_of(cur, res.json()["person_pk"])
        assert GL.has_no_password_of_own(cur, account_pk) is True

    def test_setting_a_password_ends_no_password_of_own(self, client, google_on, claim_parts, write_conn):
        from api.helpers import record_password_history
        data = _profile(client).json()
        res = _register(client, claim_parts, data, ticket=data["google_ticket"], with_password=False)
        cur = write_conn.cursor()
        _claim, _sub, _outcome, account_pk = _identity_of(cur, res.json()["person_pk"])
        record_password_history(cur, str(account_pk), "x-hash", "USER_CHANGE")
        assert GL.has_no_password_of_own(cur, account_pk) is False

    def test_without_google_a_password_is_required(self, client, google_on, claim_parts):
        res = _register(client, claim_parts, {"gender_master_data_pk": _profile(client).json()["gender_master_data_pk"]},
                        email="nopass.member@example.com", with_password=False)
        assert res.status_code == 422
        assert "Password is required" in res.text

    def test_without_google_the_address_is_required(self, client, google_on, claim_parts):
        res = _register(client, claim_parts, {"gender_master_data_pk": _profile(client).json()["gender_master_data_pk"]},
                        email="noaddr.member@example.com", with_address=False)
        assert res.status_code == 422
        assert "Address fields required" in res.text

    def test_an_address_typed_while_registering_with_google_is_saved(self, client, google_on, claim_parts, write_conn):
        data = _profile(client).json()
        res = _register(client, claim_parts, data, ticket=data["google_ticket"], with_password=False)
        assert res.status_code == 201, res.text
        cur = write_conn.cursor()
        cur.execute("SELECT COUNT(*) FROM nss.person_address WHERE person_pk = %s", (res.json()["person_pk"],))
        assert cur.fetchone()[0] == 1

    def test_a_member_with_a_password_is_never_no_password_of_own(self, client, google_on, claim_parts, write_conn):
        res = _register(client, claim_parts, {"gender_master_data_pk": _profile(client).json()["gender_master_data_pk"]},
                        email="plain2.member@example.com")
        cur = write_conn.cursor()
        cur.execute("SELECT user_account_pk FROM nss.user_account WHERE person_pk = %s", (res.json()["person_pk"],))
        assert GL.has_no_password_of_own(cur, cur.fetchone()[0]) is False


# ── 3. Approval links, rejection frees ─────────────────────────────────

class TestApprovalAndRejection:

    def _registered(self, client, parts, write_conn):
        data = _profile(client).json()
        res = _register(client, parts, data, ticket=data["google_ticket"])
        assert res.status_code == 201, res.text
        return _identity_of(write_conn.cursor(), res.json()["person_pk"])

    def test_approval_makes_the_link(self, client, google_on, claim_parts, write_conn):
        claim_pk, _sub, _outcome, account_pk = self._registered(client, claim_parts, write_conn)
        cur = write_conn.cursor()
        assert GL.link_on_approval(cur, registration_claim_pk=claim_pk, user_account_pk=account_pk) == "LINKED"
        assert GL.subject_is_linked(cur, SUB)
        cur.execute("SELECT outcome, user_google_link_pk FROM nss.registration_google_identity WHERE registration_claim_pk = %s",
                    (str(claim_pk),))
        outcome, link_pk = cur.fetchone()
        assert outcome == "LINKED" and link_pk is not None

    def test_approval_skips_when_google_was_linked_meanwhile(self, client, google_on, claim_parts, write_conn):
        claim_pk, _sub, _outcome, account_pk = self._registered(client, claim_parts, write_conn)
        cur = write_conn.cursor()
        # Someone else's login took that Google account in the meantime.
        cur.execute("""
            SELECT ua.user_account_pk FROM nss.user_account ua
            WHERE ua.is_active = TRUE AND ua.user_account_pk <> %s
              AND NOT EXISTS (SELECT 1 FROM nss.user_google_link l WHERE l.user_account_pk = ua.user_account_pk AND l.is_active)
            LIMIT 1
        """, (str(account_pk),))
        other = cur.fetchone()
        if other is None:
            pytest.skip("No second account.")
        GL.create_link(cur, user_account_pk=other[0], subject=SUB, email=None)
        assert GL.link_on_approval(cur, registration_claim_pk=claim_pk, user_account_pk=account_pk) == "SKIPPED"

    def test_approval_of_a_claim_without_google_does_nothing(self, write_conn):
        cur = write_conn.cursor()
        import uuid
        assert GL.link_on_approval(cur, registration_claim_pk=uuid.uuid4(), user_account_pk=uuid.uuid4()) is None

    def test_rejection_frees_the_google_account(self, client, google_on, claim_parts, write_conn):
        claim_pk, _sub, _outcome, _account = self._registered(client, claim_parts, write_conn)
        cur = write_conn.cursor()
        GL.close_on_rejection(cur, registration_claim_pk=claim_pk)
        assert GL.subject_is_pending(cur, SUB) is False
        assert _profile(client).status_code == 200

    def test_the_table_refuses_a_linked_row_without_a_link(self, client, google_on, claim_parts, write_conn):
        import psycopg2
        claim_pk, *_ = self._registered(client, claim_parts, write_conn)
        cur = write_conn.cursor()
        cur.execute("SAVEPOINT bad_outcome")
        with pytest.raises(psycopg2.errors.CheckViolation):
            cur.execute("UPDATE nss.registration_google_identity SET outcome = 'LINKED', resolved_at = NOW() "
                        "WHERE registration_claim_pk = %s", (str(claim_pk),))
        cur.execute("ROLLBACK TO SAVEPOINT bad_outcome")
