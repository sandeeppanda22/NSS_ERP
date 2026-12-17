"""
NSS ERP — DB-free: roles that only come from a seat are never assigned by hand (owner 2026-12-17).

The Sakha Treasurer's finance role and the central Mahila Sangha's two finance roles are granted live by the §63 composite rules
(api/services/rbac_service.py). One list, rbac_service.SEAT_ONLY_ROLES, says so; Assign Role refuses them (api/routers/admin.py),
GET /bootstrap/roles marks them `assignable: false` and the Assign Role dropdown hides them (admin.js `assignableRoles`).
Run with --noconftest.
"""
import inspect
import re
from pathlib import Path

from api.services import rbac_service as R

ROOT = Path(__file__).resolve().parents[2]
ADMIN_JS = (ROOT / "frontend" / "assets" / "js" / "admin.js").read_text(encoding="utf-8")


def _rule_roles() -> set[str]:
    return set(re.findall(r"'(NSS_ERP_[A-Z_]+)'", R._COMPOSITE_GRANT_RULES_SQL))


def test_the_seat_only_roles_are_the_three_finance_roles_given_by_seat():
    assert R.SEAT_ONLY_ROLES == {"NSS_ERP_SAKHA_TREASURER", "NSS_ERP_MAHILA_FINANCE_ADMIN", "NSS_ERP_MAHILA_FINANCE_VIEWER"}
    assert R.SEAT_ONLY_ROLES <= _rule_roles()                    # each one IS given by a seat - nobody would be left without a way in


def test_the_assignable_finance_and_admin_roles_stay_assignable():
    # Owner 2026-11-22: the Sakha / Kendra Finance admin roles are assigned like any role (and also come by seat).
    for code in ("NSS_ERP_SAKHA_FINANCE_ADMIN", "NSS_ERP_KENDRA_FINANCE_ADMIN", "NSS_ERP_SAKHA_ADMIN", "NSS_ERP_KENDRA_ADMIN"):
        assert code not in R.SEAT_ONLY_ROLES, code


def test_assign_role_refuses_them_before_any_scope_check():
    from api.routers.admin import assign_role
    src = inspect.getsource(assign_role)
    assert "body.role_code in SEAT_ONLY_ROLES" in src and "HTTP_422_UNPROCESSABLE_CONTENT" in src
    assert src.index("SEAT_ONLY_ROLES") < src.index("body.scope_level != role_scope_level")


def test_the_role_list_says_which_roles_are_assignable():
    from api.routers.bootstrap import list_roles
    from api.schemas.bootstrap import RoleResponse
    assert RoleResponse.model_fields["assignable"].default is True
    assert "r.role_code not in SEAT_ONLY_ROLES" in inspect.getsource(list_roles)


def test_the_dropdown_hides_them():
    body = ADMIN_JS[ADMIN_JS.index("get assignableRoles()"):ADMIN_JS.index("get roleSuggestedOrg()")]
    assert "if (role.assignable === false) return false;" in body


def test_the_dropdown_groups_the_roles_by_kind():
    assert 'const ROLE_GROUPS = [' in ADMIN_JS and 'get assignableRoleGroups()' in ADMIN_JS
    for key in ('"ADMIN"', '"FINANCE"', '"SYSTEM"', '"OTHER"'):
        assert 'key: ' + key in ADMIN_JS
    html = (ROOT / "frontend" / "admin.html").read_text(encoding="utf-8")
    assert 'x-for="group in assignableRoleGroups"' in html and '<optgroup :label="group.label">' in html
    assert 'x-for="role in assignableRoles"' not in html
