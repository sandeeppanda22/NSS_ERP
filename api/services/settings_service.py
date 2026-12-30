"""
NSS ERP — runtime settings (owner decisions 2026-12-28: the Settings page).

ONE place that knows every setting the NSS ERP Administrator can enter on /settings instead of
in api/.env, which of them are secret, and how the app reads them.

  value(key)      the value the app uses: the one saved on the Settings page, else the environment
                  (api/config.py `settings.<KEY>`), so an install that keeps using api/.env / Render's
                  environment works exactly as before. Typed like the config attribute (list / int / str).
  env_string(name) the same for names that are not on api/config.py (the per-account payment keys
                  UPI_<REF>_KEY_ID / _KEY_SECRET / _WEBHOOK_SECRET read by api/services/upi_gateway.py).

Storage: nss.runtime_setting (ddl/18_settings). A SECRET is stored only encrypted - AES-256-GCM with
SETTINGS_ENCRYPTION_KEY (environment only; any string, stretched with SHA-256 to 32 bytes), the
setting key as associated data, blob "v1:<nonce>:<ciphertext>" - and is never sent back to the page.

Reads are cached per process for CACHE_SECONDS; a save clears this process's cache, and the other
server process (Render runs two) picks the change up within CACHE_SECONDS. A database that cannot be
reached, or a secret that cannot be decrypted (key missing or changed), never breaks the app: that
value simply falls back to the environment, and the page says "can't be read - enter it again".

Notification choices (nss.notification_preference) are here too: NOTIFICATION_CATEGORIES is the ONE
list of message kinds, and which of them a member may switch off.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import logging
import os
import threading
import time
from contextlib import contextmanager
from dataclasses import dataclass

from fastapi import HTTPException, status

from api.config import settings

log = logging.getLogger("nss.settings")

CACHE_SECONDS = 15
BLOB_VERSION = "v1"
NONCE_BYTES = 12


# ══════════════════════════════════════════════════════════════════════
# The settings the page offers (the ONE list)
# ══════════════════════════════════════════════════════════════════════

@dataclass(frozen=True)
class SettingDef:
    key: str
    group: str
    label: str
    help: str = ""
    secret: bool = False
    kind: str = "text"          # text | int | email | url | providers | date (dd-mm-yyyy)


GROUPS = (
    ("EMAIL", "Email sending"),
    ("SIGN_IN", "Google sign-in and links"),
    ("ACCOUNT", "Account rules"),
    ("PAYMENTS", "Online payments"),
)

SETTINGS = (
    SettingDef("MAIL_PROVIDERS", "EMAIL", "Send email with",
               "Tried in this order until one sends: SMTP (e.g. Gmail) and/or BREVO. On Render, put BREVO first.",
               kind="providers"),
    SettingDef("MAIL_FROM_ADDRESS", "EMAIL", "From address",
               "Who the email comes from. For Gmail, the Gmail address itself; for Brevo, a sender verified in Brevo.",
               kind="email"),
    SettingDef("MAIL_FROM_NAME", "EMAIL", "From name", "The name members see, e.g. Nilachala Saraswata Sangha."),
    SettingDef("SMTP_HOST", "EMAIL", "SMTP server", "For Gmail: smtp.gmail.com"),
    SettingDef("SMTP_PORT", "EMAIL", "SMTP port", "587 (STARTTLS) or 465 (SSL).", kind="int"),
    SettingDef("SMTP_USERNAME", "EMAIL", "SMTP username", "For Gmail: the Gmail address."),
    SettingDef("SMTP_PASSWORD", "EMAIL", "SMTP password",
               "For Gmail: a 16-letter App password (myaccount.google.com > Security > App passwords), never the "
               "account's own password.", secret=True),
    SettingDef("BREVO_API_KEY", "EMAIL", "Brevo API key", "Brevo > SMTP & API > API keys.", secret=True),
    SettingDef("EMAIL_DAILY_LIMIT", "EMAIL", "Emails sent per day",
               "Notices, receipts and profile-change emails wait in a queue and go out up to this many a day; what is left "
               "goes the next day. A Gmail account sends about 500 a day, so keep it below that.", kind="int"),
    SettingDef("GOOGLE_CLIENT_ID", "SIGN_IN", "Google sign-in Client ID",
               "From Google Cloud Console > Credentials. Empty = the Google buttons are hidden."),
    SettingDef("PUBLIC_BASE_URL", "SIGN_IN", "Public address of the app",
               "e.g. https://nss-erp.onrender.com - used for the sign-in link in emails.", kind="url"),
    SettingDef("TEMP_PASSWORD_VALID_DAYS", "ACCOUNT", "Temporary password works for (days)",
               "How long an emailed temporary password works if the member does not sign in.", kind="int"),
    SettingDef("POLICY_VERSION", "ACCOUNT", "Terms and Privacy Policy version (dd-mm-yyyy)",
               "The 'Last updated' date of the Terms of Service and Privacy Policy pages. Change it after the pages change: "
               "everyone is then asked to accept them again at their next sign-in.", kind="date"),
    SettingDef("MINOR_AGE_YEARS", "ACCOUNT", "Age of a minor (years)",
               "Someone younger than this who claims membership must name a parent or guardian, who consents from their "
               "own dashboard before the claim can be approved.", kind="int"),
)
_BY_KEY = {s.key: s for s in SETTINGS}

# Online payments: one credential set per receiving account's gateway_credential_ref (upi_gateway.py).
PAYMENT_PARTS = (
    ("KEY_ID", "Key ID", False),
    ("KEY_SECRET", "Key secret", True),
    ("WEBHOOK_SECRET", "Webhook secret", True),
)
MAIL_PROVIDER_CHOICES = ("SMTP", "BREVO")


def payment_key(ref: str, part: str) -> str:
    return f"UPI_{ref}_{part}"


def definition(key: str, payment_refs: set[str] | None = None) -> SettingDef | None:
    """The SettingDef for a key, including the per-account payment keys of the given refs."""
    if key in _BY_KEY:
        return _BY_KEY[key]
    for ref in payment_refs or ():
        for part, label, secret in PAYMENT_PARTS:
            if key == payment_key(ref, part):
                return SettingDef(key, "PAYMENTS", f"{ref}: {label}",
                                  "Razorpay > Account & Settings > API keys / Webhooks.", secret=secret)
    return None


# ══════════════════════════════════════════════════════════════════════
# Encryption
# ══════════════════════════════════════════════════════════════════════

class SettingsKeyError(Exception):
    """SETTINGS_ENCRYPTION_KEY is missing, or the cryptography package is not installed."""


def _key() -> bytes:
    raw = os.environ.get("SETTINGS_ENCRYPTION_KEY", "") or getattr(settings, "SETTINGS_ENCRYPTION_KEY", "")
    if not raw:
        raise SettingsKeyError("SETTINGS_ENCRYPTION_KEY is not set.")
    return hashlib.sha256(raw.encode("utf-8")).digest()


def _aesgcm():
    try:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    except ImportError as exc:
        raise SettingsKeyError("The 'cryptography' package is not installed.") from exc
    return AESGCM(_key())


def encryption_ready() -> bool:
    try:
        _aesgcm()
        return True
    except SettingsKeyError:
        return False


def encrypt(key: str, plain: str) -> str:
    nonce = os.urandom(NONCE_BYTES)
    ct = _aesgcm().encrypt(nonce, plain.encode("utf-8"), key.encode("ascii"))
    return ":".join((BLOB_VERSION, base64.b64encode(nonce).decode("ascii"), base64.b64encode(ct).decode("ascii")))


def decrypt(key: str, blob: str) -> str:
    """Raises ValueError for anything that cannot be read (wrong key, tampering, wrong setting, bad format)."""
    try:
        version, b64_nonce, b64_ct = blob.split(":")
        if version != BLOB_VERSION:
            raise ValueError("version")
        nonce = base64.b64decode(b64_nonce, validate=True)
        ct = base64.b64decode(b64_ct, validate=True)
        return _aesgcm().decrypt(nonce, ct, key.encode("ascii")).decode("utf-8")
    except SettingsKeyError as exc:
        raise ValueError("no key") from exc
    except (ValueError, binascii.Error, UnicodeDecodeError, TypeError) as exc:
        raise ValueError("unreadable") from exc
    except Exception as exc:           # cryptography's InvalidTag
        raise ValueError("unreadable") from exc


# ══════════════════════════════════════════════════════════════════════
# Reading (cached) - what the app uses
# ══════════════════════════════════════════════════════════════════════

_cache_lock = threading.Lock()
_cache: dict = {"at": 0.0, "values": {}, "unreadable": set()}


@contextmanager
def _read_connection():
    """A read connection through the app's own pool helper (never pool.getconn() directly)."""
    from api.database import get_connection

    gen = get_connection()
    conn = next(gen)
    try:
        yield conn
    finally:
        gen.close()


