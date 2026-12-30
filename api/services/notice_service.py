"""
NSS ERP - Notice board rules (owner request 2026-12-21).

The ONE place for the notice board's rules: what a notice may carry (links, small files), who it reaches (the audience the poster
chose, never wider than the poster's own admin scope) and which notices a member may read. The router (api/routers/notices.py) is a
thin layer over this; the SQL parity numbers below equal the DDL's CHECKs / guards (ddl/17_notices) and are parity-tested.

Authority (owner answers 2026-12-21):
  * posting = permission NOTICE_MANAGE + admin scope. Kendra admins post for the Kendra, Anchalika / Zilla admins for their Sangha, a
    Sakha admin - which a Sakha's President and Secretary hold by seat (section 63) - for their own Sakha. The grant carries no reach
    by itself: the poster's organization and every organization the notice is addressed to must be inside the poster's scope.
  * reading = login only. A member sees a notice when one of their organizations is a target, or lies beneath a target that includes
    its sub-organizations. Their organizations = their home Sakha + every OPEN Sakha affiliation (a Darshak attendee too).
"""
from __future__ import annotations

import base64
import binascii
import re

from fastapi import HTTPException, status

from api.helpers import (
    recursive_anchor_cols,
    recursive_guard,
    recursive_step_cols,
)

# ── limits (equal to ddl/17_notices: 04 CHECKs and 06 guards) ─────────────────────────
MAX_LINKS = 5
MAX_FILES = 5
MAX_FILE_BYTES = 2_097_152          # 2 MB
MAX_TITLE = 200
MAX_LABEL = 120
MAX_URL = 500
MAX_TARGETS = 200
# File types a notice may carry, with the first bytes each must start with (the declared type is never trusted alone).
ALLOWED_FILE_TYPES: dict[str, tuple[bytes, ...]] = {
    "application/pdf": (b"%PDF-",),
    "image/png": (b"\x89PNG\r\n\x1a\n",),
    "image/jpeg": (b"\xff\xd8\xff",),
}
# Organization types a notice can be posted for (the poster's own organization): the Kendra, Anchalika / Zilla Sangha and a Sakha.
POSTING_ORG_TYPES = ("KENDRA", "ANCHALIKA_SANGHA", "ZILLA_SANGHA", "SAKHA_SANGHA", "SAKHA_ASANA")

_URL_RE = re.compile(r"^https://[^\s]+$", re.IGNORECASE)


def invalid(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=detail)


def forbidden(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=detail)


def not_found(detail: str = "Notice not found.") -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=detail)


# ── content rules (pure) ──────────────────────────────────────────────────────────────

def clean_text(value: str | None, field: str, max_len: int | None = None) -> str:
    text = (value or "").strip()
    if not text:
        raise invalid(f"{field} is required.")
    if max_len is not None and len(text) > max_len:
        raise invalid(f"{field} can be at most {max_len} characters.")
    return text


def check_link(label: str | None, url: str | None) -> tuple[str, str]:
    """A link: a label and an https address only (the page renders a link only with that scheme)."""
    label = clean_text(label, "A link's label", MAX_LABEL)
    url = clean_text(url, "A link's address", MAX_URL)
    if not _URL_RE.match(url):
        raise invalid("A link's address must start with https://")
    return label, url


def check_links(links: list) -> list[tuple[str, str]]:
    if len(links) > MAX_LINKS:
        raise invalid(f"A notice can carry at most {MAX_LINKS} links.")
    return [check_link(getattr(x, "label", None), getattr(x, "url", None)) for x in links]


