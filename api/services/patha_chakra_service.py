"""
NSS ERP — Patha Chakra: application, Parichalak approval, membership (owner 20-12-2026; ORG-BR-110..120, APPROVED;
docs/03_Solution/modules/organization/04_organization_business_rules.md section 37).

The ONE place for the rules; api/routers/patha_chakra.py is a thin layer over it. Tables: ddl/02_organization/11-15.

  * Membership of NSS stays with the Sakha (ORG-BR-110): nothing here touches a member's home Sakha, numbers or credentials.
  * A member - founder or not - is an active Sangha Sevi with a VALID Parichaya Patra, in at most one Patha Chakra (ORG-BR-111).
    ``VALID_PATRA_SQL`` is the one definition of "valid" in Python-side SQL (the DB guard trg_patha_chakra_member_guard holds the same).
  * An application (FOUNDING) is made by a member for himself or by an administrator (the NSS ERP Administrator, who alone creates
    a Patha Chakra - ORG-BR-112); it names at least three members, each ACCEPTS; the starter sends it to the Parichalak once three
    have accepted; the Parichalak (the live PARICHALAK seat, substantive or acting - seat_service) approves (the Patha Chakra and its
    empty Governing Body are created, the accepted become ACTIVE members) or rejects with a reason (ORG-BR-113). A rejected one is
    changed and sent again (round + 1); every step is a history row.
  * Office bearers are seated separately in Governance (ORG-BR-114). Its seated President / Secretary - or the NSS ERP
    Administrator - add members, who accept (ORG-BR-115 / 120). A member leaves, the seated President removes with a reason (ORG-BR-116).
  * Automatic steps (no scheduler in this app - ``catch_up`` runs at the start of every Patha Chakra request, like events'
    start_due_events): an ACTIVE member whose Parichaya Patra is no longer valid is ENDED (ORG-BR-117); an ACTIVE Patha Chakra with
    fewer than three ACTIVE members becomes INACTIVE (ORG-BR-118) - memberships stay, for the reactivation, which the Parichalak
    approves again.
"""
from __future__ import annotations

from fastapi import HTTPException, status

from api.helpers import get_active_status_pk, get_kendra_organization_pk, log_audit, next_id
from api.services import seat_service

MIN_MEMBERS = 3
PC_TYPE = "PATHA_CHAKRA"
PC_BODY_TYPE = "PATHA_CHAKRA_GOVERNING_BODY"
OPEN_APPLICATION = ("AWAITING_ACCEPTANCE", "SENT", "REJECTED")
EDITABLE_APPLICATION = ("AWAITING_ACCEPTANCE", "REJECTED")

TODAY_IST_SQL = "(NOW() AT TIME ZONE 'Asia/Kolkata')::date"


def VALID_PATRA_SQL(sevi_col: str) -> str:            # noqa: N802 - reads as the rule's name
    """"<sevi_col> holds a valid Parichaya Patra today" - ACTIVE and within valid_from .. valid_to (IST). ORG-BR-111."""
    return (f"EXISTS (SELECT 1 FROM nss.parichaya_patra pp WHERE pp.sangha_sevi_pk = {sevi_col} AND pp.status = 'ACTIVE' "
            f"AND pp.valid_from <= {TODAY_IST_SQL} AND pp.valid_to >= {TODAY_IST_SQL})")


# ═══════════════════════════════════════════════════════════════════════
# Who is who
# ═══════════════════════════════════════════════════════════════════════

def parichalak_sangha_sevi_pks(cur) -> set[str]:
    """Whoever sits in the NSS-wide PARICHALAK seat today, substantive or acting (the shared seat query)."""
    cur.execute(f"SELECT s.sangha_sevi_pk FROM ({seat_service.sits_on_sql()}) s WHERE s.position_code = 'PARICHALAK'")
    return {str(r[0]) for r in cur.fetchall() if r[0]}


def is_parichalak(cur, user) -> bool:
    return bool(user.sangha_sevi_pk) and str(user.sangha_sevi_pk) in parichalak_sangha_sevi_pks(cur)


