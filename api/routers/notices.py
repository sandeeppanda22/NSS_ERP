"""
NSS ERP - Notice board router (owner request 2026-12-21). All rules: api/services/notice_service.py; this is a thin layer.

Members (login only; the audience decides what they see):
  GET  /api/v1/notices                         my notices, pinned first, newest first (each with `unseen`)
  GET  /api/v1/notices/unseen-count            how many I have not opened (the bell badge)
  POST /api/v1/notices/seen                    mark every notice I can see as seen
  GET  /api/v1/notices/{pk}                    one notice (a member it reaches, or a poster in scope)
  POST /api/v1/notices/{pk}/seen               mark one as seen
  GET  /api/v1/notices/{pk}/attachments/{apk}  download one attached file
Posting (NOTICE_MANAGE + admin scope on the notice's organization; the audience can only be organizations inside that scope):
  GET    /api/v1/notices/manage                the notices of my scope, every status, with their audience
  GET    /api/v1/notices/manage/reference      the organizations I may post for + the limits
  POST   /api/v1/notices                       post one (text, links, audience, optionally pinned)
  PATCH  /api/v1/notices/{pk}                  edit a published one (a list that is sent replaces the old one)
  POST   /api/v1/notices/{pk}/pin | /unpin     pin / unpin
  POST   /api/v1/notices/{pk}/archive          archive (final; hidden from members, kept for the record)
  POST   /api/v1/notices/{pk}/attachments      attach a small file (PDF / PNG / JPEG, base64, at most 2 MB)
  DELETE /api/v1/notices/{pk}/attachments/{apk} take a file off a published notice
"""
import dataclasses
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response

from api.database import get_connection
from api.dependencies.auth import get_current_user, get_write_connection
from api.dependencies.rbac import require_permission
from api.helpers import log_audit, next_id
from api.schemas import notices as S
from api.services import notice_service as NS
from api.services import email_outbox
from api.services.rbac_service import (
    UserContext,
    actor_scope_org_pks,
    actor_scope_root_org_pks,
    org_in_scope,
    require_org_in_scope,
)

router = APIRouter(prefix="/api/v1/notices", tags=["Notice board"])

_NEEDS_MANAGE = require_permission("NOTICE_MANAGE")


def _narrow(cur, user: UserContext) -> UserContext:
    """The caller with their admin reach narrowed to the roles that carry NOTICE_MANAGE (see _poster)."""
    cur.execute(
        """
        SELECT DISTINCT rm.role_code
        FROM nss.role_master rm
        JOIN nss.role_permission rp ON rp.role_master_pk = rm.role_master_pk AND rp.is_active = TRUE
        JOIN nss.permission_master pm ON pm.permission_master_pk = rp.permission_master_pk AND pm.is_active = TRUE
        WHERE pm.permission_code = 'NOTICE_MANAGE'
        """
    )
    posting_roles = {r[0] for r in cur.fetchall()}
    return dataclasses.replace(user, scopes=[s for s in user.scopes if s.role_code in posting_roles])


def _poster(user: UserContext = Depends(_NEEDS_MANAGE), conn=Depends(get_connection)) -> UserContext:
    """
    The caller, with their admin reach narrowed to the roles that actually carry NOTICE_MANAGE (owner 2026-12-22: "a member cannot post a
    notice, only an admin, and only for the organization he is admin of"). Permissions are a union across roles and so are scopes, so
    without this a Sakha admin who also holds a Finance role over the Kendra could post for the Kendra. Every scope check below
    (require_org_in_scope, actor_scope_org_pks ...) then sees only the notice-posting roles' organizations.
    """
    with conn.cursor() as cur:
        return _narrow(cur, user)


_MANAGE = _poster


def _audit(cur, user: UserContext, action: str, pk, summary: str, detail: dict | None = None) -> None:
    log_audit(cur, action=action, table_name="notice", record_pk=str(pk), actor_pk=user.actor_pk,
              actor_user_account_pk=str(user.user_account_pk), module="notices", summary=summary, detail=detail)


def _member(user: UserContext) -> str:
    if user.sangha_sevi_pk is None:
        raise NS.forbidden("Only members with a Sangha Sevi ID can do this.")
    return str(user.sangha_sevi_pk)


def _iso(value) -> str | None:
    return value.isoformat() if value is not None else None


