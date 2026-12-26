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
    if not settings.GOOGLE_CLIENT_ID:
        raise GoogleTokenError("Google sign-in is not configured on this server.")

    import jwt

    try:
        signing_key = _signing_keys().get_signing_key_from_jwt(credential)
        claims = jwt.decode(
            credential,
            signing_key.key,
            algorithms=["RS256"],
            audience=settings.GOOGLE_CLIENT_ID,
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
