"""
NSS ERP — DB schema + wiring tests for Governance meetings (SOL-GOV-006, FROZEN 14-12-2026).

Two halves:

  DB-free (run with --noconftest): each meeting DDL file creates its table with no ALTER, carries the audit
  columns and never hand-writes an audit-actor FK; all three build scripts run the files in Phase 11h3 -
  after Programmes & Events (venue, UPBS event) and BEFORE Finance (the budget and the audit name their
  meeting + decision), identically; the CHECK lists match the frozen rules; the GM / GMD numbers come from
  the shared counter (owner 14-12-2026: "all the numbering should be automated"); the Finance links are
  composite FKs (a decision of THAT meeting, M-17) and no typed reference is left; the validate scripts
  and the live feed list the right tables (no attendance table, no read marker).

  DB (need a build with Phase 11h3): the guard triggers behave. Every throwaway row is inserted inside its
  own SAVEPOINT and rolled back.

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
DDL = ROOT / "database" / "ddl" / "08_governance"
FIN = ROOT / "database" / "ddl" / "14_finance"
SEED = ROOT / "database" / "seed" / "08_governance" / "05_governance_meeting_reference_data_patch.sql"
BUILD_SCRIPTS = ("database/scripts/02_build.sh", "database/scripts/02_build.ps1", "render_build.sh")
VALIDATE_SCRIPTS = ("database/scripts/03_validate.sh", "database/scripts/03_validate.ps1")

TABLE_FILES = [
    ("14_governance_meeting.sql", "governance_meeting"),
    ("15_governance_meeting_body.sql", "governance_meeting_body"),
    ("16_governance_meeting_attendance.sql", "governance_meeting_attendance"),
    ("17_governance_meeting_decision.sql", "governance_meeting_decision"),
    ("18_governance_meeting_history.sql", "governance_meeting_history"),
    ("19_governance_meeting_notice_seen.sql", "governance_meeting_notice_seen"),
]
GUARDS = "20_governance_meeting_guards.sql"
TABLES = [t for _, t in TABLE_FILES]
FEED_TABLES = {"governance_meeting", "governance_meeting_body", "governance_meeting_decision", "governance_meeting_history"}


def _text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _script(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def _code_only(sql: str) -> str:
    return re.sub(r"--.*", "", sql)


def _commands(rel: str) -> str:
    return "\n".join(ln for ln in _script(rel).replace("\\", "/").splitlines()
                     if re.match(r"\s*(run_ddl|run_sql|Invoke-Ddl|Invoke-Sql)\b", ln))


def _check_values(ddl_text: str, constraint: str) -> set[str]:
    m = re.search(rf"CONSTRAINT {constraint}\s+CHECK\s*\((.*?)\)(?:,\n\n|\n\);)", ddl_text, re.S)
    assert m, f"constraint {constraint} not found"
    return set(re.findall(r"'([A-Z_]+)'", m.group(1)))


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
def test_build_scripts_run_every_file_after_events_and_before_finance(rel):
    text = _commands(rel)
    for f, _ in TABLE_FILES:
        assert f in text, f"{rel} never runs {f}"
    first, guards, seed = _pos(text, TABLE_FILES[0][0]), _pos(text, GUARDS), _pos(text, SEED.name)
    assert _pos(text, "16_programmes_events/03_event.sql") < first, "the meeting table points at the UPBS event"
    assert _pos(text, "16_programmes_events/02_event_location.sql") < first, "the meeting table points at the venue list"
    assert _pos(text, "08_governance/04_body_member_assignment.sql") < first
    assert _pos(text, TABLE_FILES[-1][0]) < guards < seed
    assert seed < _pos(text, "14_finance/21_finance_budget.sql"), "the budget points at the meeting decision"
    assert seed < _pos(text, "14_finance/27_finance_year_audit.sql"), "the audit points at the meeting decisions"
    assert _pos(text, "14_finance/27_finance_year_audit.sql") < _pos(text, "02_live_change_triggers.sql")


def test_the_three_build_scripts_wire_the_phase_identically():
    pattern = r"(08_governance/(1[4-9]|20)_\S+?\.sql|08_governance/05_governance_meeting\S+?\.sql)"

    def runs(rel):
        return [m.group(0) for ln in _commands(rel).splitlines() for m in [re.search(pattern, ln)] if m]

    sh = runs("database/scripts/02_build.sh")
    assert len(sh) == len(TABLE_FILES) + 2                # + the guards and the number sequences
    assert sh == runs("database/scripts/02_build.ps1") == runs("render_build.sh")


@pytest.mark.parametrize("rel", VALIDATE_SCRIPTS)
def test_validate_scripts_check_every_table(rel):
    text = _script(rel)
    for table in TABLES:
        assert re.search(rf"(?:check_table_exists|Check-TableExists) \"{table}\"", text), f"{rel} does not check {table}"
    for needle in ("GOVERNANCE_MEETING / GOVERNANCE_MEETING_DECISION id sequences present", "meeting guard triggers present",
                   "\"finance_budget\" \"resolution_decision_pk\""):
        assert needle in text, f"{rel}: missing '{needle}'"


def test_live_feed_lists_the_right_tables():
    assert FEED_TABLES <= LIVE_FEED_TABLES
    assert "governance_meeting_attendance" not in LIVE_FEED_TABLES and "governance_meeting_notice_seen" not in LIVE_FEED_TABLES
    assert "advisory_board_meeting" not in LIVE_FEED_TABLES and "advisory_board_decision" not in LIVE_FEED_TABLES
    sql = _text(ROOT / "database" / "ddl" / "12_live_refresh" / "02_live_change_triggers.sql")
    for table in FEED_TABLES:
        assert f"'{table}'" in sql


# ═══════════════════════════════════════════════════════════════════════
# DB-free: the frozen rules in the DDL
# ═══════════════════════════════════════════════════════════════════════

def test_kinds_and_statuses():
    meeting = _text(DDL / "14_governance_meeting.sql")
    assert _check_values(meeting, "chk_governance_meeting_kind") == {"BODY", "COMBINED", "GENERAL_BODY", "MAHILA_GENERAL_BODY"}
    assert _check_values(meeting, "chk_governance_meeting_status") == {"SCHEDULED", "HELD", "CANCELLED"}
    assert _check_values(_text(DDL / "17_governance_meeting_decision.sql"), "chk_governance_meeting_decision_status") == {"OPEN", "DONE"}


def test_a_general_body_names_its_organization_and_only_the_kendras_links_upbs():
    meeting = _code_only(_text(DDL / "14_governance_meeting.sql"))
    assert "CHECK ((meeting_kind IN ('GENERAL_BODY', 'MAHILA_GENERAL_BODY')) = (organization_pk IS NOT NULL))" in meeting
    assert "CHECK (event_pk IS NULL OR meeting_kind = 'GENERAL_BODY')" in meeting
    assert "pt.programme_type_code = 'UPBS'" in _code_only(_text(DDL / GUARDS))


def test_minutes_only_after_the_meeting_and_a_cancellation_has_its_reason():
    meeting = _code_only(_text(DDL / "14_governance_meeting.sql"))
    assert "CHECK (minutes_text IS NULL OR status = 'HELD')" in meeting
    assert "cancellation_reason IS NOT NULL" in meeting
    assert "minutes_recorded_on >= meeting_date" in meeting


def test_history_reasons_and_actions():
    history = _text(DDL / "18_governance_meeting_history.sql")
    assert _check_values(history, "chk_governance_meeting_history_reason") == {"RESCHEDULED", "CANCELLED", "MINUTES_CORRECTED"}
    assert {"SCHEDULED", "RESCHEDULED", "CANCELLED", "HELD", "MINUTES_CORRECTED"} <= _check_values(history, "chk_governance_meeting_history_action")


def test_a_decision_goes_to_a_member_never_an_organization():
    code = _code_only(_text(DDL / "17_governance_meeting_decision.sql"))
    assert "assigned_to_sangha_sevi_pk UUID NULL" in code and "organization" not in code
    assert "UNIQUE (governance_meeting_pk, governance_meeting_decision_pk)" in code


def test_the_guard_keeps_the_statuses_final_and_the_combined_meeting_to_its_two_bodies():
    guard = _code_only(_text(DDL / GUARDS))
    assert "OLD.status IN ('HELD', 'CANCELLED')" in guard
    assert "NEW.meeting_date > CURRENT_DATE" in guard
    assert "v_type = 'KENDRA_GOVERNING_BODY' AND NEW.is_convening" in guard
    assert "v_type = 'ADVISORY_BOARD' AND NOT NEW.is_convening" in guard
    for trigger in ("trg_governance_meeting_guard", "trg_governance_meeting_body_guard", "trg_governance_meeting_attendance_held",
                    "trg_governance_meeting_decision_held", "trg_governance_meeting_decision_guard",
                    "trg_governance_meeting_history_append_only"):
        assert f"CREATE TRIGGER {trigger}" in guard


def test_numbers_come_from_the_shared_counter():
    sql = _text(SEED)
    for code, prefix in (("GOVERNANCE_MEETING", "GM"), ("GOVERNANCE_MEETING_DECISION", "GMD")):
        assert re.search(rf"\('{code}',\s*'[^']+',\s*'{prefix}',\s*0,\s*0\)", sql), code
    assert "ON CONFLICT DO NOTHING" in sql


def test_the_finance_steps_name_the_meeting_and_its_decision():
    budget = _code_only(_text(FIN / "21_finance_budget.sql"))
    audit = _code_only(_text(FIN / "27_finance_year_audit.sql"))
    for stale in ("resolution_reference", "appointment_reference", "gb_reference", "approval_reference", "general_body_reference"):
        assert stale not in budget and stale not in audit, stale
    target = "REFERENCES nss.governance_meeting_decision (governance_meeting_pk, governance_meeting_decision_pk)"
    assert "FOREIGN KEY (resolution_meeting_pk, resolution_decision_pk)" in budget and target in budget
    for step in ("appointment", "gb", "approval", "general_body"):
        assert f"FOREIGN KEY ({step}_meeting_pk, {step}_decision_pk)" in audit, step
    assert audit.count(target) == 4
    assert "appointment_meeting_pk UUID NOT NULL" in audit and "appointment_decision_pk UUID NOT NULL" in audit


# ═══════════════════════════════════════════════════════════════════════
# DB tests (a build with Phase 11h3)
# ═══════════════════════════════════════════════════════════════════════

db = pytest.mark.db


@contextmanager
def _savepoint(conn):
    name = f"sp_gm_{uuid.uuid4().hex[:10]}"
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


def _body(cur, body_type):
    return _one(cur, """SELECT b.body_master_pk FROM nss.body_master b JOIN nss.body_type_master t USING (body_type_master_pk)
                        WHERE t.body_type_code = %s AND b.is_active ORDER BY b.body_master_pk LIMIT 1""", (body_type,))


def _meeting(cur, kind="BODY", org=None, date="2026-01-10"):
    cur.execute("""INSERT INTO nss.governance_meeting (meeting_id, meeting_kind, organization_pk, meeting_date)
                   VALUES (%s, %s, %s, %s) RETURNING governance_meeting_pk""",
                (f"GMT{uuid.uuid4().hex[:8].upper()}", kind, org, date))
    return cur.fetchone()[0]


@db
@pytest.mark.integration
@pytest.mark.parametrize("table", TABLES)
def test_table_exists(write_conn, table):
    with write_conn.cursor() as cur:
        cur.execute("SELECT to_regclass(%s)", (f"nss.{table}",))
        assert cur.fetchone()[0] is not None


@db
@pytest.mark.integration
def test_status_moves_and_finality(write_conn):
    with _savepoint(write_conn) as cur:
        m = _meeting(cur)
        cur.execute("INSERT INTO nss.governance_meeting_body (governance_meeting_pk, body_master_pk) VALUES (%s, %s)",
                    (m, _body(cur, "KENDRA_GOVERNING_BODY")))
        _expect(cur, psycopg2.errors.CheckViolation, "UPDATE nss.governance_meeting SET minutes_text='x', minutes_recorded_on=meeting_date WHERE governance_meeting_pk=%s", (m,))
        cur.execute("UPDATE nss.governance_meeting SET status='HELD', held_at=now() WHERE governance_meeting_pk=%s", (m,))
        cur.execute("UPDATE nss.governance_meeting SET minutes_text='Minutes', minutes_recorded_on=meeting_date WHERE governance_meeting_pk=%s", (m,))
        _expect(cur, psycopg2.errors.CheckViolation, "UPDATE nss.governance_meeting SET meeting_date = meeting_date + 1 WHERE governance_meeting_pk=%s", (m,))
        _expect(cur, psycopg2.errors.CheckViolation, "UPDATE nss.governance_meeting SET meeting_kind='COMBINED' WHERE governance_meeting_pk=%s", (m,))
        _expect(cur, psycopg2.errors.CheckViolation,
                "UPDATE nss.governance_meeting SET status='CANCELLED', held_at=NULL, cancelled_at=now(), cancellation_reason='x', minutes_text=NULL, minutes_recorded_on=NULL WHERE governance_meeting_pk=%s", (m,))


@db
@pytest.mark.integration
def test_held_only_on_or_after_the_date_and_a_cancellation_needs_its_reason(write_conn):
    with _savepoint(write_conn) as cur:
        future = _meeting(cur, date="2099-01-01")
        _expect(cur, psycopg2.errors.CheckViolation, "UPDATE nss.governance_meeting SET status='HELD', held_at=now() WHERE governance_meeting_pk=%s", (future,))
        _expect(cur, psycopg2.errors.CheckViolation, "UPDATE nss.governance_meeting SET status='CANCELLED', cancelled_at=now() WHERE governance_meeting_pk=%s", (future,))
        cur.execute("UPDATE nss.governance_meeting SET status='CANCELLED', cancelled_at=now(), cancellation_reason='No quorum' WHERE governance_meeting_pk=%s", (future,))


@db
@pytest.mark.integration
def test_the_combined_meeting_is_the_kendra_governing_body_and_the_advisory_board(write_conn):
    with _savepoint(write_conn) as cur:
        m = _meeting(cur, kind="COMBINED")
        sql = "INSERT INTO nss.governance_meeting_body (governance_meeting_pk, body_master_pk, is_convening) VALUES (%s, %s, %s)"
        _expect(cur, psycopg2.errors.CheckViolation, sql, (m, _body(cur, "ADVISORY_BOARD"), True))      # the Kendra convenes
        cur.execute(sql, (m, _body(cur, "KENDRA_GOVERNING_BODY"), True))
        cur.execute(sql, (m, _body(cur, "ADVISORY_BOARD"), False))
        _expect(cur, psycopg2.errors.CheckViolation, sql, (m, _body(cur, "SAKHA_GOVERNING_BODY"), False))


@db
@pytest.mark.integration
def test_a_general_body_meeting_has_no_body_and_names_its_organization(write_conn):
    with _savepoint(write_conn) as cur:
        kendra = _one(cur, """SELECT o.organization_pk FROM nss.organization o JOIN nss.master_data md ON md.master_data_pk = o.organization_type_master_data_pk
                              WHERE md.value_code = 'KENDRA' AND o.is_active LIMIT 1""")
        _expect(cur, psycopg2.errors.CheckViolation,
                "INSERT INTO nss.governance_meeting (meeting_id, meeting_kind, meeting_date) VALUES ('GMTX1', 'GENERAL_BODY', DATE '2026-01-10')")
        m = _meeting(cur, kind="GENERAL_BODY", org=kendra)
        _expect(cur, psycopg2.errors.CheckViolation,
                "INSERT INTO nss.governance_meeting_body (governance_meeting_pk, body_master_pk) VALUES (%s, %s)", (m, _body(cur, "KENDRA_GOVERNING_BODY")))


@db
@pytest.mark.integration
def test_attendance_and_decisions_only_for_a_held_meeting_and_done_is_final(write_conn):
    with _savepoint(write_conn) as cur:
        m = _meeting(cur)
        member = _one(cur, "SELECT sangha_sevi_pk FROM nss.sangha_sevi ORDER BY sangha_sevi_pk LIMIT 1")
        att = "INSERT INTO nss.governance_meeting_attendance (governance_meeting_pk, sangha_sevi_pk) VALUES (%s, %s)"
        dec = ("INSERT INTO nss.governance_meeting_decision (decision_id, governance_meeting_pk, decision_text, assigned_to_sangha_sevi_pk) "
               "VALUES (%s, %s, 'Decided', %s) RETURNING governance_meeting_decision_pk")
        _expect(cur, psycopg2.errors.CheckViolation, att, (m, member))
        _expect(cur, psycopg2.errors.CheckViolation, dec, ("GMDT1", m, member))
        cur.execute("UPDATE nss.governance_meeting SET status='HELD', held_at=now() WHERE governance_meeting_pk=%s", (m,))
        cur.execute(att, (m, member))
        _expect(cur, psycopg2.errors.UniqueViolation, att, (m, member))
        cur.execute(dec, ("GMDT2", m, member))
        d = cur.fetchone()[0]
        cur.execute("UPDATE nss.governance_meeting_decision SET status='DONE', done_on=CURRENT_DATE WHERE governance_meeting_decision_pk=%s", (d,))
        _expect(cur, psycopg2.errors.CheckViolation,
                "UPDATE nss.governance_meeting_decision SET status='OPEN', done_on=NULL WHERE governance_meeting_decision_pk=%s", (d,))


@db
@pytest.mark.integration
def test_history_is_append_only(write_conn):
    with _savepoint(write_conn) as cur:
        m = _meeting(cur)
        _expect(cur, psycopg2.errors.CheckViolation,
                "INSERT INTO nss.governance_meeting_history (governance_meeting_pk, action) VALUES (%s, 'RESCHEDULED')", (m,))
        cur.execute("INSERT INTO nss.governance_meeting_history (governance_meeting_pk, action, reason) VALUES (%s, 'RESCHEDULED', 'Rain') "
                    "RETURNING governance_meeting_history_pk", (m,))
        h = cur.fetchone()[0]
        _expect(cur, psycopg2.errors.CheckViolation, "UPDATE nss.governance_meeting_history SET reason='x' WHERE governance_meeting_history_pk=%s", (h,))
