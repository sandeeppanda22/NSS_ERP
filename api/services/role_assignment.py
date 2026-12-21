"""
NSS ERP - who may assign / remove which role (owner 20-12-2026).

The rule, in the owner's words: "Treasurer has admin access, but Assign Role is not showing" -> "every Sakha-specific role" -> extended to
the other organisation admins, and "only the person who has received the role via seat can assign - everywhere".

  * The NSS ERP Administrator and the Kendra Administrator assign anything, anywhere (unchanged; in this organisation the Kendra
    Administrator, held by the Kendra Governing Body, ranks above the NSS ERP Administrator - owner 20-12-2026).
  * An organisation admin assigns ONLY through an admin role he holds BY HIS SEAT (a §63 composite grant, user_role_pk None) - an admin
    role given by hand assigns nothing:
      - Sakha (Sakha Sangha / Sakha Asana) Governing Body - President, Secretary, Treasurer (NSS_ERP_SAKHA_ADMIN):
        Sakha Administrator, Attendance Marker, Sakha Finance Administrator, for that Sakha, to members whose home Sakha it is.
      - Anchalika / Zilla Governing Body (NSS_ERP_ANCHALIKA_ADMIN / NSS_ERP_ZILLA_ADMIN): only that same role, for that Anchalika /
        Zilla, to members whose home Sakha is directly under it. Never a Sakha role.
      - central Mahila Parichalana Mandali (NSS_ERP_KENDRA_MAHILA_SANGHA_ADMIN): only that role, to women members. Not a local Mahila
        Sangha's admin role.
      - Advisory Board - President, Secretary (NSS_ERP_ADVISORY_BOARD_ADMIN): only that role, to any member.
      - Patha Chakra Governing Body (NSS_ERP_PATHA_CHAKRA_ADMIN): only that role, for that Patha Chakra, to its own ACTIVE members
        (ORG-BR-119; patha_chakra_member). Server rule only for now - no ADMIN_ROLE_MANAGE grant and no screen yet, like the Mahila
        and Advisory Board admins (none of them can open a member's account).
      - The Sakha Admin role a WING gives (Sevak Sangha / local Mahila Sangha) assigns nothing.
  * Seat-only roles (rbac_service.SEAT_ONLY_ROLES) are never assigned by hand by anyone (admin.py refuses them first); nobody assigns to
    himself (admin.py's existing guard).

One place: admin.py::assign_role / revoke_role call ``role_problem``; the page has a copy of the lists in admin.js (parity-tested). The
permission (ADMIN_ROLE_MANAGE on the organisation admin roles) is rows in seed/00_bootstrap/03_role_permission.sql.
"""
from api.helpers import SAKHA_LIKE_ORG_TYPES

# The roles a Sakha Administrator (by seat) may give and take away inside his own Sakha.
SAKHA_ASSIGNABLE_ROLES = ("NSS_ERP_SAKHA_ADMIN", "NSS_ERP_ATTENDANCE_MARKER", "NSS_ERP_SAKHA_FINANCE_ADMIN")

# Roles whose holder assigns any role anywhere (they carry ADMIN_ROLE_MANAGE NSS-wide).
FULL_ROLE_MANAGERS = ("NSS_ERP_ADMIN", "NSS_ERP_KENDRA_ADMIN")

# Organisation admin role held BY SEAT -> (the roles it may assign, who may receive them):
#   HOME  = members whose home Sakha is the admin's organisation      UNDER = members whose home Sakha is directly under it
#   WOMEN = women members (any Sakha)                                  ANY   = any member
ASSIGNING_ADMIN_ROLES = {
    "NSS_ERP_SAKHA_ADMIN": (SAKHA_ASSIGNABLE_ROLES, "HOME"),
    "NSS_ERP_ANCHALIKA_ADMIN": (("NSS_ERP_ANCHALIKA_ADMIN",), "UNDER"),
    "NSS_ERP_ZILLA_ADMIN": (("NSS_ERP_ZILLA_ADMIN",), "UNDER"),
    "NSS_ERP_KENDRA_MAHILA_SANGHA_ADMIN": (("NSS_ERP_KENDRA_MAHILA_SANGHA_ADMIN",), "WOMEN"),
    "NSS_ERP_ADVISORY_BOARD_ADMIN": (("NSS_ERP_ADVISORY_BOARD_ADMIN",), "ANY"),
    # Owner 20-12-2026 (ORG-BR-119): the Patha Chakra's seated office bearers give its admin role to its own ACTIVE members.
    "NSS_ERP_PATHA_CHAKRA_ADMIN": (("NSS_ERP_PATHA_CHAKRA_ADMIN",), "PC_MEMBER"),
}


def has_full_reach(user) -> bool:
    """True for the NSS ERP Administrator and the Kendra Administrator (assigned, or by a Kendra Governing Body seat)."""
    return any(s.role_code in FULL_ROLE_MANAGERS for s in user.scopes)


