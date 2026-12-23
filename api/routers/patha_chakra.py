"""
NSS ERP — Patha Chakra router: apply, accept, Parichalak decision, members (owner 20-12-2026; ORG-BR-110..120, APPROVED).

All rules are in api/services/patha_chakra_service.py; this is a thin layer. Login only - authority inside is the member himself, the
application's starter, the live PARICHALAK seat, the Patha Chakra's own seats (President / Secretary) or the NSS ERP Administrator;
no module permission stands in. Every request first records the automatic steps (svc.catch_up), so every route - reads too - runs on
the write connection.

  GET  /api/v1/patha-chakra/my                                  the caller's membership, invitations, applications, Parichalak flag
  GET  /api/v1/patha-chakra/member-lookup?sangha_sevi_id=        name a member by his exact Sangha Sevi ID
  POST /api/v1/patha-chakra/applications                        start one (a member for himself, or the NSS ERP Administrator)
  GET  /api/v1/patha-chakra/applications                        the applications the caller may see
  GET  /api/v1/patha-chakra/applications/{pk}                   one, with its members and its history
  PATCH /api/v1/patha-chakra/applications/{pk}                  change it (before sending, or after a rejection: round + 1)
  POST /api/v1/patha-chakra/applications/{pk}/answer            a named member accepts / declines
  POST /api/v1/patha-chakra/applications/{pk}/send              the starter sends it to the Parichalak (>= 3 accepted)
  POST /api/v1/patha-chakra/applications/{pk}/withdraw          the starter withdraws it
  POST /api/v1/patha-chakra/applications/{pk}/decide            the Parichalak approves / rejects (with a reason)
  GET  /api/v1/patha-chakra/{org_pk}                            the Patha Chakra, its members and its history
  POST /api/v1/patha-chakra/{org_pk}/members                    its President / Secretary (or the NSS ERP Administrator) invites a member
  POST /api/v1/patha-chakra/{org_pk}/reactivation               its President / Secretary (or the NSS ERP Administrator) asks to reactivate
  POST /api/v1/patha-chakra/members/{pk}/answer                 an invited member accepts / declines
  POST /api/v1/patha-chakra/members/{pk}/leave                  a member leaves
  POST /api/v1/patha-chakra/members/{pk}/remove                 its President removes a member, with a reason
"""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status

from api.dependencies.auth import get_current_user, get_write_connection
from api.helpers import log_audit, next_id
from api.schemas import patha_chakra as S
from api.services import patha_chakra_service as svc
from api.services.rbac_service import UserContext

router = APIRouter(prefix="/api/v1/patha-chakra", tags=["patha-chakra"])


def _invalid(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=detail)


def _forbidden(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=detail)


def _audit(cur, user: UserContext, action: str, table: str, pk, summary: str, detail: dict | None = None) -> None:
    log_audit(cur, action=action, table_name=table, record_pk=str(pk), actor_pk=user.actor_pk,
              actor_user_account_pk=str(user.user_account_pk), module="patha_chakra", summary=summary, detail=detail)


# ── read helpers ─────────────────────────────────────────────────────────

def _history(cur, *, application_pk=None, organization_pk=None) -> list[dict]:
    if organization_pk:
        where, params = ("(h.organization_pk = %s OR h.patha_chakra_application_pk IN "
                         "(SELECT patha_chakra_application_pk FROM nss.patha_chakra_application WHERE organization_pk = %s))",
                         (str(organization_pk), str(organization_pk)))
    else:
        where, params = "h.patha_chakra_application_pk = %s", (str(application_pk),)
    cur.execute(
        f"""
        SELECT h.event_code, h.event_at, h.round_no,
               concat_ws(' ', ap.first_name, ap.last_name), concat_ws(' ', mp.first_name, mp.last_name), h.remarks
          FROM nss.patha_chakra_history h
          LEFT JOIN nss.sangha_sevi a ON a.sangha_sevi_pk = h.acted_by_sangha_sevi_pk
          LEFT JOIN nss.person ap ON ap.person_pk = a.person_pk
          LEFT JOIN nss.sangha_sevi m ON m.sangha_sevi_pk = h.member_sangha_sevi_pk
          LEFT JOIN nss.person mp ON mp.person_pk = m.person_pk
         WHERE {where}
         ORDER BY h.event_at, h.created_at
        """,
        params,
    )
    keys = ("event_code", "event_at", "round_no", "acted_by_name", "member_name", "remarks")
    return [{k: (v or None) if k in ("acted_by_name", "member_name") else v for k, v in zip(keys, r)} for r in cur.fetchall()]