def can_start_as_admin(user) -> bool:
    """An administrator who may create a Patha Chakra: the NSS ERP Administrator (Create Organization's own rule)."""
    return user.is_super_admin()


def office_positions(cur, user, organization_pk) -> set[str]:
    """The positions this user holds today on the Patha Chakra's Governing Body (substantive or acting)."""
    if not user.sangha_sevi_pk:
        return set()
    cur.execute(
        f"""
        SELECT s.position_code FROM ({seat_service.sits_on_sql()}) s
          JOIN nss.body_master bm ON bm.body_master_pk = s.body_master_pk AND bm.is_active = TRUE
          JOIN nss.body_type_master bt ON bt.body_type_master_pk = bm.body_type_master_pk AND bt.body_type_code = %s
         WHERE bm.organization_pk = %s AND s.sangha_sevi_pk = %s
        """,
        (PC_BODY_TYPE, str(organization_pk), str(user.sangha_sevi_pk)),
    )
    return {r[0] for r in cur.fetchall()}


def can_add_members(cur, user, organization_pk) -> bool:
    """ORG-BR-115 / 120: its seated President or Secretary, or the NSS ERP Administrator."""
    return user.is_super_admin() or bool(office_positions(cur, user, organization_pk) & {"PRESIDENT", "SECRETARY"})


def can_remove_members(cur, user, organization_pk) -> bool:
    """ORG-BR-116: its seated President."""
    return "PRESIDENT" in office_positions(cur, user, organization_pk)


# ═══════════════════════════════════════════════════════════════════════
# ORG-BR-111: who may be a member
# ═══════════════════════════════════════════════════════════════════════

def member_problem(facts: dict | None, *, for_organization_pk=None) -> str | None:
    """
    Why this Sangha Sevi cannot be named / added, or None. Pure. *facts* = member_facts() for one person:
    active, valid_patra, member_of (the Patha Chakra he is INVITED / ACTIVE in, or None), name.
    """
    if not facts or not facts.get("active"):
        return "is not an active Sangha Sevi"
    if not facts.get("valid_patra"):
        return "has no valid Parichaya Patra"
    other = facts.get("member_of")
    if other and str(other) != str(for_organization_pk or ""):
        return "already belongs to a Patha Chakra"
    if other and str(other) == str(for_organization_pk or ""):
        return "is already a member of this Patha Chakra"
    return None


def member_facts(cur, sangha_sevi_pks) -> dict[str, dict]:
    pks = sorted({str(p) for p in sangha_sevi_pks if p})
    if not pks:
        return {}
    cur.execute(
        f"""
        SELECT ss.sangha_sevi_pk, ss.sangha_sevi_id,
               concat_ws(' ', p.first_name, p.middle_name, p.last_name) AS name,
               (ss.is_active AND NOT ss.is_system_account) AS active,
               {VALID_PATRA_SQL('ss.sangha_sevi_pk')} AS valid_patra,
               (SELECT m.organization_pk FROM nss.patha_chakra_member m
                 WHERE m.sangha_sevi_pk = ss.sangha_sevi_pk AND m.member_status IN ('INVITED', 'ACTIVE') AND m.is_active
                 LIMIT 1) AS member_of,
               o.organization_name AS sakha_name
          FROM nss.sangha_sevi ss
          JOIN nss.person p ON p.person_pk = ss.person_pk
          LEFT JOIN nss.organization o ON o.organization_pk = ss.organization_pk
         WHERE ss.sangha_sevi_pk = ANY(%s::uuid[])
        """,
        (pks,),
    )
    keys = ("sangha_sevi_pk", "sangha_sevi_id", "name", "active", "valid_patra", "member_of", "sakha_name")
    return {str(r[0]): dict(zip(keys, r)) for r in cur.fetchall()}


