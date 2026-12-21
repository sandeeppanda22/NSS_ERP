"""
NSS ERP — Patha Chakra API (owner 20-12-2026; ORG-BR-110..120): application, acceptance, the Parichalak's decision, membership,
the automatic drop-out / inactive steps, reactivation, and Create Organization refusing a Patha Chakra.

Needs a database built with ddl/02_organization/11-15. Every row is created inside the module SAVEPOINT (tests/conftest.py) and rolled
back; each test makes its own members (a member belongs to one Patha Chakra at a time). Ran green on 21-12-2026 against a throwaway
PostgreSQL 18 build of the whole schema (the same scenario also ran as a 46-check end-to-end script); NOT yet run against the project DB.
"""
from uuid import uuid4

import pytest

from tests.api.test_admin import admin_headers, admin_tokens, admin_user  # noqa: F401  (fixtures)
from tests.api.test_correspondence import _create_person_with_login, _seat_office_bearer
from tests.reparent_support import vacate_seat

pytestmark = pytest.mark.integration

B = "/api/v1/patha-chakra"


def _login(client, person) -> dict:
    r = client.post("/api/v1/auth/login", json={"login_id": person["sangha_sevi_id"], "password": person["password"]})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def _patra(write_conn, person, *, valid=True):
    days = (-5, 300) if valid else (-20, -1)
    write_conn.cursor().execute(
        f"""INSERT INTO nss.parichaya_patra (sangha_sevi_pk, document_number, issue_date, valid_from, valid_to, status)
            VALUES (%s, %s, CURRENT_DATE + {days[0]}, CURRENT_DATE + {days[0]}, CURRENT_DATE + {days[1]}, 'ACTIVE')""",
        (person["sangha_sevi_pk"], f"{uuid4().int % 90000 + 10000}/2026/2027"),
    )


@pytest.fixture(scope="module")
def world(client, write_conn):
    cur = write_conn.cursor()
    cur.execute("""SELECT o.organization_pk FROM nss.organization o JOIN nss.master_data md ON md.master_data_pk = o.organization_type_master_data_pk
                   WHERE md.value_code = 'SAKHA_SANGHA' AND o.is_active ORDER BY o.organization_code LIMIT 2""")
    sakhas = [str(r[0]) for r in cur.fetchall()]
    if len(sakhas) < 2:
        pytest.skip("Needs two Sakha Sanghas.")
    cur.execute("SELECT s.country_pk, d.state_pk, d.district_pk FROM nss.district d JOIN nss.state s USING (state_pk) LIMIT 1")
    country, state, district = (str(x) for x in cur.fetchone())
    cur.execute("""SELECT b.body_master_pk FROM nss.body_master b JOIN nss.body_type_master t USING (body_type_master_pk)
                   WHERE t.body_type_code = 'KENDRA_GOVERNING_BODY' AND b.is_active LIMIT 1""")
    row = cur.fetchone()
    if row is None:
        pytest.skip("Needs the Kendra Governing Body.")
    # The Parichalak for these tests (any holder - substantive or acting - is stood down first, inside the SAVEPOINT).
    cur.execute("""UPDATE nss.body_member_assignment a SET is_active = FALSE, effective_to = GREATEST(a.effective_from, CURRENT_DATE - 1),
                   deleted_at = NOW()
                   FROM nss.position_master pm WHERE a.position_master_pk = pm.position_master_pk AND pm.position_code = 'PARICHALAK'
                   AND a.is_active AND a.effective_to IS NULL""")
    cur.execute("""UPDATE nss.acting_position_assignment apa SET is_active = FALSE, deleted_at = NOW(), acting_status = 'ENDED'
                   FROM nss.position_master pm WHERE apa.position_master_pk = pm.position_master_pk AND pm.position_code = 'PARICHALAK'
                   AND apa.is_active""")
    pari = _create_person_with_login(write_conn, "PCpari", organization_pk=sakhas[0])
    _seat_office_bearer(write_conn, body_master_pk=str(row[0]), position_code="PARICHALAK", person_pk=pari["person_pk"],
                        sangha_sevi_pk=pari["sangha_sevi_pk"])
    return {"sakhas": sakhas, "area": {"country_pk": country, "state_pk": state, "district_pk": district},
            "pari_h": _login(client, pari)}


def _member(client, write_conn, world, label, *, sakha=0, valid=True) -> dict:
    """A fresh member with a login (and a valid Parichaya Patra unless valid=False)."""
    person = _create_person_with_login(write_conn, f"PC{label}", organization_pk=world["sakhas"][sakha])
    if valid:
        _patra(write_conn, person)
    return {**person, "h": _login(client, person)}


def _founders(client, write_conn, world):
    return (_member(client, write_conn, world, "a"), _member(client, write_conn, world, "b"),
            _member(client, write_conn, world, "c", sakha=1))


def _apply(client, world, starter, others, name=None):
    body = {"proposed_name": name or f"PC {uuid4().hex[:8]}", **world["area"],
            "member_sangha_sevi_pks": [o["sangha_sevi_pk"] for o in others]}
    return client.post(f"{B}/applications", json=body, headers=starter["h"])


