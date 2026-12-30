"""
NSS ERP - member emails through the queue (owner 2026-12-29): the message builders, attachments, the sender's rules
and the wiring. DB-free (run with --noconftest). The database flow is in tests/api/test_email_outbox.py.
"""
import base64
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def _read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


@pytest.fixture(autouse=True)
def mail_settings(monkeypatch):
    from api.services import settings_service
    values = {"MAIL_FROM_NAME": "Nilachala Saraswata Sangha", "MAIL_FROM_ADDRESS": "nss@example.com",
              "PUBLIC_BASE_URL": "https://nss.example.org"}
    monkeypatch.setattr(settings_service, "value", lambda key, cur=None: values.get(key))


class TestTheMessages:
    def test_a_notice_email_names_the_notice_and_how_to_stop_it(self):
        from api.services import mailer
        subject, text, html = mailer.notice_email("Sandeep", "MALE", "Rasa Utsav", "Ekamra Saraswata Sangha", "Come at 6 pm.")
        assert subject == "Notice: Rasa Utsav"
        assert "Jayaguru 🙏🏻 Sandeep Bhai," in text and "Come at 6 pm." in text
        assert "Settings > Notifications" in text and "https://nss.example.org/dashboard" in text
        assert "<script" not in html

    def test_a_long_notice_is_cut_short_in_the_email(self):
        from api.services import mailer
        _s, text, _h = mailer.notice_email(None, None, "T", None, "x" * 2000)
        assert "x" * 600 + "..." in text and "x" * 601 not in text

    def test_html_in_a_notice_is_shown_as_text(self):
        from api.services import mailer
        _s, _t, html = mailer.notice_email(None, None, "<b>T</b>", None, "<img src=x onerror=alert(1)>")
        assert "<img" not in html and "&lt;img" in html and "&lt;b&gt;T&lt;/b&gt;" in html

    def test_a_receipt_email_has_the_facts(self):
        from api.services import mailer
        subject, text, _h = mailer.receipt_email("Maa", "FEMALE", "RCT9", "Rs. 500.00", "Pranami", "Ekamra", "29-12-2026")
        assert subject == "Your NSS receipt RCT9"
        for part in ("RCT9", "Rs. 500.00", "Pranami", "Ekamra", "29-12-2026", "attached as a PDF"):
            assert part in text

    def test_a_profile_email_names_what_changed_never_the_values(self):
        from api.services import email_outbox, mailer
        what = email_outbox.field_labels(["mobile_number", "country_phone_code", "email", "first_name", "last_name"])
        assert what == ["Mobile number", "Email address", "Name"]
        _s, text, _h = mailer.profile_changed_email("A", None, "29-12-2026, 10:00 IST", False, what)
        assert "Changed: Mobile number, Email address, Name." in text and "An administrator" in text

    @pytest.mark.parametrize("approved,word", [(True, "has been closed"), (False, "was not approved")])
    def test_the_closure_decision_email(self, approved, word):
        from api.services import mailer
        _s, text, _h = mailer.account_closure_email("A", None, approved, "Asked twice")
        assert word in text and "Reason: Asked twice" in text


class TestAttachments:
    def test_smtp_carries_the_pdf(self):
        from api.services import mailer
        msg = mailer.build_smtp_message("a@b.com", "S", "t", "<p>t</p>", [("NSS-Receipt-RCT9.pdf", "application/pdf", b"%PDF-1")])
        parts = [p for p in msg.iter_attachments()]
        assert len(parts) == 1 and parts[0].get_filename() == "NSS-Receipt-RCT9.pdf"
        assert parts[0].get_content_type() == "application/pdf" and parts[0].get_content() == b"%PDF-1"

    def test_brevo_carries_the_pdf(self):
        from api.services import mailer
        payload = mailer.build_brevo_payload("a@b.com", "S", "t", None, [("r.pdf", "application/pdf", b"%PDF-1")])
        assert payload["attachment"] == [{"name": "r.pdf", "content": base64.b64encode(b"%PDF-1").decode()}]

    def test_no_attachment_calls_the_senders_as_before(self, monkeypatch):
        from api.services import mailer
        seen = []
        monkeypatch.setattr(mailer, "usable_providers", lambda: ["SMTP"])
        monkeypatch.setitem(mailer._SENDERS, "SMTP", lambda to, s, t, h: seen.append("old"))
        assert mailer.send_email("a@b.com", "S", "t") == "SMTP" and seen == ["old"]
        monkeypatch.setitem(mailer._SENDERS, "SMTP", lambda to, s, t, h, attachments=None: seen.append(attachments))
        mailer.send_email("a@b.com", "S", "t", attachments=[("r.pdf", "application/pdf", b"x")])
        assert seen[-1] == [("r.pdf", "application/pdf", b"x")]