# ── reading ───────────────────────────────────────────────────────────────────────────

_NOTICE_SELECT = """
    SELECT n.notice_pk, n.notice_id, n.title, n.body, n.is_pinned, n.notice_status, n.organization_pk,
           o.organization_name, nullif(btrim(concat_ws(' ', pp.first_name, pp.last_name)), '') AS posted_by_name,
           n.created_at, n.updated_at, n.archived_at
      FROM nss.notice n
      JOIN nss.organization o ON o.organization_pk = n.organization_pk
      LEFT JOIN nss.sangha_sevi ps ON ps.sangha_sevi_pk = n.created_by_sangha_sevi_pk
      LEFT JOIN nss.person pp ON pp.person_pk = ps.person_pk
"""
_KEYS = ("notice_pk", "notice_id", "title", "body", "is_pinned", "notice_status", "organization_pk", "organization_name",
         "posted_by_name", "created_at", "updated_at", "archived_at")


def _rows(cur) -> list[dict]:
    return [dict(zip(_KEYS, r)) for r in cur.fetchall()]


def _attach_children(cur, notices: list[dict], *, with_targets: bool) -> None:
    """Add links, file details (never the bytes) and, for posters, the audience to each notice."""
    if not notices:
        return
    pks = [str(n["notice_pk"]) for n in notices]
    by_pk = {str(n["notice_pk"]): n for n in notices}
    for n in notices:
        n["links"], n["attachments"] = [], []
        if with_targets:
            n["targets"] = []
    cur.execute("SELECT notice_pk, notice_link_pk, link_label, link_url FROM nss.notice_link "
                "WHERE notice_pk = ANY(%s::uuid[]) AND is_active = TRUE ORDER BY display_order, created_at", (pks,))
    for pk, lpk, label, url in cur.fetchall():
        by_pk[str(pk)]["links"].append({"notice_link_pk": lpk, "link_label": label, "link_url": url})
    cur.execute("SELECT notice_pk, notice_attachment_pk, file_name, content_type, file_size_bytes FROM nss.notice_attachment "
                "WHERE notice_pk = ANY(%s::uuid[]) AND is_active = TRUE ORDER BY created_at", (pks,))
    for pk, apk, name, ctype, size in cur.fetchall():
        by_pk[str(pk)]["attachments"].append({"notice_attachment_pk": apk, "file_name": name, "content_type": ctype, "file_size_bytes": size})
    if with_targets:
        cur.execute("SELECT t.notice_pk, t.notice_target_pk, t.organization_pk, o.organization_name, t.include_sub_organizations "
                    "FROM nss.notice_target t JOIN nss.organization o ON o.organization_pk = t.organization_pk "
                    "WHERE t.notice_pk = ANY(%s::uuid[]) AND t.is_active = TRUE ORDER BY o.organization_name", (pks,))
        for pk, tpk, opk, oname, inc in cur.fetchall():
            by_pk[str(pk)]["targets"].append({"notice_target_pk": tpk, "organization_pk": opk, "organization_name": oname,
                                              "include_sub_organizations": inc})


def _public(n: dict) -> dict:
    out = dict(n)
    for k in ("created_at", "updated_at", "archived_at"):
        out[k] = _iso(out.get(k))
    return out


def _load(cur, notice_pk) -> dict:
    cur.execute(_NOTICE_SELECT + " WHERE n.notice_pk = %s AND n.is_active = TRUE", (str(notice_pk),))
    rows = _rows(cur)
    if not rows:
        raise NS.not_found()
    return rows[0]


def _require_poster(cur, user: UserContext, notice: dict) -> None:
    require_org_in_scope(cur, user, notice["organization_pk"], "manage this organization's notices")


def _can_manage(cur, user: UserContext, notice: dict) -> bool:
    user = _narrow(cur, user)
    return user.has_permission("NOTICE_MANAGE") and org_in_scope(cur, user, notice["organization_pk"])


