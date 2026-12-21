"""
NSS ERP - the notice board screens (owner request 2026-12-21; notices.js): the Home card and the "Post a notice" tab. DB-free source
checks plus the pure helpers in node: wiring, every API path the mixin calls is a real route, files and links are checked with the
server's limits, and the page repeats no rule the server owns.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from api.main import app

ROOT = Path(__file__).resolve().parents[2]
JS_DIR = ROOT / "frontend" / "assets" / "js"
JS = (JS_DIR / "notices.js").read_text(encoding="utf-8")
DASH_JS = (JS_DIR / "dashboard.js").read_text(encoding="utf-8")
HTML = (ROOT / "frontend" / "dashboard.html").read_text(encoding="utf-8")
NODE = shutil.which("node")


def _post_block() -> str:
    a = HTML.index("═══ Post a notice (owner request 2026-12-21)")
    return HTML[a:HTML.index("═══ Pending Items Tab", a)]


def _run(expr: str):
    script = ("global.window = {}; global.NSS = {};"
              f"eval(require('fs').readFileSync({json.dumps(str(JS_DIR / 'notices.js'))}, 'utf8'));"
              f"console.log(JSON.stringify({expr}));")
    out = subprocess.run([NODE, "-e", script], capture_output=True, text=True, timeout=30)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


class TestWiring:
    def test_script_loads_before_dashboard_js(self):
        assert HTML.index('src="/assets/js/notices.js"') < HTML.index('src="/assets/js/dashboard.js"')

    def test_the_mixin_is_installed(self):
        assert "NSSNotices.install(NSSMemberHome.install(" in DASH_JS and "window.NSSNotices = {" in JS

    def test_the_posting_tab_has_its_title_sidebar_item_and_guards(self):
        assert 'noticePost: "Post a notice",' in DASH_JS
        assert "switchTab('noticePost')" in HTML and 'x-show="canManageNotices"' in HTML
        assert 'tab === "noticePost" && !this.canManageNotices' in DASH_JS            # a restored tab without the permission lands on Home
        assert 'tab === "noticePost") {\n                    this.ntcMgrEnter();' in DASH_JS

    def test_the_live_feed_reloads_the_badge_and_the_tab(self):
        assert "noticesBadge: { background: true, reload: (h) => h.ntcLoadCount() }," in DASH_JS
        assert "noticePost: { reload: (h) => h.ntcMgrLoad({ silent: true }), busy: (h) => h.ntcMgrBusy() }," in DASH_JS
        assert re.search(r'^\s+notice: \["home", "noticesBadge", "noticePost"\]', DASH_JS, re.MULTILINE)

    def test_the_bell_count_is_loaded_at_login(self):
        assert "this.ntcLoadCount();" in DASH_JS


class TestEveryApiPathIsARealRoute:
    def test_paths(self):
        served = {re.sub(r"\{[^}]+\}", "{}", r.path) for r in app.routes if getattr(r, "path", "").startswith("/api/v1/notices")}
        used = set(re.findall(r"\$\{API\}(/[A-Za-z0-9_/{}$.\-]*)", JS))
        norm = {"/api/v1/notices" + re.sub(r"\$\{[^}]+\}", "{}", u).rstrip("/") for u in used}
        for path in norm:
            if "$" in path:             # the pin / unpin choice is a ternary inside the template: both routes are listed below
                continue
            assert path in served or path.rstrip("/") in served, path
        assert "/api/v1/notices/{}/pin" in served and "/api/v1/notices/{}/unpin" in served


class TestThePagesRules:
    def test_no_inline_handlers(self):
        assert not re.search(r"\son(click|change|input)\s*=", _post_block())

    def test_links_are_only_rendered_with_https(self):
        assert 'x-show="ntcSafeUrl(l.link_url)"' in HTML and ':href="ntcSafeUrl(l.link_url)"' in HTML
        assert 'rel="noopener noreferrer"' in HTML

    def test_files_are_downloaded_with_the_session_token(self):
        assert "NSS.downloadFile(" in JS and "download=" not in HTML.split("home-notice-board")[1][:6000]

    def test_the_audience_comes_from_the_scoped_endpoint(self):
        assert "/manage/organizations" in JS

    def test_the_page_never_decides_scope(self):
        assert "actor_scope" not in JS and "NOTICE_MANAGE" in JS            # it only reads the permission to show the button


@pytest.mark.skipif(NODE is None, reason="node is not installed")
class TestTheHelpers:
    def test_file_problems(self):
        assert _run('window.NSSNotices.fileProblem({name:"a.pdf",type:"application/pdf",size:100})') == ""
        assert "only PDF" in _run('window.NSSNotices.fileProblem({name:"a.exe",type:"application/x-msdownload",size:5})')
        assert "at most 2 MB" in _run('window.NSSNotices.fileProblem({name:"a.pdf",type:"application/pdf",size:3000000})')
        assert "empty" in _run('window.NSSNotices.fileProblem({name:"a.pdf",type:"application/pdf",size:0})')

    def test_urls(self):
        assert _run('window.NSSNotices.safeUrl("https://x.org/a")') == "https://x.org/a"
        for bad in ("javascript:alert(1)", "http://x.org", "ftp://x"):
            assert _run(f'window.NSSNotices.safeUrl("{bad}")') == ""

    def test_sizes(self):
        assert _run("window.NSSNotices.sizeLabel(2097152)") == "2.0 MB"
        assert _run("window.NSSNotices.sizeLabel(1500)") == "1 KB"
