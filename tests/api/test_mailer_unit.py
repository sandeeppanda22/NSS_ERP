"""
NSS ERP — sending email: DB-free unit tests (owner 2026-12-27, Forgot Password by email).

    python3 -m pytest tests/api/test_mailer_unit.py --noconftest

Nothing is sent: the senders are replaced, and the message builders are pure.
"""

from pathlib import Path

import pytest

from api.config import settings
from api.services import mailer

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def gmail(monkeypatch):
    monkeypatch.setattr(settings, "MAIL_PROVIDERS", ["SMTP"])
    monkeypatch.setattr(settings, "MAIL_FROM_ADDRESS", "nss.erp@example.com")
    monkeypatch.setattr(settings, "MAIL_FROM_NAME", "Nilachala Saraswata Sangha")
    monkeypatch.setattr(settings, "SMTP_HOST", "smtp.gmail.com")
    monkeypatch.setattr(settings, "SMTP_USERNAME", "nss.erp@example.com")
    monkeypatch.setattr(settings, "SMTP_PASSWORD", "abcdabcdabcdabcd")
    monkeypatch.setattr(settings, "BREVO_API_KEY", "")


class TestConfiguration:

    def test_off_by_default(self, monkeypatch):
        monkeypatch.setattr(settings, "MAIL_PROVIDERS", [])
        assert mailer.mail_enabled() is False

    def test_gmail_smtp_is_usable(self, gmail):
        assert mailer.usable_providers() == ["SMTP"] and mailer.mail_enabled()

    def test_a_provider_missing_its_secret_is_not_used(self, gmail, monkeypatch):
        monkeypatch.setattr(settings, "MAIL_PROVIDERS", ["SMTP", "BREVO"])
        assert mailer.usable_providers() == ["SMTP"]                       # no BREVO_API_KEY
        assert "BREVO_API_KEY" in mailer.provider_problem("BREVO")

    def test_no_sender_address_means_nothing_is_usable(self, gmail, monkeypatch):
        monkeypatch.setattr(settings, "MAIL_FROM_ADDRESS", "")
        assert mailer.mail_enabled() is False

    def test_unknown_provider(self, gmail):
        assert "unknown mail provider" in mailer.provider_problem("PIGEON")


class TestBuilders:

    def test_smtp_message(self, gmail):
        msg = mailer.build_smtp_message("a@b.com", "Hi", "text body", "<p>html</p>")
        assert msg["To"] == "a@b.com" and msg["Subject"] == "Hi"
        assert "Nilachala Saraswata Sangha" in msg["From"] and "nss.erp@example.com" in msg["From"]
        assert msg.is_multipart()                                  # text + html alternative

    def test_brevo_payload(self, gmail):
        p = mailer.build_brevo_payload("a@b.com", "Hi", "text body", "<p>html</p>")
        assert p == {
            "sender": {"name": "Nilachala Saraswata Sangha", "email": "nss.erp@example.com"},
            "to": [{"email": "a@b.com"}], "subject": "Hi",
            "textContent": "text body", "htmlContent": "<p>html</p>",
        }

    def test_reset_email_carries_the_code_and_the_expiry(self, gmail):
        subject, text, html = mailer.password_reset_email("Sandeep", "123456", 15, "MALE")
        assert "123456" in subject and "123456" in text and "123456" in html
        assert text.startswith("Jayaguru 🙏🏻 Sandeep Bhai,") and "15 minutes" in text

    def test_reset_done_email_says_when_and_warns(self, gmail):
        subject, text, html = mailer.password_changed_email("Sita", "FEMALE", "27-12-2026, 15:46 IST", "RESET_WITH_CODE")
        assert subject == "Your NSS ERP password has been changed"
        assert text.startswith("Jayaguru 🙏🏻 Sita Maa,")
        assert "27-12-2026, 15:46 IST" in text and "27-12-2026, 15:46 IST" in html
        assert "contact your Sakha administrator" in text and "contact your Sakha administrator" in html