def require_members_ok(cur, sangha_sevi_pks, *, for_organization_pk=None) -> dict[str, dict]:
    """422 naming every person who may not be a member (ORG-BR-111). Returns their facts."""
    facts = member_facts(cur, sangha_sevi_pks)
    problems = []
    for pk in {str(p) for p in sangha_sevi_pks}:
        why = member_problem(facts.get(pk), for_organization_pk=for_organization_pk)
        if why:
            who = facts.get(pk, {})
            problems.append(f"{who.get('name') or 'A member'} ({who.get('sangha_sevi_id') or pk}) {why}")
    if problems:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="; ".join(sorted(problems)) + ".")
    return facts


def find_by_sangha_sevi_id(cur, sangha_sevi_id: str) -> dict | None:
    """The member-lookup a member uses to name others (exact Sangha Sevi ID only - no browsing of members)."""
    cur.execute("SELECT sangha_sevi_pk FROM nss.sangha_sevi WHERE upper(sangha_sevi_id) = upper(%s) AND is_active = TRUE LIMIT 1",
                ((sangha_sevi_id or "").strip(),))
    row = cur.fetchone()
    if not row:
        return None
    facts = member_facts(cur, [row[0]])[str(row[0])]
    return {**facts, "problem": member_problem(facts)}


SEARCH_MIN_LETTERS = 3
SEARCH_LIMIT = 10


def search_by_name(cur, text: str, limit: int = SEARCH_LIMIT) -> list[dict]:
    """Members whose name contains the text (or whose Sangha Sevi ID is it), for naming them (owner 2026-12-23). A short text finds nobody;
    the list is capped, ordered by name, and each entry says why he cannot be named, if so (member_problem - one definition)."""
    text = (text or "").strip()
    if len(text) < SEARCH_MIN_LETTERS:
        return []
    like = "%" + text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
    cur.execute(
        """
        SELECT ss.sangha_sevi_pk
          FROM nss.sangha_sevi ss
          JOIN nss.person p ON p.person_pk = ss.person_pk
         WHERE ss.is_active = TRUE AND ss.is_system_account = FALSE
           AND (concat_ws(' ', p.first_name, p.middle_name, p.last_name) ILIKE %s OR upper(ss.sangha_sevi_id) = upper(%s))
         ORDER BY p.first_name, p.last_name
         LIMIT %s
        """,
        (like, text, int(limit)),
    )
    pks = [r[0] for r in cur.fetchall()]
    facts = member_facts(cur, pks)
    out = [{**facts[str(pk)], "problem": member_problem(facts[str(pk)])} for pk in pks if str(pk) in facts]
    return out


# ═══════════════════════════════════════════════════════════════════════
# History (the sequential view)
# ═══════════════════════════════════════════════════════════════════════

def history(cur, event_code: str, *, application_pk=None, organization_pk=None, round_no=None, actor=None, member=None, remarks=None):
    cur.execute(
        """
        INSERT INTO nss.patha_chakra_history (patha_chakra_application_pk, organization_pk, round_no, event_code,
                                              acted_by_sangha_sevi_pk, member_sangha_sevi_pk, remarks, created_by_sangha_sevi_pk)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """,
        (str(application_pk) if application_pk else None, str(organization_pk) if organization_pk else None, round_no, event_code,
         str(actor) if actor else None, str(member) if member else None, remarks, str(actor) if actor else None),
    )


# ═══════════════════════════════════════════════════════════════════════
# Applications
# ═══════════════════════════════════════════════════════════════════════

def application_row(cur, application_pk, *, lock: bool = False) -> dict:
    cur.execute(
        """
        SELECT patha_chakra_application_pk, application_id, application_kind, organization_pk, proposed_name, country_pk, state_pk,
               district_pk, applicant_sangha_sevi_pk, started_by_user_account_pk, started_by_admin, round_no, application_status,
               sent_at, decided_at, decision_remarks
          FROM nss.patha_chakra_application
         WHERE patha_chakra_application_pk = %s AND is_active = TRUE
        """ + (" FOR UPDATE" if lock else ""),
        (str(application_pk),),
    )
    row = cur.fetchone()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patha Chakra application not found.")
    keys = ("patha_chakra_application_pk", "application_id", "application_kind", "organization_pk", "proposed_name", "country_pk",
            "state_pk", "district_pk", "applicant_sangha_sevi_pk", "started_by_user_account_pk", "started_by_admin", "round_no",
            "application_status", "sent_at", "decided_at", "decision_remarks")
    return dict(zip(keys, row))


