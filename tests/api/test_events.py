"""
NSS ERP — API tests for Programmes & Events (api/routers/events.py), event attendance (api/routers/attendance.py
/events/*), the Finance link (POST /finance/events with event_pk, a booked payment confirming a registration) and
the add-only festival endpoints (api/routers/foundation.py). SOL-MOD21-006, FROZEN 12-12-2026, §17 addendum; owner
decisions 13-12-2026 (a registered member pays another Sakha's event; the fee is the collection's fixed amount; the
organizer's Treasurer / Finance admin sets the collection up).

Real rows, rolled back with the module SAVEPOINT (tests/conftest.py). Dates are relative to the database's IST day.
"""

from datetime import date, timedelta
from uuid import uuid4

import pytest

from tests.attendance_support import (  # noqa: F401  (fixtures)
    FAKE_UUID,
    _create_admin_with_scope,
    _login_headers,
    _with_sevi_pk,
    admin_h,
    admin_user,
    new_member,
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
from tests.finance_support import current_year_pk, ensure_open_year_covering_today, make_account, mock_gateway, pay_request  # noqa: F401

pytestmark = pytest.mark.integration

E = "/api/v1/events"
A = "/api/v1/attendance"
FIN = "/api/v1/finance"


# ═══════════════════════════════════════════════════════════════════════
# Cast and helpers
# ═══════════════════════════════════════════════════════════════════════

def _org_of_type(write_conn, code: str):
    cur = write_conn.cursor()
    cur.execute("SELECT o.organization_pk FROM nss.organization o JOIN nss.master_data md ON md.master_data_pk = o.organization_type_master_data_pk "
                "WHERE md.value_code = %s AND o.is_active = TRUE ORDER BY o.organization_pk LIMIT 1", (code,))
    row = cur.fetchone()
    if row is None:
        pytest.skip(f"No active {code} organization in this database.")
    return str(row[0])


@pytest.fixture(scope="module")
def today(write_conn):
    cur = write_conn.cursor()
    cur.execute("SELECT (NOW() AT TIME ZONE 'Asia/Kolkata')::date")
    return cur.fetchone()[0]


@pytest.fixture(scope="module")
def ab_org_pk(write_conn):
    return _org_of_type(write_conn, "ADVISORY_BOARD")


@pytest.fixture(scope="module")
def ab_admin(write_conn):
    return _with_sevi_pk(write_conn, _create_admin_with_scope(
        write_conn, role_code="NSS_ERP_ADVISORY_BOARD_ADMIN", scope_level="ADVISORY_BOARD", organization_pk=None))


@pytest.fixture(scope="module")
def ab_h(client, ab_admin):
    return _login_headers(client, ab_admin["sangha_sevi_id"], ab_admin["password"])


@pytest.fixture(scope="module")
def kendra_user(write_conn):
    return _with_sevi_pk(write_conn, _create_admin_with_scope(
        write_conn, role_code="NSS_ERP_KENDRA_ADMIN", scope_level="KENDRA", organization_pk=None))


@pytest.fixture(scope="module")
def kendra_user_h(client, kendra_user):
    return _login_headers(client, kendra_user["sangha_sevi_id"], kendra_user["password"])


@pytest.fixture(scope="module")
def visitor(write_conn, other_org_pk):
    """A member of ANOTHER Sakha than the organizer (answer B: anyone in NSS may register)."""
    return new_member(write_conn, other_org_pk, "EvtVisitor")


@pytest.fixture(scope="module")
def visitor_h(client, visitor):
    return _login_headers(client, visitor["sangha_sevi_id"], visitor["password"])


@pytest.fixture(scope="module")
def walk_in(write_conn, other_org_pk):
    return new_member(write_conn, other_org_pk, "EvtWalkIn")


def _sevi_pk(write_conn, member: dict) -> str:
    return _with_sevi_pk(write_conn, member)["sangha_sevi_pk"]


def _ok(r, code=200):
    assert r.status_code == code, r.text
    return r.json() if r.content else None


def _type_pk(client, h, code="UPBS") -> str:
    return next(t["programme_type_pk"] for t in _ok(client.get(f"{E}/programme-types", headers=h)) if t["programme_type_code"] == code)


def _venue(client, h, name=None) -> dict:
    return _ok(client.post(f"{E}/venues", json={"location_name": name or f"Hall {uuid4().hex[:6]}"}, headers=h), 201)


def _event(client, h, org_pk, start: date, *, days: int = 2, code="UPBS", venue=True, **over) -> dict:
    body = {"programme_type_pk": _type_pk(client, h, code), "event_name": f"Event {uuid4().hex[:6]}",
            "organizer_organization_pk": str(org_pk), "start_date": start.isoformat(),
            "end_date": (start + timedelta(days=days - 1)).isoformat(), "participant_type_codes": ["PARTICIPANT", "GUEST"],
            "registration_open": True}
    if venue:
        body["event_location_pk"] = _venue(client, h)["event_location_pk"]
    body.update(over)
    return _ok(client.post(E, json=body, headers=h), 201)


def _published(client, h, org_pk, start: date, **over) -> dict:
    e = _event(client, h, org_pk, start, **over)
    return _ok(client.post(f"{E}/{e['event_pk']}/publish", headers=h))


def _sub_scope(client, h, write_conn, org_pk) -> dict:
    """§20.5 / FIN-BR-069: the Sangha's global scope for a programme (no year) and this year's sub-scope under it, made by a finance
    administrator through the Finance API."""
    year = current_year_pk(write_conn)
    tag = uuid4().hex[:6]
    glob = _ok(client.post(f"{FIN}/scopes", json={"scope_name": f"Rasa {tag}", "scope_type": "EVENT", "organization_pk": str(org_pk),
                                                   "activate": True}, headers=h), 201)
    return _ok(client.post(f"{FIN}/scopes", json={"scope_name": f"Rasa {tag} this year", "scope_type": "EVENT", "organization_pk": str(org_pk),
                                                   "financial_year_pk": year, "parent_scope_pk": glob["financial_scope_pk"],
                                                   "activate": True}, headers=h), 201)


def _linked(client, h, write_conn, org_pk, event: dict) -> dict:
    sub = _sub_scope(client, h, write_conn, org_pk)
    _ok(client.put(f"{E}/{event['event_pk']}/finance-link", json={"financial_scope_pk": sub["financial_scope_pk"]}, headers=h))
    return sub


# ═══════════════════════════════════════════════════════════════════════
# Reference data and programme types
# ═══════════════════════════════════════════════════════════════════════

class TestReference:
    def test_the_seeded_types_and_participant_types(self, client, plain_member_h):
        ref = _ok(client.get(f"{E}/reference", headers=plain_member_h))
        codes = {t["programme_type_code"] for t in ref["programme_types"]}
        assert {"UPBS", "JANMOUTSABA", "SPECIAL_EVENT"} <= codes and "RASOUTSABA" not in codes
        assert "ADVISORY_BOARD_MEETING" not in codes                                         # a meeting is not an event (§19)
        assert {p["code"] for p in ref["participant_types"]} >= {"PARTICIPANT", "DELEGATE", "GUEST", "VOLUNTEER"}
        assert ref["can_manage"] is False and ref["max_event_days"] == 60 and ref["late_marking_days"] == 7

    def test_a_member_has_no_admin_flags_and_an_admin_has_them(self, client, admin_h):
        ref = _ok(client.get(f"{E}/reference", headers=admin_h))
        assert ref["can_manage"] and ref["can_configure"] and "can_see_minutes" not in ref


class TestProgrammeTypes:
    def test_the_administrator_adds_a_type(self, client, admin_h):
        code = f"T_{uuid4().hex[:6].upper()}"
        t = _ok(client.post(f"{E}/programme-types", json={"programme_type_code": code, "programme_type_name": "Gita Path"}, headers=admin_h), 201)
        assert t["programme_type_code"] == code and t["allowed_organizer_type_codes"] == sorted(
            ["KENDRA", "SAKHA_SANGHA", "SAKHA_ASANA", "ANCHALIKA_SANGHA", "ZILLA_SANGHA", "PATHA_CHAKRA", "MAHILA_SANGHA"])

    def test_the_owner_level_is_configurable(self, client, admin_h, register_org_pk, today):
        """Owner 13-12-2026 (§18): a type can later be restricted, e.g. to the Kendra only - a Sakha cannot organize it then."""
        code = f"T_{uuid4().hex[:6].upper()}"
        t = _ok(client.post(f"{E}/programme-types", json={"programme_type_code": code, "programme_type_name": "Kendra only",
                                                         "allowed_organizer_type_codes": ["KENDRA"]}, headers=admin_h), 201)
        body = {"programme_type_pk": t["programme_type_pk"], "event_name": "X", "organizer_organization_pk": register_org_pk,
                "start_date": (today + timedelta(days=5)).isoformat()}
        r = client.post(E, json=body, headers=admin_h)
        assert r.status_code == 422 and "cannot organize" in r.text

    def test_a_sakha_admin_cannot_configure(self, client, sakha_admin_h):
        r = client.post(f"{E}/programme-types", json={"programme_type_code": "T_NOPE", "programme_type_name": "x"}, headers=sakha_admin_h)
        assert r.status_code == 403

    def test_the_advisory_board_organizes_no_event(self, client, admin_h):
        """§18 item 3, §19: the Advisory Board is never an organizer; its meetings are Governance's."""
        r = client.post(f"{E}/programme-types", json={"programme_type_code": f"T_{uuid4().hex[:6].upper()}", "programme_type_name": "x",
                                                     "allowed_organizer_type_codes": ["KENDRA", "ADVISORY_BOARD"]}, headers=admin_h)
        assert r.status_code == 422 and "organizes no event" in r.text

    def test_every_seeded_type_s_organizers_can_be_changed(self, client, admin_h):
        pk = _type_pk(client, admin_h, "UPBS")
        before = next(t for t in _ok(client.get(f"{E}/programme-types", headers=admin_h)) if t["programme_type_pk"] == pk)
        try:
            r = client.patch(f"{E}/programme-types/{pk}", json={"allowed_organizer_type_codes": ["KENDRA"]}, headers=admin_h)
            assert r.status_code == 200 and r.json()["allowed_organizer_type_codes"] == ["KENDRA"] and "is_system" not in r.json()
        finally:
            # Put UPBS back: every later test in this module creates UPBS events with a Sakha as organizer.
            _ok(client.patch(f"{E}/programme-types/{pk}",
                             json={"allowed_organizer_type_codes": before["allowed_organizer_type_codes"]}, headers=admin_h))


class TestVenues:
    def test_a_venue_gets_its_id_and_is_kept_while_used(self, client, admin_h, register_org_pk, today):
        v = _venue(client, admin_h, "Kendra Hall")
        assert v["location_id"].startswith("VEN")
        _event(client, admin_h, register_org_pk, today + timedelta(days=20), venue=False, event_location_pk=v["event_location_pk"])
        r = client.delete(f"{E}/venues/{v['event_location_pk']}", headers=admin_h)
        assert r.status_code == 409 and "still use this venue" in r.text

    def test_bad_pin_and_link_are_refused(self, client, admin_h):
        assert client.post(f"{E}/venues", json={"location_name": "X", "pin_code": "012345"}, headers=admin_h).status_code == 422
        assert client.post(f"{E}/venues", json={"location_name": "X", "map_link": "http://x"}, headers=admin_h).status_code == 422


class TestTheEventFormOwnerRules:
    """Owner 17-12-2026 (SOL-MOD21-006 §21). Every row these tests make is rolled back with the module's savepoint."""

    @pytest.fixture()
    def with_premises(self, write_conn, register_org_pk, other_org_pk):
        """Both test Sakhas get a premises address (rolled back with the module)."""
        with write_conn.cursor() as cur:
            cur.execute("UPDATE nss.organization SET address_line_1 = COALESCE(address_line_1, 'Test premises') "
                        "WHERE organization_pk = ANY(%s::uuid[])", ([register_org_pk, other_org_pk],))
        return register_org_pk, other_org_pk

    def test_anyone_who_creates_events_adds_a_type_by_name(self, client, sakha_admin_h, plain_member_h):
        name = f"Gita Path {uuid4().hex[:4]}"
        t = _ok(client.post(f"{E}/programme-types/quick", json={"programme_type_name": name}, headers=sakha_admin_h), 201)
        assert t["programme_type_name"] == name and t["programme_type_code"].startswith("GITA_PATH_") and t["status"] == "ACTIVE"
        # NSS-wide: everyone sees it next time
        assert name in {x["programme_type_name"] for x in _ok(client.get(f"{E}/programme-types", headers=plain_member_h))}
        again = client.post(f"{E}/programme-types/quick", json={"programme_type_name": name.upper()}, headers=sakha_admin_h)
        assert again.status_code == 409 and "already in the list" in again.text
        assert client.post(f"{E}/programme-types/quick", json={"programme_type_name": "X"}, headers=plain_member_h).status_code == 403

    def test_the_reference_gives_the_own_organizers_and_the_standing_venues(self, client, sakha_admin_h, register_org_pk):
        ref = _ok(client.get(f"{E}/reference", headers=sakha_admin_h))
        assert [o["organization_pk"] for o in ref["own_organizers"]] == [register_org_pk]
        assert {v["location_name"] for v in ref["fixed_venues"]} == {"Satsikhya Mandira, Bhubaneswar", "Smruti Mandira, Puri"}
        assert all(v["address"] for v in ref["fixed_venues"])                     # read from the organization

    def test_own_premises_and_another_sakha_as_venue(self, client, sakha_admin_h, with_premises, today):
        own, other = with_premises
        e = _event(client, sakha_admin_h, own, today + timedelta(days=15), venue=False, venue_organization_pk=own)
        assert e["location_organization_pk"] == own and e["location_address"]                 # the organization's address, read live
        again = _event(client, sakha_admin_h, own, today + timedelta(days=16), venue=False, venue_organization_pk=own)
        assert again["event_location_pk"] == e["event_location_pk"]               # one premises venue per organization
        moved = _ok(client.patch(f"{E}/{e['event_pk']}", json={"venue_organization_pk": other}, headers=sakha_admin_h))
        assert moved["location_organization_pk"] == other
        found = _ok(client.get(f"{E}/venue-sakhas", params={"q": moved["location_name"][:4]}, headers=sakha_admin_h))
        assert other in {s["organization_pk"] for s in found}
        # the venue list shows other places only, and a premises venue is not edited there
        assert e["event_location_pk"] not in {v["event_location_pk"] for v in _ok(client.get(f"{E}/venues", headers=sakha_admin_h))}
        r = client.patch(f"{E}/venues/{e['event_location_pk']}", json={"location_name": "X"}, headers=sakha_admin_h)
        assert r.status_code == 422 and "premises" in r.text

    def test_one_venue_only(self, client, sakha_admin_h, with_premises, today):
        own, _ = with_premises
        body = {"programme_type_pk": _type_pk(client, sakha_admin_h), "event_name": "Both", "start_date": (today + timedelta(days=9)).isoformat(),
                "event_location_pk": _venue(client, sakha_admin_h)["event_location_pk"], "venue_organization_pk": own}
        r = client.post(E, json=body, headers=sakha_admin_h)
        assert r.status_code == 422 and "not both" in r.text

    def test_an_organization_without_premises_is_no_venue(self, client, sakha_admin_h, write_conn, register_org_pk, today):
        with write_conn.cursor() as cur:
            cur.execute("SELECT address_line_1 FROM nss.organization WHERE organization_pk = %s", (register_org_pk,))
            before = cur.fetchone()[0]
            cur.execute("UPDATE nss.organization SET address_line_1 = NULL WHERE organization_pk = %s", (register_org_pk,))
        try:
            body = {"programme_type_pk": _type_pk(client, sakha_admin_h), "event_name": "Nowhere",
                    "start_date": (today + timedelta(days=9)).isoformat(), "venue_organization_pk": register_org_pk}
            r = client.post(E, json=body, headers=sakha_admin_h)
            assert r.status_code == 422 and "no premises address" in r.text
        finally:
            with write_conn.cursor() as cur:                          # put the Sakha's address back for the rest of the module
                cur.execute("UPDATE nss.organization SET address_line_1 = %s WHERE organization_pk = %s", (before, register_org_pk))


# ═══════════════════════════════════════════════════════════════════════
# Events: create, scope, lifecycle
# ═══════════════════════════════════════════════════════════════════════

class TestCreateAndScope:
    def test_a_draft_with_its_days_and_participant_types(self, client, sakha_admin_h, register_org_pk, today):
        e = _event(client, sakha_admin_h, register_org_pk, today + timedelta(days=10), days=3)
        assert e["event_id"].startswith("EVT") and e["status"] == "DRAFT"
        assert [d["day_number"] for d in e["days"]] == [1, 2, 3]
        assert {p["code"] for p in e["participant_types"]} == {"PARTICIPANT", "GUEST"}
        hist = _ok(client.get(f"{E}/{e['event_pk']}/history", headers=sakha_admin_h))
        assert [h["action"] for h in hist] == ["CREATED"]

    def test_a_sakha_admin_cannot_organize_for_another_sakha(self, client, sakha_admin_h, other_org_pk, today):
        body = {"programme_type_pk": _type_pk(client, sakha_admin_h), "event_name": "X", "organizer_organization_pk": other_org_pk,
                "start_date": (today + timedelta(days=5)).isoformat()}
        r = client.post(E, json=body, headers=sakha_admin_h)
        assert r.status_code == 403 and r.json()["detail"] == "You can only organize events for this organization within your admin scope."

    def test_an_organization_outside_decision_6_does_not_organize(self, client, admin_h, write_conn, today):
        org = _org_of_type(write_conn, "NILACHALA_KUTIRA")             # seeded; not an organizer (decision #6)
        body = {"programme_type_pk": _type_pk(client, admin_h), "event_name": "X", "organizer_organization_pk": org,
                "start_date": (today + timedelta(days=5)).isoformat()}
        r = client.post(E, json=body, headers=admin_h)
        assert r.status_code == 422 and "cannot organize" in r.text

    def test_sixty_days_at_most(self, client, admin_h, register_org_pk, today):
        r = client.post(E, json={"programme_type_pk": _type_pk(client, admin_h), "event_name": "Long", "organizer_organization_pk": register_org_pk,
                                 "start_date": today.isoformat(), "end_date": (today + timedelta(days=60)).isoformat()}, headers=admin_h)
        assert r.status_code == 422 and "60 days" in r.text

    def test_the_admin_list_is_scoped(self, client, sakha_admin_h, other_admin_h, register_org_pk, today):
        e = _event(client, sakha_admin_h, register_org_pk, today + timedelta(days=12))
        mine = {i["event_pk"] for i in _ok(client.get(E, params={"page_size": 100}, headers=sakha_admin_h))["items"]}
        theirs = {i["event_pk"] for i in _ok(client.get(E, params={"page_size": 100}, headers=other_admin_h))["items"]}
        assert e["event_pk"] in mine and e["event_pk"] not in theirs
        assert client.get(f"{E}/{e['event_pk']}", headers=other_admin_h).status_code == 403

    def test_a_draft_is_hidden_from_members(self, client, admin_h, plain_member_h, register_org_pk, today):
        e = _event(client, admin_h, register_org_pk, today + timedelta(days=9))
        assert client.get(f"{E}/published/{e['event_pk']}", headers=plain_member_h).status_code == 404
        listed = {i["event_pk"] for i in _ok(client.get(f"{E}/published", params={"page_size": 100}, headers=plain_member_h))["items"]}
        assert e["event_pk"] not in listed


class TestDefaultOrganizer:
    """Owner 13-12-2026 (§18): the admin creating an event has their own organization selected as organizer."""

    def _create(self, client, h, today, code="UPBS"):
        body = {"programme_type_pk": _type_pk(client, h, code), "event_name": f"Own {uuid4().hex[:6]}",
                "start_date": (today + timedelta(days=6)).isoformat()}
        return client.post(E, json=body, headers=h)

    def test_a_sakha_admin_gets_their_sakha(self, client, sakha_admin_h, register_org_pk, today):
        assert _ok(client.get(f"{E}/reference", headers=sakha_admin_h))["default_organizer"]["organization_pk"] == register_org_pk
        assert _ok(self._create(client, sakha_admin_h, today), 201)["organizer_organization_pk"] == register_org_pk

    def test_the_administrator_gets_the_kendra(self, client, admin_h, write_conn, today):
        kendra = _org_of_type(write_conn, "KENDRA")
        assert _ok(self._create(client, admin_h, today), 201)["organizer_organization_pk"] == kendra

    def test_the_advisory_board_is_never_the_default(self, client, ab_h):
        assert _ok(client.get(f"{E}/reference", headers=ab_h))["default_organizer"] is None

    def test_a_member_has_no_default(self, client, plain_member_h):
        assert _ok(client.get(f"{E}/reference", headers=plain_member_h))["default_organizer"] is None

    def test_no_single_organization_asks_to_choose(self, client, admin_h, write_conn, register_org_pk, today):
        """Someone whose scope names two organizations (here: the NSS-wide Administrator who is also a Sakha admin) chooses."""
        both = _with_sevi_pk(write_conn, _create_admin_with_scope(write_conn, role_code="NSS_ERP_ADMIN", scope_level="NSS-WIDE", organization_pk=None))
        cur = write_conn.cursor()
        cur.execute("SELECT user_account_pk FROM nss.user_account ua JOIN nss.person p ON p.person_pk = ua.person_pk WHERE p.person_pk = %s",
                    (both["person_pk"],))
        account = cur.fetchone()[0]
        cur.execute("SELECT role_master_pk FROM nss.role_master WHERE role_code = 'NSS_ERP_SAKHA_ADMIN'")
        role = cur.fetchone()[0]
        cur.execute("INSERT INTO nss.user_role (user_account_pk, role_master_pk) VALUES (%s, %s) RETURNING user_role_pk", (account, role))
        cur.execute("INSERT INTO nss.admin_scope (user_role_pk, scope_level, organization_pk) VALUES (%s, 'SAKHA', %s)",
                    (cur.fetchone()[0], register_org_pk))
        h = _login_headers(client, both["sangha_sevi_id"], both["password"])
        r = self._create(client, h, today)
        assert r.status_code == 422 and "Choose the organizer" in r.text


class TestLifecycle:
    def test_publish_needs_a_venue(self, client, admin_h, register_org_pk, today):
        e = _event(client, admin_h, register_org_pk, today + timedelta(days=8), venue=False)
        r = client.post(f"{E}/{e['event_pk']}/publish", headers=admin_h)
        assert r.status_code == 422 and "venue" in r.text

    def test_published_every_member_sees_it_and_is_notified(self, client, admin_h, visitor_h, register_org_pk, today):
        _ok(client.post(f"{E}/notices/seen", headers=visitor_h), 204)
        e = _published(client, admin_h, register_org_pk, today + timedelta(days=8))
        assert e["status"] == "PUBLISHED"
        listed = {i["event_pk"] for i in _ok(client.get(f"{E}/published", params={"page_size": 100}, headers=visitor_h))["items"]}
        assert e["event_pk"] in listed                                   # another Sakha's member sees it (decision #15)
        notes = _ok(client.get(f"{E}/notices", headers=visitor_h))
        assert any(n["event_pk"] == e["event_pk"] and n["kind"] == "PUBLISHED" and n["unseen"] for n in notes["items"])
        assert notes["unseen_count"] >= 1
        _ok(client.post(f"{E}/notices/seen", headers=visitor_h), 204)
        assert _ok(client.get(f"{E}/notices", headers=visitor_h))["unseen_count"] == 0

    def test_an_event_starting_today_is_active_at_once(self, client, admin_h, register_org_pk, today):
        e = _published(client, admin_h, register_org_pk, today, days=1)
        assert e["status"] == "ACTIVE"
        assert [h["action"] for h in _ok(client.get(f"{E}/{e['event_pk']}/history", headers=admin_h))][-2:] == ["PUBLISHED", "STARTED"]

    def test_once_published_dates_move_only_by_reschedule(self, client, admin_h, register_org_pk, today):
        e = _published(client, admin_h, register_org_pk, today + timedelta(days=8))
        r = client.patch(f"{E}/{e['event_pk']}", json={"start_date": (today + timedelta(days=9)).isoformat()}, headers=admin_h)
        assert r.status_code == 422 and "Reschedule" in r.text
        assert _ok(client.patch(f"{E}/{e['event_pk']}", json={"event_name": "Renamed"}, headers=admin_h))["event_name"] == "Renamed"

    def test_reschedule_keeps_the_old_dates_and_notifies(self, client, admin_h, visitor_h, register_org_pk, today):
        e = _published(client, admin_h, register_org_pk, today, days=1)                       # ACTIVE
        new_start = today + timedelta(days=14)
        r = _ok(client.post(f"{E}/{e['event_pk']}/reschedule", json={"start_date": new_start.isoformat(), "reason": "Rain"}, headers=admin_h))
        assert r["status"] == "PUBLISHED" and r["start_date"] == new_start.isoformat() and len(r["days"]) == 1
        last = _ok(client.get(f"{E}/{e['event_pk']}/history", headers=admin_h))[-1]
        assert last["action"] == "RESCHEDULED" and last["reason"] == "Rain" and last["old_values"]["start_date"] == today.isoformat()
        assert any(n["event_pk"] == e["event_pk"] and n["kind"] == "RESCHEDULED" for n in _ok(client.get(f"{E}/notices", headers=visitor_h))["items"])

    def test_reschedule_needs_a_reason(self, client, admin_h, register_org_pk, today):
        e = _published(client, admin_h, register_org_pk, today + timedelta(days=8))
        r = client.post(f"{E}/{e['event_pk']}/reschedule", json={"start_date": (today + timedelta(days=9)).isoformat()}, headers=admin_h)
        assert r.status_code == 422

    def test_cancel_is_final_and_correct_fixes_the_text(self, client, admin_h, register_org_pk, today):
        e = _published(client, admin_h, register_org_pk, today + timedelta(days=8))
        assert client.post(f"{E}/{e['event_pk']}/cancel", json={}, headers=admin_h).status_code == 422          # reason required
        c = _ok(client.post(f"{E}/{e['event_pk']}/cancel", json={"reason": "Venue flooded"}, headers=admin_h))
        assert c["status"] == "CANCELLED" and c["cancellation_reason"] == "Venue flooded"
        assert client.post(f"{E}/{e['event_pk']}/publish", headers=admin_h).status_code == 422                  # no reopening
        assert client.patch(f"{E}/{e['event_pk']}", json={"event_name": "x"}, headers=admin_h).status_code == 422
        fixed = _ok(client.post(f"{E}/{e['event_pk']}/correct", json={"description": "Corrected text", "reason": "Typo"}, headers=admin_h))
        assert fixed["description"] == "Corrected text" and fixed["status"] == "CANCELLED"

    def test_complete_on_or_after_the_last_day(self, client, admin_h, register_org_pk, today):
        later = _published(client, admin_h, register_org_pk, today, days=3)                   # ACTIVE, ends in 2 days
        r = client.post(f"{E}/{later['event_pk']}/complete", headers=admin_h)
        assert r.status_code == 422 and "last day" in r.text
        done = _published(client, admin_h, register_org_pk, today, days=1)
        assert _ok(client.post(f"{E}/{done['event_pk']}/complete", headers=admin_h))["status"] == "COMPLETED"

    def test_copy_for_next_year(self, client, admin_h, register_org_pk, today):
        src = _event(client, admin_h, register_org_pk, today + timedelta(days=8), days=2)
        _ok(client.post(f"{E}/{src['event_pk']}/sessions",
                        json={"session_name": "Morning", "event_day_pk": src["days"][1]["event_day_pk"], "start_time": "06:00", "end_time": "08:00"},
                        headers=admin_h), 201)
        start = today + timedelta(days=373)
        copy = _ok(client.post(f"{E}/{src['event_pk']}/copy", json={"start_date": start.isoformat(),
                                                                   "end_date": (start + timedelta(days=1)).isoformat()}, headers=admin_h), 201)
        assert copy["status"] == "DRAFT" and copy["copied_from_event_id"] == src["event_id"] and copy["event_id"] != src["event_id"]
        assert copy["sessions"][0]["day_date"] == (start + timedelta(days=1)).isoformat()          # day 2 stays day 2
        assert copy["registered_count"] == 0


class TestDaysAndSessions:
    def test_a_day_venue_and_a_session(self, client, admin_h, register_org_pk, today):
        e = _event(client, admin_h, register_org_pk, today + timedelta(days=8), days=2)
        v = _venue(client, admin_h)
        d = _ok(client.patch(f"{E}/{e['event_pk']}/days/{e['days'][0]['event_day_pk']}", json={"event_location_pk": v["event_location_pk"]},
                             headers=admin_h))
        assert d["days"][0]["location_name"] == v["location_name"]
        bad = client.post(f"{E}/{e['event_pk']}/sessions", json={"session_name": "S", "start_time": "10:00", "end_time": "09:00"}, headers=admin_h)
        assert bad.status_code == 422
        s = _ok(client.post(f"{E}/{e['event_pk']}/sessions", json={"session_name": "Satsang"}, headers=admin_h), 201)
        session_pk = s["sessions"][0]["event_session_pk"]
        assert _ok(client.delete(f"{E}/{e['event_pk']}/sessions/{session_pk}", headers=admin_h))["sessions"] == []


# ═══════════════════════════════════════════════════════════════════════
# Registration
# ═══════════════════════════════════════════════════════════════════════

class TestRegistration:
    def test_a_member_of_another_sakha_registers(self, client, admin_h, visitor_h, register_org_pk, today):
        e = _published(client, admin_h, register_org_pk, today + timedelta(days=8))
        reg = _ok(client.post(f"{E}/published/{e['event_pk']}/register", json={"participant_type_code": "GUEST"}, headers=visitor_h), 201)
        assert reg["status"] == "REGISTERED" and reg["participant_type_code"] == "PARTICIPANT"        # every member is a participant (§20.1)
        again = client.post(f"{E}/published/{e['event_pk']}/register", json={"participant_type_code": "GUEST"}, headers=visitor_h)
        assert again.status_code == 409
        detail = _ok(client.get(f"{E}/published/{e['event_pk']}", headers=visitor_h))
        assert detail["my_registration"]["status"] == "REGISTERED" and detail["registration_problem"] == "You are already registered."
        regs = _ok(client.get(f"{E}/{e['event_pk']}/registrations", headers=admin_h))
        assert regs["counts"]["REGISTERED"] == 1

    def test_no_participant_type_is_asked(self, client, admin_h, visitor_h, register_org_pk, today):
        e = _published(client, admin_h, register_org_pk, today + timedelta(days=8), participant_type_codes=[])
        reg = _ok(client.post(f"{E}/published/{e['event_pk']}/register", json={}, headers=visitor_h), 201)
        assert reg["participant_type_code"] == "PARTICIPANT"

    def test_not_when_registration_is_closed(self, client, admin_h, visitor_h, register_org_pk, today):
        e = _published(client, admin_h, register_org_pk, today + timedelta(days=8), registration_open=False)
        r = client.post(f"{E}/published/{e['event_pk']}/register", json={"participant_type_code": "GUEST"}, headers=visitor_h)
        assert r.status_code == 422 and "not open" in r.text

    def test_cancel_own_and_register_again(self, client, admin_h, visitor_h, register_org_pk, today):
        e = _published(client, admin_h, register_org_pk, today + timedelta(days=8))
        reg = _ok(client.post(f"{E}/published/{e['event_pk']}/register", json={"participant_type_code": "PARTICIPANT"}, headers=visitor_h), 201)
        gone = _ok(client.post(f"{E}/my-registrations/{reg['event_registration_pk']}/cancel", json={}, headers=visitor_h))
        assert gone["status"] == "CANCELLED"
        _ok(client.post(f"{E}/published/{e['event_pk']}/register", json={"participant_type_code": "PARTICIPANT"}, headers=visitor_h), 201)

    def test_an_admin_cancels_with_a_reason_and_the_member_is_notified(self, client, admin_h, visitor_h, register_org_pk, today):
        e = _published(client, admin_h, register_org_pk, today + timedelta(days=8))
        reg = _ok(client.post(f"{E}/published/{e['event_pk']}/register", json={"participant_type_code": "GUEST"}, headers=visitor_h), 201)
        assert client.post(f"{E}/registrations/{reg['event_registration_pk']}/cancel", json={}, headers=admin_h).status_code == 422
        _ok(client.post(f"{E}/registrations/{reg['event_registration_pk']}/cancel", json={"reason": "Seats full"}, headers=admin_h))
        notes = _ok(client.get(f"{E}/notices", headers=visitor_h))["items"]
        assert any(n["kind"] == "REGISTRATION_CANCELLED" and n["reason"] == "Seats full" for n in notes)

    def test_another_sakhas_admin_cannot_cancel_it(self, client, admin_h, visitor_h, other_admin_h, register_org_pk, today):
        e = _published(client, admin_h, register_org_pk, today + timedelta(days=8))
        reg = _ok(client.post(f"{E}/published/{e['event_pk']}/register", json={"participant_type_code": "GUEST"}, headers=visitor_h), 201)
        r = client.post(f"{E}/registrations/{reg['event_registration_pk']}/cancel", json={"reason": "Not yours"}, headers=other_admin_h)
        assert r.status_code == 403


class TestPaidRegistration:
    """Owner 13-12-2026: the fee is the collection's fixed amount; a registered member pays it whoever organizes the event;
    the booked payment confirms the registration."""

    def test_a_paid_event_waits_for_its_collection(self, client, admin_h, visitor_h, register_org_pk, today):
        e = _published(client, admin_h, register_org_pk, today + timedelta(days=8), registration_needs_payment=True)
        r = client.post(f"{E}/published/{e['event_pk']}/register", json={"participant_type_code": "GUEST"}, headers=visitor_h)
        assert r.status_code == 422 and "set up payment" in r.text

    def test_a_sakha_admin_without_a_finance_role_cannot_set_it_up(self, client, admin_h, sakha_admin_h, register_org_pk, today):
        e = _published(client, admin_h, register_org_pk, today + timedelta(days=8), registration_needs_payment=True)
        r = client.post(f"{FIN}/events", json={"organization_pk": register_org_pk, "event_pk": e["event_pk"], "collection_account_pk": FAKE_UUID},
                        headers=sakha_admin_h)
        assert r.status_code == 403

    def test_the_collection_belongs_to_the_organizer_and_is_set_up_once(self, client, admin_h, register_org_pk, other_org_pk, mock_gateway,
                                                                        write_conn, today):
        e = _published(client, admin_h, register_org_pk, today + timedelta(days=8), registration_needs_payment=True)
        wrong = make_account(client, admin_h, other_org_pk, mock_gateway)
        r = client.post(f"{FIN}/events", json={"organization_pk": other_org_pk, "event_pk": e["event_pk"], "fixed_amount": "250.00",
                                               "collection_account_pk": wrong["financial_account_pk"]}, headers=admin_h)
        assert r.status_code == 422 and "organized by" in r.text
        acct = make_account(client, admin_h, register_org_pk, mock_gateway)
        body = {"organization_pk": register_org_pk, "event_pk": e["event_pk"], "collection_account_pk": acct["financial_account_pk"],
                "fixed_amount": "250.00"}
        r = client.post(f"{FIN}/events", json=body, headers=admin_h)
        assert r.status_code == 422 and "year sub-scope" in r.text                    # §20.5: link the event's sub-scope first
        assert client.post(f"{FIN}/events", json={**body, "fixed_amount": None}, headers=admin_h).status_code == 422   # a fixed Pranami (§20.4)
        sub = _linked(client, admin_h, write_conn, register_org_pk, e)
        head = _ok(client.post(f"{FIN}/events", json=body, headers=admin_h), 201)
        assert head["head_name"] == e["event_name"]
        assert client.post(f"{FIN}/events", json=body, headers=admin_h).status_code == 409
        detail = _ok(client.get(f"{E}/{e['event_pk']}", headers=admin_h))
        assert detail["collection"]["fixed_amount"] == "250.00"
        assert detail["collection"]["financial_scope_pk"] == sub["financial_scope_pk"]       # the head collects INTO the year sub-scope

    def test_register_pay_and_be_confirmed(self, client, admin_h, visitor_h, register_org_pk, mock_gateway, write_conn, today):
        ensure_open_year_covering_today(write_conn)
        e = _published(client, admin_h, register_org_pk, today + timedelta(days=8), registration_needs_payment=True, planned_income="1000.00")
        _linked(client, admin_h, write_conn, register_org_pk, e)
        acct = make_account(client, admin_h, register_org_pk, mock_gateway)
        head = _ok(client.post(f"{FIN}/events", json={"organization_pk": register_org_pk, "event_pk": e["event_pk"],
                                                       "collection_account_pk": acct["financial_account_pk"], "fixed_amount": "250.00"},
                               headers=admin_h), 201)
        reg = _ok(client.post(f"{E}/published/{e['event_pk']}/register", json={"participant_type_code": "GUEST"}, headers=visitor_h), 201)
        assert reg["status"] == "PENDING_PAYMENT" and reg["fixed_amount"] == "250.00"
        # the visitor's home Sakha is NOT the organizer, yet the event's card is theirs to pay (decision 1, 13-12-2026)
        cards = {c["finance_head_pk"]: c for c in _ok(client.get(f"{FIN}/my-pranami/heads", headers=visitor_h))}
        assert cards[head["finance_head_pk"]]["payable"] is True and cards[head["finance_head_pk"]]["event_name"] == e["event_name"]
        mine = _ok(client.post(f"{FIN}/my-pranami/pay", json={"finance_head_pk": head["finance_head_pk"], "amount": "250.00"}, headers=visitor_h), 201)
        full = _ok(client.get(f"{FIN}/payment-requests/{mine['upi_payment_request_pk']}", headers=admin_h))
        assert pay_request(client, mock_gateway, full).json() == {"outcome": "POSTED"}
        detail = _ok(client.get(f"{E}/published/{e['event_pk']}", headers=visitor_h))
        assert detail["my_registration"]["status"] == "CONFIRMED" and detail["my_registration"]["confirmed_at"]
        assert any(n["kind"] == "REGISTRATION_CONFIRMED" and n["event_pk"] == e["event_pk"] for n in _ok(client.get(f"{E}/notices", headers=visitor_h))["items"])
        # §20.5: the money in is read from Finance, beside the plan; "see the details" lists it under its head
        money = _ok(client.get(f"{E}/{e['event_pk']}", headers=admin_h))["money"]
        assert money["money_in"] == "250.00" and float(money["money_spent"]) == 0
        assert money["planned_income"] == "1000.00"
        detail_money = _ok(client.get(f"{E}/{e['event_pk']}/money", headers=admin_h))
        assert [(h["head_name"], h["total"], len(h["entries"])) for h in detail_money["heads"]] == [(e["event_name"], "250.00", 1)]

    def test_an_unregistered_member_of_another_sakha_gets_no_card(self, client, admin_h, register_org_pk, other_org_pk, mock_gateway, write_conn, today):
        stranger = new_member(write_conn, other_org_pk, "EvtStranger")
        h = _login_headers(client, stranger["sangha_sevi_id"], stranger["password"])
        e = _published(client, admin_h, register_org_pk, today + timedelta(days=8), registration_needs_payment=True)
        _linked(client, admin_h, write_conn, register_org_pk, e)
        acct = make_account(client, admin_h, register_org_pk, mock_gateway)
        head = _ok(client.post(f"{FIN}/events", json={"organization_pk": register_org_pk, "event_pk": e["event_pk"], "fixed_amount": "100.00",
                                                       "collection_account_pk": acct["financial_account_pk"]}, headers=admin_h), 201)
        assert head["finance_head_pk"] not in {c["finance_head_pk"] for c in _ok(client.get(f"{FIN}/my-pranami/heads", headers=h))}

    def test_a_maybe_may_pay_in_advance_and_a_later_yes_is_confirmed_at_once(self, client, admin_h, plain_member_h, register_org_pk,
                                                                             mock_gateway, write_conn, today):
        """§20.2.4: a member of the organizing body who answers Maybe may pay the fixed Pranami in advance; answering Yes later registers
        them already CONFIRMED."""
        ensure_open_year_covering_today(write_conn)
        e = _published(client, admin_h, register_org_pk, today + timedelta(days=8), registration_needs_payment=True)
        _linked(client, admin_h, write_conn, register_org_pk, e)
        acct = make_account(client, admin_h, register_org_pk, mock_gateway)
        head = _ok(client.post(f"{FIN}/events", json={"organization_pk": register_org_pk, "event_pk": e["event_pk"], "fixed_amount": "150.00",
                                                       "collection_account_pk": acct["financial_account_pk"]}, headers=admin_h), 201)
        _ok(client.put(f"{E}/published/{e['event_pk']}/answer", json={"answer": "MAYBE"}, headers=plain_member_h))
        cards = {c["finance_head_pk"]: c for c in _ok(client.get(f"{FIN}/my-pranami/heads", headers=plain_member_h))}
        assert cards[head["finance_head_pk"]]["payable"] is True
        mine = _ok(client.post(f"{FIN}/my-pranami/pay", json={"finance_head_pk": head["finance_head_pk"], "amount": "150.00"},
                               headers=plain_member_h), 201)
        full = _ok(client.get(f"{FIN}/payment-requests/{mine['upi_payment_request_pk']}", headers=admin_h))
        assert pay_request(client, mock_gateway, full).json() == {"outcome": "POSTED"}
        assert _ok(client.get(f"{E}/published/{e['event_pk']}", headers=plain_member_h))["my_registration"] is None      # Maybe is not registered
        detail = _ok(client.put(f"{E}/published/{e['event_pk']}/answer", json={"answer": "YES"}, headers=plain_member_h))
        assert detail["my_answer"] == "YES" and detail["my_registration"]["status"] == "CONFIRMED"


class TestWillYouAttend:
    """§20.2 / §20.3 (owner 15/16-12-2026): the organizing body's members are asked Yes / No / Maybe until the first day; Yes registers;
    expected = Yes + Maybe + registered from outside; no reply is not counted."""

    def test_a_member_of_the_organizing_sakha_is_asked_and_answers(self, client, admin_h, plain_member_h, register_org_pk, today):
        e = _published(client, admin_h, register_org_pk, today + timedelta(days=9))
        seen = _ok(client.get(f"{E}/published/{e['event_pk']}", headers=plain_member_h))
        assert seen["asked"] is True and seen["my_answer"] is None and seen["answer_problem"] is None
        notes = _ok(client.get(f"{E}/notices", headers=plain_member_h))
        assert any(n["kind"] == "ATTENDANCE_QUESTION" and n["event_pk"] == e["event_pk"] for n in notes["items"])
        maybe = _ok(client.put(f"{E}/published/{e['event_pk']}/answer", json={"answer": "MAYBE"}, headers=plain_member_h))
        assert maybe["my_answer"] == "MAYBE" and maybe["my_registration"] is None
        notes = _ok(client.get(f"{E}/notices", headers=plain_member_h))
        assert not any(n["kind"] == "ATTENDANCE_QUESTION" and n["event_pk"] == e["event_pk"] for n in notes["items"])
        yes = _ok(client.put(f"{E}/published/{e['event_pk']}/answer", json={"answer": "YES"}, headers=plain_member_h))
        assert yes["my_registration"]["status"] == "REGISTERED"
        no = _ok(client.put(f"{E}/published/{e['event_pk']}/answer", json={"answer": "NO"}, headers=plain_member_h))
        assert no["my_answer"] == "NO" and no["my_registration"]["status"] == "CANCELLED"
        assert client.put(f"{E}/published/{e['event_pk']}/answer", json={"answer": "PERHAPS"}, headers=plain_member_h).status_code == 422

    def test_a_member_from_outside_is_not_asked_and_registers_instead(self, client, admin_h, visitor_h, register_org_pk, today):
        e = _published(client, admin_h, register_org_pk, today + timedelta(days=9))
        seen = _ok(client.get(f"{E}/published/{e['event_pk']}", headers=visitor_h))
        assert seen["asked"] is False and seen["answer_problem"] is None
        assert client.put(f"{E}/published/{e['event_pk']}/answer", json={"answer": "YES"}, headers=visitor_h).status_code == 403

    def test_the_numbers(self, client, admin_h, plain_member_h, visitor_h, register_org_pk, today):
        e = _published(client, admin_h, register_org_pk, today + timedelta(days=9))
        before = _ok(client.get(f"{E}/{e['event_pk']}", headers=admin_h))["numbers"]
        assert before["asked"] >= 1 and before["expected"] == 0 and before["no_reply"] == before["asked"]
        _ok(client.put(f"{E}/published/{e['event_pk']}/answer", json={"answer": "MAYBE"}, headers=plain_member_h))
        _ok(client.post(f"{E}/published/{e['event_pk']}/register", json={}, headers=visitor_h), 201)
        n = _ok(client.get(f"{E}/{e['event_pk']}", headers=admin_h))["numbers"]
        assert (n["maybe"], n["yes"], n["registered_outside"]) == (1, 0, 1)
        assert n["expected"] == 2 and n["no_reply"] == n["asked"] - 1 and n["present"] == 0
        # owner 18-12-2026: a Maybe is not a registration; the visitor is the one registration, from another Sakha
        assert (n["registered_home"], n["registered"]) == (0, 1)
        _ok(client.put(f"{E}/published/{e['event_pk']}/answer", json={"answer": "YES"}, headers=plain_member_h))   # a Yes registers
        n = _ok(client.get(f"{E}/{e['event_pk']}", headers=admin_h))["numbers"]
        assert (n["registered_home"], n["registered_outside"], n["registered"]) == (1, 1, 2)

    def test_registering_as_a_member_of_the_organizing_body_is_a_yes(self, client, admin_h, plain_member_h, register_org_pk, today):
        e = _published(client, admin_h, register_org_pk, today + timedelta(days=9))
        _ok(client.post(f"{E}/published/{e['event_pk']}/register", json={}, headers=plain_member_h), 201)
        assert _ok(client.get(f"{E}/published/{e['event_pk']}", headers=plain_member_h))["my_answer"] == "YES"

    def test_answers_close_on_the_first_day(self, client, admin_h, plain_member_h, register_org_pk, today):
        e = _published(client, admin_h, register_org_pk, today)                # starts today: ACTIVE at once
        seen = _ok(client.get(f"{E}/published/{e['event_pk']}", headers=plain_member_h))
        assert seen["answer_problem"] == "Answers closed when the event began."
        assert client.put(f"{E}/published/{e['event_pk']}/answer", json={"answer": "YES"}, headers=plain_member_h).status_code == 422


class TestTheEventsMoney:
    """§20.5 / FIN-BR-069: the event names a year sub-scope of its organizer; the event's admin sets it while none is set, afterwards
    only the Treasurer (seat) or a finance administrator changes it; the plan is two totals beside the money read from Finance."""

    def test_the_picker_offers_only_unlinked_year_sub_scopes_of_the_organizer(self, client, admin_h, register_org_pk, write_conn, today):
        sub = _sub_scope(client, admin_h, write_conn, register_org_pk)
        offered = {o["financial_scope_pk"] for o in _ok(client.get(f"{E}/sub-scopes", params={"organization_pk": register_org_pk}, headers=admin_h))}
        assert sub["financial_scope_pk"] in offered and sub["parent_scope_pk"] not in offered
        e = _event(client, admin_h, register_org_pk, today + timedelta(days=9), financial_scope_pk=sub["financial_scope_pk"],
                   planned_income="5000.00", planned_spending="3000.00")
        assert e["money"]["scope"]["financial_scope_pk"] == sub["financial_scope_pk"]
        assert (e["money"]["planned_income"], e["money"]["planned_spending"]) == ("5000.00", "3000.00")
        offered = {o["financial_scope_pk"] for o in _ok(client.get(f"{E}/sub-scopes", params={"organization_pk": register_org_pk}, headers=admin_h))}
        assert sub["financial_scope_pk"] not in offered                              # it now keeps this event's money

    def test_only_a_year_sub_scope_of_the_organizer(self, client, admin_h, register_org_pk, other_org_pk, write_conn, today):
        e = _event(client, admin_h, register_org_pk, today + timedelta(days=9))
        sub = _sub_scope(client, admin_h, write_conn, register_org_pk)
        glob = sub["parent_scope_pk"]
        r = client.put(f"{E}/{e['event_pk']}/finance-link", json={"financial_scope_pk": glob}, headers=admin_h)
        assert r.status_code == 422 and "not a year sub-scope" in r.text
        foreign = _sub_scope(client, admin_h, write_conn, other_org_pk)
        r = client.put(f"{E}/{e['event_pk']}/finance-link", json={"financial_scope_pk": foreign["financial_scope_pk"]}, headers=admin_h)
        assert r.status_code == 422 and "another Sangha" in r.text

    def test_the_event_admin_sets_it_once_and_cannot_change_it(self, client, admin_h, sakha_admin_h, register_org_pk, write_conn, today):
        e = _event(client, sakha_admin_h, register_org_pk, today + timedelta(days=9))
        first, second = _sub_scope(client, admin_h, write_conn, register_org_pk), _sub_scope(client, admin_h, write_conn, register_org_pk)
        _ok(client.put(f"{E}/{e['event_pk']}/finance-link", json={"financial_scope_pk": first["financial_scope_pk"]}, headers=sakha_admin_h))
        r = client.put(f"{E}/{e['event_pk']}/finance-link", json={"financial_scope_pk": second["financial_scope_pk"]}, headers=sakha_admin_h)
        assert r.status_code == 403 and "Treasurer" in r.text
        moved = _ok(client.put(f"{E}/{e['event_pk']}/finance-link", json={"financial_scope_pk": second["financial_scope_pk"]}, headers=admin_h))
        assert moved["money"]["scope"]["financial_scope_pk"] == second["financial_scope_pk"]       # the finance administrator may

    def test_a_sub_scope_sits_under_a_global_scope_and_never_carries_forward(self, client, admin_h, register_org_pk, write_conn):
        sub = _sub_scope(client, admin_h, write_conn, register_org_pk)
        r = client.post(f"{FIN}/scopes", json={"scope_name": "Nested", "scope_type": "EVENT", "organization_pk": register_org_pk,
                                               "financial_year_pk": current_year_pk(write_conn), "parent_scope_pk": sub["financial_scope_pk"],
                                               "activate": True}, headers=admin_h)
        assert r.status_code == 422 and "global scope" in r.text                      # its parent has a year
        r = client.post(f"{FIN}/scopes", json={"scope_name": "No year", "scope_type": "EVENT", "organization_pk": register_org_pk,
                                               "parent_scope_pk": sub["parent_scope_pk"], "activate": True}, headers=admin_h)
        assert r.status_code == 422 and "financial year" in r.text
        r = client.patch(f"{FIN}/scopes/{sub['parent_scope_pk']}", json={"financial_year_pk": current_year_pk(write_conn)}, headers=admin_h)
        assert r.status_code == 422 and "spans years" in r.text


# ═══════════════════════════════════════════════════════════════════════
# Event attendance (Attendance-owned, live like the weekly register)
# ═══════════════════════════════════════════════════════════════════════

class TestEventAttendance:
    def _active_with_marker(self, client, admin_h, write_conn, register_org_pk, today, marker):
        e = _published(client, admin_h, register_org_pk, today, days=2)
        _ok(client.post(f"{E}/{e['event_pk']}/markers", json={"sangha_sevi_pk": _sevi_pk(write_conn, marker)}, headers=admin_h), 201)
        return e

    def test_a_named_marker_from_another_sakha_marks_a_walk_in_per_day_and_whole(self, client, admin_h, write_conn, register_org_pk, today,
                                                                                 visitor, visitor_h, walk_in):
        e = self._active_with_marker(client, admin_h, write_conn, register_org_pk, today, visitor)
        found = _ok(client.get(f"{A}/events/{e['event_pk']}/member-lookup", params={"q": walk_in["sangha_sevi_id"]}, headers=visitor_h))
        assert found[0]["sangha_sevi_id"] == walk_in["sangha_sevi_id"]
        who = found[0]["sangha_sevi_pk"]
        day1 = e["days"][0]["event_day_pk"]
        rows = _ok(client.post(f"{A}/events/{e['event_pk']}/marks",
                               json={"records": [{"sangha_sevi_pk": who, "event_day_pk": day1}, {"sangha_sevi_pk": who}]}, headers=visitor_h))
        assert {r["key"] for r in rows} == {f"{who}|{day1}", f"{who}|WHOLE"} and all(r["is_active"] for r in rows)
        reg = _ok(client.get(f"{A}/events/{e['event_pk']}/register", headers=visitor_h))
        assert reg["can_mark"] is True and len(reg["marks"]) == 2 and reg["registered"] == []      # a walk-in: no registration
        removed = _ok(client.post(f"{A}/events/{e['event_pk']}/marks", json={"records": [{"sangha_sevi_pk": who, "present": False}]}, headers=visitor_h))
        assert removed[0]["is_active"] is False

    def test_someone_not_named_cannot_mark(self, client, admin_h, write_conn, register_org_pk, today, visitor, plain_member_h, walk_in):
        e = self._active_with_marker(client, admin_h, write_conn, register_org_pk, today, visitor)
        r = client.post(f"{A}/events/{e['event_pk']}/marks", json={"records": [{"sangha_sevi_pk": _sevi_pk(write_conn, walk_in)}]},
                        headers=plain_member_h)
        assert r.status_code == 403 and "attendance markers" in r.text

    def test_not_before_the_first_day(self, client, admin_h, write_conn, register_org_pk, today, walk_in):
        e = _published(client, admin_h, register_org_pk, today + timedelta(days=3))
        r = client.post(f"{A}/events/{e['event_pk']}/marks", json={"records": [{"sangha_sevi_pk": _sevi_pk(write_conn, walk_in)}]}, headers=admin_h)
        assert r.status_code == 422 and "first day" in r.text

    def test_the_live_poll_answers_304_until_something_changes(self, client, admin_h, write_conn, register_org_pk, today, walk_in):
        """The weekly register's contract: an unchanged register is a 304; a new mark changes the ETag and is sent. (`since` is
        not asserted here: the whole test session is one database transaction, so a row's NOW()-based version predates any
        clock_timestamp() cursor - in production every request is its own transaction.)"""
        e = _published(client, admin_h, register_org_pk, today, days=1)
        first = client.get(f"{A}/events/{e['event_pk']}/live", headers=admin_h)
        etag = first.headers["ETag"]
        assert first.json()["marked_count"] == 0
        assert client.get(f"{A}/events/{e['event_pk']}/live", headers={**admin_h, "If-None-Match": etag}).status_code == 304
        _ok(client.post(f"{A}/events/{e['event_pk']}/marks", json={"records": [{"sangha_sevi_pk": _sevi_pk(write_conn, walk_in)}]}, headers=admin_h))
        after = client.get(f"{A}/events/{e['event_pk']}/live", headers={**admin_h, "If-None-Match": etag})
        assert after.status_code == 200 and after.headers["ETag"] != etag
        assert after.json()["marked_count"] == 1 and len(after.json()["changed"]) == 1

    def test_a_conflict_asks_first_then_overwrites(self, client, admin_h, write_conn, register_org_pk, today, visitor, visitor_h, walk_in):
        e = self._active_with_marker(client, admin_h, write_conn, register_org_pk, today, visitor)
        who = _sevi_pk(write_conn, walk_in)
        _ok(client.post(f"{A}/events/{e['event_pk']}/marks", json={"records": [{"sangha_sevi_pk": who}]}, headers=admin_h))
        # the visitor saw the member unmarked (expected_version null) and now removes the mark the admin just made
        stale = {"records": [{"sangha_sevi_pk": who, "present": False, "expected_version": None}]}
        r = client.post(f"{A}/events/{e['event_pk']}/marks", json=stale, headers=visitor_h)
        assert r.status_code == 409 and r.json()["detail"]["conflicts"][0]["key"] == f"{who}|WHOLE"
        ok = _ok(client.post(f"{A}/events/{e['event_pk']}/marks", json={**stale, "overwrite_keys": [f"{who}|WHOLE"]}, headers=visitor_h))
        assert ok[0]["is_active"] is False

    def test_a_day_with_attendance_cannot_be_dropped(self, client, admin_h, write_conn, register_org_pk, today, walk_in):
        e = _published(client, admin_h, register_org_pk, today, days=1)
        _ok(client.post(f"{A}/events/{e['event_pk']}/marks",
                        json={"records": [{"sangha_sevi_pk": _sevi_pk(write_conn, walk_in), "event_day_pk": e["days"][0]["event_day_pk"]}]},
                        headers=admin_h))
        later = today + timedelta(days=20)
        r = client.post(f"{E}/{e['event_pk']}/reschedule", json={"start_date": later.isoformat(), "reason": "Moved"}, headers=admin_h)
        assert r.status_code == 422 and "already have attendance" in r.text


# ═══════════════════════════════════════════════════════════════════════
# A meeting is not an event (owner 14-12-2026, SOL-MOD21-006 §19)
# ═══════════════════════════════════════════════════════════════════════

class TestNoMeetingIsAnEvent:
    """Meetings, their minutes and decisions are Governance's (tests/api/test_governance_meetings.py)."""

    def test_there_is_no_meeting_type_and_no_minutes_or_decisions_here(self, client, admin_h, register_org_pk, today):
        codes = {t["programme_type_code"] for t in _ok(client.get(f"{E}/programme-types", params={"include_inactive": True}, headers=admin_h))}
        assert "ADVISORY_BOARD_MEETING" not in codes
        e = _event(client, admin_h, register_org_pk, today + timedelta(days=5))
        assert "is_advisory_board_meeting" not in e
        for path in (f"{E}/{e['event_pk']}/minutes", f"{E}/{e['event_pk']}/decisions"):
            assert client.get(path, headers=admin_h).status_code in (404, 405)
        assert client.get(f"{E}/my-decisions", headers=admin_h).status_code in (404, 405, 422)


# ═══════════════════════════════════════════════════════════════════════
# Festivals (add-only, owner 12-12-2026)
# ═══════════════════════════════════════════════════════════════════════

class TestFestivals:
    def test_an_event_admin_adds_a_festival_and_its_date(self, client, sakha_admin_h, today):
        name = f"Test Utsav {uuid4().hex[:6]}"
        f = _ok(client.post("/api/v1/foundation/festivals", json={"festival_name": name}, headers=sakha_admin_h), 201)
        assert f["is_erp_reference_date"] is False
        r = client.post("/api/v1/foundation/festival-calendar-dates",
                        json={"festival_code": f["festival_code"], "calendar_year": today.year, "observed_date": today.isoformat()}, headers=sakha_admin_h)
        assert r.status_code == 201, r.text
        assert client.post("/api/v1/foundation/festivals", json={"festival_name": name}, headers=sakha_admin_h).status_code == 409

    def test_never_a_festival_that_drives_system_rules(self, client, sakha_admin_h):
        r = client.post("/api/v1/foundation/festival-calendar-dates",
                        json={"festival_code": "DOLA_PURNIMA", "calendar_year": 2199, "observed_date": "2199-03-01"}, headers=sakha_admin_h)
        assert r.status_code == 403 and "drives system rules" in r.text

    def test_correcting_a_date_stays_with_the_calendar_administrator(self, client, sakha_admin_h):
        assert client.patch(f"/api/v1/foundation/festival-calendar-dates/{FAKE_UUID}", json={"is_confirmed": True},
                            headers=sakha_admin_h).status_code == 403



class TestTheMoneySetUpWithTheEvent:
    """Owner 17-12-2026 (SOL-MOD21-006 §22): a finance administrator sets the event's year sub-scope (made under the programme's global
    scope) and its fixed Pranami in the same save. Everything here is rolled back with the module's savepoint."""

    def _body(self, client, h, org, today, **over):
        body = {"programme_type_pk": _type_pk(client, h), "event_name": f"Money {uuid4().hex[:6]}", "organizer_organization_pk": str(org),
                "start_date": (today + timedelta(days=12)).isoformat(), "registration_open": True}
        body.update(over)
        return body

    def test_the_options_for_a_finance_administrator(self, client, admin_h, register_org_pk, write_conn):
        ensure_open_year_covering_today(write_conn)
        o = _ok(client.get(f"{E}/money-options", params={"organization_pk": register_org_pk}, headers=admin_h))
        assert o["finance_admin"] is True and o["can_set_pranami"] is True and o["year_code"] and o["year_problem"] is None

    def test_a_plain_event_admin_sees_no_making_and_is_refused(self, client, sakha_admin_h, register_org_pk, write_conn, today):
        ensure_open_year_covering_today(write_conn)
        o = _ok(client.get(f"{E}/money-options", params={"organization_pk": register_org_pk}, headers=sakha_admin_h))
        assert o["finance_admin"] is False and o["global_scopes"] == [] and o["accounts"] == []
        r = client.post(E, json=self._body(client, sakha_admin_h, register_org_pk, today, create_sub_scope=True), headers=sakha_admin_h)
        assert r.status_code == 403 and "finance administrator" in r.text

    def test_one_save_makes_the_sub_scope_and_the_pranami(self, client, admin_h, register_org_pk, mock_gateway, write_conn, today):
        ensure_open_year_covering_today(write_conn)
        acct = make_account(client, admin_h, register_org_pk, mock_gateway)
        e = _ok(client.post(E, json=self._body(client, admin_h, register_org_pk, today, create_sub_scope=True, pranami_amount="251.00",
                                                pranami_account_pk=acct["financial_account_pk"]), headers=admin_h), 201)
        assert e["registration_needs_payment"] is True
        assert e["money"]["scope"] and e["money"]["scope"]["scope_name"].startswith("UPBS ")         # "<programme> <year>"
        assert e["collection"]["fixed_amount"] == "251.00" and e["collection"]["financial_scope_pk"] == e["money"]["scope"]["financial_scope_pk"]
        # the next UPBS event of the year finds the year's sub-scope taken by this one and says so
        r = client.post(E, json=self._body(client, admin_h, register_org_pk, today, create_sub_scope=True), headers=admin_h)
        assert r.status_code == 409 and "keeps another event" in r.text

    def test_a_refused_pranami_writes_nothing(self, client, admin_h, register_org_pk, write_conn, today):
        ensure_open_year_covering_today(write_conn)
        # A programme type of its own: the earlier test in this class already made this year's sub-scope for UPBS, and a second
        # one for the same year is refused (409) BEFORE the Pranami step this test is about (order-independent since 21-12-2026).
        own_type = _ok(client.post(f"{E}/programme-types/quick", json={"programme_type_name": f"Refusal {uuid4().hex[:6]}"},
                                   headers=admin_h), 201)["programme_type_pk"]
        before = _ok(client.get(E, params={"page_size": 100}, headers=admin_h))["total"]
        r = client.post(E, json=self._body(client, admin_h, register_org_pk, today, create_sub_scope=True, pranami_amount="251.00",
                                           pranami_account_pk=FAKE_UUID, programme_type_pk=own_type), headers=admin_h)
        assert r.status_code in (404, 422)
        assert _ok(client.get(E, params={"page_size": 100}, headers=admin_h))["total"] == before        # all or nothing

    def test_the_pranami_needs_its_sub_scope_and_registration(self, client, admin_h, register_org_pk, today):
        r = client.post(E, json=self._body(client, admin_h, register_org_pk, today, pranami_amount="10", pranami_account_pk=FAKE_UUID),
                        headers=admin_h)
        assert r.status_code == 422 and "choose one or make one" in r.text