@router.get("", response_model=dict)
def my_notices(
    limit: int = Query(30, ge=1, le=100),
    offset: int = Query(0, ge=0),
    conn=Depends(get_connection),
    user: UserContext = Depends(get_current_user),
) -> dict:
    """The notices addressed to me, pinned first then newest first."""
    me = _member(user)
    with conn.cursor() as cur:
        params = {**NS.audience_params(cur, me), "me": me, "limit": limit, "offset": offset}
        cur.execute(
            f"""
            SELECT COUNT(*) FROM nss.notice n WHERE {NS.VISIBLE_TO_MEMBER_SQL}
            """, params)
        total = cur.fetchone()[0]
        cur.execute(
            _NOTICE_SELECT + f"""
             WHERE {NS.VISIBLE_TO_MEMBER_SQL}
             ORDER BY n.is_pinned DESC, n.created_at DESC
             LIMIT %(limit)s OFFSET %(offset)s
            """, params)
        items = _rows(cur)
        _attach_children(cur, items, with_targets=False)
        if items:
            cur.execute("SELECT notice_pk FROM nss.notice_seen WHERE sangha_sevi_pk = %s AND notice_pk = ANY(%s::uuid[])",
                        (me, [str(n["notice_pk"]) for n in items]))
            seen = {str(r[0]) for r in cur.fetchall()}
            for n in items:
                n["unseen"] = str(n["notice_pk"]) not in seen
        unseen = _unseen_count(cur, me, params)
    return {"items": [_public(n) for n in items], "total": total, "unseen_count": unseen}


def _unseen_count(cur, me: str, params: dict) -> int:
    cur.execute(
        f"""
        SELECT COUNT(*) FROM nss.notice n
         WHERE {NS.VISIBLE_TO_MEMBER_SQL}
           AND NOT EXISTS (SELECT 1 FROM nss.notice_seen s WHERE s.notice_pk = n.notice_pk AND s.sangha_sevi_pk = %(me)s::uuid)
        """, {**params, "me": me})
    return cur.fetchone()[0]


@router.get("/unseen-count", response_model=dict)
def unseen_count(conn=Depends(get_connection), user: UserContext = Depends(get_current_user)) -> dict:
    """The bell badge: notices addressed to me that I have not opened."""
    if user.sangha_sevi_pk is None:
        return {"unseen_count": 0}
    me = str(user.sangha_sevi_pk)
    with conn.cursor() as cur:
        return {"unseen_count": _unseen_count(cur, me, NS.audience_params(cur, me))}


@router.post("/seen", response_model=dict)
def mark_all_seen(conn=Depends(get_write_connection), user: UserContext = Depends(get_current_user)) -> dict:
    """Mark every notice addressed to me as seen (the list was opened)."""
    me = _member(user)
    with conn.cursor() as cur:
        params = {**NS.audience_params(cur, me), "me": me}
        cur.execute(
            f"""
            INSERT INTO nss.notice_seen (notice_pk, sangha_sevi_pk, created_by_sangha_sevi_pk)
            SELECT n.notice_pk, %(me)s::uuid, %(me)s::uuid FROM nss.notice n WHERE {NS.VISIBLE_TO_MEMBER_SQL}
            ON CONFLICT (notice_pk, sangha_sevi_pk) DO NOTHING
            """, params)
        marked = cur.rowcount
    return {"marked": marked, "unseen_count": 0}


# ── posting: reads ────────────────────────────────────────────────────────────────────

@router.get("/manage", response_model=dict)
def manage_list(
    status_filter: str | None = Query(None, alias="status", pattern="^(PUBLISHED|ARCHIVED)$"),
    q: str | None = Query(None, max_length=100),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    conn=Depends(get_connection),
    user: UserContext = Depends(_MANAGE),
) -> dict:
    """Every notice posted for an organization inside my admin scope (all statuses), with its audience."""
    with conn.cursor() as cur:
        allowed = actor_scope_org_pks(cur, user)
        where, params = ["n.is_active = TRUE"], {"limit": limit, "offset": offset}
        if allowed is not None:
            where.append("n.organization_pk = ANY(%(allowed)s::uuid[])")
            params["allowed"] = sorted(allowed)
        if status_filter:
            where.append("n.notice_status = %(st)s")
            params["st"] = status_filter
        if q and q.strip():
            where.append("(n.title ILIKE %(q)s OR n.notice_id ILIKE %(q)s)")
            params["q"] = f"%{q.strip()}%"
        clause = " AND ".join(where)
        cur.execute(f"SELECT COUNT(*) FROM nss.notice n WHERE {clause}", params)
        total = cur.fetchone()[0]
        cur.execute(_NOTICE_SELECT + f" WHERE {clause} ORDER BY n.is_pinned DESC, n.created_at DESC LIMIT %(limit)s OFFSET %(offset)s", params)
        items = _rows(cur)
        _attach_children(cur, items, with_targets=True)
    return {"items": [_public(n) for n in items], "total": total}