def is_starter(app: dict, user) -> bool:
    return (str(app["started_by_user_account_pk"]) == str(user.user_account_pk)
            or (app["applicant_sangha_sevi_pk"] is not None and str(app["applicant_sangha_sevi_pk"]) == str(user.sangha_sevi_pk or "")))


def named_answers(cur, application_pk) -> dict[str, str]:
    cur.execute("SELECT sangha_sevi_pk, answer FROM nss.patha_chakra_application_member "
                "WHERE patha_chakra_application_pk = %s AND is_active = TRUE", (str(application_pk),))
    return {str(r[0]): r[1] for r in cur.fetchall()}


def send_problem(answers: dict[str, str]) -> str | None:
    """ORG-BR-112: the application goes to the Parichalak only with at least three ACCEPTED. Pure."""
    accepted = sum(1 for a in answers.values() if a == "ACCEPTED")
    if accepted < MIN_MEMBERS:
        return (f"At least {MIN_MEMBERS} members must accept before the application is sent to the Parichalak "
                f"({accepted} accepted so far).")
    return None


def area_problem(country_pk, state_pk, district_pk) -> str | None:
    """A Patha Chakra records its area - country, state and district - and never a premises address (ORG-BR-099). Pure."""
    if not (country_pk and state_pk and district_pk):
        return "Choose the Patha Chakra's country, state and district (its area)."
    return None


def name_members(cur, application_pk, sangha_sevi_pks, *, round_no: int, actor, accepted=()) -> None:
    """Name members on an application (INVITED; the ones in *accepted* - the applicant himself - ACCEPTED at once)."""
    accepted = {str(a) for a in accepted}
    for pk in sorted({str(p) for p in sangha_sevi_pks}):
        answer = "ACCEPTED" if pk in accepted else "INVITED"
        cur.execute(
            """
            INSERT INTO nss.patha_chakra_application_member (patha_chakra_application_pk, sangha_sevi_pk, round_no_added, answer,
                                                             answered_at, created_by_sangha_sevi_pk)
            VALUES (%s, %s, %s, %s, CASE WHEN %s = 'ACCEPTED' THEN now() END, %s)
            """,
            (str(application_pk), pk, round_no, answer, answer, str(actor) if actor else None),
        )
        history(cur, "MEMBER_NAMED", application_pk=application_pk, round_no=round_no, actor=actor, member=pk)
        if answer == "ACCEPTED":
            history(cur, "MEMBER_ACCEPTED", application_pk=application_pk, round_no=round_no, actor=pk, member=pk)


# ═══════════════════════════════════════════════════════════════════════
# The Patha Chakra itself
# ═══════════════════════════════════════════════════════════════════════

def organization_status_pk(cur, code: str) -> str:
    cur.execute(
        """SELECT md.master_data_pk FROM nss.master_data md JOIN nss.master_category mc ON mc.master_category_pk = md.master_category_pk
           WHERE mc.category_code = 'STATUS' AND md.value_code = %s AND md.is_active = TRUE""",
        (code,),
    )
    row = cur.fetchone()
    if row is None:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"The {code} status is not set up.")
    return str(row[0])


def patha_chakra_row(cur, organization_pk) -> dict:
    cur.execute(
        """
        SELECT o.organization_pk, o.organization_name, o.organization_code, st.value_code AS status_code,
               o.country_pk, o.state_pk, o.district_pk
          FROM nss.organization o
          JOIN nss.master_data md ON md.master_data_pk = o.organization_type_master_data_pk AND md.value_code = %s
          JOIN nss.master_data st ON st.master_data_pk = o.status_master_data_pk
         WHERE o.organization_pk = %s AND o.is_active = TRUE
        """,
        (PC_TYPE, str(organization_pk)),
    )
    row = cur.fetchone()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patha Chakra not found.")
    return dict(zip(("organization_pk", "organization_name", "organization_code", "status_code", "country_pk", "state_pk",
                     "district_pk"), row))