def _load_rows(cur) -> tuple[dict, set]:
    cur.execute(
        "SELECT setting_key, is_secret, value_text, value_encrypted FROM nss.runtime_setting WHERE is_active = TRUE"
    )
    values, unreadable = {}, set()
    for key, is_secret, text, blob in cur.fetchall():
        if not is_secret:
            values[key] = text
            continue
        try:
            values[key] = decrypt(key, blob)
        except ValueError:
            unreadable.add(key)
    return values, unreadable


def clear_cache() -> None:
    with _cache_lock:
        _cache["at"] = 0.0


def _store_in_use() -> bool:
    """Read saved settings from the database? Not inside a pytest run (unless a test asks for it with
    READ_SAVED_IN_TESTS): the test suites must never pick up the values an administrator saved on the
    real Settings page."""
    import sys
    return READ_SAVED_IN_TESTS or "pytest" not in sys.modules


READ_SAVED_IN_TESTS = False


def _saved(cur=None) -> dict:
    if cur is not None:                  # a caller's own cursor (tests, the Settings page): no cache
        try:
            return _load_rows(cur)[0]
        except Exception:
            return {}
    if not _store_in_use():
        return {}
    now = time.monotonic()
    with _cache_lock:
        if now - _cache["at"] < CACHE_SECONDS:
            return _cache["values"]
    try:
        with _read_connection() as conn, conn.cursor() as cur2:
            values, unreadable = _load_rows(cur2)
    except Exception as exc:            # no database, table not built yet, pool busy: use the environment
        log.debug("Runtime settings unavailable (%s); using the environment.", type(exc).__name__)
        values, unreadable = {}, set()
    with _cache_lock:
        _cache.update(at=now, values=values, unreadable=unreadable)
    return values


