"""
The public legal pages (/privacy, /terms, owner 2026-12-29) must open WITHOUT a login - Google's sign-in consent
screen and anyone registering link to them - and carry no member data.
"""

import pytest

pytestmark = pytest.mark.integration


@pytest.mark.parametrize("path,title", [("/privacy", "Privacy Policy"), ("/terms", "Terms of Service")])
def test_legal_page_opens_without_a_login(anon_client, path, title):
    r = anon_client.get(path)
    assert r.status_code == 200
    assert "text/html" in r.headers.get("content-type", "")
    assert f"<h1>{title}</h1>" in r.text


@pytest.mark.parametrize("path", ["/privacy", "/terms"])
def test_legal_page_gets_the_security_headers(anon_client, path):
    r = anon_client.get(path)
    assert "content-security-policy" in {k.lower() for k in r.headers}


@pytest.mark.parametrize("path", ["/privacy", "/terms"])
def test_legal_page_accepts_only_get(anon_client, path):
    assert anon_client.post(path).status_code == 405
