"""
DB-free: a page refresh restores the member dashboard onto the tab it was on (sessionStorage 'nss_dashboard_tab') WITHOUT going through
switchTab() -> _refreshTab(), so init() must load every tab _refreshTab() loads. Owner bug report 18-12-2026: a refresh on Events showed
"No events to show" until Upcoming was clicked again. Run with --noconftest.
"""
import re
from pathlib import Path

DASH_JS = (Path(__file__).resolve().parents[2] / "frontend" / "assets" / "js" / "dashboard.js").read_text(encoding="utf-8")

# Tabs whose data init() loads for everyone, whatever tab the page opens on (no tab check needed).
LOADED_FOR_EVERYONE = {
    "personal": "this._fetchPersonalDetail()",
    "documents": "this._fetchMembershipDetail()",
    "family": "this._fetchFamilyDetail()",
    "pendingItems": "this._loadPendingItems()",
    "finApprovals": "this._loadFinApprovals({ silent: true })",
}


def _block(start: str, end: str) -> str:
    i = DASH_JS.index(start)
    return DASH_JS[i:DASH_JS.index(end, i)]


def test_every_tab_refresh_tab_loads_is_also_loaded_after_a_page_refresh():
    refresh = _block("_refreshTab(tab) {", "\n        },")
    init = _block("async init()", "// ── Membership sub-data fetch")
    refreshed = set(re.findall(r'tab === "(\w+)"', refresh))
    covered = set(re.findall(r'this\.tab === "(\w+)"', init))
    for tab, loader in LOADED_FOR_EVERYONE.items():
        assert loader in init, (tab, loader)
    missing = refreshed - covered - set(LOADED_FOR_EVERYONE)
    assert missing == set(), f"a refresh on these tabs shows them empty: {sorted(missing)}"


def test_events_is_loaded_after_a_refresh():
    init = _block("async init()", "// ── Membership sub-data fetch")
    assert 'this.tab === "events"' in init and "this._refreshTab(this.tab);" in init
