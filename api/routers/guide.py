"""
In-app User Guide (Tier 1: getting started, your details, admin basics).

``GET /api/v1/guide`` returns the guide the signed-in user may read:

* MEMBER topics and FAQs - every signed-in user.
* ADMIN topics and FAQs - only when the user has admin access, and then only
  the topics whose ``permission_code`` the user holds. An ADMIN topic with no
  ``permission_code`` (the "how your admin access works" intro) is shown to any
  user with admin access.

Admin access = the user holds at least one permission named by an active ADMIN
topic. This is data-driven: adding an admin topic with a new permission
automatically makes that permission count as admin access, with no code change.

The filtering is done here, on the server, so a member never receives admin
text even if they call the API directly. Login only; no module permission is
needed to read the guide itself (it describes access, it does not grant it).
"""

import json
from pathlib import Path

from fastapi import APIRouter, Depends

from api.database import get_connection
from api.dependencies.auth import get_current_user
from api.schemas.guide import (
    GuideFaqOut,
    GuideResponse,
    GuideStepOut,
    GuideTopicOut,
)
from api.services.rbac_service import UserContext

router = APIRouter(prefix="/api/v1/guide", tags=["Guide"])

# The guide is written in English for now. A second language is a new set of
# rows with another language_code, not a code change.
GUIDE_LANGUAGE = "en"

# Folder (served by the app) that holds the screenshot files named in guide_step.
SCREENSHOT_URL_PREFIX = "/assets/img/guide/"
SCREENSHOT_DIR = Path(__file__).resolve().parents[2] / "frontend" / "assets" / "img" / "guide"

# Pictures made for steps that have none written in the guide text (scripts/guide_step_pictures.py):
# {topic_code: {step_no: file name relative to the guide folder}}.
AUTO_MANIFEST = SCREENSHOT_DIR / "auto" / "manifest.json"
AUTO_PICTURE_ALT = "A picture of this step. The thing to use is inside a red frame."
SCREEN_PICTURE_ALT = "The screen this step is about."
_manifest_cache: dict = {"mtime": None, "data": {}}


def _auto_manifest() -> dict:
    """The per-step picture list, re-read only when the file changes. Missing or broken file = no automatic pictures."""
    try:
        mtime = AUTO_MANIFEST.stat().st_mtime
    except OSError:
        return {}
    if _manifest_cache["mtime"] != mtime:
        try:
            data = json.loads(AUTO_MANIFEST.read_text(encoding="utf-8"))
            _manifest_cache.update(mtime=mtime, data=data if isinstance(data, dict) else {})
        except (OSError, ValueError):
            _manifest_cache.update(mtime=mtime, data={})
    return _manifest_cache["data"]


def _shot_url(file_name: str | None) -> str | None:
    """
    The picture's address, with ?v=<file modification time>.

    Every /assets/ response is cached by the browser for a day (api/middleware.py), a "not found"
    included. Without a version, a picture requested before its file existed, or retaken later,
    would stay stale for 24 hours. The version changes whenever the file does.
    """
    if not file_name:
        return None
    url = f"{SCREENSHOT_URL_PREFIX}{file_name}"
    try:
        return f"{url}?v={int((SCREENSHOT_DIR / file_name).stat().st_mtime)}"
    except OSError:
        return url  # file not made yet: the page shows "Picture coming soon"


