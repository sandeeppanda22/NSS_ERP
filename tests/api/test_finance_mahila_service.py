"""
Finance — the central Mahila Sangha (owner decision 2026-12-09; Mahila Bye-Law 6(ii)(e), 6(vi), 6(viii), 7, 9). DB-free: the pure rules, the DDL / seed / rule
wiring and the source of the member-payment and screen changes. The end-to-end behaviour is in tests/api/test_finance_mahila.py (needs a database).

  1. the annual AUDIT has its own four steps (the Governing Body approves directly; nothing is filed to the Advisory Board);
  2. the annual BUDGET is a plain plan, like a Sakha's;
  3. the Treasurer and the Secretary hold the finance-administrator role BY SEAT, the President and Joint Secretary a view-only one;
  4. a FEMALE member may pay the Mahila Sangha's Pranami.
"""

import inspect
import re
from datetime import date, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from api.routers import finance as F
from api.routers import finance_upi as U
from api.schemas import finance as S
from api.services import finance_audit as A
from api.services import finance_authority as FA
from api.services import finance_budget as B
from api.services import rbac_service

ROOT = Path(__file__).resolve().parents[2]
DDL = (ROOT / "database/ddl/14_finance/27_finance_year_audit.sql").read_text(encoding="utf-8")
ROLES_SEED = (ROOT / "database/seed/00_bootstrap/11_finance_admin_roles_patch.sql").read_text(encoding="utf-8")
TODAY = date.today()
D = lambda n: TODAY - timedelta(days=n)       # noqa: E731  (n days ago)


def _audit(status=A.APPOINTED, basis="MAHILA", **kw):
    base = {"finance_year_audit_pk": "p", "audit_basis": basis, "status": status, "appointed_on": D(50), "report_date": None, "gb_placed_on": None,
            "approved_on": None, "report_reference": None, "report_link": None, "auditor_name": "A. Auditor", "auditor_firm": None, "year_code": "2025-26"}
    base.update(kw)
    return base


def L(n):
    """A HELD meeting n days ago and its decision, as meeting_service.resolve_step returns it (SOL-GOV-006 M-17)."""
    return {"meeting_pk": "M", "decision_pk": "DEC", "meeting_date": D(n), "meeting_id": "GM1", "decision_id": "GMD1"}


class _Cur:
    """Records the UPDATE the service writes (no database)."""
    def __init__(self):
        self.sql, self.params = None, None

    def execute(self, sql, params=None):
        self.sql, self.params = sql, params


# ═══════════════════════════════════════════════════════════════════════
# 1. The annual audit (REF-MS-9)
# ═══════════════════════════════════════════════════════════════════════

