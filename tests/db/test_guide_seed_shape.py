"""
Shape check for the User Guide seed files (database/seed/15_guide/*.sql). DB-free.

The guide text is SQL data, written by hand in many files. A typo (an unbalanced quote, a step with a gap in its numbers,
a permission code that does not exist, a topic code used twice) would only show up when the database is rebuilt. This test
reads every file the way PostgreSQL would and refuses such mistakes, so a rebuild is never the first place they appear.

It parses the three INSERT statements of each file (topics, steps, FAQs) with a small tokenizer that understands
single-quoted strings ('' escapes) and dollar-quoted strings ($s$ ... $s$), and then checks the rows and how the files fit
together (one topic code in one file, step numbers 1..n with no gap across all files, every topic has steps, ...).
"""

import re
from collections import Counter, defaultdict
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SEED_DIR = REPO / "database" / "seed" / "15_guide"
PERMISSION_SEEDS = [
    REPO / "database" / "seed" / "00_bootstrap" / "01_permission_master.sql",
    # permissions added later by idempotent patches (Assets & Property, Finance)
    REPO / "database" / "seed" / "00_bootstrap" / "05_assets_property_permissions_patch.sql",
    REPO / "database" / "seed" / "00_bootstrap" / "08_finance_permissions_patch.sql",
    REPO / "database" / "seed" / "00_bootstrap" / "09_finance_configure_permission_patch.sql",
]
FILES = sorted(SEED_DIR.glob("*.sql"))

TOPIC_COLS = 8   # topic_code, audience, section_title, title, summary, permission_code, language_code, sort_order
STEP_COLS = 5    # topic_code, step_no, step_text, screenshot_file, screenshot_alt
FAQ_COLS = 7     # faq_code, audience, permission_code, question, answer, language_code, sort_order


# ── a small SQL value tokenizer ────────────────────────────────────────────

class SqlError(Exception):
    pass


def _read_string(text, i):
    """Return (value, next_index) for a quoted string starting at text[i], or raise."""
    if text[i] == "'":
        j = i + 1
        out = []
        while j < len(text):
            if text[j] == "'":
                if j + 1 < len(text) and text[j + 1] == "'":
                    out.append("'")
                    j += 2
                    continue
                return "".join(out), j + 1
            out.append(text[j])
            j += 1
        raise SqlError(f"unterminated single-quoted string near: {text[i:i + 60]!r}")
    m = re.match(r"\$([A-Za-z_]*)\$", text[i:])
    if not m:
        raise SqlError(f"not a string at: {text[i:i + 40]!r}")
    tag = m.group(0)
    start = i + len(tag)
    end = text.find(tag, start)
    if end < 0:
        raise SqlError(f"unterminated dollar-quoted string {tag} near: {text[i:i + 60]!r}")
    return text[start:end], end + len(tag)


def parse_rows(values_sql):
    """Parse '(a, b, ...), (c, d, ...)' into a list of tuples of python values."""
    rows, i, n = [], 0, len(values_sql)
    while i < n:
        c = values_sql[i]
        if c in " \n\r\t,":
            i += 1
            continue
        if c == "-" and values_sql[i:i + 2] == "--":
            i = values_sql.find("\n", i)
            i = n if i < 0 else i
            continue
        if c != "(":
            raise SqlError(f"expected '(' at: {values_sql[i:i + 60]!r}")
        i += 1
        row = []
        while True:
            while i < n and values_sql[i] in " \n\r\t":
                i += 1
            if i >= n:
                raise SqlError("row not closed")
            c = values_sql[i]
            if c in "'$":
                value, i = _read_string(values_sql, i)
                row.append(value)
            elif values_sql[i:i + 4].upper() == "NULL":
                row.append(None)
                i += 4
            else:
                m = re.match(r"-?\d+", values_sql[i:])
                if not m:
                    raise SqlError(f"unexpected value at: {values_sql[i:i + 60]!r}")
                row.append(int(m.group(0)))
                i += len(m.group(0))
            while i < n and values_sql[i] in " \n\r\t":
                i += 1
            if i < n and values_sql[i] == ",":
                i += 1
                continue
            if i < n and values_sql[i] == ")":
                i += 1
                break
            raise SqlError(f"expected ',' or ')' at: {values_sql[i:i + 60]!r}")
        rows.append(tuple(row))
    return rows


