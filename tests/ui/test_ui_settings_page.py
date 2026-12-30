"""
NSS ERP — the Settings TAB (owner decisions 2026-12-28 / 12-29; a tab of the member dashboard AND of the Admin Console,
not a page - owner 2026-12-29, option B: both show every section the person may use). DB-free checks.

    python3 -m pytest tests/ui/test_ui_settings_page.py --noconftest

Reads the pages and scripts as text, and runs the Settings mixin in node to prove it installs into a host without
overwriting anything and keeps its getters live. Nothing here opens a browser.
"""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
FRONT = ROOT / "frontend"
JS = FRONT / "assets" / "js"
ADMIN = (FRONT / "admin.html").read_text(encoding="utf-8")
ADMIN_JS = (JS / "admin.js").read_text(encoding="utf-8")
DASH = (FRONT / "dashboard.html").read_text(encoding="utf-8")
DASH_JS = (JS / "dashboard.js").read_text(encoding="utf-8")
SETTINGS_JS = (JS / "settings.js").read_text(encoding="utf-8")
SYSTEM_JS = (JS / "system-settings.js").read_text(encoding="utf-8")


def _block(html: str) -> str:
    return html.split("<!-- SETTINGS:begin -->", 1)[1].split("<!-- SETTINGS:end -->", 1)[0]


def _norm(text: str) -> str:
    return "\n".join(line.strip() for line in text.strip().splitlines())


BLOCK = _block(ADMIN)


class TestATabNotAPage:

    def test_the_page_is_gone(self):
        assert not (FRONT / "settings.html").exists()
        main = (ROOT / "api" / "main.py").read_text(encoding="utf-8")
        assert '"/settings"' not in main and "settings.html" not in main

    def test_nothing_links_to_the_old_page(self):
        for name, text in (("admin.html", ADMIN), ("dashboard.html", DASH), ("admin.js", ADMIN_JS), ("dashboard.js", DASH_JS)):
            assert 'href="/settings' not in text, name

    def test_one_block_on_both_pages_and_the_two_copies_are_identical(self):
        assert ADMIN.count("<!-- SETTINGS:begin -->") == 1 and DASH.count("<!-- SETTINGS:begin -->") == 1
        assert _norm(_block(ADMIN)) == _norm(_block(DASH))

    def test_the_block_is_the_tab_of_each_page(self):
        assert "<div x-show=\"activeTab === 'settings'\" x-cloak>" in ADMIN
        assert "<div x-show=\"tab === 'settings'\" x-cloak>" in DASH
        before_admin = ADMIN.split("<!-- SETTINGS:begin -->", 1)[0]
        assert before_admin.rstrip().endswith("<div x-show=\"activeTab === 'settings'\" x-cloak>")
        before_dash = DASH.split("<!-- SETTINGS:begin -->", 1)[0]
        assert before_dash.rstrip().endswith("<div x-show=\"tab === 'settings'\" x-cloak>")

    def test_both_sidebars_open_the_tab(self):
        assert ADMIN.count("@click=\"activeTab = 'settings'; stEnter()\"") == 1
        assert DASH.count("@click=\"switchTab('settings')\"") == 1

    def test_the_g_beside_the_email_opens_sign_in_and_security(self):
        assert "@click.prevent=\"stWant('security'); switchTab('settings')\"" in DASH

    def test_both_pages_load_what_the_tab_uses(self):
        for page, name in ((ADMIN, "admin.html"), (DASH, "dashboard.html")):
            for script in ("password-delivery.js", "google-sign-in.js", "google-link.js", "system-settings.js", "settings.js",
                           "nss-password.js", "nss-datepicker.js", "live-refresh.js"):
                assert f'<script src="/assets/js/{script}"></script>' in page, (name, script)
            for css in ("nss-modal.css", "settings.css"):
                assert f'<link rel="stylesheet" href="/assets/css/{css}">' in page, (name, css)
            links = re.findall(r'<link rel="stylesheet" href="(/assets/css/[^"]+)"', page)
            assert links[-1] == "/assets/css/nss-theme.css", name
            assert page.index("system-settings.js") < page.index('src="/assets/js/settings.js"'), name

    def test_the_dashboard_has_a_toast_for_the_tabs_messages(self):
        assert DASH.count('class="toast-notification"') == 1 and ADMIN.count('class="toast-notification"') == 1

    def test_no_inline_handlers_and_no_double_init(self):
        assert not re.search(r"\son[a-z]+=", BLOCK)
        assert 'x-init="init()"' not in BLOCK


