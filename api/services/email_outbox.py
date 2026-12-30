"""
NSS ERP - emails to members, through a queue (owner decisions 2026-12-29).

ONE place for the member emails that are not about signing in:
  NOTICES   a notice posted to the member's Sakha or above - only to members whose notice emails are on
            (settings_service.wants(..., "NOTICES", "EMAIL"); no stored choice = on, the Settings default)
  RECEIPTS  every ISSUED receipt, with its PDF attached (built when sending, from the receipt as it is then)
  PERSONAL  a change to the member's own profile (what changed, never the values) and the decision on a
            request to close their login

How it works:
  * enqueue_*() writes rows into nss.email_outbox on the caller's WRITE cursor, so an email is queued
    only if the change itself commits (a rolled-back notice mails nobody).
  * The address is NOT stored: drain() reads the email on the profile when it sends, so mail only goes to
    the address the member has now (owner 2026-12-29).
  * drain() sends in the background (start_worker(), from api/main.py's lifespan) up to EMAIL_DAILY_LIMIT a
    day (IST); receipts and profile emails go first; what is left goes the next day.
  * A failed send is tried again later (5, 10, 15... minutes), up to EMAIL_MAX_ATTEMPTS, then FAILED.
  * Sign-in emails (reset code, temporary password, password changed) are NOT queued: they go at once, as
    before (api/services/mailer.py), because the member is waiting for them.
"""
from __future__ import annotations

import logging
import threading

from api.config import settings
from api.services import mailer, settings_service

log = logging.getLogger("nss.email_outbox")

CATEGORIES = ("NOTICES", "RECEIPTS", "PERSONAL")
PRIORITY = {"RECEIPTS": 1, "PERSONAL": 1, "NOTICES": 5}
RETRY_MINUTES = 5

# What a profile change email calls each column (the values are never sent).
PROFILE_FIELD_LABELS = {
    "first_name": "Name", "middle_name": "Name", "last_name": "Name",
    "mobile_number": "Mobile number", "country_phone_code": "Mobile number",
    "email": "Email address", "date_of_birth": "Date of birth",
    "gender_master_data_pk": "Gender", "marital_status_master_data_pk": "Marital status",
    "blood_group_master_data_pk": "Blood group",
    "emergency_contact_name": "Emergency contact", "emergency_contact_phone": "Emergency contact",
    "emergency_relationship_master_data_pk": "Emergency contact",
    "remarks": "Remarks", "aadhaar_number": "Aadhaar number", "address": "Address",
}


def field_labels(fields) -> list[str]:
    """The readable names of the changed columns, each once, in the order first seen."""
    seen: list[str] = []
    for f in fields or ():
        label = PROFILE_FIELD_LABELS.get(f) or str(f).replace("_", " ").capitalize()
        if label not in seen:
            seen.append(label)
    return seen


def _has_email(cur, person_pk) -> bool:
    cur.execute("SELECT NULLIF(TRIM(email), '') IS NOT NULL FROM nss.person WHERE person_pk = %s AND is_active = TRUE",
                (str(person_pk),))
    row = cur.fetchone()
    return bool(row and row[0])


def enqueue(cur, person_pk, category: str, subject: str, text: str, html: str | None = None, *,
            dedupe_key: str | None = None, attachment: tuple[str, object] | None = None, actor_sangha_sevi_pk=None) -> bool:
    """Queue one email. Returns False (and queues nothing) when the person has no email address now, does not
    want this kind of email, or was already sent this one (dedupe_key)."""
    if category not in CATEGORIES:
        raise ValueError(f"category must be one of {CATEGORIES}")
    if person_pk is None or not _has_email(cur, person_pk):
        return False
    if not settings_service.wants(cur, person_pk, category, "EMAIL"):
        return False
    kind, source = attachment if attachment else (None, None)
    cur.execute(
        """
        INSERT INTO nss.email_outbox (person_pk, category, subject, body_text, body_html, attachment_kind,
                                      attachment_source_pk, dedupe_key, priority, created_by_sangha_sevi_pk)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (dedupe_key) WHERE dedupe_key IS NOT NULL AND is_active = TRUE DO NOTHING
        """,
        (str(person_pk), category, subject[:300], text, html, kind, str(source) if source else None, dedupe_key,
         PRIORITY[category], str(actor_sangha_sevi_pk) if actor_sangha_sevi_pk else None),
    )
    return cur.rowcount > 0


# ── the three kinds ─────────────────────────────────────────────────────