def _accept_and_send(client, pk, starter, others):
    for o in others:
        assert client.post(f"{B}/applications/{pk}/answer", json={"accept": True}, headers=o["h"]).status_code == 200
    r = client.post(f"{B}/applications/{pk}/send", headers=starter["h"])
    assert r.json()["application_status"] == "SENT", r.text


def _approved(client, write_conn, world):
    a, b, c = _founders(client, write_conn, world)
    pk = _apply(client, world, a, [b, c]).json()["patha_chakra_application_pk"]
    _accept_and_send(client, pk, a, [b, c])
    r = client.post(f"{B}/applications/{pk}/decide", json={"approve": True}, headers=world["pari_h"])
    assert r.status_code == 200, r.text
    return (a, b, c), r.json()["organization_pk"]


class TestApplying:
    def test_a_member_without_a_valid_parichaya_patra_cannot_be_named(self, client, write_conn, world):
        a, b = _member(client, write_conn, world, "a"), _member(client, write_conn, world, "b")
        dev = _member(client, write_conn, world, "dev", valid=False)
        r = _apply(client, world, a, [b, dev])
        assert r.status_code == 422 and "Parichaya" in r.text

    def test_three_members_are_needed(self, client, write_conn, world):
        a, b = _member(client, write_conn, world, "a"), _member(client, write_conn, world, "b")
        r = _apply(client, world, a, [b])
        assert r.status_code == 422 and "at least 3" in r.text

    def test_sent_only_with_three_accepted_and_only_by_the_starter(self, client, write_conn, world):
        a, b, c = _founders(client, write_conn, world)
        outsider = _member(client, write_conn, world, "x")
        r = _apply(client, world, a, [b, c])
        pk = r.json()["patha_chakra_application_pk"]
        assert r.json()["accepted_count"] == 1 and r.json()["application_id"].startswith("PCA")
        assert client.post(f"{B}/applications/{pk}/send", headers=a["h"]).status_code == 422
        assert client.get(f"{B}/applications/{pk}", headers=outsider["h"]).status_code == 404
        for o in (b, c):
            client.post(f"{B}/applications/{pk}/answer", json={"accept": True}, headers=o["h"])
        assert client.post(f"{B}/applications/{pk}/send", headers=b["h"]).status_code == 403
        assert client.post(f"{B}/applications/{pk}/send", headers=a["h"]).json()["application_status"] == "SENT"


class TestTheParichalakDecides:
    def test_reject_change_send_again_approve_with_history(self, client, write_conn, world):
        a, b, c = _founders(client, write_conn, world)
        pk = _apply(client, world, a, [b, c]).json()["patha_chakra_application_pk"]
        _accept_and_send(client, pk, a, [b, c])
        assert client.post(f"{B}/applications/{pk}/decide", json={"approve": False}, headers=world["pari_h"]).status_code == 422
        assert client.post(f"{B}/applications/{pk}/decide", json={"approve": True}, headers=a["h"]).status_code == 403
        r = client.post(f"{B}/applications/{pk}/decide", json={"approve": False, "remarks": "Name the locality"}, headers=world["pari_h"])
        assert r.json()["application_status"] == "REJECTED"
        r = client.patch(f"{B}/applications/{pk}", json={"proposed_name": f"PC changed {uuid4().hex[:6]}"}, headers=a["h"])
        assert r.json()["round_no"] == 2 and r.json()["accepted_count"] == 3
        assert client.post(f"{B}/applications/{pk}/send", headers=a["h"]).json()["application_status"] == "SENT"
        r = client.post(f"{B}/applications/{pk}/decide", json={"approve": True}, headers=world["pari_h"])
        assert r.json()["application_status"] == "APPROVED"
        steps = [s["event_code"] for s in client.get(f"{B}/applications/{pk}", headers=a["h"]).json()["history"]]
        assert steps.index("SENT") < steps.index("REJECTED") < steps.index("CHANGED") < steps.index("SENT_AGAIN") < steps.index("APPROVED")
        org = r.json()["organization_pk"]
        cur = write_conn.cursor()
        cur.execute("""SELECT o.organization_code, (SELECT count(*) FROM nss.body_master b JOIN nss.body_type_master t USING (body_type_master_pk)
                       WHERE t.body_type_code = 'PATHA_CHAKRA_GOVERNING_BODY' AND b.organization_pk = o.organization_pk)
                       FROM nss.organization o WHERE o.organization_pk = %s""", (org,))
        code, bodies = cur.fetchone()
        assert code.startswith("PC") and bodies == 1
        cur.execute("SELECT organization_pk FROM nss.sangha_sevi WHERE sangha_sevi_pk = %s", (c["sangha_sevi_pk"],))
        assert str(cur.fetchone()[0]) == world["sakhas"][1]                                           # ORG-BR-110: home Sakha unchanged


