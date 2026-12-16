"""
NSS ERP — DB schema + wiring tests for Programmes & Events (Module #21, Tier 8;
SOL-MOD21-006, FROZEN 12-12-2026) and Attendance's event_attendance.

Two halves:

  DB-free (run with --noconftest): every DDL file is a table file or a named guard
  file and is run by all three build scripts in the right order (the P&E core
  BEFORE Finance, because financial_scope.event_pk points at nss.event; event_registration
  AFTER the Finance tables, because it points at nss.financial_transaction; the live
  triggers after the last watched table); the CHECK lists match the frozen decisions;
  the guard's allowed status moves match §5.1/§5.2; the RBAC patch grants exactly the
  §3 table; the reference-data patch seeds the five programme types (no meeting type, the
  Advisory Board organizes nothing - §19, 14-12-2026); the validate scripts check every table; the
  live feed lists the right tables (no attendance table, no read marker).

  DB (need a build with Phase 11h2): the tables, seeds and grants exist, and the
  constraints / guard triggers behave. Every throwaway row is inserted inside its
  own SAVEPOINT and rolled back.

The DB-free half ran when this file was written. The same DDL, guards and patches
were also run in a throwaway single-user PostgreSQL 18 (with stand-in tables for the
other modules): fresh run, idempotent re-run, and 47 behaviour checks (25 refusals,
18 acceptances, 4 seed checks). The DB half has NOT been run against the project
database.
"""

import re
import uuid
from contextlib import contextmanager
from pathlib import Path

import psycopg2
import pytest

from api.routers.live import LIVE_FEED_TABLES

ROOT = Path(__file__).resolve().parents[2]
DDL = ROOT / "database" / "ddl" / "16_programmes_events"
ATT_DDL = ROOT / "database" / "ddl" / "10_attendance"
SEED = ROOT / "database" / "seed" / "16_programmes_events" / "01_programmes_events_reference_data_patch.sql"
RBAC = ROOT / "database" / "seed" / "00_bootstrap" / "13_event_permissions_patch.sql"
SCOPE_DDL = ROOT / "database" / "ddl" / "14_finance" / "02_financial_scope.sql"
BUILD_SCRIPTS = ("database/scripts/02_build.sh", "database/scripts/02_build.ps1", "render_build.sh")
VALIDATE_SCRIPTS = ("database/scripts/03_validate.sh", "database/scripts/03_validate.ps1")

# (file, table) in build order. event_registration is built after Finance.
TABLE_FILES = [
    ("01_programme_type.sql", "programme_type"),
    ("02_event_location.sql", "event_location"),
    ("03_event.sql", "event"),
    ("04_event_participant_type.sql", "event_participant_type"),
    ("05_event_day.sql", "event_day"),
    ("06_event_session.sql", "event_session"),
    ("07_event_history.sql", "event_history"),
    ("08_event_attendance_marker.sql", "event_attendance_marker"),
    ("09_event_notice_seen.sql", "event_notice_seen"),
    ("10_event_attendance_response.sql", "event_attendance_response"),       # "Will you attend?" (§20.2)
    ("12_event_registration.sql", "event_registration"),
]
GUARDS = "13_programmes_events_guards.sql"
ATT_FILES = [("06_event_attendance.sql", "event_attendance")]
ATT_GUARD = "07_event_attendance_guard.sql"
TABLES = [t for _, t in TABLE_FILES] + [t for _, t in ATT_FILES]

STATUSES = {"DRAFT", "PUBLISHED", "ACTIVE", "COMPLETED", "CANCELLED"}
# SOL-MOD21-006 §5.1 / §5.2: the only status moves (COMPLETED / CANCELLED are final).
ALLOWED_MOVES = {
    ("DRAFT", "PUBLISHED"), ("DRAFT", "CANCELLED"),
    ("PUBLISHED", "ACTIVE"), ("PUBLISHED", "CANCELLED"),
    ("ACTIVE", "COMPLETED"), ("ACTIVE", "CANCELLED"), ("ACTIVE", "PUBLISHED"),
}
HISTORY_ACTIONS = {"CREATED", "PUBLISHED", "STARTED", "RESCHEDULED", "CANCELLED", "COMPLETED", "CORRECTED", "COPIED"}
REGISTRATION_STATUSES = {"REGISTERED", "PENDING_PAYMENT", "CONFIRMED", "CANCELLED"}
PROGRAMME_TYPES = {"KISHOR_PUJA", "JANMOUTSABA", "SARADIYA_ALOCHANA_CHAKRA", "UPBS",
                   "SPECIAL_EVENT"}          # Rasoutsaba not seeded (owner 13-12-2026); no meeting type (§19, 14-12-2026)
