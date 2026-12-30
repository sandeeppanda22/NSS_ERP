"""
NSS ERP - the three tables of the owner decisions of 2026-12-29: account_closure_request, registration_guardian_consent
and email_outbox - their CHECKs and unique rules. Needs the bootstrapped local database (tests/conftest.py rolls back).
"""
import uuid

import pytest
from psycopg2 import errors

pytestmark = pytest.mark.integration

TABLES = ["account_closure_request", "registration_guardian_consent", "email_outbox", "policy_acceptance"]


def _person(cur):
    cur.execute("INSERT INTO nss.person (person_id, first_name, email) VALUES (%s, 'Schema', %s) RETURNING person_pk",
                (f"PSCH{uuid.uuid4().hex[:8].upper()}", f"s.{uuid.uuid4().hex[:6]}@example.test"))
    return cur.fetchone()[0]


def _refused(cur, sql, params, error=errors.CheckViolation):
    cur.execute("SAVEPOINT s")
    with pytest.raises(error):
        cur.execute(sql, params)
    cur.execute("ROLLBACK TO SAVEPOINT s")


@pytest.mark.parametrize("table", TABLES)
def test_the_table_exists(write_conn, table):
    with write_conn.cursor() as cur:
        cur.execute("SELECT to_regclass(%s)", (f"nss.{table}",))
        assert cur.fetchone()[0] is not None


def test_a_refused_closure_request_says_why_and_a_decided_one_has_its_time(write_conn):
    with write_conn.cursor() as cur:
        cur.execute("SELECT user_account_pk, person_pk FROM nss.user_account WHERE is_active = TRUE LIMIT 1")
        row = cur.fetchone()
        if row is None:
            pytest.skip("no user account")
        ua, person = row
        sql = ("INSERT INTO nss.account_closure_request (user_account_pk, person_pk, request_status, decided_at, decision_remarks) "
               "VALUES (%s, %s, %s, %s, %s)")
        _refused(cur, sql, (ua, person, "REFUSED", "2026-12-29", None))         # no reason
        _refused(cur, sql, (ua, person, "APPROVED", None, None))                # decided without a time
        _refused(cur, sql, (ua, person, "PENDING", "2026-12-29", None))         # waiting with a time


def test_only_one_waiting_closure_request_per_login(write_conn):
    with write_conn.cursor() as cur:
        cur.execute("SELECT user_account_pk, person_pk FROM nss.user_account WHERE is_active = TRUE LIMIT 1")
        row = cur.fetchone()
        if row is None:
            pytest.skip("no user account")
        cur.execute("INSERT INTO nss.account_closure_request (user_account_pk, person_pk) VALUES (%s, %s)", row)
        _refused(cur, "INSERT INTO nss.account_closure_request (user_account_pk, person_pk) VALUES (%s, %s)", row,
                 errors.UniqueViolation)


def test_a_child_is_never_their_own_guardian(write_conn):
    with write_conn.cursor() as cur:
        cur.execute("SELECT registration_claim_pk, person_pk FROM nss.registration_claim LIMIT 1")
        row = cur.fetchone()
        if row is None:
            pytest.skip("no registration claim")
        _refused(cur, "INSERT INTO nss.registration_guardian_consent (registration_claim_pk, minor_person_pk, guardian_person_pk) "
                      "VALUES (%s, %s, %s)", (row[0], row[1], row[1]))


def test_an_email_is_sent_only_with_its_time_and_a_pdf_names_its_receipt(write_conn):
    with write_conn.cursor() as cur:
        person = _person(cur)
        base = "INSERT INTO nss.email_outbox (person_pk, category, subject, body_text, send_status, sent_at, attachment_kind) VALUES (%s, %s, 'S', 'B', %s, %s, %s)"
        _refused(cur, base, (person, "PERSONAL", "SENT", None, None))
        _refused(cur, base, (person, "PERSONAL", "QUEUED", "2026-12-29", None))
        _refused(cur, base, (person, "PERSONAL", "QUEUED", None, "RECEIPT_PDF"))  # a PDF with no receipt
        _refused(cur, base, (person, "SMS", "QUEUED", None, None))                 # not an email kind


def test_the_same_dedupe_key_is_queued_once(write_conn):
    with write_conn.cursor() as cur:
        person = _person(cur)
        sql = "INSERT INTO nss.email_outbox (person_pk, category, subject, body_text, dedupe_key) VALUES (%s, 'NOTICES', 'S', 'B', %s)"
        key = f"NOTICE:{uuid.uuid4()}:{person}"
        cur.execute(sql, (person, key))
        _refused(cur, sql, (person, key), errors.UniqueViolation)
