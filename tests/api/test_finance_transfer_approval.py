"""
Sakha transfer approval, the one-person-two-seats rule and the payment note (owner decisions 2026-11-27).

A Sakha's transfer is approved by the SENDING Sakha's seats - the Treasurer first, then the President (the Secretary when no President
is seated); the Treasurer alone approves one up to the Sakha's default Treasurer limit; one person holding both seats approves once for
both. A payment follows its expense's approval (no steps of its own): only MORE money or a DIFFERENT person needs the Treasurer's note.

Real integration tests (nothing mocked) against a database built with the new table (28_) and the payment note patch (29_) - a
rebuild is needed first. NEVER RUN against a database yet. The cast is tests/finance_approval_support.py.
"""

import pytest

from tests.attendance_support import _seat_exclusive
from tests.finance_approval_support import BASE, chain_world, decide, login, record, spend_ready, submit, vacate
from tests.finance_support import (  # noqa: F401  (fixtures)
    admin_h,
    admin_user,
    make_world,
    other_admin,
    other_admin_h,
    other_org_pk,
    plain_member,
    plain_member_h,
    register_org_pk,
    sakha_admin,
    sakha_admin_h,
    sakha_pks,
)


@pytest.fixture(autouse=True)
def _no_default_limit(write_conn, register_org_pk):
    """The DB is rolled back per MODULE: start each test with no default Treasurer limit (see test_finance_approval.py)."""
    write_conn.cursor().execute(
        "UPDATE nss.finance_approval_policy SET default_treasurer_limit = NULL WHERE organization_pk = %s", (str(register_org_pk),))


@pytest.fixture
def cw(client, admin_h, write_conn, register_org_pk):
    return chain_world(client, admin_h, write_conn, register_org_pk)


def fund_the_source(client, sakha_admin_h, cw, amount="10000.00"):
    """Income on a head that needs no approval posts when submitted: the source fund now holds *amount*."""
    txn = record(client, sakha_admin_h, cw, "skip", amount)
    assert submit(client, sakha_admin_h, txn["financial_transaction_pk"])["status"] == "POSTED"


def new_transfer(client, sakha_admin_h, admin_h, cw, register_org_pk, amount="3000.00") -> dict:
    """A DRAFT -> PENDING_APPROVAL transfer from the chain world's scope to another scope of the same Sakha."""
    fund_the_source(client, sakha_admin_h, cw)
    other = make_world(client, admin_h, register_org_pk)
    body = {"financial_year_pk": cw["w"]["year"]["financial_year_pk"], "source_scope_pk": cw["w"]["scope"]["financial_scope_pk"],
            "destination_scope_pk": other["scope"]["financial_scope_pk"], "source_fund_pk": cw["w"]["fund"]["fund_master_pk"],
            "destination_fund_pk": other["fund"]["fund_master_pk"], "amount": amount, "transfer_date": cw["w"]["year"]["start_date"],
            "purpose": "Move to the festival scope"}
    r = client.post(f"{BASE}/transfers", json=body, headers=sakha_admin_h)
    assert r.status_code == 201, r.text
    tr = r.json()
    r = client.post(f"{BASE}/transfers/{tr['financial_transfer_pk']}/transition", json={"status": "PENDING_APPROVAL"}, headers=sakha_admin_h)
    assert r.status_code == 200, r.text
    return r.json()


def tpk(tr) -> str:
    return tr["financial_transfer_pk"]


def tdecide(client, headers, transfer_pk, action="approve", remarks=None, expect=200):
    r = client.post(f"{BASE}/transfers/{transfer_pk}/{action}", json={"remarks": remarks}, headers=headers)
    assert r.status_code == expect, f"{action}: {r.status_code} {r.text}"
    return r.json()


def status_of(client, headers, transfer_pk) -> str:
    r = client.get(f"{BASE}/transfers/{transfer_pk}", headers=headers)
    assert r.status_code == 200, r.text
    return r.json()["status"]


