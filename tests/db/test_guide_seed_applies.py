"""
The guide seed files really run on PostgreSQL (integration; needs the local database, changes nothing).

tests/db/test_guide_seed_shape.py proves the files are well formed text. This test proves the database accepts them: it runs
every file of database/seed/15_guide in order, inside the test session's savepoint (rolled back at the end of the module),
and then checks that EVERY parsed topic, step and FAQ exists in the tables. The steps INSERT joins to the topics, so a step
whose topic did not exist would be dropped silently; this catches that too.

It checks presence, not equality of the table sizes: a database built from older files still holds rows the new files no
longer have (until it is rebuilt), and "ON CONFLICT DO NOTHING" never removes or rewrites them.
"""

import pytest

from tests.db.test_guide_seed_shape import FILES, parse_file

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def applied(write_conn):
    """Run every seed file once, in file order, and return the parsed rows."""
    parsed = {}
    with write_conn.cursor() as cur:
        for path in FILES:
            cur.execute(path.read_text(encoding="utf-8"))
            parsed[path.name] = parse_file(path)
    return parsed


def test_every_file_runs_without_a_database_error(applied):
    assert len(applied) == len(FILES)


def test_every_topic_is_in_the_table(applied, write_conn):
    wanted = {row[0] for d in applied.values() for row in d["topics"]}
    with write_conn.cursor() as cur:
        cur.execute("SELECT topic_code FROM nss.guide_topic WHERE language_code = 'en'")
        have = {r[0] for r in cur.fetchall()}
    assert sorted(wanted - have) == []


def test_every_step_is_in_the_table(applied, write_conn):
    wanted = {(row[0], row[1]) for d in applied.values() for row in d["steps"]}
    with write_conn.cursor() as cur:
        cur.execute(
            "SELECT t.topic_code, s.step_no FROM nss.guide_step s "
            "JOIN nss.guide_topic t ON t.guide_topic_pk = s.guide_topic_pk WHERE t.language_code = 'en'"
        )
        have = {(r[0], r[1]) for r in cur.fetchall()}
    missing = sorted(wanted - have)
    assert missing == [], f"{len(missing)} steps were silently dropped, first: {missing[:5]}"


def test_every_faq_is_in_the_table(applied, write_conn):
    wanted = {row[0] for d in applied.values() for row in d["faqs"]}
    with write_conn.cursor() as cur:
        cur.execute("SELECT faq_code FROM nss.guide_faq WHERE language_code = 'en'")
        have = {r[0] for r in cur.fetchall()}
    assert sorted(wanted - have) == []


def test_permissions_named_by_topics_exist_in_the_database(applied, write_conn):
    """The foreign key would already have refused the INSERT; this names the offender if a permission patch has not run."""
    named = {row[5] for d in applied.values() for row in d["topics"] if row[5]} | {
        row[2] for d in applied.values() for row in d["faqs"] if row[2]
    }
    with write_conn.cursor() as cur:
        cur.execute("SELECT permission_code FROM nss.permission_master")
        have = {r[0] for r in cur.fetchall()}
    assert sorted(named - have) == []
