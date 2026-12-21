"""
NSS ERP — DB schema + wiring tests for Patha Chakra application / membership (ORG-BR-110..120, APPROVED by the owner
20-12-2026; docs/03_Solution/modules/organization/04_organization_business_rules.md section 37).

Two halves:

  DB-free (run with --noconftest): each table file creates its table with no ALTER, carries the audit columns and never
  hand-writes an audit-actor FK; all three build scripts run the files in Phase 11f identically, after the tables they
  point at; the CHECK lists match the approved rules; the PCA number comes from the shared counter; the validate scripts
  and the live feed list the tables.

  DB (need a build with these tables): the guard triggers behave. Every throwaway row sits inside its own SAVEPOINT and is
  rolled back. Tests that need a Patha Chakra or a member with a valid Parichaya Patra skip when the database has none.

The DB-free half was run when this file was written. The DB half has NOT been run against a database.
"""

import re
import uuid
from contextlib import contextmanager
from pathlib import Path

import psycopg2
import pytest

from api.routers.live import LIVE_FEED_TABLES

ROOT = Path(__file__).resolve().parents[2]
DDL = ROOT / "database" / "ddl" / "02_organization"
ID_SEED = ROOT / "database" / "seed" / "01_foundation" / "03_id_sequence_master.sql"
BUILD_SCRIPTS = ("database/scripts/02_build.sh", "database/scripts/02_build.ps1", "render_build.sh")
VALIDATE_SCRIPTS = ("database/scripts/03_validate.sh", "database/scripts/03_validate.ps1")

TABLE_FILES = [
    ("11_patha_chakra_application.sql", "patha_chakra_application"),
    ("12_patha_chakra_application_member.sql", "patha_chakra_application_member"),
    ("13_patha_chakra_member.sql", "patha_chakra_member"),
    ("14_patha_chakra_history.sql", "patha_chakra_history"),
]
GUARDS = "15_patha_chakra_guards.sql"
TABLES = [t for _, t in TABLE_FILES]


def _text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _code_only(sql: str) -> str:
    return re.sub(r"--.*", "", sql)


def _commands(rel: str) -> str:
    return "\n".join(ln for ln in (ROOT / rel).read_text(encoding="utf-8").replace("\\", "/").splitlines()
                     if re.match(r"\s*(run_ddl|run_sql|run_seed|Invoke-Ddl|Invoke-Sql|Invoke-Seed)\b", ln))


def _check_values(ddl_text: str, constraint: str) -> set[str]:
    m = re.search(rf"CONSTRAINT {constraint}\s+CHECK\s*\((.*?)\)(?:,\n\n|\n\);)", ddl_text, re.S)
    assert m, f"constraint {constraint} not found"
    return set(re.findall(r"'([A-Z_]+)'", _code_only(m.group(1))))


def _pos(text: str, needle: str) -> int:
    i = text.find(needle)
    assert i >= 0, f"{needle} not found"
    return i


# ═══════════════════════════════════════════════════════════════════════
# DB-free: files and build wiring
# ═══════════════════════════════════════════════════════════════════════

@pytest.mark.parametrize("file,table", TABLE_FILES)
def test_each_table_file_creates_its_table_with_no_alter(file, table):
    code = _code_only(_text(DDL / file))
    assert f"CREATE TABLE IF NOT EXISTS nss.{table}" in code
    assert "ALTER TABLE" not in code.upper()


@pytest.mark.parametrize("file,table", TABLE_FILES)
def test_audit_columns_present_and_actor_fks_never_hand_written(file, table):
    code = _code_only(_text(DDL / file))
    for col in ("is_active", "created_at", "created_by_sangha_sevi_pk"):
        assert re.search(rf"\b{col}\b", code), f"{table}: no {col}"
    assert not re.search(r"FOREIGN KEY \(\w+_by_sangha_sevi_pk\)", code), table


@pytest.mark.parametrize("rel", BUILD_SCRIPTS)
def test_build_scripts_run_every_file_after_what_it_points_at(rel):
    text = _commands(rel)
    first, guards = _pos(text, TABLE_FILES[0][0]), _pos(text, GUARDS)
    for prior in ("02_organization/03_organization.sql", "05_membership/09_parichaya_patra.sql", "06_authentication/"):
        assert _pos(text, prior) < first, f"{rel}: {prior} must run before the Patha Chakra tables"
    positions = [_pos(text, f) for f, _ in TABLE_FILES]
    assert positions == sorted(positions)
    assert positions[-1] < guards
    assert guards < _pos(text, "02_live_change_triggers.sql")


