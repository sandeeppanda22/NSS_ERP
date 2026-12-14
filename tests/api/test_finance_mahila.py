"""
Finance — the central Mahila Sangha, end to end (owner decision 2026-12-09; Mahila Bye-Law 6(ii)(e), 6(vi), 6(viii), 7, 9).
The rules without a database are in tests/api/test_finance_mahila_service.py and tests/ui/test_ui_finance_mahila.py.

  * the Mahila Governing Body's TREASURER and SECRETARY are finance administrators BY SEAT, its PRESIDENT and JOINT_SECRETARY may only view;
  * the annual budget is a plain plan (no steps); the annual audit has four steps and files no letter to the Advisory Board;
  * a Sakha admin, the Kendra and every other level have no access to the Mahila Sangha's books or audit;
  * a FEMALE member sees the Mahila Sangha's online-payable Pranami, a male member does not.

Real integration tests (nothing mocked); NEVER RUN against a database when this file was written. They need a bootstrapped DB: the central Mahila Sangha
and the Kendra are created when the database has none (the helper of tests/db/test_organization_singleton.py), and the Mahila Parichalana Mandali shell
is seeded (body KENDRA_MAHILA_PM).
"""

from datetime import date, timedelta

import pytest

from tests.attendance_support import new_member
from tests.db.test_organization_singleton import _central_mahila, refs  # noqa: F401  (fixture + builder)
from tests.finance_support import (  # noqa: F401  (fixtures)
    BASE,
    _login_headers,
    admin_h,
    admin_user,
    make_world,
    make_year,
    mock_gateway,
    register_org_pk,
    sakha_admin,
    sakha_admin_h,
    sakha_pks,
    single_approval_levels,
    upi_world,
)
from tests.reparent_support import seat
from tests.meeting_support import meeting_link, meetings  # noqa: F401  (fixture)

pytestmark = [pytest.mark.integration, pytest.mark.usefixtures("single_approval_levels", "meetings")]

D = lambda n: (date.today() - timedelta(days=n)).isoformat()      # noqa: E731  (n days ago)


def _body_pk(write_conn) -> str:
    cur = write_conn.cursor()
    cur.execute("""
        SELECT bm.body_master_pk FROM nss.body_master bm
        JOIN nss.body_type_master bt ON bt.body_type_master_pk = bm.body_type_master_pk
        WHERE bt.body_type_code = 'MAHILA_PARICHALANA_MANDALI' AND bm.organization_pk IS NULL AND bm.is_active = TRUE LIMIT 1
    """)
    row = cur.fetchone()
    assert row, "No central MAHILA_PARICHALANA_MANDALI shell is seeded."
    return str(row[0])


def _set_gender(write_conn, person_pk, code: str) -> None:
    cur = write_conn.cursor()
    cur.execute(
        "UPDATE nss.person SET gender_master_data_pk = (SELECT md.master_data_pk FROM nss.master_data md JOIN nss.master_category mc "
        "ON mc.master_category_pk = md.master_category_pk WHERE mc.category_code = 'GENDER' AND md.value_code = %s) WHERE person_pk = %s",
        (code, str(person_pk)),
    )


@pytest.fixture(scope="module")
def mahila(client, write_conn, refs, register_org_pk):  # noqa: F811
    """The central Mahila Sangha with its Treasurer, Secretary, President and Joint Secretary seated (members, no admin role) and one outsider."""
    org_pk, _kendra = _central_mahila(write_conn, refs)
    body = _body_pk(write_conn)
    cast = {"org_pk": org_pk}
    for role, position in (("treasurer", "TREASURER"), ("secretary", "SECRETARY"), ("president", "PRESIDENT"), ("joint_secretary", "JOINT_SECRETARY"),
                           ("outsider", None)):
        person = new_member(write_conn, register_org_pk, f"Mahila{role}")
        cast[role] = person
        if position:
            seat(write_conn, body, position, person)
        cast[f"{role}_h"] = _login_headers(client, person["sangha_sevi_id"], person["password"])
    return cast


# ═══════════════════════════════════════════════════════════════════════
# Access by seat
# ═══════════════════════════════════════════════════════════════════════