class TestMembers:
    def test_add_accept_remove_lapse_inactive_reactivate_leave(self, client, write_conn, world):
        (a, b, c), pc = _approved(client, write_conn, world)
        esha, farah = _member(client, write_conn, world, "e"), _member(client, write_conn, world, "f")
        dev = _member(client, write_conn, world, "dev", valid=False)
        cur = write_conn.cursor()
        cur.execute("""SELECT b.body_master_pk FROM nss.body_master b JOIN nss.body_type_master t USING (body_type_master_pk)
                       WHERE t.body_type_code = 'PATHA_CHAKRA_GOVERNING_BODY' AND b.organization_pk = %s""", (pc,))
        gb = str(cur.fetchone()[0])
        assert client.post(f"{B}/{pc}/members", json={"sangha_sevi_pk": esha["sangha_sevi_pk"]}, headers=b["h"]).status_code == 403
        vacate_seat(write_conn, gb, "PRESIDENT")
        _seat_office_bearer(write_conn, body_master_pk=gb, position_code="PRESIDENT", person_pk=a["person_pk"], sangha_sevi_pk=a["sangha_sevi_pk"])
        r = client.post(f"{B}/{pc}/members", json={"sangha_sevi_pk": esha["sangha_sevi_pk"]}, headers=a["h"])
        assert r.status_code == 201
        em = next(m["patha_chakra_member_pk"] for m in r.json()["members"] if m["sangha_sevi_pk"] == esha["sangha_sevi_pk"])
        assert client.post(f"{B}/{pc}/members", json={"sangha_sevi_pk": dev["sangha_sevi_pk"]}, headers=a["h"]).status_code == 422
        assert client.post(f"{B}/members/{em}/answer", json={"accept": True}, headers=esha["h"]).json()["active_member_count"] == 4
        assert client.post(f"{B}/members/{em}/remove", json={}, headers=a["h"]).status_code == 422
        assert client.post(f"{B}/members/{em}/remove", json={"remarks": "Moved"}, headers=b["h"]).status_code == 403
        assert client.post(f"{B}/members/{em}/remove", json={"remarks": "Moved"}, headers=a["h"]).json()["active_member_count"] == 3
        # ORG-BR-117 / 118: a lapsed Parichaya Patra drops out by itself; under three -> INACTIVE
        cur.execute("UPDATE nss.parichaya_patra SET valid_from = CURRENT_DATE - 10, valid_to = CURRENT_DATE - 1 WHERE sangha_sevi_pk = %s",
                    (b["sangha_sevi_pk"],))
        j = client.get(f"{B}/{pc}", headers=a["h"]).json()
        assert j["status_code"] == "INACTIVE" and j["active_member_count"] == 2
        assert {"DROPPED_PARICHAYA_PATRA_NOT_VALID", "BECAME_INACTIVE"} <= {s["event_code"] for s in j["history"]}
        assert client.post(f"{B}/{pc}/reactivation", json={}, headers=a["h"]).status_code == 422
        r = client.post(f"{B}/{pc}/members", json={"sangha_sevi_pk": farah["sangha_sevi_pk"]}, headers=a["h"])
        fm = next(m["patha_chakra_member_pk"] for m in r.json()["members"] if m["sangha_sevi_pk"] == farah["sangha_sevi_pk"])
        client.post(f"{B}/members/{fm}/answer", json={"accept": True}, headers=farah["h"])
        assert client.get(f"{B}/{pc}", headers=a["h"]).json()["status_code"] == "INACTIVE"            # only the Parichalak reactivates
        r = client.post(f"{B}/{pc}/reactivation", json={"remarks": "Three again"}, headers=a["h"])
        assert r.status_code == 201 and r.json()["application_status"] == "SENT"
        assert client.post(f"{B}/applications/{r.json()['patha_chakra_application_pk']}/decide", json={"approve": True},
                           headers=world["pari_h"]).status_code == 200
        assert client.get(f"{B}/{pc}", headers=a["h"]).json()["status_code"] == "ACTIVE"
        cm = next(m["patha_chakra_member_pk"] for m in client.get(f"{B}/{pc}", headers=c["h"]).json()["members"]
                  if m["sangha_sevi_pk"] == c["sangha_sevi_pk"] and m["member_status"] == "ACTIVE")
        assert client.post(f"{B}/members/{cm}/leave", json={}, headers=c["h"]).json()["status_code"] == "INACTIVE"

    def test_one_patha_chakra_at_a_time(self, client, write_conn, world):
        (a, b, c), _ = _approved(client, write_conn, world)
        d = _member(client, write_conn, world, "d")
        r = _apply(client, world, d, [a, _member(client, write_conn, world, "g")])
        assert r.status_code == 422 and "already belongs" in r.text

    def test_a_patha_chakra_event_asks_its_members(self, client, write_conn, world):
        from api.services import event_service as ES
        _, pc = _approved(client, write_conn, world)
        cur = write_conn.cursor()
        cur.execute(f"SELECT count(*) FROM ({ES.patha_chakra_members_sql()}) x", {"org": pc})
        assert cur.fetchone()[0] == 3


def test_create_organization_refuses_a_patha_chakra(client, admin_headers, world):
    r = client.post("/api/v1/admin/organizations", headers=admin_headers,
                    json={"organization_name": "Direct PC", "organization_type_code": "PATHA_CHAKRA", **world["area"]})
    assert r.status_code == 422 and "Apply for a Patha Chakra" in r.text