class TestTheChain:
    def test_the_treasurer_then_the_president_approve(self, client, cw, admin_h, sakha_admin_h, register_org_pk):
        tr = new_transfer(client, sakha_admin_h, admin_h, cw, register_org_pk)
        t, p = login(client, cw["people"]["treasurer"]), login(client, cw["people"]["president"])
        first = tdecide(client, t, tpk(tr))
        assert first["final"] is None and first["status"] == "PENDING_APPROVAL"
        assert status_of(client, sakha_admin_h, tpk(tr)) == "PENDING_APPROVAL"
        done = tdecide(client, p, tpk(tr))
        assert done["final"] == "APPROVED" and done["status"] == "APPROVED"
        assert status_of(client, sakha_admin_h, tpk(tr)) == "APPROVED"

    def test_the_state_says_what_is_needed_and_who_is_next(self, client, cw, admin_h, sakha_admin_h, register_org_pk):
        tr = new_transfer(client, sakha_admin_h, admin_h, cw, register_org_pk)
        state = client.get(f"{BASE}/transfers/{tpk(tr)}/approval", headers=sakha_admin_h).json()
        assert state["applies"] is True and state["requires"] == "TREASURER_THEN_PRESIDENT"
        assert state["next_stage"] == 1 and state["next_position"] == "TREASURER" and state["steps"] == []

    def test_a_small_transfer_needs_only_the_treasurer(self, client, cw, admin_h, sakha_admin_h, register_org_pk):
        put = client.put(f"{BASE}/approval-policy", json={"organization_pk": str(register_org_pk), "default_treasurer_limit": "2000.00"},
                         headers=sakha_admin_h)
        assert put.status_code == 200, put.text
        small = new_transfer(client, sakha_admin_h, admin_h, cw, register_org_pk, amount="1500.00")
        assert tdecide(client, login(client, cw["people"]["treasurer"]), tpk(small))["final"] == "APPROVED"
        big = new_transfer(client, sakha_admin_h, admin_h, cw, register_org_pk, amount="2000.01")
        assert tdecide(client, login(client, cw["people"]["treasurer"]), tpk(big))["final"] is None

    def test_with_no_default_limit_both_always_approve(self, client, cw, admin_h, sakha_admin_h, register_org_pk):
        tr = new_transfer(client, sakha_admin_h, admin_h, cw, register_org_pk, amount="10.00")
        assert tdecide(client, login(client, cw["people"]["treasurer"]), tpk(tr))["final"] is None

    def test_with_no_president_the_secretary_may_not_stand_in_the_transfer_waits_for_governance(
            self, client, cw, admin_h, sakha_admin_h, register_org_pk, write_conn):
        tr = new_transfer(client, sakha_admin_h, admin_h, cw, register_org_pk)
        tdecide(client, login(client, cw["people"]["treasurer"]), tpk(tr))
        vacate(write_conn, register_org_pk, "PRESIDENT")
        state = client.get(f"{BASE}/transfers/{tpk(tr)}/approval", headers=sakha_admin_h).json()
        assert state["next_position"] is None and "named to act on its behalf in Governance" in state["blocked_reason"]
        tdecide(client, login(client, cw["people"]["secretary"]), tpk(tr), expect=422)

    def test_the_person_governance_named_to_act_for_the_president_approves_the_transfer(
            self, client, cw, admin_h, sakha_admin_h, register_org_pk, write_conn):
        from tests.finance_approval_support import name_acting

        tr = new_transfer(client, sakha_admin_h, admin_h, cw, register_org_pk)
        tdecide(client, login(client, cw["people"]["treasurer"]), tpk(tr))
        vacate(write_conn, register_org_pk, "PRESIDENT")
        name_acting(write_conn, register_org_pk, "PRESIDENT", cw["people"]["secretary"])
        done = tdecide(client, login(client, cw["people"]["secretary"]), tpk(tr))
        assert done["final"] == "APPROVED"
        steps = client.get(f"{BASE}/transfers/{tpk(tr)}/approval", headers=sakha_admin_h).json()["steps"]
        assert steps[-1]["position_code"] == "PRESIDENT" and steps[-1]["cover_reason"] == "ACTING_COVER"

    def test_a_vacant_treasurer_seat_blocks_it(self, client, cw, admin_h, sakha_admin_h, register_org_pk, write_conn):
        tr = new_transfer(client, sakha_admin_h, admin_h, cw, register_org_pk)
        vacate(write_conn, register_org_pk, "TREASURER")
        r = client.post(f"{BASE}/transfers/{tpk(tr)}/approve", json={"remarks": None}, headers=login(client, cw["people"]["treasurer"]))
        assert r.status_code == 422 and "vacant" in r.text
        assert status_of(client, sakha_admin_h, tpk(tr)) == "PENDING_APPROVAL"


