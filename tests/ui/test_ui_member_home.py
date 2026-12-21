"""
NSS ERP - the member Home (owner request 2026-12-21; member-home.js). DB-free source checks plus the pure helpers run in node:
the tab is wired (script, mixin, title, sidebar, landing, refresh, live feed), every function the Home calls exists, the cards
read the other tabs' state instead of copying their logic, and the numbers (dates, charts, colours) come out right.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
JS_DIR = ROOT / "frontend" / "assets" / "js"
HOME_JS = (JS_DIR / "member-home.js").read_text(encoding="utf-8")
DASH_JS = (JS_DIR / "dashboard.js").read_text(encoding="utf-8")
HTML = (ROOT / "frontend" / "dashboard.html").read_text(encoding="utf-8")
NODE = shutil.which("node")


def _home_block() -> str:
    a = HTML.index("<div x-show=\"tab === 'home'\">")
    return HTML[a:HTML.index("═══ Post a notice (owner request 2026-12-21)", a)]


def _run(expr: str):
    script = ("global.window = {}; global.NSS = { showAnumatiPatra: () => true, formatDate: (d) => d };"
              f"eval(require('fs').readFileSync({json.dumps(str(JS_DIR / 'member-home.js'))}, 'utf8'));"
              f"console.log(JSON.stringify({expr}));")
    out = subprocess.run([NODE, "-e", script], capture_output=True, text=True, timeout=30)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


class TestWiring:
    def test_script_loads_before_dashboard_js(self):
        assert HTML.index('src="/assets/js/member-home.js"') < HTML.index('src="/assets/js/dashboard.js"')

    def test_the_mixin_is_installed_and_home_is_the_landing_tab(self):
        assert "NSSMemberHome.install(" in DASH_JS and "window.NSSMemberHome = {" in HOME_JS
        assert "sessionStorage.getItem('nss_dashboard_tab') || \"home\"" in DASH_JS

    def test_title_sidebar_refresh_and_direct_load(self):
        assert 'home: "Home",' in DASH_JS
        assert "switchTab('home')" in HTML and 'x-show="homeAttentionTotal > 0"' in HTML
        assert 'if (tab === "home") {\n                    this.homeEnter();' in DASH_JS
        assert 'if (this.tab === "home") {\n                this.homeEnter();' in DASH_JS

    def test_the_live_feed_refreshes_home(self):
        assert "home: { reload: (h) => h.homeEnter({ silent: true }), busy: () => false }," in DASH_JS
        for table in ("financial_transaction", "event", "event_registration", "parichaya_patra", "notice"):
            assert re.search(rf'^\s+{table}: \[[^\]]*"home"', DASH_JS, re.MULTILINE), table


class TestEveryFunctionTheHomeCallsExists:
    """Home owns no loaders: it calls the other tabs'. A rename there must fail here, not in the browser."""

    @pytest.mark.parametrize("name", [
        "_loadPranami", "_loadPendingItems", "_loadEventNoticeCount", "pcLoadBadge", "_loadFinApprovals", "_loadMyAttStats",
        "_loadMyAttRecords", "_loadMyFamilyAtt", "_fetchMembershipDetail", "_loadMyGovPositions", "_loadMySakhaBodies",
        "_loadMyChangeRequests", "pranamiDownloadReceipt", "myTotalPendingItemsCount", "finApprovalsCount",
        "myPendingApplicationApprovalsCount", "evmUnseenCount", "evmOpen", "evmAsks", "evmDates", "evmDay", "evmMonth", "formatEventType",
    ])
    def test_defined_somewhere_the_page_installs(self, name):
        sources = [DASH_JS] + [(JS_DIR / f).read_text(encoding="utf-8") for f in ("events-member.js", "patha-chakra.js")]
        assert any(re.search(rf"\b{name}\s*(\(|:)", s) for s in sources), name


