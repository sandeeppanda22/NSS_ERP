"""
NSS ERP — Google sign-in: verification of a Google ID token (feature/sso-signin).

Google's Sign-In button hands the browser a signed ID token (a JWT). This module
checks it on the server:

  - the signature, against Google's published signing keys (JWKS), with PyJWT
    (already a dependency; RS256 needs the `cryptography` package, which the
    Aadhaar work already requires);
  - the audience (`aud`) is THIS app's GOOGLE_CLIENT_ID, so a token minted for
    some other application is refused;
  - the issuer is Google, and the token has not expired.

Only the Google account id (`sub`) is used to decide who the person is. The
email is returned for display only: emails are not unique per person here, so
an email match never signs anyone in.

Nothing here creates an account. The caller (api/routers/google_auth.py) only
accepts a `sub` that has been linked to an existing, active login.

Tests replace `verify_credential` in the router's namespace; they never call
Google.
"""

from __future__ import annotations

from dataclasses import dataclass

from api.config import settings
from api.services import settings_service

GOOGLE_CERTS_URL = "https://www.googleapis.com/oauth2/v3/certs"
GOOGLE_ISSUERS = ("accounts.google.com", "https://accounts.google.com")

_jwks_client = None


class GoogleTokenError(Exception):
    """The credential is missing, forged, expired, for another app, or Google is unreachable."""


@dataclass(frozen=True)
class GoogleIdentity:
    subject: str          # Google's permanent account id (the "sub" claim)
    email: str | None     # display only
    email_verified: bool


def _signing_keys():
    global _jwks_client
    if _jwks_client is None:
        import jwt  # PyJWT, lazily imported like the Aadhaar crypto

        _jwks_client = jwt.PyJWKClient(GOOGLE_CERTS_URL, cache_keys=True)
    return _jwks_client


def verify_credential(credential: str) -> GoogleIdentity:
    """Check a Google ID token and return who it names. Raises GoogleTokenError."""
    if not settings_service.value("GOOGLE_CLIENT_ID"):
        raise GoogleTokenError("Google sign-in is not configured on this server.")

    import jwt

    try:
        signing_key = _signing_keys().get_signing_key_from_jwt(credential)
        claims = jwt.decode(
            credential,
            signing_key.key,
            algorithms=["RS256"],
            audience=settings_service.value("GOOGLE_CLIENT_ID"),
            options={"require": ["exp", "iat", "aud", "iss", "sub"]},
        )
    except (jwt.PyJWTError, OSError, ValueError) as exc:
        raise GoogleTokenError("Google sign-in could not be verified.") from exc

    if claims.get("iss") not in GOOGLE_ISSUERS:
        raise GoogleTokenError("Google sign-in could not be verified.")

    subject = str(claims.get("sub") or "").strip()
    if not subject:
        raise GoogleTokenError("Google sign-in could not be verified.")

    email = claims.get("email")
    return GoogleIdentity(
        subject=subject,
        email=str(email).strip().lower() if email else None,
        email_verified=bool(claims.get("email_verified")),
    )


# ══════════════════════════════════════════════════════════════════════
# Register with Google (owner 2026-12-26, option (ii)): name, email, date of
# birth and gender to fill in the register form.
#
# The browser asks Google for an ACCESS token with the scopes below (one
# consent popup). The server then:
#   1. asks Google's tokeninfo endpoint about the token and refuses it unless
#      it was issued to THIS app (aud / azp = GOOGLE_CLIENT_ID) and is live;
#   2. reads the People API (names, emailAddresses, birthdays, genders) and
#      checks it describes the same Google account (resourceName people/<sub>).
# The access token is never stored. What comes back is a GoogleProfile plus a
# signed registration ticket (below) the register form sends with POST /register.
# Birthday and gender are optional in Google: many accounts have neither, or a
# birthday without a year - those fields are simply left for the member to type.
# ══════════════════════════════════════════════════════════════════════

REGISTRATION_SCOPES = (
    "openid email profile "
    "https://www.googleapis.com/auth/user.birthday.read "
    "https://www.googleapis.com/auth/user.gender.read "
    "https://www.googleapis.com/auth/user.addresses.read "
    "https://www.googleapis.com/auth/user.phonenumbers.read"
)
# Google lets the member untick single permissions on its consent screen. Which detail
# each optional permission brings, so the page can say "you did not allow ..." instead
# of failing silently.
OPTIONAL_SCOPE_DETAILS = {
    "https://www.googleapis.com/auth/user.birthday.read": "date of birth",
    "https://www.googleapis.com/auth/user.gender.read": "gender",
    "https://www.googleapis.com/auth/user.addresses.read": "address",
    "https://www.googleapis.com/auth/user.phonenumbers.read": "mobile number",
}
_TOKENINFO_URL = "https://oauth2.googleapis.com/tokeninfo"
_PEOPLE_URL = (
    "https://people.googleapis.com/v1/people/me"
    "?personFields=names,emailAddresses,birthdays,genders,addresses,phoneNumbers"
)
_HTTP_TIMEOUT_SECONDS = 10

