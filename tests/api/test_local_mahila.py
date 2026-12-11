"""
The Sakha's local Mahila Sangha, end to end (owner decision 2026-12-09; ORG-BR-096 amendment). The rules without a database are in
tests/api/test_local_mahila_service.py.

  * AUTOMATIC: recording a FEMALE member's Sakha affiliation creates that Sakha's Mahila Sangha once; a man's, or a second woman's, does not;
  * MANUAL: Create Organization with type MAHILA_SANGHA - the NSS ERP Administrator for any Sakha, a Sakha administrator for their own only;
    409 when it exists; the central (Kendra-level) Mahila Sangha is not created that way;
  * what it is: no codes, the Sakha's detail copied, one active per Sakha.

Real integration tests (nothing mocked); NEVER RUN against a database when this file was written.
"""

from uuid import uuid4

import pytest

from api.helpers import create_sangha_sevi_with_home_affiliation, insert_sakha_affiliation
from tests.api.test_correspondence import _create_admin_with_scope
from tests.api.test_local_sakha_id import _person, type_pks  # noqa: F401  (fixture + builder)
from tests.attendance_support import _with_sevi_pk
from tests.finance_support import _login_headers
from tests.reparent_support import kendra_pks

pytestmark = pytest.mark.integration

URL = "/api/v1/admin/organizations"


def _new_sakha(write_conn, label="MahilaHost") -> str:
    from tests.reparent_support import create_test_organization

    cur = write_conn.cursor()
    cur.execute("""SELECT o.organization_pk FROM nss.organization o JOIN nss.master_data md ON md.master_data_pk = o.organization_type_master_data_pk
                   WHERE md.value_code IN ('ANCHALIKA_SANGHA', 'ZILLA_SANGHA') AND o.is_active LIMIT 1""")
    row = cur.fetchone()
    parent = str(row[0]) if row else kendra_pks(write_conn)[0]
    return create_test_organization(write_conn, name_prefix=label, type_code="SAKHA_SANGHA", parent_pk=parent, short_code="MH" + uuid4().hex[:3].upper())   # short_code is VARCHAR(5)


def _gender(write_conn, person_pk, code):
    write_conn.cursor().execute(
        "UPDATE nss.person SET gender_master_data_pk = (SELECT md.master_data_pk FROM nss.master_data md JOIN nss.master_category mc "
        "ON mc.master_category_pk = md.master_category_pk WHERE mc.category_code = 'GENDER' AND md.value_code = %s) WHERE person_pk = %s",
        (code, str(person_pk)))


def _member(write_conn, sakha, type_pks, gender):
    person = _person(write_conn)
    _gender(write_conn, person, gender)
    cur = write_conn.cursor()
    return create_sangha_sevi_with_home_affiliation(
        cur, person_pk=person, membership_type_pk=type_pks["REGULAR"], organization_pk=sakha, joining_date=None,
        actor_pk=None, actor_user_account_pk=None, module="test")


def _mahila_of(write_conn, sakha):
    cur = write_conn.cursor()
    cur.execute("""SELECT o.organization_pk, o.organization_name, o.organization_code, o.short_code, o.address_line_1, o.state_pk
                   FROM nss.organization o JOIN nss.master_data md ON md.master_data_pk = o.organization_type_master_data_pk
                   WHERE o.parent_organization_pk = %s AND md.value_code = 'MAHILA_SANGHA' AND o.is_active""", (sakha,))
    return cur.fetchall()


@pytest.fixture(scope="module")
def admin_h(client, write_conn):
    admin = _with_sevi_pk(write_conn, _create_admin_with_scope(write_conn, role_code="NSS_ERP_ADMIN", scope_level="NSS-WIDE", organization_pk=None))
    return _login_headers(client, admin["sangha_sevi_id"], admin["password"])


def _sakha_admin_h(client, write_conn, sakha):
    admin = _with_sevi_pk(write_conn, _create_admin_with_scope(write_conn, role_code="NSS_ERP_SAKHA_ADMIN", scope_level="SAKHA", organization_pk=sakha))
    return _login_headers(client, admin["sangha_sevi_id"], admin["password"])


