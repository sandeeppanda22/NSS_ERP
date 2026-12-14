"""
NSS ERP — governance meetings API (api/routers/governance_meetings.py, SOL-GOV-006 FROZEN 14-12-2026). Needs a DB.

A Sakha's Governing Body with a seated Secretary and a seated member, and an outsider who sits on no body:
  * the Secretary schedules, holds, records attendance, minutes and decisions (M-1); nobody else, not even the Administrator;
  * a member reads everything (M-8); an outsider nothing; an administrator outside the body only date / status / count (M-8a);
  * held only on or after the date; minutes corrected with a reason, the old text kept (M-9);
  * a decision goes to a member of the body only, and its person marks it done (M-10, M-11);
  * the numbers are GM<n> / GMD<n> (next_id, never typed); members get notices (§10).

Not run against a database when written.
"""

from datetime import date, timedelta

import pytest

from tests.attendance_support import (  # noqa: F401  (fixtures)
    _login_headers,
    admin_h,
    admin_user,
    new_member,
    register_org_pk,
    sakha_pks,
)
from tests.reparent_support import ensure_gb_body, seat

pytestmark = pytest.mark.integration

G = "/api/v1/governance/meetings"
_TODAY = date.today()


def _ok(r, code=200):
    assert r.status_code == code, f"{r.status_code} {r.text}"
    return r.json()


@pytest.fixture(scope="module")
def body(client, write_conn, register_org_pk):
    """The Sakha's Governing Body with its Secretary and one member seated, and an outsider."""
    body_pk = ensure_gb_body(write_conn, register_org_pk, "SAKHA_GOVERNING_BODY")
    cast = {"body_pk": body_pk}
    for who, position in (("secretary", "SECRETARY"), ("member", "MEMBER"), ("outsider", None)):
        person = new_member(write_conn, register_org_pk, f"Meet{who}")
        if position:
            seat(write_conn, body_pk, position, person)
        cast[who] = person
        cast[f"{who}_h"] = _login_headers(client, person["sangha_sevi_id"], person["password"])
    return cast


def _schedule(client, body, on=None, h=None, **over):
    payload = {"meeting_kind": "BODY", "body_master_pk": body["body_pk"], "meeting_date": (on or _TODAY).isoformat(),
               "agenda": "1. Accounts", **over}
    return client.post(G, json=payload, headers=h or body["secretary_h"])


def _held(client, body):
    m = _ok(_schedule(client, body), 201)
    return _ok(client.post(f"{G}/{m['governance_meeting_pk']}/held", headers=body["secretary_h"]))


class TestScheduling:
    def test_the_secretary_schedules_and_the_number_is_made(self, client, body):
        m = _ok(_schedule(client, body, on=_TODAY + timedelta(days=7)), 201)
        assert m["meeting_id"].startswith("GM") and m["status"] == "SCHEDULED" and m["is_secretary"] and m["agenda"] == "1. Accounts"
        assert m["presiding"]["who"] and m["full_view"] is True

    def test_nobody_but_the_secretary_schedules_not_even_the_administrator(self, client, body, admin_h):
        assert _schedule(client, body, h=body["member_h"]).status_code == 403
        assert _schedule(client, body, h=body["outsider_h"]).status_code == 403
        assert _schedule(client, body, h=admin_h).status_code == 403                              # M-1: no login stands in for the seat

    def test_a_combined_meeting_is_the_kendra_secretary_s(self, client, body):
        r = client.post(G, json={"meeting_kind": "COMBINED", "meeting_date": _TODAY.isoformat()}, headers=body["secretary_h"])
        assert r.status_code in (403, 422)

    def test_reschedule_and_cancel_need_a_reason_and_cancelled_is_final(self, client, body):
        m = _ok(_schedule(client, body, on=_TODAY + timedelta(days=5)), 201)
        pk = m["governance_meeting_pk"]
        assert client.post(f"{G}/{pk}/reschedule", json={"meeting_date": (_TODAY + timedelta(days=6)).isoformat(), "reason": " "},
                           headers=body["secretary_h"]).status_code == 422
        r = _ok(client.post(f"{G}/{pk}/reschedule", json={"meeting_date": (_TODAY + timedelta(days=6)).isoformat(), "reason": "Hall booked"},
                            headers=body["secretary_h"]))
        assert r["meeting_date"] == (_TODAY + timedelta(days=6)).isoformat()
        _ok(client.post(f"{G}/{pk}/cancel", json={"reason": "No quorum expected"}, headers=body["secretary_h"]))
        assert client.post(f"{G}/{pk}/held", headers=body["secretary_h"]).status_code == 422
        assert client.post(f"{G}/{pk}/reschedule", json={"meeting_date": _TODAY.isoformat(), "reason": "x"},
                           headers=body["secretary_h"]).status_code == 422


