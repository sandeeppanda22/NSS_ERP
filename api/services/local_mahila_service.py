"""
NSS ERP — the local (per-Sakha) Mahila Sangha (owner decision 2026-12-09; ORG-BR-096 amendment, ORG-BR-104).

ONE place that creates it, used by both ways it comes into being:

  * AUTOMATIC - the moment a FEMALE member's Sakha affiliation is recorded (``insert_sakha_affiliation()`` calls
    ``ensure_for_affiliation()``): enrolment, claim approval, Sakha Transfer, Darshak attendance, promotion. A Sakha with no women never
    gets one; one that has it already is left alone (idempotent, safe when two women join at once).
  * MANUAL - ``POST /admin/organizations`` with type ``MAHILA_SANGHA`` (the NSS ERP Administrator, or the Sakha's own Sakha administrator
    for their own Sakha, exactly as Kumari / Sevak Sangha): ``create_local_mahila_sangha()``; a Sakha that already has one gets 409.

What it is (ORG-BR-104): a wing of its Sakha. It carries NO organization_code and NO short_code; its address, location and contact detail
are copied from the Sakha; it is named "<Sakha name> Mahila Sangha" unless an administrator names it. Its governing body - the Sakha's Mahila
Parichalana Mandali - is created with it as an EMPTY shell (owner 2026-12-09, option B), attached to the Sakha as Governance's own "Add Body"
does, and only when the Sakha has none; nobody is seated, Governance does that. The central (Kendra-level) Mahila Sangha is a different, seeded
singleton and is never created here. One active per Sakha is also enforced by the database
(``trg_enforce_kumari_sevak_one_per_sakha``).

Nothing here commits; the caller owns the transaction.
"""

import psycopg2.errors
from fastapi import HTTPException, status

from api.helpers import get_active_status_pk, log_audit, require_sakha_organization

LOCAL_MAHILA_TYPE = "MAHILA_SANGHA"
MAHILA_BODY_TYPE = "MAHILA_PARICHALANA_MANDALI"

_COPIED_FROM_SAKHA = (
    "address_line_1", "country_pk", "state_pk", "district_pk", "city_village_pk", "postal_code_pk", "phone_number",
    "country_phone_code", "mobile_number", "org_email", "org_website_url", "org_youtube_channel_url",
)


def default_name(sakha_name: str) -> str:
    return f"{sakha_name.strip()} Mahila Sangha"


def find_local_mahila_sangha(cur, sakha_pk) -> str | None:
    """organization_pk of the Sakha's active local Mahila Sangha, else None."""
    cur.execute(
        """
        SELECT o.organization_pk
          FROM nss.organization o
          JOIN nss.master_data md ON md.master_data_pk = o.organization_type_master_data_pk
         WHERE o.parent_organization_pk = %s AND md.value_code = %s AND o.is_active = TRUE
         LIMIT 1
        """,
        (str(sakha_pk), LOCAL_MAHILA_TYPE),
    )
    row = cur.fetchone()
    return str(row[0]) if row else None


def _type_pk(cur) -> str:
    cur.execute(
        """
        SELECT md.master_data_pk FROM nss.master_data md
          JOIN nss.master_category mc ON mc.master_category_pk = md.master_category_pk
         WHERE mc.category_code = 'ORGANIZATION_TYPE' AND md.value_code = %s AND md.is_active = TRUE
        """,
        (LOCAL_MAHILA_TYPE,),
    )
    row = cur.fetchone()
    if row is None:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="The Mahila Sangha organization type is not set up.")
    return str(row[0])


def _ensure_governing_body(cur, sakha_pk, sakha_name: str, sakha_code: str | None) -> str | None:
    """
    The Sakha's Mahila Parichalana Mandali, as an EMPTY shell (owner 2026-12-09, option B: "created with the Sangha, the way a Sakha gets its
    Governing Body"). Same shape as Governance's own "Add Body": a body of type MAHILA_PARICHALANA_MANDALI that belongs to the SAKHA
    (organization_pk = the Sakha, as the Add Body form does - not to the Mahila Sangha row). Nobody is seated: the President, Secretary and
    Treasurer are assigned through Governance as before. Skipped when the Sakha already has one (never a second); returns its pk or None.
    """
    cur.execute(
        """
        SELECT bm.body_master_pk FROM nss.body_master bm
          JOIN nss.body_type_master bt ON bt.body_type_master_pk = bm.body_type_master_pk
         WHERE bt.body_type_code = %s AND bm.organization_pk = %s AND bm.is_active = TRUE
         LIMIT 1
        """,
        (MAHILA_BODY_TYPE, str(sakha_pk)),
    )
    if cur.fetchone() is not None:
        return None
    cur.execute("SELECT body_type_master_pk FROM nss.body_type_master WHERE body_type_code = %s AND is_active = TRUE", (MAHILA_BODY_TYPE,))
    body_type = cur.fetchone()
    if body_type is None:
        return None                                                      # the body type is not set up: the organization is still created
    body_code = f"{sakha_code}_MAHILA_PM" if sakha_code else f"MPM_{sakha_pk}"
    cur.execute(
        """
        INSERT INTO nss.body_master (body_type_master_pk, body_code, body_name, description, organization_pk, body_status, effective_from, effective_to)
        VALUES (%s, %s, %s, NULL, %s, 'ACTIVE', CURRENT_DATE, NULL)
        RETURNING body_master_pk
        """,
        (str(body_type[0]), body_code, f"{sakha_name.strip()} Mahila Parichalana Mandali", str(sakha_pk)),
    )
    body_pk = str(cur.fetchone()[0])
    log_audit(cur, action="CREATE", table_name="body_master", record_pk=body_pk, module="governance",
              summary="Created the Sakha's Mahila Parichalana Mandali with its Mahila Sangha (empty: nobody is seated yet)",
              detail={"sakha_pk": str(sakha_pk)})
    return body_pk


