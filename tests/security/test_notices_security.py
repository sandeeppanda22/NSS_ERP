"""
NSS ERP - Notice board routes: every one needs a login (401 without a token), and the route list is exactly the documented one
(owner request 2026-12-21). DB-free: runs with --noconftest.
"""
import pytest
from fastapi.testclient import TestClient

from api.main import app

B = "/api/v1/notices"
U = "00000000-0000-0000-0000-000000000001"
ROUTES = [
    ("GET", B), ("GET", f"{B}/unseen-count"), ("POST", f"{B}/seen"),
    ("GET", f"{B}/manage"), ("GET", f"{B}/manage/reference"), ("GET", f"{B}/manage/organizations"),
    ("GET", f"{B}/{U}"), ("GET", f"{B}/{U}/attachments/{U}"), ("POST", f"{B}/{U}/seen"),
    ("POST", B), ("PATCH", f"{B}/{U}"), ("POST", f"{B}/{U}/pin"), ("POST", f"{B}/{U}/unpin"), ("POST", f"{B}/{U}/archive"),
    ("POST", f"{B}/{U}/attachments"), ("DELETE", f"{B}/{U}/attachments/{U}"),
]


def test_the_route_list_is_the_documented_one():
    registered = {(m, r.path) for r in app.routes if getattr(r, "methods", None) and r.path.startswith(B) for m in r.methods if m != "HEAD"}
    assert len(registered) == len(ROUTES) == 16


@pytest.mark.parametrize("method,path", ROUTES)
def test_every_route_needs_a_login(method, path):
    r = TestClient(app).request(method, path, json={})
    assert r.status_code == 401, (method, path, r.status_code)