@router.get("/manage/reference", response_model=dict)
def manage_reference(conn=Depends(get_connection), user: UserContext = Depends(_MANAGE)) -> dict:
    """The organizations I may post for (my scope's own organizations of a postable type) and the limits."""
    with conn.cursor() as cur:
        roots = actor_scope_root_org_pks(cur, user)
        if roots is None:
            cur.execute("""
                SELECT o.organization_pk, o.organization_name, md.value_code FROM nss.organization o
                  JOIN nss.master_data md ON md.master_data_pk = o.organization_type_master_data_pk
                 WHERE md.value_code = 'KENDRA' AND o.is_active = TRUE ORDER BY o.organization_name""")
        elif not roots:
            return {"posting_organizations": [], "limits": _limits()}
        else:
            cur.execute("""
                SELECT o.organization_pk, o.organization_name, md.value_code FROM nss.organization o
                  JOIN nss.master_data md ON md.master_data_pk = o.organization_type_master_data_pk
                 WHERE o.organization_pk = ANY(%s::uuid[]) AND md.value_code = ANY(%s) AND o.is_active = TRUE
                 ORDER BY o.organization_name""", (sorted(roots), list(NS.POSTING_ORG_TYPES)))
        orgs = [{"organization_pk": r[0], "organization_name": r[1], "organization_type_code": r[2]} for r in cur.fetchall()]
    return {"posting_organizations": orgs, "limits": _limits()}


def _limits() -> dict:
    return {"max_links": NS.MAX_LINKS, "max_files": NS.MAX_FILES, "max_file_bytes": NS.MAX_FILE_BYTES,
            "file_types": sorted(NS.ALLOWED_FILE_TYPES), "max_title": NS.MAX_TITLE}


@router.get("/manage/organizations", response_model=list[dict])
def manage_audience_options(
    search: str | None = Query(None, max_length=100, description="Name / short code substring"),
    limit: int = Query(30, ge=1, le=100),
    conn=Depends(get_connection),
    user: UserContext = Depends(_MANAGE),
) -> list[dict]:
    """The organizations a notice can be addressed to: those inside my admin scope that hold members (Kendra, Anchalika / Zilla, Sakha)."""
    with conn.cursor() as cur:
        allowed = actor_scope_org_pks(cur, user)
        where, params = ["o.is_active = TRUE", "md.value_code = ANY(%(types)s)"], {"types": list(NS.POSTING_ORG_TYPES), "limit": limit}
        if allowed is not None:
            where.append("o.organization_pk = ANY(%(allowed)s::uuid[])")
            params["allowed"] = sorted(allowed)
        if search and search.strip():
            where.append("(o.organization_name ILIKE %(q)s OR o.short_code ILIKE %(q)s)")
            params["q"] = f"%{search.strip()}%"
        cur.execute(
            f"""
            SELECT o.organization_pk, o.organization_name, md.value_code
              FROM nss.organization o
              JOIN nss.master_data md ON md.master_data_pk = o.organization_type_master_data_pk
             WHERE {' AND '.join(where)}
             ORDER BY o.organization_name LIMIT %(limit)s
            """, params)
        return [{"organization_pk": r[0], "organization_name": r[1], "organization_type_code": r[2]} for r in cur.fetchall()]


@router.get("/{notice_pk}", response_model=S.NoticeOut)
def get_notice(notice_pk: UUID, conn=Depends(get_connection), user: UserContext = Depends(get_current_user)) -> dict:
    """One notice: for a member it reaches, or for a poster whose scope holds its organization."""
    with conn.cursor() as cur:
        notice = _load(cur, notice_pk)
        manager = _can_manage(cur, user, notice)
        if not manager and not NS.can_member_read(cur, notice_pk, user.sangha_sevi_pk):
            raise NS.not_found()        # a notice that does not reach me is the same as one that does not exist
        _attach_children(cur, [notice], with_targets=manager)
    return _public(notice)