def decode_file(file_name: str | None, content_type: str | None, data_base64: str | None) -> tuple[str, str, bytes]:
    """
    One attached file: its name, declared type and base64 bytes -> (clean name, type, bytes). 1 byte - 2 MB, one of the allowed
    types, and the bytes must really start the way that type does (a renamed .exe is refused).
    """
    name = clean_text(file_name, "The file name", 255)
    name = re.sub(r"[\\/\x00-\x1f]", "_", name)
    ctype = (content_type or "").strip().lower()
    if ctype not in ALLOWED_FILE_TYPES:
        raise invalid("Only PDF, PNG and JPEG files can be attached.")
    try:
        raw = base64.b64decode(data_base64 or "", validate=True)
    except (binascii.Error, ValueError):
        raise invalid("The file could not be read.") from None
    if not raw:
        raise invalid("The file is empty.")
    if len(raw) > MAX_FILE_BYTES:
        raise invalid(f"A file can be at most {MAX_FILE_BYTES // (1024 * 1024)} MB.")
    if not any(raw.startswith(sig) for sig in ALLOWED_FILE_TYPES[ctype]):
        raise invalid("The file's content does not match its type.")
    return name, ctype, raw


def safe_download_name(name: str) -> str:
    """A file name safe for a Content-Disposition header (letters, digits, dot, dash, underscore, space)."""
    cleaned = re.sub(r"[^A-Za-z0-9._ -]", "_", name or "")
    return cleaned.strip(" .") or "attachment"


# ── who may post, and to whom ─────────────────────────────────────────────────────────

def posting_organization_problem(cur, organization_pk) -> str | None:
    """None when the organization may have notices posted for it (right type, active); else the reason."""
    cur.execute(
        """
        SELECT md.value_code, o.is_active
          FROM nss.organization o
          JOIN nss.master_data md ON md.master_data_pk = o.organization_type_master_data_pk
         WHERE o.organization_pk = %s
        """,
        (str(organization_pk),),
    )
    row = cur.fetchone()
    if row is None or not row[1]:
        return "That organization was not found."
    if row[0] not in POSTING_ORG_TYPES:
        return "Notices can be posted only for the Kendra, an Anchalika or Zilla Sangha, or a Sakha."
    return None


def targets_problem(cur, user, targets: list) -> str | None:
    """None when there is at least one target and every target is an active organization inside the poster's admin scope."""
    from api.services.rbac_service import actor_scope_org_pks  # local: avoids an import cycle at module load

    if not targets:
        return "Choose at least one organization to send the notice to."
    if len(targets) > MAX_TARGETS:
        return f"A notice can be addressed to at most {MAX_TARGETS} organizations."
    pks = [str(t.organization_pk) for t in targets]
    if len(set(pks)) != len(pks):
        return "The same organization is chosen more than once."
    allowed = actor_scope_org_pks(cur, user)
    if allowed is not None and not set(pks) <= allowed:
        return "You can only address organizations within your admin scope."
    cur.execute("SELECT organization_pk FROM nss.organization WHERE organization_pk = ANY(%s::uuid[]) AND is_active = TRUE", (pks,))
    found = {str(r[0]) for r in cur.fetchall()}
    if found != set(pks):
        return "One of the chosen organizations was not found."
    return None


# ── who reads a notice ────────────────────────────────────────────────────────────────

def member_org_pks(cur, sangha_sevi_pk) -> list[str]:
    """The organizations a member belongs to: the home Sakha and every OPEN Sakha affiliation."""
    cur.execute(
        """
        SELECT ss.organization_pk FROM nss.sangha_sevi ss WHERE ss.sangha_sevi_pk = %(me)s AND ss.organization_pk IS NOT NULL
        UNION
        SELECT a.organization_pk FROM nss.membership_sakha_affiliation a
         WHERE a.sangha_sevi_pk = %(me)s AND a.effective_to IS NULL
        """,
        {"me": str(sangha_sevi_pk)},
    )
    return [str(r[0]) for r in cur.fetchall() if r[0]]