def parse_file(path):
    """Return {'topics': [...], 'steps': [...], 'faqs': [...]} rows of one seed file."""
    text = path.read_text(encoding="utf-8")
    out = {"topics": [], "steps": [], "faqs": []}
    # Blank out SQL line comments outside strings by scanning statement by statement.
    pos = 0
    while True:
        m = re.search(r"INSERT\s+INTO\s+nss\.(guide_topic|guide_step|guide_faq)", text[pos:])
        if not m:
            break
        table = m.group(1)
        start = pos + m.start()
        # Statements end at the first ';' that is outside every quoted string.
        i, n = start, len(text)
        end = None
        while i < n:
            c = text[i]
            if c == "'" or (c == "$" and re.match(r"\$[A-Za-z_]*\$", text[i:])):
                try:
                    _, i = _read_string(text, i)
                except SqlError as exc:
                    raise SqlError(f"{path.name}: {exc}")
                continue
            if c == "-" and text[i:i + 2] == "--":
                nl = text.find("\n", i)
                i = n if nl < 0 else nl
                continue
            if c == ";":
                end = i
                break
            i += 1
        if end is None:
            raise SqlError(f"{path.name}: INSERT INTO nss.{table} is never closed with ';'")
        stmt = text[start:end + 1]
        tail = re.search(r"ON\s+CONFLICT\s*\(([^)]*)\)\s*DO\s+NOTHING\s*;\s*$", stmt)
        if not tail:
            raise SqlError(f"{path.name}: INSERT INTO nss.{table} does not end in ON CONFLICT (...) DO NOTHING;")
        body = stmt[:tail.start()]
        if table == "guide_step":
            # the steps INSERT selects from a VALUES list joined to guide_topic: take the list between VALUES and ") AS v"
            vm = re.search(r"FROM\s*\(\s*VALUES(.*?)\)\s*AS\s+v\s*\(", body, re.S)
            if not vm:
                raise SqlError(f"{path.name}: guide_step INSERT is not 'SELECT ... FROM (VALUES ...) AS v(...)'")
            out["steps"] += parse_rows(vm.group(1))
        else:
            vm = re.search(r"VALUES(.*)$", body, re.S)
            if not vm:
                raise SqlError(f"{path.name}: INSERT INTO nss.{table} has no VALUES")
            out["topics" if table == "guide_topic" else "faqs"] += parse_rows(vm.group(1))
        pos = end + 1
    return out


@pytest.fixture(scope="module")
def parsed():
    data = {}
    for path in FILES:
        try:
            data[path.name] = parse_file(path)
        except SqlError as exc:
            pytest.fail(str(exc))
    return data


@pytest.fixture(scope="module")
def permission_codes():
    codes = set()
    for seed in PERMISSION_SEEDS:
        codes |= set(re.findall(r"\(\s*'([A-Z][A-Z0-9_]+)'\s*,", seed.read_text(encoding="utf-8")))
    return codes


def _all(parsed, kind):
    return [(name, row) for name, d in parsed.items() for row in d[kind]]


# ── per row ────────────────────────────────────────────────────────────────

def test_there_are_guide_seed_files():
    assert FILES, "no seed files in database/seed/15_guide"


def test_every_file_parses(parsed):
    for name, d in parsed.items():
        assert d["topics"] or d["steps"] or d["faqs"], f"{name} holds no guide rows"


def test_topic_rows_have_the_right_shape(parsed, permission_codes):
    for name, row in _all(parsed, "topics"):
        assert len(row) == TOPIC_COLS, f"{name}: topic row has {len(row)} values, expected {TOPIC_COLS}: {row[:2]}"
        code, audience, section, title, summary, perm, lang, order = row
        assert re.fullmatch(r"(MEMBER|ADMIN)_[A-Z0-9_]+", code), f"{name}: bad topic code {code!r}"
        assert audience in ("MEMBER", "ADMIN") and code.startswith(audience + "_"), f"{name}: {code} has audience {audience}"
        assert section and title and summary, f"{name}: {code} has an empty section, title or summary"
        assert lang == "en", f"{name}: {code} language {lang!r}"
        assert isinstance(order, int), f"{name}: {code} sort_order is not a number"
        if audience == "MEMBER":
            assert perm is None, f"{name}: member topic {code} must not name a permission"
        elif perm is not None:
            assert perm in permission_codes, f"{name}: {code} names unknown permission {perm!r}"


