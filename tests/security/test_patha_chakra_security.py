"""
NSS ERP — Patha Chakra routes: every one needs a login (401 without a token), and the route list is exactly the documented one
(owner 20-12-2026; ORG-BR-110..120). DB-free: runs with --noconftest.
"""
import pytest
from fastapi.testclient import TestClient

from api.main import app

B = "/api/v1/patha-chakra"
U = "00000000-0000-0000-0000-000000000001"
ROUTES = [
    ("GET", f"{B}/my"), ("GET", f"{B}/member-lookup?sangha_sevi_id=SS1"), ("GET", f"{B}/member-search?q=Sam"),
    ("POST", f"{B}/applications"), ("GET", f"{B}/applications"), ("GET", f"{B}/applications/{U}"),
    ("PATCH", f"{B}/applications/{U}"), ("POST", f"{B}/applications/{U}/answer"), ("POST", f"{B}/applications/{U}/send"),
    ("POST", f"{B}/applications/{U}/withdraw"), ("POST", f"{B}/applications/{U}/decide"),
    ("GET", f"{B}/{U}"), ("POST", f"{B}/{U}/members"), ("POST", f"{B}/{U}/reactivation"),
    ("POST", f"{B}/members/{U}/answer"), ("POST", f"{B}/members/{U}/leave"), ("POST", f"{B}/members/{U}/remove"),
]


def test_the_route_list_is_the_documented_one():
    registered = {(m, r.path) for r in app.routes if getattr(r, "methods", None) and r.path.startswith(B) for m in r.methods if m != "HEAD"}
    assert len(registered) == len(ROUTES) == 17


@pytest.mark.parametrize("method,path", ROUTES)
def test_every_route_needs_a_login(method, path):
    r = TestClient(app).request(method, path, json={})
    assert r.status_code == 401, (method, path, r.status_code)