def _named(cur, application_pk) -> list[dict]:
    cur.execute(
        """
        SELECT am.sangha_sevi_pk, ss.sangha_sevi_id, concat_ws(' ', p.first_name, p.middle_name, p.last_name), o.organization_name,
               am.answer, am.round_no_added, am.answered_at
          FROM nss.patha_chakra_application_member am
          JOIN nss.sangha_sevi ss ON ss.sangha_sevi_pk = am.sangha_sevi_pk
          JOIN nss.person p ON p.person_pk = ss.person_pk
          LEFT JOIN nss.organization o ON o.organization_pk = ss.organization_pk
         WHERE am.patha_chakra_application_pk = %s AND am.is_active
         ORDER BY am.round_no_added, p.first_name
        """,
        (str(application_pk),),
    )
    keys = ("sangha_sevi_pk", "sangha_sevi_id", "name", "sakha_name", "answer", "round_no_added", "answered_at")
    return [dict(zip(keys, r)) for r in cur.fetchall()]


def _can_see_application(cur, user: UserContext, app: dict, answers: dict[str, str]) -> bool:
    return (svc.is_starter(app, user) or str(user.sangha_sevi_pk or "") in answers or user.is_super_admin()
            or (app["application_status"] != "AWAITING_ACCEPTANCE" and svc.is_parichalak(cur, user)))


def _application(cur, user: UserContext, application_pk, *, detail: bool = True) -> dict:
    app = svc.application_row(cur, application_pk)
    answers = svc.named_answers(cur, application_pk)
    if not _can_see_application(cur, user, app, answers):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patha Chakra application not found.")
    cur.execute(
        """SELECT d.district_name, s.state_name, concat_ws(' ', p.first_name, p.last_name)
             FROM nss.patha_chakra_application a
             LEFT JOIN nss.district d ON d.district_pk = a.district_pk
             LEFT JOIN nss.state s ON s.state_pk = a.state_pk
             LEFT JOIN nss.sangha_sevi ss ON ss.sangha_sevi_pk = a.applicant_sangha_sevi_pk
             LEFT JOIN nss.person p ON p.person_pk = ss.person_pk
            WHERE a.patha_chakra_application_pk = %s""", (str(application_pk),))
    district, state, applicant = cur.fetchone()
    starter, st = svc.is_starter(app, user), app["application_status"]
    out = {**app, "district_name": district, "state_name": state, "applicant_name": applicant or None,
           "accepted_count": sum(1 for a in answers.values() if a == "ACCEPTED"),
           "can_change": starter and st in svc.EDITABLE_APPLICATION and app["application_kind"] == "FOUNDING",
           "can_send": starter and st == "AWAITING_ACCEPTANCE" and svc.send_problem(answers) is None,
           "can_withdraw": starter and st in svc.OPEN_APPLICATION,
           "can_decide": st == "SENT" and svc.is_parichalak(cur, user),
           "my_answer": answers.get(str(user.sangha_sevi_pk or ""))}
    if detail:
        out["members"] = _named(cur, application_pk)
        out["history"] = _history(cur, application_pk=application_pk)
    return out


def _members(cur, organization_pk) -> list[dict]:
    cur.execute(
        f"""
        SELECT m.patha_chakra_member_pk, m.sangha_sevi_pk, ss.sangha_sevi_id, concat_ws(' ', p.first_name, p.middle_name, p.last_name),
               o.organization_name, m.member_status, m.joined_on, m.ended_on, m.end_reason,
               (SELECT s.position_code FROM ({svc.seat_service.sits_on_sql()}) s
                  JOIN nss.body_master bm ON bm.body_master_pk = s.body_master_pk AND bm.organization_pk = m.organization_pk
                  JOIN nss.body_type_master bt ON bt.body_type_master_pk = bm.body_type_master_pk AND bt.body_type_code = %s
                 WHERE s.sangha_sevi_pk = m.sangha_sevi_pk LIMIT 1)
          FROM nss.patha_chakra_member m
          JOIN nss.sangha_sevi ss ON ss.sangha_sevi_pk = m.sangha_sevi_pk
          JOIN nss.person p ON p.person_pk = ss.person_pk
          LEFT JOIN nss.organization o ON o.organization_pk = ss.organization_pk
         WHERE m.organization_pk = %s AND m.is_active
         ORDER BY (m.member_status = 'ACTIVE') DESC, (m.member_status = 'INVITED') DESC, p.first_name
        """,
        (svc.PC_BODY_TYPE, str(organization_pk)),
    )
    keys = ("patha_chakra_member_pk", "sangha_sevi_pk", "sangha_sevi_id", "name", "sakha_name", "member_status", "joined_on",
            "ended_on", "end_reason", "position_code")
    return [dict(zip(keys, r)) for r in cur.fetchall()]


def _open_reactivation(cur, organization_pk):
    cur.execute("SELECT patha_chakra_application_pk FROM nss.patha_chakra_application WHERE organization_pk = %s "
                "AND application_kind = 'REACTIVATION' AND application_status IN ('SENT', 'REJECTED') AND is_active LIMIT 1",
                (str(organization_pk),))
    row = cur.fetchone()
    return row[0] if row else None


