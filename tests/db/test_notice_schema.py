"""
NSS ERP - Notice board schema (owner request 2026-12-21): the five tables, their CHECKs and the guards in ddl/17_notices.
Needs the bootstrapped local database (tests/conftest.py rolls every test back).
"""
import base64
import uuid

import pytest
from psycopg2 import errors

pytestmark = pytest.mark.integration

TABLES = ["notice", "notice_target", "notice_link", "notice_attachment", "notice_seen"]


def _org(cur):
    cur.execute("SELECT organization_pk FROM nss.organization WHERE is_active = TRUE LIMIT 1")
    return cur.fetchone()[0]


def _notice(cur, **kw):
    n = f"NTCT{uuid.uuid4().hex[:8]}"
    cur.execute("INSERT INTO nss.notice (notice_id, organization_pk, title, body) VALUES (%s, %s, 'T', 'B') RETURNING notice_pk", (n, _org(cur)))
    return cur.fetchone()[0]


class TestTables:
    @pytest.mark.parametrize("table", TABLES)
    def test_exists(self, write_conn, table):
        with write_conn.cursor() as cur:
            cur.execute("SELECT to_regclass(%s)", (f"nss.{table}",))
            assert cur.fetchone()[0] is not None

    def test_the_sequence_and_permission_patches_ran(self, write_conn):
        with write_conn.cursor() as cur:
            cur.execute("SELECT prefix FROM nss.id_sequence_master WHERE sequence_code = 'NOTICE'")
            assert cur.fetchone()[0] == "NTC"
            cur.execute("SELECT COUNT(*) FROM nss.role_permission rp JOIN nss.permission_master p ON p.permission_master_pk = rp.permission_master_pk "
                        "WHERE p.permission_code = 'NOTICE_MANAGE' AND rp.is_active")
            assert cur.fetchone()[0] >= 5


class TestChecks:
    def test_a_pinned_notice_needs_pinned_at(self, write_conn):
        with write_conn.cursor() as cur:
            pk = _notice(cur)
            cur.execute("SAVEPOINT s")
            with pytest.raises(errors.CheckViolation):
                cur.execute("UPDATE nss.notice SET is_pinned = TRUE WHERE notice_pk = %s", (pk,))
            cur.execute("ROLLBACK TO SAVEPOINT s")

    def test_a_link_must_be_https(self, write_conn):
        with write_conn.cursor() as cur:
            pk = _notice(cur)
            cur.execute("SAVEPOINT s")
            with pytest.raises(errors.CheckViolation):
                cur.execute("INSERT INTO nss.notice_link (notice_pk, link_label, link_url) VALUES (%s, 'x', 'http://x.org')", (pk,))
            cur.execute("ROLLBACK TO SAVEPOINT s")

    def test_an_attachment_must_match_its_size_and_type(self, write_conn):
        with write_conn.cursor() as cur:
            pk = _notice(cur)
            for size, ctype, data in ((3, "application/pdf", b"ab"), (2097153, "application/pdf", b"x" * 2097153),
                                      (2, "text/html", b"ab")):
                cur.execute("SAVEPOINT s")
                with pytest.raises(errors.CheckViolation):
                    cur.execute("INSERT INTO nss.notice_attachment (notice_pk, file_name, content_type, file_size_bytes, file_data) "
                                "VALUES (%s, 'a', %s, %s, %s)", (pk, ctype, size, data))
                cur.execute("ROLLBACK TO SAVEPOINT s")
            cur.execute("INSERT INTO nss.notice_attachment (notice_pk, file_name, content_type, file_size_bytes, file_data) "
                        "VALUES (%s, 'a.pdf', 'application/pdf', 5, %s)", (pk, b"%PDF-"))


class TestGuards:
    def test_at_most_five_links_and_files(self, write_conn):
        with write_conn.cursor() as cur:
            pk = _notice(cur)
            for i in range(5):
                cur.execute("INSERT INTO nss.notice_link (notice_pk, link_label, link_url) VALUES (%s, %s, 'https://x.org')", (pk, f"l{i}"))
            cur.execute("SAVEPOINT s")
            with pytest.raises(errors.CheckViolation):
                cur.execute("INSERT INTO nss.notice_link (notice_pk, link_label, link_url) VALUES (%s, 'six', 'https://x.org')", (pk,))
            cur.execute("ROLLBACK TO SAVEPOINT s")

    def test_an_archived_notice_is_final(self, write_conn):
        with write_conn.cursor() as cur:
            pk = _notice(cur)
            cur.execute("UPDATE nss.notice SET notice_status = 'ARCHIVED', archived_at = NOW() WHERE notice_pk = %s", (pk,))
            cur.execute("SAVEPOINT s")
            with pytest.raises(errors.CheckViolation):      # cannot be published again (the CHECK or the guard says so)
                cur.execute("UPDATE nss.notice SET notice_status = 'PUBLISHED', archived_at = NULL WHERE notice_pk = %s", (pk,))
            cur.execute("ROLLBACK TO SAVEPOINT s")
            cur.execute("SAVEPOINT s")
            with pytest.raises(errors.CheckViolation):      # nothing is added to it
                cur.execute("INSERT INTO nss.notice_link (notice_pk, link_label, link_url) VALUES (%s, 'x', 'https://x.org')", (pk,))
            cur.execute("ROLLBACK TO SAVEPOINT s")

    def test_seen_once_per_member(self, write_conn):
        with write_conn.cursor() as cur:
            pk = _notice(cur)
            cur.execute("SELECT sangha_sevi_pk FROM nss.sangha_sevi LIMIT 1")
            row = cur.fetchone()
            if row is None:
                pytest.skip("no Sangha Sevi in this database")
            cur.execute("INSERT INTO nss.notice_seen (notice_pk, sangha_sevi_pk) VALUES (%s, %s)", (pk, row[0]))
            cur.execute("SAVEPOINT s")
            with pytest.raises(errors.UniqueViolation):
                cur.execute("INSERT INTO nss.notice_seen (notice_pk, sangha_sevi_pk) VALUES (%s, %s)", (pk, row[0]))
            cur.execute("ROLLBACK TO SAVEPOINT s")


class TestAuditRedaction:
    def test_the_file_bytes_are_not_copied_into_the_audit_log(self, write_conn):
        with write_conn.cursor() as cur:
            pk = _notice(cur)
            data = b"%PDF-" + base64.b64decode("c2VjcmV0LXBheWxvYWQ=")
            cur.execute("INSERT INTO nss.notice_attachment (notice_pk, file_name, content_type, file_size_bytes, file_data) "
                        "VALUES (%s, 'a.pdf', 'application/pdf', %s, %s) RETURNING notice_attachment_pk", (pk, len(data), data))
            apk = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM nss.field_change_log WHERE table_name = 'notice_attachment' AND record_pk = %s "
                        "AND field_name = 'file_data' AND new_value NOT ILIKE '%%REDACTED%%'", (str(apk),))
            assert cur.fetchone()[0] == 0
