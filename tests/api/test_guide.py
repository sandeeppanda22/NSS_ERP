"""
API tests for the in-app User Guide: GET /api/v1/guide (api/routers/guide.py).

Real integration tests (they need the bootstrapped local DB, like every
tests/api module). The guide text is seeded by database/seed/15_guide/01_guide_content_en.sql.
"""

import pytest

from tests.api.test_family_ownership import (  # noqa: F401  (fixtures)
    make_roleless_member,
    sakha_pk,
)

pytestmark = pytest.mark.integration

URL = "/api/v1/guide"

# The English Tier 1 content the seed file ships (kept in step with the seed by test_guide_schema.py).
EXPECTED_MEMBER_TOPICS = {
    "MEMBER_SIGN_IN", "MEMBER_FORGOT_PASSWORD", "MEMBER_REGISTER", "MEMBER_DASHBOARD",
    "MEMBER_PERSONAL", "MEMBER_MEMBERSHIP", "MEMBER_FAMILY", "MEMBER_DOCUMENTS",
    "MEMBER_SEND_APPLICATION",
}
EXPECTED_ADMIN_TOPICS = {
    "ADMIN_ACCESS_EXPLAINED", "ADMIN_APPROVE_REGISTRATION", "ADMIN_FIND_MEMBER",
    "ADMIN_FIND_PERSON", "ADMIN_USER_ACCOUNTS", "ADMIN_ORGANIZATION_HIERARCHY",
}


def _codes(items):
    return {item["topic_code"] for item in items}


def test_anonymous_is_401(anon_client):
    assert anon_client.get(URL).status_code == 401


def test_member_gets_member_guide_and_no_admin_part(make_roleless_member, sakha_pk):
    member = make_roleless_member(sakha_pk)
    r = member["client"].get(URL)
    assert r.status_code == 200
    body = r.json()
    assert body["show_admin_guide"] is False
    assert body["admin_topics"] == []
    assert body["admin_faqs"] == []
    assert EXPECTED_MEMBER_TOPICS <= _codes(body["member_topics"])


def test_member_steps_are_numbered_in_order(make_roleless_member, sakha_pk):
    member = make_roleless_member(sakha_pk)
    body = member["client"].get(URL).json()
    for topic in body["member_topics"]:
        numbers = [s["step_no"] for s in topic["steps"]]
        assert numbers == sorted(numbers), topic["topic_code"]
        assert numbers and numbers[0] == 1, topic["topic_code"]


def test_admin_with_admin_access_sees_admin_part(authed_client):
    # The shared admin test login holds the four _VIEW permissions, so it has admin access
    # and sees the admin topics that name one of them.
    body = authed_client.get(URL).json()
    assert body["show_admin_guide"] is True
    admin_codes = _codes(body["admin_topics"])
    assert "ADMIN_ACCESS_EXPLAINED" in admin_codes
    assert "ADMIN_FIND_MEMBER" in admin_codes      # needs MEMBERSHIP_VIEW
    assert "ADMIN_FIND_PERSON" in admin_codes      # needs PERSON_VIEW
    assert EXPECTED_MEMBER_TOPICS <= _codes(body["member_topics"])


def test_admin_topic_is_hidden_from_a_member_without_its_permission(make_roleless_member, sakha_pk):
    # A roleless member holds no permission at all: none of the permission-gated admin topics may appear.
    member = make_roleless_member(sakha_pk)
    body = member["client"].get(URL).json()
    everything = _codes(body["member_topics"]) | _codes(body["admin_topics"])
    assert "ADMIN_APPROVE_REGISTRATION" not in everything
    assert "ADMIN_USER_ACCOUNTS" not in everything


def test_screenshot_urls_point_into_the_guide_folder(authed_client):
    body = authed_client.get(URL).json()
    for topic in body["member_topics"] + body["admin_topics"]:
        for step in topic["steps"]:
            if step["screenshot_url"] is not None:
                assert step["screenshot_url"].startswith("/assets/img/guide/")
