"""
Owner 19-12-2026: "if there is a global scope and sub scope then the funds should be created under subscope only" / "no fund for global
scope" / "scope and subscope should be hierarchy display". DB-free: the pure rule, its wiring in the router, the page's copy of it (node)
and the tree order of the scope list.
"""
import inspect
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from api.routers import finance as F
from api.services import finance_contribution as FC

ROOT = Path(__file__).resolve().parents[2]
FINANCE_JS = ROOT / "frontend" / "assets" / "js" / "finance.js"
FUNDS_JS = ROOT / "frontend" / "assets" / "js" / "finance-funds.js"
ADMIN_HTML = ROOT / "frontend" / "admin.html"


def scope(kind="EVENT", year=None, parent=None, code="EKM-EVT"):
    return {"scope_type": kind, "financial_year_pk": year, "parent_scope_pk": parent, "scope_code": code}


class TestTheRule:
    @pytest.mark.parametrize("kind", ["EVENT", "SPECIAL_PURPOSE", "RESTRICTED_FUND"])
    def test_a_global_scope_holds_no_funds(self, kind):
        problem = FC.global_scope_fund_problem(scope(kind))
        assert problem and "year sub-scope" in problem and "EKM-EVT" in problem

    def test_the_sanghas_general_scope_keeps_its_funds(self):
        assert FC.global_scope_fund_problem(scope("ORGANIZATION", code="EKM-ORG")) is None

    def test_a_year_sub_scope_holds_funds(self):
        assert FC.global_scope_fund_problem(scope(year="Y1", parent="P1", code="EKM-EVT-2")) is None

    def test_a_scope_with_a_year_holds_funds(self):
        assert FC.global_scope_fund_problem(scope("SPECIAL_PURPOSE", year="Y1")) is None

    def test_a_scope_with_sub_scopes_holds_none_even_the_general_one(self):
        assert "sub-scopes under it" in FC.global_scope_fund_problem(scope("ORGANIZATION"), has_sub_scopes=True)

    def test_only_the_general_scope_type_is_exempt(self):
        assert FC.FUND_HOLDING_GLOBAL_SCOPE_TYPES == ("ORGANIZATION",)


class TestWiring:
    def test_create_fund_checks_it_with_the_sub_scopes(self):
        src = inspect.getsource(F.create_fund)
        assert "global_scope_fund_problem(scope, _has_sub_scopes(cur, body.financial_scope_pk))" in src

    def test_a_scope_with_funds_takes_no_sub_scopes(self):
        src = inspect.getsource(F._check_parent_scope)
        assert "_has_funds(cur, parent_pk)" in src and "cannot take year sub-scopes" in src

    def test_a_scope_with_funds_cannot_become_global(self):
        src = inspect.getsource(F.update_scope)
        assert "_has_funds(cur, scope_pk)" in src and "global_scope_fund_problem(after)" in src

    def test_the_list_is_ordered_as_a_tree(self):
        src = inspect.getsource(F.list_scopes)
        assert "ORDER BY {_SCOPE_TREE_ORDER}" in src
        assert F._SCOPE_TREE_ORDER.startswith("LOWER(COALESCE(ps.scope_name, fs.scope_name))")
        assert "(fs.parent_scope_pk IS NOT NULL)" in F._SCOPE_TREE_ORDER
        assert "AS sub_scope_count" in F._SCOPE_SELECT and "ps.scope_name AS parent_scope_name" in F._SCOPE_SELECT


class TestThePage:
    def test_the_js_list_matches_the_python_one(self):
        m = re.search(r"const FUND_HOLDING_GLOBAL_SCOPE_TYPES = (\[[^\]]*\]);", FINANCE_JS.read_text())
        assert m and tuple(json.loads(m.group(1))) == FC.FUND_HOLDING_GLOBAL_SCOPE_TYPES

    def test_the_fund_form_offers_only_scopes_that_hold_funds(self):
        assert "this.finScopeHoldsFunds(s)" in FUNDS_JS.read_text()
        html = ADMIN_HTML.read_text()
        assert 'x-text="finScopeOptionLabel(sc)"' in html
        assert "finScopeHoldsFunds(finScope)" in html

    def test_the_table_is_a_tree(self):
        html = ADMIN_HTML.read_text()
        assert 'x-for="s in finScopeRows"' in html and 'x-for="s in finScopes"' not in html
        assert "finToggleScopeGroup(s.financial_scope_pk)" in html and "fin-scope-child" in html

    @pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
    def test_the_page_rule_and_the_tree_rows(self):
        # finance.js is an IIFE that installs its mixin onto window; read the object through its installer.
        js = FINANCE_JS.read_text()
        installer = re.search(r"window\.(NSS\w+)\s*=\s*\{\s*install", js)
        assert installer, "finance.js installer not found"
        name = installer.group(1)
        code = f"""
        global.window = global; global.NSS = new Proxy({{}}, {{ get: () => ({{}}) }});
        global.document = {{ addEventListener() {{}} }};
        require({json.dumps(str(FINANCE_JS))});
        const t = window.{name}.install({{}});
        const g = (o) => ({{ scope_type: 'EVENT', financial_year_pk: null, parent_scope_pk: null, sub_scope_count: 0, ...o }});
        const out = {{
          global: t.finScopeHoldsFunds(g({{}})),
          special: t.finScopeHoldsFunds(g({{ scope_type: 'SPECIAL_PURPOSE' }})),
          general: t.finScopeHoldsFunds(g({{ scope_type: 'ORGANIZATION' }})),
          generalWithSubs: t.finScopeHoldsFunds(g({{ scope_type: 'ORGANIZATION', sub_scope_count: 1 }})),
          sub: t.finScopeHoldsFunds(g({{ financial_year_pk: 'Y', parent_scope_pk: 'P' }})),
        }};
        t.finScopes = [g({{ financial_scope_pk: 'P', sub_scope_count: 1 }}), g({{ financial_scope_pk: 'C', parent_scope_pk: 'P', financial_year_pk: 'Y' }}),
                       g({{ financial_scope_pk: 'O', parent_scope_pk: 'X', financial_year_pk: 'Y' }})];
        out.rows = t.finScopeRows.map((r) => r.financial_scope_pk + (r._child ? ':child' : '') + (r._orphan ? ':orphan' : ''));
        t.finToggleScopeGroup('P');
        out.folded = t.finScopeRows.map((r) => r.financial_scope_pk);
        console.log(JSON.stringify(out));
        """
        res = subprocess.run(["node", "-e", code], capture_output=True, text=True, timeout=30)
        assert res.returncode == 0, res.stderr
        out = json.loads(res.stdout.strip().splitlines()[-1])
        assert out["global"] is False and out["special"] is False and out["generalWithSubs"] is False
        assert out["general"] is True and out["sub"] is True
        assert out["rows"] == ["P", "C:child", "O:child:orphan"]
        assert out["folded"] == ["P", "O"]