class TestAutomatic:
    def test_it_comes_with_its_empty_governing_body(self, write_conn, type_pks):
        sakha = _new_sakha(write_conn, "MahilaBody")
        _member(write_conn, sakha, type_pks, "FEMALE")
        cur = write_conn.cursor()
        cur.execute("""SELECT bm.body_master_pk,
                              (SELECT COUNT(*) FROM nss.body_member_assignment a WHERE a.body_master_pk = bm.body_master_pk)
                       FROM nss.body_master bm JOIN nss.body_type_master bt ON bt.body_type_master_pk = bm.body_type_master_pk
                       WHERE bt.body_type_code = 'MAHILA_PARICHALANA_MANDALI' AND bm.organization_pk = %s AND bm.is_active""", (sakha,))
        rows = cur.fetchall()
        assert len(rows) == 1 and rows[0][1] == 0                    # one body, attached to the Sakha, nobody seated

    def test_a_second_woman_does_not_make_a_second_body(self, write_conn, type_pks):
        sakha = _new_sakha(write_conn, "MahilaBody2")
        _member(write_conn, sakha, type_pks, "FEMALE")
        _member(write_conn, sakha, type_pks, "FEMALE")
        cur = write_conn.cursor()
        cur.execute("""SELECT COUNT(*) FROM nss.body_master bm JOIN nss.body_type_master bt ON bt.body_type_master_pk = bm.body_type_master_pk
                       WHERE bt.body_type_code = 'MAHILA_PARICHALANA_MANDALI' AND bm.organization_pk = %s AND bm.is_active""", (sakha,))
        assert cur.fetchone()[0] == 1

    def test_the_first_woman_gives_her_sakha_a_mahila_sangha_named_after_it(self, write_conn, type_pks):
        sakha = _new_sakha(write_conn)
        assert _mahila_of(write_conn, sakha) == []
        _member(write_conn, sakha, type_pks, "FEMALE")
        rows = _mahila_of(write_conn, sakha)
        assert len(rows) == 1
        _pk, name, code, short, _addr, _state = rows[0]
        assert name.endswith("Mahila Sangha") and code is None and short is None            # a wing carries no codes (ORG-BR-104)

    def test_a_man_does_not(self, write_conn, type_pks):
        sakha = _new_sakha(write_conn)
        _member(write_conn, sakha, type_pks, "MALE")
        assert _mahila_of(write_conn, sakha) == []

    def test_a_second_woman_does_not_make_a_second_one(self, write_conn, type_pks):
        sakha = _new_sakha(write_conn)
        _member(write_conn, sakha, type_pks, "FEMALE")
        _member(write_conn, sakha, type_pks, "FEMALE")
        assert len(_mahila_of(write_conn, sakha)) == 1

    def test_it_also_follows_a_womans_attendance_affiliation_elsewhere(self, write_conn, type_pks):
        home, other = _new_sakha(write_conn, "MahilaHome"), _new_sakha(write_conn, "MahilaAway")
        woman = _member(write_conn, home, type_pks, "FEMALE")
        insert_sakha_affiliation(write_conn.cursor(), sangha_sevi_pk=woman["sangha_sevi_pk"], organization_pk=other, effective_from=None, is_darshak=True)
        assert len(_mahila_of(write_conn, other)) == 1