def test_the_three_build_scripts_wire_the_files_identically():
    pattern = r"02_organization/1[1-5]_patha_chakra\S*?\.sql"

    def runs(rel):
        return [m.group(0) for ln in _commands(rel).splitlines() for m in [re.search(pattern, ln)] if m]

    sh = runs("database/scripts/02_build.sh")
    assert len(sh) == len(TABLE_FILES) + 1                 # + the guards
    assert sh == runs("database/scripts/02_build.ps1") == runs("render_build.sh")


@pytest.mark.parametrize("rel", VALIDATE_SCRIPTS)
def test_validate_scripts_check_every_table(rel):
    text = (ROOT / rel).read_text(encoding="utf-8")
    for table in TABLES:
        assert re.search(rf"(?:check_table_exists|Check-TableExists) \"{table}\"", text), f"{rel} does not check {table}"
    assert "patha_chakra guards installed" in text


def test_the_tables_are_on_the_live_feed_with_their_screen():
    """Since the dashboard's Patha Chakra tab exists (21-12-2026), the four tables are on the feed (the trigger list and the whitelist
    must agree: tests/api/test_live_changes.py::TestSqlParity) and the dashboard maps each one to the tab."""
    assert set(TABLES) <= LIVE_FEED_TABLES
    js = (ROOT / "frontend" / "assets" / "js" / "dashboard.js").read_text(encoding="utf-8")
    for table in TABLES:
        assert f"    {table}: [\"pathaChakra\"" in js, table


def test_the_application_number_comes_from_the_shared_counter():
    seed = _code_only(_text(ID_SEED))
    assert "'PATHA_CHAKRA_APPLICATION'" in seed and "'PCA'" in seed


# ═══════════════════════════════════════════════════════════════════════
# DB-free: the approved rules are in the CHECKs
# ═══════════════════════════════════════════════════════════════════════

def test_application_kinds_and_statuses():
    ddl = _text(DDL / "11_patha_chakra_application.sql")
    assert _check_values(ddl, "chk_pc_app_kind") == {"FOUNDING", "REACTIVATION"}
    assert _check_values(ddl, "chk_pc_app_status") == {"AWAITING_ACCEPTANCE", "SENT", "APPROVED", "REJECTED", "WITHDRAWN"}
    assert "CONSTRAINT chk_pc_app_rejection_reason" in ddl                       # a rejection says why (ORG-BR-113)
    assert "CONSTRAINT chk_pc_app_starter" in ddl                                # a member for himself, or an administrator


def test_one_open_application_per_name_and_per_patha_chakra():
    ddl = _code_only(_text(DDL / "11_patha_chakra_application.sql"))
    assert "uq_pc_app_open_founding_name" in ddl and "uq_pc_app_open_reactivation" in ddl
    assert "'AWAITING_ACCEPTANCE', 'SENT', 'REJECTED'" in ddl                     # a rejected one may be sent again: still open


def test_named_members_answer():
    ddl = _text(DDL / "12_patha_chakra_application_member.sql")
    assert _check_values(ddl, "chk_pc_app_member_answer") == {"INVITED", "ACCEPTED", "DECLINED", "TAKEN_OFF"}
    assert "uq_pc_app_member_once" in ddl


def test_membership_lifecycle_and_one_patha_chakra_at_a_time():
    ddl = _text(DDL / "13_patha_chakra_member.sql")
    assert _check_values(ddl, "chk_pc_member_status") == {"INVITED", "ACTIVE", "DECLINED", "ENDED"}
    assert _check_values(ddl, "chk_pc_member_end_reason") == {"LEFT", "REMOVED", "PARICHAYA_PATRA_NOT_VALID"}
    code = _code_only(ddl)
    assert "uq_pc_member_one_patha_chakra" in code and "member_status IN ('INVITED', 'ACTIVE')" in code
    assert "CONSTRAINT chk_pc_member_removal_reason" in ddl


def test_history_steps_cover_the_rules():
    steps = _check_values(_text(DDL / "14_patha_chakra_history.sql"), "chk_pc_history_event")
    for step in ("APPLICATION_MADE", "MEMBER_ACCEPTED", "SENT", "APPROVED", "REJECTED", "CHANGED", "SENT_AGAIN",
                 "MEMBER_INVITED", "MEMBER_JOINED", "MEMBER_LEFT", "MEMBER_REMOVED", "DROPPED_PARICHAYA_PATRA_NOT_VALID",
                 "BECAME_INACTIVE", "REACTIVATION_ASKED", "REACTIVATED", "REACTIVATION_REJECTED"):
        assert step in steps, step