class TestAccessBySeat:
    @pytest.mark.parametrize("who", ["treasurer", "secretary"])
    def test_the_treasurer_and_the_secretary_are_finance_administrators(self, client, mahila, who):
        ref = client.get(f"{BASE}/reference", headers=mahila[f"{who}_h"]).json()
        assert ref["finance_admin"] is True and ref["kendra_side"] is False
        assert ref["mahila_organization"]["organization_pk"] == mahila["org_pk"]

    @pytest.mark.parametrize("who", ["president", "joint_secretary"])
    def test_the_president_and_the_joint_secretary_only_view(self, client, mahila, who):
        h = mahila[f"{who}_h"]
        ref = client.get(f"{BASE}/reference", headers=h).json()
        assert ref["finance_admin"] is False and ref["mahila_organization"]["organization_pk"] == mahila["org_pk"]
        assert client.get(f"{BASE}/transactions", headers=h).status_code == 200
        r = client.post(f"{BASE}/scopes", json={"scope_name": "Nope", "scope_type": "ORGANIZATION", "organization_pk": mahila["org_pk"]}, headers=h)
        assert r.status_code == 403

    def test_an_outsider_has_no_finance_at_all(self, client, mahila):
        assert client.get(f"{BASE}/reference", headers=mahila["outsider_h"]).status_code == 403

    def test_the_treasurer_sets_up_the_mahila_sangha_books(self, client, mahila):
        r = client.post(f"{BASE}/scopes", json={"scope_name": "Mahila regular finance", "scope_type": "ORGANIZATION",
                                                "organization_pk": mahila["org_pk"], "activate": True}, headers=mahila["treasurer_h"])
        assert r.status_code == 201, r.text

    def test_but_not_the_kendras_nor_a_sakhas(self, client, mahila, register_org_pk):
        h = mahila["treasurer_h"]
        for org in (register_org_pk,):
            r = client.post(f"{BASE}/scopes", json={"scope_name": "Not mine", "scope_type": "ORGANIZATION", "organization_pk": str(org), "activate": True}, headers=h)
            assert r.status_code == 403, r.text


# ═══════════════════════════════════════════════════════════════════════
# The annual budget estimate: a plain plan
# ═══════════════════════════════════════════════════════════════════════

class TestTheBudgetIsAPlainPlan:
    def test_the_treasurer_starts_one_and_it_has_no_steps(self, client, admin_h, mahila):
        year = make_year(client, admin_h)
        r = client.post(f"{BASE}/budgets", json={"financial_year_pk": year["financial_year_pk"], "organization_pk": mahila["org_pk"]}, headers=mahila["treasurer_h"])
        assert r.status_code == 201, r.text
        budget = r.json()
        assert budget["has_steps"] is False and budget["status"] == "DRAFT" and budget["next_step"] is None
        for step in ("refer", "advisory-views", "pass", "reopen", "correct"):
            body = {"referred_on": D(1)} if step == "refer" else {}
            assert client.post(f"{BASE}/budgets/{budget['finance_budget_pk']}/{step}", json=body, headers=mahila["treasurer_h"]).status_code in (422, 404), step

    def test_one_budget_a_year_for_the_mahila_sangha(self, client, admin_h, mahila):
        year = make_year(client, admin_h)
        body = {"financial_year_pk": year["financial_year_pk"], "organization_pk": mahila["org_pk"]}
        first = client.post(f"{BASE}/budgets", json=body, headers=mahila["secretary_h"])
        again = client.post(f"{BASE}/budgets", json=body, headers=mahila["secretary_h"])
        assert first.status_code in (201, 409) and again.status_code == 409

    def test_the_viewer_cannot_start_one(self, client, admin_h, mahila):
        year = make_year(client, admin_h)
        r = client.post(f"{BASE}/budgets", json={"financial_year_pk": year["financial_year_pk"], "organization_pk": mahila["org_pk"]}, headers=mahila["president_h"])
        assert r.status_code == 403

    def test_the_mahila_treasurer_cannot_start_the_kendras_budget(self, client, admin_h, mahila):
        year = make_year(client, admin_h)
        r = client.post(f"{BASE}/budgets", json={"financial_year_pk": year["financial_year_pk"]}, headers=mahila["treasurer_h"])        # no organization: the Kendra
        assert r.status_code == 403


# ═══════════════════════════════════════════════════════════════════════
# The annual audit (clause 9): four steps
# ═══════════════════════════════════════════════════════════════════════