# SOL-MOD21-006 §3 grant table.
GRANTS = {
    "NSS_ERP_ADMIN": {"EVENT_VIEW", "EVENT_MANAGE", "EVENT_CONFIGURE"},
    "NSS_ERP_KENDRA_ADMIN": {"EVENT_VIEW", "EVENT_MANAGE", "EVENT_CONFIGURE"},
    "NSS_ERP_ANCHALIKA_ADMIN": {"EVENT_VIEW", "EVENT_MANAGE"},
    "NSS_ERP_ZILLA_ADMIN": {"EVENT_VIEW", "EVENT_MANAGE"},
    "NSS_ERP_SAKHA_ADMIN": {"EVENT_VIEW", "EVENT_MANAGE"},
    "NSS_ERP_PATHA_CHAKRA_ADMIN": {"EVENT_VIEW", "EVENT_MANAGE"},
    "NSS_ERP_KENDRA_MAHILA_SANGHA_ADMIN": {"EVENT_VIEW", "EVENT_MANAGE"},
    "NSS_ERP_ADVISORY_BOARD_ADMIN": {"EVENT_VIEW", "EVENT_MANAGE"},
    "NSS_ERP_AUDITOR": {"EVENT_VIEW"},
    "NSS_ERP_REPORT_VIEWER": {"EVENT_VIEW"},
}
# On the live feed: every P&E table except the member's own read marker; no attendance table (house rule).
# On the feed: everything but the member's own read marker and the marking tables; the answers to "Will you attend?" ARE on it (§20.3).
FEED_TABLES = {t for t in TABLES if t not in {"event_notice_seen", "event_attendance", "event_attendance_marker"}}