def active_member_count(cur, organization_pk) -> int:
    cur.execute(f"SELECT COUNT(*) FROM nss.patha_chakra_member m WHERE m.organization_pk = %s AND m.member_status = 'ACTIVE' "
                f"AND m.is_active AND {VALID_PATRA_SQL('m.sangha_sevi_pk')}", (str(organization_pk),))
    return cur.fetchone()[0]


def _ensure_governing_body(cur, organization_pk, name: str, code: str | None) -> None:
    """ORG-BR-114: the Patha Chakra's EMPTY Governing Body, the same shape Governance's "Add Body" makes; nobody is seated."""
    cur.execute("""SELECT 1 FROM nss.body_master bm JOIN nss.body_type_master bt ON bt.body_type_master_pk = bm.body_type_master_pk
                   WHERE bt.body_type_code = %s AND bm.organization_pk = %s AND bm.is_active""", (PC_BODY_TYPE, str(organization_pk)))
    if cur.fetchone():
        return
    cur.execute("SELECT body_type_master_pk FROM nss.body_type_master WHERE body_type_code = %s AND is_active = TRUE", (PC_BODY_TYPE,))
    body_type = cur.fetchone()
    if body_type is None:
        return
    cur.execute(
        """INSERT INTO nss.body_master (body_type_master_pk, body_code, body_name, description, organization_pk, body_status, effective_from)
           VALUES (%s, %s, %s, NULL, %s, 'ACTIVE', CURRENT_DATE) RETURNING body_master_pk""",
        (str(body_type[0]), f"{code}_GB" if code else f"PCGB_{organization_pk}", f"{name} Governing Body", str(organization_pk)),
    )
    log_audit(cur, action="CREATE", table_name="body_master", record_pk=str(cur.fetchone()[0]), module="patha_chakra",
              summary="Created the Patha Chakra's Governing Body (empty: nobody is seated yet)", detail={"organization_pk": str(organization_pk)})


def create_patha_chakra(cur, app: dict, *, actor) -> str:
    """ORG-BR-113: the approved founding creates the organization (code PC<n>, parent the Kendra, its area, ACTIVE) + its empty body."""
    kendra = get_kendra_organization_pk(cur)
    if kendra is None:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="No active Kendra organization exists.")
    cur.execute("""SELECT md.master_data_pk FROM nss.master_data md JOIN nss.master_category mc ON mc.master_category_pk = md.master_category_pk
                   WHERE mc.category_code = 'ORGANIZATION_TYPE' AND md.value_code = %s AND md.is_active""", (PC_TYPE,))
    type_pk = cur.fetchone()[0]
    code = next_id(cur, "PATHA_CHAKRA", actor_pk=actor)
    cur.execute(
        """
        INSERT INTO nss.organization (organization_name, organization_type_master_data_pk, status_master_data_pk, parent_organization_pk,
                                      organization_code, country_pk, state_pk, district_pk)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s) RETURNING organization_pk
        """,
        (app["proposed_name"].strip(), str(type_pk), get_active_status_pk(cur), str(kendra), code,
         str(app["country_pk"]) if app["country_pk"] else None, str(app["state_pk"]) if app["state_pk"] else None,
         str(app["district_pk"]) if app["district_pk"] else None),
    )
    org_pk = str(cur.fetchone()[0])
    _ensure_governing_body(cur, org_pk, app["proposed_name"].strip(), code)
    return org_pk


def make_member_active(cur, organization_pk, sangha_sevi_pk, *, source_application_pk=None, actor=None) -> None:
    cur.execute(
        """INSERT INTO nss.patha_chakra_member (organization_pk, sangha_sevi_pk, source_application_pk, member_status, joined_on,
                                                created_by_sangha_sevi_pk)
           VALUES (%s, %s, %s, 'ACTIVE', """ + TODAY_IST_SQL + """, %s)""",
        (str(organization_pk), str(sangha_sevi_pk), str(source_application_pk) if source_application_pk else None,
         str(actor) if actor else None),
    )
    history(cur, "MEMBER_JOINED", organization_pk=organization_pk, actor=sangha_sevi_pk, member=sangha_sevi_pk)


