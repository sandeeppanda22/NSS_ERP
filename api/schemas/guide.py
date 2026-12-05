"""
Response models for the in-app User Guide (api/routers/guide.py).

The guide text is DATA (nss.guide_topic / guide_step / guide_faq, seeded by
database/seed/15_guide/); these models only shape what the signed-in user may read.
"""

from pydantic import BaseModel


class GuideStepOut(BaseModel):
    step_no: int
    text: str
    screenshot_url: str | None = None
    screenshot_alt: str | None = None


class GuideTopicOut(BaseModel):
    topic_code: str
    section_title: str
    title: str
    summary: str
    steps: list[GuideStepOut]


class GuideFaqOut(BaseModel):
    faq_code: str
    question: str
    answer: str


class GuideResponse(BaseModel):
    """
    What the signed-in user may read.

    ``show_admin_guide`` is true only when the user holds admin access (at least
    one permission named by an active ADMIN topic). When it is false, the admin
    lists are empty and must not be rendered.
    """
    show_admin_guide: bool
    member_topics: list[GuideTopicOut]
    admin_topics: list[GuideTopicOut]
    member_faqs: list[GuideFaqOut]
    admin_faqs: list[GuideFaqOut]