class TestTheHosts:

    @pytest.mark.parametrize("src", [ADMIN_JS, DASH_JS], ids=["admin", "dashboard"])
    def test_installed_once_and_titled(self, src):
        assert src.count("return NSSLiveRefresh.install(NSSSettings.install(") == 1
        assert 'settings: "Settings",' in src
        assert "settings: { reload: (h) => h.stLiveReload(), busy: (h) => h.stLiveBusy() }," in src

    @pytest.mark.parametrize("src", [ADMIN_JS, DASH_JS], ids=["admin", "dashboard"])
    def test_the_system_section_is_on_the_live_feed(self, src):
        live = src.split("// LIVE_TABLE_TABS:begin", 1)[1].split("// LIVE_TABLE_TABS:end", 1)[0]
        for table in ("system_setting", "festival_master", "festival_calendar_date"):
            line = re.search(rf"^\s+{table}: \[([^\]]*)\]", live, re.M)
            assert line and '"settings"' in line.group(1), table

    def test_a_refresh_on_the_tab_reopens_it(self):
        assert "settings: () => this.stEnter()," in ADMIN_JS                       # admin: the address's #settings
        assert 'if (tab === "settings") return "settings";' in ADMIN_JS and "settings: true," in ADMIN_JS   # restricted admins too
        assert '} else if (tab === "settings") {\n                    this.stEnter();' in DASH_JS
        assert 'this.tab === "settings" ||' in DASH_JS                              # the dashboard's direct load

    def test_the_dashboard_sheet_has_its_colour(self):
        css = (FRONT / "assets" / "css" / "nss-home.css").read_text(encoding="utf-8")
        assert ".hm-page [x-show^=\"tab === 'settings'\"]" in css


class TestTheSections:

    @pytest.mark.parametrize("section", ["security", "notifications", "members", "app", "system"])
    def test_every_section_is_named_once_and_drawn(self, section):
        assert f'{{ key: "{section}", label:' in SETTINGS_JS
        assert f"stSection === '{section}'" in BLOCK

    def test_only_the_sections_the_server_lists_are_shown(self):
        assert "return !!(this.stOverview && this.stOverview.sections.includes(key));" in SETTINGS_JS
        assert 'x-for="s in stVisibleSections()"' in BLOCK
        assert "if (!this.stHas(key)) return;" in SETTINGS_JS

    def test_the_last_section_is_remembered(self):
        assert 'const SECTION_KEY = "nss_settings_section";' in SETTINGS_JS
        assert "sessionStorage.setItem(SECTION_KEY, key);" in SETTINGS_JS

    def test_the_system_section_and_its_three_popups_are_in_the_block_once(self):
        for popup in ('<template x-if="ssModalOpen">', '<template x-if="seqModalOpen">', '<template x-if="fcModalOpen">'):
            assert BLOCK.count(popup) == 1 and ADMIN.count(popup) == 1 and DASH.count(popup) == 1, popup
        assert "<div x-show=\"stSection === 'system'\" x-cloak>" in BLOCK

    def test_a_members_password_uses_the_shared_piece_and_endpoint(self):
        members = BLOCK.split("SECTION: Members of my Sakha", 1)[1].split("Message choices: ONE table", 1)[0]
        assert "x-password-delivery=\"'stMPwForm'\" data-field=\"new_password\"" in members
        assert 'data-account="stMSelected.user_account_pk"' in members
        assert "/reset-password`" in SETTINGS_JS and 'NSSPasswordDelivery.fields(this.stMPwForm, "new_password")' in SETTINGS_JS

    def test_one_table_serves_my_choices_and_a_members(self):
        assert BLOCK.count('class="st-pref-table"') == 1
        assert '@change="stTogglePref(cat.code, ch.code)"' in BLOCK
        assert 'if (this.stSection === "members") return this.stMTogglePref(category, channel);' in SETTINGS_JS
        assert SETTINGS_JS.count("async _stPutPref(") == 1

    def test_one_switch_text_or_whatsapp_for_mine_and_a_members(self):
        """Owner 2026-12-29: text messages by default; WhatsApp instead (then no texts); one switch per member."""
        table_card = BLOCK.split("Message choices: ONE table", 1)[1].split("SECTION: App settings", 1)[0]
        assert table_card.count('@change="stTogglePhone()"') == 1
        assert ':checked="stPrefsShown().phone.use_whatsapp"' in table_card
        assert "Use WhatsApp instead of text messages on the mobile" in table_card
        assert "/notifications/phone`" in SETTINGS_JS and '"/api/v1/settings/notifications/phone"' in SETTINGS_JS
        assert "JSON.stringify({ use_whatsapp: !data.phone.use_whatsapp })" in SETTINGS_JS
        assert "Coming soon" not in BLOCK                                   # a channel not set up says "Not set up yet"

    def test_a_secret_box_is_a_password_box_and_never_filled_in(self):
        assert ":type=\"s.secret ? 'password' : 'text'\"" in BLOCK
        assert 'draft[s.key] = s.secret ? "" : (s.value || "");' in SETTINGS_JS

    def test_there_is_a_test_email_button(self):
        assert '@click="stAppTest()"' in BLOCK and "/api/v1/settings/app/test-email" in SETTINGS_JS

    def test_every_password_box_can_be_shown(self):
        boxes = re.findall(r'<input type="password"[^>]*>', BLOCK)
        assert len(boxes) >= 6 and all("x-pw-reveal" in b for b in boxes), boxes