def _typed(key: str, text: str):
    """The saved text, typed like api/config.py's attribute of the same name."""
    current = getattr(settings, key, None)
    if isinstance(current, list):
        return [p.strip().upper() for p in text.split(",") if p.strip()]
    if isinstance(current, bool):
        return text.strip().lower() in ("1", "true", "yes", "on")
    if isinstance(current, int):
        return int(text)
    if key == "SMTP_PASSWORD":
        return text.replace(" ", "")     # Google shows App passwords in groups of 4
    return text.strip()


def value(key: str, cur=None):
    """The value the app uses for a setting: saved on the Settings page, else the environment."""
    saved = _saved(cur)
    if key in saved and saved[key] not in (None, ""):
        try:
            return _typed(key, saved[key])
        except (TypeError, ValueError):
            log.warning("Saved setting %s is not usable; using the environment.", key)
    return getattr(settings, key)


def env_string(name: str, cur=None) -> str:
    """A plain string setting that is not on api/config.py (e.g. UPI_<REF>_KEY_SECRET)."""
    saved = _saved(cur)
    if saved.get(name):
        return saved[name]
    return os.environ.get(name, "")


# ══════════════════════════════════════════════════════════════════════
# The page: list / save / clear (NSS ERP Administrator only - the router checks)
# ══════════════════════════════════════════════════════════════════════

def payment_refs(cur) -> list[str]:
    cur.execute(
        """
        SELECT DISTINCT gateway_credential_ref FROM nss.financial_account
        WHERE gateway_credential_ref IS NOT NULL AND is_active = TRUE ORDER BY 1
        """
    )
    return [r[0] for r in cur.fetchall()]


def _env_has(key: str) -> bool:
    if hasattr(settings, key):
        v = getattr(settings, key)
        if isinstance(v, int) and not isinstance(v, bool):
            return True                  # a number always has its default
        return bool(v)
    return bool(os.environ.get(key, ""))