class TestPasswordChangedEmail:
    """Owner 2026-12-28: a confirmation after EVERY password change, never with the password."""

    @pytest.mark.parametrize("how, words", [
        ("RESET_WITH_CODE", "code sent to this email"),
        ("CHANGED_BY_YOU", "changed it yourself"),
        ("TEMPORARY_REPLACED", "replaced the temporary password"),
        ("FIRST_PASSWORD", "registered with Google"),
        ("RESET_BY_ADMIN", "Sakha administrator reset it"),
    ])
    def test_each_way_says_how(self, gmail, how, words):
        _s, text, html = mailer.password_changed_email("Ram", "MALE", "28-12-2026, 15:20 IST", how)
        assert words in text and words in html

    def test_notify_sends_one_email(self, gmail, monkeypatch):
        sent = []
        monkeypatch.setitem(mailer._SENDERS, "SMTP", lambda to, s, t, h: sent.append((to, s, t)))
        monkeypatch.setattr(mailer, "recipient", lambda cur, pk: ("ram@example.com", "Ram", "MALE"))
        assert mailer.notify_password_changed(None, "p", "CHANGED_BY_YOU") is True
        assert sent[0][0] == "ram@example.com" and sent[0][1] == "Your NSS ERP password has been changed"
        assert "IST" in sent[0][2]

    def test_notify_never_fails_the_change(self, gmail, monkeypatch):
        def fails(*a):
            raise OSError("blocked")

        monkeypatch.setitem(mailer._SENDERS, "SMTP", fails)
        monkeypatch.setattr(mailer, "recipient", lambda cur, pk: ("ram@example.com", "Ram", "MALE"))
        assert mailer.notify_password_changed(None, "p", "CHANGED_BY_YOU") is False      # no exception

    def test_notify_with_no_email_or_no_mail_sends_nothing(self, gmail, monkeypatch):
        monkeypatch.setattr(mailer, "recipient", lambda cur, pk: (None, "Ram", "MALE"))
        assert mailer.notify_password_changed(None, "p", "CHANGED_BY_YOU") is False
        monkeypatch.setattr(settings, "MAIL_PROVIDERS", [])
        assert mailer.notify_password_changed(None, "p", "CHANGED_BY_YOU") is False

    def test_every_change_is_wired(self):
        auth = (ROOT / "api" / "routers" / "auth.py").read_text(encoding="utf-8")
        change = auth.split("def change_password(", 1)[1].split("\ndef ", 1)[0]
        assert '"TEMPORARY_REPLACED" if was_temporary else "CHANGED_BY_YOU"' in change
        assert change.index("temporary_password_pending(") < change.index("UPDATE nss.user_account")
        reset = auth.split("def reset_password_with_otp(", 1)[1].split("\ndef ", 1)[0]
        assert 'mailer.notify_password_changed(cur, person_pk, "RESET_WITH_CODE")' in reset
        google = (ROOT / "api" / "routers" / "google_auth.py").read_text(encoding="utf-8")
        assert 'mailer.notify_password_changed(cur, user.person_pk, "FIRST_PASSWORD")' in google
        admin = (ROOT / "api" / "routers" / "admin.py").read_text(encoding="utf-8")
        reset_admin = admin.split("def reset_password(", 1)[1].split("\ndef ", 1)[0]
        assert 'if not sent_to:\n            mailer.notify_password_changed(cur, person_pk, "RESET_BY_ADMIN")' in reset_admin

    def test_the_password_is_never_in_it(self):
        """Owner 2026-12-28 ("leave it"): the function is never even given a password."""
        import inspect
        params = list(inspect.signature(mailer.password_changed_email).parameters)
        assert params == ["first_name", "gender_code", "when_ist", "how"]
        assert list(inspect.signature(mailer.notify_password_changed).parameters) == ["cur", "person_pk", "how"]


