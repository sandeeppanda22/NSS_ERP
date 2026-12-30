"""
NSS ERP - a parent's / guardian's consent for a minor's registration, against the database (owner 2026-12-29).
Everything rolls back with the module SAVEPOINT (tests/conftest.py).
"""
from datetime import date

import pytest

from api.services import guardian_consent_service as GC
from tests.api.test_admin import admin_headers, admin_tokens, admin_user, gender_pk  # noqa: F401  (fixtures)
from tests.api.test_correspondence import _create_person_with_login
from tests.api.test_registration import TEST_PASSWORD, reg_address, regular_type_pk, sakha_pk  # noqa: F401  (fixtures)

pytestmark = pytest.mark.integration

MINOR_DOB = date(date.today().year - 12, 6, 15).isoformat()
ADULT_DOB = "1990-06-15"


def _register(client, gender_pk, reg_address, sakha_pk, regular_type_pk, tag, *, dob=MINOR_DOB, membership=True, **extra):
    body = {"first_name": "MinorTest", "last_name": tag, "date_of_birth": dob, "gender_master_data_pk": gender_pk,
            "email": f"minor.{tag.lower()}@test.example", "password": TEST_PASSWORD, **reg_address,
            "has_membership": membership, **extra}
    if membership:
        body.update({"membership_type_master_data_pk": regular_type_pk, "organization_pk": sakha_pk, "is_legacy_member": False})
    return client.post("/api/v1/register", json=body)


def _consent(write_conn, person_pk):
    cur = write_conn.cursor()
    cur.execute("SELECT registration_guardian_consent_pk, registration_claim_pk, guardian_person_pk, consent_status "
                "FROM nss.registration_guardian_consent WHERE minor_person_pk = %s", (person_pk,))
    return cur.fetchone()


@pytest.fixture(scope="module")
def guardian(write_conn, sakha_pk):
    return _create_person_with_login(write_conn, "GUARD", organization_pk=sakha_pk)


def _h(client, person):
    r = client.post("/api/v1/auth/login", json={"login_id": person["sangha_sevi_id"], "password": person["password"]})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


class TestRegistering:
    def test_a_minor_claiming_membership_must_name_a_guardian(self, client, gender_pk, reg_address, sakha_pk, regular_type_pk):
        r = _register(client, gender_pk, reg_address, sakha_pk, regular_type_pk, "NoGuard")
        assert r.status_code == 422 and "parent or guardian" in r.text

    def test_an_unknown_guardian_gets_the_one_neutral_answer(self, client, gender_pk, reg_address, sakha_pk, regular_type_pk):
        r = _register(client, gender_pk, reg_address, sakha_pk, regular_type_pk, "BadGuard", guardian_id="SSNOSUCH999")
        assert r.status_code == 422 and r.json()["detail"] == GC.GUARDIAN_NOT_ACCEPTED

    def test_a_named_guardian_gets_a_waiting_consent(self, client, write_conn, gender_pk, reg_address, sakha_pk,
                                                     regular_type_pk, guardian):
        r = _register(client, gender_pk, reg_address, sakha_pk, regular_type_pk, "Named", guardian_id=guardian["sangha_sevi_id"])
        assert r.status_code == 201, r.text
        assert "consent" in r.json()["message"]
        row = _consent(write_conn, r.json()["person_pk"])
        assert row is not None and str(row[2]) == guardian["person_pk"] and row[3] == "PENDING"

    def test_the_guardian_may_be_named_by_person_id(self, client, write_conn, gender_pk, reg_address, sakha_pk,
                                                   regular_type_pk, guardian):
        cur = write_conn.cursor()
        cur.execute("SELECT person_id FROM nss.person WHERE person_pk = %s", (guardian["person_pk"],))
        r = _register(client, gender_pk, reg_address, sakha_pk, regular_type_pk, "ByPid", guardian_id=cur.fetchone()[0])
        assert r.status_code == 201, r.text

    def test_an_adult_is_not_asked(self, client, write_conn, gender_pk, reg_address, sakha_pk, regular_type_pk, guardian):
        r = _register(client, gender_pk, reg_address, sakha_pk, regular_type_pk, "Adult", dob=ADULT_DOB,
                      guardian_id=guardian["sangha_sevi_id"])
        assert r.status_code == 201, r.text
        assert _consent(write_conn, r.json()["person_pk"]) is None

    def test_a_minor_without_membership_gets_no_account_and_no_consent(self, client, write_conn, gender_pk, reg_address,
                                                                      sakha_pk, regular_type_pk):
        r = _register(client, gender_pk, reg_address, sakha_pk, regular_type_pk, "NoMem", membership=False)
        assert r.status_code == 201, r.text
        assert _consent(write_conn, r.json()["person_pk"]) is None


class TestTheGuardiansAnswer:
    @pytest.fixture()
    def waiting(self, client, write_conn, gender_pk, reg_address, sakha_pk, regular_type_pk, guardian, request):
        tag = "W" + request.node.name[-12:].replace("_", "")
        r = _register(client, gender_pk, reg_address, sakha_pk, regular_type_pk, tag, guardian_id=guardian["sangha_sevi_id"])
        assert r.status_code == 201, r.text
        return _consent(write_conn, r.json()["person_pk"])

    def test_the_guardian_sees_it_and_nobody_else_can_answer(self, client, write_conn, sakha_pk, guardian, waiting):
        mine = client.get("/api/v1/guardian-consents/mine", headers=_h(client, guardian)).json()["items"]
        assert str(waiting[0]) in {i["registration_guardian_consent_pk"] for i in mine}
        other = _create_person_with_login(write_conn, "NOTGUARD", organization_pk=sakha_pk)
        assert client.post(f"/api/v1/guardian-consents/{waiting[0]}/give", headers=_h(client, other)).status_code == 404

    def test_the_claim_cannot_be_approved_before_consent(self, client, admin_headers, waiting):
        r = client.post(f"/api/v1/admin/claims/{waiting[1]}/approve", json={}, headers=admin_headers)
        assert r.status_code == 422 and "has not given consent" in r.text
        detail = client.get(f"/api/v1/admin/claims/{waiting[1]}", headers=admin_headers).json()
        assert detail["guardian_consent_status"] == "PENDING" and detail["guardian_id"]

    def test_giving_consent_clears_the_way(self, client, write_conn, guardian, waiting):
        r = client.post(f"/api/v1/guardian-consents/{waiting[0]}/give", headers=_h(client, guardian))
        assert r.status_code == 200 and r.json() == {"consent_status": "GIVEN"}
        assert GC.approval_problem(write_conn.cursor(), waiting[1]) is None
        again = client.post(f"/api/v1/guardian-consents/{waiting[0]}/give", headers=_h(client, guardian))
        assert again.status_code == 404                                    # decided once

    def test_refusing_needs_a_reason_and_blocks_approval(self, client, write_conn, guardian, waiting):
        h = _h(client, guardian)
        assert client.post(f"/api/v1/guardian-consents/{waiting[0]}/refuse", json={}, headers=h).status_code == 422
        r = client.post(f"/api/v1/guardian-consents/{waiting[0]}/refuse", json={"remarks": "Not yet"}, headers=h)
        assert r.status_code == 200 and r.json() == {"consent_status": "REFUSED"}
        assert "refused" in GC.approval_problem(write_conn.cursor(), waiting[1])
