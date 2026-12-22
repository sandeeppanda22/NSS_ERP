"""
NSS ERP - the same colour everywhere for a member's numbers (owner 21-12-2026: "use the same color everywhere for parichay patra number
and sakha id"). Every element that SHOWS a Sakha number (local_sakha_erp_id, the Darshak attendee's number, a correspondence sender's
snapshot) carries badges.css .data-erp-no, and every element that shows a Parichaya / Anumati Patra number carries .data-kendra-no -
the classes of the frozen three-tier identity (badges.css). Form inputs, options and sort headers are not displays. DB-free.
"""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
FRONTEND = ROOT / "frontend"
PAGES = ["admin.html", "dashboard.html"]

# x-text expressions that show a Sakha number / a Patra number
SAKHA_NO = re.compile(r"\b(local_sakha_erp_id|darshak_local_sakha_number|claimed_local_sakha_number|sender_sakha_erp_id_snapshot)\b"
                      r"|homeLocalSakhaId\(\)")
PATRA_NO = re.compile(r"\b(?:p|pp|ap|e)\.document_number\b|credential_document_number|parichaya_patra_number|\bc\.number\b"
                      r"|parichayaPatras\[0\]\?\.document_number")


def _displays(page: str):
    """Every opening tag with an x-text that SHOWS a value - the sort arrows of a table header (NSS.sortIcon) only name the column."""
    html = (FRONTEND / page).read_text(encoding="utf-8")
    for m in re.finditer(r"<(span|div|td|dd)\b[^>]*\bx-text=\"([^\"]*)\"[^>]*>", html):
        if "NSS.sortIcon(" in m.group(2):
            continue
        yield m.group(0), m.group(2)


@pytest.mark.parametrize("page", PAGES)
def test_every_sakha_number_has_the_sakha_number_colour(page):
    wrong = [tag for tag, expr in _displays(page)
             if SAKHA_NO.search(expr) and not PATRA_NO.search(expr) and "sangha_sevi_id" not in expr
             and "+" not in expr.replace("|| '—'", "") and "data-erp-no" not in tag]
    assert not wrong, wrong[:5]


@pytest.mark.parametrize("page", PAGES)
def test_every_patra_number_has_the_patra_number_colour(page):
    wrong = [tag for tag, expr in _displays(page)
             if PATRA_NO.search(expr) and "+" not in expr and "data-kendra-no" not in tag
             and "selectedClaim" not in expr]                              # the claim panel line is checked just below
    assert not wrong, wrong[:5]
    html = (FRONTEND / page).read_text(encoding="utf-8")
    if "selectedClaim?.claimed_credential_document_number ||" in html:
        assert '<div class="value data-kendra-no" x-text="selectedClaim?.claimed_credential_document_number' in html


def test_the_combined_sevi_and_sakha_cells_colour_each_number():
    for page in PAGES:
        html = (FRONTEND / page).read_text(encoding="utf-8")
        assert "x-text=\"m.sangha_sevi_id + '/' + (m.local_sakha_erp_id" not in html, page
        assert "x-text=\"m.sangha_sevi_id + (m.local_sakha_erp_id ?" not in html, page


def test_the_top_bar_and_the_home_banner_use_it_too():
    assert 'class="user-sakha-id data-erp-no"' in (FRONTEND / "assets" / "js" / "nss-layout.js").read_text(encoding="utf-8")
    assert ".topbar-user-info .user-sakha-id.data-erp-no { color: oklch(var(--s));" in (FRONTEND / "assets" / "css" / "nss-layout.css").read_text(encoding="utf-8")
    html = (FRONTEND / "assets" / "css" / "nss-home.css").read_text(encoding="utf-8")      # the Home styles (shared by both pages)
    # owner 21-12-2026: no white background, and softened on the dark banner ("too shiny") - the same hue mixed with white
    assert ".hm-hero-v.hm-hero-id { color: #f3a6dc; color: color-mix(in oklch, oklch(var(--s)) 45%, white); }" in html
    assert ".hm-dl-row dd.data-erp-no, .hm-dl-row .data-erp-no { color: oklch(var(--s));" in html   # the membership card keeps it too


def test_the_two_colours_are_still_the_frozen_ones():
    css = (FRONTEND / "assets" / "css" / "badges.css").read_text(encoding="utf-8")
    # a page's own `.data-value { color }` has the same strength as one class and loads later: the identity colour must beat it
    for cls, var in (("data-sevi-id", "p"), ("data-erp-no", "s"), ("data-kendra-no", "a")):
        assert re.search(rf"\.data-value\.{cls}\s*\{{\s*color: oklch\(var\(--{var}\)\)", css), cls
    css = (FRONTEND / "assets" / "css" / "badges.css").read_text(encoding="utf-8")
    assert re.search(r"\.data-erp-no\s*\{[^}]*color: oklch\(var\(--s\)\)", css)
    assert re.search(r"\.data-kendra-no\s*\{[^}]*color: oklch\(var\(--a\)\)", css)
