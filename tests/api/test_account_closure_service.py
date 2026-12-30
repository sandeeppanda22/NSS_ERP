"""
NSS ERP - a member's request to close their login (owner decision 2026-12-29, point 1: A). DB-free (run with
--noconftest): the shared close_account(), the statuses, the pages. The database flow is in tests/api/test_account_closure.py.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def test_delete_account_and_an_approved_request_close_a_login_the_same_one_way():
    admin = _read("api/routers/admin.py")
    delete = admin[admin.index("def delete_user"):admin.index("# ── GET /users/{pk}/roles")]
    assert "account_closure_service.close_account(" in delete
    assert "UPDATE nss.user_role" not in delete and "UPDATE nss.admin_scope" not in delete    # no second copy
    service = _read("api/services/account_closure_service.py")
    assert service.count("def close_account") == 1
    decide = service[service.index("def decide"):]
    assert "close_account(cur, req[\"user_account_pk\"]" in decide


def test_nothing_is_erased():
    service = _read("api/services/account_closure_service.py")
    close = service[service.index("def close_account"):service.index("# ── the member's request")]
    for table in ("nss.person", "nss.sangha_sevi", "nss.membership_sakha_affiliation"):
        assert f"UPDATE {table}" not in close and f"DELETE FROM {table}" not in close
    assert "DELETE FROM" not in service


def test_an_administrator_never_decides_their_own_request_and_scope_is_checked():
    decide = _read("api/services/account_closure_service.py").split("def decide", 1)[1]
    assert "Another administrator has to decide on your own request." in decide
    assert "require_person_in_scope(cur, user, req[\"person_pk\"]" in decide
    assert "Say why the request is refused." in decide


def test_the_statuses_match_the_table_check():
    from api.services import account_closure_service as AC
    ddl = _read("database/ddl/06_authentication/09_account_closure_request.sql")
    listed = re.search(r"request_status IN \(([^)]*)\)", ddl).group(1)
    assert [v.strip().strip("'") for v in listed.split(",")] == [AC.PENDING, AC.APPROVED, AC.REFUSED, AC.WITHDRAWN]
    assert "uq_account_closure_request_one_pending" in ddl


def test_deciding_needs_the_same_permission_as_deleting_an_account():
    from api.services import account_closure_service as AC
    assert AC.DECIDE_PERMISSIONS == ("ADMIN_USER_MANAGE", "PERSON_MANAGE")
    assert 'require_any_permission("ADMIN_USER_MANAGE", "PERSON_MANAGE")' in _read("api/routers/admin.py")


def test_the_table_is_in_every_build_and_validate_script_and_on_the_live_feed():
    for script in ("database/scripts/02_build.sh", "database/scripts/02_build.ps1", "render_build.sh"):
        assert "09_account_closure_request.sql" in _read(script), script
    for script in ("database/scripts/03_validate.sh", "database/scripts/03_validate.ps1"):
        assert "account_closure_request" in _read(script), script
    from api.routers.live import LIVE_FEED_TABLES
    assert {"account_closure_request", "registration_guardian_consent"} <= LIVE_FEED_TABLES
    assert "email_outbox" not in LIVE_FEED_TABLES


def test_both_settings_pages_carry_the_same_closure_cards():
    for page in ("frontend/dashboard.html", "frontend/admin.html"):
        html = _read(page)
        block = html[html.index("<!-- SETTINGS:begin -->"):html.index("<!-- SETTINGS:end -->")]
        assert "stAskClosure()" in block and "stWithdrawClosure()" in block, page
        assert 'x-for="r in stClosureRequests"' in block and "stDecideClosure(r, true)" in block, page
    js = _read("frontend/assets/js/settings.js")
    assert 'if (key === "security") { this.stLoadSessions(); this.stLoadClosure(); }' in js
    assert 'else if (key === "members") this.stLoadClosureRequests();' in js
    for script in ("frontend/assets/js/dashboard.js", "frontend/assets/js/admin.js"):
        assert 'account_closure_request: ["settings"]' in _read(script), script
