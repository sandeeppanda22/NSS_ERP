"""
NSS ERP - member emails through the queue, against the database (owner 2026-12-29): queuing for a notice's audience,
for a profile change, sending within the daily allowance, skipping. Nothing is really sent: the mail senders are
replaced. Everything rolls back with the module SAVEPOINT (tests/conftest.py).
"""
import uuid

import pytest

from api.services import email_outbox, mailer
from tests.api.test_correspondence import _create_person_with_login

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def sakha_pk(write_conn):
    cur = write_conn.cursor()
    cur.execute("""SELECT o.organization_pk FROM nss.organization o
                   JOIN nss.master_data md ON md.master_data_pk = o.organization_type_master_data_pk
                   WHERE md.value_code = 'SAKHA_SANGHA' AND o.is_active = TRUE ORDER BY o.created_at LIMIT 1""")
    row = cur.fetchone()
    if row is None:
        pytest.skip("no Sakha in this database")
    return str(row[0])


@pytest.fixture()
def sent(monkeypatch):
    """Mail 'works' and every email lands in this list instead of a mail server."""
    out = []
    monkeypatch.setattr(mailer, "usable_providers", lambda: ["SMTP"])
    monkeypatch.setitem(mailer._SENDERS, "SMTP",
                        lambda to, s, t, h, attachments=None: out.append({"to": to, "subject": s, "attachments": attachments}))
    return out


def _member(write_conn, sakha_pk, tag):
    m = _create_person_with_login(write_conn, tag, organization_pk=sakha_pk)
    write_conn.cursor().execute("UPDATE nss.person SET email = %s WHERE person_pk = %s",
                                (f"{tag.lower()}.{uuid.uuid4().hex[:6]}@example.test", m["person_pk"]))
    return m


def _rows(write_conn, person_pk, category=None):
    cur = write_conn.cursor()
    cur.execute("SELECT category, send_status, subject, dedupe_key FROM nss.email_outbox WHERE person_pk = %s"
                + (" AND category = %s" if category else "") + " ORDER BY created_at",
                (person_pk, category) if category else (person_pk,))
    return cur.fetchall()


def _notice(write_conn, org_pk, *, sub=False):
    cur = write_conn.cursor()
    cur.execute("INSERT INTO nss.notice (notice_id, organization_pk, title, body) VALUES (%s, %s, 'Satsang', 'At 6 pm') "
                "RETURNING notice_pk", (f"NTCE{uuid.uuid4().hex[:8]}", org_pk))
    pk = cur.fetchone()[0]
    cur.execute("INSERT INTO nss.notice_target (notice_pk, organization_pk, include_sub_organizations) VALUES (%s, %s, %s)",
                (pk, org_pk, sub))
    return pk


class TestQueuing:
    def test_a_notice_reaches_its_members_with_an_email_and_notices_on(self, write_conn, sakha_pk):
        on = _member(write_conn, sakha_pk, "EOON")
        off = _member(write_conn, sakha_pk, "EOOFF")
        none = _member(write_conn, sakha_pk, "EONONE")
        write_conn.cursor().execute("UPDATE nss.person SET email = NULL WHERE person_pk = %s", (none["person_pk"],))
        write_conn.cursor().execute(                                          # notice emails switched off
            "INSERT INTO nss.notification_preference (person_pk, category, channel, is_enabled) VALUES (%s, 'NOTICES', 'EMAIL', FALSE)",
            (off["person_pk"],))
        pk = _notice(write_conn, sakha_pk)
        email_outbox.enqueue_notice(write_conn.cursor(), pk)
        assert [r[0] for r in _rows(write_conn, on["person_pk"])] == ["NOTICES"]
        assert _rows(write_conn, off["person_pk"]) == []
        assert _rows(write_conn, none["person_pk"]) == []

    def test_the_same_notice_never_mails_a_person_twice(self, write_conn, sakha_pk):
        m = _member(write_conn, sakha_pk, "EOTWICE")
        pk = _notice(write_conn, sakha_pk)
        email_outbox.enqueue_notice(write_conn.cursor(), pk)
        email_outbox.enqueue_notice(write_conn.cursor(), pk)                # e.g. the targets were edited
        assert len(_rows(write_conn, m["person_pk"], "NOTICES")) == 1

    def test_a_profile_change_queues_an_email_naming_what_changed(self, client, write_conn, sakha_pk):
        m = _member(write_conn, sakha_pk, "EOPROF")
        r = client.post("/api/v1/auth/login", json={"login_id": m["sangha_sevi_id"], "password": m["password"]})
        h = {"Authorization": f"Bearer {r.json()['access_token']}"}
        assert client.patch("/api/v1/auth/profile", json={"emergency_contact_name": "Ravi"}, headers=h).status_code == 200
        rows = _rows(write_conn, m["person_pk"], "PERSONAL")
        assert rows and rows[-1][2] == "Your NSS profile has been changed"
        cur = write_conn.cursor()
        cur.execute("SELECT body_text FROM nss.email_outbox WHERE person_pk = %s AND category = 'PERSONAL'", (m["person_pk"],))
        body = cur.fetchone()[0]
        assert "Emergency contact" in body and "Ravi" not in body              # what, never the value