class TestWhoSeesWhat:
    def test_a_member_reads_all_an_outsider_nothing_an_administrator_the_outline(self, client, body, admin_h):
        m = _ok(_schedule(client, body, on=_TODAY + timedelta(days=3)), 201)
        pk = m["governance_meeting_pk"]
        full = _ok(client.get(f"{G}/{pk}", headers=body["member_h"]))
        assert full["full_view"] and full["agenda"] == "1. Accounts" and full["is_member"] and not full["is_secretary"]
        assert client.get(f"{G}/{pk}", headers=body["outsider_h"]).status_code == 403
        outline = _ok(client.get(f"{G}/{pk}", headers=admin_h))                                 # M-8a
        assert outline["full_view"] is False and outline["agenda"] is None and outline["minutes_text"] is None
        assert outline["attendees"] == [] and outline["decisions"] == [] and outline["meeting_date"] == m["meeting_date"]
        assert client.get(f"{G}/{pk}/history", headers=admin_h).status_code == 403

    def test_the_list_follows_the_same_rule(self, client, body, admin_h):
        m = _ok(_schedule(client, body, on=_TODAY + timedelta(days=2)), 201)
        mine = {i["governance_meeting_pk"]: i for i in _ok(client.get(G, headers=body["member_h"]))["items"]}
        assert mine[m["governance_meeting_pk"]]["full_view"] is True
        assert m["governance_meeting_pk"] not in {i["governance_meeting_pk"] for i in _ok(client.get(G, headers=body["outsider_h"]))["items"]}
        admin_row = next(i for i in _ok(client.get(G, headers=admin_h))["items"] if i["governance_meeting_pk"] == m["governance_meeting_pk"])
        assert admin_row["full_view"] is False and admin_row["place"] is None

    def test_members_get_a_notice(self, client, body):
        m = _ok(_schedule(client, body, on=_TODAY + timedelta(days=4)), 201)
        notices = _ok(client.get(f"{G}/notices", headers=body["member_h"]))
        assert any(n["governance_meeting_pk"] == m["governance_meeting_pk"] and n["kind"] == "SCHEDULED" for n in notices["items"])
        assert notices["unseen_count"] >= 1
        assert client.post(f"{G}/notices/seen", headers=body["member_h"]).status_code == 204
        assert _ok(client.get(f"{G}/notices", headers=body["member_h"]))["unseen_count"] == 0
        assert not any(n["governance_meeting_pk"] == m["governance_meeting_pk"] for n in _ok(client.get(f"{G}/notices", headers=body["outsider_h"]))["items"])


class TestHoldingAndRecording:
    def test_held_only_on_or_after_its_date(self, client, body):
        m = _ok(_schedule(client, body, on=_TODAY + timedelta(days=1)), 201)
        assert client.post(f"{G}/{m['governance_meeting_pk']}/held", headers=body["secretary_h"]).status_code == 422

    def test_attendance_is_the_body_s_members_only(self, client, body):
        m = _held(client, body)
        pk = m["governance_meeting_pk"]
        reg = _ok(client.get(f"{G}/{pk}/register", headers=body["secretary_h"]))
        assert reg["can_mark"] and not reg["search_only"]
        assert {p["sangha_sevi_pk"] for p in reg["roster"]} >= {body["secretary"]["sangha_sevi_pk"], body["member"]["sangha_sevi_pk"]}
        assert client.post(f"{G}/{pk}/marks", json={"records": [{"sangha_sevi_pk": body["outsider"]["sangha_sevi_pk"]}]},
                           headers=body["secretary_h"]).status_code == 422
        rows = _ok(client.post(f"{G}/{pk}/marks", json={"records": [{"sangha_sevi_pk": body["member"]["sangha_sevi_pk"]}]},
                               headers=body["secretary_h"]))
        assert rows[0]["is_active"] and rows[0]["key"].endswith("|WHOLE")
        assert client.post(f"{G}/{pk}/marks", json={"records": [{"sangha_sevi_pk": body["member"]["sangha_sevi_pk"]}]},
                           headers=body["member_h"]).status_code == 403                                  # the Secretary records it
        assert _ok(client.get(f"{G}/{pk}", headers=body["member_h"]))["attendance_count"] == 1
        live = client.get(f"{G}/{pk}/live", headers=body["secretary_h"])
        assert live.status_code == 200 and client.get(f"{G}/{pk}/live", headers={**body["secretary_h"], "If-None-Match": live.headers["ETag"]}).status_code == 304

    def test_minutes_after_the_meeting_and_a_correction_keeps_the_old_text(self, client, body):
        m = _held(client, body)
        pk = m["governance_meeting_pk"]
        _ok(client.put(f"{G}/{pk}/minutes", json={"minutes_text": "Accounts passed."}, headers=body["secretary_h"]))
        assert client.put(f"{G}/{pk}/minutes", json={"minutes_text": "Accounts passed with a note."}, headers=body["secretary_h"]).status_code == 422
        d = _ok(client.put(f"{G}/{pk}/minutes", json={"minutes_text": "Accounts passed with a note.", "reason": "Note left out"},
                           headers=body["secretary_h"]))
        assert d["minutes_text"] == "Accounts passed with a note."
        history = _ok(client.get(f"{G}/{pk}/history", headers=body["member_h"]))
        fix = next(h for h in history if h["action"] == "MINUTES_CORRECTED")
        assert fix["old_values"]["minutes_text"] == "Accounts passed." and fix["reason"] == "Note left out"
        assert client.put(f"{G}/{pk}/minutes", json={"minutes_text": "x"}, headers=body["member_h"]).status_code == 403

    def test_minutes_wait_for_the_meeting(self, client, body):
        m = _ok(_schedule(client, body, on=_TODAY + timedelta(days=9)), 201)
        assert client.put(f"{G}/{m['governance_meeting_pk']}/minutes", json={"minutes_text": "Too early"},
                          headers=body["secretary_h"]).status_code == 422


