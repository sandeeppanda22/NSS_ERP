"""
NSS ERP - a member's request to close their login, against the database (owner decision 2026-12-29, point 1: A).
Everything rolls back with the module SAVEPOINT (tests/conftest.py).
"""
import pytest

from tests.api.test_admin import admin_headers, admin_tokens, admin_user  # noqa: F401  (fixtures)
from tests.api.test_correspondence import _create_person_with_login

pytestmark = pytest.mark.integration

B = "/api/v1/account-closure"


@pytest.fixture(scope="module")
def sakha_pk(write_conn):
    cur = write_conn.cursor()
    cur.execute("""SELECT o.organization_pk FROM nss.organization o
                   JOIN nss.master_data md ON md.master_data_pk = o.organization_type_master_data_pk
                   WHERE md.value_code = 'SAKHA_SANGHA' AND o.is_active = TRUE ORDER BY o.created_at LIMIT 1""")
    row = cur.fetchone()
    if row is None:
        pytest.skip("no Sakha in this database")
    return str(row[0])


def _h(client, person):
    r = client.post("/api/v1/auth/login", json={"login_id": person["sangha_sevi_id"], "password": person["password"]})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture()
def member(write_conn, sakha_pk, request):
    return _create_person_with_login(write_conn, "CLOSE" + request.node.name[-6:].upper().replace("_", ""), organization_pk=sakha_pk)


def test_a_member_asks_once_and_can_take_it_back(client, member):
    h = _h(client, member)
    assert client.get(f"{B}/mine", headers=h).json() == {"request": None}
    r = client.post(B, json={"reason": "Moving abroad"}, headers=h)
    assert r.status_code == 201 and r.json()["request"]["request_status"] == "PENDING"
    assert client.post(B, json={}, headers=h).status_code == 409                       # one waiting request
    w = client.post(f"{B}/mine/withdraw", headers=h)
    assert w.status_code == 200 and w.json()["request"]["request_status"] == "WITHDRAWN"
    assert client.post(f"{B}/mine/withdraw", headers=h).status_code == 404


def test_approving_closes_the_login_and_keeps_the_member(client, write_conn, admin_headers, member):
    write_conn.cursor().execute("UPDATE nss.person SET email = %s WHERE person_pk = %s",
                                (f"close.{member['sangha_sevi_id'].lower()}@example.test", member["person_pk"]))
    pk = client.post(B, json={}, headers=_h(client, member)).json()["request"]["account_closure_request_pk"]
    waiting = client.get(B, headers=admin_headers).json()["items"]
    assert pk in {i["account_closure_request_pk"] for i in waiting}
    r = client.post(f"{B}/{pk}/approve", json={}, headers=admin_headers)
    assert r.status_code == 200 and r.json()["request"]["request_status"] == "APPROVED"
    cur = write_conn.cursor()
    cur.execute("SELECT is_active, account_status FROM nss.user_account WHERE person_pk = %s", (member["person_pk"],))
    assert cur.fetchone() == (False, "INACTIVE")
    cur.execute("SELECT p.is_active, ss.is_active FROM nss.person p JOIN nss.sangha_sevi ss ON ss.person_pk = p.person_pk "
                "WHERE p.person_pk = %s", (member["person_pk"],))
    assert cur.fetchone() == (True, True)                                              # nothing erased
    login = client.post("/api/v1/auth/login", json={"login_id": member["sangha_sevi_id"], "password": member["password"]})
    assert login.status_code in (401, 403)
    cur.execute("SELECT subject FROM nss.email_outbox WHERE person_pk = %s AND category = 'PERSONAL'", (member["person_pk"],))
    assert ("Your NSS login has been closed",) in cur.fetchall()                       # the member is told by email


def test_refusing_needs_a_reason(client, admin_headers, member):
    pk = client.post(B, json={}, headers=_h(client, member)).json()["request"]["account_closure_request_pk"]
    assert client.post(f"{B}/{pk}/refuse", json={}, headers=admin_headers).status_code == 422
    r = client.post(f"{B}/{pk}/refuse", json={"remarks": "Please talk to your Sakha first"}, headers=admin_headers)
    assert r.status_code == 200 and r.json()["request"]["request_status"] == "REFUSED"
    mine = client.get(f"{B}/mine", headers=_h(client, member)).json()["request"]
    assert mine["decision_remarks"] == "Please talk to your Sakha first"


def test_an_administrator_cannot_decide_their_own_request(client, admin_headers):
    pk = client.post(B, json={}, headers=admin_headers).json()["request"]["account_closure_request_pk"]
    r = client.post(f"{B}/{pk}/approve", json={}, headers=admin_headers)
    assert r.status_code == 422 and "Another administrator" in r.text
    client.post(f"{B}/mine/withdraw", headers=admin_headers)


def test_a_member_without_the_permission_cannot_decide(client, write_conn, sakha_pk, member):
    pk = client.post(B, json={}, headers=_h(client, member)).json()["request"]["account_closure_request_pk"]
    other = _create_person_with_login(write_conn, "CLOSENOPERM", organization_pk=sakha_pk)
    assert client.get(B, headers=_h(client, other)).status_code == 403
    assert client.post(f"{B}/{pk}/approve", json={}, headers=_h(client, other)).status_code == 403