def test_the_guards():
    code = _code_only(_text(DDL / GUARDS))
    for trigger in ("trg_patha_chakra_member_guard", "trg_patha_chakra_application_guard", "trg_patha_chakra_history_append_only"):
        assert f"CREATE TRIGGER {trigger}" in code and f"DROP TRIGGER IF EXISTS {trigger}" in code
    assert "pp.status = 'ACTIVE'" in code and "pp.valid_to >= v_today" in code         # ORG-BR-111: a valid Parichaya Patra
    assert "md.value_code = 'PATHA_CHAKRA'" in code
    assert "check_violation" in code


# ═══════════════════════════════════════════════════════════════════════
# DB: the guards behave
# ═══════════════════════════════════════════════════════════════════════

db = pytest.mark.db


@contextmanager
def _savepoint(conn):
    name = f"sp_pc_{uuid.uuid4().hex[:10]}"
    cur = conn.cursor()
    cur.execute(f"SAVEPOINT {name}")
    try:
        yield cur
    finally:
        cur.execute(f"ROLLBACK TO SAVEPOINT {name}")


def _expect(cur, exc, sql, params=()):
    name = f"x{uuid.uuid4().hex[:8]}"
    cur.execute(f"SAVEPOINT {name}")
    with pytest.raises(exc):
        cur.execute(sql, params)
    cur.execute(f"ROLLBACK TO SAVEPOINT {name}")


def _one(cur, sql, params=()):
    cur.execute(sql, params)
    row = cur.fetchone()
    if row is None:
        pytest.skip(f"no row for: {sql}")
    return row[0]


def _patha_chakra(cur):
    return _one(cur, """SELECT o.organization_pk FROM nss.organization o JOIN nss.master_data md
                        ON md.master_data_pk = o.organization_type_master_data_pk
                        WHERE md.value_code = 'PATHA_CHAKRA' AND o.is_active LIMIT 1""")


def _sakha(cur):
    return _one(cur, """SELECT o.organization_pk FROM nss.organization o JOIN nss.master_data md
                        ON md.master_data_pk = o.organization_type_master_data_pk
                        WHERE md.value_code = 'SAKHA_SANGHA' AND o.is_active LIMIT 1""")


def _sevi_with_valid_patra(cur):
    return _one(cur, """SELECT ss.sangha_sevi_pk FROM nss.sangha_sevi ss JOIN nss.parichaya_patra pp ON pp.sangha_sevi_pk = ss.sangha_sevi_pk
                        WHERE ss.is_active AND NOT ss.is_system_account AND pp.status = 'ACTIVE'
                          AND pp.valid_from <= (NOW() AT TIME ZONE 'Asia/Kolkata')::date
                          AND pp.valid_to >= (NOW() AT TIME ZONE 'Asia/Kolkata')::date LIMIT 1""")


def _sevi_without_valid_patra(cur):
    return _one(cur, """SELECT ss.sangha_sevi_pk FROM nss.sangha_sevi ss
                        WHERE ss.is_active AND NOT ss.is_system_account AND NOT EXISTS (
                            SELECT 1 FROM nss.parichaya_patra pp WHERE pp.sangha_sevi_pk = ss.sangha_sevi_pk AND pp.status = 'ACTIVE'
                              AND pp.valid_from <= (NOW() AT TIME ZONE 'Asia/Kolkata')::date
                              AND pp.valid_to >= (NOW() AT TIME ZONE 'Asia/Kolkata')::date) LIMIT 1""")


def _member(cur, org, sevi, status="INVITED"):
    joined = "CURRENT_DATE" if status == "ACTIVE" else "NULL"
    cur.execute(f"""INSERT INTO nss.patha_chakra_member (organization_pk, sangha_sevi_pk, member_status, joined_on)
                    VALUES (%s, %s, %s, {joined}) RETURNING patha_chakra_member_pk""", (org, sevi, status))
    return cur.fetchone()[0]


def _account(cur):
    return _one(cur, "SELECT user_account_pk FROM nss.user_account WHERE is_active LIMIT 1")


@db
@pytest.mark.integration
@pytest.mark.parametrize("table", TABLES)
def test_table_exists(write_conn, table):
    with write_conn.cursor() as cur:
        cur.execute("SELECT to_regclass(%s)", (f"nss.{table}",))
        assert cur.fetchone()[0] is not None


@db
@pytest.mark.integration
def test_a_member_needs_a_valid_parichaya_patra(write_conn):
    with _savepoint(write_conn) as cur:
        pc = _patha_chakra(cur)
        _expect(cur, psycopg2.errors.CheckViolation,
                "INSERT INTO nss.patha_chakra_member (organization_pk, sangha_sevi_pk) VALUES (%s, %s)", (pc, _sevi_without_valid_patra(cur)))
        _member(cur, pc, _sevi_with_valid_patra(cur))