def _patha_chakra(cur, user: UserContext, organization_pk) -> dict:
    pc = svc.patha_chakra_row(cur, organization_pk)
    members = _members(cur, organization_pk)
    mine = [m for m in members if str(m["sangha_sevi_pk"]) == str(user.sangha_sevi_pk or "")]
    positions = svc.office_positions(cur, user, organization_pk)
    if not (mine or positions or user.is_super_admin() or svc.is_parichalak(cur, user)):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patha Chakra not found.")
    can_add = svc.can_add_members(cur, user, organization_pk)
    reopen = _open_reactivation(cur, organization_pk)
    return {**pc, "active_member_count": svc.active_member_count(cur, organization_pk), "members": members,
            "my_positions": sorted(positions), "can_add_members": can_add,
            "can_remove_members": svc.can_remove_members(cur, user, organization_pk),
            "can_ask_reactivation": can_add and pc["status_code"] == "INACTIVE" and reopen is None,
            "open_reactivation_pk": reopen, "history": _history(cur, organization_pk=organization_pk)}


# ═══════════════════════════════════════════════════════════════════════
# The caller's own place
# ═══════════════════════════════════════════════════════════════════════

@router.get("/my", response_model=S.MyPathaChakra)
def my_patha_chakra(user: UserContext = Depends(get_current_user), conn=Depends(get_write_connection)):
    with conn.cursor() as cur:
        svc.catch_up(cur)
        out: dict = {"is_parichalak": svc.is_parichalak(cur, user), "can_start_as_admin": svc.can_start_as_admin(user)}
        me = str(user.sangha_sevi_pk) if user.sangha_sevi_pk else None
        if me:
            cur.execute("SELECT patha_chakra_member_pk, organization_pk, member_status FROM nss.patha_chakra_member "
                        "WHERE sangha_sevi_pk = %s AND member_status IN ('INVITED', 'ACTIVE') AND is_active", (me,))
            for member_pk, org_pk, st in cur.fetchall():
                if st == "ACTIVE":
                    out["patha_chakra"] = _patha_chakra(cur, user, org_pk)
                    out["membership"] = next(m for m in out["patha_chakra"]["members"] if str(m["patha_chakra_member_pk"]) == str(member_pk))
                else:
                    pc = svc.patha_chakra_row(cur, org_pk)
                    out["invitations"] = [{"patha_chakra_member_pk": str(member_pk), "organization_pk": str(org_pk),
                                           "organization_name": pc["organization_name"]}]
            facts = svc.member_facts(cur, [me]).get(me)
            out["apply_problem"] = svc.member_problem(facts)
            out["can_apply"] = out["apply_problem"] is None
        else:
            out["apply_problem"] = "Only a Sangha Sevi can apply for a Patha Chakra."
        cur.execute(
            """SELECT DISTINCT a.patha_chakra_application_pk, a.created_at FROM nss.patha_chakra_application a
                 LEFT JOIN nss.patha_chakra_application_member am ON am.patha_chakra_application_pk = a.patha_chakra_application_pk AND am.is_active
                WHERE a.is_active AND (a.started_by_user_account_pk = %s OR a.applicant_sangha_sevi_pk = %s OR am.sangha_sevi_pk = %s)
                ORDER BY a.created_at DESC""",
            (str(user.user_account_pk), me, me),
        )
        out["applications"] = [_application(cur, user, r[0], detail=False) for r in cur.fetchall()]
        if out["is_parichalak"]:
            cur.execute("SELECT COUNT(*) FROM nss.patha_chakra_application WHERE application_status = 'SENT' AND is_active")
            out["awaiting_my_decision"] = cur.fetchone()[0]
        return out


@router.get("/member-lookup", response_model=S.MemberLookup)
def member_lookup(sangha_sevi_id: str = Query(..., min_length=1, max_length=30), user: UserContext = Depends(get_current_user),
                  conn=Depends(get_write_connection)):
    """Name a member by his exact Sangha Sevi ID (no browsing of members); says why he cannot be named, if so."""
    with conn.cursor() as cur:
        svc.catch_up(cur)
        found = svc.find_by_sangha_sevi_id(cur, sangha_sevi_id)
        if not found:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No active Sangha Sevi with that ID.")
        return found


@router.get("/member-search", response_model=list[S.MemberLookup])
def member_search(q: str = Query(..., min_length=3, max_length=60), user: UserContext = Depends(get_current_user),
                  conn=Depends(get_write_connection)):
    """Find members to name by NAME (owner 2026-12-23): at least 3 letters, at most 10 results, each with his Sakha and - if he cannot
    be named - why. A Sangha Sevi ID typed here still finds that one member."""
    if not user.sangha_sevi_pk and not svc.can_start_as_admin(user):
        raise _forbidden("Only a Sangha Sevi, or the NSS ERP Administrator, can name members.")
    with conn.cursor() as cur:
        svc.catch_up(cur)
        return svc.search_by_name(cur, q)