class TestTheMahilaAuditHasFourSteps:
    def test_the_step_lists(self):
        assert A.MAHILA_STEP_ORDER == (A.APPOINTED, A.REPORT_RECEIVED, A.APPROVED, A.PLACED_BEFORE_GENERAL_BODY)
        assert A.STEP_ORDER == S.AUDIT_STATUSES                                  # the Kendra's five are unchanged
        assert set(A.MAHILA_STEP_ORDER) <= set(S.AUDIT_STATUSES)
        assert A.STEP_ORDERS == {FA.KENDRA: A.STEP_ORDER, FA.MAHILA: A.MAHILA_STEP_ORDER}

    def test_the_governing_body_approves_straight_after_the_report(self):
        cur = _Cur()
        A.approve(cur, "actor", _audit(A.REPORT_RECEIVED, report_date=D(40)), link=L(20))
        assert A.APPROVED in cur.params and "DEC" in cur.params

    def test_the_general_body_comes_only_after_that_approval(self):
        with pytest.raises(HTTPException) as e:
            A.place_before_general_body(_Cur(), None, _audit(A.REPORT_RECEIVED, report_date=D(40)), link=L(1))
        assert e.value.status_code == 422 and "only after" in e.value.detail
        cur = _Cur()
        A.place_before_general_body(cur, "actor", _audit(A.APPROVED, report_date=D(40), approved_on=D(20)), link=L(10))
        assert A.PLACED_BEFORE_GENERAL_BODY in cur.params

    def test_there_is_no_placement_before_the_governing_body_for_the_mahila_sangha(self):
        with pytest.raises(HTTPException) as e:
            A.validate_gb(_audit(A.REPORT_RECEIVED, report_date=D(40)))
        assert e.value.status_code == 422 and "Kendra" in e.value.detail

    def test_the_kendra_still_needs_its_placement_first(self):
        with pytest.raises(HTTPException):
            A.approve(_Cur(), None, _audit(A.REPORT_RECEIVED, basis="KENDRA", report_date=D(40)), link=L(1))
        A.validate_gb(_audit(A.REPORT_RECEIVED, basis="KENDRA", report_date=D(40)))          # allowed for the Kendra

    def test_dates_keep_the_order_and_are_never_in_the_future(self):
        with pytest.raises(HTTPException) as e:
            A.approve(_Cur(), None, _audit(A.REPORT_RECEIVED, report_date=D(10)), link=L(20))
        assert "approved by the Governing Body" in e.value.detail
        with pytest.raises(HTTPException):
            A.approve(_Cur(), None, _audit(A.REPORT_RECEIVED, report_date=D(10)), link=L(-1))

    def test_each_mahila_step_happens_in_its_own_meeting(self):
        """SOL-GOV-006 M-17: the Mahila Governing Body appoints and approves; the Mahila General Body hears the report."""
        assert A.step_purpose(A.APPROVED, FA.MAHILA) == "MAHILA_GOVERNING_BODY"
        assert A.step_purpose(A.PLACED_BEFORE_GENERAL_BODY, FA.MAHILA) == "MAHILA_GENERAL_BODY"

    def test_the_next_step_and_the_numbering(self):
        assert [A.next_step(s, FA.MAHILA) is None for s in A.MAHILA_STEP_ORDER] == [False, False, False, True]
        assert "final approval" in A.next_step(A.REPORT_RECEIVED, FA.MAHILA)
        assert "Advisory Board" in A.next_step(A.PLACED_BEFORE_GB, FA.KENDRA)
        shown = A.present(_audit(A.APPROVED, report_date=D(40), approved_on=D(20)))
        assert (shown["step_number"], shown["steps_total"]) == (3, 4)
        kendra = A.present(_audit(A.APPROVED, basis="KENDRA", report_date=D(40), gb_placed_on=D(30), approved_on=D(20)))
        assert (kendra["step_number"], kendra["steps_total"]) == (4, 5)

    def test_clause_17_is_the_kendras_only(self):
        cur = _Cur()
        out = A.exempt_payments(cur, _audit())
        assert out["count"] == 0 and out["total"] == 0 and cur.sql is None               # nothing is even asked for the Mahila Sangha

    def test_the_bad_date_chain_label_defaults_to_the_kendras(self):
        with pytest.raises(HTTPException) as e:
            A.check_dates_in_order(report_date=D(1), approved_on=D(5))
        assert "combined meeting" in e.value.detail


class _OrgCur:
    """require_audit_holder / holder_kind ask basis_for_org (patched) and, for a Sakha, one organization-type query."""
    def __init__(self, type_code=None):
        self.type_code = type_code

    def execute(self, sql, params=None):
        pass

    def fetchone(self):
        return (self.type_code,) if self.type_code else None


class TestWhoHasAnAudit:
    @pytest.mark.parametrize("basis", [FA.KENDRA, FA.MAHILA])
    def test_the_kendra_and_the_central_mahila_sangha(self, monkeypatch, basis):
        monkeypatch.setattr(FA, "basis_for_org", lambda cur, org: basis)
        assert A.require_audit_holder(_OrgCur(), "org") == basis

    def test_no_other_level_has_one(self, monkeypatch):
        monkeypatch.setattr(FA, "basis_for_org", lambda cur, org: None)
        with pytest.raises(HTTPException) as e:
            A.require_audit_holder(_OrgCur(), "org")
        assert e.value.status_code == 422 and "FIN-BR-044" in e.value.detail

    def test_create_records_the_basis(self):
        assert "audit_basis" in inspect.getsource(A.create) and 'basis: str = FA.KENDRA' in inspect.getsource(A.create)

    def test_the_response_carries_the_basis(self):
        assert "audit_basis" in S.AuditResponse.model_fields and "organization_pk" in S.AuditCreate.model_fields


class TestTheAuditTable:
    def test_the_ddl_knows_the_basis_and_the_mahila_steps(self):
        assert re.search(r"audit_basis VARCHAR\(10\) NOT NULL\s+DEFAULT 'KENDRA'", DDL)
        assert "CHECK (audit_basis IN ('KENDRA', 'MAHILA'))" in DDL
        gb = re.search(r"CONSTRAINT chk_finance_year_audit_gb(.*?)\n    CONSTRAINT chk_finance_year_audit_approval", DDL, re.S).group(1)
        assert "audit_basis = 'KENDRA'" in gb and "audit_basis = 'MAHILA' AND status <> 'PLACED_BEFORE_GB'" in gb
        assert "gb_placed_on IS NULL AND gb_meeting_pk IS NULL AND gb_decision_pk IS NULL" in " ".join(gb.split("audit_basis = 'MAHILA'")[1].split())

    def test_no_alter_statement_in_the_table_file(self):
        assert "ALTER TABLE" not in "\n".join(line for line in DDL.splitlines() if not line.strip().startswith("--"))


