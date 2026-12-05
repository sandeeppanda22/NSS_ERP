"""
Security matrix for the in-app User Guide (GET /api/v1/guide and the /guide page).

The guide describes access; it never grants any. The gates:
* the API: login only (no module permission), and the ADMIN part is filtered on the
  server, so a member who calls the API directly still gets no admin text;
* the /guide page is static HTML with no data in it; the data comes only from the API.
"""

import pytest

from tests.api.test_family_ownership import (  # noqa: F401  (fixtures)
    make_roleless_member,
    sakha_pk,
)

pytestmark = pytest.mark.integration

URL = "/api/v1/guide"


def test_matrix_covers_every_guide_endpoint():
    """The guide router has exactly one route; a new one must get a gate assertion here."""
    from api.main import app

    routes = {(m, r.path) for r in app.routes if getattr(r, "path", "").startswith("/api/v1/guide")
              for m in r.methods if m != "HEAD"}
    assert routes == {("GET", URL)}


def test_guide_page_is_served_without_data(anon_client):
    r = anon_client.get("/guide")
    assert r.status_code == 200
    assert "text/html" in r.headers.get("content-type", "")
    # The page carries no guide text: that comes only from the API, after sign-in.
    assert "Signing in for the first time" not in r.text


@pytest.mark.parametrize("header", ["Bearer", "Bearer garbage", "Basic abc"])
def test_bad_credentials_are_rejected(anon_client, header):
    assert anon_client.get(URL, headers={"Authorization": header}).status_code in (401, 403)


def test_member_never_receives_admin_text(make_roleless_member, sakha_pk):
    member = make_roleless_member(sakha_pk)
    body = member["client"].get(URL).json()
    assert body["admin_topics"] == []
    assert body["admin_faqs"] == []
    assert body["show_admin_guide"] is False


def test_reply_has_only_the_documented_fields(make_roleless_member, sakha_pk):
    member = make_roleless_member(sakha_pk)
    body = member["client"].get(URL).json()
    assert set(body) == {"show_admin_guide", "member_topics", "admin_topics", "member_faqs", "admin_faqs"}
    for topic in body["member_topics"]:
        assert set(topic) == {"topic_code", "section_title", "title", "summary", "steps"}
        for step in topic["steps"]:
            assert set(step) == {"step_no", "text", "screenshot_url", "screenshot_alt"}