def _env_display(key: str, d: SettingDef):
    if d.secret:
        return None
    if hasattr(settings, key):
        v = getattr(settings, key)
        return ", ".join(v) if isinstance(v, list) else ("" if v is None else str(v))
    return os.environ.get(key, "")


def list_for_page(cur) -> dict:
    """Every setting with where its value comes from. Secrets: only whether one is set."""
    values, unreadable = _load_rows(cur)
    refs = payment_refs(cur)
    defs = list(SETTINGS) + [definition(payment_key(r, p), set(refs)) for r in refs for p, _l, _s in PAYMENT_PARTS]
    items = []
    for d in defs:
        saved = d.key in values or d.key in unreadable
        source = "PAGE" if d.key in values else ("ENV" if _env_has(d.key) else "NONE")
        items.append({
            "key": d.key, "group": d.group, "label": d.label, "help": d.help,
            "secret": d.secret, "kind": d.kind,
            "source": source,
            "saved_on_page": saved,
            "unreadable": d.key in unreadable,      # saved, but cannot be decrypted (key missing / changed)
            "is_set": source != "NONE",
            "value": None if d.secret else (values.get(d.key) if d.key in values else _env_display(d.key, d)),
        })
    return {
        "groups": [{"code": c, "label": l} for c, l in GROUPS],
        "settings": items,
        "payment_refs": refs,
        "encryption_ready": encryption_ready(),
    }


def _clean(d: SettingDef, raw) -> str:
    text = "" if raw is None else str(raw).strip()
    if not text:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Enter a value, or use Clear.")
    if len(text) > 2000:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail="That value is too long.")
    if d.kind == "int":
        if not text.isdigit() or not (1 <= int(text) <= 65535):
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=f"{d.label}: enter a whole number.")
    elif d.kind == "email":
        from api.helpers import EMAIL_PATTERN
        if not EMAIL_PATTERN.match(text):
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=f"{d.label}: enter a valid email address.")
    elif d.kind == "url":
        if not (text.startswith("https://") or text.startswith("http://")):
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT,
                                detail=f"{d.label}: start with https:// (or http:// on this computer).")
        text = text.rstrip("/")
    elif d.kind == "date":
        from datetime import datetime
        try:
            datetime.strptime(text, "%d-%m-%Y")
        except ValueError:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT,
                                detail=f"{d.label}: enter a date as dd-mm-yyyy, e.g. 29-12-2026.") from None
        if len(text) != 10:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT,
                                detail=f"{d.label}: enter a date as dd-mm-yyyy, e.g. 29-12-2026.")
    elif d.kind == "providers":
        parts = [p.strip().upper() for p in text.split(",") if p.strip()]
        bad = [p for p in parts if p not in MAIL_PROVIDER_CHOICES]
        if not parts or bad or len(set(parts)) != len(parts):
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT,
                                detail="Send email with: choose SMTP and/or BREVO, each once.")
        text = ",".join(parts)
    return text


def save(cur, key: str, raw, *, actor_sangha_sevi_pk=None) -> None:
    """Save (or change) one setting. The old row is soft-deleted, so who changed it and when is kept."""
    d = definition(key, set(payment_refs(cur)))
    if d is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="There is no such setting.")
    text = _clean(d, raw)
    if d.secret and not encryption_ready():
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Secrets cannot be saved until SETTINGS_ENCRYPTION_KEY is set on the server.",
        )
    actor = str(actor_sangha_sevi_pk) if actor_sangha_sevi_pk else None
    _retire(cur, key, actor)
    cur.execute(
        """
        INSERT INTO nss.runtime_setting (setting_key, is_secret, value_text, value_encrypted, created_by_sangha_sevi_pk)
        VALUES (%s, %s, %s, %s, %s)
        """,
        (key, d.secret, None if d.secret else text, encrypt(key, text) if d.secret else None, actor),
    )
    clear_cache()


def clear(cur, key: str, *, actor_sangha_sevi_pk=None) -> bool:
    """Remove the page's value (the environment's applies again). False when nothing was saved."""
    if definition(key, set(payment_refs(cur))) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="There is no such setting.")
    done = _retire(cur, key, str(actor_sangha_sevi_pk) if actor_sangha_sevi_pk else None)
    clear_cache()
    return done


