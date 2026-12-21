"""NSS ERP - Notice board schemas (owner request 2026-12-21). Rules: api/services/notice_service.py."""
from uuid import UUID

from pydantic import BaseModel, Field


class LinkIn(BaseModel):
    label: str = Field(min_length=1, max_length=120)
    url: str = Field(min_length=1, max_length=500, description="https only")


class TargetIn(BaseModel):
    """One organization the notice is addressed to (inside the poster's admin scope)."""
    organization_pk: UUID
    include_sub_organizations: bool = Field(True, description="True = everything beneath it too (a Zilla and all its Sakhas)")


class NoticeCreate(BaseModel):
    organization_pk: UUID = Field(description="The organization the notice is posted for (the poster's own; in scope)")
    title: str = Field(min_length=1, max_length=200)
    body: str = Field(min_length=1, max_length=20000)
    targets: list[TargetIn] = Field(min_length=1, description="Who it reaches")
    links: list[LinkIn] = Field(default_factory=list, max_length=5)
    is_pinned: bool = False


class NoticeChange(BaseModel):
    """Edit a PUBLISHED notice. A list that is sent REPLACES the old one; a list that is left out is kept."""
    title: str | None = Field(None, min_length=1, max_length=200)
    body: str | None = Field(None, min_length=1, max_length=20000)
    targets: list[TargetIn] | None = Field(None, min_length=1)
    links: list[LinkIn] | None = Field(None, max_length=5)


class AttachmentIn(BaseModel):
    """A small file (PDF / PNG / JPEG, at most 2 MB), sent as base64."""
    file_name: str = Field(min_length=1, max_length=255)
    content_type: str = Field(min_length=1, max_length=100)
    data_base64: str = Field(min_length=1)


class ArchiveIn(BaseModel):
    reason: str | None = Field(None, max_length=2000)


class LinkOut(BaseModel):
    notice_link_pk: UUID
    link_label: str
    link_url: str


class AttachmentOut(BaseModel):
    notice_attachment_pk: UUID
    file_name: str
    content_type: str
    file_size_bytes: int


class TargetOut(BaseModel):
    notice_target_pk: UUID
    organization_pk: UUID
    organization_name: str
    include_sub_organizations: bool


class NoticeOut(BaseModel):
    notice_pk: UUID
    notice_id: str
    title: str
    body: str
    is_pinned: bool
    notice_status: str
    organization_pk: UUID
    organization_name: str
    posted_by_name: str | None = None
    created_at: str
    updated_at: str | None = None
    archived_at: str | None = None
    unseen: bool | None = Field(None, description="Member list only: not opened by me yet")
    links: list[LinkOut] = Field(default_factory=list)
    attachments: list[AttachmentOut] = Field(default_factory=list)
    targets: list[TargetOut] | None = Field(None, description="Management views only: who it was addressed to")