# ═══════════════════════════════════════════════════════════════════════
# Applications
# ═══════════════════════════════════════════════════════════════════════

@router.post("/applications", response_model=S.ApplicationResponse, status_code=status.HTTP_201_CREATED)
def create_application(body: S.ApplicationCreate, user: UserContext = Depends(get_current_user), conn=Depends(get_write_connection)):
    with conn.cursor() as cur:
        svc.catch_up(cur)
        as_admin = svc.can_start_as_admin(user)
        me = str(user.sangha_sevi_pk) if user.sangha_sevi_pk else None
        if not as_admin and not me:
            raise _forbidden("Only a Sangha Sevi, or the NSS ERP Administrator, can start a Patha Chakra.")
        problem = svc.area_problem(body.country_pk, body.state_pk, body.district_pk)
        if problem:
            raise _invalid(problem)
        include_me = bool(me) and (not as_admin or body.include_myself)
        others = {str(p) for p in body.member_sangha_sevi_pks} - ({me} if me else set())
        named = others | ({me} if include_me else set())
        if len(named) < svc.MIN_MEMBERS:
            raise _invalid(f"Name at least {svc.MIN_MEMBERS} members (counting yourself if you are one).")
        svc.require_members_ok(cur, named)
        app_id = next_id(cur, "PATHA_CHAKRA_APPLICATION", actor_pk=user.actor_pk)
        cur.execute(
            """
            INSERT INTO nss.patha_chakra_application (application_id, proposed_name, country_pk, state_pk, district_pk,
                                                      applicant_sangha_sevi_pk, started_by_user_account_pk, started_by_admin,
                                                      created_by_sangha_sevi_pk)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING patha_chakra_application_pk
            """,
            (app_id, body.proposed_name.strip(), str(body.country_pk), str(body.state_pk), str(body.district_pk),
             me if include_me else None, str(user.user_account_pk), as_admin, user.actor_pk),
        )
        pk = cur.fetchone()[0]
        svc.history(cur, "APPLICATION_MADE", application_pk=pk, round_no=1, actor=user.actor_pk, remarks=body.proposed_name.strip())
        svc.name_members(cur, pk, named, round_no=1, actor=user.actor_pk, accepted={me} if include_me else set())
        _audit(cur, user, "CREATE", "patha_chakra_application", pk, f"Applied for Patha Chakra {body.proposed_name.strip()} ({app_id})",
               {"members": len(named)})
        return _application(cur, user, pk)


@router.get("/applications", response_model=S.ApplicationListResponse)
def list_applications(status_filter: str | None = Query(None, alias="status"), user: UserContext = Depends(get_current_user),
                      conn=Depends(get_write_connection)):
    with conn.cursor() as cur:
        svc.catch_up(cur)
        where, params = ["a.is_active"], []
        if status_filter:
            where.append("a.application_status = %s"); params.append(status_filter)
        cur.execute(f"SELECT a.patha_chakra_application_pk FROM nss.patha_chakra_application a WHERE {' AND '.join(where)} "
                    "ORDER BY a.created_at DESC", params)
        items = []
        for (pk,) in cur.fetchall():
            app = svc.application_row(cur, pk)
            if _can_see_application(cur, user, app, svc.named_answers(cur, pk)):
                items.append(_application(cur, user, pk, detail=False))
        return {"items": items, "total": len(items)}


@router.get("/applications/{application_pk}", response_model=S.ApplicationResponse)
def get_application(application_pk: UUID, user: UserContext = Depends(get_current_user), conn=Depends(get_write_connection)):
    with conn.cursor() as cur:
        svc.catch_up(cur)
        return _application(cur, user, application_pk)