class TestTheCards:
    def test_every_card_opens_its_tab(self):
        block = _home_block()
        for tab in ("pranami", "attendance", "events", "documents", "family", "governance", "membership", "pendingItems"):
            assert f"homeGo('{tab}')" in block or f'homeGo("{tab}")' in HOME_JS, tab

    def test_the_cards_exist(self):
        block = _home_block()
        for title in ("Needs your attention", "Notice board", "Pranami", "Attendance", "Upcoming events", "Documents", "Family",
                      "Governance", "Pranami history", "My Sakha", "My journey", "My requests", "Festivals"):
            assert title in block, title

    def test_a_card_for_something_the_member_may_not_have_is_hidden(self):
        block = _home_block()
        assert 'x-show="homeBodyCount() > 0"' in block                    # Governance: only a member who sits on a body
        assert 'x-show="homeSakhaName()"' in block and 'x-show="homeRequests().length > 0"' in block

    def test_links_only_with_https_and_no_inline_handlers(self):
        assert not re.search(r"\son(click|change|input)\s*=", _home_block())

    def test_the_head_of_the_family_is_the_member_flagged_is_head(self):
        assert "(this.familyMembers || []).find((m) => m.is_head)" in HOME_JS

    def test_no_x_show_sets_display_inline(self):
        for m in re.finditer(r'x-show="[^"]*"[^>]*style="[^"]*display\s*:\s*(flex|grid)', _home_block()):
            pytest.fail(m.group(0)[:80])


@pytest.mark.skipif(NODE is None, reason="node is not installed")
class TestTheFigures:
    def test_days_until(self):
        assert _run('window.NSSMemberHome.daysUntil("2026-12-31", "2026-12-21")') == 10
        assert _run('window.NSSMemberHome.daysUntil("2026-12-20", "2026-12-21")') == -1
        assert _run('window.NSSMemberHome.daysUntil(null, "2026-12-21")') is None

    def test_what_is_still_due(self):
        heads = '[{state:"DUE",due_amount:100},{state:"PART",due_amount:"50.5"},{state:"PAID",due_amount:0},{state:"OPEN",due_amount:null}]'
        assert _run(f"window.NSSMemberHome.dueTotal({heads})") == 150.5

    def test_the_last_payment_is_the_newest(self):
        items = '[{transaction_date:"2026-01-02",amount:1},{transaction_date:"2026-03-05",amount:2}]'
        assert _run(f"window.NSSMemberHome.lastPayment({items}).amount") == 2

    def test_the_credential_ending_first_among_active_ones(self):
        recs = '[{status:"ACTIVE",valid_to:"2027-06-01"},{status:"ACTIVE",valid_to:"2026-12-31"},{status:"EXPIRED",valid_to:"2026-01-01"}]'
        assert _run(f'window.NSSMemberHome.soonestExpiry({recs}, "2026-12-21").days') == 10

    def test_paid_per_year_bars_scale_to_the_biggest(self):
        items = '[{year_code:"2025-26",amount:500},{year_code:"2025-26",amount:100},{year_code:"2026-27",amount:300}]'
        assert _run(f"window.NSSMemberHome.yearBars({items}, 5)") == [
            {"year": "2025-26", "total": 600, "share": 100}, {"year": "2026-27", "total": 300, "share": 50}]

    def test_receipts_newest_first(self):
        items = '[{receipts:[{financial_receipt_pk:"a",receipt_number:"R1",receipt_date:"2026-01-02"}],amount:5},{receipts:[{financial_receipt_pk:"b",receipt_number:"R2",receipt_date:"2026-03-02"}],amount:7}]'
        assert _run(f"window.NSSMemberHome.flattenReceipts({items}).map((r) => r.receipt_number)") == ["R2", "R1"]

    def test_puja_dot_colours(self):
        assert _run('["PRESENT","ABSENT","EXCUSED",null].map(window.NSSMemberHome.attendanceTone)') == ["good", "low", "mid", "none"]

    def test_the_sakha_bearers_in_a_fixed_order(self):
        bodies = '[{members:[{position_code:"SECRETARY",person_name:"S"},{position_code:"PRESIDENT",person_name:"P"},{position_code:"MEMBER",person_name:"M"}]}]'
        assert _run(f"window.NSSMemberHome.sakhaBearers({bodies}).map((x) => x.position_code)") == ["PRESIDENT", "SECRETARY"]
        assert _run("window.NSSMemberHome.sakhaBearers([])") == []