@router.get("/{notice_pk}/attachments/{attachment_pk}", response_class=Response)
def download_attachment(notice_pk: UUID, attachment_pk: UUID, conn=Depends(get_connection),
                        user: UserContext = Depends(get_current_user)) -> Response:
    """One attached file, as a download (same reach as the notice itself)."""
    with conn.cursor() as cur:
        notice = _load(cur, notice_pk)
        if not _can_manage(cur, user, notice) and not NS.can_member_read(cur, notice_pk, user.sangha_sevi_pk):
            raise NS.not_found()
        cur.execute("SELECT file_name, content_type, file_data FROM nss.notice_attachment "
                    "WHERE notice_attachment_pk = %s AND notice_pk = %s AND is_active = TRUE", (str(attachment_pk), str(notice_pk)))
        row = cur.fetchone()
    if row is None:
        raise NS.not_found("File not found.")
    return Response(content=bytes(row[2]), media_type=row[1], headers={
        "Content-Disposition": f'attachment; filename="{NS.safe_download_name(row[0])}"',
        "Cache-Control": "no-store",
        "X-Content-Type-Options": "nosniff",
    })


@router.post("/{notice_pk}/seen", response_model=dict)
def mark_seen(notice_pk: UUID, conn=Depends(get_write_connection), user: UserContext = Depends(get_current_user)) -> dict:
    """I opened this notice."""
    me = _member(user)
    with conn.cursor() as cur:
        if not NS.can_member_read(cur, notice_pk, me):
            raise NS.not_found()
        cur.execute("INSERT INTO nss.notice_seen (notice_pk, sangha_sevi_pk, created_by_sangha_sevi_pk) VALUES (%s, %s, %s) "
                    "ON CONFLICT (notice_pk, sangha_sevi_pk) DO NOTHING", (str(notice_pk), me, me))
    return {"seen": True}


# ── posting: writes ───────────────────────────────────────────────────────────────────

def _insert_targets(cur, notice_pk, targets, actor) -> None:
    for t in targets:
        cur.execute("INSERT INTO nss.notice_target (notice_pk, organization_pk, include_sub_organizations, created_by_sangha_sevi_pk) "
                    "VALUES (%s, %s, %s, %s)", (str(notice_pk), str(t.organization_pk), t.include_sub_organizations, actor))


def _insert_links(cur, notice_pk, links: list[tuple[str, str]], actor) -> None:
    for i, (label, url) in enumerate(links):
        cur.execute("INSERT INTO nss.notice_link (notice_pk, link_label, link_url, display_order, created_by_sangha_sevi_pk) "
                    "VALUES (%s, %s, %s, %s, %s)", (str(notice_pk), label, url, i, actor))


def _soft_delete(cur, table: str, where: str, params: tuple, actor) -> None:
    cur.execute(f"UPDATE nss.{table} SET is_active = FALSE, deleted_at = NOW(), deleted_by_sangha_sevi_pk = %s, "
                f"updated_at = NOW(), updated_by_sangha_sevi_pk = %s WHERE {where} AND is_active = TRUE", (actor, actor, *params))


def _require_published(notice: dict) -> None:
    if notice["notice_status"] != "PUBLISHED":
        raise NS.invalid("This notice is archived: it can no longer be changed.")


@router.post("", response_model=S.NoticeOut, status_code=201)
def create_notice(body: S.NoticeCreate, conn=Depends(get_write_connection), user: UserContext = Depends(_MANAGE)) -> dict:
    """Post a notice for an organization in my scope, addressed to organizations in my scope."""
    actor = user.actor_pk
    with conn.cursor() as cur:
        require_org_in_scope(cur, user, body.organization_pk, "post notices")
        problem = NS.posting_organization_problem(cur, body.organization_pk) or NS.targets_problem(cur, user, body.targets)
        if problem:
            raise NS.invalid(problem)
        title = NS.clean_text(body.title, "The title", NS.MAX_TITLE)
        text = NS.clean_text(body.body, "The notice text")
        links = NS.check_links(body.links)
        notice_id = next_id(cur, "NOTICE", actor_pk=actor)
        cur.execute(
            """
            INSERT INTO nss.notice (notice_id, organization_pk, title, body, is_pinned, pinned_at, pinned_by_sangha_sevi_pk,
                                    created_by_sangha_sevi_pk)
            VALUES (%s, %s, %s, %s, %s, CASE WHEN %s THEN NOW() END, CASE WHEN %s THEN %s::uuid END, %s)
            RETURNING notice_pk
            """, (notice_id, str(body.organization_pk), title, text, body.is_pinned, body.is_pinned, body.is_pinned, actor, actor))
        notice_pk = cur.fetchone()[0]
        _insert_targets(cur, notice_pk, body.targets, actor)
        _insert_links(cur, notice_pk, links, actor)
        _audit(cur, user, "CREATE", notice_pk, f"Posted notice {notice_id}",
               {"targets": len(body.targets), "links": len(links), "pinned": body.is_pinned})
        # Email the notice to everyone it reaches whose notice emails are on (owner 2026-12-29; queued, sent in the background)
        email_outbox.enqueue_notice(cur, notice_pk, actor_sangha_sevi_pk=actor)
        notice = _load(cur, notice_pk)
        _attach_children(cur, [notice], with_targets=True)
    return _public(notice)


