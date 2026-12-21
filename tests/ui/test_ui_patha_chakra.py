"""
NSS ERP — the dashboard's Patha Chakra tab (owner 2026-12-20; ORG-BR-110..120; patha-chakra.js). DB-free source checks: the tab is
wired (script, mixin, title, sidebar, refresh, live feed), every API path the mixin calls is a real route, the page shows what the
server allows (can_* flags) and repeats no rule, and the shared x-show rule holds.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
JS = (ROOT / "frontend" / "assets" / "js" / "patha-chakra.js").read_text(encoding="utf-8")
DASH_JS = (ROOT / "frontend" / "assets" / "js" / "dashboard.js").read_text(encoding="utf-8")
HTML = (ROOT / "frontend" / "dashboard.html").read_text(encoding="utf-8")
CONFIG = (ROOT / "frontend" / "assets" / "js" / "nss-config.js").read_text(encoding="utf-8")


def _tab_block() -> str:
    a = HTML.index("<!-- ── Patha Chakra (owner 2026-12-20")
    return HTML[a:HTML.index("<!-- ── Events (Programmes & Events, Tier 8; SOL-MOD21-006) ──", a)]


class TestWiring:
    def test_the_script_is_loaded_before_dashboard_js(self):
        assert HTML.index('src="/assets/js/patha-chakra.js"') < HTML.index('src="/assets/js/dashboard.js"')

    def test_the_mixin_is_installed(self):
        assert "NSSPathaChakra.install(NSSEventsMember.install({" in DASH_JS
        assert "window.NSSPathaChakra = {" in JS

    def test_the_tab_has_its_title_sidebar_item_and_refresh(self):
        assert 'pathaChakra: "Patha Chakra",' in DASH_JS
        assert "switchTab('pathaChakra')" in HTML and 'x-show="pcBadgeCount > 0"' in HTML
        assert 'tab === "pathaChakra") {\n                    this.pcEnter();' in DASH_JS
        assert 'this.tab === "pathaChakra"' in DASH_JS                        # a page refresh keeps the tab filled
        assert "this.pcLoadBadge();" in DASH_JS

    def test_the_live_feed_reloads_the_tab_and_the_badge(self):
        assert 'pathaChakra: { reload: (h) => h.pcEnter({ silent: true })' in DASH_JS
        assert 'pathaChakraBadge: { background: true, reload: (h) => h.pcLoadBadge() }' in DASH_JS


class TestTheApiItCalls:
    def test_every_path_is_a_real_route(self):
        """Each call's fixed start (before any ${...} or ?query) must begin a registered /api/v1/patha-chakra route."""
        from api.main import app
        base = "/api/v1/patha-chakra"
        routes = [r.path for r in app.routes if r.path.startswith(base)]
        called = re.findall(r'_pc(?:Get|Send)\((?:"[A-Z]+", )?[`"](/[^`"]*)', JS)
        assert len(called) >= 10, called
        for path in called:
            fixed = path.split("${")[0].split("?")[0].rstrip("/")
            if not fixed:                                                        # e.g. `/${orgPk}/members`: starts with a parameter
                continue
            assert any(r.startswith(base + fixed) for r in routes), path

    def test_the_geography_lists_are_the_public_ones(self):
        assert 'basePath: "/api/v1/register"' in JS                             # a plain member can read them


class TestThePageShowsWhatTheServerAllows:
    def test_the_buttons_follow_the_server_flags(self):
        block = _tab_block()
        for flag in ("pc.app.can_send", "pc.app.can_change", "pc.app.can_withdraw", "pc.app.can_decide",
                     "pc.chakra.can_add_members", "pc.chakra.can_remove_members", "pc.chakra.can_ask_reactivation",
                     "pc.my.can_apply || pc.my.can_start_as_admin", "pc.my.is_parichalak"):
            assert flag in block, flag

    def test_a_rejection_and_a_removal_ask_for_a_reason(self):
        assert 'if (!approve && !remarks) { this.pc.error = "Say why the application is rejected."; return; }' in JS
        assert "Say why the member is removed" in JS

    def test_no_display_flex_inline_on_an_x_show_element(self):
        for tag in re.findall(r"<[^>]*x-show=[^>]*>", _tab_block()):
            assert "display:flex" not in tag.replace(" ", ""), tag

    def test_the_labels_live_in_nss_config(self):
        for key in ("PC_APPLICATION_STATUS", "PC_MEMBER_STATUS", "PC_ANSWER_LABELS", "PC_END_REASON_LABELS", "PC_HISTORY_LABELS"):
            assert f"{key}:" in CONFIG, key

    def test_every_history_step_has_a_label(self):
        ddl = (ROOT / "database" / "ddl" / "02_organization" / "14_patha_chakra_history.sql").read_text(encoding="utf-8")
        steps = set(re.findall(r"'([A-Z_]+)'", ddl[ddl.index("chk_pc_history_event"):ddl.index("chk_pc_history_reason")]))
        block = CONFIG[CONFIG.index("PC_HISTORY_LABELS:"):CONFIG.index("pcLabel(map, code)")]
        for step in steps:
            assert f"{step}:" in block, step