def enqueue_notice(cur, notice_pk, *, actor_sangha_sevi_pk=None) -> int:
    """Queue the notice email for everyone it reaches (not the poster). Safe to call again after the targets
    change: a person who was already queued for this notice is not queued twice. Returns how many were queued."""
    from api.services import notice_service

    cur.execute(
        """
        SELECT n.title, n.body, o.organization_name, ss.person_pk
          FROM nss.notice n
          LEFT JOIN nss.organization o ON o.organization_pk = n.organization_pk
          LEFT JOIN nss.sangha_sevi ss ON ss.sangha_sevi_pk = n.created_by_sangha_sevi_pk
         WHERE n.notice_pk = %s
        """,
        (str(notice_pk),),
    )
    row = cur.fetchone()
    if row is None:
        return 0
    title, body, posted_by, poster_person = row
    queued = 0
    for person_pk in notice_service.audience_person_pks(cur, notice_pk):
        if poster_person is not None and str(person_pk) == str(poster_person):
            continue
        _email, first_name, gender = mailer.recipient(cur, person_pk)
        subject, text, html = mailer.notice_email(first_name, gender, title, posted_by, body or "")
        if enqueue(cur, person_pk, "NOTICES", subject, text, html, dedupe_key=f"NOTICE:{notice_pk}:{person_pk}",
                   actor_sangha_sevi_pk=actor_sangha_sevi_pk):
            queued += 1
    return queued


def _receipt_person(row: dict):
    """Who a receipt belongs to: the receipt's person, else the transaction's person."""
    return row.get("receipt_person_pk") or row.get("txn_person_pk")


def enqueue_receipt(cur, receipt_pk, *, actor_sangha_sevi_pk=None) -> bool:
    """Queue the receipt email (PDF attached when sent). Nothing for a receipt that names no member."""
    from api.routers import finance_receipt_pdf as RP

    row = RP.load_receipt_row(cur, receipt_pk)
    if row is None or row.get("status") != "ISSUED":
        return False
    person_pk = _receipt_person(row)
    if person_pk is None:
        return False
    _email, first_name, gender = mailer.recipient(cur, person_pk)
    subject, text, html = mailer.receipt_email(
        first_name, gender, str(row["receipt_number"]), f"Rs. {row['amount']}", row.get("head_name"),
        row.get("received_by"), _date_text(row.get("receipt_date")),
    )
    return enqueue(cur, person_pk, "RECEIPTS", subject, text, html, dedupe_key=f"RECEIPT:{receipt_pk}",
                   attachment=("RECEIPT_PDF", receipt_pk), actor_sangha_sevi_pk=actor_sangha_sevi_pk)


def enqueue_profile_change(cur, person_pk, fields, *, by_self: bool, actor_sangha_sevi_pk=None) -> bool:
    """Queue "your profile was changed" (names what changed, never the values)."""
    what = field_labels(fields)
    if not what:
        return False
    _email, first_name, gender = mailer.recipient(cur, person_pk)
    subject, text, html = mailer.profile_changed_email(first_name, gender, mailer.now_ist_text(), by_self, what)
    return enqueue(cur, person_pk, "PERSONAL", subject, text, html, actor_sangha_sevi_pk=actor_sangha_sevi_pk)


def enqueue_account_closure(cur, person_pk, *, approved: bool, remarks: str | None, actor_sangha_sevi_pk=None) -> bool:
    _email, first_name, gender = mailer.recipient(cur, person_pk)
    subject, text, html = mailer.account_closure_email(first_name, gender, approved, remarks)
    return enqueue(cur, person_pk, "PERSONAL", subject, text, html, actor_sangha_sevi_pk=actor_sangha_sevi_pk)


def _date_text(value) -> str:
    """dd-mm-yyyy (owner preference)."""
    if value is None:
        return ""
    try:
        return value.strftime("%d-%m-%Y")
    except AttributeError:
        return str(value)


# ── sending ─────────────────────────────────────────────────────────────

def daily_limit() -> int:
    try:
        return max(0, int(settings_service.value("EMAIL_DAILY_LIMIT")))
    except (TypeError, ValueError):
        return settings.EMAIL_DAILY_LIMIT


def sent_today(cur) -> int:
    """Emails this queue SENT since midnight IST."""
    cur.execute(
        """
        SELECT COUNT(*) FROM nss.email_outbox
         WHERE send_status = 'SENT'
           AND sent_at >= (date_trunc('day', NOW() AT TIME ZONE 'Asia/Kolkata') AT TIME ZONE 'Asia/Kolkata')
        """
    )
    return cur.fetchone()[0]


def _finish(cur, pk, status: str, *, error: str | None = None, provider: str | None = None, to: str | None = None) -> None:
    cur.execute(
        """
        UPDATE nss.email_outbox
           SET send_status = %s, last_error = %s, provider = %s, sent_to_masked = %s,
               sent_at = CASE WHEN %s = 'SENT' THEN NOW() END, updated_at = NOW()
         WHERE email_outbox_pk = %s
        """,
        (status, (error or "")[:300] or None, provider, mailer.mask_email(to) if to else None, status, str(pk)),
    )