class TestNoNameClashes:

    def _names(self, src, indent):
        return set(re.findall(rf"^{indent}(?:async |get )?([A-Za-z_][A-Za-z0-9_]*)[(:]", src, re.M))

    def test_every_settings_name_is_prefixed_except_the_toast(self):
        own = self._names(SETTINGS_JS, " " * 12)
        assert own
        loose = {n for n in own if not re.match(r"^_?st[A-Z]|^ST_", n)}
        assert loose == {"toast", "toastType", "showToast"}, loose

    @pytest.mark.parametrize("src", [ADMIN_JS, DASH_JS], ids=["admin", "dashboard"])
    def test_the_hosts_define_none_of_its_names(self, src):
        """install() skips a name the host already has - a clash would silently drop the tab's method."""
        names = (self._names(SETTINGS_JS, " " * 12) | self._names(SYSTEM_JS, " " * 12)) - {"toast", "toastType", "showToast"}
        host = self._names(src, " " * 8)
        assert names & host == set(), names & host


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
class TestTheMixinInNode:

    def _run(self, host, expr):
        code = ("const window = {}; const sessionStorage = { getItem() { return null; }, setItem() {} };\n"
                + SYSTEM_JS + "\n" + SETTINGS_JS + "\n"
                + f"const host = {host};\nwindow.NSSSettings.install(host);\n"
                + f"console.log(JSON.stringify({expr}));")
        out = subprocess.run(["node", "-e", code], capture_output=True, text=True, timeout=30)
        assert out.returncode == 0, out.stderr
        return json.loads(out.stdout)

    def test_the_system_code_comes_with_it_and_its_getters_stay_live(self):
        host = "{ currentUser: { permissions: ['FOUNDATION_MANAGE'] } }"
        assert self._run(host, "host.canManageSettings") is True
        assert self._run(host, "(host.currentUser.permissions = [], host.canManageSettings)") is False
        assert self._run(host, "typeof host.stEnter + ',' + typeof host.loadFestivalCalendar") == "function,function"

    def test_the_hosts_own_toast_is_kept(self):
        host = "{ showToast() { return 'host'; } }"
        assert self._run(host, "host.showToast()") == "host"
        assert self._run("{}", "typeof host.showToast") == "function"

    def test_only_listed_sections_open(self):
        host = "{ stOverview: { sections: ['security', 'notifications'] }, stLoadPrefs() {}, stLoadSessions() {} }"
        assert self._run(host, "(host.stGo('app'), host.stSection)") == "security"
        assert self._run(host, "(host.stGo('notifications'), host.stSection)") == "notifications"
        assert self._run(host, "host.stVisibleSections().map(s => s.key)") == ["security", "notifications"]

    def test_the_live_reload_touches_only_the_system_section_and_the_closure_requests(self):
        # owner 2026-12-29: Security reloads my request to close my login, Members the waiting requests; nothing else moves
        host = ("{ stSection: 'notifications', reloadSettings() { return 1; }, loadFestivalCalendar() { return 2; }, "
                "stLoadClosure() { return 'mine'; }, stLoadClosureRequests() { return 'theirs'; } }")
        assert self._run(host, "host.stLiveReload()") is None
        assert self._run(host, "host.stLiveBusy()") is False
        assert self._run(host, "(host.stSection = 'security', host.stLiveReload())") == "mine"
        assert self._run(host, "(host.stSection = 'members', host.stLiveReload())") == "theirs"
        assert self._run(host, "(host.stClosureBusy = true, host.stLiveBusy())") is True

    def test_the_note_under_the_switch(self):
        no_mobile = "{ has_mobile: false, channel: 'SMS', options: [] }"
        assert "no mobile number" in self._run("{}", f"host.stPhoneNote({no_mobile})")
        not_ready = "{ has_mobile: true, channel: 'WHATSAPP', options: [{ code: 'WHATSAPP', available: false }] }"
        assert self._run("{}", f"host.stPhoneNote({not_ready})").startswith("WhatsApp messages are not set up yet")
        ready = "{ has_mobile: true, channel: 'SMS', options: [{ code: 'SMS', available: true }] }"
        assert self._run("{}", f"host.stPhoneNote({ready})") == ""