@router.patch("/applications/{application_pk}", response_model=S.ApplicationResponse)
def change_application(application_pk: UUID, body: S.ApplicationChange, user: UserContext = Depends(get_current_user),
                       conn=Depends(get_write_connection)):
    """Before it is sent, or after a rejection (then a new round: round + 1, status back to AWAITING_ACCEPTANCE, ORG-BR-113)."""
    with conn.cursor() as cur:
        svc.catch_up(cur)
        app = svc.application_row(cur, application_pk, lock=True)
        if not svc.is_starter(app, user):
            raise _forbidden("Only whoever started this application can change it.")
        if app["application_kind"] != "FOUNDING" or app["application_status"] not in svc.EDITABLE_APPLICATION:
            raise _invalid("This application can no longer be changed.")
        values: dict = {}
        if body.proposed_name is not None:
            values["proposed_name"] = body.proposed_name.strip()
        for col in ("country_pk", "state_pk", "district_pk"):
            if getattr(body, col) is not None:
                values[col] = str(getattr(body, col))
        area = {c: values.get(c, app[c]) for c in ("country_pk", "state_pk", "district_pk")}
        problem = svc.area_problem(area["country_pk"], area["state_pk"], area["district_pk"])
        if problem:
            raise _invalid(problem)
        answers = svc.named_answers(cur, application_pk)
        add = {str(p) for p in body.add_member_sangha_sevi_pks} - set(answers)
        take_off = {str(p) for p in body.take_off_member_sangha_sevi_pks} & {k for k, v in answers.items() if v != "TAKEN_OFF"}
        if str(app["applicant_sangha_sevi_pk"] or "") in take_off:
            raise _invalid("You cannot take yourself off your own application; withdraw it instead.")
        if not (values or add or take_off):
            raise _invalid("Nothing to change.")
        svc.require_members_ok(cur, add)
        new_round = app["round_no"] + (1 if app["application_status"] == "REJECTED" else 0)
        if new_round != app["round_no"]:
            values.update({"round_no": new_round, "application_status": "AWAITING_ACCEPTANCE", "decided_at": None})
        if values:
            sets = ", ".join(f"{c} = %s" for c in values)
            cur.execute(f"UPDATE nss.patha_chakra_application SET {sets}, updated_at = now(), updated_by_sangha_sevi_pk = %s "
                        "WHERE patha_chakra_application_pk = %s", (*values.values(), user.actor_pk, str(application_pk)))
        for pk in sorted(take_off):
            cur.execute("UPDATE nss.patha_chakra_application_member SET answer = 'TAKEN_OFF', answered_at = now(), updated_at = now() "
                        "WHERE patha_chakra_application_pk = %s AND sangha_sevi_pk = %s AND is_active", (str(application_pk), pk))
            svc.history(cur, "MEMBER_TAKEN_OFF", application_pk=application_pk, round_no=new_round, actor=user.actor_pk, member=pk)
        svc.name_members(cur, application_pk, add, round_no=new_round, actor=user.actor_pk)
        svc.history(cur, "CHANGED", application_pk=application_pk, round_no=new_round, actor=user.actor_pk,
                    remarks=", ".join(sorted(k for k in values if k not in ("round_no", "application_status", "decided_at"))) or None)
        _audit(cur, user, "UPDATE", "patha_chakra_application", application_pk, f"Changed Patha Chakra application {app['application_id']}",
               {"round": new_round, "added": len(add), "taken_off": len(take_off)})
        return _application(cur, user, application_pk)


@router.post("/applications/{application_pk}/answer", response_model=S.ApplicationResponse)
def answer_application(application_pk: UUID, body: S.Answer, user: UserContext = Depends(get_current_user),
                       conn=Depends(get_write_connection)):
    with conn.cursor() as cur:
        svc.catch_up(cur)
        app = svc.application_row(cur, application_pk, lock=True)
        me = str(user.sangha_sevi_pk or "")
        answers = svc.named_answers(cur, application_pk)
        if answers.get(me) != "INVITED":
            raise _invalid("You have no open invitation on this application.")
        if app["application_status"] not in svc.EDITABLE_APPLICATION:
            raise _invalid("This application is no longer waiting for answers.")
        if body.accept:
            svc.require_members_ok(cur, [me])
        answer = "ACCEPTED" if body.accept else "DECLINED"
        cur.execute("UPDATE nss.patha_chakra_application_member SET answer = %s, answered_at = now(), updated_at = now(), "
                    "updated_by_sangha_sevi_pk = %s WHERE patha_chakra_application_pk = %s AND sangha_sevi_pk = %s AND is_active",
                    (answer, me, str(application_pk), me))
        svc.history(cur, "MEMBER_ACCEPTED" if body.accept else "MEMBER_DECLINED", application_pk=application_pk,
                    round_no=app["round_no"], actor=me, member=me)
        return _application(cur, user, application_pk)