class TestTheSender:
    def test_nothing_is_sent_while_mail_is_not_set_up(self, monkeypatch):
        from api.services import email_outbox, mailer
        monkeypatch.setattr(mailer, "mail_enabled", lambda: False)
        assert email_outbox.drain(conn=object()) == {"SENT": 0, "SKIPPED": 0, "RETRY": 0, "FAILED": 0}

    def test_the_rules_of_sending(self):
        src = _read("api/services/email_outbox.py")
        send = src[src.index("def send_one"):src.index("def drain")]
        assert "FOR UPDATE SKIP LOCKED" in send and "ORDER BY priority, created_at" in send
        assert send.index("mailer.recipient(cur, person_pk)") < send.index("mailer.send_email(")   # the address of NOW
        assert "settings_service.wants(cur, person_pk, category, \"EMAIL\")" in send               # switched off since
        drain = src[src.index("def drain"):]
        assert "sent_today(cur) >= daily_limit()" in drain and "conn.commit()" in drain

    def test_receipts_and_profile_emails_go_before_notices(self):
        from api.services import email_outbox
        assert email_outbox.PRIORITY["RECEIPTS"] < email_outbox.PRIORITY["NOTICES"]
        assert email_outbox.PRIORITY["PERSONAL"] < email_outbox.PRIORITY["NOTICES"]

    def test_the_kinds_match_the_table_check(self):
        import re
        from api.services import email_outbox
        ddl = _read("database/ddl/18_settings/04_email_outbox.sql")
        listed = re.search(r"category IN \(([^)]*)\)", ddl).group(1)
        assert tuple(v.strip().strip("'") for v in listed.split(",")) == email_outbox.CATEGORIES

    def test_the_address_is_not_stored(self):
        ddl = _read("database/ddl/18_settings/04_email_outbox.sql")
        assert "to_address" not in ddl and "sent_to_masked" in ddl

    def test_the_text_of_an_email_is_kept_out_of_the_audit_logs(self):
        trigger = _read("database/ddl/01_foundation/15_audit_trigger.sql")
        assert "WHEN TG_TABLE_NAME = 'email_outbox'\n                                   THEN ARRAY['body_text', 'body_html']" in trigger

    def test_the_tests_never_start_the_sender(self):
        from api.config import settings
        assert "_settings.EMAIL_WORKER_ENABLED = False" in _read("tests/conftest.py")
        assert '"EMAIL_WORKER_ENABLED": "false"' in _read("tests/ui/conftest.py")
        assert settings.EMAIL_DAILY_LIMIT <= 500                                    # a Gmail account's daily allowance

    def test_the_app_starts_and_stops_the_sender(self):
        main = _read("api/main.py")
        assert "email_outbox.start_worker()" in main and "email_outbox.stop_worker()" in main


class TestTheWiring:
    @pytest.mark.parametrize("rel,call", [
        ("api/routers/notices.py", "email_outbox.enqueue_notice(cur, notice_pk"),
        ("api/routers/finance.py", "email_outbox.enqueue_receipt(cur, receipt_pk"),
        ("api/routers/finance_upi.py", "email_outbox.enqueue_receipt(cur, r_pk"),
        ("api/routers/auth.py", "email_outbox.enqueue_profile_change(cur, user.person_pk, changed_fields, by_self=True"),
        ("api/routers/admin.py", "email_outbox.enqueue_profile_change(cur, person_pk, changed_fields"),
        ("api/routers/person.py", "email_outbox.enqueue_profile_change(cur, person_pk, [\"address\"]"),
    ])
    def test_every_event_queues_its_email(self, rel, call):
        assert call in _read(rel), rel

    def test_a_notice_edit_mails_only_new_audiences(self):
        src = _read("api/services/email_outbox.py")
        assert 'dedupe_key=f"NOTICE:{notice_pk}:{person_pk}"' in src and 'dedupe_key=f"RECEIPT:{receipt_pk}"' in src

    def test_the_audience_is_the_readers_rule_seen_from_the_other_side(self):
        src = _read("api/services/notice_service.py")
        fn = src[src.index("def audience_person_pks"):]
        assert "org_subtree_cte_sql(" in fn                         # the shared walk, no second recursive query
        assert "a.effective_to IS NULL" in fn                       # OPEN affiliations, as member_org_pks
        assert "include_sub_organizations = TRUE" in fn and "notice_status = 'PUBLISHED'" in fn

    def test_the_receipt_pdf_is_made_one_way(self):
        src = _read("api/routers/finance_receipt_pdf.py")
        assert src.count("receipt_pdf.build_receipt_pdf(") == 1 and "def receipt_pdf_file" in src