def _text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _script(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def _code_only(sql: str) -> str:
    return re.sub(r"--.*", "", sql)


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

def test_folder_holds_exactly_the_table_files_and_the_guard_file():
    assert {p.name for p in DDL.glob("*.sql")} == {f for f, _ in TABLE_FILES} | {GUARDS}


@pytest.mark.parametrize("file,table", TABLE_FILES + ATT_FILES)
def test_each_table_file_creates_its_table_with_no_alter(file, table):
    folder = ATT_DDL if (file, table) in ATT_FILES else DDL
    code = _code_only(_text(folder / file))
    assert f"CREATE TABLE IF NOT EXISTS nss.{table}" in code
    assert "ALTER TABLE" not in code.upper()


@pytest.mark.parametrize("file,table", TABLE_FILES + ATT_FILES)
def test_audit_columns_present_and_actor_fks_never_hand_written(file, table):
    folder = ATT_DDL if (file, table) in ATT_FILES else DDL
    code = _code_only(_text(folder / file))
    for col in ("is_active", "created_at", "created_by_sangha_sevi_pk"):
        assert re.search(rf"\b{col}\b", code), f"{table}: no {col}"
    # the audit-actor patch (Phase 13c) adds those FKs; a hand-written one would duplicate it
    assert not re.search(r"FOREIGN KEY \(\w+_by_sangha_sevi_pk\)", code), table


@pytest.mark.parametrize("rel", BUILD_SCRIPTS)
def test_build_scripts_run_every_file(rel):
    text = _script(rel)
    for f, _ in TABLE_FILES:
        assert f in text, f"{rel} never runs {f}"
    for f in (GUARDS, ATT_GUARD, ATT_FILES[0][0], SEED.name, RBAC.name):
        assert f in text, f"{rel} never runs {f}"


@pytest.mark.parametrize("rel", BUILD_SCRIPTS)
def test_build_order(rel):
    # command lines only: the header comments name some of these files too
    text = "\n".join(ln for ln in _script(rel).replace("\\", "/").splitlines()
                     if re.match(r"\s*(run_ddl|run_sql|Invoke-Ddl|Invoke-Sql)\b", ln))
    event = _pos(text, "03_event.sql")
    scope = _pos(text, "02_financial_scope.sql")
    transaction = _pos(text, "06_financial_transaction.sql")
    registration = _pos(text, "12_event_registration.sql")
    attendance = _pos(text, "06_event_attendance.sql")
    guards = _pos(text, GUARDS)
    att_guard = _pos(text, ATT_GUARD)
    live = _pos(text, "02_live_change_triggers.sql")
    assert event < scope, "the P&E core must be built before financial_scope (event_pk FK)"
    assert transaction < registration, "event_registration must be built after financial_transaction"
    assert _pos(text, "09_event_notice_seen.sql") < attendance < guards < att_guard, \
        "event_attendance after the P&E tables; its guard after the P&E guards it reuses"
    assert registration < live, "the live triggers must run after the last watched table exists"
    assert _pos(text, "12_finance_permissions_revoke_patch.sql") < _pos(text, RBAC.name)


def test_the_three_build_scripts_wire_the_phase_identically():
    """Same files, same order, in 02_build.sh, 02_build.ps1 and render_build.sh (command lines only, not comments)."""
    pattern = r"(16_programmes_events/\S+?\.sql|10_attendance/0[67]_\S+?\.sql|00_bootstrap/13_\S+?\.sql)"

    def runs(rel):
        lines = [ln for ln in _script(rel).replace("\\", "/").splitlines()
                 if re.match(r"\s*(run_ddl|run_sql|Invoke-Ddl|Invoke-Sql)\b", ln)]
        return [m.group(0) for ln in lines for m in [re.search(pattern, ln)] if m]

    sh = runs("database/scripts/02_build.sh")
    assert len(sh) == len(TABLE_FILES) + len(ATT_FILES) + 4        # + the two guards, the reference data, the RBAC patch
    assert sh == runs("database/scripts/02_build.ps1") == runs("render_build.sh")


@pytest.mark.parametrize("rel", VALIDATE_SCRIPTS)
def test_validate_scripts_check_every_table(rel):
    text = _script(rel)
    for table in TABLES:
        assert re.search(rf"(?:check_table_exists|Check-TableExists) \"{table}\"", text), f"{rel} does not check {table}"
    for needle in ("financial_scope\" \"event_pk", "EVENT_PARTICIPANT_TYPE master_data present",
                   "no programme type is a meeting or organized by the Advisory Board", "event guard triggers present"):
        assert needle in text, f"{rel}: missing '{needle}'"


# ═══════════════════════════════════════════════════════════════════════
# DB-free: the frozen decisions in the DDL
# ═══════════════════════════════════════════════════════════════════════

def test_event_statuses_are_the_five():
    assert _check_values(_text(DDL / "03_event.sql"), "chk_event_status") == STATUSES


def test_history_actions_and_registration_statuses():
    assert _check_values(_text(DDL / "07_event_history.sql"), "chk_event_history_action") == HISTORY_ACTIONS
    assert _check_values(_text(DDL / "12_event_registration.sql"), "chk_event_registration_status") == REGISTRATION_STATUSES


def test_reschedule_cancel_and_correction_need_a_reason():
    assert _check_values(_text(DDL / "07_event_history.sql"), "chk_event_history_reason") == {"RESCHEDULED", "CANCELLED", "CORRECTED"}


def test_guard_allows_exactly_the_frozen_moves():
    guard = _text(DDL / GUARDS)
    moves = set()
    for src, targets in re.findall(r"OLD\.status = '([A-Z]+)'\s+AND NEW\.status IN \(([^)]*)\)", guard):
        for dst in re.findall(r"'([A-Z]+)'", targets):
            moves.add((src, dst))
    assert moves == ALLOWED_MOVES
    assert "OLD.status IN ('COMPLETED', 'CANCELLED')" in guard      # final: no reopening (decision #4)


def test_no_meeting_is_an_event():
    """SOL-MOD21-006 §19 (owner 14-12-2026): meetings are Governance's; the Advisory Board organizes no event."""
    assert not (DDL / "10_advisory_board_meeting.sql").exists() and not (DDL / "11_advisory_board_decision.sql").exists()
    code = _code_only(_text(DDL / "01_programme_type.sql"))
    assert "CHECK (NOT ('ADVISORY_BOARD' = ANY (allowed_organizer_type_codes)))" in code
    assert "is_system" not in code and "ADVISORY_BOARD_MEETING" not in code
    assert "advisory_board" not in _code_only(_text(DDL / GUARDS))


def test_financial_scope_links_its_event_in_the_create_table():
    code = _code_only(_text(SCOPE_DDL))
    assert re.search(r"\bevent_pk UUID NULL", code)
    assert "REFERENCES nss.event (event_pk)" in code
    assert "CHECK (event_pk IS NULL OR scope_type = 'EVENT')" in code
    assert "uq_financial_scope_live_event" in code
    # §20.5 / FIN-BR-069: an event's scope is a year sub-scope, one per global scope per year
    assert "CHECK (event_pk IS NULL OR (financial_year_pk IS NOT NULL AND parent_scope_pk IS NOT NULL))" in code
    assert re.search(r"uq_financial_scope_sub_scope_year\s+ON nss\.financial_scope \(parent_scope_pk, financial_year_pk\)", code)


def test_the_event_carries_two_planned_totals_and_no_money():
    code = _code_only(_text(DDL / "03_event.sql"))
    assert re.search(r"\bplanned_income NUMERIC\(14,2\) NULL", code) and re.search(r"\bplanned_spending NUMERIC\(14,2\) NULL", code)
    assert "chk_event_planned_amounts" in code
    assert "financial_scope_pk" not in code                       # the link is financial_scope.event_pk (Finance builds after P&E)


def test_the_answer_table_and_its_guard():
    code = _code_only(_text(DDL / "10_event_attendance_response.sql"))
    assert "CHECK (answer IN ('YES', 'NO', 'MAYBE'))" in code
    assert "UNIQUE (event_pk, sangha_sevi_pk)" in code
    guard = _code_only(_text(DDL / GUARDS))
    assert "trg_event_attendance_response_guard" in guard and "e.status = 'PUBLISHED'" in guard


# ═══════════════════════════════════════════════════════════════════════
# DB-free: seeds and RBAC
# ═══════════════════════════════════════════════════════════════════════

def _seeded_types() -> set[str]:
    sql = _text(SEED)
    block = sql[sql.index("INSERT INTO nss.programme_type"):]
    return set(re.findall(r"^\s+\('([A-Z_]+)', '", block, re.M))


def test_five_programme_types_open_to_the_default_levels():
    assert _seeded_types() == PROGRAMME_TYPES
    sql = _code_only(_text(SEED))
    # the Sakha-like types come from the ONE SQL definition; the Advisory Board organizes nothing (§19)
    assert "nss.fn_is_sakha_like_org_type(md.value_code)" in sql
    assert "ADVISORY_BOARD" not in sql and "is_system" not in sql
    assert "'SAKHA_SANGHA'" not in sql


def test_reference_patch_seeds_ids_and_participant_types():
    sql = _text(SEED)
    for code, prefix in (("EVENT", "EVT"), ("EVENT_LOCATION", "VEN")):
        assert re.search(rf"\('{code}',\s*'[^']+',\s*'{prefix}',\s*0,\s*0\)", sql), code
    assert "ADVISORY_BOARD_DECISION" not in _code_only(sql)          # meeting numbers are Governance's (GM / GMD)
    assert set(re.findall(r"\('EVENT_PARTICIPANT_TYPE', '([A-Z_]+)'", sql)) == {"PARTICIPANT", "DELEGATE", "GUEST", "VOLUNTEER"}
    assert "festival" not in _code_only(sql).lower()          # answer E: no festivals seeded
    for stmt in ("id_sequence_master", "master_category", "master_data", "programme_type"):
        assert re.search(rf"INSERT INTO nss\.{stmt}.*?ON CONFLICT", sql, re.S), stmt


def test_rbac_patch_grants_exactly_the_section_3_table():
    sql = _text(RBAC)
    pairs = re.findall(r"\('(NSS_ERP_[A-Z_]+)', '(EVENT_[A-Z]+)'\)", sql)
    got: dict[str, set] = {}
    for role, perm in pairs:
        got.setdefault(role, set()).add(perm)
    assert got == GRANTS
    assert len(pairs) == 20
    assert set(re.findall(r"\('(EVENT_[A-Z]+)',\s*\n", sql)) == {"EVENT_VIEW", "EVENT_MANAGE", "EVENT_CONFIGURE"}
    assert "NSS_ERP_ATTENDANCE_MARKER'," not in _code_only(sql)


def test_live_feed_lists_the_right_tables():
    assert FEED_TABLES <= LIVE_FEED_TABLES
    assert "event_notice_seen" not in LIVE_FEED_TABLES
    assert "event_attendance" not in LIVE_FEED_TABLES and "event_attendance_marker" not in LIVE_FEED_TABLES


# ═══════════════════════════════════════════════════════════════════════
# DB tests (a build with Phase 11h2)
# ═══════════════════════════════════════════════════════════════════════

db = pytest.mark.db


def _columns(conn, table):
    with conn.cursor() as cur:
        cur.execute("SELECT column_name FROM information_schema.columns WHERE table_schema='nss' AND table_name=%s", (table,))
        return {r[0] for r in cur.fetchall()}


@contextmanager
def _savepoint(conn):
    name = f"sp_evt_{uuid.uuid4().hex[:10]}"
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


def _fixture(cur):
    """An organization, a member, a venue and a DRAFT UPBS event with its one day (all rolled back)."""
    tag = uuid.uuid4().hex[:6].upper()
    org = _one(cur, "SELECT organization_pk FROM nss.organization WHERE is_active ORDER BY organization_pk LIMIT 1")
    member = _one(cur, "SELECT sangha_sevi_pk FROM nss.sangha_sevi ORDER BY sangha_sevi_pk LIMIT 1")
    ptype = _one(cur, "SELECT programme_type_pk FROM nss.programme_type WHERE programme_type_code = 'UPBS'")
    cur.execute("INSERT INTO nss.event_location (location_id, location_name) VALUES (%s, 'Test hall') RETURNING event_location_pk",
                (f"VENT{tag}",))
    venue = cur.fetchone()[0]
    cur.execute("""INSERT INTO nss.event (event_id, programme_type_pk, event_name, organizer_organization_pk, start_date, end_date)
                   VALUES (%s, %s, 'Test event', %s, DATE '2027-01-10', DATE '2027-01-11') RETURNING event_pk""",
                (f"EVTT{tag}", ptype, org))
    ev = cur.fetchone()[0]
    cur.execute("INSERT INTO nss.event_day (event_pk, day_date, day_number) VALUES (%s, DATE '2027-01-10', 1) RETURNING event_day_pk", (ev,))
    day = cur.fetchone()[0]
    return {"org": org, "member": member, "venue": venue, "event": ev, "day": day, "tag": tag}


@db
@pytest.mark.integration
@pytest.mark.parametrize("table", TABLES)
def test_table_exists(write_conn, table):
    cols = _columns(write_conn, table)
    assert cols, f"nss.{table} is missing"
    assert {"is_active", "created_at", "created_by_sangha_sevi_pk"} <= cols


@db
@pytest.mark.integration
def test_financial_scope_has_event_pk(write_conn):
    assert "event_pk" in _columns(write_conn, "financial_scope")


@db
@pytest.mark.integration
def test_reference_data_and_grants_are_seeded(write_conn):
    with write_conn.cursor() as cur:
        cur.execute("SELECT programme_type_code FROM nss.programme_type WHERE is_active")
        assert PROGRAMME_TYPES <= {r[0] for r in cur.fetchall()}
        cur.execute("SELECT sequence_code, prefix FROM nss.id_sequence_master WHERE sequence_code IN ('EVENT','EVENT_LOCATION','ADVISORY_BOARD_DECISION')")
        assert dict(cur.fetchall()) == {"EVENT": "EVT", "EVENT_LOCATION": "VEN"}
        cur.execute("""SELECT md.value_code FROM nss.master_data md JOIN nss.master_category mc USING (master_category_pk)
                       WHERE mc.category_code = 'EVENT_PARTICIPANT_TYPE' AND md.is_active""")
        assert {"PARTICIPANT", "DELEGATE", "GUEST", "VOLUNTEER"} <= {r[0] for r in cur.fetchall()}
        cur.execute("""SELECT r.role_code, p.permission_code FROM nss.role_permission rp
                       JOIN nss.role_master r USING (role_master_pk) JOIN nss.permission_master p USING (permission_master_pk)
                       WHERE p.permission_code LIKE 'EVENT\\_%%' AND rp.is_active""")
        got: dict[str, set] = {}
        for role, perm in cur.fetchall():
            got.setdefault(role, set()).add(perm)
        assert got == GRANTS


@db
@pytest.mark.integration
def test_guard_triggers_exist(write_conn):
    with write_conn.cursor() as cur:
        cur.execute("""SELECT tgname FROM pg_trigger WHERE NOT tgisinternal AND tgname IN
                       ('trg_event_guard','trg_event_history_append_only','trg_event_session_day_guard',
                        'trg_event_attendance_day_guard','trg_event_attendance_response_guard')""")
        assert len(cur.fetchall()) == 5


@db
@pytest.mark.integration
def test_status_moves_follow_the_frozen_lifecycle(write_conn):
    with _savepoint(write_conn) as cur:
        f = _fixture(cur)
        ev = f["event"]
        _expect(cur, psycopg2.errors.CheckViolation, "UPDATE nss.event SET status='PUBLISHED', published_at=now() WHERE event_pk=%s", (ev,))   # no venue
        _expect(cur, psycopg2.errors.CheckViolation, "UPDATE nss.event SET status='COMPLETED', completed_at=now() WHERE event_pk=%s", (ev,))
        cur.execute("UPDATE nss.event SET status='PUBLISHED', published_at=now(), event_location_pk=%s WHERE event_pk=%s", (f["venue"], ev))
        _expect(cur, psycopg2.errors.CheckViolation, "UPDATE nss.event SET status='DRAFT' WHERE event_pk=%s", (ev,))
        cur.execute("UPDATE nss.event SET status='ACTIVE' WHERE event_pk=%s", (ev,))
        cur.execute("UPDATE nss.event SET status='PUBLISHED' WHERE event_pk=%s", (ev,))              # reschedule to a later start
        cur.execute("UPDATE nss.event SET status='ACTIVE' WHERE event_pk=%s", (ev,))
        cur.execute("UPDATE nss.event SET status='COMPLETED', completed_at=now() WHERE event_pk=%s", (ev,))
        _expect(cur, psycopg2.errors.CheckViolation, "UPDATE nss.event SET status='ACTIVE', completed_at=NULL WHERE event_pk=%s", (ev,))
        _expect(cur, psycopg2.errors.CheckViolation, "UPDATE nss.event SET start_date = start_date + 1 WHERE event_pk=%s", (ev,))
        cur.execute("UPDATE nss.event SET description='Corrected' WHERE event_pk=%s", (ev,))          # corrections stay possible
        _expect(cur, psycopg2.errors.CheckViolation, "UPDATE nss.event SET event_id = event_id || 'X' WHERE event_pk=%s", (ev,))


@db
@pytest.mark.integration
def test_cancellation_needs_a_reason_and_is_final(write_conn):
    with _savepoint(write_conn) as cur:
        ev = _fixture(cur)["event"]
        _expect(cur, psycopg2.errors.CheckViolation, "UPDATE nss.event SET status='CANCELLED', cancelled_at=now() WHERE event_pk=%s", (ev,))
        cur.execute("UPDATE nss.event SET status='CANCELLED', cancelled_at=now(), cancellation_reason='Venue unavailable' WHERE event_pk=%s", (ev,))
        _expect(cur, psycopg2.errors.CheckViolation,
                "UPDATE nss.event SET status='DRAFT', cancelled_at=NULL, cancellation_reason=NULL WHERE event_pk=%s", (ev,))


@db
@pytest.mark.integration
def test_history_is_append_only(write_conn):
    with _savepoint(write_conn) as cur:
        ev = _fixture(cur)["event"]
        _expect(cur, psycopg2.errors.CheckViolation, "INSERT INTO nss.event_history (event_pk, action) VALUES (%s, 'RESCHEDULED')", (ev,))
        cur.execute("INSERT INTO nss.event_history (event_pk, action, reason) VALUES (%s, 'RESCHEDULED', 'Rain') RETURNING event_history_pk", (ev,))
        pk = cur.fetchone()[0]
        _expect(cur, psycopg2.errors.CheckViolation, "UPDATE nss.event_history SET reason='x' WHERE event_history_pk=%s", (pk,))


@db
@pytest.mark.integration
def test_a_day_belongs_to_its_own_event(write_conn):
    with _savepoint(write_conn) as cur:
        a = _fixture(cur)
        b = _fixture(cur)
        _expect(cur, psycopg2.errors.UniqueViolation,
                "INSERT INTO nss.event_day (event_pk, day_date, day_number) VALUES (%s, DATE '2027-01-10', 2)", (a["event"],))
        _expect(cur, psycopg2.errors.CheckViolation,
                "INSERT INTO nss.event_session (event_pk, event_day_pk, session_name) VALUES (%s, %s, 'S')", (a["event"], b["day"]))
        _expect(cur, psycopg2.errors.CheckViolation,
                "INSERT INTO nss.event_attendance (event_pk, event_day_pk, sangha_sevi_pk) VALUES (%s, %s, %s)", (a["event"], b["day"], a["member"]))


@db
@pytest.mark.integration
def test_attendance_once_per_member_per_day_walk_ins_allowed(write_conn):
    with _savepoint(write_conn) as cur:
        f = _fixture(cur)
        sql = "INSERT INTO nss.event_attendance (event_pk, event_day_pk, sangha_sevi_pk) VALUES (%s, %s, %s)"
        cur.execute(sql, (f["event"], f["day"], f["member"]))          # nobody registered: a walk-in
        _expect(cur, psycopg2.errors.UniqueViolation, sql, (f["event"], f["day"], f["member"]))


@db
@pytest.mark.integration
def test_whole_event_mark_alongside_day_marks(write_conn):
    """Owner 12-12-2026: an event-wide mark as well as per-day marks."""
    with _savepoint(write_conn) as cur:
        f = _fixture(cur)
        whole = "INSERT INTO nss.event_attendance (event_pk, sangha_sevi_pk) VALUES (%s, %s)"
        cur.execute(whole, (f["event"], f["member"]))                  # present for the whole event
        cur.execute("INSERT INTO nss.event_attendance (event_pk, event_day_pk, sangha_sevi_pk) VALUES (%s, %s, %s)",
                    (f["event"], f["day"], f["member"]))               # and on its first day
        _expect(cur, psycopg2.errors.UniqueViolation, whole, (f["event"], f["member"]))   # one whole-event mark per member


def test_attendance_day_is_optional_and_both_kinds_are_unique():
    code = _code_only(_text(ATT_DDL / "06_event_attendance.sql"))
    assert re.search(r"\bevent_day_pk UUID NULL", code)
    assert "WHERE is_active = TRUE AND event_day_pk IS NOT NULL" in code
    assert "WHERE is_active = TRUE AND event_day_pk IS NULL" in code


def test_event_attendance_has_the_live_register_index_of_the_weekly_puja():
    """Owner 12-12-2026: event marking uses the weekly Puja register's live view, so it needs the same
    per-row version index (last change) as weekly_sangha_puja_attendance - same expression, no second definition."""
    event = _code_only(_text(ATT_DDL / "06_event_attendance.sql"))
    puja = _code_only(_text(ATT_DDL / "05_attendance_live_version_index_patch.sql"))
    expr = "(GREATEST(created_at, COALESCE(updated_at, created_at)))"
    assert expr in puja
    assert re.search(r"idx_event_attendance_last_change\s+ON nss\.event_attendance\s+\(event_pk, " + re.escape(expr) + r"\)", event)


@db
@pytest.mark.integration
def test_registration_rules(write_conn):
    with _savepoint(write_conn) as cur:
        f = _fixture(cur)
        ptype = _one(cur, """SELECT md.master_data_pk FROM nss.master_data md JOIN nss.master_category mc USING (master_category_pk)
                             WHERE mc.category_code = 'EVENT_PARTICIPANT_TYPE' AND md.value_code = 'PARTICIPANT'""")
        sql = "INSERT INTO nss.event_registration (event_pk, sangha_sevi_pk, participant_type_master_data_pk, status) VALUES (%s, %s, %s, %s)"
        cur.execute(sql, (f["event"], f["member"], ptype, "REGISTERED"))
        _expect(cur, psycopg2.errors.UniqueViolation, sql, (f["event"], f["member"], ptype, "PENDING_PAYMENT"))
        cur.execute("UPDATE nss.event_registration SET status='CANCELLED', cancelled_at=now() WHERE event_pk=%s", (f["event"],))
        cur.execute(sql, (f["event"], f["member"], ptype, "REGISTERED"))                       # re-register after cancelling
        other = _fixture(cur)["event"]
        _expect(cur, psycopg2.errors.CheckViolation,
                "INSERT INTO nss.event_registration (event_pk, sangha_sevi_pk, participant_type_master_data_pk, status, confirmed_at) "
                "VALUES (%s, %s, %s, 'CONFIRMED', now())", (other, f["member"], ptype))          # confirmed needs the booked payment


@db
@pytest.mark.integration
def test_the_advisory_board_organizes_no_event(write_conn):
    with _savepoint(write_conn) as cur:
        _expect(cur, psycopg2.errors.CheckViolation,
                "INSERT INTO nss.programme_type (programme_type_code, programme_type_name, allowed_organizer_type_codes) "
                "VALUES ('TEST_TYPE_X', 'X', ARRAY['KENDRA','ADVISORY_BOARD'])")
        _expect(cur, psycopg2.errors.CheckViolation,
                "INSERT INTO nss.programme_type (programme_type_code, programme_type_name, allowed_organizer_type_codes) "
                "VALUES ('TEST_TYPE_Y', 'Y', ARRAY['ADVISORY_BOARD'])")


def _year(cur):
    return _one(cur, "SELECT financial_year_pk FROM nss.financial_year ORDER BY start_date LIMIT 1")


@db
@pytest.mark.integration
def test_an_event_names_one_live_year_sub_scope(write_conn):
    """§20.5 / FIN-BR-069: Ekamra -> Rasa (global, no year) -> Rasa 2026 (the year's sub-scope) is what an event names."""
    with _savepoint(write_conn) as cur:
        f = _fixture(cur)
        year = _year(cur)
        cur.execute("INSERT INTO nss.financial_scope (scope_code, scope_name, scope_type, organization_pk) VALUES (%s, 'Rasa', 'EVENT', %s) "
                    "RETURNING financial_scope_pk", (f"TSG{f['tag']}", f["org"]))
        glob = cur.fetchone()[0]
        sql = ("INSERT INTO nss.financial_scope (scope_code, scope_name, scope_type, organization_pk, financial_year_pk, parent_scope_pk, event_pk) "
               "VALUES (%s, 'Rasa 2026', %s, %s, %s, %s, %s)")
        _expect(cur, psycopg2.errors.CheckViolation, sql, (f"TSO{f['tag']}", "ORGANIZATION", f["org"], year, glob, f["event"]))   # not an EVENT scope
        _expect(cur, psycopg2.errors.CheckViolation, sql, (f"TSN{f['tag']}", "EVENT", f["org"], year, None, f["event"]))          # no parent
        _expect(cur, psycopg2.errors.CheckViolation, sql, (f"TSY{f['tag']}", "EVENT", f["org"], None, glob, f["event"]))          # no year
        cur.execute(sql, (f"TSE{f['tag']}", "EVENT", f["org"], year, glob, f["event"]))
        _expect(cur, psycopg2.errors.UniqueViolation, sql, (f"TSF{f['tag']}", "EVENT", f["org"], year, glob, None))             # one per year
        other = _fixture(cur)["event"]
        _expect(cur, psycopg2.errors.UniqueViolation, sql, (f"TSH{f['tag']}", "EVENT", f["org"], year, glob, other))


@db
@pytest.mark.integration
def test_planned_amounts_are_never_negative(write_conn):
    with _savepoint(write_conn) as cur:
        ev = _fixture(cur)["event"]
        cur.execute("UPDATE nss.event SET planned_income = 50000, planned_spending = 0 WHERE event_pk = %s", (ev,))
        _expect(cur, psycopg2.errors.CheckViolation, "UPDATE nss.event SET planned_spending = -1 WHERE event_pk = %s", (ev,))


@db
@pytest.mark.integration
def test_answers_only_while_published_one_per_member(write_conn):
    """§20.2: Yes / No / Maybe, one per member per event, changeable only before the event begins."""
    with _savepoint(write_conn) as cur:
        f = _fixture(cur)
        ev, member = f["event"], f["member"]
        sql = "INSERT INTO nss.event_attendance_response (event_pk, sangha_sevi_pk, answer) VALUES (%s, %s, %s)"
        _expect(cur, psycopg2.errors.CheckViolation, sql, (ev, member, "YES"))                    # a DRAFT asks nobody
        cur.execute("UPDATE nss.event SET status='PUBLISHED', published_at=now(), event_location_pk=%s WHERE event_pk=%s", (f["venue"], ev))
        _expect(cur, psycopg2.errors.CheckViolation, sql, (ev, member, "PERHAPS"))
        cur.execute(sql, (ev, member, "MAYBE"))
        _expect(cur, psycopg2.errors.UniqueViolation, sql, (ev, member, "YES"))                   # one row; changing is an UPDATE
        cur.execute("UPDATE nss.event_attendance_response SET answer='YES', answered_at=now() WHERE event_pk=%s", (ev,))
        cur.execute("UPDATE nss.event SET status='ACTIVE' WHERE event_pk=%s", (ev,))
        _expect(cur, psycopg2.errors.CheckViolation,
                "UPDATE nss.event_attendance_response SET answer='NO' WHERE event_pk=%s", (ev,))   # locked from the first day