@router.patch("/{notice_pk}", response_model=S.NoticeOut)
def change_notice(notice_pk: UUID, body: S.NoticeChange, conn=Depends(get_write_connection),
                  user: UserContext = Depends(_MANAGE)) -> dict:
    """Edit a published notice. Targets and links that are sent replace the old ones."""
    actor = user.actor_pk
    with conn.cursor() as cur:
        notice = _load(cur, notice_pk)
        _require_poster(cur, user, notice)
        _require_published(notice)
        sets, params = [], []
        if body.title is not None:
            sets.append("title = %s"); params.append(NS.clean_text(body.title, "The title", NS.MAX_TITLE))
        if body.body is not None:
            sets.append("body = %s"); params.append(NS.clean_text(body.body, "The notice text"))
        links = NS.check_links(body.links) if body.links is not None else None
        if body.targets is not None:
            problem = NS.targets_problem(cur, user, body.targets)
            if problem:
                raise NS.invalid(problem)
            _soft_delete(cur, "notice_target", "notice_pk = %s", (str(notice_pk),), actor)
            _insert_targets(cur, notice_pk, body.targets, actor)
        if links is not None:
            _soft_delete(cur, "notice_link", "notice_pk = %s", (str(notice_pk),), actor)
            _insert_links(cur, notice_pk, links, actor)
        sets += ["updated_at = NOW()", "updated_by_sangha_sevi_pk = %s"]
        params += [actor, str(notice_pk)]
        cur.execute(f"UPDATE nss.notice SET {', '.join(sets)} WHERE notice_pk = %s", params)
        if body.targets is not None:
            # New audiences get the email too; anyone already emailed about this notice is not emailed again.
            email_outbox.enqueue_notice(cur, notice_pk, actor_sangha_sevi_pk=actor)
        _audit(cur, user, "UPDATE", notice_pk, f"Edited notice {notice['notice_id']}",
               {"title": body.title is not None, "body": body.body is not None,
                "targets": body.targets is not None, "links": body.links is not None})
        notice = _load(cur, notice_pk)
        _attach_children(cur, [notice], with_targets=True)
    return _public(notice)


def _pin(notice_pk: UUID, pinned: bool, conn, user: UserContext) -> dict:
    actor = user.actor_pk
    with conn.cursor() as cur:
        notice = _load(cur, notice_pk)
        _require_poster(cur, user, notice)
        _require_published(notice)
        cur.execute(
            "UPDATE nss.notice SET is_pinned = %s, pinned_at = CASE WHEN %s THEN NOW() END, "
            "pinned_by_sangha_sevi_pk = CASE WHEN %s THEN %s::uuid END, updated_at = NOW(), updated_by_sangha_sevi_pk = %s "
            "WHERE notice_pk = %s", (pinned, pinned, pinned, actor, actor, str(notice_pk)))
        _audit(cur, user, "UPDATE", notice_pk, f"{'Pinned' if pinned else 'Unpinned'} notice {notice['notice_id']}")
        notice = _load(cur, notice_pk)
        _attach_children(cur, [notice], with_targets=True)
    return _public(notice)


@router.post("/{notice_pk}/pin", response_model=S.NoticeOut)
def pin_notice(notice_pk: UUID, conn=Depends(get_write_connection), user: UserContext = Depends(_MANAGE)) -> dict:
    return _pin(notice_pk, True, conn, user)