def ancestor_org_pks(cur, org_pks: list[str]) -> list[str]:
    """Those organizations and every organization above them (parent walk, shared depth cap and cycle guard)."""
    if not org_pks:
        return []
    cur.execute(
        f"""
        WITH RECURSIVE up AS (
            SELECT o.organization_pk, o.parent_organization_pk, {recursive_anchor_cols('o.organization_pk')}
              FROM nss.organization o
             WHERE o.organization_pk = ANY(%s::uuid[])
            UNION ALL
            SELECT p.organization_pk, p.parent_organization_pk, {recursive_step_cols('u', 'p.organization_pk')}
              FROM nss.organization p
              JOIN up u ON p.organization_pk = u.parent_organization_pk
             WHERE {recursive_guard('u', 'p.organization_pk')}
        )
        SELECT DISTINCT organization_pk FROM up
        """,
        (org_pks,),
    )
    return [str(r[0]) for r in cur.fetchall()]


# The visibility predicate on a notice alias `n`: published, active, and one of the member's organizations is a target (exactly, or
# beneath a target that includes its sub-organizations). Bind: %(exact)s (the member's organizations) and %(anc)s (them + ancestors).
VISIBLE_TO_MEMBER_SQL = """
    n.notice_status = 'PUBLISHED' AND n.is_active = TRUE
    AND EXISTS (
        SELECT 1 FROM nss.notice_target t
         WHERE t.notice_pk = n.notice_pk AND t.is_active = TRUE
           AND (t.organization_pk = ANY(%(exact)s::uuid[])
                OR (t.include_sub_organizations = TRUE AND t.organization_pk = ANY(%(anc)s::uuid[])))
    )
"""


def audience_params(cur, sangha_sevi_pk) -> dict:
    exact = member_org_pks(cur, sangha_sevi_pk)
    return {"exact": exact, "anc": ancestor_org_pks(cur, exact)}


def can_member_read(cur, notice_pk, sangha_sevi_pk) -> bool:
    if sangha_sevi_pk is None:
        return False
    params = {**audience_params(cur, sangha_sevi_pk), "pk": str(notice_pk)}
    cur.execute(f"SELECT 1 FROM nss.notice n WHERE n.notice_pk = %(pk)s AND {VISIBLE_TO_MEMBER_SQL}", params)
    return cur.fetchone() is not None


def audience_person_pks(cur, notice_pk) -> list[str]:
    """Every PERSON a published notice reaches (owner 2026-12-29: the notice email). The same rule as
    VISIBLE_TO_MEMBER_SQL seen from the other side: an active Sangha Sevi whose home Sakha or an OPEN Sakha
    affiliation (member_org_pks) is a target, or lies beneath a target that includes its sub-organizations
    (the shared subtree walk, helpers.org_subtree_cte_sql). tests/api/test_email_outbox_service.py keeps the two in step."""
    from api.helpers import org_subtree_cte_sql

    pk = str(notice_pk)
    cur.execute(
        org_subtree_cte_sql(
            "SELECT t.organization_pk FROM nss.notice_target t "
            "WHERE t.notice_pk = %s AND t.is_active = TRUE AND t.include_sub_organizations = TRUE",
            name="beneath",
        )
        + """,
        reach AS (
            SELECT organization_pk FROM beneath
            UNION
            SELECT t.organization_pk FROM nss.notice_target t WHERE t.notice_pk = %s AND t.is_active = TRUE
        ),
        members AS (
            SELECT ss.person_pk FROM nss.sangha_sevi ss
             WHERE ss.is_active = TRUE AND ss.organization_pk IN (SELECT organization_pk FROM reach)
            UNION
            SELECT ss.person_pk FROM nss.membership_sakha_affiliation a
              JOIN nss.sangha_sevi ss ON ss.sangha_sevi_pk = a.sangha_sevi_pk AND ss.is_active = TRUE
             WHERE a.effective_to IS NULL AND a.organization_pk IN (SELECT organization_pk FROM reach)
        )
        SELECT m.person_pk FROM members m
          JOIN nss.notice n ON n.notice_pk = %s AND n.notice_status = 'PUBLISHED' AND n.is_active = TRUE
        """,
        (pk, pk, pk),
    )
    return [str(r[0]) for r in cur.fetchall()]