# Google gender value -> GENDER master_data value_code. Anything else
# ("unspecified", a custom value) is left blank for the member to choose.
GOOGLE_GENDER_TO_CODE = {"male": "MALE", "female": "FEMALE"}

REGISTRATION_TICKET_PURPOSE = "google_registration"
REGISTRATION_TICKET_MINUTES = 30


@dataclass(frozen=True)
class GoogleProfile:
    subject: str
    email: str | None
    email_verified: bool
    first_name: str | None
    last_name: str | None
    date_of_birth: "date | None"
    gender_code: str | None      # MALE / FEMALE / None
    address: dict | None = None  # parse_address() shape, unmatched text from Google
    phone: str | None = None     # E.164, e.g. "+919876543210"
    not_allowed: tuple = ()      # details whose permission the member unticked (OPTIONAL_SCOPE_DETAILS)


def _get_json(url: str, headers: dict | None = None) -> dict:
    """GET a Google endpoint (stdlib only - no new dependency). Raises GoogleTokenError."""
    import json
    import urllib.error
    import urllib.request

    req = urllib.request.Request(url, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=_HTTP_TIMEOUT_SECONDS) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, OSError, ValueError) as exc:
        raise GoogleTokenError("Google sign-in could not be verified.") from exc


def check_access_token(info: dict) -> tuple[str, str | None, bool]:
    """Pure check of a tokeninfo reply: issued to this app, not expired, names a user.

    Returns (subject, email, email_verified). Raises GoogleTokenError.
    """
    client_id = settings_service.value("GOOGLE_CLIENT_ID")
    if not client_id:
        raise GoogleTokenError("Google sign-in is not configured on this server.")
    if info.get("aud") != client_id and info.get("azp") != client_id:
        raise GoogleTokenError("Google sign-in could not be verified.")
    try:
        if int(info.get("expires_in", 0)) <= 0:
            raise GoogleTokenError("Google sign-in could not be verified.")
    except (TypeError, ValueError) as exc:
        raise GoogleTokenError("Google sign-in could not be verified.") from exc
    subject = str(info.get("sub") or "").strip()
    if not subject:
        raise GoogleTokenError("Google sign-in could not be verified.")
    email = info.get("email")
    verified = str(info.get("email_verified", "")).lower() == "true"
    return subject, (str(email).strip().lower() if email else None), verified


def not_allowed_details(info: dict) -> tuple:
    """Pure: the details (OPTIONAL_SCOPE_DETAILS) whose permission is missing from a tokeninfo reply."""
    granted = set(str(info.get("scope") or "").split())
    return tuple(label for scope, label in OPTIONAL_SCOPE_DETAILS.items() if scope not in granted)


def _primary(items: list | None) -> dict | None:
    """The entry Google marks primary, else the first."""
    if not items:
        return None
    for it in items:
        if (it.get("metadata") or {}).get("primary"):
            return it
    return items[0]


def parse_people(payload: dict, subject: str) -> dict:
    """Pure: turn a People API reply into the register form's fields.

    Refuses a reply that describes a different Google account than the token.
    Returns {first_name, last_name, email, date_of_birth, gender_code}; any of them may be None.
    """
    from datetime import date

    resource = str(payload.get("resourceName") or "")
    if resource and resource != f"people/{subject}":
        raise GoogleTokenError("Google sign-in could not be verified.")

    name = _primary(payload.get("names")) or {}
    first_name = (name.get("givenName") or "").strip() or None
    last_name = (name.get("familyName") or "").strip() or None

    email_entry = _primary(payload.get("emailAddresses")) or {}
    email = (email_entry.get("value") or "").strip().lower() or None

    # A birthday counts only with day, month AND year (a year-less one cannot fill the field).
    date_of_birth = None
    for b in payload.get("birthdays") or []:
        d = b.get("date") or {}
        if d.get("year") and d.get("month") and d.get("day"):
            try:
                candidate = date(int(d["year"]), int(d["month"]), int(d["day"]))
            except (TypeError, ValueError):
                continue
            if candidate <= date.today():
                date_of_birth = candidate
                if (b.get("metadata") or {}).get("primary"):
                    break

    gender_entry = _primary(payload.get("genders")) or {}
    gender_code = GOOGLE_GENDER_TO_CODE.get(str(gender_entry.get("value") or "").strip().lower())

    return {
        "first_name": first_name,
        "last_name": last_name,
        "email": email,
        "date_of_birth": date_of_birth,
        "gender_code": gender_code,
        "address": parse_address(payload.get("addresses")),
        "phone": parse_phone(payload.get("phoneNumbers")),
    }