def _retry_later(cur, pk, attempts: int, error: str) -> None:
    if attempts >= settings.EMAIL_MAX_ATTEMPTS:
        cur.execute("UPDATE nss.email_outbox SET attempts = %s, send_status = 'FAILED', last_error = %s, updated_at = NOW() "
                    "WHERE email_outbox_pk = %s", (attempts, error[:300], str(pk)))
        return
    cur.execute("UPDATE nss.email_outbox SET attempts = %s, last_error = %s, "
                "next_attempt_at = NOW() + make_interval(mins => %s), updated_at = NOW() WHERE email_outbox_pk = %s",
                (attempts, error[:300], RETRY_MINUTES * attempts, str(pk)))


def _attachment(cur, kind: str | None, source_pk) -> tuple[list | None, str | None]:
    """([(name, mime, bytes)], None) or (None, reason to skip)."""
    if kind is None:
        return None, None
    if kind == "RECEIPT_PDF":
        from api.routers import finance_receipt_pdf as RP

        row = RP.load_receipt_row(cur, source_pk)
        if row is None or row.get("status") != "ISSUED":
            return None, "The receipt is no longer issued."
        data, name = RP.receipt_pdf_file(row)
        return [(name, "application/pdf", data)], None
    return None, f"Unknown attachment {kind}."


def send_one(cur) -> str | None:
    """Pick the next due email (locked, so two senders never take the same one), try it and record the result.
    Returns the outcome (SENT / SKIPPED / RETRY / FAILED) or None when nothing is due."""
    cur.execute(
        """
        SELECT email_outbox_pk, person_pk, category, subject, body_text, body_html, attachment_kind,
               attachment_source_pk, attempts
          FROM nss.email_outbox
         WHERE send_status = 'QUEUED' AND is_active = TRUE AND next_attempt_at <= NOW()
         ORDER BY priority, created_at
         LIMIT 1
         FOR UPDATE SKIP LOCKED
        """
    )
    row = cur.fetchone()
    if row is None:
        return None
    pk, person_pk, category, subject, text, html, kind, source_pk, attempts = row
    to, _first, _gender = mailer.recipient(cur, person_pk)
    if not to:
        _finish(cur, pk, "SKIPPED", error="No email address on the profile.")
        return "SKIPPED"
    if not settings_service.wants(cur, person_pk, category, "EMAIL"):
        _finish(cur, pk, "SKIPPED", error="The member switched these emails off.")
        return "SKIPPED"
    attachments, skip = _attachment(cur, kind, source_pk)
    if skip:
        _finish(cur, pk, "SKIPPED", error=skip)
        return "SKIPPED"
    try:
        provider = mailer.send_email(to, subject, text, html, attachments=attachments)
    except mailer.MailError as exc:
        _retry_later(cur, pk, attempts + 1, str(exc))
        return "FAILED" if attempts + 1 >= settings.EMAIL_MAX_ATTEMPTS else "RETRY"
    _finish(cur, pk, "SENT", provider=provider, to=to)
    return "SENT"


def drain(conn=None, *, max_count: int | None = None) -> dict:
    """Send what is due, within today's allowance. Each email is its own transaction (committed before the next),
    so a crash never sends one twice. Returns counts. Nothing happens while mail is not set up (the emails wait)."""
    counts = {"SENT": 0, "SKIPPED": 0, "RETRY": 0, "FAILED": 0}
    if not mailer.mail_enabled():
        return counts
    own = conn is None
    if own:
        from api.database import checkout_write
        conn = checkout_write()
    try:
        budget = max_count if max_count is not None else settings.EMAIL_BATCH_SIZE
        while budget > 0:
            with conn.cursor() as cur:
                if sent_today(cur) >= daily_limit():
                    break                          # today's allowance used: the rest goes tomorrow
                outcome = send_one(cur)
            conn.commit()
            if outcome is None:
                break
            counts[outcome] += 1
            budget -= 1
    except Exception:                              # noqa: BLE001 - never let the background sender die
        conn.rollback()
        log.exception("Email outbox: sending stopped")
    finally:
        if own:
            from api.database import release_write
            release_write(conn)
    return counts


# ── the background sender ───────────────────────────────────────────────

_stop = threading.Event()
_thread: threading.Thread | None = None


def _loop() -> None:
    while not _stop.wait(settings.EMAIL_WORKER_INTERVAL_SECONDS):
        try:
            drain()
        except Exception:                          # noqa: BLE001
            log.exception("Email outbox: a round failed")


def start_worker() -> bool:
    """Start the background sender (api/main.py lifespan). Off when EMAIL_WORKER_ENABLED is false (the tests)."""
    global _thread
    if not settings.EMAIL_WORKER_ENABLED or (_thread is not None and _thread.is_alive()):
        return False
    _stop.clear()
    _thread = threading.Thread(target=_loop, name="nss-email-outbox", daemon=True)
    _thread.start()
    return True


def stop_worker() -> None:
    _stop.set()
