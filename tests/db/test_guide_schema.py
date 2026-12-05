"""
Schema, seed and build-wiring tests for the in-app User Guide (Phase 11j).

Two parts:
* DB tests (marked integration): the three tables exist with their constraints, and
  the seeded English content is complete (every expected topic/FAQ present, every
  topic has steps, every permission a topic names is a real permission).
* DB-free tests: the three build scripts (02_build.sh, 02_build.ps1, render_build.sh)
  run the same guide DDL and seed files, so a fresh and a Render build match.
"""

from pathlib import Path

import pytest

from tests.api.test_guide import EXPECTED_ADMIN_TOPICS, EXPECTED_MEMBER_TOPICS

REPO = Path(__file__).resolve().parents[2]
GUIDE_DDL = ["15_guide/01_guide_topic.sql", "15_guide/02_guide_step.sql", "15_guide/03_guide_faq.sql"]
# Every guide content file in the seed folder (one per area); a new file is picked up automatically.
GUIDE_SEEDS = sorted(p.name for p in (REPO / "database" / "seed" / "15_guide").glob("*.sql"))

EXPECTED_FAQS = {
    "MEMBER_FAQ_CANNOT_SIGN_IN", "MEMBER_FAQ_PASSWORD", "MEMBER_FAQ_SAFE",
    "MEMBER_FAQ_WHO_TO_ASK", "MEMBER_FAQ_PHONE", "MEMBER_FAQ_PRINT",
    "ADMIN_FAQ_NOT_SEE_PERSON", "ADMIN_FAQ_APPROVE_GREYED", "ADMIN_FAQ_REJECT_GREYED",
    "ADMIN_FAQ_RECORDED", "ADMIN_FAQ_NO_MENU", "ADMIN_FAQ_SHORT_CODE_RULES",
}


# ── DB-free: build wiring ──────────────────────────────────────────────

@pytest.mark.parametrize("script", [
    "database/scripts/02_build.sh",
    "database/scripts/02_build.ps1",
    "render_build.sh",
])
def test_build_script_runs_the_guide_ddl_and_every_seed_file(script):
    text = (REPO / script).read_text(encoding="utf-8")
    assert "Phase 11j" in text, script
    for ddl in GUIDE_DDL:
        # 02_build.ps1 uses Windows path separators
        assert ddl in text or ddl.replace("/", "\\") in text, f"{script} does not run {ddl}"
    for seed in GUIDE_SEEDS:
        rel = f"15_guide/{seed}"
        assert rel in text or rel.replace("/", "\\") in text, f"{script} does not run {rel}"


def test_there_is_at_least_one_guide_seed_file():
    assert GUIDE_SEEDS, "database/seed/15_guide has no content files"


def test_guide_ddl_files_exist():
    for rel in GUIDE_DDL:
        assert (REPO / "database" / "ddl" / rel).is_file(), rel


@pytest.mark.parametrize("seed", GUIDE_SEEDS)
def test_guide_seed_is_idempotent_on_every_build(seed):
    """The content runs on every build, so every INSERT must end in ON CONFLICT (...) DO NOTHING;."""
    text = (REPO / "database" / "seed" / "15_guide" / seed).read_text(encoding="utf-8")
    inserts = text.count("INSERT INTO")
    assert inserts >= 1
    assert text.count("ON CONFLICT (") == inserts
    assert text.count("DO NOTHING;") == inserts


# ── DB: tables, constraints and seeded content ─────────────────────────


@pytest.mark.integration
def test_guide_tables_exist(write_conn):
    with write_conn.cursor() as cur:
        for table in ("guide_topic", "guide_step", "guide_faq"):
            cur.execute("SELECT to_regclass(%s)", (f"nss.{table}",))
            assert cur.fetchone()[0] is not None, table


@pytest.mark.integration
def test_member_topics_and_faqs_never_carry_a_permission(write_conn):
    with write_conn.cursor() as cur:
        cur.execute("SELECT count(*) FROM nss.guide_topic WHERE audience = 'MEMBER' AND permission_code IS NOT NULL")
        assert cur.fetchone()[0] == 0
        cur.execute("SELECT count(*) FROM nss.guide_faq WHERE audience = 'MEMBER' AND permission_code IS NOT NULL")
        assert cur.fetchone()[0] == 0


@pytest.mark.integration
def test_seeded_topics_and_faqs_are_complete(write_conn):
    with write_conn.cursor() as cur:
        cur.execute("SELECT topic_code FROM nss.guide_topic WHERE is_active AND language_code = 'en'")
        topics = {r[0] for r in cur.fetchall()}
        assert EXPECTED_MEMBER_TOPICS | EXPECTED_ADMIN_TOPICS <= topics

        cur.execute("SELECT faq_code FROM nss.guide_faq WHERE is_active AND language_code = 'en'")
        assert EXPECTED_FAQS <= {r[0] for r in cur.fetchall()}


@pytest.mark.integration
def test_every_seeded_topic_has_steps_numbered_from_one(write_conn):
    with write_conn.cursor() as cur:
        cur.execute(
            """
            SELECT t.topic_code, count(s.guide_step_pk), min(s.step_no)
            FROM   nss.guide_topic t
            LEFT JOIN nss.guide_step s ON s.guide_topic_pk = t.guide_topic_pk AND s.is_active
            WHERE  t.is_active AND t.language_code = 'en'
            GROUP  BY t.topic_code
            """
        )
        for code, n_steps, first in cur.fetchall():
            assert n_steps >= 1, code
            assert first == 1, code


@pytest.mark.integration
def test_every_permission_a_topic_names_exists(write_conn):
    with write_conn.cursor() as cur:
        cur.execute(
            """
            SELECT count(*) FROM nss.guide_topic t
            WHERE t.permission_code IS NOT NULL
              AND NOT EXISTS (SELECT 1 FROM nss.permission_master pm WHERE pm.permission_code = t.permission_code)
            """
        )
        assert cur.fetchone()[0] == 0