def test_step_rows_have_the_right_shape(parsed):
    for name, row in _all(parsed, "steps"):
        assert len(row) == STEP_COLS, f"{name}: step row has {len(row)} values, expected {STEP_COLS}: {row[:2]}"
        code, no, text, shot, alt = row
        assert isinstance(no, int) and no >= 1, f"{name}: {code} step number {no!r}"
        assert text and text.strip(), f"{name}: {code} step {no} is empty"
        if shot is not None:
            assert re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]*\.png", shot), f"{name}: {code} step {no} picture name {shot!r}"
            assert alt, f"{name}: {code} step {no} has a picture but no alt text"


def test_faq_rows_have_the_right_shape(parsed, permission_codes):
    for name, row in _all(parsed, "faqs"):
        assert len(row) == FAQ_COLS, f"{name}: FAQ row has {len(row)} values, expected {FAQ_COLS}: {row[:2]}"
        code, audience, perm, question, answer, lang, order = row
        assert re.fullmatch(r"(MEMBER|ADMIN)_FAQ_[A-Z0-9_]+", code), f"{name}: bad FAQ code {code!r}"
        assert code.startswith(audience + "_"), f"{name}: {code} has audience {audience}"
        assert question.strip() and answer.strip(), f"{name}: {code} has an empty question or answer"
        assert lang == "en" and isinstance(order, int)
        if audience == "MEMBER":
            assert perm is None, f"{name}: member FAQ {code} must not name a permission"
        elif perm is not None:
            assert perm in permission_codes, f"{name}: {code} names unknown permission {perm!r}"


# ── across the files ───────────────────────────────────────────────────────

def test_codes_are_unique_across_all_files(parsed):
    topics = Counter(row[0] for _, row in _all(parsed, "topics"))
    assert [c for c, n in topics.items() if n > 1] == [], f"topic codes used twice: {[c for c, n in topics.items() if n > 1]}"
    faqs = Counter(row[0] for _, row in _all(parsed, "faqs"))
    assert [c for c, n in faqs.items() if n > 1] == [], f"FAQ codes used twice: {[c for c, n in faqs.items() if n > 1]}"


def test_every_step_belongs_to_a_defined_topic_and_every_topic_has_steps(parsed):
    defined = {row[0] for _, row in _all(parsed, "topics")}
    with_steps = {row[0] for _, row in _all(parsed, "steps")}
    assert sorted(with_steps - defined) == [], f"steps for topics nobody defines: {sorted(with_steps - defined)}"
    assert sorted(defined - with_steps) == [], f"topics with no steps: {sorted(defined - with_steps)}"


def test_step_numbers_run_from_one_without_a_gap_or_repeat(parsed):
    numbers = defaultdict(list)
    for _, row in _all(parsed, "steps"):
        numbers[row[0]].append(row[1])
    for code, nums in numbers.items():
        assert sorted(nums) == list(range(1, len(nums) + 1)), f"{code}: step numbers are {sorted(nums)}"


def test_sort_orders_are_not_shared_inside_one_audience(parsed):
    seen = defaultdict(list)
    for name, row in _all(parsed, "topics"):
        seen[(row[1], row[7])].append(f"{row[0]} ({name})")
    clashes = {k: v for k, v in seen.items() if len(v) > 1}
    assert clashes == {}, f"topics sharing a sort order: {clashes}"


def test_faq_sort_orders_are_not_shared_inside_one_audience(parsed):
    seen = defaultdict(list)
    for name, row in _all(parsed, "faqs"):
        seen[(row[1], row[6])].append(f"{row[0]} ({name})")
    clashes = {k: v for k, v in seen.items() if len(v) > 1}
    assert clashes == {}, f"FAQs sharing a sort order: {clashes}"
