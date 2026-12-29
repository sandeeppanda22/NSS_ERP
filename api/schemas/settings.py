"""NSS ERP — Settings page schemas (owner decisions 2026-12-28)."""

from pydantic import BaseModel, Field


class SettingsOverview(BaseModel):
    """GET /api/v1/settings — which sections this person sees (the server decides)."""
    sections: list[str]
    is_super_admin: bool
    password_set: bool
    google_enabled: bool
    mail_enabled: bool


class PreferenceChange(BaseModel):
    """PUT …/notifications — switch one kind of message on or off for one channel (EMAIL or PHONE)."""
    category: str = Field(..., min_length=2, max_length=40)
    channel: str = Field(..., min_length=2, max_length=20)
    enabled: bool


class PhoneChannelChange(BaseModel):
    """PUT …/notifications/phone — the one switch (owner 2026-12-29): WhatsApp instead of text messages."""
    use_whatsapp: bool


class SettingValue(BaseModel):
    """PUT /api/v1/settings/app/{key} — the new value (a secret is never sent back)."""
    value: str = Field(..., min_length=1, max_length=2000)


class TestEmailRequest(BaseModel):
    """POST /api/v1/settings/app/test-email — empty = the administrator's own email."""
    to: str | None = Field(None, max_length=320)
