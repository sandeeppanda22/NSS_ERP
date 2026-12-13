"""
NSS ERP — Security tests for Programmes & Events (api/routers/events.py) and event attendance
(api/routers/attendance.py /events/*). SOL-MOD21-006 §3, §7, §11.

  * a route inventory: every route is in exactly one table below (a new route fails the guard until it is placed);
  * anonymous and garbage-token callers get 401 everywhere;
  * a member with no role gets 403 from every EVENT_VIEW / EVENT_MANAGE / EVENT_CONFIGURE route and from the
    Advisory Board minutes and decisions (ids are FAKE_UUID, so a request that got past the gate could only 404 / 422);
  * a read-only holder (NSS_ERP_AUDITOR: EVENT_VIEW) reads but never writes;
  * event attendance: someone who is neither a named marker nor an organizer's admin is refused, with the router's words.
"""

import re
from datetime import timedelta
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
    plain_member,
    plain_member_h,
    register_org_pk,
    sakha_admin,
    sakha_admin_h,
    sakha_pks,
)

pytestmark = pytest.mark.integration

E = "/api/v1/events"
A = "/api/v1/attendance"
U = FAKE_UUID

_EVENT = {"programme_type_pk": U, "event_name": "X", "organizer_organization_pk": U, "start_date": "2030-01-01"}
_REASON = {"reason": "Because"}

# Gated by a PERMISSION dependency (EVENT_VIEW / EVENT_MANAGE / EVENT_CONFIGURE): role-less 403 before any lookup.
READS = [
    ("GET", f"{E}/venues", None),
    ("GET", E, None),
    ("GET", f"{E}/{U}", None),
    ("GET", f"{E}/{U}/history", None),
    ("GET", f"{E}/{U}/registrations", None),
    ("GET", f"{E}/{U}/markers", None),
]
WRITES = [
    ("POST", f"{E}/programme-types", {"programme_type_code": "T_X", "programme_type_name": "X"}),
    ("PATCH", f"{E}/programme-types/{U}", {"programme_type_name": "X"}),
    ("POST", f"{E}/venues", {"location_name": "X"}),
    ("PATCH", f"{E}/venues/{U}", {"location_name": "X"}),
    ("DELETE", f"{E}/venues/{U}", None),
    ("PATCH", f"{E}/decisions/{U}", {"decision_text": "X"}),
    ("POST", f"{E}/decisions/{U}/done", {}),
    ("POST", f"{E}/registrations/{U}/cancel", _REASON),
    ("POST", E, _EVENT),
    ("PATCH", f"{E}/{U}", {"event_name": "X"}),
    ("POST", f"{E}/{U}/publish", None),
    ("POST", f"{E}/{U}/reschedule", {"start_date": "2030-01-02", "reason": "Because"}),
    ("POST", f"{E}/{U}/cancel", _REASON),
    ("POST", f"{E}/{U}/complete", None),
    ("POST", f"{E}/{U}/correct", {"description": "X", "reason": "Because"}),
    ("POST", f"{E}/{U}/copy", {"start_date": "2031-01-01"}),
    ("PATCH", f"{E}/{U}/days/{U}", {"notes": "X"}),
    ("POST", f"{E}/{U}/sessions", {"session_name": "X"}),
    ("PATCH", f"{E}/{U}/sessions/{U}", {"session_name": "X"}),
    ("DELETE", f"{E}/{U}/sessions/{U}", None),
    ("POST", f"{E}/{U}/markers", {"sangha_sevi_pk": U}),
    ("DELETE", f"{E}/{U}/markers/{U}", None),
    ("PUT", f"{E}/{U}/minutes", {"minutes_text": "X", "minutes_recorded_on": "2030-01-01"}),
    ("POST", f"{E}/{U}/decisions", {"decision_text": "X"}),
]
# Login only at the route, refused INSIDE the handler for a role-less member (Advisory Board admins / the Administrator only).
MINUTES = [
    ("GET", f"{E}/{U}/minutes", None),
    ("GET", f"{E}/{U}/decisions", None),
]
# Open to every signed-in member by design (decisions #15, B, A).
LOGIN_ONLY = [
    ("GET", f"{E}/reference", None),
    ("GET", f"{E}/programme-types", None),
    ("GET", f"{E}/published", None),
    ("GET", f"{E}/published/{U}", None),
    ("POST", f"{E}/published/{U}/register", {"participant_type_code": "GUEST"}),
    ("GET", f"{E}/my-registrations", None),
    ("POST", f"{E}/my-registrations/{U}/cancel", {}),
    ("GET", f"{E}/my-marking", None),
    ("GET", f"{E}/notices", None),
    ("POST", f"{E}/notices/seen", None),
    ("GET", f"{E}/my-decisions", None),
]
ALL = READS + WRITES + MINUTES + LOGIN_ONLY
_ids = [f"{m} {p.removeprefix(E) or '/'}" for m, p, _ in ALL]


