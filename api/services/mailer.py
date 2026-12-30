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


def _cfg(key: str):
    """A mail setting: the one saved on the Settings page, else the environment (settings_service.value)."""
    from api.services import settings_service
    return settings_service.value(key)

KNOWN_PROVIDERS = ("SMTP", "BREVO")
BREVO_URL = "https://api.brevo.com/v3/smtp/email"


class MailError(Exception):
    """No configured provider could send the message."""


# ── configuration ───────────────────────────────────────────────────────

def provider_problem(name: str) -> str | None:
    """Why this provider cannot send with the current settings, or None."""
    if name not in KNOWN_PROVIDERS:
        return f"unknown mail provider {name!r} (use SMTP or BREVO)"
    if not _cfg("MAIL_FROM_ADDRESS"):
        return "MAIL_FROM_ADDRESS is not set"
    if name == "SMTP" and not (_cfg("SMTP_HOST") and _cfg("SMTP_USERNAME") and _cfg("SMTP_PASSWORD")):
        return "SMTP_HOST / SMTP_USERNAME / SMTP_PASSWORD are not all set"
    if name == "BREVO" and not _cfg("BREVO_API_KEY"):
        return "BREVO_API_KEY is not set"
    return None


def usable_providers() -> list[str]:
    return [p for p in _cfg("MAIL_PROVIDERS") if provider_problem(p) is None]


def mail_enabled() -> bool:
    """True when at least one configured provider has everything it needs."""
    return bool(usable_providers())


# ── message builders (pure) ─────────────────────────────────────────────

def build_smtp_message(to: str, subject: str, text: str, html: str | None = None,
                       attachments: list[tuple[str, str, bytes]] | None = None) -> EmailMessage:
    """attachments: (file name, MIME type e.g. 'application/pdf', bytes) - a receipt's PDF (owner 2026-12-29)."""
    msg = EmailMessage()
    msg["From"] = formataddr((_cfg("MAIL_FROM_NAME"), _cfg("MAIL_FROM_ADDRESS")))
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(text)
    if html:
        msg.add_alternative(html, subtype="html")
    for name, mime, data in attachments or ():
        maintype, _, subtype = mime.partition("/")
        msg.add_attachment(data, maintype=maintype, subtype=subtype or "octet-stream", filename=name)
    return msg


def build_brevo_payload(to: str, subject: str, text: str, html: str | None = None,
                        attachments: list[tuple[str, str, bytes]] | None = None) -> dict:
    import base64

    payload = {
        "sender": {"name": _cfg("MAIL_FROM_NAME"), "email": _cfg("MAIL_FROM_ADDRESS")},
        "to": [{"email": to}],
        "subject": subject,
        "textContent": text,
    }
    if html:
        payload["htmlContent"] = html
    if attachments:
        payload["attachment"] = [{"name": name, "content": base64.b64encode(data).decode("ascii")}
                                 for name, _mime, data in attachments]
    return payload


# ── senders ─────────────────────────────────────────────────────────────

def _send_smtp(to: str, subject: str, text: str, html: str | None, attachments=None) -> None:
    import smtplib
    import ssl

    msg = build_smtp_message(to, subject, text, html, attachments)
    context = ssl.create_default_context()
    timeout = settings.MAIL_TIMEOUT_SECONDS
    if _cfg("SMTP_PORT") == 465:
        with smtplib.SMTP_SSL(_cfg("SMTP_HOST"), _cfg("SMTP_PORT"), timeout=timeout, context=context) as s:
            s.login(_cfg("SMTP_USERNAME"), _cfg("SMTP_PASSWORD"))
            s.send_message(msg)
    else:
        with smtplib.SMTP(_cfg("SMTP_HOST"), _cfg("SMTP_PORT"), timeout=timeout) as s:
            s.starttls(context=context)
            s.login(_cfg("SMTP_USERNAME"), _cfg("SMTP_PASSWORD"))
            s.send_message(msg)


