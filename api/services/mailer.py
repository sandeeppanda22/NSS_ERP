"""
NSS ERP — sending email (owner 2026-12-27; first use: the Forgot Password code).

ONE place the app sends mail from. Providers are tried in the order of MAIL_PROVIDERS
(api/config.py) until one succeeds:

  SMTP   - any SMTP server; for Gmail: smtp.gmail.com:587 (STARTTLS) with the Gmail
           address and an App password. Python's own smtplib - no new dependency.
  BREVO  - Brevo's web API (https://api.brevo.com/v3/smtp/email), for hosts that block
           mail ports. A plain HTTPS request - no new dependency.

No provider configured = mail_enabled() is False and the callers keep their old
behaviour. A failed send raises MailError (the message names no secret). The pure
builders (build_smtp_message, build_brevo_payload) are unit-tested without a network.
"""

from __future__ import annotations

import json
from email.message import EmailMessage
from email.utils import formataddr

from api.config import settings

KNOWN_PROVIDERS = ("SMTP", "BREVO")
BREVO_URL = "https://api.brevo.com/v3/smtp/email"


class MailError(Exception):
    """No configured provider could send the message."""


# ── configuration ───────────────────────────────────────────────────────

def provider_problem(name: str) -> str | None:
    """Why this provider cannot send with the current settings, or None."""
    if name not in KNOWN_PROVIDERS:
        return f"unknown mail provider {name!r} (use SMTP or BREVO)"
    if not settings.MAIL_FROM_ADDRESS:
        return "MAIL_FROM_ADDRESS is not set"
    if name == "SMTP" and not (settings.SMTP_HOST and settings.SMTP_USERNAME and settings.SMTP_PASSWORD):
        return "SMTP_HOST / SMTP_USERNAME / SMTP_PASSWORD are not all set"
    if name == "BREVO" and not settings.BREVO_API_KEY:
        return "BREVO_API_KEY is not set"
    return None


def usable_providers() -> list[str]:
    return [p for p in settings.MAIL_PROVIDERS if provider_problem(p) is None]


def mail_enabled() -> bool:
    """True when at least one configured provider has everything it needs."""
    return bool(usable_providers())


# ── message builders (pure) ─────────────────────────────────────────────

def build_smtp_message(to: str, subject: str, text: str, html: str | None = None) -> EmailMessage:
    msg = EmailMessage()
    msg["From"] = formataddr((settings.MAIL_FROM_NAME, settings.MAIL_FROM_ADDRESS))
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(text)
    if html:
        msg.add_alternative(html, subtype="html")
    return msg


def build_brevo_payload(to: str, subject: str, text: str, html: str | None = None) -> dict:
    payload = {
        "sender": {"name": settings.MAIL_FROM_NAME, "email": settings.MAIL_FROM_ADDRESS},
        "to": [{"email": to}],
        "subject": subject,
        "textContent": text,
    }
    if html:
        payload["htmlContent"] = html
    return payload


# ── senders ─────────────────────────────────────────────────────────────

def _send_smtp(to: str, subject: str, text: str, html: str | None) -> None:
    import smtplib
    import ssl

    msg = build_smtp_message(to, subject, text, html)
    context = ssl.create_default_context()
    timeout = settings.MAIL_TIMEOUT_SECONDS
    if settings.SMTP_PORT == 465:
        with smtplib.SMTP_SSL(settings.SMTP_HOST, settings.SMTP_PORT, timeout=timeout, context=context) as s:
            s.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
            s.send_message(msg)
    else:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=timeout) as s:
            s.starttls(context=context)
            s.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
            s.send_message(msg)