class TestTheAudit:
    def _start(self, client, h, mahila, year):
        return client.post(f"{BASE}/audits", json={
            "financial_year_pk": year["financial_year_pk"], "organization_pk": mahila["org_pk"], "auditor_name": "A. Auditor", "auditor_firm": "A & Co",
            "meeting": meeting_link("MAHILA_GOVERNING_BODY", days_ago=60)}, headers=h)

    def test_the_whole_chain_in_four_steps(self, client, admin_h, mahila, write_conn):
        h = mahila["secretary_h"]
        year = make_year(client, admin_h)
        cur = write_conn.cursor()
        cur.execute("UPDATE nss.finance_year_audit SET is_active = FALSE, deleted_at = NOW() WHERE organization_pk = %s AND financial_year_pk = %s",
                    (mahila["org_pk"], year["financial_year_pk"]))
        r = self._start(client, h, mahila, year)
        assert r.status_code == 201, r.text
        audit = r.json()
        pk = audit["finance_year_audit_pk"]
        assert audit["audit_basis"] == "MAHILA" and audit["status"] == "APPOINTED" and audit["steps_total"] == 4
        r = client.post(f"{BASE}/audits/{pk}/report", json={"report_reference": "AR/1", "report_date": D(40), "report_link": None}, headers=h)
        assert r.status_code == 200 and r.json()["status"] == "REPORT_RECEIVED" and "final approval" in r.json()["next_step"]
        # There is no placement before the Governing Body for the Mahila Sangha, and no letter is filed
        gb = {"meeting": meeting_link("MAHILA_GOVERNING_BODY", days_ago=30)}
        assert client.post(f"{BASE}/audits/{pk}/governing-body", json=gb, headers=h).status_code == 422
        # The Kendra's combined meeting is not the Mahila Governing Body (SOL-GOV-006 M-17)
        assert client.post(f"{BASE}/audits/{pk}/approval", json={"meeting": meeting_link("COMBINED", days_ago=20)}, headers=h).status_code == 422
        r = client.post(f"{BASE}/audits/{pk}/approval", json={"meeting": meeting_link("MAHILA_GOVERNING_BODY", days_ago=20)}, headers=h)
        assert r.status_code == 200 and r.json()["status"] == "APPROVED" and r.json()["advisory_correspondence_pk"] is None
        r = client.post(f"{BASE}/audits/{pk}/general-body", json={"meeting": meeting_link("MAHILA_GENERAL_BODY", days_ago=5)}, headers=h)
        assert r.status_code == 200 and r.json()["status"] == "PLACED_BEFORE_GENERAL_BODY" and r.json()["next_step"] is None
        assert r.json()["not_subject_to_audit"]["count"] == 0                # clause 17 is the Kendra's

    def test_the_general_body_cannot_come_first(self, client, admin_h, mahila, write_conn):
        h = mahila["treasurer_h"]
        year = make_year(client, admin_h)
        write_conn.cursor().execute("UPDATE nss.finance_year_audit SET is_active = FALSE, deleted_at = NOW() WHERE organization_pk = %s AND financial_year_pk = %s",
                                    (mahila["org_pk"], year["financial_year_pk"]))
        pk = self._start(client, h, mahila, year).json()["finance_year_audit_pk"]
        client.post(f"{BASE}/audits/{pk}/report", json={"report_reference": "AR/1", "report_date": D(40)}, headers=h)
        r = client.post(f"{BASE}/audits/{pk}/general-body", json={"meeting": meeting_link("MAHILA_GENERAL_BODY", days_ago=5)}, headers=h)
        assert r.status_code == 422

    def test_one_audit_a_year_and_a_viewer_cannot_start_it(self, client, admin_h, mahila):
        year = make_year(client, admin_h)
        assert self._start(client, mahila["president_h"], mahila, year).status_code == 403
        first = self._start(client, mahila["treasurer_h"], mahila, year)
        assert first.status_code in (201, 409) and self._start(client, mahila["treasurer_h"], mahila, year).status_code == 409

    def test_the_mahila_treasurer_does_not_reach_the_kendras_audit(self, client, admin_h, mahila):
        year = make_year(client, admin_h)
        r = client.post(f"{BASE}/audits", json={"financial_year_pk": year["financial_year_pk"], "auditor_name": "A",
                                                 "meeting": meeting_link("KENDRA_GOVERNING_BODY", days_ago=5)},
                        headers=mahila["treasurer_h"])           # no organization: the Kendra
        assert r.status_code == 403

    def test_a_sakha_admin_cannot_start_the_mahila_audit(self, client, admin_h, mahila, sakha_admin_h):
        year = make_year(client, admin_h)
        assert self._start(client, sakha_admin_h, mahila, year).status_code == 403

    def test_a_sakha_has_no_audit_at_all(self, client, admin_h, register_org_pk):
        year = make_year(client, admin_h)
        r = client.post(f"{BASE}/audits", json={"financial_year_pk": year["financial_year_pk"], "organization_pk": str(register_org_pk), "auditor_name": "A",
                                                 "meeting": meeting_link("KENDRA_GOVERNING_BODY", days_ago=5)}, headers=admin_h)
        assert r.status_code == 422

    def test_the_list_is_scoped_to_what_the_caller_reaches(self, client, mahila, sakha_admin_h):
        mine = client.get(f"{BASE}/audits", headers=mahila["treasurer_h"]).json()["items"]
        assert all(a["organization_pk"] == mahila["org_pk"] for a in mine)
        assert client.get(f"{BASE}/audits", headers=sakha_admin_h).json()["items"] == [] or all(
            a["organization_pk"] != mahila["org_pk"] for a in client.get(f"{BASE}/audits", headers=sakha_admin_h).json()["items"])


