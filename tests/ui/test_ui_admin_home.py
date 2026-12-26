"""
NSS ERP - the admin console Home (owner request 2026-12-21; admin-home.js, styles nss-home.css shared with the member Home).
DB-free source checks plus the pure helper in node: the tab is wired (scripts, mixin, title, sidebar, landing for every admin, loader,
live feed), every function and tab it calls exists, each card is gated by the permission behind it, and the waiting list only names
what this admin can act on.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
JS_DIR = ROOT / "frontend" / "assets" / "js"
ADH_JS = (JS_DIR / "admin-home.js").read_text(encoding="utf-8")
ADMIN_JS = (JS_DIR / "admin.js").read_text(encoding="utf-8")
HTML = (ROOT / "frontend" / "admin.html").read_text(encoding="utf-8")
NODE = shutil.which("node")


def _home_block() -> str:
    a = HTML.index("<div x-show=\"activeTab === 'home'\">")
    return HTML[a:HTML.index("<!-- ═══ /Admin Home ═══ -->", a)]


class TestWiring:
    def test_scripts_load_before_admin_js_and_the_shared_helpers_first(self):
        mh, ah, main = (HTML.index(f'src="/assets/js/{f}"') for f in ("member-home.js", "admin-home.js", "admin.js"))
        assert mh < ah < main

    def test_the_mixin_is_installed_and_home_is_the_landing_tab(self):
        assert "NSSAdminHome.install(" in ADMIN_JS and "window.NSSAdminHome = {" in ADH_JS
        assert '(_initialHash || "home")' in ADMIN_JS
        assert 'home: "Home",' in ADMIN_JS and "home: () => this.adhEnter()," in ADMIN_JS

    def test_every_admin_lands_on_home_when_the_address_names_no_tab(self):
        # the restricted branch (finance / events / governance / assets / audit only) and the general one
        assert 'if (!govHash || govHash === "home") {\n                    this.activeTab = "home";\n                    await this.adhEnter();' in ADMIN_JS
        assert "// No tab in the address: the landing tab is Home (owner 2026-12-21).\n                this.adhEnter();" in ADMIN_JS

    def test_sidebar_item_and_no_top_bar_on_home(self):
        assert "@click=\"adhGo('home')\"" in HTML and 'x-show="adhAttentionTotal > 0"' in HTML
        assert "<div class=\"topbar\" :class=\"{ 'topbar-home': activeTab === 'home' }\">" in HTML
        assert 'class="hm-menu"' in HTML

    def test_the_footer_and_its_home_variant(self):
        # owner 2026-12-21: "change footer" - logo, name, links, copyright; it continues the deep page background (every tab since 2026-12-23)
        assert '<footer class="app-footer app-footer-home">' in HTML
        assert '<a href="/guide">User Guide</a>' in HTML and 'x-text="new Date().getFullYear()"' in HTML
        assert "style=\"text-align: center; font-size: 0.7rem; color: #9ca3af;" not in HTML
        assert ".app-footer {" in (ROOT / "frontend" / "assets" / "css" / "nss-layout.css").read_text(encoding="utf-8")
        assert ".app-footer.app-footer-home {" in (ROOT / "frontend" / "assets" / "css" / "nss-home.css").read_text(encoding="utf-8")

    def test_no_white_shows_when_the_page_bounces_past_the_footer(self):
        # owner 2026-12-21: the macOS / iOS elastic scroll showed the white page base below the footer
        css = (ROOT / "frontend" / "assets" / "css" / "nss-home.css").read_text(encoding="utf-8")
        assert "html:has(.content-area.hm-page), html:has(.content-area.hm-page) body, html:has(body.hm-page-bg) {" in css
        rule = css.split("html:has(.content-area.hm-page), html:has(.content-area.hm-page) body, html:has(body.hm-page-bg) {", 1)[1].split("}", 1)[0]
        assert "overscroll-behavior-y: none;" in rule and "background-color: #0b1f3a;" in rule

    def test_the_home_page_has_its_soft_background(self):
        # owner 2026-12-21: "change background of the app ... update the home page first (admin.html)"
        # owner 2026-12-23: "update the admin page like this" - every admin tab is on the deep page now, not only Home
        assert '<div class="content-area hm-page">' in HTML
        css = (ROOT / "frontend" / "assets" / "css" / "nss-home.css").read_text(encoding="utf-8")
        assert ".content-area.hm-page {" in css and "background-attachment: fixed;" in css
        assert "@media (max-width: 768px) {\n    .content-area.hm-page, body.hm-page-bg { background-attachment: scroll; }" in css

    def test_the_live_feed_refreshes_home(self):
        assert "home: { reload: (h) => h.adhEnter({ silent: true }), busy: () => false }," in ADMIN_JS
        for table in ("financial_transaction", "financial_year", "event", "sangha_sevi", "organization", "festival_calendar_date"):
            assert re.search(rf'^\s+{table}: \["home"', ADMIN_JS, re.MULTILINE), table


class TestItOwnsNoCountOfItsOwn:
    @pytest.mark.parametrize("name", [
        "loadClaimsPendingCount", "loadGeoEntriesPendingCount", "loadChangeRequestsPendingCount", "refreshCredsLapsedCount",
        "finLoadYears", "finLoadSummary", "openOrgDashboard", "evtOpen", "_tabLoaders",
    ])
    def test_the_loaders_it_calls_exist(self, name):
        sources = [ADMIN_JS] + [(JS_DIR / f).read_text(encoding="utf-8") for f in ("finance.js", "events-admin.js")]
        assert any(re.search(rf"\b{name}\s*\(", s) and re.search(rf"(async\s+)?{name}\s*\([^)]*\)\s*\{{", s) for s in sources), name

    @pytest.mark.parametrize("getter", ["canOpenClaims", "canViewChangeRequests", "canApproveGeoEntries", "canViewCredentials",
                                        "canViewCorrespondence", "hasGeneralAdminAccess", "dashboardLevels", "finCurrentYear", "finPending"])
    def test_the_getters_it_reads_exist(self, getter):
        sources = ADMIN_JS + (JS_DIR / "finance.js").read_text(encoding="utf-8")
        assert f"get {getter}()" in sources, getter

    @pytest.mark.parametrize("tab", ["claims", "changeRequests", "geoApprovals", "credentials", "finTransactions", "finOverview",
                                     "finStructure", "evtEvents", "memberDir", "organizations", "correspondence", "attWatchList"])
    def test_every_tab_it_opens_has_a_loader(self, tab):
        assert f"{tab}: () =>" in ADMIN_JS, tab

    def test_shared_helpers_not_copied(self):
        assert "window.NSSMemberHome" in ADH_JS
        assert "function todayIso" not in ADH_JS and "function greeting" not in ADH_JS and "function daysUntil" not in ADH_JS


class TestTheCards:
    def test_each_card_needs_its_permission(self):
        block = _home_block()
        assert '<section class="hm-card hm-tone-green" x-show="canViewFinance">' in block
        assert '<section class="hm-card hm-tone-violet" x-show="canViewEvents">' in block
        assert '<section class="hm-card hm-tone-teal" x-show="hasGeneralAdminAccess">' in block
        assert '<section class="hm-card hm-tone-blue" x-show="dashboardLevels.length > 0">' in block
        assert 'class="hm-card"' not in block                                   # every card has its colour

    def test_two_columns_and_no_inline_handlers(self):
        block = _home_block()
        assert block.count('<div class="hm-col">') == 2
        assert not re.search(r"\son(click|change|input)\s*=", block)

    def test_the_notice_board_card_reuses_notices_js(self):
        # owner 2026-12-21 ("this space is empty"): the admin Home shows the notices addressed to the admin, with the SAME mixin as the dashboard
        assert HTML.index('src="/assets/js/notices.js"') < HTML.index('src="/assets/js/admin.js"')
        assert "NSSNotices.install(" in ADMIN_JS and "this.ntcLoad({ silent: !!opts.silent })" in ADH_JS
        block = _home_block()
        assert '<section class="hm-card hm-tone-cyan" x-show="currentUser.sangha_sevi_id">' in block and 'ntc.items.slice(0, 5)' in block
        assert '@click="adhPostNotice()"' in block
        for table in ("notice", "notice_target", "notice_link", "notice_attachment"):
            assert re.search(rf'^\s+{table}: \["home"\]', ADMIN_JS, re.MULTILINE), table

    def test_the_columns_end_on_the_same_line(self):
        css = (ROOT / "frontend" / "assets" / "css" / "nss-home.css").read_text(encoding="utf-8")
        assert "@media (min-width: 1100px) {\n    .hm-body { align-items: stretch; }\n    .hm-col > .hm-card:last-child { flex: 1 1 auto; }" in css

    def test_the_post_a_notice_action_opens_the_dashboard_tab(self):
        assert 'sessionStorage.setItem("nss_dashboard_tab", "noticePost")' in ADH_JS and 'p.includes("NOTICE_MANAGE")' in ADH_JS

    def test_roles_that_come_from_a_seat_are_not_repeated_and_tags_wrap(self):
        # owner screenshot 2026-12-21: the post is shown, the role it gives is not (ONE rule, NSSLayout.postTags, shared with the member Home)
        assert "adhPosts() { return NSSLayout.postTags(this.currentUser); }," in ADH_JS
        layout = (JS_DIR / "nss-layout.js").read_text(encoding="utf-8")
        assert "if (s.by_seat || NSSLayout.NEVER_A_CHIP.includes(s.role_code)) continue;" in layout
        css = (ROOT / "frontend" / "assets" / "css" / "nss-home.css").read_text(encoding="utf-8")
        assert re.search(r"\.hm-tag \{[^}]*min-height: 22px", css) and not re.search(r"\.hm-tag \{[^}]*[^-]height: 22px", css)


@pytest.mark.skipif(NODE is None, reason="node is not installed")
class TestTheWaitingList:
    def _run(self, counts: dict):
        script = (f"global.window = {{}}; eval(require('fs').readFileSync({json.dumps(str(JS_DIR / 'admin-home.js'))}, 'utf8'));"
                  f"console.log(JSON.stringify(window.NSSAdminHome.attentionRows({json.dumps(counts)}).map((r) => [r.key, r.count, r.tab])));")
        out = subprocess.run([NODE, "-e", script], capture_output=True, text=True, timeout=30)
        assert out.returncode == 0, out.stderr
        return json.loads(out.stdout)

    def test_only_what_this_admin_can_act_on_and_only_above_zero(self):
        rows = self._run({"canClaims": True, "claims": 3, "canChanges": False, "changes": 5, "canGeo": True, "geo": 0,
                          "canCreds": True, "creds": 2, "canFinance": True, "finance": 1})
        assert rows == [["claims", 3, "claims"], ["creds", 2, "credentials"], ["finance", 1, "finTransactions"]]

    def test_nothing_waiting(self):
        assert self._run({}) == []