@router.post("/{notice_pk}/unpin", response_model=S.NoticeOut)
def unpin_notice(notice_pk: UUID, conn=Depends(get_write_connection), user: UserContext = Depends(_MANAGE)) -> dict:
    return _pin(notice_pk, False, conn, user)


@router.post("/{notice_pk}/archive", response_model=S.NoticeOut)
def archive_notice(notice_pk: UUID, body: S.ArchiveIn, conn=Depends(get_write_connection),
                   user: UserContext = Depends(_MANAGE)) -> dict:
    """Archive: hidden from members, kept for the record. Final."""
    actor = user.actor_pk
    with conn.cursor() as cur:
        notice = _load(cur, notice_pk)
        _require_poster(cur, user, notice)
        _require_published(notice)
        cur.execute(
            "UPDATE nss.notice SET notice_status = 'ARCHIVED', archived_at = NOW(), archived_by_sangha_sevi_pk = %s, "
            "archive_reason = %s, is_pinned = FALSE, pinned_at = NULL, pinned_by_sangha_sevi_pk = NULL, "
            "updated_at = NOW(), updated_by_sangha_sevi_pk = %s WHERE notice_pk = %s",
            (actor, (body.reason or "").strip() or None, actor, str(notice_pk)))
        _audit(cur, user, "UPDATE", notice_pk, f"Archived notice {notice['notice_id']}", {"reason": (body.reason or "").strip() or None})
        notice = _load(cur, notice_pk)
        _attach_children(cur, [notice], with_targets=True)
    return _public(notice)


@router.post("/{notice_pk}/attachments", response_model=S.AttachmentOut, status_code=201)
def add_attachment(notice_pk: UUID, body: S.AttachmentIn, conn=Depends(get_write_connection),
                   user: UserContext = Depends(_MANAGE)) -> dict:
    """Attach a small file (PDF / PNG / JPEG, at most 2 MB; at most 5 per notice)."""
    actor = user.actor_pk
    with conn.cursor() as cur:
        notice = _load(cur, notice_pk)
        _require_poster(cur, user, notice)
        _require_published(notice)
        name, ctype, raw = NS.decode_file(body.file_name, body.content_type, body.data_base64)
        cur.execute("SELECT COUNT(*) FROM nss.notice_attachment WHERE notice_pk = %s AND is_active = TRUE", (str(notice_pk),))
        if cur.fetchone()[0] >= NS.MAX_FILES:
            raise NS.invalid(f"A notice can carry at most {NS.MAX_FILES} files.")
        cur.execute(
            "INSERT INTO nss.notice_attachment (notice_pk, file_name, content_type, file_size_bytes, file_data, created_by_sangha_sevi_pk) "
            "VALUES (%s, %s, %s, %s, %s, %s) RETURNING notice_attachment_pk",
            (str(notice_pk), name, ctype, len(raw), raw, actor))
        apk = cur.fetchone()[0]
        _audit(cur, user, "UPDATE", notice_pk, f"Attached a file to notice {notice['notice_id']}",
               {"file_name": name, "content_type": ctype, "bytes": len(raw)})
    return {"notice_attachment_pk": apk, "file_name": name, "content_type": ctype, "file_size_bytes": len(raw)}


@router.delete("/{notice_pk}/attachments/{attachment_pk}", status_code=204)
def remove_attachment(notice_pk: UUID, attachment_pk: UUID, conn=Depends(get_write_connection),
                      user: UserContext = Depends(_MANAGE)) -> Response:
    """Take a file off a published notice (soft: the row stays)."""
    actor = user.actor_pk
    with conn.cursor() as cur:
        notice = _load(cur, notice_pk)
        _require_poster(cur, user, notice)
        _require_published(notice)
        cur.execute("SELECT 1 FROM nss.notice_attachment WHERE notice_attachment_pk = %s AND notice_pk = %s AND is_active = TRUE",
                    (str(attachment_pk), str(notice_pk)))
        if cur.fetchone() is None:
            raise NS.not_found("File not found.")
        _soft_delete(cur, "notice_attachment", "notice_attachment_pk = %s", (str(attachment_pk),), actor)
        _audit(cur, user, "UPDATE", notice_pk, f"Removed a file from notice {notice['notice_id']}")
    return Response(status_code=204)
