"""
NSS ERP — Application configuration.

Reads database connection parameters from environment variables.
Uses python-dotenv for local development (.env file at api/ level).

No sensitive defaults — all DB parameters are required.
JWT secret has no default — must be set explicitly.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

# Load .env from the api/ directory if present
_env_path = Path(__file__).resolve().parent / ".env"
load_dotenv(_env_path, encoding="utf-8-sig")


# A database on this machine means a development / demo install; Render / Neon (production) are remote.
LOCAL_DB_HOSTS = ("localhost", "127.0.0.1", "::1")


def default_upi_providers(db_host: str) -> str:
    """UPI_GATEWAY_ENABLED_PROVIDERS when the variable is not set: both adapters on a local install (MOCK needs no keys, and RAZORPAY only
    works once its credential set is in the environment, so enabling it moves nothing by itself); OFF for any remote database."""
    return "MOCK,RAZORPAY" if (db_host or "").strip().lower() in LOCAL_DB_HOSTS else ""


class Settings:
    """Application settings sourced from environment variables."""

    # ── Database (read-only pool) ────────────────────────────────────────
    DB_NAME: str = os.environ.get("DB_NAME", "")
    DB_USER: str = os.environ.get("DB_USER", "")
    DB_PASSWORD: str = os.environ.get("DB_PASSWORD", "")
    DB_HOST: str = os.environ.get("DB_HOST", "localhost")
    DB_PORT: str = os.environ.get("DB_PORT", "5432")

    # ── Database (write pool — Tier 5) ───────────────────────────────────
    DB_WRITE_USER: str = os.environ.get("DB_WRITE_USER", "")
    DB_WRITE_PASSWORD: str = os.environ.get("DB_WRITE_PASSWORD", "")

    # ── API ──────────────────────────────────────────────────────────────
    API_PORT: int = int(os.environ.get("API_PORT", "8001"))
    DISABLE_DOCS: bool = os.environ.get("DISABLE_DOCS", "").lower() in ("1", "true", "yes")

    # ── Security ─────────────────────────────────────────────────────────
    CORS_ORIGINS: list[str] = [
        o.strip()
        for o in os.environ.get("CORS_ORIGINS", "").split(",")
        if o.strip()
    ]
    # Global per-IP rate limit applied to EVERY endpoint (api/main.py's
    # Limiter default_limits). Raised 60->300/minute 2026-10-27: a single
    # authenticated dashboard load legitimately fans out to 20-30 calls
    # (org children-stats + subtree stats + governance's per-body election
    # lookups + correspondence + attendance), so 60/min 429'd real users
    # after a refresh or two. Login brute-force is NOT weakened by this:
    # it is throttled at the ACCOUNT level (MAX_FAILED_ATTEMPTS ->
    # lockout in auth.py), not by this IP limit; the forgot-password OTP
    # has its own app-level 3/hour throttle (RESET_OTP_RATE_LIMIT_MINUTES).
    # 300/min is the IP-velocity backstop. Override per environment via
    # the RATE_LIMIT env var.
    RATE_LIMIT: str = os.environ.get("RATE_LIMIT", "300/minute")
    # Per-USER limit for the live attendance register poll
    # (GET /attendance/pujas/{pk}/live, api/rate_limit.py user_or_ip_key). A
    # route-specific limit REPLACES the global per-IP one for that route, so
    # members sharing a Sakha's WiFi no longer split one 300/min IP budget
    # (2 s polling = 30/min per open register). 120/min allows ~4 open tabs.
    LIVE_ATTENDANCE_RATE_LIMIT: str = os.environ.get("LIVE_ATTENDANCE_RATE_LIMIT", "120/minute")
    # Per-USER limit for the live-refresh change feed (GET /live/changes,
    # api/routers/live.py). One poll per open page every 5 s while active =
    # 12/min; 60/min leaves room for a few open pages and back-off retries.
    LIVE_CHANGES_RATE_LIMIT: str = os.environ.get("LIVE_CHANGES_RATE_LIMIT", "60/minute")
    # Per-IP limit for the three public registration checks that answer "is this person known?"
    # (owner 2026-12-29): POST /register/check-duplicate (is this mobile / email already registered),
    # /register/lookup-existing (the name for a Person ID + date of birth) and /register/claim (the
    # same pair). It REPLACES the global 300/minute for those routes, so nobody can try thousands of
    # numbers or birth dates. 20 a minute still lets a Sakha register a queue of members from one
    # WiFi; the hourly cap stops a slow, steady sweep. POST /register itself keeps the global limit.
    REGISTRATION_CHECK_RATE_LIMIT: str = os.environ.get("REGISTRATION_CHECK_RATE_LIMIT", "20/minute;200/hour")

    # ── Aadhaar capture (GDR-011, Proposed) ──────────────────────────────
    # AADHAAR_ENCRYPTION_KEYS — comma-separated "key_id:base64(32 bytes)"
    #   pairs; the FIRST is the active (encrypting) key, the rest stay
    #   decrypt-only so a key can be rotated without re-encrypting at once.
    # AADHAAR_HASH_PEPPER     — secret for the HMAC-SHA256 lookup hash;
    #   deliberately SEPARATE from the encryption keys and never rotated
    #   casually (changing it orphans every stored aadhaar_hash).
    # AADHAAR_REVEAL_RATE_LIMIT — per-USER limit on the full-number reveal.
    # None of these is needed to start the app: capturing a full number
    # without them is a 503 (api/services/aadhaar_service.py), never a
    # silent fall-back to last-4 only.
    AADHAAR_ENCRYPTION_KEYS: str = os.environ.get("AADHAAR_ENCRYPTION_KEYS", "")
    AADHAAR_HASH_PEPPER: str = os.environ.get("AADHAAR_HASH_PEPPER", "")
    AADHAAR_REVEAL_RATE_LIMIT: str = os.environ.get("AADHAAR_REVEAL_RATE_LIMIT", "10/minute")

    # ── Google sign-in (feature/sso-signin, owner 2026-12-26, option A) ──
    # GOOGLE_CLIENT_ID — the OAuth "Web application" Client ID from Google Cloud
    #   Console (public, not a secret). EMPTY (the default) = the Google button
    #   is hidden and the Google endpoints answer 404, so an install without it
    #   behaves exactly as before. The ID token's audience must equal this value.
    # GOOGLE_LOGIN_RATE_LIMIT — per-IP limit on the unauthenticated Google sign-in.
    GOOGLE_CLIENT_ID: str = os.environ.get("GOOGLE_CLIENT_ID", "").strip()
    GOOGLE_LOGIN_RATE_LIMIT: str = os.environ.get("GOOGLE_LOGIN_RATE_LIMIT", "20/minute")

    # ── Sending email (owner 2026-12-27: the Forgot Password code by email) ──
    # MAIL_PROVIDERS — comma-separated, tried IN ORDER until one sends: SMTP (e.g. a
    #   Gmail account with an App password) and/or BREVO (web API - works where a host
    #   blocks mail ports). EMPTY (the default) = no email is sent: Forgot Password works
    #   as before (the code is shown on screen only with DEBUG_MODE, for development).
    # MAIL_FROM_ADDRESS / MAIL_FROM_NAME — who the mail is from (for Gmail SMTP, the
    #   Gmail address itself; for Brevo, a sender verified in Brevo).
    # SMTP_HOST / SMTP_PORT (587 = STARTTLS, 465 = SSL) / SMTP_USERNAME / SMTP_PASSWORD —
    #   for Gmail: smtp.gmail.com, 587, the Gmail address and a 16-character App password
    #   (never the account's own password). BREVO_API_KEY — Brevo's API key.
    # Secrets live only in api/.env / Render, never in the code or the database.
    MAIL_PROVIDERS: list[str] = [
        p.strip().upper()
        for p in os.environ.get("MAIL_PROVIDERS", "").split(",")
        if p.strip()
    ]
    MAIL_FROM_ADDRESS: str = os.environ.get("MAIL_FROM_ADDRESS", "").strip()
    MAIL_FROM_NAME: str = os.environ.get("MAIL_FROM_NAME", "Nilachala Saraswata Sangha").strip()
    MAIL_TIMEOUT_SECONDS: int = int(os.environ.get("MAIL_TIMEOUT_SECONDS", "15"))
    SMTP_HOST: str = os.environ.get("SMTP_HOST", "smtp.gmail.com").strip()
    SMTP_PORT: int = int(os.environ.get("SMTP_PORT", "587"))
    SMTP_USERNAME: str = os.environ.get("SMTP_USERNAME", "").strip()
    SMTP_PASSWORD: str = os.environ.get("SMTP_PASSWORD", "").replace(" ", "")   # Google shows App passwords in groups of 4
    BREVO_API_KEY: str = os.environ.get("BREVO_API_KEY", "").strip()

    # ── Temporary passwords an administrator emails (owner 2026-12-28) ──
    # TEMP_PASSWORD_VALID_DAYS - how long an emailed temporary password works if the member
    #   does not sign in and set their own (default 7).
    # PUBLIC_BASE_URL - the app's public address (e.g. https://nss-erp.onrender.com), used for
    #   the login link in that email; empty = the address the administrator is using.
    TEMP_PASSWORD_VALID_DAYS: int = int(os.environ.get("TEMP_PASSWORD_VALID_DAYS", "7"))

    # ── Terms of Service + Privacy Policy acceptance (owner 2026-12-29) ──
    # POLICY_VERSION - the "Last updated" date (dd-mm-yyyy) of /terms and /privacy. Every person
    #   accepts it once (nss.policy_acceptance; api/services/policy_service.py); changing it asks
    #   everyone again at their next sign-in. Also editable on the Settings tab.
    POLICY_VERSION: str = os.environ.get("POLICY_VERSION", "29-12-2026").strip()

    # ── Emails to members: the outbox (owner 2026-12-29) ─────────────────
    # Notices, payment receipts and profile changes are QUEUED (nss.email_outbox) and sent in the
    # background by api/services/email_outbox.py, so a request never waits for a mail server and a
    # big notice cannot pass the mail account's daily allowance.
    # EMAIL_DAILY_LIMIT - emails sent per day (IST); what is left goes the next day. A Gmail account
    #   sends about 500 a day, so the default keeps well under it. Also editable on the Settings tab.
    # EMAIL_MAX_ATTEMPTS - tries before an email is given up (FAILED).
    # EMAIL_WORKER_ENABLED - false switches the background sender off (the tests do).
    # EMAIL_WORKER_INTERVAL_SECONDS / EMAIL_BATCH_SIZE - how often it looks, and how many it sends per look.
    EMAIL_DAILY_LIMIT: int = int(os.environ.get("EMAIL_DAILY_LIMIT", "400"))
    EMAIL_MAX_ATTEMPTS: int = int(os.environ.get("EMAIL_MAX_ATTEMPTS", "5"))
    EMAIL_WORKER_ENABLED: bool = os.environ.get("EMAIL_WORKER_ENABLED", "true").strip().lower() in ("1", "true", "yes", "on")
    EMAIL_WORKER_INTERVAL_SECONDS: int = int(os.environ.get("EMAIL_WORKER_INTERVAL_SECONDS", "30"))
    EMAIL_BATCH_SIZE: int = int(os.environ.get("EMAIL_BATCH_SIZE", "20"))

    # ── Minors (owner 2026-12-29) ────────────────────────────────────────
    # MINOR_AGE_YEARS - younger than this, a registrant who claims membership names a parent or guardian,
    #   who must consent from their own dashboard before an administrator can approve the claim.
    MINOR_AGE_YEARS: int = int(os.environ.get("MINOR_AGE_YEARS", "18"))
    PUBLIC_BASE_URL: str = os.environ.get("PUBLIC_BASE_URL", "").strip().rstrip("/")

    # ── Settings page (owner 2026-12-28) ──────────────────────────────
    # SETTINGS_ENCRYPTION_KEY - the one secret that stays in the environment: it encrypts the secrets
    #   the NSS ERP Administrator saves on /settings (SMTP password, Brevo / Razorpay keys) in
    #   nss.runtime_setting. Any long random string; database/scripts/06_setup_env.sh makes one, and on
    #   Render the blueprint (render.yaml) has Render generate it. Lost or changed = the saved secrets
    #   cannot be read and must be entered again; the app falls back to the environment meanwhile.
    # Every other setting on the page reads through api/services/settings_service.py: the page's value
    # if one was saved, else the environment variable below of the same name.
    SETTINGS_ENCRYPTION_KEY: str = os.environ.get("SETTINGS_ENCRYPTION_KEY", "")

    # ── UPI collection through a payment gateway (Finance, Tier 12) ──────
    # UPI_GATEWAY_ENABLED_PROVIDERS — comma-separated adapters this server may
    #   use: MOCK (development / demo / tests: signs and "pays" its own
    #   webhooks, no money moves) and/or RAZORPAY. EMPTY (the default) = UPI
    #   collection is OFF: creating a payment request is a 503 and the webhook
    #   endpoint answers 404, so a fresh deployment never exposes a payment
    #   surface by accident. Never enable MOCK on a production database.
    # The gateway SECRETS are not settings and are never in the database: each
    #   financial_account names a credential set (gateway_credential_ref, e.g.
    #   SAKHA_A) and the server reads UPI_<REF>_KEY_ID / UPI_<REF>_KEY_SECRET /
    #   UPI_<REF>_WEBHOOK_SECRET from the environment (api/services/upi_gateway.py).
    # UPI_REQUEST_EXPIRY_MINUTES — how long a payment request stays payable.
    # UPI_PAY_RATE_LIMIT — per-USER limit on creating a payment request
    #   (a member paying their own Pranami).
    # UPI_WEBHOOK_RATE_LIMIT — per-IP limit on the (unauthenticated, signature-
    #   verified) gateway webhook; UPI_WEBHOOK_MAX_BYTES — body size cap.
    # Owner 2026-11-18 ("add it by default"; "also enable razorpay"): when the variable is NOT SET and the database is on this machine (a
    #   development / demo install), the MOCK demo gateway AND the RAZORPAY adapter are on, so the whole pay flow works with no setup and a
    #   Razorpay account only needs its keys (api/.env is rewritten by the setup script, so a hand-added line kept vanishing). A remote
    #   database (Render / Neon = production) never gets this default, and an explicit value - including an empty one, which switches UPI
    #   collection OFF - always wins.
    UPI_GATEWAY_ENABLED_PROVIDERS: str = (
        os.environ["UPI_GATEWAY_ENABLED_PROVIDERS"] if "UPI_GATEWAY_ENABLED_PROVIDERS" in os.environ
        else default_upi_providers(DB_HOST)
    )
    UPI_REQUEST_EXPIRY_MINUTES: int = int(os.environ.get("UPI_REQUEST_EXPIRY_MINUTES", "30"))
    UPI_PAY_RATE_LIMIT: str = os.environ.get("UPI_PAY_RATE_LIMIT", "10/minute")
    UPI_WEBHOOK_RATE_LIMIT: str = os.environ.get("UPI_WEBHOOK_RATE_LIMIT", "300/minute")
    UPI_WEBHOOK_MAX_BYTES: int = int(os.environ.get("UPI_WEBHOOK_MAX_BYTES", "65536"))
    # UPI_MAX_AMOUNT — sanity cap (rupees) on ONE UPI payment request; NPCI limits a single UPI payment to about this.
    UPI_MAX_AMOUNT: str = os.environ.get("UPI_MAX_AMOUNT", "100000")
    # UPI_MIN_AMOUNT — the smallest UPI payment (rupees). Razorpay's payment links start at Rs. 1, so a smaller one would only be refused by
    # the gateway; refusing it here gives the member a clear message first. The same limit applies to the TOTAL of a multi-item payment.
    UPI_MIN_AMOUNT: str = os.environ.get("UPI_MIN_AMOUNT", "1")

    # ── Content-Security-Policy (Tier 5 — advisory A2) ───────────────────
    # CSP_ENABLED      — emit the header at all (default on).
    # CSP_REPORT_ONLY  — emit as Content-Security-Policy-Report-Only, which
    #                    reports violations without blocking. Use this when
    #                    rolling out a tightened policy to a live deployment.
    # CSP_SCRIPT_SRC_EXTRA / CSP_STYLE_SRC_EXTRA — comma-separated extra
    #                    origins, so adding a CDN never needs a code change.
    CSP_ENABLED: bool = os.environ.get("CSP_ENABLED", "true").lower() in ("1", "true", "yes")
    CSP_REPORT_ONLY: bool = os.environ.get("CSP_REPORT_ONLY", "").lower() in ("1", "true", "yes")
    CSP_SCRIPT_SRC_EXTRA: list[str] = [
        o.strip()
        for o in os.environ.get("CSP_SCRIPT_SRC_EXTRA", "").split(",")
        if o.strip()
    ]
    CSP_STYLE_SRC_EXTRA: list[str] = [
        o.strip()
        for o in os.environ.get("CSP_STYLE_SRC_EXTRA", "").split(",")
        if o.strip()
    ]

    # ── Debug / Development ─────────────────────────────────────────────
    DEBUG_MODE: bool = os.environ.get("DEBUG_MODE", "").lower() in ("1", "true", "yes")

    # DEV_LIVE_RELOAD — development-only browser auto-reload. When truthy,
    # api/main.py registers GET /__dev/frontend-version (an mtime fingerprint
    # of frontend/) and injects frontend/assets/js/dev-reload.js into every
    # page served by _serve_page(), so saving a frontend file reloads the open
    # tab. Off by default; must never be set in a deployed environment.
    DEV_LIVE_RELOAD: bool = os.environ.get("DEV_LIVE_RELOAD", "").lower() in ("1", "true", "yes")

    # ── Connection Pools ────────────────────────────────────────────────
    DB_READ_POOL_MIN: int = int(os.environ.get("DB_READ_POOL_MIN", "2"))
    DB_READ_POOL_MAX: int = int(os.environ.get("DB_READ_POOL_MAX", "15"))
    DB_WRITE_POOL_MIN: int = int(os.environ.get("DB_WRITE_POOL_MIN", "1"))
    DB_WRITE_POOL_MAX: int = int(os.environ.get("DB_WRITE_POOL_MAX", "5"))
    # A request that finds every pooled connection checked out waits up to this long
    # (seconds) before getting a 503; a connection idle longer than the second value is
    # tested with SELECT 1 before reuse (Neon drops idle connections). See api/database.py.
    DB_POOL_WAIT_SECONDS: float = float(os.environ.get("DB_POOL_WAIT_SECONDS", "20"))
    DB_POOL_PING_AFTER_SECONDS: float = float(os.environ.get("DB_POOL_PING_AFTER_SECONDS", "30"))

    # ── JWT (Tier 5 — Authentication) ────────────────────────────────────
    JWT_SECRET_KEY: str = os.environ.get("JWT_SECRET_KEY", "")
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_MINUTES: int = int(os.environ.get("JWT_ACCESS_TOKEN_MINUTES", "30"))
    JWT_REFRESH_TOKEN_DAYS: int = int(os.environ.get("JWT_REFRESH_TOKEN_DAYS", "7"))
    JWT_ABSOLUTE_SESSION_DAYS: int = int(os.environ.get("JWT_ABSOLUTE_SESSION_DAYS", "30"))

    # ── Lockout Policy ───────────────────────────────────────────────────
    MAX_FAILED_ATTEMPTS: int = 5
    LOCKOUT_DURATION_SECONDS: int = 30

    # ── Password Policy ──────────────────────────────────────────────────
    PASSWORD_MIN_LENGTH: int = 8
    PASSWORD_MAX_LENGTH: int = 128
    PASSWORD_EXPIRY_DAYS: int = 365
    PASSWORD_EXPIRY_WARNING_DAYS: int = 30

    # ── Password Reset (Forgot Password) ────────────────────────────────
    RESET_OTP_LENGTH: int = 6
    RESET_OTP_EXPIRY_MINUTES: int = 15
    RESET_OTP_MAX_ATTEMPTS: int = 3        # max active OTPs per user
    RESET_OTP_RATE_LIMIT_MINUTES: int = 60 # rate window (max 3 requests per hour)

    def validate(self) -> None:
        """Raise if required settings are missing."""
        missing = []
        if not self.DB_NAME:
            missing.append("DB_NAME")
        if not self.DB_USER:
            missing.append("DB_USER")
        if not self.DB_PASSWORD:
            missing.append("DB_PASSWORD")
        if missing:
            raise RuntimeError(
                f"Required environment variables not set: {', '.join(missing)}. "
                f"Create api/.env or export them before starting the server."
            )

    def validate_auth(self) -> None:
        """Raise if auth-required settings are missing."""
        missing = []
        if not self.JWT_SECRET_KEY:
            missing.append("JWT_SECRET_KEY")
        if not self.DB_WRITE_USER:
            missing.append("DB_WRITE_USER")
        if not self.DB_WRITE_PASSWORD:
            missing.append("DB_WRITE_PASSWORD")
        if missing:
            raise RuntimeError(
                f"Auth-required environment variables not set: {', '.join(missing)}. "
                f"These are required for Tier 5 authentication endpoints."
            )


settings = Settings()
