"""
NSS ERP - agreement to the Terms of Service and the Privacy Policy, against the database (owner 2026-12-29):
the tick box on POST /register and /register/claim, sign-in and /auth/me saying whether to ask, and
POST /auth/accept-policies. Everything rolls back with the module SAVEPOINT (tests/conftest.py).
"""
import pytest

from api.config import settings
from tests.api.test_correspondence import _create_person_with_login
from tests.api.test_registration import TEST_DOB, TEST_PASSWORD, gender_pk, reg_address  # noqa: F401  (fixtures)

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def sakha_pk(write_conn):
    cur = write_conn.cursor()
    cur.execute(
        """SELECT o.organization_pk FROM nss.organization o
           JOIN nss.master_data md ON md.master_data_pk = o.organization_type_master_data_pk
           WHERE md.value_code = 'SAKHA_SANGHA' AND o.is_active = TRUE LIMIT 1"""
    )
    row = cur.fetchone()
    if row is None:
        pytest.skip("no Sakha in this database")
    return str(row[0])


def _rows(write_conn, person_pk):
    cur = write_conn.cursor()
    cur.execute("SELECT policy_version, accepted_via FROM nss.policy_acceptance WHERE person_pk = %s AND is_active",
                (str(person_pk),))
    return cur.fetchall()


def _login(client, person):
    r = client.post("/api/v1/auth/login", json={"login_id": person["sangha_sevi_id"], "password": person["password"]})
    assert r.status_code == 200, r.text
    return r.json()


def _register(client, gender_pk, reg_address, tag, **extra):
    return client.post("/api/v1/register", json={
        "first_name": "PolicyTest", "last_name": tag, "date_of_birth": TEST_DOB,
        "gender_master_data_pk": gender_pk, "email": f"policy.{tag.lower()}@test.example",
        "password": TEST_PASSWORD, **reg_address, "has_membership": False, **extra,
    })


class TestTheRegisterForm:
    def test_a_ticked_box_is_recorded_against_the_person(self, client, write_conn, gender_pk, reg_address):
        r = _register(client, gender_pk, reg_address, "Ticked", accept_policies=True)
        assert r.status_code == 201, r.text
        assert _rows(write_conn, r.json()["person_pk"]) == [(settings.POLICY_VERSION, "REGISTRATION")]

    def test_no_tick_records_nothing(self, client, write_conn, gender_pk, reg_address):
        r = _register(client, gender_pk, reg_address, "Unticked")
        assert r.status_code == 201, r.text
        assert _rows(write_conn, r.json()["person_pk"]) == []


class TestSignIn:
    def test_a_member_who_has_not_accepted_is_asked(self, client, write_conn, sakha_pk):
        person = _create_person_with_login(write_conn, "POLASK", organization_pk=sakha_pk)
        data = _login(client, person)
        assert data["needs_policy_acceptance"] is True
        assert data["policy_version"] == settings.POLICY_VERSION
        me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {data['access_token']}"}).json()
        assert me["needs_policy_acceptance"] is True

    def test_accepting_records_it_once_and_stops_the_question(self, client, write_conn, sakha_pk):
        person = _create_person_with_login(write_conn, "POLACC", organization_pk=sakha_pk)
        h = {"Authorization": f"Bearer {_login(client, person)['access_token']}"}
        for _ in range(2):                                           # idempotent
            r = client.post("/api/v1/auth/accept-policies", headers=h)
            assert r.status_code == 200, r.text
            assert r.json() == {"policy_version": settings.POLICY_VERSION, "accepted": True}
        assert _rows(write_conn, person["person_pk"]) == [(settings.POLICY_VERSION, "SIGN_IN")]
        assert client.get("/api/v1/auth/me", headers=h).json()["needs_policy_acceptance"] is False
        assert _login(client, person)["needs_policy_acceptance"] is False

    def test_a_new_policy_version_asks_again(self, client, write_conn, sakha_pk, monkeypatch):
        person = _create_person_with_login(write_conn, "POLNEW", organization_pk=sakha_pk)
        h = {"Authorization": f"Bearer {_login(client, person)['access_token']}"}
        client.post("/api/v1/auth/accept-policies", headers=h)
        monkeypatch.setattr(settings, "POLICY_VERSION", "01-04-2027")
        assert client.get("/api/v1/auth/me", headers=h).json()["needs_policy_acceptance"] is True
        client.post("/api/v1/auth/accept-policies", headers=h)
        assert sorted(_rows(write_conn, person["person_pk"])) == [("01-04-2027", "SIGN_IN"), ("29-12-2026", "SIGN_IN")]

    def test_a_member_who_must_change_the_password_can_still_accept(self, client, write_conn, sakha_pk):
        person = _create_person_with_login(write_conn, "POLPWD", organization_pk=sakha_pk)
        write_conn.cursor().execute("UPDATE nss.user_account SET force_password_change = TRUE WHERE person_pk = %s",
                                    (person["person_pk"],))
        h = {"Authorization": f"Bearer {_login(client, person)['access_token']}"}
        assert client.post("/api/v1/auth/accept-policies", headers=h).status_code == 200
        assert client.get("/api/v1/auth/me", headers=h).status_code == 403    # everything else still waits for the change

    def test_accepting_needs_a_login(self, anon_client):
        assert anon_client.post("/api/v1/auth/accept-policies").status_code == 401

    def test_the_acceptance_is_audited(self, client, write_conn, sakha_pk):
        person = _create_person_with_login(write_conn, "POLAUD", organization_pk=sakha_pk)
        h = {"Authorization": f"Bearer {_login(client, person)['access_token']}"}
        client.post("/api/v1/auth/accept-policies", headers=h)
        cur = write_conn.cursor()
        cur.execute("SELECT COUNT(*) FROM nss.system_event_log WHERE action = 'ACCEPT_POLICIES' AND record_pk = %s",
                    (person["person_pk"],))
        assert cur.fetchone()[0] == 1