class TestDecisions:
    def test_a_decision_goes_to_a_member_and_its_person_marks_it_done(self, client, body):
        m = _held(client, body)
        pk = m["governance_meeting_pk"]
        assert client.post(f"{G}/{pk}/decisions", json={"decision_text": "Do it", "assigned_to_sangha_sevi_pk": body["outsider"]["sangha_sevi_pk"]},
                           headers=body["secretary_h"]).status_code == 422                               # not a member of the body
        d = _ok(client.post(f"{G}/{pk}/decisions", json={"decision_text": "Prepare the report", "assigned_to_sangha_sevi_pk": body["member"]["sangha_sevi_pk"]},
                            headers=body["secretary_h"]), 201)
        assert d["decision_id"].startswith("GMD") and d["status"] == "OPEN"
        mine = _ok(client.get(f"{G}/my-decisions", headers=body["member_h"]))
        assert [x["decision_id"] for x in mine if x["governance_meeting_pk"] == pk] == [d["decision_id"]] and mine[0]["can_mark_done"] in (True, False)
        dpk = d["governance_meeting_decision_pk"]
        assert client.post(f"{G}/decisions/{dpk}/done", json={}, headers=body["secretary_h"]).status_code == 403   # M-11: its person
        done = _ok(client.post(f"{G}/decisions/{dpk}/done", json={"done_note": "Sent"}, headers=body["member_h"]))
        assert done["status"] == "DONE" and done["done_on"] == _TODAY.isoformat()
        assert client.post(f"{G}/decisions/{dpk}/done", json={}, headers=body["member_h"]).status_code == 422
        assert client.patch(f"{G}/decisions/{dpk}", json={"target_date": _TODAY.isoformat()}, headers=body["secretary_h"]).status_code == 422

    def test_changing_a_decision_s_text_needs_a_reason(self, client, body):
        m = _held(client, body)
        d = _ok(client.post(f"{G}/{m['governance_meeting_pk']}/decisions", json={"decision_text": "First"}, headers=body["secretary_h"]), 201)
        url = f"{G}/decisions/{d['governance_meeting_decision_pk']}"
        assert client.patch(url, json={"decision_text": "Second"}, headers=body["secretary_h"]).status_code == 422
        assert _ok(client.patch(url, json={"decision_text": "Second", "reason": "Wording"}, headers=body["secretary_h"]))["decision_text"] == "Second"

    def test_decisions_only_on_a_held_meeting(self, client, body):
        m = _ok(_schedule(client, body, on=_TODAY + timedelta(days=8)), 201)
        assert client.post(f"{G}/{m['governance_meeting_pk']}/decisions", json={"decision_text": "Early"},
                           headers=body["secretary_h"]).status_code == 422


class TestReference:
    def test_the_reference_names_the_caller_s_bodies(self, client, body):
        ref = _ok(client.get(f"{G}/reference", headers=body["secretary_h"]))
        mine = {b["body_master_pk"]: b for b in ref["my_bodies"]}
        assert mine[body["body_pk"]]["is_secretary"] and ref["sits_on_body"]
        assert _ok(client.get(f"{G}/reference", headers=body["outsider_h"]))["sits_on_body"] is False
