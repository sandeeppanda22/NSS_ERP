"""
NSS ERP - the audit trigger never copies a sign-in secret or a device detail into the two audit logs
(owner 2026-12-29, 15_audit_trigger.sql v1.7; recorded in CROSS_MODULE_PRINCIPLES.md section 7.1).

The change itself is still logged (field, action, actor, time); only the VALUE becomes "[REDACTED]".
TestTheTriggerSource is DB-free (run with --noconftest); TestTheLogs needs the bootstrapped local database
(tests/conftest.py rolls every test back).
"""
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
TRIGGER = ROOT / "database" / "ddl" / "01_foundation" / "15_audit_trigger.sql"
PRINCIPLES = ROOT / "docs" / "03_Solution" / "architecture" / "CROSS_MODULE_PRINCIPLES.md"

REDACTED = {
    "user_account": ["password_hash"],
    "password_history": ["password_hash"],
    "password_reset_token": ["otp_hash", "ip_address"],
    "user_session": ["ip_address", "user_agent", "device_label"],
}
SECRET = "plain-secret-value-7f3c"


class TestTheTriggerSource:
    def test_every_new_column_is_in_the_redaction_list(self):
        sql = TRIGGER.read_text(encoding="utf-8")
        assert "WHEN TG_TABLE_NAME IN ('user_account', 'password_history')\n                                   THEN ARRAY['password_hash']" in sql
        assert "WHEN TG_TABLE_NAME = 'password_reset_token'\n                                   THEN ARRAY['otp_hash', 'ip_address']" in sql
        assert "WHEN TG_TABLE_NAME = 'user_session'\n                                   THEN ARRAY['ip_address', 'user_agent', 'device_label']" in sql
        assert "WHEN TG_TABLE_NAME = 'email_outbox'\n                                   THEN ARRAY['body_text', 'body_html']" in sql

    def test_the_older_redactions_are_kept(self):
        sql = TRIGGER.read_text(encoding="utf-8")
        for kept in ("ARRAY['aadhaar_encrypted', 'aadhaar_hash', 'aadhaar_last4']", "ARRAY['file_data']", "ARRAY['value_encrypted']"):
            assert kept in sql, kept

    def test_the_version_is_bumped(self):
        assert "-- Version: 1.7" in TRIGGER.read_text(encoding="utf-8")

    def test_the_redaction_is_recorded_in_the_principles(self):
        doc = PRINCIPLES.read_text(encoding="utf-8")
        for table, cols in REDACTED.items():
            for col in cols:
                assert f"{col}" in doc and table in doc, f"{table}.{col}"
        assert "v1.7" in doc


def _account(cur):
    cur.execute("SELECT user_account_pk FROM nss.user_account WHERE is_active = TRUE LIMIT 1")
    row = cur.fetchone()
    if row is None:
        pytest.skip("no user account in this database")
    return row[0]


def _leaks(cur, table, record_pk, cols):
    """Rows of either log that still carry the plain secret for this record."""
    cur.execute(
        "SELECT COUNT(*) FROM nss.field_change_log WHERE table_name = %s AND record_pk = %s AND field_name = ANY(%s) "
        "AND (COALESCE(old_value, '') LIKE %s OR COALESCE(new_value, '') LIKE %s)",
        (table, str(record_pk), cols, f"%{SECRET}%", f"%{SECRET}%"))
    field_rows = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM nss.system_event_log WHERE table_name = %s AND record_pk = %s AND detail::text LIKE %s",
                (table, str(record_pk), f"%{SECRET}%"))
    return field_rows + cur.fetchone()[0]


@pytest.mark.integration
class TestTheLogs:
    def test_a_password_hash_change_is_logged_without_the_hash(self, write_conn):
        with write_conn.cursor() as cur:
            ua = _account(cur)
            cur.execute("UPDATE nss.user_account SET password_hash = %s WHERE user_account_pk = %s", (SECRET, ua))
            assert _leaks(cur, "user_account", ua, ["password_hash"]) == 0
            cur.execute("SELECT COUNT(*) FROM nss.field_change_log WHERE table_name = 'user_account' AND record_pk = %s "
                        "AND field_name = 'password_hash' AND new_value = '[REDACTED]'", (str(ua),))
            assert cur.fetchone()[0] >= 1, "the change itself must still be logged"

    def test_password_history_is_logged_without_the_hash(self, write_conn):
        with write_conn.cursor() as cur:
            ua = _account(cur)
            cur.execute("INSERT INTO nss.password_history (user_account_pk, password_hash) VALUES (%s, %s) "
                        "RETURNING password_history_pk", (ua, SECRET))
            assert _leaks(cur, "password_history", cur.fetchone()[0], ["password_hash"]) == 0

    def test_a_reset_code_is_logged_without_its_hash_or_ip(self, write_conn):
        with write_conn.cursor() as cur:
            ua = _account(cur)
            cur.execute("INSERT INTO nss.password_reset_token (user_account_pk, otp_hash, expires_at, ip_address) "
                        "VALUES (%s, %s, now() + interval '15 minutes', %s) RETURNING password_reset_token_pk",
                        (ua, SECRET, SECRET[:45]))
            assert _leaks(cur, "password_reset_token", cur.fetchone()[0], ["otp_hash", "ip_address"]) == 0

    def test_a_signed_in_device_is_logged_without_its_details(self, write_conn):
        with write_conn.cursor() as cur:
            ua = _account(cur)
            cur.execute("INSERT INTO nss.user_session (user_account_pk, expires_at, ip_address, user_agent, device_label) "
                        "VALUES (%s, now() + interval '1 day', %s, %s, %s) RETURNING user_session_pk",
                        (ua, SECRET[:45], SECRET, SECRET))
            assert _leaks(cur, "user_session", cur.fetchone()[0], ["ip_address", "user_agent", "device_label"]) == 0