def member_row(cur, member_pk, *, lock: bool = False) -> dict:
    cur.execute("SELECT patha_chakra_member_pk, organization_pk, sangha_sevi_pk, member_status FROM nss.patha_chakra_member "
                "WHERE patha_chakra_member_pk = %s AND is_active = TRUE" + (" FOR UPDATE" if lock else ""), (str(member_pk),))
    row = cur.fetchone()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patha Chakra membership not found.")
    return dict(zip(("patha_chakra_member_pk", "organization_pk", "sangha_sevi_pk", "member_status"), row))


def end_member(cur, member: dict, reason: str, *, actor=None, remarks=None) -> None:
    cur.execute(f"UPDATE nss.patha_chakra_member SET member_status = 'ENDED', ended_on = {TODAY_IST_SQL}, end_reason = %s, "
                "end_remarks = %s, updated_at = now(), updated_by_sangha_sevi_pk = %s WHERE patha_chakra_member_pk = %s",
                (reason, remarks, str(actor) if actor else None, str(member["patha_chakra_member_pk"])))
    event = {"LEFT": "MEMBER_LEFT", "REMOVED": "MEMBER_REMOVED", "PARICHAYA_PATRA_NOT_VALID": "DROPPED_PARICHAYA_PATRA_NOT_VALID"}[reason]
    history(cur, event, organization_pk=member["organization_pk"], actor=actor, member=member["sangha_sevi_pk"], remarks=remarks)


# ═══════════════════════════════════════════════════════════════════════
# The automatic steps (ORG-BR-117 / 118)
# ═══════════════════════════════════════════════════════════════════════

def catch_up(cur) -> dict:
    """
    Record what has happened by itself since the last request: ACTIVE members whose Parichaya Patra is no longer valid are ENDED;
    ACTIVE Patha Chakras with fewer than three ACTIVE members become INACTIVE (memberships stay). System steps: no actor. Returns counts.
    """
    cur.execute(f"""SELECT m.patha_chakra_member_pk, m.organization_pk, m.sangha_sevi_pk, m.member_status FROM nss.patha_chakra_member m
                    WHERE m.member_status = 'ACTIVE' AND m.is_active AND NOT {VALID_PATRA_SQL('m.sangha_sevi_pk')} FOR UPDATE""")
    lapsed = [dict(zip(("patha_chakra_member_pk", "organization_pk", "sangha_sevi_pk", "member_status"), r)) for r in cur.fetchall()]
    for m in lapsed:
        end_member(cur, m, "PARICHAYA_PATRA_NOT_VALID", remarks="Parichaya Patra no longer valid")
    cur.execute(
        """
        SELECT o.organization_pk FROM nss.organization o
          JOIN nss.master_data md ON md.master_data_pk = o.organization_type_master_data_pk AND md.value_code = %s
          JOIN nss.master_data st ON st.master_data_pk = o.status_master_data_pk AND st.value_code = 'ACTIVE'
         WHERE o.is_active AND (SELECT COUNT(*) FROM nss.patha_chakra_member m
                                 WHERE m.organization_pk = o.organization_pk AND m.member_status = 'ACTIVE' AND m.is_active) < %s
         FOR UPDATE OF o
        """,
        (PC_TYPE, MIN_MEMBERS),
    )
    fallen = [str(r[0]) for r in cur.fetchall()]
    if fallen:
        inactive = organization_status_pk(cur, "INACTIVE")
        for org in fallen:
            cur.execute("UPDATE nss.organization SET status_master_data_pk = %s, updated_at = now() WHERE organization_pk = %s", (inactive, org))
            history(cur, "BECAME_INACTIVE", organization_pk=org, remarks=f"Fewer than {MIN_MEMBERS} members")
    return {"dropped": len(lapsed), "became_inactive": len(fallen)}