@db
@pytest.mark.integration
def test_only_a_patha_chakra_has_members(write_conn):
    with _savepoint(write_conn) as cur:
        _expect(cur, psycopg2.errors.CheckViolation,
                "INSERT INTO nss.patha_chakra_member (organization_pk, sangha_sevi_pk) VALUES (%s, %s)", (_sakha(cur), _sevi_with_valid_patra(cur)))


@db
@pytest.mark.integration
def test_one_patha_chakra_at_a_time_and_the_status_moves(write_conn):
    with _savepoint(write_conn) as cur:
        pc, sevi = _patha_chakra(cur), _sevi_with_valid_patra(cur)
        row = _member(cur, pc, sevi)
        _expect(cur, psycopg2.errors.UniqueViolation,
                "INSERT INTO nss.patha_chakra_member (organization_pk, sangha_sevi_pk) VALUES (%s, %s)", (pc, sevi))
        cur.execute("UPDATE nss.patha_chakra_member SET member_status = 'ACTIVE', joined_on = CURRENT_DATE WHERE patha_chakra_member_pk = %s", (row,))
        _expect(cur, psycopg2.errors.CheckViolation,
                "UPDATE nss.patha_chakra_member SET member_status = 'INVITED', joined_on = NULL WHERE patha_chakra_member_pk = %s", (row,))
        _expect(cur, psycopg2.errors.CheckViolation,
                "UPDATE nss.patha_chakra_member SET member_status = 'ENDED', ended_on = CURRENT_DATE, end_reason = 'REMOVED' "
                "WHERE patha_chakra_member_pk = %s", (row,))                                   # a removal says why
        cur.execute("UPDATE nss.patha_chakra_member SET member_status = 'ENDED', ended_on = CURRENT_DATE, end_reason = 'LEFT' "
                    "WHERE patha_chakra_member_pk = %s", (row,))
        _expect(cur, psycopg2.errors.CheckViolation,
                "UPDATE nss.patha_chakra_member SET member_status = 'ACTIVE', ended_on = NULL, end_reason = NULL WHERE patha_chakra_member_pk = %s", (row,))


@db
@pytest.mark.integration
def test_the_application_moves_and_a_rejection_says_why(write_conn):
    with _savepoint(write_conn) as cur:
        cur.execute("""INSERT INTO nss.patha_chakra_application (application_id, proposed_name, started_by_user_account_pk, started_by_admin)
                       VALUES (%s, %s, %s, TRUE) RETURNING patha_chakra_application_pk""",
                    (f"PCAT{uuid.uuid4().hex[:6]}", f"Test PC {uuid.uuid4().hex[:6]}", _account(cur)))
        app = cur.fetchone()[0]
        _expect(cur, psycopg2.errors.CheckViolation,
                "UPDATE nss.patha_chakra_application SET application_status = 'APPROVED', sent_at = now(), decided_at = now() "
                "WHERE patha_chakra_application_pk = %s", (app,))                              # never straight to approved
        cur.execute("UPDATE nss.patha_chakra_application SET application_status = 'SENT', sent_at = now() WHERE patha_chakra_application_pk = %s", (app,))
        _expect(cur, psycopg2.errors.CheckViolation,
                "UPDATE nss.patha_chakra_application SET application_status = 'REJECTED', decided_at = now() WHERE patha_chakra_application_pk = %s", (app,))
        cur.execute("UPDATE nss.patha_chakra_application SET application_status = 'REJECTED', decided_at = now(), decision_remarks = 'Area unclear' "
                    "WHERE patha_chakra_application_pk = %s", (app,))
        cur.execute("UPDATE nss.patha_chakra_application SET application_status = 'AWAITING_ACCEPTANCE', decided_at = NULL, round_no = 2 "
                    "WHERE patha_chakra_application_pk = %s", (app,))                          # changed, to be sent again
        _expect(cur, psycopg2.errors.CheckViolation,
                "UPDATE nss.patha_chakra_application SET round_no = 1 WHERE patha_chakra_application_pk = %s", (app,))


@db
@pytest.mark.integration
def test_history_is_append_only(write_conn):
    with _savepoint(write_conn) as cur:
        pc = _patha_chakra(cur)
        cur.execute("INSERT INTO nss.patha_chakra_history (organization_pk, event_code) VALUES (%s, 'BECAME_INACTIVE') "
                    "RETURNING patha_chakra_history_pk", (pc,))
        row = cur.fetchone()[0]
        _expect(cur, psycopg2.errors.CheckViolation,
                "UPDATE nss.patha_chakra_history SET remarks = 'x' WHERE patha_chakra_history_pk = %s", (row,))