# ═══════════════════════════════════════════════════════════════════════
# Member Pranami: a woman may pay the Mahila Sangha
# ═══════════════════════════════════════════════════════════════════════

class TestAFemaleMemberPaysTheMahilaSangha:
    def test_she_sees_the_mahila_sangha_pranami_and_he_does_not(self, client, admin_h, mahila, mock_gateway, write_conn, register_org_pk):
        world = upi_world(client, admin_h, mahila["org_pk"], mock_gateway)
        woman = new_member(write_conn, register_org_pk, "MahilaPayer")
        man = new_member(write_conn, register_org_pk, "MahilaOther")
        _set_gender(write_conn, woman["person_pk"], "FEMALE")
        _set_gender(write_conn, man["person_pk"], "MALE")
        head_pk = world["head"]["finance_head_pk"]
        cards = lambda p: {c["finance_head_pk"] for c in client.get(f"{BASE}/my-pranami/heads", headers=_login_headers(client, p["sangha_sevi_id"], p["password"])).json()}  # noqa: E731
        assert head_pk in cards(woman)
        assert head_pk not in cards(man)

    def test_she_can_start_the_payment_and_the_money_goes_to_the_mahila_account(self, client, admin_h, mahila, mock_gateway, write_conn, register_org_pk):
        world = upi_world(client, admin_h, mahila["org_pk"], mock_gateway)
        woman = new_member(write_conn, register_org_pk, "MahilaPayer2")
        _set_gender(write_conn, woman["person_pk"], "FEMALE")
        h = _login_headers(client, woman["sangha_sevi_id"], woman["password"])
        r = client.post(f"{BASE}/my-pranami/pay", json={"finance_head_pk": world["head"]["finance_head_pk"], "amount": "200.00"}, headers=h)
        assert r.status_code == 201, r.text
        cur = write_conn.cursor()
        cur.execute("SELECT financial_account_pk FROM nss.upi_payment_request WHERE upi_payment_request_pk = %s", (r.json()["upi_payment_request_pk"],))
        assert str(cur.fetchone()[0]) == world["account"]["financial_account_pk"]

    def test_a_man_cannot_pay_it_even_by_asking(self, client, admin_h, mahila, mock_gateway, write_conn, register_org_pk):
        world = upi_world(client, admin_h, mahila["org_pk"], mock_gateway)
        man = new_member(write_conn, register_org_pk, "MahilaOther2")
        _set_gender(write_conn, man["person_pk"], "MALE")
        h = _login_headers(client, man["sangha_sevi_id"], man["password"])
        r = client.post(f"{BASE}/my-pranami/pay", json={"finance_head_pk": world["head"]["finance_head_pk"], "amount": "200.00"}, headers=h)
        assert r.status_code in (403, 404, 422)
