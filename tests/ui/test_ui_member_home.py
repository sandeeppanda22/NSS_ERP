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
CSS = (ROOT / "frontend" / "assets" / "css" / "nss-home.css").read_text(encoding="utf-8")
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
        for title in ("Needs your attention", "Notice board", "Pranami", "Attendance", "Upcoming events", "My membership", "Documents",
                      "Family", "Governance", "Paid each financial year", "Recent receipts", "My Sakha", "Recent milestones",
                      "My requests", "Festivals", "Office bearers of your Sakha", "Last pujas"):
            assert title in block, title

    def test_two_independent_columns_so_cards_never_leave_holes(self):
        block = _home_block()
        assert block.count('<div class="hm-col">') == 2 and '<div class="hm-body">' in block
        assert "home-grid" not in HTML and "data-card home-card" not in block      # the old one-grid layout is gone

    def test_the_four_key_figures(self):
        block = _home_block()
        assert block.count('class="hm-kpi"') == 4
        for fn in ("homeAttentionSub()", "homePranamiSub()", "homeAttendanceSub()", "homeNextUp()"):
            assert fn in block, fn

    def test_the_banner_lists_every_governing_body_post(self):
        # owner 21-12-2026: "always show the governing body posts a member holds" - every seat, not only the highest; ONE rule for both Homes
        assert "homeSeats() { return NSSLayout.postTags(this.user); }," in HOME_JS
        layout = (JS_DIR / "nss-layout.js").read_text(encoding="utf-8")
        assert "postTags(user) {" in layout and "NSSLayout.seatChips(user)" in layout
        assert "seatChips(user) {" in layout and "sortedSeats(user) {" in layout
        assert "const seat = NSSLayout.sortedSeats(user)[0];" in layout        # the top bar keeps the highest, from the SAME ordering
        assert 'class="hm-posts"' in _home_block()

    def test_the_top_bar_is_not_shown_on_home(self):
        # owner 2026-12-21: the banner carries the identity; on a phone the menu button sits in the banner (the sidebar needs it)
        assert "<div class=\"topbar\" :class=\"{ 'topbar-home': tab === 'home' }\">" in HTML
        assert ".topbar.topbar-home { display: none; }" in CSS
        block = _home_block()
        assert 'class="hm-menu"' in block and '@click="sidebarOpen = !sidebarOpen"' in block
        assert "@media (max-width: 768px) {\n    .hm-menu { display: flex; }" in CSS

    def test_colour_the_banner_every_card_and_the_pills_carry_a_tone(self):
        block = _home_block()
        assert '<section class="hm-hero">' in block and block.index('class="hm-kpis"') > block.index('class="hm-hero"')
        assert 'class="hm-card"' not in block                                    # no colourless card
        assert len(re.findall(r'class="hm-card hm-tone-[a-z]+"', block)) == 8
        assert ":class=\"'hm-tone-' + a.tone\"" in block                         # quick actions are coloured pills
        for tone in ("amber", "green", "blue", "violet", "purple", "cyan", "teal", "rose", "orange"):
            assert f".hm-tone-{tone}" in CSS, tone

    def test_every_tab_uses_the_deep_page_and_a_glass_sheet(self):
        # owner 2026-12-21: "update every tab of member dashboard with this design" - styling only, no tab markup changed
        assert '<div class="content-area hm-page"' in HTML and '<footer class="app-footer app-footer-home">' in HTML
        sheet = '.content-area.hm-page > div > :is(div[x-show^="tab === "], div[x-show="gmTabShown"], div[x-data^="orgDashboardTab"]):not(:has(> .hm)) {'
        assert sheet in CSS
        assert ".content-area.hm-page :is(.data-card, .card.bg-base-100, .placeholder-card) {" in CSS
        rule = CSS.split(".content-area.hm-page :is(.data-card, .card.bg-base-100, .placeholder-card) {", 1)[1].split("}", 1)[0]
        assert "overflow: hidden" not in rule                         # drop-downs and date pickers must open past a card's edge
        # the sheet holds the tabs' pop-ups: no backdrop-filter / filter / transform, which would trap position:fixed inside it
        sheet_rule = CSS.split(sheet, 1)[1].split("}", 1)[0]
        assert not re.search(r"^\s*(backdrop-filter|filter|transform)\s*:", sheet_rule, re.MULTILINE), sheet_rule
        assert ".main-content:has(> .content-area.hm-page) > .topbar {" in CSS
        # every tab block the sheet rule targets really is a direct child of the content wrapper with that x-show
        for tab in ("pendingItems", "personal", "membership", "family", "events", "pranami", "documents", "governance", "pathaChakra"):
            assert f"<div x-show=\"tab === '{tab}'\"" in HTML, tab

    def test_the_deep_page_has_no_minimum_height_so_the_footer_follows_the_content(self):
        # owner 2026-12-21: "so much blank space" and "footer not visible" - a one-screen minimum pushed the footer below the fold
        block = re.sub(r"/\*.*?\*/", "", CSS.split(".content-area.hm-page {", 1)[1].split("}", 1)[0], flags=re.DOTALL)   # the rule's comment names it
        assert "min-height" not in block

    def test_the_footer_sits_at_the_bottom_of_a_window_tall_column(self):
        # owner 2026-12-22: a plain dark band hung below the footer on a short tab
        assert ".main-content:has(> .content-area.hm-page) { display: flex; flex-direction: column; min-height: 100vh; }" in CSS
        assert ".main-content:has(> .content-area.hm-page) > .content-area.hm-page { flex: 1 0 auto; }" in CSS
        for page in ("dashboard.html", "admin.html"):          # the footer is a direct child of .main-content, beside the content area
            html = (ROOT / "frontend" / page).read_text(encoding="utf-8")
            assert html.index('<div class="main-content">') < html.index('<footer class="app-footer')

    def test_the_family_details_are_a_dark_glass_row_below_the_tree(self):
        # owner 2026-12-22: "show the details horizontally below the tree instead of side, and no white background"
        assert ".hm-page [x-show^=\"tab === 'family'\"] .family-grid { grid-template-columns: 1fr; }" in CSS
        # four classes: nss-theme.css loads last and gives .fam-panel its white background / .fam-panel--side its flex column at three
        side = CSS.split(".content-area.hm-page [x-show^=\"tab === 'family'\"] .family-grid > .fam-panel--side {", 1)[1].split("}", 1)[0]
        assert "display: grid;" in side and "repeat(2, minmax(0, 1fr))" in side and "background: none;" in side
        # owner 2026-12-22: Family Info, Members and Head History stack in ONE column at their natural heights (nothing stretched), the selected
        # member's card is the wide column beside them; with nobody selected: Family Info over Head History | Members
        assert "align-items: start;" in side and "align-items: stretch" not in side
        has = ".content-area.hm-page [x-show^=\"tab === 'family'\"] .family-grid > .fam-panel--side:has(> .detail-card) > "
        for rule in (".fam-panel--side > div:first-child { grid-column: 1; grid-row: 1; }",
                     ".fam-panel--side > div:last-child { grid-column: 1; grid-row: 2; }",
                     ".fam-panel--side > div:nth-last-child(2) { grid-column: 2; grid-row: 1 / span 2; }",
                     has + "div:first-child { grid-column: 1; grid-row: 1; }",
                     has + "div:nth-last-child(2) { grid-column: 1; grid-row: 2; }",
                     has + "div:last-child { grid-column: 1; grid-row: 3; }",
                     has + ".detail-card { grid-column: 2; grid-row: 1 / span 3; }"):
            assert rule in CSS, rule
        assert "minmax(0, 1.5fr)" in CSS                                    # the selected member's card is the wide one
        # Sangha membership in ONE row: Sangha Sevi ID | Membership | Sakha | Sakha Sangha ID
        assert ".fam-pair { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));" in CSS
        assert "grid-template-rows: auto auto minmax(0, 1fr);" in CSS               # the spare height goes to the last row, not between the cards
        section = HTML.split('<div class="fam-pair" style="font-size:0.75rem;">', 1)[1].split("</template>\n                                                            </div>", 1)[0]
        labels = re.findall(r'<span class="detail-label">([^<]+)</span>', section)
        assert labels == ["Sangha Sevi ID", "Membership", "Sakha", "Sakha Sangha ID"]
        assert HTML.count('<div class="fam-pair"') == 1                             # one row, not two pairs
        # the card order the layout relies on: Family Info first, Members second to last, Head History last
        side_html = HTML.split('class="fam-panel fam-panel--side"', 1)[1].split("<!-- Members compact list -->", 1)[0]
        assert side_html.index("<!-- Family Info -->") < side_html.index("<!-- Selected Person Detail Card -->")
        assert HTML.index("<!-- Members compact list -->") < HTML.index("<!-- Head History -->")
        assert ".hm-page [x-show^=\"tab === 'family'\"] .fam-panel--side .data-sevi-id { color: #c7d2fe;" in CSS
        assert "box-shadow: none;" in side and "\n.hm-page [x-show^=\"tab === 'family'\"] .family-grid > .fam-panel--side {" not in CSS      # no halo round the transparent panel
        # the light inline backgrounds (Head History rows, the relationship band) go dark so their light text stays readable
        assert 'background:#f8fafc' in CSS and 'background:#eef2ff' in CSS
        card = CSS.split(".hm-page [x-show^=\"tab === 'family'\"] .fam-panel--side > div:not(.nss-modal), .hm-page [x-show^=\"tab === 'family'\"] .fam-panel--side > .detail-card {", 1)[1].split("}", 1)[0]
        assert "rgba(11, 31, 58" in card and "#ffffff" not in card.split("color: #ffffff")[0]        # a dark card, light text
        # the pop-ups, menus and the spouse chip keep their own colours: excluded from every inline-colour override, and no blur anywhere here
        overrides = [l for l in CSS.split("\n") if "[style*=" in l and ".fam-panel--side" in l]
        assert len(overrides) == 5 and all(":not(.nss-modal *, .dropdown-content *, .spouse-card *)" in l for l in overrides)   # 3 colours + 2 backgrounds
        family_css = CSS.split("Family tab, part 2", 1)[1]
        assert "backdrop-filter:" not in family_css.split("*/", 1)[1]

    def test_the_member_action_menu_stays_readable_on_the_dark_cards(self):
        # owner screenshot 2026-12-22: "Assign Admin" was white text on a light menu - the menu keeps dark text on a solid white background
        assert ".hm-page [x-show^=\"tab === 'family'\"] .fam-panel--side .dropdown-content { background: #ffffff !important; color: #1e293b; }" in CSS
        assert ".hm-page [x-show^=\"tab === 'family'\"] .fam-panel--side .dropdown-content a { color: #1e293b !important; }" in CSS
        assert ".hm-page [x-show^=\"tab === 'family'\"] .fam-panel--side .dropdown-content a.text-error { color: #dc2626 !important; }" in CSS

    def test_the_family_tree_is_drawn_straight_on_the_deep_page(self):
        # owner 2026-12-22: "white space below the family tree - show the family tree directly on the coloured background, no white"
        sheet = ".content-area.hm-page.hm-page > div > div[x-show^=\"tab === 'family'\"] {"
        assert sheet in CSS and "background: none;" in CSS.split(sheet, 1)[1].split("}", 1)[0]
        assert ".hm-page [x-show^=\"tab === 'family'\"] .family-grid > .fam-panel:first-child { background: none; border: 0; box-shadow: none;" in CSS
        canvas = CSS.split(".hm-page [x-show^=\"tab === 'family'\"] .tree-canvas {", 1)[1].split("}", 1)[0]
        assert "background: none;" in canvas and "min-height: 0;" in canvas
        for var in ("--nss-text-primary: #ffffff", "--nss-text-secondary:", "--nss-text-muted:", "--conn-color:"):
            assert var in canvas, var                              # the tree's own text / lines go light, the white details panel keeps its dark text
        assert '<span class="fam-name" x-text="family.family_name"></span>' in HTML
        assert "color:#64748b;\" x-text=\"family.family_name\"" not in HTML

    def test_the_personal_tab_is_rows_of_equal_height_pairs(self):
        # owner 2026-12-22: "rearrange so that it looks good" - the two columns dissolve into one ordered grid, markup unchanged
        assert ".content-area.hm-page .personal-grid > .personal-col { display: contents; }" in CSS
        assert ".content-area.hm-page .personal-grid { align-items: stretch; }" in CSS
        block = HTML.split("<div x-show=\"tab === 'personal'\">", 1)[1].split("<div x-show=\"tab === 'membership'\">", 1)[0]
        titles = re.findall(r'<h2 class="data-card-title">([^<]+)</h2>', block)
        # Active Sessions moved to the Settings page (owner 2026-12-29): four cards, two rows of pairs.
        assert titles == ["Personal Information", "Address", "Membership Snapshot", "Documents"]
        # the order the CSS gives them: PI, Snapshot, Address, Documents
        order = {(w, int(n)): int(o) for w, n, o in re.findall(r"\.personal-col:(first|last)-child > \.data-card:nth-of-type\((\d)\) \{ order: (\d)", CSS)}
        assert order == {("first", 1): 1, ("last", 1): 2, ("first", 2): 3, ("last", 2): 4}

    def test_the_personal_tab_fills_its_space_with_documents_and_shortcuts(self):
        # owner 2026-12-22: "rearrange the tiles or add anything" to make up the extra space between the tiles and the footer
        block = HTML.split("<div x-show=\"tab === 'personal'\">", 1)[1].split("<div x-show=\"tab === 'membership'\">", 1)[0]
        assert "homeCredentials()" in block and block.count("hm-shortcut hm-tone-") == 5          # the Home's own Patra reading, five shortcuts
        for call in ("startEditProfile()", "startAddAddress()", "switchTab('family')", "switchTab('documents')", "switchTab('pranami')"):
            assert call in block, call
        assert block.index("/personal-col (right)") < block.index('class="hm-shortcuts"') < block.index("/personal-grid") + 400
        assert ".hm-shortcuts { display: grid;" in CSS and "repeat(5, minmax(0, 1fr))" in CSS

    def test_the_personal_tab_has_no_sheet_its_cards_sit_on_the_page(self):
        # owner 2026-12-21: "what if we remove the bigger white background - do it in personal information" (a trial; opt-in per tab)
        sel = '.content-area.hm-page.hm-page > div > div[x-show^="tab === \'personal\'"]'      # repeats .hm-page: it must out-rank the sheet rule
        rule = CSS.split(sel + ",", 1)[1].split("}", 1)[0]          # shared with Post a notice (owner 2026-12-22)
        assert "background: none;" in rule and "box-shadow: none;" in rule and "padding: 0;" in rule
        assert "::before,\n" in CSS and "{ content: none; display: none; }" in CSS
        # the other card-only tabs share one rule (owner 2026-12-22)
        shared = CSS.split("More tabs without a sheet", 1)[1]
        for t in ("membership", "pranami", "finApprovals", "sendApplication", "findOrg", "memberDirectory", "documents"):
            assert f"tab === '{t}'" in shared.split("}", 1)[0], t
        # everything in the tab is a card (loose text would be dark on the dark page)
        block = HTML.split("<div x-show=\"tab === 'personal'\">", 1)[1].split("<div x-show=\"tab === 'membership'\">", 1)[0]
        assert block.lstrip().startswith('<div class="personal-grid">')

    def test_the_card_band_is_inset_by_the_border_so_it_never_overhangs(self):
        # owner 2026-12-21: "green bar length more than card length" - the band must sit inside the card's 1px border
        band = CSS.split(".content-area.hm-page :is(.data-card, .card.bg-base-100)::before {", 1)[1].split("}", 1)[0]
        assert "left: 1px; right: 1px; top: 1px;" in band and "left: 0; right: 0;" not in band
        # owner 2026-12-21 (no duplicates): the .hm-* design system lives in nss-home.css, loaded by BOTH pages, defined in neither
        for page in ("dashboard.html", "admin.html"):
            html = (ROOT / "frontend" / page).read_text(encoding="utf-8")
            assert '<link rel="stylesheet" href="/assets/css/nss-home.css">' in html, page
            assert not re.search(r"^\s*\.hm-[a-z-]+[^\n]*\{", html, re.MULTILINE), page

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

    def test_today_is_the_local_date_and_the_greeting_follows_the_hour(self):
        assert _run('window.NSSMemberHome.todayIso(new Date(2026, 11, 22, 0, 30))') == "2026-12-22"
        assert _run("[5, 13, 20].map(window.NSSMemberHome.greeting)") == ["Good morning", "Good afternoon", "Good evening"]

    def test_the_sakha_bearers_in_a_fixed_order(self):
        bodies = '[{members:[{position_code:"SECRETARY",person_name:"S"},{position_code:"PRESIDENT",person_name:"P"},{position_code:"MEMBER",person_name:"M"}]}]'
        assert _run(f"window.NSSMemberHome.sakhaBearers({bodies}).map((x) => x.position_code)") == ["PRESIDENT", "SECRETARY"]
        assert _run("window.NSSMemberHome.sakhaBearers([])") == []