# ═══════════════════════════════════════════════════════════════════════
# 2. The annual budget estimate (6(ii)(e)): a plain plan
# ═══════════════════════════════════════════════════════════════════════

class TestTheMahilaBudgetIsAPlainPlan:
    @pytest.mark.parametrize("basis,expected", [(FA.KENDRA, "KENDRA"), (FA.MAHILA, "MAHILA")])
    def test_holder_kind(self, monkeypatch, basis, expected):
        monkeypatch.setattr(FA, "basis_for_org", lambda cur, org: basis)
        assert B.holder_kind(_OrgCur(), "org") == expected

    def test_a_sakha_is_still_a_holder_and_another_level_is_not(self, monkeypatch):
        monkeypatch.setattr(FA, "basis_for_org", lambda cur, org: None)
        assert B.holder_kind(_OrgCur("SAKHA_SANGHA"), "org") == "SAKHA"
        assert B.holder_kind(_OrgCur("ZILLA_SANGHA"), "org") is None
        with pytest.raises(HTTPException) as e:
            B.require_budget_holder(_OrgCur("ZILLA_SANGHA"), "org")
        assert "Mahila" in e.value.detail and "FIN-BR-044" in e.value.detail

    def test_only_the_kendra_has_steps(self):
        from api.services import finance_budget

        assert "(od.value_code = 'KENDRA') AS has_steps" in inspect.getsource(finance_budget)
        assert B.next_step("DRAFT", 1, has_steps=False) is None                         # a plan has no step to take
        assert B.next_step("DRAFT", 1, has_steps=True) is not None                      # the Kendra's does
        assert B.changes_need_reason("PASSED", has_steps=False) is False                # no reason for a change to a plan
        with pytest.raises(HTTPException):
            B.require_steps({"has_steps": False})


# ═══════════════════════════════════════════════════════════════════════
# 3. Access by seat
# ═══════════════════════════════════════════════════════════════════════

class TestFinanceAccessBySeat:
    RULES = rbac_service._COMPOSITE_GRANT_RULES_SQL

    def test_the_treasurer_and_the_secretary_are_the_administrators(self):
        m = re.search(r"\('MAHILA_PARICHALANA_MANDALI',\s+TRUE,\s+ARRAY\[([^\]]*)\],\s+'NSS_ERP_MAHILA_FINANCE_ADMIN',\s+'NULL'\)", self.RULES)
        assert m and set(re.findall(r"'(\w+)'", m.group(1))) == {"TREASURER", "SECRETARY"}

    def test_the_president_and_the_joint_secretary_only_view(self):
        m = re.search(r"\('MAHILA_PARICHALANA_MANDALI',\s+TRUE,\s+ARRAY\[([^\]]*)\],\s+'NSS_ERP_MAHILA_FINANCE_VIEWER',\s+'NULL'\)", self.RULES)
        assert m and set(re.findall(r"'(\w+)'", m.group(1))) == {"PRESIDENT", "JOINT_SECRETARY"}

    def test_only_the_central_body_gets_a_finance_role(self):
        for role in ("NSS_ERP_MAHILA_FINANCE_ADMIN", "NSS_ERP_MAHILA_FINANCE_VIEWER"):
            row = re.search(r"\('MAHILA_PARICHALANA_MANDALI',\s+(\w+),[^)]*?'" + role + "'", self.RULES, re.S)
            assert row and row.group(1) == "TRUE"                   # requires_org_null: the per-Sakha local body is excluded

    def test_the_roles_and_their_permissions(self):
        for role in ("NSS_ERP_MAHILA_FINANCE_ADMIN", "NSS_ERP_MAHILA_FINANCE_VIEWER"):
            assert f"'{role}'" in ROLES_SEED
        grants = set(re.findall(r"\('(NSS_ERP_MAHILA_FINANCE_[A-Z]+)',\s+'(FINANCE_[A-Z]+)'\)", ROLES_SEED))
        assert {p for r, p in grants if r.endswith("ADMIN")} == {"FINANCE_VIEW", "FINANCE_MANAGE", "FINANCE_CONFIGURE"}      # no APPROVE: the seats approve
        assert {p for r, p in grants if r.endswith("VIEWER")} == {"FINANCE_VIEW"}
        assert ROLES_SEED.count("'KENDRA_MAHILA_SANGHA'") == 2

    def test_the_administrator_is_a_finance_administrator_the_viewer_is_not(self):
        assert "NSS_ERP_MAHILA_FINANCE_ADMIN" in F.FINANCE_ADMIN_ROLES and "NSS_ERP_MAHILA_FINANCE_VIEWER" not in F.FINANCE_ADMIN_ROLES
        ctx = rbac_service.UserContext
        scope = lambda role: [rbac_service.ScopeInfo(user_role_pk=None, role_code=role, scope_level="KENDRA_MAHILA_SANGHA", organization_pk=None)]  # noqa: E731

        class Cur:
            def execute(self, *a, **k): pass
            def fetchall(self): return []
            def fetchone(self): return None

        admin = ctx(user_account_pk="u", person_pk="p", scopes=scope("NSS_ERP_MAHILA_FINANCE_ADMIN"))
        viewer = ctx(user_account_pk="u", person_pk="p", scopes=scope("NSS_ERP_MAHILA_FINANCE_VIEWER"))
        assert F._is_finance_admin(Cur(), admin) is True
        assert F._is_finance_admin(Cur(), viewer) is False

    def test_the_reference_tells_the_page_which_mahila_sangha_the_caller_reaches(self):
        assert "mahila_organization" in S.FinanceReference.model_fields
        assert "mahila_organization_of(cur, user)" in inspect.getsource(F.reference)

    def test_the_central_mahila_organization_query(self):
        class Cur:
            def __init__(self, row): self.row, self.sql, self.params = row, None, None
            def execute(self, sql, params=None): self.sql, self.params = " ".join(sql.split()), params
            def fetchone(self): return self.row

        found = Cur(("pk-1", "Nilachala Saraswata Mahila Sangha"))
        assert FA.central_mahila_organization(found) == {"organization_pk": "pk-1", "organization_name": "Nilachala Saraswata Mahila Sangha"}
        assert found.params == ("MAHILA_SANGHA", "KENDRA") and "o.parent_organization_pk" in found.sql
        assert FA.central_mahila_organization(Cur(None)) is None

    def test_mahila_organization_of_respects_the_callers_reach(self, monkeypatch):
        org = {"organization_pk": "m1", "organization_name": "Mahila"}
        monkeypatch.setattr(FA, "central_mahila_organization", lambda cur: org)
        user = SimpleNamespace()
        for reach, expected in ((None, org), ({"m1", "x"}, org), ({"x"}, None)):
            monkeypatch.setattr(F, "actor_scope_org_pks", lambda cur, u, r=reach: r)
            assert F.mahila_organization_of(None, user) == expected
        monkeypatch.setattr(FA, "central_mahila_organization", lambda cur: None)
        assert F.mahila_organization_of(None, user) is None