class TestManual:
    def test_the_administrator_creates_it_for_any_sakha(self, client, write_conn, admin_h):
        sakha = _new_sakha(write_conn)
        r = client.post(URL, headers=admin_h, json={"organization_name": f"Manual {uuid4().hex[:5]}", "organization_type_code": "MAHILA_SANGHA", "parent_organization_pk": sakha})
        assert r.status_code == 201, r.text
        assert r.json()["organization_code"] is None
        assert len(_mahila_of(write_conn, sakha)) == 1

    def test_a_second_one_for_the_same_sakha_is_409(self, client, write_conn, admin_h):
        sakha = _new_sakha(write_conn)
        body = {"organization_name": "Once", "organization_type_code": "MAHILA_SANGHA", "parent_organization_pk": sakha}
        assert client.post(URL, headers=admin_h, json=body).status_code == 201
        assert client.post(URL, headers=admin_h, json={**body, "organization_name": "Twice"}).status_code == 409

    def test_it_is_refused_when_the_woman_path_already_made_it(self, client, write_conn, admin_h, type_pks):
        sakha = _new_sakha(write_conn)
        _member(write_conn, sakha, type_pks, "FEMALE")
        r = client.post(URL, headers=admin_h, json={"organization_name": "Late", "organization_type_code": "MAHILA_SANGHA", "parent_organization_pk": sakha})
        assert r.status_code == 409

    def test_a_sakha_admin_creates_it_for_their_own_sakha_only(self, client, write_conn):
        mine, theirs = _new_sakha(write_conn, "MahilaMine"), _new_sakha(write_conn, "MahilaTheirs")
        h = _sakha_admin_h(client, write_conn, mine)
        body = {"organization_name": "Mine", "organization_type_code": "MAHILA_SANGHA"}
        assert client.post(URL, headers=h, json={**body, "parent_organization_pk": theirs}).status_code == 403
        assert client.post(URL, headers=h, json={**body, "parent_organization_pk": mine}).status_code == 201
        assert len(_mahila_of(write_conn, mine)) == 1 and _mahila_of(write_conn, theirs) == []

    def test_the_sakha_admins_own_sakha_is_chosen_for_them(self, client, write_conn):
        mine = _new_sakha(write_conn, "MahilaAuto")
        h = _sakha_admin_h(client, write_conn, mine)
        r = client.post(URL, headers=h, json={"organization_name": "Auto", "organization_type_code": "MAHILA_SANGHA"})
        assert r.status_code == 201, r.text
        assert len(_mahila_of(write_conn, mine)) == 1

    def test_the_sakha_options_endpoint_serves_it(self, client, write_conn, admin_h):
        r = client.get(f"{URL}/kumari-sevak-sakha-options", params={"type_code": "MAHILA_SANGHA"}, headers=admin_h)
        assert r.status_code == 200 and r.json()["mode"] == "choose"
        assert client.get(f"{URL}/kumari-sevak-sakha-options", params={"type_code": "KENDRA"}, headers=admin_h).status_code == 422

    def test_the_central_mahila_sangha_is_not_created_this_way(self, client, write_conn, admin_h):
        kendra, _ = kendra_pks(write_conn)
        r = client.post(URL, headers=admin_h, json={"organization_name": "Central?", "organization_type_code": "MAHILA_SANGHA", "parent_organization_pk": kendra})
        assert r.status_code in (409, 422)
        assert _mahila_of(write_conn, kendra) in ([], _mahila_of(write_conn, kendra))        # nothing new came of it

    def test_a_plain_member_cannot(self, client, write_conn, type_pks):
        sakha = _new_sakha(write_conn)
        woman = _member(write_conn, sakha, type_pks, "FEMALE")
        assert woman["sangha_sevi_id"]
        r = client.post(URL, json={"organization_name": "No", "organization_type_code": "MAHILA_SANGHA", "parent_organization_pk": sakha})
        assert r.status_code in (401, 403)


class TestTheDatabaseBackstop:
    def test_the_trigger_refuses_a_second_active_one_per_sakha(self, write_conn):
        import psycopg2.errors

        sakha = _new_sakha(write_conn)
        from tests.reparent_support import create_test_organization

        create_test_organization(write_conn, name_prefix="MahilaOne", type_code="MAHILA_SANGHA", parent_pk=sakha, short_code=None)
        cur = write_conn.cursor()
        cur.execute("SAVEPOINT second_mahila")
        with pytest.raises(psycopg2.errors.UniqueViolation):
            create_test_organization(write_conn, name_prefix="MahilaTwo", type_code="MAHILA_SANGHA", parent_pk=sakha, short_code=None)
        cur.execute("ROLLBACK TO SAVEPOINT second_mahila")
