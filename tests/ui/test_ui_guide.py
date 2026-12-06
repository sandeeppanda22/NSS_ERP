"""
Source-level checks for the in-app User Guide page (frontend/guide.html, guide.js, guide.css)
and its links from the member dashboard and the admin console. DB-free: these read the
files only, so they run with `--noconftest`. The page itself has never been opened in a
browser by these tests.
"""

import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
FRONTEND = REPO / "frontend"


def _read(rel):
    return (REPO / rel).read_text(encoding="utf-8")


def test_guide_page_loads_its_script_and_stylesheet():
    html = _read("frontend/guide.html")
    assert "/assets/js/guide.js" in html
    assert "/assets/css/guide.css" in html
    assert (FRONTEND / "assets" / "js" / "guide.js").is_file()
    assert (FRONTEND / "assets" / "css" / "guide.css").is_file()


def test_guide_page_has_no_inline_event_handlers():
    """The CSP has no 'unsafe-inline' for scripts, so onclick="..." style attributes are not allowed."""
    html = _read("frontend/guide.html")
    assert not re.search(r"\son[a-z]+\s*=\s*[\"']", html)


def test_guide_page_does_not_write_raw_html_from_the_api():
    """Guide text comes from the database; it must be inserted as text, never as markup."""
    js = _read("frontend/assets/js/guide.js")
    assert "innerHTML" not in js
    assert "insertAdjacentHTML" not in js


def test_guide_page_uses_the_authenticated_fetch_and_the_guide_endpoint():
    js = _read("frontend/assets/js/guide.js")
    assert "NSSAuth.apiFetch(\"/api/v1/guide\")" in js
    assert "NSSAuth.requireAuth()" in js


def test_guide_page_hides_the_admin_tab_unless_the_server_says_so():
    html = _read("frontend/guide.html")
    assert "data.show_admin_guide" in html


def test_dashboard_and_admin_console_link_to_the_guide():
    assert 'href="/guide"' in _read("frontend/dashboard.html")
    assert 'href="/guide"' in _read("frontend/admin.html")


def test_guide_route_is_registered_in_main():
    main = _read("api/main.py")
    assert '@app.get("/guide"' in main
    assert "app.include_router(guide.router)" in main


def test_pictures_are_not_lazy_loaded_and_steps_exist_only_for_the_open_topic():
    """
    Pictures sit inside topics that are closed until opened. A lazy image with no declared size in a
    hidden box can stay blank, so the page creates a topic's steps (and pictures) only when it is open
    (x-if), and never sets loading="lazy".
    """
    html = _read("frontend/guide.html")
    assert 'loading="lazy"' not in html
    assert html.count('<template x-if="isOpen(topic)"><div class="guide-topic-body">') == 2  # member + admin
    assert 'x-show="isOpen(topic)"' not in html


def test_every_picture_named_in_the_guide_content_exists():
    """A picture named in the seed but missing on disk would show 'Picture coming soon'."""
    seed_dir = REPO / "database" / "seed" / "15_guide"
    named = set()
    for seed in seed_dir.glob("*.sql"):
        named |= set(re.findall(r"'([A-Za-z0-9-]+\.png)'", seed.read_text(encoding="utf-8")))
    assert named, "no pictures are named in the guide content"
    missing = sorted(n for n in named if not (FRONTEND / "assets" / "img" / "guide" / n).is_file())
    assert missing == [], f"pictures named in the guide content but not on disk: {missing}"
