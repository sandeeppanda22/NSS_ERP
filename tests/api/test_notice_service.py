"""
NSS ERP - Notice board rules (owner request 2026-12-21): the pure parts of api/services/notice_service.py, the numbers that must
equal the DDL / frontend, and the wiring. DB-free: runs with --noconftest. The database behaviour is tests/api/test_notices.py.
"""
import base64
import re
from pathlib import Path

import pytest
from fastapi import HTTPException

from api.routers import live, notices as R
from api.services import notice_service as NS

ROOT = Path(__file__).resolve().parents[2]
DDL = ROOT / "database" / "ddl" / "17_notices"
JS = ROOT / "frontend" / "assets" / "js"


def _b64(raw: bytes) -> str:
    return base64.b64encode(raw).decode()


PDF = b"%PDF-1.4 sample"
PNG = b"\x89PNG\r\n\x1a\n" + b"x" * 10
JPG = b"\xff\xd8\xff\xe0" + b"x" * 10


class TestFiles:
    def test_each_allowed_type_with_matching_bytes(self):
        assert NS.decode_file("a.pdf", "application/pdf", _b64(PDF))[1:] == ("application/pdf", PDF)
        assert NS.decode_file("a.png", "image/png", _b64(PNG))[1] == "image/png"
        assert NS.decode_file("a.jpg", "image/jpeg", _b64(JPG))[1] == "image/jpeg"

    def test_a_type_outside_the_list_is_refused(self):
        with pytest.raises(HTTPException) as e:
            NS.decode_file("a.exe", "application/x-msdownload", _b64(b"MZ"))
        assert e.value.status_code == 422

    def test_the_bytes_must_match_the_declared_type(self):
        with pytest.raises(HTTPException):
            NS.decode_file("renamed.pdf", "application/pdf", _b64(b"MZ not a pdf"))

    def test_empty_oversized_and_unreadable(self):
        with pytest.raises(HTTPException):
            NS.decode_file("a.pdf", "application/pdf", "")
        with pytest.raises(HTTPException):
            NS.decode_file("a.pdf", "application/pdf", _b64(b"%PDF-" + b"0" * NS.MAX_FILE_BYTES))
        with pytest.raises(HTTPException):
            NS.decode_file("a.pdf", "application/pdf", "!!not base64!!")

    def test_exactly_the_limit_is_fine(self):
        raw = b"%PDF-" + b"0" * (NS.MAX_FILE_BYTES - 5)
        assert len(NS.decode_file("a.pdf", "application/pdf", _b64(raw))[2]) == NS.MAX_FILE_BYTES

    def test_the_name_loses_path_characters(self):
        name = NS.decode_file("../../etc/passwd.pdf", "application/pdf", _b64(PDF))[0]
        assert "/" not in name and "\\" not in name
        assert NS.safe_download_name('a"b\r\nc.pdf') == "a_b__c.pdf"


class TestLinks:
    def test_https_only(self):
        assert NS.check_link(" Form ", "https://example.org/a") == ("Form", "https://example.org/a")
        for bad in ("http://x.org", "javascript:alert(1)", "ftp://x.org", "https://", "https://a b"):
            with pytest.raises(HTTPException):
                NS.check_link("x", bad)

    def test_at_most_five(self):
        class L:
            label, url = "x", "https://x.org"
        assert len(NS.check_links([L()] * NS.MAX_LINKS)) == NS.MAX_LINKS
        with pytest.raises(HTTPException):
            NS.check_links([L()] * (NS.MAX_LINKS + 1))


class TestText:
    def test_required_and_capped(self):
        assert NS.clean_text("  hi ", "T") == "hi"
        with pytest.raises(HTTPException):
            NS.clean_text("   ", "T")
        with pytest.raises(HTTPException):
            NS.clean_text("x" * 201, "T", 200)


