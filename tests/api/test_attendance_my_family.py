"""
GET /api/v1/attendance/my-family — a member reads their own family group's attendance (ATT-045, owner 2026-12-06).

Integration tests (real rows, rolled back with the module savepoint). The rule under test: login only; the relatives
come from the server's own view of the caller's CURRENT family group; only percentage, counts and the date + status
of the latest pujas leave the endpoint (no remarks, no ids of persons); nobody outside the family group is readable,
and the caller cannot name a person.
"""

from uuid import uuid4

import pytest

from tests.attendance_support import (  # noqa: F401  (fixtures)
    BASE,
    PUJA_DATES,
    admin_h,
    admin_user,
    make_puja,
    mark,
    marker_h,
    marker_user,
    new_member,
    other_org_pk,
    register_org_pk,
    register_pujas,
    sakha_pks,
    _login_headers,
)

pytestmark = pytest.mark.integration

SECRET_REMARK = "private note that a relative must never read"


def _family(write_conn, org_pk, *persons, current=True):
    """One family group with *persons* as members (all SELF-typed relationship rows, current or ended)."""
    from api.helpers import get_active_status_pk
    from api.services.family_membership import next_family_id

    cur = write_conn.cursor()
    cur.execute(
        """SELECT md.master_data_pk FROM nss.master_data md
           JOIN nss.master_category mc ON mc.master_category_pk = md.master_category_pk
           WHERE md.value_code = 'SELF' AND mc.category_code = 'RELATIONSHIP_TYPE' AND md.is_active LIMIT 1"""
    )
    row = cur.fetchone()
    if row is None:
        pytest.skip("RELATIONSHIP_TYPE SELF is not seeded.")
    self_pk = row[0]
    family_id = next_family_id(cur)
    cur.execute(
        """INSERT INTO nss.family_group (family_id, family_name, family_status_master_data_pk,
                                         sakha_organization_pk, formed_date)
           VALUES (%s, %s, %s, %s, CURRENT_DATE - 30) RETURNING family_group_pk""",
        (family_id, f"Att Family {uuid4().hex[:6]}", get_active_status_pk(cur), org_pk),
    )
    fg = cur.fetchone()[0]
    for p in persons:
        if current:
            cur.execute(
                """INSERT INTO nss.family_relationship (family_group_pk, person_pk, relationship_type_master_data_pk,
                                                        effective_from, is_current)
                   VALUES (%s, %s, %s, CURRENT_DATE - 30, TRUE)""",
                (fg, p["person_pk"], self_pk),
            )
        else:
            cur.execute(
                """INSERT INTO nss.family_relationship (family_group_pk, person_pk, relationship_type_master_data_pk,
                                                        effective_from, effective_to, is_current)
                   VALUES (%s, %s, %s, CURRENT_DATE - 30, CURRENT_DATE - 1, FALSE)""",
                (fg, p["person_pk"], self_pk),
            )
    return str(fg)


@pytest.fixture(scope="module")
def cast(write_conn, register_org_pk, client, admin_h, marker_h, register_pujas):
    me = new_member(write_conn, register_org_pk, "FamMe")
    kin = new_member(write_conn, register_org_pk, "FamKin")
    former = new_member(write_conn, register_org_pk, "FamFormer")
    stranger = new_member(write_conn, register_org_pk, "FamStranger")
    _family(write_conn, register_org_pk, me, kin)
    _family(write_conn, register_org_pk, me, former, current=False)
    # An unrelated family the caller is not part of.
    _family(write_conn, register_org_pk, stranger, new_member(write_conn, register_org_pk, "FamOther"))

    a, b, c = register_pujas[0], register_pujas[1], register_pujas[2]
    mark(client, marker_h, a["weekly_sangha_puja_pk"],
         (kin["sangha_sevi_pk"], "PRESENT", SECRET_REMARK), (former["sangha_sevi_pk"], "PRESENT"),
         (stranger["sangha_sevi_pk"], "PRESENT"), (me["sangha_sevi_pk"], "PRESENT"))
    mark(client, marker_h, b["weekly_sangha_puja_pk"],
         (kin["sangha_sevi_pk"], "ABSENT"), (former["sangha_sevi_pk"], "ABSENT"),
         (stranger["sangha_sevi_pk"], "ABSENT"), (me["sangha_sevi_pk"], "PRESENT"))
    return {
        "me": me, "kin": kin, "former": former, "stranger": stranger,
        "me_h": _login_headers(client, me["sangha_sevi_id"], me["password"]),
        "stranger_h": _login_headers(client, stranger["sangha_sevi_id"], stranger["password"]),
    }


