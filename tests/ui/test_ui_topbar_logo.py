"""
Owner 19-12-2026: "the nss logo is like dot now" - on a phone / tablet the identity block (name, ids, Sakha, role badges) was
told never to shrink, so it squeezed the brand and Tailwind's img max-width:100% shrank the logo to a dot. DB-free source check.
"""
import re
from pathlib import Path

CSS = (Path(__file__).resolve().parents[2] / "frontend" / "assets" / "css" / "nss-layout.css").read_text()


def _rule(selector: str, text: str = CSS) -> str:
    m = re.search(re.escape(selector) + r"\s*\{([^}]*)\}", text)
    assert m, selector
    return m.group(1)


def test_the_logo_keeps_its_size():
    rule = _rule(".topbar-logo")
    assert "min-width: 32px" in rule and "max-width: none" in rule and "flex: 0 0 auto" in rule


def test_the_top_bar_shows_the_logo_and_not_the_sangha_name():
    """Owner 19-12-2026: "do not write Nilachala Saraswata Sangha just keep the logo"."""
    root = Path(__file__).resolve().parents[2] / "frontend"
    for page in ("admin.html", "dashboard.html", "guide.html"):
        html = (root / page).read_text()
        brand = html[html.index('<div class="topbar-brand">'):]
        brand = brand[: brand.index('<div class="topbar-breadcrumb-desktop"')]
        assert 'class="topbar-logo"' in brand, page
        assert "Nilachala Saraswata Sangha" not in brand and "topbar-title" not in html, page
    assert ".topbar-title" not in CSS


def test_on_a_narrow_screen_the_identity_block_gives_way_not_the_logo():
    narrow = CSS[CSS.index("@media (max-width: 768px)"):]
    left = _rule(".main-content .topbar-left", narrow)
    assert "min-width: auto" in left and "flex: 0 0.25 auto" in left          # never cut inside a word ("Attenda...")
    assert "min-width: auto" in _rule(".main-content .topbar-brand,\n    .main-content .topbar-heading", narrow)
    crumb = _rule(".main-content .topbar-heading .topbar-breadcrumb", narrow)
    assert "overflow: visible" in crumb and "white-space: normal" in crumb and "word-break: normal" in crumb
    assert "flex: 0 1 auto" in _rule(".main-content .topbar-user-info", narrow)
    assert "flex-wrap: wrap" in _rule(".topbar-user-info")


def test_the_tab_name_is_smaller_and_may_take_two_lines():
    rule = _rule(".topbar-heading .topbar-breadcrumb")
    assert "font-size: 0.9rem" in rule and "-webkit-line-clamp: 2" in rule and "white-space: normal" in rule