def _retire(cur, key: str, actor) -> bool:
    cur.execute(
        """
        UPDATE nss.runtime_setting
        SET is_active = FALSE, deleted_at = NOW(), deleted_by_sangha_sevi_pk = %s,
            updated_at = NOW(), updated_by_sangha_sevi_pk = %s
        WHERE setting_key = %s AND is_active = TRUE
        RETURNING runtime_setting_pk
        """,
        (actor, actor, key),
    )
    return cur.fetchone() is not None


# ══════════════════════════════════════════════════════════════════════
# Notification choices
# ══════════════════════════════════════════════════════════════════════

# The ONE list of message kinds. can_turn_off False = always sent (owner 2026-12-28: security emails,
# messages about the member themselves and receipts are never switched off).
NOTIFICATION_CATEGORIES = (
    {"code": "NOTICES", "label": "Notices", "help": "Notices posted to your Sakha or above.", "can_turn_off": True},
    {"code": "PERSONAL", "label": "Messages about you",
     "help": "Changes to your profile, letters to you, approvals and decisions.", "can_turn_off": False},
    {"code": "RECEIPTS", "label": "Payment receipts", "help": "A receipt for every payment you make.",
     "can_turn_off": False},
    {"code": "SECURITY", "label": "Password and sign-in", "help": "Password changes, temporary passwords, reset codes.",
     "can_turn_off": False},
)
CHANNELS = (
    {"code": "EMAIL", "label": "Email"},
    {"code": "PHONE", "label": "Phone"},       # the member's mobile: by text message or WhatsApp (PHONE_CHANNELS)
)
# How PHONE messages reach the mobile (owner 2026-12-29): text message for everyone by default; a member may
# switch WhatsApp on instead, and then gets no text messages. ONE switch per member, for all their messages.
PHONE_CHANNELS = (
    {"code": "SMS", "label": "Text message"},
    {"code": "WHATSAPP", "label": "WhatsApp"},
)
DEFAULT_PHONE_CHANNEL = "SMS"
_CATEGORY = {c["code"]: c for c in NOTIFICATION_CATEGORIES}
_PHONE_LABEL = {c["code"]: c["label"] for c in PHONE_CHANNELS}


def delivery_available(code: str) -> bool:
    """Can the server send on this delivery route (EMAIL, SMS, WHATSAPP)? Text messages and WhatsApp are not
    built yet (owner: "when it will be integrated"), so only email can be on."""
    if code == "EMAIL":
        from api.services import mailer
        return mailer.mail_enabled()
    return False


def phone_channel(cur, person_pk) -> str:
    """SMS or WHATSAPP - how this person's PHONE messages go (no stored row = SMS)."""
    cur.execute(
        "SELECT phone_channel FROM nss.notification_phone_channel WHERE person_pk = %s AND is_active = TRUE",
        (str(person_pk),),
    )
    row = cur.fetchone()
    return row[0] if row else DEFAULT_PHONE_CHANNEL


def _has_mobile(cur, person_pk) -> bool:
    cur.execute("SELECT mobile_number IS NOT NULL FROM nss.person WHERE person_pk = %s", (str(person_pk),))
    row = cur.fetchone()
    return bool(row and row[0])


def channel_available(channel: str, phone: str = DEFAULT_PHONE_CHANNEL) -> bool:
    """Is this channel set up on the server? PHONE follows the person's switch (text message or WhatsApp)."""
    return delivery_available(phone if channel == "PHONE" else channel)