class TestNumbersEqualTheDdl:
    """One definition of each number: the DDL CHECKs / guards, the service and the page script must agree."""

    def test_file_limits_in_the_ddl(self):
        sql = (DDL / "04_notice_attachment.sql").read_text()
        assert f"BETWEEN 1 AND {NS.MAX_FILE_BYTES}" in sql
        for ctype in NS.ALLOWED_FILE_TYPES:
            assert f"'{ctype}'" in sql
        assert len(re.findall(r"'(?:application|image)/[a-z]+'", sql.split("chk_notice_attachment_type")[1].split(")")[0])) == len(NS.ALLOWED_FILE_TYPES)

    def test_counts_in_the_guard(self):
        sql = (DDL / "06_notice_guards.sql").read_text()
        assert NS.MAX_LINKS == NS.MAX_FILES == 5
        assert sql.count(">= 5") == 2 and "at most 5 links" in sql and "at most 5 files" in sql

    def test_title_length_in_the_ddl(self):
        assert f"VARCHAR({NS.MAX_TITLE})" in (DDL / "01_notice.sql").read_text()

    def test_posting_org_types_exist_as_master_data(self):
        seed = (ROOT / "database" / "seed" / "01_foundation" / "02_master_data.sql").read_text()
        for code in NS.POSTING_ORG_TYPES:
            assert f"'{code}'" in seed, code

    def test_the_page_script_has_the_same_limits(self):
        js = (JS / "notices.js").read_text()
        assert f"MAX_FILES = {NS.MAX_FILES}" in js and f"MAX_LINKS = {NS.MAX_LINKS}" in js and f"MAX_FILE_BYTES = {NS.MAX_FILE_BYTES}" in js
        for ctype in NS.ALLOWED_FILE_TYPES:
            assert f'"{ctype}"' in js


class TestAuditRedaction:
    def test_the_file_bytes_never_reach_the_audit_tables(self):
        trigger = (ROOT / "database" / "ddl" / "01_foundation" / "15_audit_trigger.sql").read_text()
        assert "'notice_attachment'" in trigger and "ARRAY['file_data']" in trigger


class TestRecursionIsGuarded:
    def test_the_ancestor_walk_uses_the_shared_guard(self):
        import inspect
        src = inspect.getsource(NS.ancestor_org_pks)
        assert "recursive_guard" in src and "recursive_anchor_cols" in src and "recursive_step_cols" in src


class TestAudienceSql:
    def test_published_active_and_a_target_that_reaches_the_member(self):
        sql = NS.VISIBLE_TO_MEMBER_SQL
        assert "notice_status = 'PUBLISHED'" in sql and "n.is_active = TRUE" in sql
        assert "t.organization_pk = ANY(%(exact)s::uuid[])" in sql and "include_sub_organizations = TRUE" in sql and "%(anc)s" in sql


class TestWiring:
    def test_manage_routes_need_the_permission(self):
        import inspect
        for name in ("manage_list", "manage_reference", "manage_audience_options", "create_notice", "change_notice", "pin_notice",
                     "unpin_notice", "archive_notice", "add_attachment", "remove_attachment"):
            assert "_MANAGE" in str(inspect.signature(getattr(R, name))), name

    def test_member_routes_are_login_only(self):
        import inspect
        for name in ("my_notices", "unseen_count", "mark_all_seen", "get_notice", "download_attachment", "mark_seen"):
            assert "get_current_user" in str(inspect.signature(getattr(R, name))), name

    def test_every_poster_write_checks_scope(self):
        import inspect
        for name in ("change_notice", "pin_notice", "archive_notice", "add_attachment", "remove_attachment"):
            src = inspect.getsource(getattr(R, name))
            assert "_require_poster" in src or "_pin(" in src, name
        assert "require_org_in_scope" in inspect.getsource(R.create_notice)

    def test_the_live_feed_watches_the_notice_tables_but_not_what_a_member_read(self):
        for t in ("notice", "notice_target", "notice_link", "notice_attachment"):
            assert t in live.LIVE_FEED_TABLES
        assert "notice_seen" not in live.LIVE_FEED_TABLES
        triggers = (ROOT / "database" / "ddl" / "12_live_refresh" / "02_live_change_triggers.sql").read_text()
        for t in ("notice", "notice_target", "notice_link", "notice_attachment"):
            assert f"'{t}'" in triggers

    def test_build_scripts_wire_the_same_files(self):
        files = ["01_notice.sql", "02_notice_target.sql", "03_notice_link.sql", "04_notice_attachment.sql", "05_notice_seen.sql",
                 "06_notice_guards.sql"]
        for script in ("database/scripts/02_build.sh", "database/scripts/02_build.ps1", "render_build.sh"):
            text = (ROOT / script).read_text().replace("\\", "/")
            for f in files:
                assert f"17_notices/{f}" in text, (script, f)
            assert "01_notice_reference_patch.sql" in text and "14_notice_permissions_patch.sql" in text, script

    def test_the_permission_patch_grants_five_roles(self):
        sql = (ROOT / "database" / "seed" / "00_bootstrap" / "14_notice_permissions_patch.sql").read_text()
        assert len(re.findall(r"\('NSS_ERP_[A-Z_]+', 'NOTICE_MANAGE'\)", sql)) == 5