def test_a_member_sees_the_family_after_themselves(client, cast):
    r = client.get(f"{BASE}/my-family", headers=cast["me_h"])
    assert r.status_code == 200, r.text
    members = r.json()["members"]
    assert [m["sangha_sevi_id"] for m in members] == [cast["kin"]["sangha_sevi_id"]]
    kin = members[0]
    assert (kin["present_count"], kin["absent_count"], kin["excused_count"]) == (1, 1, 0)
    assert kin["attendance_percentage"] == 50.0
    # Newest first, date + status only.
    assert [x["attendance_status_code"] for x in kin["recent"]] == ["ABSENT", "PRESENT"]


def test_the_caller_is_not_listed_and_a_former_relative_is_not_listed(client, cast):
    ids = [m["sangha_sevi_id"] for m in client.get(f"{BASE}/my-family", headers=cast["me_h"]).json()["members"]]
    assert cast["me"]["sangha_sevi_id"] not in ids
    assert cast["former"]["sangha_sevi_id"] not in ids
    assert cast["stranger"]["sangha_sevi_id"] not in ids


def test_remarks_and_internal_ids_never_leave(client, cast):
    r = client.get(f"{BASE}/my-family", headers=cast["me_h"])
    assert SECRET_REMARK not in r.text
    for m in r.json()["members"]:
        assert set(m) == {
            "sangha_sevi_id", "person_name", "total_records", "present_count", "absent_count",
            "excused_count", "attendance_percentage", "recent",
        }
        for item in m["recent"]:
            assert set(item) == {"puja_date", "attendance_status_code", "attendance_status_name"}


def test_a_member_without_a_family_sees_an_empty_list(client, write_conn, register_org_pk):
    alone = new_member(write_conn, register_org_pk, "FamAlone")
    h = _login_headers(client, alone["sangha_sevi_id"], alone["password"])
    r = client.get(f"{BASE}/my-family", headers=h)
    assert r.status_code == 200 and r.json() == {"members": []}


def test_the_caller_cannot_name_a_person(client, cast):
    """A person id in the query string is ignored: the answer is still the caller's own family."""
    r = client.get(f"{BASE}/my-family", params={"sangha_sevi_pk": cast["stranger"]["sangha_sevi_pk"]}, headers=cast["me_h"])
    assert r.status_code == 200
    assert [m["sangha_sevi_id"] for m in r.json()["members"]] == [cast["kin"]["sangha_sevi_id"]]


def test_anonymous_is_refused(client):
    assert client.get(f"{BASE}/my-family").status_code == 401


def test_the_family_right_does_not_open_the_other_attendance_endpoints(client, cast, register_org_pk):
    """Seeing a relative here does not let the member read that relative's full record or any Sakha total."""
    kin_pk = cast["kin"]["sangha_sevi_pk"]
    assert client.get(f"{BASE}/records", params={"sangha_sevi_pk": kin_pk}, headers=cast["me_h"]).status_code == 403
    assert client.get(f"{BASE}/stats/members/{kin_pk}", headers=cast["me_h"]).status_code == 403
    assert client.get(f"{BASE}/stats/organizations/{register_org_pk}", headers=cast["me_h"]).status_code == 403
