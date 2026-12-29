"""
Source-level checks for the public legal pages (frontend/privacy.html, frontend/terms.html, owner 2026-12-29)
and the links to them from the sign-in, register, member dashboard and Admin Console pages. DB-free: these read
the files only, so they run with `--noconftest`. The pages have never been opened in a browser by these tests.
"""

import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
LEGAL_PAGES = ["frontend/privacy.html", "frontend/terms.html"]
CONTACT = "nilachalasaraswatasangha@gmail.com"


def _read(rel):
    return (REPO / rel).read_text(encoding="utf-8")


@pytest.mark.parametrize("page", LEGAL_PAGES)
def test_legal_page_uses_the_shared_stylesheet_and_the_deep_page(page):
    html = _read(page)
    assert "/assets/css/nss-legal.css" in html
    assert "/assets/css/nss-home.css" in html
    assert 'class="legal-bg hm-page-bg"' in html
    assert (REPO / "frontend/assets/css/nss-legal.css").is_file()


@pytest.mark.parametrize("page", LEGAL_PAGES)
def test_legal_page_has_no_script_and_no_inline_style(page):
    """Public, login-free and CSP-safe: no script at all, no inline event handler, no <style> block (one stylesheet)."""
    html = _read(page)
    assert "<script" not in html
    assert not re.search(r"\son[a-z]+\s*=\s*[\"']", html)
    assert "<style" not in html


@pytest.mark.parametrize("page", LEGAL_PAGES)
def test_legal_page_names_the_mail_address_the_app_sends_from(page):
    html = _read(page)
    assert f'href="mailto:{CONTACT}"' in html
    assert "panda_sk@" not in html


@pytest.mark.parametrize("page", LEGAL_PAGES)
def test_every_contents_link_has_its_section(page):
    html = _read(page)
    toc = re.search(r'<aside class="legal-toc".*?</aside>', html, re.S).group(0)
    anchors = re.findall(r'href="#([a-z-]+)"', toc)
    assert anchors, "the contents list is empty"
    for anchor in anchors:
        assert f'<section id="{anchor}">' in html, f"#{anchor} has no section"
    assert len(anchors) == html.count("<section id=")


@pytest.mark.parametrize("page", LEGAL_PAGES)
def test_legal_page_dates_use_dd_mm_yyyy(page):
    html = _read(page)
    assert re.search(r"Last updated \d{2}-\d{2}-\d{4}", html)


@pytest.mark.parametrize("page,current", [("frontend/privacy.html", "/privacy"), ("frontend/terms.html", "/terms")])
def test_the_page_switch_marks_the_current_page(page, current):
    html = _read(page)
    assert f'<a href="{current}" aria-current="page">' in html


def test_privacy_policy_covers_what_google_requires_and_what_the_app_does():
    html = _read("frontend/privacy.html")
    for needed in ("Google API Services User Data Policy", "Limited Use", "birthday", "Aadhaar",
                   "Razorpay", "Neon", "Render", "Brevo", "Argon2", "Remember me"):
        assert needed in html, needed


def test_the_two_pages_link_to_each_other():
    assert 'href="/terms"' in _read("frontend/privacy.html")
    assert 'href="/privacy"' in _read("frontend/terms.html")


def test_routes_are_registered_in_main():
    main = _read("api/main.py")
    assert '("privacy.html", "/privacy")' in main
    assert '("terms.html", "/terms")' in main


@pytest.mark.parametrize("page", ["frontend/login.html", "frontend/register.html"])
def test_sign_in_and_register_show_the_legal_line_outside_the_hidden_footer(page):
    """The cards' .login-footer / .register-footer are hidden by nss-auth.css, so the links live in their own .auth-legal line."""
    html = _read(page)
    nav = re.search(r'<nav class="auth-legal".*?</nav>', html, re.S)
    assert nav, "no .auth-legal line"
    assert 'href="/privacy"' in nav.group(0) and 'href="/terms"' in nav.group(0)
    for footer in re.findall(r'<p class="(?:login|register)-footer">.*?</p>', html, re.S):
        assert "/privacy" not in footer and "/terms" not in footer


def test_the_legal_line_style_is_shared_not_copied():
    css = _read("frontend/assets/css/nss-auth.css")
    assert ".auth-legal {" in css and ".auth-consent {" in css
    for page in ("frontend/login.html", "frontend/register.html"):
        assert ".auth-legal {" not in _read(page)


def test_register_asks_for_agreement_next_to_the_register_button():
    html = _read("frontend/register.html")
    consent = re.search(r'<p class="auth-consent">(.*?)</p>', html, re.S)
    assert consent
    assert 'href="/terms"' in consent.group(1) and 'href="/privacy"' in consent.group(1)
    # opens in a new tab so the half-filled form is not lost
    assert consent.group(1).count('target="_blank" rel="noopener"') == 2
    assert html.index('class="auth-consent"') < html.index('@click="register()"')


@pytest.mark.parametrize("page", ["frontend/dashboard.html", "frontend/admin.html"])
def test_signed_in_footers_link_to_the_legal_pages(page):
    html = _read(page)
    links = re.search(r'<nav class="app-footer-links".*?</nav>', html, re.S).group(0)
    assert '<a href="/privacy">Privacy Policy</a>' in links
    assert '<a href="/terms">Terms of Service</a>' in links