def _call(client, method, path, body, headers=None):
    return client.request(method, path, json=body, headers=headers or {})


def test_every_route_is_in_one_table():
    from api.routers.events import router

    routes = {(m, re.sub(r"\{[^}]+\}", U, r.path)) for r in router.routes for m in r.methods if m != "HEAD"}
    listed = [(m, p) for m, p, _ in ALL]
    assert len(listed) == len(set(listed)), "a route is listed twice"
    assert routes == set(listed)


class TestAuthentication:
    @pytest.mark.parametrize("method,path,body", ALL, ids=_ids)
    def test_anonymous_is_401(self, method, path, body, anon_client):
        assert _call(anon_client, method, path, body).status_code == 401

    @pytest.mark.parametrize("method,path,body", ALL, ids=_ids)
    def test_garbage_token_is_401(self, method, path, body, anon_client):
        assert _call(anon_client, method, path, body, {"Authorization": "Bearer not.a.jwt"}).status_code == 401


class TestPermissions:
    @pytest.mark.parametrize("method,path,body", READS + WRITES + MINUTES, ids=[f"{m} {p.removeprefix(E) or '/'}" for m, p, _ in READS + WRITES + MINUTES])
    def test_a_member_with_no_role_is_403(self, method, path, body, client, plain_member_h):
        assert _call(client, method, path, body, plain_member_h).status_code == 403

    def test_a_sakha_admin_does_not_see_advisory_board_minutes(self, client, sakha_admin_h):
        r = client.get(f"{E}/{U}/minutes", headers=sakha_admin_h)
        assert r.status_code == 403 and r.json()["detail"] == "Advisory Board minutes and decisions are seen by the Advisory Board's administrators only."


@pytest.fixture(scope="module")
def auditor_h(client, write_conn):
    u = _with_sevi_pk(write_conn, _create_admin_with_scope(write_conn, role_code="NSS_ERP_AUDITOR", scope_level="NSS-WIDE", organization_pk=None))
    return _login_headers(client, u["sangha_sevi_id"], u["password"])


class TestReadOnly:
    def test_the_auditor_reads(self, client, auditor_h):
        assert client.get(E, headers=auditor_h).status_code == 200
        assert client.get(f"{E}/venues", headers=auditor_h).status_code == 200

    @pytest.mark.parametrize("method,path,body", [w for w in WRITES if "/minutes" not in w[1] and "/decisions" not in w[1]],
                             ids=[f"{m} {p.removeprefix(E) or '/'}" for m, p, _ in WRITES if "/minutes" not in p and "/decisions" not in p])
    def test_the_auditor_never_writes(self, method, path, body, client, auditor_h):
        assert _call(client, method, path, body, auditor_h).status_code == 403


class TestEventAttendanceGate:
    """Login only at the route (being a NAMED marker needs no permission); refused inside for anyone else."""

    @pytest.fixture(scope="class")
    def live_event(self, client, admin_h, register_org_pk, write_conn):
        cur = write_conn.cursor()
        cur.execute("SELECT (NOW() AT TIME ZONE 'Asia/Kolkata')::date")
        today = cur.fetchone()[0]
        types = client.get(f"{E}/programme-types", headers=admin_h).json()
        venue = client.post(f"{E}/venues", json={"location_name": f"Hall {uuid4().hex[:6]}"}, headers=admin_h).json()
        e = client.post(E, json={"programme_type_pk": next(t["programme_type_pk"] for t in types if t["programme_type_code"] == "UPBS"),
                                 "event_name": "Gate test", "organizer_organization_pk": register_org_pk,
                                 "start_date": today.isoformat(), "end_date": (today + timedelta(days=1)).isoformat(),
                                 "event_location_pk": venue["event_location_pk"]}, headers=admin_h).json()
        assert client.post(f"{E}/{e['event_pk']}/publish", headers=admin_h).status_code == 200
        return e

    @pytest.mark.parametrize("method,suffix,body", [
        ("GET", "register", None), ("GET", "live", None), ("GET", "member-lookup?q=ab", None),
    ])
    def test_watching_is_for_markers_and_admins(self, method, suffix, body, client, plain_member_h, live_event):
        r = _call(client, method, f"{A}/events/{live_event['event_pk']}/{suffix}", body, plain_member_h)
        assert r.status_code == 403

    def test_marking_is_for_markers_and_admins(self, client, plain_member_h, live_event, plain_member, write_conn):
        who = _with_sevi_pk(write_conn, plain_member)["sangha_sevi_pk"]
        r = client.post(f"{A}/events/{live_event['event_pk']}/marks", json={"records": [{"sangha_sevi_pk": who}]}, headers=plain_member_h)
        assert r.status_code == 403
        assert r.json()["detail"] == "Only this event's attendance markers and its organizer's admins can mark attendance."

    def test_a_sakha_admin_of_the_organizer_may_watch(self, client, sakha_admin_h, live_event):
        assert client.get(f"{A}/events/{live_event['event_pk']}/register", headers=sakha_admin_h).status_code == 200