class TestRejection:
    def test_a_rejection_needs_a_reason(self, client, cw, admin_h, sakha_admin_h, register_org_pk):
        tr = new_transfer(client, sakha_admin_h, admin_h, cw, register_org_pk)
        r = client.post(f"{BASE}/transfers/{tpk(tr)}/reject", json={"remarks": "  "}, headers=login(client, cw["people"]["treasurer"]))
        assert r.status_code == 422

    def test_the_treasurer_can_reject_and_it_is_final(self, client, cw, admin_h, sakha_admin_h, register_org_pk):
        tr = new_transfer(client, sakha_admin_h, admin_h, cw, register_org_pk)
        done = tdecide(client, login(client, cw["people"]["treasurer"]), tpk(tr), "reject", "Not this month")
        assert done["final"] == "REJECTED" and status_of(client, sakha_admin_h, tpk(tr)) == "REJECTED"
        tdecide(client, login(client, cw["people"]["president"]), tpk(tr), expect=422)       # nothing is waiting any more


class TestOnlyTheSeatDecides:
    def test_the_ordinary_screen_refuses_to_approve_a_sakha_transfer(self, client, cw, admin_h, sakha_admin_h, register_org_pk):
        tr = new_transfer(client, sakha_admin_h, admin_h, cw, register_org_pk)
        for h in (sakha_admin_h, admin_h):
            r = client.post(f"{BASE}/transfers/{tpk(tr)}/transition", json={"status": "APPROVED"}, headers=h)
            assert r.status_code == 422, r.text
        assert status_of(client, sakha_admin_h, tpk(tr)) == "PENDING_APPROVAL"

    def test_an_admin_who_holds_no_seat_cannot_decide(self, client, cw, admin_h, sakha_admin_h, register_org_pk):
        tr = new_transfer(client, sakha_admin_h, admin_h, cw, register_org_pk)
        tdecide(client, sakha_admin_h, tpk(tr), expect=403)
        tdecide(client, admin_h, tpk(tr), expect=403)                                           # not even the super administrator

    def test_the_president_cannot_go_first(self, client, cw, admin_h, sakha_admin_h, register_org_pk):
        tr = new_transfer(client, sakha_admin_h, admin_h, cw, register_org_pk)
        tdecide(client, login(client, cw["people"]["president"]), tpk(tr), expect=403)

    def test_the_treasurer_cannot_give_the_second_approval_too(self, client, cw, admin_h, sakha_admin_h, register_org_pk):
        tr = new_transfer(client, sakha_admin_h, admin_h, cw, register_org_pk)
        t = login(client, cw["people"]["treasurer"])
        tdecide(client, t, tpk(tr))
        tdecide(client, t, tpk(tr), expect=403)

    def test_a_member_with_no_seat_gets_nothing(self, client, cw, admin_h, sakha_admin_h, register_org_pk, plain_member_h):
        tr = new_transfer(client, sakha_admin_h, admin_h, cw, register_org_pk)
        tdecide(client, plain_member_h, tpk(tr), expect=403)
        assert client.get(f"{BASE}/my-transfer-approvals", headers=plain_member_h).json() == {"items": [], "total": 0}

    def test_an_unknown_transfer_is_a_plain_404(self, client, cw):
        tdecide(client, login(client, cw["people"]["treasurer"]), "00000000-0000-0000-0000-000000000000", expect=404)


class TestMyTransferApprovals:
    def test_each_seat_sees_the_transfer_only_when_it_is_their_turn(self, client, cw, admin_h, sakha_admin_h, register_org_pk):
        tr = new_transfer(client, sakha_admin_h, admin_h, cw, register_org_pk)
        t, p = login(client, cw["people"]["treasurer"]), login(client, cw["people"]["president"])
        ids = lambda h: {i["financial_transfer_pk"] for i in client.get(f"{BASE}/my-transfer-approvals", headers=h).json()["items"]}
        assert tpk(tr) in ids(t) and tpk(tr) not in ids(p)
        tdecide(client, t, tpk(tr))
        assert tpk(tr) not in ids(t) and tpk(tr) in ids(p)