def _first_in_line(write_conn, person_pk):
    """Put this person's queued emails at the front, so send_one() takes them before anything else in the database."""
    write_conn.cursor().execute("UPDATE nss.email_outbox SET priority = 1, created_at = '2000-01-01' WHERE person_pk = %s",
                                (person_pk,))


class _NoCommit:
    """The test's own connection for drain(), whose commits must not end the test's transaction."""
    def __init__(self, conn):
        self._conn = conn

    def cursor(self):
        return self._conn.cursor()

    def commit(self):
        pass

    def rollback(self):
        pass


class TestSending:
    def test_a_due_email_is_sent_to_the_address_on_the_profile_now(self, write_conn, sakha_pk, sent):
        m = _member(write_conn, sakha_pk, "EOSEND")
        assert email_outbox.enqueue(write_conn.cursor(), m["person_pk"], "PERSONAL", "Hello", "Body")
        new = f"new.{uuid.uuid4().hex[:6]}@example.test"
        write_conn.cursor().execute("UPDATE nss.person SET email = %s WHERE person_pk = %s", (new, m["person_pk"]))
        _first_in_line(write_conn, m["person_pk"])
        assert email_outbox.send_one(write_conn.cursor()) == "SENT"
        assert sent[-1]["to"] == new                                           # the address of NOW, not when queued
        cur = write_conn.cursor()
        cur.execute("SELECT send_status, sent_to_masked, provider FROM nss.email_outbox WHERE person_pk = %s", (m["person_pk"],))
        status, masked, provider = cur.fetchone()
        assert status == "SENT" and provider == "SMTP" and masked.endswith("@example.test") and "*" in masked

    def test_a_member_with_no_email_any_more_is_skipped(self, write_conn, sakha_pk, sent):
        m = _member(write_conn, sakha_pk, "EOSKIP")
        email_outbox.enqueue(write_conn.cursor(), m["person_pk"], "PERSONAL", "Hello", "Body")
        write_conn.cursor().execute("UPDATE nss.person SET email = NULL WHERE person_pk = %s", (m["person_pk"],))
        _first_in_line(write_conn, m["person_pk"])
        assert email_outbox.send_one(write_conn.cursor()) == "SKIPPED"
        assert _rows(write_conn, m["person_pk"])[0][1] == "SKIPPED"

    def test_the_daily_allowance_stops_the_sender(self, write_conn, sakha_pk, sent, monkeypatch):
        m = _member(write_conn, sakha_pk, "EOCAP")
        email_outbox.enqueue(write_conn.cursor(), m["person_pk"], "PERSONAL", "Hello", "Body")
        monkeypatch.setattr(email_outbox, "daily_limit", lambda: 0)
        assert email_outbox.drain(conn=_NoCommit(write_conn))["SENT"] == 0
        assert _rows(write_conn, m["person_pk"])[0][1] == "QUEUED"                 # it waits for tomorrow

    def test_a_failed_send_is_tried_again_later(self, write_conn, sakha_pk, monkeypatch):
        m = _member(write_conn, sakha_pk, "EOFAIL")
        email_outbox.enqueue(write_conn.cursor(), m["person_pk"], "PERSONAL", "Hello", "Body")
        _first_in_line(write_conn, m["person_pk"])
        monkeypatch.setattr(mailer, "usable_providers", lambda: ["SMTP"])

        def fails(*a, **k):
            raise OSError("down")
        monkeypatch.setitem(mailer._SENDERS, "SMTP", fails)
        assert email_outbox.send_one(write_conn.cursor()) == "RETRY"
        cur = write_conn.cursor()
        cur.execute("SELECT send_status, attempts, next_attempt_at > NOW() FROM nss.email_outbox WHERE person_pk = %s",
                    (m["person_pk"],))
        assert cur.fetchone() == ("QUEUED", 1, True)

    def test_the_text_is_not_copied_into_the_audit_log(self, write_conn, sakha_pk):
        m = _member(write_conn, sakha_pk, "EOAUD")
        email_outbox.enqueue(write_conn.cursor(), m["person_pk"], "PERSONAL", "Hello", "secret-body-7f3c")
        cur = write_conn.cursor()
        cur.execute("SELECT COUNT(*) FROM nss.field_change_log WHERE table_name = 'email_outbox' AND new_value LIKE '%%secret-body-7f3c%%'")
        assert cur.fetchone()[0] == 0