def _send_brevo(to: str, subject: str, text: str, html: str | None, attachments=None) -> None:
    import urllib.request

    body = json.dumps(build_brevo_payload(to, subject, text, html, attachments)).encode("utf-8")
    req = urllib.request.Request(
        BREVO_URL, data=body, method="POST",
        headers={"api-key": _cfg("BREVO_API_KEY"), "Content-Type": "application/json",
                 "Accept": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=settings.MAIL_TIMEOUT_SECONDS) as resp:
        if resp.status >= 300:
            raise MailError(f"Brevo answered {resp.status}")


_SENDERS = {"SMTP": _send_smtp, "BREVO": _send_brevo}


def send_email(to: str, subject: str, text: str, html: str | None = None,
               attachments: list[tuple[str, str, bytes]] | None = None) -> str:
    """Send one email; returns the provider that sent it. Raises MailError if none could."""
    import logging

    log = logging.getLogger("nss.mailer")
    providers = usable_providers()
    if not providers:
        raise MailError("No mail provider is configured.")
    failures = []
    for name in providers:
        try:
            if attachments:
                _SENDERS[name](to, subject, text, html, attachments=attachments)
            else:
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
    Other / not recorded (e.g. SS1, the NSS ERP Administrator) -> "Jayaguru 🙏🏻 Sandeep," / "Jayaguru 🙏🏻,"
    """
    name = (first_name or "").strip()
    title = {"MALE": "Bhai", "FEMALE": "Maa"}.get((gender_code or "").strip().upper())
    if title:
        return f"Jayaguru 🙏🏻 {name} {title}," if name else f"Jayaguru {title} 🙏🏻,"
    return f"Jayaguru 🙏🏻 {name}," if name else "Jayaguru 🙏🏻,"


def _html(hello: str, *paragraphs: str) -> str:
    """The one HTML layout of the app's emails: greeting, paragraphs (already HTML), signature."""
    from html import escape

    return (
        '<div style="font-family:Arial,Helvetica,sans-serif;font-size:15px;color:#1f2937;max-width:480px">'
        f"<p>{escape(hello)}</p>"
        + "".join(paragraphs)
        + f'<p style="color:#6b7280;font-size:13px">{escape(_cfg("MAIL_FROM_NAME"))}</p>'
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
        f"{_cfg("MAIL_FROM_NAME")}\n"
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


# How the password was changed - one line in the email (owner 2026-12-28: a confirmation after EVERY change).
PASSWORD_CHANGE_HOW = {
    "RESET_WITH_CODE": "You reset it with the code sent to this email address.",
    "CHANGED_BY_YOU": "You changed it yourself while signed in.",
    "TEMPORARY_REPLACED": "You replaced the temporary password with your own.",
    "FIRST_PASSWORD": "You set it for the first time (you registered with Google).",
    "RESET_BY_ADMIN": "Your Sakha administrator reset it and will give you the new password.",
}


def now_ist_text() -> str:
    """'27-12-2026, 15:46 IST' - dates DD-MM-YYYY, times in IST (owner preference).

    A fixed +05:30 offset: India has no daylight saving, and it needs no time-zone database
    (which Windows lacks without an extra package).
    """
    from datetime import datetime, timedelta, timezone

    return datetime.now(timezone(timedelta(hours=5, minutes=30))).strftime("%d-%m-%Y, %H:%M IST")


def password_changed_email(first_name: str | None, gender_code: str | None,
                           when_ist: str, how: str) -> tuple[str, str, str]:
    """(subject, text, html) telling the member their password was changed (owner 2026-12-27 / 12-28).

    how: a PASSWORD_CHANGE_HOW key. Never carries the password itself (owner 2026-12-28: "leave it").
    The point of this email is the warning: if it was not them, contact the Sakha administrator.
    """
    from html import escape

    hello = greeting(first_name, gender_code)
    subject = "Your NSS ERP password has been changed"
    how_line = PASSWORD_CHANGE_HOW[how]
    warn = ("If you did not do this, please contact your Sakha administrator straight away, "
            "so your account can be secured.")
    text = (
        f"{hello}\n\n"
        f"Your NSS ERP password was changed on {when_ist}.\n{how_line}\n\n"
        f"{warn}\n\n"
        f"{_cfg("MAIL_FROM_NAME")}\n"
    )
    html = _html(
        hello,
        f"<p>Your NSS ERP password was changed on <strong>{escape(when_ist)}</strong>.<br>{escape(how_line)}</p>",
        f'<p style="color:#b91c1c;font-size:14px">{escape(warn)}</p>',
    )
    return subject, text, html


def notify_password_changed(cur, person_pk, how: str) -> bool:
    """The ONE way every password change tells the member (owner 2026-12-28). Best effort:
    the change has happened either way, so a member with no email, mail not set up or a failed
    send is not an error - it is logged and the change stands. Returns True when an email went."""
    import logging

    if not mail_enabled():
        return False
    email, first_name, gender_code = recipient(cur, person_pk)
    if not email:
        return False
    subject, text, html = password_changed_email(first_name, gender_code, now_ist_text(), how)
    try:
        send_email(email, subject, text, html)
        return True
    except MailError:
        logging.getLogger("nss.mailer").warning("Password-changed email could not be sent (%s).", how)
        return False


# ── who the mail goes to (shared by every flow that emails a member) ───────

def recipient(cur, person_pk) -> tuple[str | None, str | None, str | None]:
    """(email, first_name, GENDER value_code) of a person - for the greeting and the To: line."""
    cur.execute(
        """
        SELECT p.email, p.first_name, g.value_code
        FROM nss.person p
        LEFT JOIN nss.master_data g ON g.master_data_pk = p.gender_master_data_pk
        WHERE p.person_pk = %s
        """,
        (str(person_pk),),
    )
    email, first_name, gender_code = cur.fetchone() or (None, None, None)
    return (email or "").strip() or None, first_name, gender_code


def mask_email(email: str) -> str:
    """'member.name@example.com' -> 'me*********@example.com' (how the pages show where mail went)."""
    parts = email.split("@")
    if len(parts) != 2:
        return email
    local = parts[0]
    show = local[:2] if len(local) > 2 else local[:1]
    return f"{show}{'*' * (len(local) - len(show))}@{parts[1]}"


def temporary_password_email(first_name: str | None, gender_code: str | None, login_id: str,
                             password: str, valid_days: int, login_url: str) -> tuple[str, str, str]:
    """(subject, text, html) carrying a temporary password an administrator sent (owner 2026-12-28)."""
    from html import escape

    hello = greeting(first_name, gender_code)
    subject = "Your NSS ERP login"
    steps = (f"Sign in at {login_url} with your ID and this temporary password. You will be asked to "
             "set your own password straight away.")
    expiry = (f"The temporary password works for {valid_days} days. After that, ask your Sakha "
              "administrator to send a new one.")
    text = (
        f"{hello}\n\n"
        "An NSS ERP login has been set up for you.\n\n"
        f"Your ID: {login_id}\n"
        f"Temporary password: {password}\n\n"
        f"{steps}\n{expiry}\n\n"
        "Never share this password with anyone.\n\n"
        f"{_cfg("MAIL_FROM_NAME")}\n"
    )
    html = _html(
        hello,
        "<p>An NSS ERP login has been set up for you.</p>",
        '<table style="border-collapse:collapse;margin:12px 0">'
        f'<tr><td style="padding:4px 12px 4px 0;color:#6b7280">Your ID</td>'
        f'<td style="padding:4px 0;font-weight:700">{escape(login_id)}</td></tr>'
        f'<tr><td style="padding:4px 12px 4px 0;color:#6b7280">Temporary password</td>'
        f'<td style="padding:4px 0;font-weight:700;font-family:monospace;font-size:17px;color:#0d7377">'
        f"{escape(password)}</td></tr></table>",
        f'<p>Sign in at <a href="{escape(login_url)}">{escape(login_url)}</a> with your ID and this '
        "temporary password. You will be asked to set your own password straight away.</p>",
        _MUTED + escape(expiry) + " Never share this password with anyone.</p>",
    )
    return subject, text, html


# ── emails queued for members (owner 2026-12-29; sent by api/services/email_outbox.py) ──

def _app_link(path: str = "/dashboard") -> str:
    """The app's public address + path, for the 'open the app' line (PUBLIC_BASE_URL; empty = no link)."""
    base = (_cfg("PUBLIC_BASE_URL") or "").rstrip("/")
    return f"{base}{path}" if base else ""


def _open_line(link: str) -> tuple[str, str]:
    """(text line, html paragraph) pointing to the app, or empty strings when the address is not set."""
    from html import escape

    if not link:
        return "", ""
    return f"Open the app: {link}\n", f'<p><a href="{escape(link)}">Open the app</a></p>'


def notice_email(first_name: str | None, gender_code: str | None, title: str, posted_by: str | None,
                 body: str) -> tuple[str, str, str]:
    """(subject, text, html) for a notice posted to the member's Sakha or above."""
    from html import escape

    hello = greeting(first_name, gender_code)
    excerpt = body if len(body) <= 600 else body[:600].rstrip() + "..."
    by = f" by {posted_by}" if posted_by else ""
    link_text, link_html = _open_line(_app_link("/dashboard"))
    off = "You get this because notice emails are switched on in your Settings > Notifications."
    subject = f"Notice: {title}"
    text = (f"{hello}\n\nA new notice has been posted{by}:\n\n{title}\n\n{excerpt}\n\n{link_text}\n"
            f"{off}\n\n{_cfg('MAIL_FROM_NAME')}\n")
    html = _html(
        hello,
        f"<p>A new notice has been posted{escape(by)}:</p>",
        f'<p style="font-weight:700;font-size:16px;color:#0d7377">{escape(title)}</p>',
        '<p style="white-space:pre-line">' + escape(excerpt) + "</p>",
        link_html,
        _MUTED + escape(off) + "</p>",
    )
    return subject, text, html


def receipt_email(first_name: str | None, gender_code: str | None, receipt_number: str, amount_text: str,
                  for_what: str | None, received_by: str | None, receipt_date: str) -> tuple[str, str, str]:
    """(subject, text, html) carrying a payment receipt; the PDF is attached by the sender."""
    from html import escape

    hello = greeting(first_name, gender_code)
    subject = f"Your NSS receipt {receipt_number}"
    rows = [("Receipt number", receipt_number), ("Amount", amount_text), ("Date", receipt_date)]
    if for_what:
        rows.append(("For", for_what))
    if received_by:
        rows.append(("Received by", received_by))
    text = (f"{hello}\n\nThank you. Your receipt is attached as a PDF.\n\n"
            + "".join(f"{k}: {v}\n" for k, v in rows)
            + f"\nYou can also download it any time from the Pranami tab of your dashboard.\n\n{_cfg('MAIL_FROM_NAME')}\n")
    html = _html(
        hello,
        "<p>Thank you. Your receipt is attached as a PDF.</p>",
        '<table style="border-collapse:collapse;margin:12px 0">'
        + "".join(f'<tr><td style="padding:4px 12px 4px 0;color:#6b7280">{escape(k)}</td>'
                  f'<td style="padding:4px 0;font-weight:700">{escape(str(v))}</td></tr>' for k, v in rows)
        + "</table>",
        _MUTED + "You can also download it any time from the Pranami tab of your dashboard.</p>",
    )
    return subject, text, html


def profile_changed_email(first_name: str | None, gender_code: str | None, when_ist: str, by_self: bool,
                          what: list[str]) -> tuple[str, str, str]:
    """(subject, text, html) telling the member their profile changed. Names WHAT changed, never the values."""
    from html import escape

    hello = greeting(first_name, gender_code)
    who = "You changed it yourself." if by_self else "An administrator of the Sangha changed it."
    items = ", ".join(what) if what else "your details"
    warn = "If this was not expected, please contact your Sakha administrator."
    subject = "Your NSS profile has been changed"
    text = (f"{hello}\n\nYour NSS profile was changed on {when_ist}.\nChanged: {items}.\n{who}\n\n{warn}\n\n"
            f"{_cfg('MAIL_FROM_NAME')}\n")
    html = _html(
        hello,
        f"<p>Your NSS profile was changed on <strong>{escape(when_ist)}</strong>.</p>",
        f"<p>Changed: <strong>{escape(items)}</strong>.<br>{escape(who)}</p>",
        _MUTED + escape(warn) + "</p>",
    )
    return subject, text, html


def account_closure_email(first_name: str | None, gender_code: str | None, approved: bool,
                          remarks: str | None) -> tuple[str, str, str]:
    """(subject, text, html) with the decision on the member's request to close their account."""
    from html import escape

    hello = greeting(first_name, gender_code)
    if approved:
        subject = "Your NSS login has been closed"
        line = ("As you asked, your NSS login has been closed. This does not end your membership: under the Bye-Law, "
                "membership ends only as set out in section B(d). The Sangha keeps its records about you, as its "
                "Secretary maintains all records and finance accounts. To use the app again, ask your Sakha administrator.")
    else:
        subject = "Your request to close your NSS login"
        line = "Your request to close your NSS login was not approved."
    why = f"Reason: {remarks}" if remarks else ""
    text = f"{hello}\n\n{line}\n{why}\n\n{_cfg('MAIL_FROM_NAME')}\n"
    html = _html(hello, f"<p>{escape(line)}</p>", f"<p>{escape(why)}</p>" if why else "")
    return subject, text, html
