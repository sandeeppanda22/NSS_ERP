"""
Owner 20-12-2026: who may assign which role. The NSS ERP Administrator and the Kendra Administrator anything; an organization's office
bearer only through the admin role his SEAT gives, only that level's roles, only to that level's members ("only the person who has
received the role via seat can assign - everywhere"). DB-free: the pure rule, the seat filter, the Python / JS lists, the wiring and the
seed rows. The DB tests are tests/api/test_admin_scope.py::TestASakhaAdminAssignsTheSakhaRoles.
"""
import inspect
import json
import re
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

from api.routers import admin, auth
from api.services import role_assignment as RA
from api.services.rbac_service import SEAT_ONLY_ROLES

ROOT = Path(__file__).resolve().parents[2]
ADMIN_JS = (ROOT / "frontend" / "assets" / "js" / "admin.js").read_text()
ADMIN_HTML = (ROOT / "frontend" / "admin.html").read_text()
SEED = (ROOT / "database" / "seed" / "00_bootstrap" / "03_role_permission.sql").read_text()


def grant(admin_role, org=None):
    roles, receiver = RA.ASSIGNING_ADMIN_ROLES[admin_role]
    return {"admin_role": admin_role, "roles": roles, "organization_pk": org, "receiver": receiver}


def member(home="s1", parent="a1", woman=False):
    return {"is_member": True, "home_sakha": home, "home_parent": parent, "is_woman": woman}


SAKHA = [grant("NSS_ERP_SAKHA_ADMIN", "s1")]
ANCHALIKA = [grant("NSS_ERP_ANCHALIKA_ADMIN", "a1")]


class TestTheSakhaRule:
    @pytest.mark.parametrize("role", RA.SAKHA_ASSIGNABLE_ROLES)
    def test_a_sakha_role_for_his_own_member(self, role):
        assert RA.role_problem(role, "s1", SAKHA, member()) is None

    def test_not_another_role(self):
        assert "only these roles" in RA.role_problem("NSS_ERP_KENDRA_ADMIN", None, SAKHA, member())

    def test_not_another_sakha(self):
        assert "your own organization" in RA.role_problem("NSS_ERP_ATTENDANCE_MARKER", "s2", SAKHA, member(home="s2"))

    def test_not_a_member_of_another_sakha(self):
        assert "home Sakha is your Sakha" in RA.role_problem("NSS_ERP_ATTENDANCE_MARKER", "s1", SAKHA, member(home="s2"))

    def test_not_someone_with_no_membership(self):
        assert RA.role_problem("NSS_ERP_ATTENDANCE_MARKER", "s1", SAKHA, {"is_member": False}) is not None

    def test_removing_says_remove(self):
        assert "can remove" in RA.role_problem("NSS_ERP_ADMIN", None, SAKHA, member(), removing=True)


class TestTheOtherLevels:
    def test_anchalika_gives_its_own_role_to_members_under_it(self):
        assert RA.role_problem("NSS_ERP_ANCHALIKA_ADMIN", "a1", ANCHALIKA, member(parent="a1")) is None

    def test_anchalika_never_a_sakha_role(self):
        assert "only these roles" in RA.role_problem("NSS_ERP_SAKHA_ADMIN", "s1", ANCHALIKA, member(parent="a1"))

    def test_anchalika_not_to_a_member_of_another_anchalika(self):
        assert "under your organization" in RA.role_problem("NSS_ERP_ANCHALIKA_ADMIN", "a1", ANCHALIKA, member(parent="a2"))

    def test_zilla_is_like_anchalika(self):
        assert RA.ASSIGNING_ADMIN_ROLES["NSS_ERP_ZILLA_ADMIN"] == (("NSS_ERP_ZILLA_ADMIN",), "UNDER")

    def test_kendra_mahila_gives_its_role_to_women_only(self):
        g = [grant("NSS_ERP_KENDRA_MAHILA_SANGHA_ADMIN")]
        assert RA.role_problem("NSS_ERP_KENDRA_MAHILA_SANGHA_ADMIN", None, g, member(woman=True)) is None
        assert "woman member" in RA.role_problem("NSS_ERP_KENDRA_MAHILA_SANGHA_ADMIN", None, g, member(woman=False))

    def test_advisory_board_gives_its_role_to_any_member(self):
        g = [grant("NSS_ERP_ADVISORY_BOARD_ADMIN")]
        assert RA.role_problem("NSS_ERP_ADVISORY_BOARD_ADMIN", None, g, member()) is None

    def test_patha_chakra_gives_its_role_to_its_own_members_only(self):
        """Owner 20-12-2026 (ORG-BR-119): its office bearers, by seat, give its admin role to its own ACTIVE members."""
        g = [grant("NSS_ERP_PATHA_CHAKRA_ADMIN", "pc1")]
        assert RA.role_problem("NSS_ERP_PATHA_CHAKRA_ADMIN", "pc1", g, {**member(), "patha_chakra": "pc1"}) is None
        assert "member of your Patha Chakra" in RA.role_problem("NSS_ERP_PATHA_CHAKRA_ADMIN", "pc1", g, {**member(), "patha_chakra": "pc2"})
        assert "member of your Patha Chakra" in RA.role_problem("NSS_ERP_PATHA_CHAKRA_ADMIN", "pc1", g, {**member(), "patha_chakra": None})

    def test_the_receiver_facts_read_the_patha_chakra_membership(self):
        src = inspect.getsource(RA.receiver_facts)
        assert "nss.patha_chakra_member m" in src and "VALID_PATRA_SQL('m.sangha_sevi_pk')" in src

    def test_no_seat_only_role_is_ever_given(self):
        assert not {r for roles, _ in RA.ASSIGNING_ADMIN_ROLES.values() for r in roles} & SEAT_ONLY_ROLES

    def test_nothing_without_a_seat(self):
        assert "by seat" in RA.role_problem("NSS_ERP_ATTENDANCE_MARKER", "s1", [], member())