class TestOnePersonHoldingBothSeats:
    def test_one_approval_counts_for_both(self, client, cw, admin_h, sakha_admin_h, register_org_pk, write_conn):
        person = cw["people"]["treasurer"]
        _seat_exclusive(write_conn, organization_pk=register_org_pk, position_code="PRESIDENT",
                        person_pk=person["person_pk"], sangha_sevi_pk=person["sangha_sevi_pk"])
        tr = new_transfer(client, sakha_admin_h, admin_h, cw, register_org_pk)
        done = tdecide(client, login(client, person), tpk(tr))
        assert done["final"] == "APPROVED" and status_of(client, sakha_admin_h, tpk(tr)) == "APPROVED"
        steps = client.get(f"{BASE}/transfers/{tpk(tr)}/approval", headers=sakha_admin_h).json()["steps"]
        assert [s["position_code"] for s in steps] == ["TREASURER", "PRESIDENT"]

    def test_the_same_holds_for_a_spending_entry(self, client, cw, sakha_admin_h, register_org_pk, write_conn):
        person = cw["people"]["treasurer"]
        _seat_exclusive(write_conn, organization_pk=register_org_pk, position_code="PRESIDENT",
                        person_pk=person["person_pk"], sangha_sevi_pk=person["sangha_sevi_pk"])
        txn = spend_ready(client, sakha_admin_h, cw, "unlimited", "9000.00")           # a head with no limit: both approvals are due
        done = decide(client, login(client, person), txn["financial_transaction_pk"])
        assert done["final"] == "APPROVED" and done["status"] == "POSTED"


class TestAPaymentFollowsItsExpense:
    def _approved_expense(self, client, cw, sakha_admin_h, amount="1000.00", **over):
        txn = record(client, sakha_admin_h, cw, "limited", amount, **over)
        pk = txn["financial_transaction_pk"]
        from tests.finance_approval_support import add_bill
        add_bill(client, sakha_admin_h, pk, amount)
        submit(client, sakha_admin_h, pk)
        assert decide(client, login(client, cw["people"]["treasurer"]), pk)["status"] == "POSTED"
        return txn

    def _pay(self, client, headers, txn, amount, **over):
        body = {"payment_date": txn["transaction_date"], "amount": amount, "paid_to": "Florist"}
        body.update(over)
        return client.post(f"{BASE}/transactions/{txn['financial_transaction_pk']}/payments", json=body, headers=headers)

    def test_a_payment_for_the_approved_amount_needs_no_approval_and_no_note(self, client, cw, sakha_admin_h):
        txn = self._approved_expense(client, cw, sakha_admin_h)
        r = self._pay(client, sakha_admin_h, txn, "1000.00")
        assert r.status_code == 201, r.text
        assert r.json()["deviation_note"] is None

    def test_more_money_needs_a_note(self, client, cw, sakha_admin_h):
        txn = self._approved_expense(client, cw, sakha_admin_h)
        refused = self._pay(client, sakha_admin_h, txn, "1200.00")
        assert refused.status_code == 422 and "note" in refused.text
        ok = self._pay(client, sakha_admin_h, txn, "1200.00", deviation_note="The florist raised the price on the day")
        assert ok.status_code == 201, ok.text
        assert ok.json()["deviation_note"] == "The florist raised the price on the day"

    def test_earlier_payments_count_towards_the_total(self, client, cw, sakha_admin_h):
        txn = self._approved_expense(client, cw, sakha_admin_h)
        assert self._pay(client, sakha_admin_h, txn, "600.00").status_code == 201
        assert self._pay(client, sakha_admin_h, txn, "500.00").status_code == 422

    def test_a_different_person_needs_a_note(self, client, cw, sakha_admin_h):
        entry_person = cw["people"]["secretary"]["person_pk"]
        other_person = cw["people"]["president"]["person_pk"]
        txn = self._approved_expense(client, cw, sakha_admin_h, person_pk=entry_person)
        assert self._pay(client, sakha_admin_h, txn, "1000.00", person_pk=other_person).status_code == 422
        ok = self._pay(client, sakha_admin_h, txn, "1000.00", person_pk=other_person, deviation_note="Paid through the President")
        assert ok.status_code == 201, ok.text

    def test_the_same_person_as_the_entry_needs_no_note(self, client, cw, sakha_admin_h):
        entry_person = cw["people"]["secretary"]["person_pk"]
        txn = self._approved_expense(client, cw, sakha_admin_h, person_pk=entry_person)
        assert self._pay(client, sakha_admin_h, txn, "1000.00", person_pk=entry_person).status_code == 201

    def test_the_note_is_in_the_audit_trail(self, client, cw, sakha_admin_h, write_conn):
        txn = self._approved_expense(client, cw, sakha_admin_h)
        ok = self._pay(client, sakha_admin_h, txn, "1300.00", deviation_note="Extra decoration")
        cur = write_conn.cursor()
        cur.execute("SELECT 1 FROM nss.system_event_log WHERE table_name = 'financial_payment' AND record_pk::text = %s "
                    "AND detail->>'deviation_note' = 'Extra decoration'", (ok.json()["financial_payment_pk"],))
        assert cur.fetchone() is not None