def _load_topics(cur, admin_access: bool, perms: list[str]) -> tuple[list[GuideTopicOut], list[GuideTopicOut]]:
    """Member and (if allowed) admin topics, each with its steps, in display order."""
    cur.execute(
        """
        SELECT t.guide_topic_pk, t.topic_code, t.audience, t.section_title,
               t.title, t.summary
        FROM   nss.guide_topic t
        WHERE  t.is_active = TRUE
          AND  t.language_code = %(lang)s
          AND  (
                 t.audience = 'MEMBER'
              OR (t.audience = 'ADMIN' AND %(admin_access)s AND (
                     t.permission_code IS NULL
                  OR t.permission_code = ANY(%(perms)s)))
               )
        ORDER  BY t.audience, t.sort_order, t.title
        """,
        {"lang": GUIDE_LANGUAGE, "admin_access": admin_access, "perms": perms},
    )
    topic_rows = cur.fetchall()
    if not topic_rows:
        return [], []

    topic_pks = [r[0] for r in topic_rows]
    cur.execute(
        """
        SELECT s.guide_topic_pk, s.step_no, s.step_text, s.screenshot_file, s.screenshot_alt
        FROM   nss.guide_step s
        WHERE  s.is_active = TRUE
          AND  s.guide_topic_pk = ANY(%s::uuid[])
        ORDER  BY s.guide_topic_pk, s.step_no
        """,
        (topic_pks,),
    )
    steps_by_topic: dict = {}
    code_of = {r[0]: r[1] for r in topic_rows}
    manifest = _auto_manifest()
    for topic_pk, step_no, text, shot, alt in cur.fetchall():
        if not shot:
            # No picture written in the guide text: use the one made for this step by
            # scripts/guide_step_pictures.py (frontend/assets/img/guide/auto/manifest.json), if any.
            auto = (manifest.get(code_of.get(topic_pk)) or {}).get(str(step_no))
            if auto and (SCREENSHOT_DIR / auto).is_file():
                shot = auto
                alt = AUTO_PICTURE_ALT if auto.startswith("auto/") else SCREEN_PICTURE_ALT
        steps_by_topic.setdefault(topic_pk, []).append(
            GuideStepOut(step_no=step_no, text=text, screenshot_url=_shot_url(shot), screenshot_alt=alt)
        )

    member, admin = [], []
    for topic_pk, code, audience, section, title, summary in topic_rows:
        item = GuideTopicOut(
            topic_code=code,
            section_title=section,
            title=title,
            summary=summary,
            steps=steps_by_topic.get(topic_pk, []),
        )
        (member if audience == "MEMBER" else admin).append(item)
    return member, admin


def _load_faqs(cur, admin_access: bool, perms: list[str]) -> tuple[list[GuideFaqOut], list[GuideFaqOut]]:
    cur.execute(
        """
        SELECT f.audience, f.faq_code, f.question, f.answer
        FROM   nss.guide_faq f
        WHERE  f.is_active = TRUE
          AND  f.language_code = %(lang)s
          AND  (
                 f.audience = 'MEMBER'
              OR (f.audience = 'ADMIN' AND %(admin_access)s AND (
                     f.permission_code IS NULL
                  OR f.permission_code = ANY(%(perms)s)))
               )
        ORDER  BY f.audience, f.sort_order, f.question
        """,
        {"lang": GUIDE_LANGUAGE, "admin_access": admin_access, "perms": perms},
    )
    member, admin = [], []
    for audience, code, question, answer in cur.fetchall():
        item = GuideFaqOut(faq_code=code, question=question, answer=answer)
        (member if audience == "MEMBER" else admin).append(item)
    return member, admin


@router.get("", response_model=GuideResponse)
def get_guide(
    user: UserContext = Depends(get_current_user),
    conn=Depends(get_connection),
):
    """The guide the signed-in user may read (member part for everyone, admin part by permission)."""
    perms = sorted(user.permissions)
    with conn.cursor() as cur:
        # Admin access: the user holds a permission that an active ADMIN topic names.
        cur.execute(
            """
            SELECT EXISTS (
                SELECT 1
                FROM   nss.guide_topic
                WHERE  audience = 'ADMIN'
                  AND  is_active = TRUE
                  AND  language_code = %s
                  AND  permission_code = ANY(%s)
            )
            """,
            (GUIDE_LANGUAGE, perms),
        )
        admin_access = bool(cur.fetchone()[0])
        member_topics, admin_topics = _load_topics(cur, admin_access, perms)
        member_faqs, admin_faqs = _load_faqs(cur, admin_access, perms)

    return GuideResponse(
        show_admin_guide=admin_access and bool(admin_topics or admin_faqs),
        member_topics=member_topics,
        admin_topics=admin_topics if admin_access else [],
        member_faqs=member_faqs,
        admin_faqs=admin_faqs if admin_access else [],
    )