@router.post("/applications/{application_pk}/send", response_model=S.ApplicationResponse)
def send_application(application_pk: UUID, user: UserContext = Depends(get_current_user), conn=Depends(get_write_connection)):
    with conn.cursor() as cur:
        svc.catch_up(cur)
        app = svc.application_row(cur, application_pk, lock=True)
        if not svc.is_starter(app, user):
            raise _forbidden("Only whoever started this application can send it.")
        if app["application_status"] != "AWAITING_ACCEPTANCE":
            raise _invalid("This application is not waiting to be sent.")
        answers = svc.named_answers(cur, application_pk)
        problem = svc.send_problem(answers)
        if problem:
            raise _invalid(problem)
        svc.require_members_ok(cur, [k for k, v in answers.items() if v == "ACCEPTED"])
        cur.execute("UPDATE nss.patha_chakra_application SET application_status = 'SENT', sent_at = now(), updated_at = now(), "
                    "updated_by_sangha_sevi_pk = %s WHERE patha_chakra_application_pk = %s", (user.actor_pk, str(application_pk)))
        svc.history(cur, "SENT" if app["round_no"] == 1 else "SENT_AGAIN", application_pk=application_pk, round_no=app["round_no"],
                    actor=user.actor_pk)
        _audit(cur, user, "STATUS_CHANGE", "patha_chakra_application", application_pk,
               f"Sent Patha Chakra application {app['application_id']} to the Parichalak", {"round": app["round_no"]})
        return _application(cur, user, application_pk)


@router.post("/applications/{application_pk}/withdraw", response_model=S.ApplicationResponse)
def withdraw_application(application_pk: UUID, body: S.Reason, user: UserContext = Depends(get_current_user),
                         conn=Depends(get_write_connection)):
    with conn.cursor() as cur:
        svc.catch_up(cur)
        app = svc.application_row(cur, application_pk, lock=True)
        if not svc.is_starter(app, user):
            raise _forbidden("Only whoever started this application can withdraw it.")
        if app["application_status"] not in svc.OPEN_APPLICATION:
            raise _invalid("This application can no longer be withdrawn.")
        cur.execute("UPDATE nss.patha_chakra_application SET application_status = 'WITHDRAWN', decided_at = NULL, updated_at = now(), "
                    "updated_by_sangha_sevi_pk = %s WHERE patha_chakra_application_pk = %s", (user.actor_pk, str(application_pk)))
        svc.history(cur, "WITHDRAWN", application_pk=application_pk, organization_pk=app["organization_pk"], round_no=app["round_no"],
                    actor=user.actor_pk, remarks=(body.remarks or "").strip() or None)
        _audit(cur, user, "STATUS_CHANGE", "patha_chakra_application", application_pk, f"Withdrew {app['application_id']}")
        return _application(cur, user, application_pk)


@router.post("/applications/{application_pk}/decide", response_model=S.ApplicationResponse)
def decide_application(application_pk: UUID, body: S.Decision, user: UserContext = Depends(get_current_user),
                       conn=Depends(get_write_connection)):
    """The Parichalak - the live seat, substantive or acting; no permission or administrator stands in (ORG-BR-113)."""
    with conn.cursor() as cur:
        svc.catch_up(cur)
        if not svc.is_parichalak(cur, user):
            raise _forbidden("Only the Parichalak decides a Patha Chakra application.")
        app = svc.application_row(cur, application_pk, lock=True)
        if app["application_status"] != "SENT":
            raise _invalid("This application is not waiting for a decision.")
        remarks = (body.remarks or "").strip() or None
        reactivation = app["application_kind"] == "REACTIVATION"
        if not body.approve:
            if not remarks:
                raise _invalid("Say why the application is rejected.")
            cur.execute("UPDATE nss.patha_chakra_application SET application_status = 'REJECTED', decided_at = now(), decided_by_person_pk = %s, "
                        "decision_remarks = %s, updated_at = now() WHERE patha_chakra_application_pk = %s",
                        (str(user.person_pk), remarks, str(application_pk)))
            svc.history(cur, "REACTIVATION_REJECTED" if reactivation else "REJECTED", application_pk=application_pk,
                        organization_pk=app["organization_pk"], round_no=app["round_no"], actor=user.actor_pk, remarks=remarks)
            _audit(cur, user, "REJECT", "patha_chakra_application", application_pk, f"Rejected {app['application_id']}", {"reason": remarks})
            return _application(cur, user, application_pk)
        if reactivation:
            org = app["organization_pk"]
            count = svc.active_member_count(cur, org)
            if count < svc.MIN_MEMBERS:
                raise _invalid(f"The Patha Chakra has {count} valid member(s); it needs at least {svc.MIN_MEMBERS} to be reactivated.")
            cur.execute("UPDATE nss.organization SET status_master_data_pk = %s, updated_at = now() WHERE organization_pk = %s",
                        (svc.organization_status_pk(cur, "ACTIVE"), str(org)))
            event = "REACTIVATED"
        else:
            answers = svc.named_answers(cur, application_pk)
            accepted = [k for k, v in answers.items() if v == "ACCEPTED"]
            problem = svc.send_problem(answers)
            if problem:
                raise _invalid(problem)
            svc.require_members_ok(cur, accepted)                       # ORG-BR-112: every member valid again at approval
            org = svc.create_patha_chakra(cur, app, actor=user.actor_pk)
            for pk in sorted(accepted):
                svc.make_member_active(cur, org, pk, source_application_pk=application_pk, actor=user.actor_pk)
            event = "APPROVED"
        cur.execute("UPDATE nss.patha_chakra_application SET application_status = 'APPROVED', organization_pk = %s, decided_at = now(), "
                    "decided_by_person_pk = %s, decision_remarks = %s, updated_at = now() WHERE patha_chakra_application_pk = %s",
                    (str(org), str(user.person_pk), remarks, str(application_pk)))
        svc.history(cur, event, application_pk=application_pk, organization_pk=org, round_no=app["round_no"], actor=user.actor_pk,
                    remarks=remarks)
        _audit(cur, user, "APPROVE", "patha_chakra_application", application_pk, f"Approved {app['application_id']}",
               {"organization_pk": str(org), "kind": app["application_kind"]})
        return _application(cur, user, application_pk)