def seat_grants(cur, user) -> list[dict]:
    """
    What this user may assign BY SEAT: one entry per admin role he holds from a governance seat (user_role_pk None), as
    {admin_role, roles, organization_pk, receiver}. A Sakha Admin role on a wing (not a Sakha Sangha / Sakha Asana) is left out.
    """
    seat_scopes = [s for s in user.scopes if s.user_role_pk is None and s.role_code in ASSIGNING_ADMIN_ROLES]
    if not seat_scopes:
        return []
    sakha_like: set[str] = set()
    sakha_org_pks = sorted({str(s.organization_pk) for s in seat_scopes if s.role_code == "NSS_ERP_SAKHA_ADMIN" and s.organization_pk})
    if sakha_org_pks:
        cur.execute(
            """
            SELECT o.organization_pk
              FROM nss.organization o
              JOIN nss.master_data md ON md.master_data_pk = o.organization_type_master_data_pk
             WHERE o.organization_pk = ANY(%s::uuid[]) AND o.is_active = TRUE AND md.value_code = ANY(%s)
            """,
            (sakha_org_pks, list(SAKHA_LIKE_ORG_TYPES)),
        )
        sakha_like = {str(r[0]) for r in cur.fetchall()}
    grants = []
    for s in seat_scopes:
        org = str(s.organization_pk) if s.organization_pk else None
        if s.role_code == "NSS_ERP_SAKHA_ADMIN" and org not in sakha_like:
            continue
        roles, receiver = ASSIGNING_ADMIN_ROLES[s.role_code]
        grants.append({"admin_role": s.role_code, "roles": roles, "organization_pk": org, "receiver": receiver})
    return grants


def receiver_facts(cur, user_account_pk) -> dict:
    """The target account's facts the rule needs: home Sakha, that Sakha's parent, woman or not, member or not, and the Patha Chakra
    he is an ACTIVE member of with a valid Parichaya Patra (patha_chakra_service.VALID_PATRA_SQL)."""
    from api.services.patha_chakra_service import VALID_PATRA_SQL
    cur.execute(
        f"""
        SELECT ss.organization_pk, o.parent_organization_pk, (g.value_code = 'FEMALE') AS is_woman,
               (SELECT m.organization_pk FROM nss.patha_chakra_member m
                 WHERE m.sangha_sevi_pk = ss.sangha_sevi_pk AND m.member_status = 'ACTIVE' AND m.is_active
                   AND {VALID_PATRA_SQL('m.sangha_sevi_pk')} LIMIT 1) AS patha_chakra_pk
          FROM nss.user_account ua
          JOIN nss.person p ON p.person_pk = ua.person_pk
          LEFT JOIN nss.master_data g ON g.master_data_pk = p.gender_master_data_pk
          LEFT JOIN nss.sangha_sevi ss ON ss.person_pk = ua.person_pk AND ss.is_active = TRUE
          LEFT JOIN nss.organization o ON o.organization_pk = ss.organization_pk
         WHERE ua.user_account_pk = %s
         LIMIT 1
        """,
        (str(user_account_pk),),
    )
    row = cur.fetchone()
    if not row:
        return {"is_member": False, "home_sakha": None, "home_parent": None, "is_woman": False, "patha_chakra": None}
    return {"is_member": row[0] is not None, "home_sakha": str(row[0]) if row[0] else None,
            "home_parent": str(row[1]) if row[1] else None, "is_woman": bool(row[2]),
            "patha_chakra": str(row[3]) if row[3] else None}


_RECEIVER_TEXT = {
    "HOME": "a member whose home Sakha is your Sakha",
    "UNDER": "a member whose home Sakha is under your organization",
    "WOMEN": "a woman member",
    "ANY": "a member",
    "PC_MEMBER": "a member of your Patha Chakra",
}


def _receiver_ok(grant: dict, target: dict) -> bool:
    if not target.get("is_member"):
        return False
    kind = grant["receiver"]
    if kind == "HOME":
        return target.get("home_sakha") == grant["organization_pk"]
    if kind == "UNDER":
        return target.get("home_parent") == grant["organization_pk"]
    if kind == "WOMEN":
        return bool(target.get("is_woman"))
    if kind == "PC_MEMBER":
        return target.get("patha_chakra") is not None and target.get("patha_chakra") == grant["organization_pk"]
    return True


def role_problem(role_code: str, organization_pk, grants: list[dict], target: dict, *, removing: bool = False) -> str | None:
    """
    Why this (not fully-reaching) user may NOT assign - or remove - this role here, or None. Pure.
    *grants* = seat_grants(); *target* = receiver_facts(). The role's own organisation must be the one the seat gives
    (None for the NSS-wide Mahila / Advisory Board roles).
    """
    verb = "remove" if removing else "assign"
    if not grants:
        return (f"Only the NSS ERP Administrator, a Kendra Administrator, or an organization's office bearer holding its admin role by "
                f"seat can {verb} roles.")
    org = str(organization_pk) if organization_pk else None
    for_role = [g for g in grants if role_code in g["roles"]]
    if not for_role:
        allowed = sorted({r for g in grants for r in g["roles"]})
        return f"You can {verb} only these roles: {', '.join(allowed)}."
    for_org = [g for g in for_role if g["organization_pk"] == org]
    if not for_org:
        return f"You can {verb} this role only for your own organization."
    if not any(_receiver_ok(g, target) for g in for_org):
        return f"You can {verb} this role only for {_RECEIVER_TEXT[for_org[0]['receiver']]}."
    return None