class TestSeatOnly:
    def _user(self, *scopes):
        return NS(scopes=[NS(role_code=c, user_role_pk=pk, organization_pk=org) for c, pk, org in scopes])

    def test_an_assigned_admin_role_gives_no_grant(self):
        assert RA.seat_grants(None, self._user(("NSS_ERP_ANCHALIKA_ADMIN", "ur1", "a1"))) == []

    def test_a_seat_admin_role_gives_its_grant(self):
        got = RA.seat_grants(None, self._user(("NSS_ERP_ADVISORY_BOARD_ADMIN", None, None)))
        assert got == [grant("NSS_ERP_ADVISORY_BOARD_ADMIN")]

    def test_a_sakha_seat_on_a_wing_gives_nothing(self):
        class Cur:
            def execute(self, *a): pass
            def fetchall(self): return []          # the org is not a Sakha Sangha / Sakha Asana
        assert RA.seat_grants(Cur(), self._user(("NSS_ERP_SAKHA_ADMIN", None, "sevak1"))) == []

    def test_full_reach(self):
        def user(*codes):
            return NS(scopes=[NS(role_code=c) for c in codes])
        assert RA.has_full_reach(user("NSS_ERP_ADMIN")) and RA.has_full_reach(user("NSS_ERP_KENDRA_ADMIN"))
        assert not RA.has_full_reach(user("NSS_ERP_SAKHA_ADMIN", "NSS_ERP_AUDITOR"))


class TestWiring:
    def test_assign_and_revoke_check_it(self):
        for fn, extra in ((admin.assign_role, ""), (admin.revoke_role, "removing=True")):
            src = inspect.getsource(fn)
            for piece in ("role_assignment.has_full_reach(user)", "role_assignment.role_problem(", "role_assignment.seat_grants(cur, user)",
                          "role_assignment.receiver_facts(cur, user_account_pk)", extra):
                assert piece in src, (fn.__name__, piece)

    def test_me_says_which_roles_come_from_a_seat(self):
        assert "by_seat=s.user_role_pk is None" in inspect.getsource(auth.me)

    def test_the_seed_grants_the_permission(self):
        for role in ("NSS_ERP_SAKHA_ADMIN", "NSS_ERP_ANCHALIKA_ADMIN", "NSS_ERP_ZILLA_ADMIN"):
            assert f"('{role}', 'ADMIN_ROLE_MANAGE')" in SEED, role

    @pytest.mark.parametrize("script", ["database/scripts/02_build.sh", "database/scripts/02_build.ps1", "render_build.sh"])
    def test_no_separate_patch_is_wired(self, script):
        assert "14_sakha_admin_role_manage_patch.sql" not in (ROOT / script).read_text()


class TestThePage:
    def _js_list(self, name):
        m = re.search(rf"const {name} = (\[[^\]]*\]);", ADMIN_JS)
        assert m, name
        return tuple(json.loads(m.group(1)))

    def test_the_lists_match_the_server(self):
        assert self._js_list("SAKHA_ASSIGNABLE_ROLES") == RA.SAKHA_ASSIGNABLE_ROLES
        assert self._js_list("ROLE_FULL_MANAGERS") == RA.FULL_ROLE_MANAGERS
        block = re.search(r"const ASSIGNING_ADMIN_ROLES = \{(.*?)\n\};", ADMIN_JS, re.S).group(1)
        for admin_role, (roles, receiver) in RA.ASSIGNING_ADMIN_ROLES.items():
            line = next(l for l in block.splitlines() if l.strip().startswith(admin_role + ":"))
            assert f'receiver: "{receiver}"' in line, admin_role
            listed = re.search(r"roles: (\[[^\]]*\]|SAKHA_ASSIGNABLE_ROLES)", line).group(1)
            got = RA.SAKHA_ASSIGNABLE_ROLES if listed == "SAKHA_ASSIGNABLE_ROLES" else tuple(json.loads(listed))
            assert got == roles, admin_role
        assert set(re.findall(r"^\s+(NSS_ERP_[A-Z_]+):", block, re.M)) == set(RA.ASSIGNING_ADMIN_ROLES)

    def test_only_seat_roles_count_on_the_page(self):
        assert ".filter(s => s.by_seat && ASSIGNING_ADMIN_ROLES[s.role_code])" in ADMIN_JS

    def test_the_buttons_follow_the_member(self):
        assert 'x-show="canManageRolesOf(selectedUser)"' in ADMIN_HTML and "canRevokeRole(selectedUser, r)" in ADMIN_HTML
        assert 'x-show="canManageRoles"' not in ADMIN_HTML

    def test_the_popup_offers_only_what_the_seat_gives(self):
        assert "!this.roleFullReach && !this._roleTargetGrants.some(g => g.roles.includes(role.role_code))" in ADMIN_JS
        assert "const own = this._roleTargetGrants.map(g => g.organization_pk).filter(Boolean);" in ADMIN_JS