def parse_address(items: list | None) -> dict | None:
    """Pure: Google's home (else primary, else first) address as plain text parts.

    Returns {line_1, line_2, city, postal_code, region, country_code} (any may be None),
    or None when Google has no address. Matching to the app's own lists is
    api/services/google_address.py.
    """
    if not items:
        return None
    home = next((a for a in items if str(a.get("type") or "").lower() == "home"), None)
    entry = home or _primary(items) or {}

    def clean(key):
        value = str(entry.get(key) or "").strip()
        return value or None

    parts = {
        "line_1": clean("streetAddress"),
        "line_2": clean("extendedAddress"),
        "city": clean("city"),
        "postal_code": clean("postalCode"),
        "region": clean("region"),
        "country_code": (clean("countryCode") or "").upper() or None,
    }
    return parts if any(parts.values()) else None


def parse_phone(items: list | None) -> str | None:
    """Pure: Google's mobile (else primary, else first) number in E.164 form ("+91..."), or None.

    Google normally gives a canonicalForm ("+919876543210"). When it could not work one out
    (a number typed without its country code), the typed value is used if it already starts
    with "+" once spaces, dashes and brackets are removed; a number with no country code is
    NOT guessed at (the member types it on page 1).
    """
    if not items:
        return None
    mobile = next((p for p in items if str(p.get("type") or "").lower() == "mobile"), None)
    entry = mobile or _primary(items) or {}
    canonical = str(entry.get("canonicalForm") or "").strip()
    if not canonical:
        typed = "".join(ch for ch in str(entry.get("value") or "") if ch.isdigit() or ch == "+")
        canonical = typed if typed.startswith("+") and typed.count("+") == 1 else ""
    return canonical if canonical.startswith("+") and canonical[1:].isdigit() else None


def verify_access_token(access_token: str) -> GoogleIdentity:
    """Who an ACCESS token (from Google's popup) belongs to, checked with Google. Raises GoogleTokenError.

    Used to link Google from the Personal tab: a button opens Google's popup on click, so no
    Google-drawn button is needed inside a tab that may be hidden when the page loads.
    """
    import urllib.parse

    token = (access_token or "").strip()
    if not token:
        raise GoogleTokenError("Google sign-in could not be verified.")
    info = _get_json(_TOKENINFO_URL + "?" + urllib.parse.urlencode({"access_token": token}))
    subject, email, verified = check_access_token(info)
    return GoogleIdentity(subject=subject, email=email, email_verified=verified)


def fetch_registration_profile(access_token: str) -> GoogleProfile:
    """Verify an access token with Google and read the member's profile. Raises GoogleTokenError."""
    import urllib.parse

    token = (access_token or "").strip()
    if not token:
        raise GoogleTokenError("Google sign-in could not be verified.")
    info = _get_json(_TOKENINFO_URL + "?" + urllib.parse.urlencode({"access_token": token}))
    subject, email, verified = check_access_token(info)
    people = _get_json(_PEOPLE_URL, headers={"Authorization": f"Bearer {token}"})
    fields = parse_people(people, subject)
    return GoogleProfile(
        subject=subject,
        email=email or fields["email"],
        email_verified=verified,
        first_name=fields["first_name"],
        last_name=fields["last_name"],
        date_of_birth=fields["date_of_birth"],
        gender_code=fields["gender_code"],
        address=fields["address"],
        phone=fields["phone"],
        not_allowed=not_allowed_details(info),
    )


def make_registration_ticket(subject: str, email: str | None) -> str:
    """A short-lived, server-signed note "this registrant proved Google account <sub>".

    Signed with the app's JWT secret and a purpose claim of its own, so it can
    never be used as a login token (decode_token requires a token type).
    """
    from datetime import datetime, timedelta, timezone

    import jwt

    now = datetime.now(timezone.utc)
    payload = {
        "purpose": REGISTRATION_TICKET_PURPOSE,
        "sub": subject,
        "email": email,
        "iat": now,
        "exp": now + timedelta(minutes=REGISTRATION_TICKET_MINUTES),
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def read_registration_ticket(ticket: str) -> tuple[str, str | None]:
    """Check a registration ticket; returns (subject, email). Raises GoogleTokenError."""
    import jwt

    try:
        claims = jwt.decode(
            ticket, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM],
            options={"require": ["exp", "sub", "purpose"]},
        )
    except jwt.PyJWTError as exc:
        raise GoogleTokenError(
            "Your Google details have expired. Press \"Continue with Google\" again."
        ) from exc
    if claims.get("purpose") != REGISTRATION_TICKET_PURPOSE:
        raise GoogleTokenError("Google sign-in could not be verified.")
    subject = str(claims.get("sub") or "").strip()
    if not subject:
        raise GoogleTokenError("Google sign-in could not be verified.")
    return subject, claims.get("email")