def _send_brevo(to: str, subject: str, text: str, html: str | None) -> None:
    import urllib.request

    body = json.dumps(build_brevo_payload(to, subject, text, html)).encode("utf-8")
    req = urllib.request.Request(
        BREVO_URL, data=body, method="POST",
        headers={"api-key": settings.BREVO_API_KEY, "Content-Type": "application/json",
                 "Accept": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=settings.MAIL_TIMEOUT_SECONDS) as resp:
        if resp.status >= 300:
            raise MailError(f"Brevo answered {resp.status}")


_SENDERS = {"SMTP": _send_smtp, "BREVO": _send_brevo}


def send_email(to: str, subject: str, text: str, html: str | None = None) -> str:
    """Send one email; returns the provider that sent it. Raises MailError if none could."""
    import logging

    log = logging.getLogger("nss.mailer")
    providers = usable_providers()
    if not providers:
        raise MailError("No mail provider is configured.")
    failures = []
    for name in providers:
        try:
            _SENDERS[name](to, subject, text, html)
            return name
        except Exception as exc:   # noqa: BLE001 - try the next provider; the reason is logged, never shown
            failures.append(name)
            log.warning("Mail via %s failed: %s", name, type(exc).__name__)
    raise MailError("Could not send email via " + ", ".join(failures) + ".")


# ── the messages the app sends ──────────────────────────────────────────

def greeting(first_name: str | None, gender_code: str | None) -> str:
    """The salutation of every email (owner 2026-12-27).

    Male   -> "Jayaguru 🙏🏻 Sandeep Bhai,"  /  "Jayaguru Bhai 🙏🏻," when there is no name
    Female -> "Jayaguru 🙏🏻 Sushree Maa,"      /  "Jayaguru Maa 🙏🏻,"
    Other / not recorded -> "Jayaguru Sandeep," / "Jayaguru,"
    """
    name = (first_name or "").strip()
    title = {"MALE": "Bhai", "FEMALE": "Maa"}.get((gender_code or "").strip().upper())
    if title:
        return f"Jayaguru 🙏🏻 {name} {title}," if name else f"Jayaguru {title} 🙏🏻,"
    return f"Jayaguru {name}," if name else "Jayaguru,"


def _html(hello: str, *paragraphs: str) -> str:
    """The one HTML layout of the app's emails: greeting, paragraphs (already HTML), signature."""
    from html import escape

    return (
        '<div style="font-family:Arial,Helvetica,sans-serif;font-size:15px;color:#1f2937;max-width:480px">'
        f"<p>{escape(hello)}</p>"
        + "".join(paragraphs)
        + f'<p style="color:#6b7280;font-size:13px">{escape(settings.MAIL_FROM_NAME)}</p>'
        "</div>"
    )


_MUTED = '<p style="color:#6b7280;font-size:13px">'


def password_reset_email(first_name: str | None, code: str, minutes: int,
                         gender_code: str | None = None) -> tuple[str, str, str]:
    """(subject, text, html) for the Forgot Password code."""
    from html import escape

    hello = greeting(first_name, gender_code)
    subject = f"Your NSS ERP password reset code: {code}"
    text = (
        f"{hello}\n\n"
        f"Your code to reset your NSS ERP password is: {code}\n\n"
        f"It is valid for {minutes} minutes and can be used once.\n"
        "If you did not ask to reset your password, you can ignore this email - "
        "your password stays as it is.\n\n"
        f"{settings.MAIL_FROM_NAME}\n"
    )
    html = _html(
        hello,
        "<p>Your code to reset your NSS ERP password is:</p>",
        '<p style="font-size:28px;font-weight:700;letter-spacing:6px;color:#0d7377;margin:16px 0">'
        f"{escape(code)}</p>",
        f"<p>It is valid for {int(minutes)} minutes and can be used once.</p>",
        _MUTED + "If you did not ask to reset your password, you can ignore this email - "
        "your password stays as it is.</p>",
    )
    return subject, text, html


def password_reset_done_email(first_name: str | None, gender_code: str | None,
                              when_ist: str) -> tuple[str, str, str]:
    """(subject, text, html) telling the member their password was reset (owner 2026-12-27).

    when_ist: e.g. "27-12-2026, 15:46 IST". The point of this email is the warning: if it was
    not them, someone else has their code - contact the Sakha administrator.
    """
    from html import escape

    hello = greeting(first_name, gender_code)
    subject = "Your NSS ERP password has been reset"
    warn = ("If you did not do this, please contact your Sakha administrator straight away, "
            "so your account can be secured.")
    text = (
        f"{hello}\n\n"
        f"Your NSS ERP password was reset on {when_ist}. You can now sign in with your new password.\n\n"
        f"{warn}\n\n"
        f"{settings.MAIL_FROM_NAME}\n"
    )
    html = _html(
        hello,
        f"<p>Your NSS ERP password was reset on <strong>{escape(when_ist)}</strong>. "
        "You can now sign in with your new password.</p>",
        f'<p style="color:#b91c1c;font-size:14px">{escape(warn)}</p>',
    )
    return subject, text, html
