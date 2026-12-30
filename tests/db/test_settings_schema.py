"""
NSS ERP — Settings DDL (Phase 11l, ddl/18_settings, owner decisions 2026-12-28): DB-free checks.

    python3 -m pytest tests/db/test_settings_schema.py --noconftest

Reads the SQL and the build / validate scripts as text - no database. The table behaviour itself
(the CHECKs, the one-active-row index) is exercised by the Settings API tests, which need a database.
"""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
DDL = ROOT / "database" / "ddl" / "18_settings"
RUNTIME = (DDL / "01_runtime_setting.sql").read_text(encoding="utf-8")
PREFS = (DDL / "02_notification_preference.sql").read_text(encoding="utf-8")
PHONE = (DDL / "03_notification_phone_channel.sql").read_text(encoding="utf-8")


class TestTheTables:

    def test_folder_holds_exactly_the_three_tables_and_a_readme(self):
        assert sorted(p.name for p in DDL.iterdir() if not p.name.startswith(".")) == [
            "01_runtime_setting.sql", "02_notification_preference.sql", "03_notification_phone_channel.sql", "README.md"]

    def test_a_secret_is_stored_only_encrypted(self):
        assert "(is_secret = TRUE  AND value_encrypted IS NOT NULL AND value_text IS NULL)" in RUNTIME
        assert "(is_secret = FALSE AND value_text IS NOT NULL AND value_encrypted IS NULL)" in RUNTIME
        assert "value_encrypted LIKE 'v1:%'" in RUNTIME

    def test_setting_keys_look_like_environment_variables(self):
        pattern = re.search(r"setting_key ~ '([^']+)'", RUNTIME).group(1)
        for good in ("SMTP_PASSWORD", "UPI_SAKHA_A_KEY_SECRET", "GOOGLE_CLIENT_ID"):
            assert re.fullmatch(pattern, good)
        for bad in ("smtp_password", "1SMTP", "SMTP-PASSWORD", "A"):
            assert not re.fullmatch(pattern, bad)

    def test_one_active_row_per_key_and_per_choice(self):
        assert "CREATE UNIQUE INDEX IF NOT EXISTS uq_runtime_setting_active_key" in RUNTIME
        assert "ON nss.runtime_setting (setting_key)\n    WHERE is_active = TRUE" in RUNTIME
        assert "ON nss.notification_preference (person_pk, category, channel)\n    WHERE is_active = TRUE" in PREFS
        assert "ON nss.notification_phone_channel (person_pk)\n    WHERE is_active = TRUE" in PHONE

    def test_channels(self):
        """Owner 2026-12-29: email, and the mobile - by text message (default) or WhatsApp, one switch per member."""
        assert "CHECK (channel IN ('EMAIL', 'PHONE'))" in PREFS
        assert "CHECK (phone_channel IN ('SMS', 'WHATSAPP'))" in PHONE
        assert "REFERENCES nss.person (person_pk)" in PHONE

    @pytest.mark.parametrize("sql", [RUNTIME, PREFS, PHONE])
    def test_standard_audit_and_soft_delete_columns(self, sql):
        for col in ("created_at", "created_by_sangha_sevi_pk", "updated_at", "updated_by_sangha_sevi_pk",
                    "deleted_at", "deleted_by_sangha_sevi_pk", "is_active"):
            assert col in sql, col
        assert "(is_active = FALSE AND deleted_at IS NOT NULL)" in sql

    def test_the_audit_trigger_never_copies_a_secret(self):
        trigger = (ROOT / "database" / "ddl" / "01_foundation" / "15_audit_trigger.sql").read_text(encoding="utf-8")
        assert "WHEN TG_TABLE_NAME = 'runtime_setting'\n                                   THEN ARRAY['value_encrypted']" in trigger
        assert "-- Version: 1.7" in trigger


class TestTheBuild:

    @pytest.mark.parametrize("script, sep, grant_marker", [
        ("database/scripts/02_build.sh", "/", "[Phase 12]"),
        ("render_build.sh", "/", "--- Phase 12:"),
        ("database/scripts/02_build.ps1", "\\", "[Phase 12]"),
    ])
    def test_every_build_creates_the_tables_before_the_writer_grant(self, script, sep, grant_marker):
        text = (ROOT / script).read_text(encoding="utf-8")
        for name in ("01_runtime_setting.sql", "02_notification_preference.sql", "03_notification_phone_channel.sql"):
            assert f"18_settings{sep}{name}" in text, (script, name)
        # Before the writer grant (Phase 12) and the audit trigger (later still), so both cover the new tables.
        assert grant_marker in text, script
        assert text.index(f"18_settings{sep}01_runtime_setting.sql") < text.index(grant_marker), script

    @pytest.mark.parametrize("script", ["database/scripts/03_validate.sh", "database/scripts/03_validate.ps1"])
    def test_both_validate_scripts_check_the_tables(self, script):
        text = (ROOT / script).read_text(encoding="utf-8")
        assert "runtime_setting" in text and "notification_preference" in text and "notification_phone_channel" in text
        assert "a secret setting is never stored as plain text" in text

    def test_never_on_the_live_feed(self):
        from api.routers.live import LIVE_FEED_TABLES
        for table in ("runtime_setting", "notification_preference", "notification_phone_channel"):
            assert table not in LIVE_FEED_TABLES, table