def preferences(cur, person_pk) -> dict:
    """The person's choices for every category and channel (no stored row = on), and their phone switch."""
    cur.execute(
        """
        SELECT category, channel, is_enabled FROM nss.notification_preference
        WHERE person_pk = %s AND is_active = TRUE
        """,
        (str(person_pk),),
    )
    chosen = {(c, ch): en for c, ch, en in cur.fetchall()}
    phone = phone_channel(cur, person_pk)
    rows = []
    for cat in NOTIFICATION_CATEGORIES:
        for ch in CHANNELS:
            on = True if not cat["can_turn_off"] else chosen.get((cat["code"], ch["code"]), True)
            rows.append({
                "category": cat["code"], "channel": ch["code"], "enabled": on,
                "can_change": cat["can_turn_off"] and channel_available(ch["code"], phone),
            })
    channels = []
    for ch in CHANNELS:
        label = _PHONE_LABEL[phone] if ch["code"] == "PHONE" else ch["label"]
        channels.append(dict(ch, label=label, available=channel_available(ch["code"], phone)))
    return {
        "categories": list(NOTIFICATION_CATEGORIES),
        "channels": channels,
        "preferences": rows,
        # The switch: text message (default) or WhatsApp. It can be set before either is set up.
        "phone": {
            "channel": phone,
            "use_whatsapp": phone == "WHATSAPP",
            "has_mobile": _has_mobile(cur, person_pk),
            "options": [dict(c, available=delivery_available(c["code"])) for c in PHONE_CHANNELS],
        },
    }


def set_preference(cur, person_pk, category: str, channel: str, enabled: bool, *, actor_sangha_sevi_pk=None) -> None:
    cat = _CATEGORY.get(category)
    if cat is None or channel not in {c["code"] for c in CHANNELS}:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail="There is no such message kind or channel.")
    if not cat["can_turn_off"]:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT,
                            detail=f"{cat['label']} are always sent and cannot be switched off.")
    if not channel_available(channel, phone_channel(cur, person_pk)):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail="That channel is not available yet.")
    actor = str(actor_sangha_sevi_pk) if actor_sangha_sevi_pk else None
    cur.execute(
        """
        UPDATE nss.notification_preference
        SET is_active = FALSE, deleted_at = NOW(), deleted_by_sangha_sevi_pk = %s,
            updated_at = NOW(), updated_by_sangha_sevi_pk = %s
        WHERE person_pk = %s AND category = %s AND channel = %s AND is_active = TRUE
        """,
        (actor, actor, str(person_pk), category, channel),
    )
    cur.execute(
        """
        INSERT INTO nss.notification_preference (person_pk, category, channel, is_enabled, created_by_sangha_sevi_pk)
        VALUES (%s, %s, %s, %s, %s)
        """,
        (str(person_pk), category, channel, bool(enabled), actor),
    )


def set_phone_channel(cur, person_pk, use_whatsapp: bool, *, actor_sangha_sevi_pk=None) -> None:
    """The one switch: WhatsApp on (no text messages) or off (text messages, the default). The old choice is
    soft-deleted, never overwritten; setting what is already chosen changes nothing."""
    wanted = "WHATSAPP" if use_whatsapp else "SMS"
    if phone_channel(cur, person_pk) == wanted:
        return
    actor = str(actor_sangha_sevi_pk) if actor_sangha_sevi_pk else None
    cur.execute(
        """
        UPDATE nss.notification_phone_channel
        SET is_active = FALSE, deleted_at = NOW(), deleted_by_sangha_sevi_pk = %s,
            updated_at = NOW(), updated_by_sangha_sevi_pk = %s
        WHERE person_pk = %s AND is_active = TRUE
        """,
        (actor, actor, str(person_pk)),
    )
    cur.execute(
        """
        INSERT INTO nss.notification_phone_channel (person_pk, phone_channel, created_by_sangha_sevi_pk)
        VALUES (%s, %s, %s)
        """,
        (str(person_pk), wanted, actor),
    )


def wants(cur, person_pk, category: str, route: str) -> bool:
    """Should this person get this kind of message by this route (EMAIL, SMS or WHATSAPP)? For the notification
    service. A text message and a WhatsApp message are never both sent: only the route the switch names counts."""
    if route in _PHONE_LABEL:
        if phone_channel(cur, person_pk) != route:
            return False
        channel = "PHONE"
    else:
        channel = route
    cat = _CATEGORY.get(category)
    if cat is None or not cat["can_turn_off"]:
        return True
    cur.execute(
        """
        SELECT is_enabled FROM nss.notification_preference
        WHERE person_pk = %s AND category = %s AND channel = %s AND is_active = TRUE
        """,
        (str(person_pk), category, channel),
    )
    row = cur.fetchone()
    return True if row is None else bool(row[0])
