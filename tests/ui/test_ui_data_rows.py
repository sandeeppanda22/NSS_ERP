"""
DB-free: the label / value rows (.data-row) of admin.html and dashboard.html wrap on a narrow screen instead of crushing the
label to one letter per line (owner bug report 17-12-2026, Organizations on a phone: a long address and a YouTube link pushed
past the card). Run with --noconftest.
"""
import re
from pathlib import Path

import pytest

FE = Path(__file__).resolve().parents[2] / "frontend"


def _rule(html: str, selector: str) -> str:
    m = re.search(r"\n\s*" + re.escape(selector) + r"\s*\{([^}]*)\}", html)
    assert m, selector
    return m.group(1)


@pytest.mark.parametrize("page", ["admin.html", "dashboard.html"])
def test_a_row_wraps_and_a_long_value_breaks_inside_the_card(page):
    html = (FE / page).read_text(encoding="utf-8")
    row, label, value = _rule(html, ".data-row"), _rule(html, ".data-label"), _rule(html, ".data-value")
    assert "flex-wrap: wrap" in row                                  # the value drops under the label when both do not fit
    assert "flex-shrink: 0" in label and "overflow-wrap" not in label  # the label is never squeezed letter by letter
    assert "min-width: 140px" in value and "flex: 1 1 140px" in value
    assert "overflow-wrap: anywhere" in value                         # a link with no spaces stays inside the card