# ═══════════════════════════════════════════════════════════════════════
# 4. Member Pranami
# ═══════════════════════════════════════════════════════════════════════

class TestAFemaleMemberMayPayTheMahilaSangha:
    class Cur:
        def __init__(self, female):
            self.female, self.last = female, ""

        def execute(self, sql, params=None):
            self.last = " ".join(sql.split())

        def fetchone(self):
            if "FROM nss.sangha_sevi" in self.last:
                return ("sakha-1",)
            if "g.value_code = 'FEMALE'" in self.last:
                return (1,) if self.female else None
            return None

        def fetchall(self):
            return [("kendra-1",)] if "value_code = 'KENDRA'" in self.last else []

    def _user(self):
        return SimpleNamespace(sangha_sevi_pk="ss", person_pk="person-1")

    def test_a_woman_sees_the_mahila_sangha_after_her_sakha_and_the_kendra(self, monkeypatch):
        monkeypatch.setattr(FA, "central_mahila_organization", lambda cur: {"organization_pk": "mahila-1", "organization_name": "M"})
        assert U._member_destinations(self.Cur(True), self._user()) == ["sakha-1", "kendra-1", "mahila-1"]

    def test_anyone_else_does_not(self, monkeypatch):
        monkeypatch.setattr(FA, "central_mahila_organization", lambda cur: {"organization_pk": "mahila-1", "organization_name": "M"})
        assert U._member_destinations(self.Cur(False), self._user()) == ["sakha-1", "kendra-1"]

    def test_no_central_mahila_sangha_means_nothing_extra(self, monkeypatch):
        monkeypatch.setattr(FA, "central_mahila_organization", lambda cur: None)
        assert U._member_destinations(self.Cur(True), self._user()) == ["sakha-1", "kendra-1"]

    def test_the_own_sakha_stays_first_and_is_never_listed_twice(self, monkeypatch):
        monkeypatch.setattr(FA, "central_mahila_organization", lambda cur: {"organization_pk": "sakha-1", "organization_name": "M"})
        assert U._member_destinations(self.Cur(True), self._user())[0] == "sakha-1"
        assert U._member_destinations(self.Cur(True), self._user()).count("sakha-1") == 1