# ═══════════════════════════════════════════════════════════════════════
# The Patha Chakra and its members
# ═══════════════════════════════════════════════════════════════════════

@router.get("/{organization_pk}", response_model=S.PathaChakraResponse)
def get_patha_chakra(organization_pk: UUID, user: UserContext = Depends(get_current_user), conn=Depends(get_write_connection)):
    with conn.cursor() as cur:
        svc.catch_up(cur)
        return _patha_chakra(cur, user, organization_pk)


@router.post("/{organization_pk}/members", response_model=S.PathaChakraResponse, status_code=status.HTTP_201_CREATED)
def add_member(organization_pk: UUID, body: S.MemberAdd, user: UserContext = Depends(get_current_user),
               conn=Depends(get_write_connection)):
    """ORG-BR-115 / 120: its seated President or Secretary, or the NSS ERP Administrator, invites; the member accepts."""
    with conn.cursor() as cur:
        svc.catch_up(cur)
        svc.patha_chakra_row(cur, organization_pk)
        if not svc.can_add_members(cur, user, organization_pk):
            raise _forbidden("Only the Patha Chakra's President or Secretary, or the NSS ERP Administrator, adds members.")
        svc.require_members_ok(cur, [body.sangha_sevi_pk], for_organization_pk=organization_pk)
        cur.execute(f"""INSERT INTO nss.patha_chakra_member (organization_pk, sangha_sevi_pk, member_status, invited_on, created_by_sangha_sevi_pk)
                        VALUES (%s, %s, 'INVITED', {svc.TODAY_IST_SQL}, %s)""", (str(organization_pk), str(body.sangha_sevi_pk), user.actor_pk))
        svc.history(cur, "MEMBER_INVITED", organization_pk=organization_pk, actor=user.actor_pk, member=body.sangha_sevi_pk)
        _audit(cur, user, "CREATE", "patha_chakra_member", organization_pk, "Invited a member to the Patha Chakra",
               {"sangha_sevi_pk": str(body.sangha_sevi_pk)})
        return _patha_chakra(cur, user, organization_pk)


@router.post("/{organization_pk}/reactivation", response_model=S.ApplicationResponse, status_code=status.HTTP_201_CREATED)
def ask_reactivation(organization_pk: UUID, body: S.Reason, user: UserContext = Depends(get_current_user),
                     conn=Depends(get_write_connection)):
    """ORG-BR-118: an INACTIVE Patha Chakra with three valid members again asks the Parichalak to reactivate it."""
    with conn.cursor() as cur:
        svc.catch_up(cur)
        pc = svc.patha_chakra_row(cur, organization_pk)
        if not svc.can_add_members(cur, user, organization_pk):
            raise _forbidden("Only the Patha Chakra's President or Secretary, or the NSS ERP Administrator, asks for reactivation.")
        if pc["status_code"] != "INACTIVE":
            raise _invalid("This Patha Chakra is not inactive.")
        count = svc.active_member_count(cur, organization_pk)
        if count < svc.MIN_MEMBERS:
            raise _invalid(f"The Patha Chakra has {count} valid member(s); it needs at least {svc.MIN_MEMBERS} before asking.")
        app_id = next_id(cur, "PATHA_CHAKRA_APPLICATION", actor_pk=user.actor_pk)
        cur.execute(
            """INSERT INTO nss.patha_chakra_application (application_id, application_kind, organization_pk, proposed_name, country_pk, state_pk,
                                                         district_pk, applicant_sangha_sevi_pk, started_by_user_account_pk, started_by_admin,
                                                         application_status, sent_at, created_by_sangha_sevi_pk)
               VALUES (%s, 'REACTIVATION', %s, %s, %s, %s, %s, %s, %s, %s, 'SENT', now(), %s) RETURNING patha_chakra_application_pk""",
            (app_id, str(organization_pk), pc["organization_name"], pc["country_pk"], pc["state_pk"], pc["district_pk"],
             user.actor_pk, str(user.user_account_pk), user.is_super_admin(), user.actor_pk),
        )
        pk = cur.fetchone()[0]
        svc.history(cur, "REACTIVATION_ASKED", application_pk=pk, organization_pk=organization_pk, round_no=1, actor=user.actor_pk,
                    remarks=(body.remarks or "").strip() or None)
        _audit(cur, user, "CREATE", "patha_chakra_application", pk, f"Asked the Parichalak to reactivate {pc['organization_name']} ({app_id})")
        return _application(cur, user, pk)


