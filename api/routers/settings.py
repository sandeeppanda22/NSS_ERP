"""
NSS ERP — Settings router (owner decisions 2026-12-28: one Settings tab for members and admins).

  GET    /api/v1/settings                                    login: which sections this person sees
  GET    /api/v1/settings/notifications                      login: my notification choices
  PUT    /api/v1/settings/notifications                      login: change one of mine (EMAIL / PHONE)
  PUT    /api/v1/settings/notifications/phone                login: my phone switch - text message or WhatsApp
  GET    /api/v1/settings/members/{person_pk}/notifications  ADMIN_USER_MANAGE | PERSON_MANAGE + admin scope
  PUT    /api/v1/settings/members/{person_pk}/notifications  (a Sakha admin, for the members of their own Sakha)
  PUT    /api/v1/settings/members/{person_pk}/notifications/phone   (the same, the member's phone switch)
  GET    /api/v1/settings/app                                NSS ERP Administrator: mail / Google / payments / rules
  PUT    /api/v1/settings/app/{key}                          NSS ERP Administrator: save (secrets encrypted)
  DELETE /api/v1/settings/app/{key}                          NSS ERP Administrator: clear (the environment applies)
  POST   /api/v1/settings/app/test-email                     NSS ERP Administrator: send a test email

Sections (the page draws only what the server lists):
  security       everyone   - change / set password, Google sign-in, active sessions (existing /auth endpoints)
  notifications  everyone   - my choices
  members        a Sakha admin (or above) - the members they can edit: notification choices, password help
  app            the NSS ERP Administrator only - api/services/settings_service.py SETTINGS
  system         FOUNDATION_VIEW (read) / FOUNDATION_MANAGE (change) - settings list, ID sequences, Festival Calendar

A secret is write-only: the list says only whether it is set. Every save / clear is audited by
key, actor and time - never the value (the audit trigger also redacts runtime_setting.value_encrypted).
"""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status

from api.database import get_connection
from api.dependencies.auth import get_current_user, get_write_connection
from api.helpers import EMAIL_PATTERN, log_audit
from api.rate_limit import limiter, user_or_ip_key
from api.schemas.settings import PhoneChannelChange, PreferenceChange, SettingsOverview, SettingValue, TestEmailRequest
from api.services import google_link_service as GL
from api.services import mailer
from api.services import settings_service as SS
from api.services.rbac_service import UserContext, require_person_in_scope

router = APIRouter(prefix="/api/v1/settings", tags=["settings"])

MEMBER_ADMIN_PERMISSIONS = ("ADMIN_USER_MANAGE", "PERSON_MANAGE")


def _is_member_admin(user: UserContext) -> bool:
    return user.has_any_permission(*MEMBER_ADMIN_PERMISSIONS)


def _require_super_admin(user: UserContext) -> None:
    if not user.is_super_admin():
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Only the NSS ERP Administrator can change these settings.")


def _require_member_admin(cur, user: UserContext, person_pk) -> None:
    if not _is_member_admin(user):
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="You cannot change another member's settings.")
    require_person_in_scope(cur, user, str(person_pk), "change the settings of members")


def _actor(user: UserContext):
    return user.sangha_sevi_pk


# ── GET /settings ───────────────────────────────────────────────────────

@router.get("", response_model=SettingsOverview)
def overview(user: UserContext = Depends(get_current_user), conn=Depends(get_connection)) -> SettingsOverview:
    sections = ["security", "notifications"]
    if _is_member_admin(user):
        sections.append("members")
    if user.is_super_admin():
        sections.append("app")
    # The System section reads with FOUNDATION_VIEW and changes with FOUNDATION_MANAGE (festival dates:
    # FOUNDATION_CALENDAR_MANAGE) - the same rights as the admin console's System Settings tab it replaces.
    if user.has_any_permission("FOUNDATION_VIEW", "FOUNDATION_MANAGE"):
        sections.append("system")
    with conn.cursor() as cur:
        password_set = not GL.has_no_password_of_own(cur, user.user_account_pk)
    return SettingsOverview(
        sections=sections,
        is_super_admin=user.is_super_admin(),
        password_set=password_set,
        google_enabled=bool(SS.value("GOOGLE_CLIENT_ID")),
        mail_enabled=mailer.mail_enabled(),
    )


# ── My notification choices ─────────────────────────────────────────────

@router.get("/notifications")
def my_notifications(user: UserContext = Depends(get_current_user), conn=Depends(get_connection)):
    with conn.cursor() as cur:
        return SS.preferences(cur, user.person_pk)


@router.put("/notifications")
def change_my_notification(body: PreferenceChange, user: UserContext = Depends(get_current_user),
                           conn=Depends(get_write_connection)):
    with conn.cursor() as cur:
        SS.set_preference(cur, user.person_pk, body.category, body.channel, body.enabled,
                          actor_sangha_sevi_pk=_actor(user))
        return SS.preferences(cur, user.person_pk)