def _insert(cur, sakha_pk, name: str | None) -> str:
    """The one INSERT: the Sakha's detail is copied, no codes are minted, and its empty governing body is made. The caller has checked there is none yet."""
    require_sakha_organization(cur, sakha_pk)                       # 422 unless a Sakha Sangha / Sakha Asana
    cur.execute(f"SELECT organization_name, organization_code, {', '.join(_COPIED_FROM_SAKHA)} FROM nss.organization WHERE organization_pk = %s AND is_active = TRUE",
                (str(sakha_pk),))
    sakha = cur.fetchone()
    if sakha is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Parent Sakha not found.")
    sakha_name, sakha_code, copied = sakha[0], sakha[1], sakha[2:]
    cur.execute(
        f"""
        INSERT INTO nss.organization (
            organization_name, organization_type_master_data_pk, status_master_data_pk, parent_organization_pk,
            organization_code, short_code, {', '.join(_COPIED_FROM_SAKHA)}
        ) VALUES (%s, %s, %s, %s, NULL, NULL, {', '.join(['%s'] * len(_COPIED_FROM_SAKHA))})
        RETURNING organization_pk
        """,
        (((name or "").strip() or default_name(sakha_name)), _type_pk(cur), get_active_status_pk(cur), str(sakha_pk), *copied),
    )
    new_pk = str(cur.fetchone()[0])
    _ensure_governing_body(cur, sakha_pk, sakha_name, sakha_code)
    return new_pk


def create_local_mahila_sangha(cur, *, sakha_pk, name: str | None = None, actor_pk=None, actor_user_account_pk=None,
                               module: str = "admin") -> str:
    """The manual way: 409 when the Sakha already has one. Returns the new organization_pk."""
    if find_local_mahila_sangha(cur, sakha_pk) is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This Sakha already has a Mahila Sangha (one active per Sakha, ORG-BR-102).")
    new_pk = _insert(cur, sakha_pk, name)
    log_audit(cur, action="CREATE", table_name="organization", record_pk=new_pk, actor_pk=actor_pk, actor_user_account_pk=actor_user_account_pk,
              module=module, summary="Created the Sakha's Mahila Sangha", detail={"source": "MANUAL", "sakha_pk": str(sakha_pk)})
    return new_pk


def is_female(cur, sangha_sevi_pk) -> bool:
    """The derived Mahila rule (MBR-046): the member's person has gender FEMALE."""
    cur.execute(
        """
        SELECT 1 FROM nss.sangha_sevi ss
          JOIN nss.person p ON p.person_pk = ss.person_pk
          JOIN nss.master_data g ON g.master_data_pk = p.gender_master_data_pk
         WHERE ss.sangha_sevi_pk = %s AND g.value_code = 'FEMALE'
        """,
        (str(sangha_sevi_pk),),
    )
    return cur.fetchone() is not None


def ensure_for_affiliation(cur, *, sangha_sevi_pk, organization_pk) -> str | None:
    """
    The automatic way: called when a Sakha affiliation has just been recorded for *sangha_sevi_pk* at *organization_pk*. For a female
    member, make sure that Sakha has its Mahila Sangha; returns its organization_pk (existing or new), or None when nothing applies.
    Never fails the enrolment because of a concurrent creation: the loser of the race simply finds the winner's row.
    """
    if not is_female(cur, sangha_sevi_pk):
        return None
    existing = find_local_mahila_sangha(cur, organization_pk)
    if existing is not None:
        return existing
    cur.execute("SAVEPOINT local_mahila_create")
    try:
        new_pk = _insert(cur, organization_pk, None)
    except psycopg2.errors.UniqueViolation:
        cur.execute("ROLLBACK TO SAVEPOINT local_mahila_create")
        return find_local_mahila_sangha(cur, organization_pk)
    cur.execute("RELEASE SAVEPOINT local_mahila_create")
    log_audit(cur, action="CREATE", table_name="organization", record_pk=new_pk, module="organization", is_success=True,
              summary="Created the Sakha's Mahila Sangha automatically (a woman's Sakha affiliation was recorded)",
              detail={"source": "AUTOMATIC", "sakha_pk": str(organization_pk), "sangha_sevi_pk": str(sangha_sevi_pk)})
    return new_pk
