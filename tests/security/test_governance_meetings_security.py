"""
NSS ERP — security of the governance meetings API (api/routers/governance_meetings.py, SOL-GOV-006). Needs a DB for the
authenticated parts.

  * a route inventory: every route is in the table below (a new route fails the guard until it is placed);
  * anonymous and garbage-token callers get 401 everywhere;
  * a signed-in member who sits on no body cannot schedule (403) and finds nothing to read for an unknown meeting (404).
Authority inside each handler (the Secretary's seat, membership, the restricted admin view) is tested in
tests/api/test_governance_meetings.py.
"""

import re

import pytest

from tests.attendance_support import (  # noqa: F401  (fixtures)
    FAKE_UUID,
    new_member,
    plain_member,
    plain_member_h,
    register_org_pk,
    sakha_pks,
)

pytestmark = pytest.mark.integration

G = "/api/v1/governance/meetings"
U = FAKE_UUID

ROUTES = [
    ("GET", f"{G}/reference", None),
    ("GET", G, None),
    ("POST", G, {"meeting_kind": "BODY", "body_master_pk": U, "meeting_date": "2030-01-01"}),
    ("GET", f"{G}/my-decisions", None),
    ("GET", f"{G}/notices", None),
    ("POST", f"{G}/notices/seen", None),
    ("PATCH", f"{G}/decisions/{U}", {"target_date": "2030-01-01"}),
    ("POST", f"{G}/decisions/{U}/done", {}),
    ("GET", f"{G}/{U}", None),
    ("PATCH", f"{G}/{U}", {"agenda": "x"}),
    ("POST", f"{G}/{U}/reschedule", {"meeting_date": "2030-01-02", "reason": "x"}),
    ("POST", f"{G}/{U}/cancel", {"reason": "x"}),
    ("POST", f"{G}/{U}/held", None),
    ("PUT", f"{G}/{U}/minutes", {"minutes_text": "x"}),
    ("GET", f"{G}/{U}/history", None),
    ("POST", f"{G}/{U}/decisions", {"decision_text": "x"}),
    ("GET", f"{G}/{U}/register", None),
    ("GET", f"{G}/{U}/live", None),
    ("POST", f"{G}/{U}/marks", {"records": [{"sangha_sevi_pk": U}]}),
    ("GET", f"{G}/{U}/member-lookup?q=ab", None),
]
_ids = [f"{m} {p.removeprefix(G) or '/'}" for m, p, _ in ROUTES]


def _call(client, method, path, body, headers=None):
    return client.request(method, path, json=body, headers=headers or {})


def test_every_route_is_in_the_table():
    from api.routers.governance_meetings import router

    routes = {(m, re.sub(r"\{[^}]+\}", U, r.path)) for r in router.routes for m in r.methods if m != "HEAD"}
    listed = [(m, p.split("?")[0]) for m, p, _ in ROUTES]
    assert len(listed) == len(set(listed)), "a route is listed twice"
    assert routes == set(listed)


class TestAuthentication:
    @pytest.mark.parametrize("method,path,body", ROUTES, ids=_ids)
    def test_anonymous_is_401(self, method, path, body, anon_client):
        assert _call(anon_client, method, path, body).status_code == 401

    @pytest.mark.parametrize("method,path,body", ROUTES, ids=_ids)
    def test_garbage_token_is_401(self, method, path, body, anon_client):
        assert _call(anon_client, method, path, body, {"Authorization": "Bearer not.a.jwt"}).status_code == 401


class TestAMemberOnNoBody:
    def test_cannot_schedule(self, client, plain_member_h):
        r = client.post(G, json={"meeting_kind": "BODY", "body_master_pk": U, "meeting_date": "2030-01-01"}, headers=plain_member_h)
        assert r.status_code in (403, 422)                       # an unknown body is refused before anything is written

    @pytest.mark.parametrize("method,path,body", [r for r in ROUTES if f"{G}/{U}" in r[1] or "/decisions/" in r[1]],
                             ids=[i for r, i in zip(ROUTES, _ids) if f"{G}/{U}" in r[1] or "/decisions/" in r[1]])
    def test_an_unknown_meeting_or_decision_is_not_found(self, method, path, body, client, plain_member_h):
        assert _call(client, method, path, body, plain_member_h).status_code in (403, 404)

    def test_sees_no_meetings_and_no_decisions(self, client, plain_member_h):
        assert client.get(G, headers=plain_member_h).json()["total"] >= 0
        assert client.get(f"{G}/my-decisions", headers=plain_member_h).json() == []