@router.put("/notifications/phone")
def change_my_phone_channel(body: PhoneChannelChange, user: UserContext = Depends(get_current_user),
                            conn=Depends(get_write_connection)):
    with conn.cursor() as cur:
        SS.set_phone_channel(cur, user.person_pk, body.use_whatsapp, actor_sangha_sevi_pk=_actor(user))
        return SS.preferences(cur, user.person_pk)


# ── A member's choices, changed by their Sakha admin ────────────────────

@router.get("/members/{person_pk}/notifications")
def member_notifications(person_pk: UUID, user: UserContext = Depends(get_current_user),
                         conn=Depends(get_connection)):
    with conn.cursor() as cur:
        _require_member_admin(cur, user, person_pk)
        return SS.preferences(cur, person_pk)


@router.put("/members/{person_pk}/notifications")
def change_member_notification(person_pk: UUID, body: PreferenceChange,
                               user: UserContext = Depends(get_current_user),
                               conn=Depends(get_write_connection)):
    with conn.cursor() as cur:
        _require_member_admin(cur, user, person_pk)
        SS.set_preference(cur, person_pk, body.category, body.channel, body.enabled,
                          actor_sangha_sevi_pk=_actor(user))
        return SS.preferences(cur, person_pk)


@router.put("/members/{person_pk}/notifications/phone")
def change_member_phone_channel(person_pk: UUID, body: PhoneChannelChange,
                                user: UserContext = Depends(get_current_user),
                                conn=Depends(get_write_connection)):
    with conn.cursor() as cur:
        _require_member_admin(cur, user, person_pk)
        SS.set_phone_channel(cur, person_pk, body.use_whatsapp, actor_sangha_sevi_pk=_actor(user))
        return SS.preferences(cur, person_pk)


# ── App settings (NSS ERP Administrator) ────────────────────────────────

@router.get("/app")
def app_settings(user: UserContext = Depends(get_current_user), conn=Depends(get_connection)):
    _require_super_admin(user)
    with conn.cursor() as cur:
        return SS.list_for_page(cur)


@router.put("/app/{key}")
def save_app_setting(key: str, body: SettingValue, user: UserContext = Depends(get_current_user),
                     conn=Depends(get_write_connection)):
    _require_super_admin(user)
    with conn.cursor() as cur:
        SS.save(cur, key, body.value, actor_sangha_sevi_pk=_actor(user))
        log_audit(cur, action="SETTING_SAVE", table_name="runtime_setting", record_pk=str(user.user_account_pk),
                  actor_pk=user.actor_pk, actor_user_account_pk=str(user.user_account_pk), module="settings",
                  summary=f"Setting {key} saved on the Settings page", detail={"setting": key})
        return SS.list_for_page(cur)


@router.delete("/app/{key}")
def clear_app_setting(key: str, user: UserContext = Depends(get_current_user),
                      conn=Depends(get_write_connection)):
    _require_super_admin(user)
    with conn.cursor() as cur:
        if not SS.clear(cur, key, actor_sangha_sevi_pk=_actor(user)):
            raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Nothing was saved for this setting on this page.")
        log_audit(cur, action="SETTING_CLEAR", table_name="runtime_setting", record_pk=str(user.user_account_pk),
                  actor_pk=user.actor_pk, actor_user_account_pk=str(user.user_account_pk), module="settings",
                  summary=f"Setting {key} cleared on the Settings page", detail={"setting": key})
        return SS.list_for_page(cur)


@router.post("/app/test-email")
@limiter.limit("5/minute", key_func=user_or_ip_key)
def send_test_email(request: Request, body: TestEmailRequest, user: UserContext = Depends(get_current_user),
                    conn=Depends(get_connection)):
    """Send one test email with the settings as they are now (saved changes apply at once in this process)."""
    _require_super_admin(user)
    SS.clear_cache()
    with conn.cursor() as cur:
        own_email, first_name, gender_code = mailer.recipient(cur, user.person_pk)
    to = (body.to or own_email or "").strip()
    if not to or not EMAIL_PATTERN.match(to):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT,
                            detail="Enter the email address to send the test to (your record has none).")
    if not mailer.mail_enabled():
        problems = [f"{p}: {mailer.provider_problem(p)}" for p in SS.value("MAIL_PROVIDERS")] or \
                   ["Send email with: choose SMTP and/or BREVO."]
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT,
                            detail="Email is not ready yet - " + "; ".join(problems))
    hello = mailer.greeting(first_name, gender_code)
    text = (f"{hello}\n\nThis is a test email from NSS ERP. If you can read it, email sending works.\n\n"
            f"{SS.value('MAIL_FROM_NAME')}\n")
    try:
        provider = mailer.send_email(to, "NSS ERP test email", text, None)
    except mailer.MailError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, detail=f"The test email could not be sent. {exc}")
    return {"sent_to": mailer.mask_email(to), "provider": provider}