class TestGreeting:
    """Owner 2026-12-27: Bhai for a male member, Maa for a female member."""

    @pytest.mark.parametrize("first_name, gender, expected", [
        ("Sandeep", "MALE", "Jayaguru 🙏🏻 Sandeep Bhai,"),
        (None, "MALE", "Jayaguru Bhai 🙏🏻,"),
        ("Sita", "FEMALE", "Jayaguru 🙏🏻 Sita Maa,"),
        ("", "FEMALE", "Jayaguru Maa 🙏🏻,"),
        ("Ram", None, "Jayaguru 🙏🏻 Ram,"),
        (None, None, "Jayaguru 🙏🏻,"),
        ("Ram", "OTHER", "Jayaguru 🙏🏻 Ram,"),
        ("  Sandeep ", "male", "Jayaguru 🙏🏻 Sandeep Bhai,"),
    ])
    def test_greeting(self, first_name, gender, expected):
        assert mailer.greeting(first_name, gender) == expected

    def test_one_greeting_for_every_email(self):
        src = (ROOT / "api" / "services" / "mailer.py").read_text(encoding="utf-8")
        assert src.count("hello = greeting(first_name, gender_code)") == 3
        assert src.count("Jayaguru") >= 4 and "Namaskar" not in src

    def test_the_name_is_escaped_in_html(self, gmail):
        _s, _t, html = mailer.password_reset_email("<b>x</b>", "123456", 15)
        assert "<b>x</b>" not in html and "&lt;b&gt;" in html

    def test_app_password_spaces_are_dropped(self):
        src = (ROOT / "api" / "config.py").read_text(encoding="utf-8")
        assert 'os.environ.get("SMTP_PASSWORD", "").replace(" ", "")' in src


class TestSending:

    def test_the_first_provider_that_works_sends(self, gmail, monkeypatch):
        monkeypatch.setattr(settings, "MAIL_PROVIDERS", ["SMTP", "BREVO"])
        monkeypatch.setattr(settings, "BREVO_API_KEY", "key")
        sent = []

        def smtp_fails(*a):
            raise OSError("port blocked")

        monkeypatch.setitem(mailer._SENDERS, "SMTP", smtp_fails)
        monkeypatch.setitem(mailer._SENDERS, "BREVO", lambda *a: sent.append(a))
        assert mailer.send_email("a@b.com", "Hi", "t") == "BREVO"
        assert sent and sent[0][0] == "a@b.com"

    def test_all_failing_raises_mail_error_without_secrets(self, gmail, monkeypatch):
        def fails(*a):
            raise OSError("secret-in-error abcdabcdabcdabcd")

        monkeypatch.setitem(mailer._SENDERS, "SMTP", fails)
        with pytest.raises(mailer.MailError) as exc:
            mailer.send_email("a@b.com", "Hi", "t")
        assert "abcdabcdabcdabcd" not in str(exc.value)

    def test_nothing_configured_raises(self, monkeypatch):
        monkeypatch.setattr(settings, "MAIL_PROVIDERS", [])
        with pytest.raises(mailer.MailError):
            mailer.send_email("a@b.com", "Hi", "t")


class TestForgotPasswordWiring:

    def test_the_code_is_emailed_and_shown_only_in_a_dev_install_without_mail(self):
        src = (ROOT / "api" / "routers" / "auth.py").read_text(encoding="utf-8")
        fp = src.split("def forgot_password(", 1)[1].split("def reset_password_with_otp(", 1)[0]
        assert "show_on_screen = settings.DEBUG_MODE and not mail_on" in fp
        assert "otp_debug=otp_plain if show_on_screen else None" in fp
        assert "mailer.send_email(email, subject, text, html)" in fp
        assert "HTTP_503_SERVICE_UNAVAILABLE" in fp          # a failed send keeps no code (rollback)
        assert "no_email=True" in fp and "contact your Sakha administrator" in src

    def test_one_masking_function(self):
        """One definition, in the mail service; the auth router uses it (no second copy)."""
        auth = (ROOT / "api" / "routers" / "auth.py").read_text(encoding="utf-8")
        assert "def _mask_email(" not in auth and "def _mail_facts(" not in auth
        assert "mailer.mask_email(email)" in auth and "mailer.recipient(cur, person_pk)" in auth

    def test_login_page_stops_when_there_is_no_email(self):
        js = (ROOT / "frontend" / "assets" / "js" / "login.js").read_text(encoding="utf-8")
        forgot = js.split("async submitForgotPassword()", 1)[1].split("async ", 1)[0]
        assert "if (data.no_email) {" in forgot and "this.forgotSentByEmail = !!data.sent_by_email;" in forgot

    def test_existing_tests_never_send_real_mail(self):
        support = (ROOT / "tests" / "forgot_password_support.py").read_text(encoding="utf-8")
        assert 'monkeypatch.setattr(settings, "MAIL_PROVIDERS", [])' in support