@router.post("/members/{member_pk}/answer", response_model=S.PathaChakraResponse)
def answer_invitation(member_pk: UUID, body: S.Answer, user: UserContext = Depends(get_current_user), conn=Depends(get_write_connection)):
    with conn.cursor() as cur:
        svc.catch_up(cur)
        m = svc.member_row(cur, member_pk, lock=True)
        if str(m["sangha_sevi_pk"]) != str(user.sangha_sevi_pk or "") or m["member_status"] != "INVITED":
            raise _invalid("You have no open invitation here.")
        if body.accept:
            facts = svc.member_facts(cur, [m["sangha_sevi_pk"]]).get(str(m["sangha_sevi_pk"]))
            if not (facts and facts["active"] and facts["valid_patra"]):
                raise _invalid("You need a valid Parichaya Patra to join a Patha Chakra.")
            cur.execute(f"UPDATE nss.patha_chakra_member SET member_status = 'ACTIVE', joined_on = {svc.TODAY_IST_SQL}, updated_at = now(), "
                        "updated_by_sangha_sevi_pk = %s WHERE patha_chakra_member_pk = %s", (user.actor_pk, str(member_pk)))
            svc.history(cur, "MEMBER_JOINED", organization_pk=m["organization_pk"], actor=user.actor_pk, member=m["sangha_sevi_pk"])
        else:
            cur.execute("UPDATE nss.patha_chakra_member SET member_status = 'DECLINED', updated_at = now(), updated_by_sangha_sevi_pk = %s "
                        "WHERE patha_chakra_member_pk = %s", (user.actor_pk, str(member_pk)))
            svc.history(cur, "INVITATION_DECLINED", organization_pk=m["organization_pk"], actor=user.actor_pk, member=m["sangha_sevi_pk"])
        if body.accept:
            return _patha_chakra(cur, user, m["organization_pk"])
        return {**svc.patha_chakra_row(cur, m["organization_pk"]), "active_member_count": svc.active_member_count(cur, m["organization_pk"])}


@router.post("/members/{member_pk}/leave", response_model=S.PathaChakraResponse)
def leave(member_pk: UUID, body: S.Reason, user: UserContext = Depends(get_current_user), conn=Depends(get_write_connection)):
    with conn.cursor() as cur:
        svc.catch_up(cur)
        m = svc.member_row(cur, member_pk, lock=True)
        if str(m["sangha_sevi_pk"]) != str(user.sangha_sevi_pk or "") or m["member_status"] != "ACTIVE":
            raise _invalid("You are not an active member here.")
        svc.end_member(cur, m, "LEFT", actor=user.actor_pk, remarks=(body.remarks or "").strip() or None)
        _audit(cur, user, "UPDATE", "patha_chakra_member", member_pk, "Left the Patha Chakra")
        svc.catch_up(cur)                                                  # fewer than three now? it becomes inactive at once
        return {**svc.patha_chakra_row(cur, m["organization_pk"]), "active_member_count": svc.active_member_count(cur, m["organization_pk"])}


@router.post("/members/{member_pk}/remove", response_model=S.PathaChakraResponse)
def remove(member_pk: UUID, body: S.Reason, user: UserContext = Depends(get_current_user), conn=Depends(get_write_connection)):
    """ORG-BR-116: its seated President removes a member, with a reason."""
    with conn.cursor() as cur:
        svc.catch_up(cur)
        m = svc.member_row(cur, member_pk, lock=True)
        if not svc.can_remove_members(cur, user, m["organization_pk"]):
            raise _forbidden("Only the Patha Chakra's President removes a member.")
        if m["member_status"] != "ACTIVE":
            raise _invalid("Only an active member can be removed.")
        if str(m["sangha_sevi_pk"]) == str(user.sangha_sevi_pk or ""):
            raise _invalid("You cannot remove yourself; leave instead.")
        remarks = (body.remarks or "").strip()
        if not remarks:
            raise _invalid("Say why the member is removed.")
        svc.end_member(cur, m, "REMOVED", actor=user.actor_pk, remarks=remarks)
        _audit(cur, user, "UPDATE", "patha_chakra_member", member_pk, "Removed a member from the Patha Chakra", {"reason": remarks})
        svc.catch_up(cur)
        return _patha_chakra(cur, user, m["organization_pk"])
