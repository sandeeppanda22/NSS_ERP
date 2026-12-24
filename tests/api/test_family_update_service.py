"""
NSS ERP - editing a family's details (FAM-048; owner 2026-12-23: "there is no option for admin to edit the family details ... it is
scope based"). DB-free: the pure rule (family_update_values), the endpoint's wiring and the shared screen pieces. The database
behaviour - head / family admin / in-scope admin may, a plain member and an out-of-scope admin may not - is in
tests/api/test_family_ownership.py and tests/security/test_core_modules_security.py (TestScopedAdminFamilyOverride).
"""
import inspect
import re
from pathlib import Path

import pytest
from fastapi import HTTPException

from api.routers import family as R
from api.schemas.family import UpdateFamilyRequest

ROOT = Path(__file__).resolve().parents[2]
HTML = (ROOT / "frontend" / "dashboard.html").read_text(encoding="utf-8")
JS = (ROOT / "frontend" / "assets" / "js" / "dashboard.js").read_text(encoding="utf-8")
FM = (ROOT / "frontend" / "assets" / "js" / "family-manage.js").read_text(encoding="utf-8")
ADMIN = (ROOT / "frontend" / "admin.html").read_text(encoding="utf-8")
ADMIN_JS = (ROOT / "frontend" / "assets" / "js" / "admin.js").read_text(encoding="utf-8")


class TestWhatAnEditChanges:
    def test_only_the_fields_sent(self):
        assert R.family_update_values(UpdateFamilyRequest(family_name="  Panda Paribara ")) == {"family_name": "Panda Paribara"}
        assert R.family_update_values(UpdateFamilyRequest(remarks="New house")) == {"remarks": "New house"}

    def test_empty_remarks_clear_them(self):
        assert R.family_update_values(UpdateFamilyRequest(remarks="   ")) == {"remarks": None}
        assert R.family_update_values(UpdateFamilyRequest(remarks="")) == {"remarks": None}

    @pytest.mark.parametrize("body", [{"family_name": ""}, {"family_name": "   "}, {"family_name": None}])
    def test_a_blank_name_is_refused(self, body):
        with pytest.raises(HTTPException) as e:
            R.family_update_values(UpdateFamilyRequest(**body))
        assert e.value.status_code == 422

    def test_nothing_to_change_is_refused(self):
        with pytest.raises(HTTPException) as e:
            R.family_update_values(UpdateFamilyRequest())
        assert e.value.status_code == 422

    def test_only_the_two_fields_of_the_rule(self):
        # FAM-048 names the family name and the remarks; the Sakha follows the members (FAM-036)
        assert set(UpdateFamilyRequest.model_fields) == {"family_name", "remarks"}


class TestWhoMayEdit:
    def test_the_route_exists(self):
        assert any(getattr(r, "path", "") == "/api/v1/family/families/{family_group_pk}" and "PATCH" in getattr(r, "methods", set())
                   for r in R.router.routes)

    def test_it_uses_the_shared_manage_rule_with_the_admin_scope(self):
        src = inspect.getsource(R.update_family)
        # head / family admin, or FAMILY_MANAGE limited to families in the admin's scope - the one rule, not a copy
        assert "_require_family_manage(conn, family_group_pk, user" in src
        assert "_family_in_admin_scope" in inspect.getsource(R._has_scoped_family_permission)
        # the write connection (audit actor) and an explicit audit event with before / after
        assert "Depends(get_write_connection)" in src and 'action="UPDATE"' in src and '"before"' in src
        assert "updated_by_sangha_sevi_pk" in src

    def test_the_check_runs_before_the_body_is_judged(self):
        src = inspect.getsource(R.update_family)
        assert src.index("_require_family_manage(") < src.index("family_update_values(")


class TestTheScreens:
    def test_one_popup_and_one_save_for_both_pages(self):
        assert HTML.count('<template x-if="famEdit.open">') == 1 and ADMIN.count('<template x-if="famEdit.open">') == 1
        assert FM.count("async famEditSave()") == 1 and "async famEditSave()" not in JS          # the page script holds no copy
        assert "`${API}/families/${e.pk}`" in FM and 'JSON_BODY("PATCH"' in FM.split("async famEditSave()", 1)[1][:700]

    def test_the_two_pages_carry_the_same_popup(self):
        def block(html):
            body = html.split("<!-- FAMILY_EDIT:begin -->", 1)[1].split("<!-- FAMILY_EDIT:end -->", 1)[0]
            return "\n".join(line.strip() for line in body.splitlines() if line.strip())
        assert block(HTML) == block(ADMIN)

    def test_both_pages_load_the_shared_script_and_install_it(self):
        for page in (HTML, ADMIN):
            assert '<script src="/assets/js/family-manage.js"></script>' in page
        assert "NSSFamilyEdit.install(" in JS
        assert "NSSFamilyEdit.install(" in ADMIN_JS and "NSSFamilyDirectory.install(" in ADMIN_JS

    def test_the_member_tab_offers_it_to_the_head_or_a_family_admin(self):
        assert 'x-show="canManageMembers()" @click="famEditOpen(family)">Edit details</button>' in HTML

    def test_the_family_register_offers_it_to_an_admin_with_family_manage(self):
        assert 'x-show="canEditOrgFamily" @click="famEditOpen(orgSelectedFamily)">Edit details</button>' in HTML
        assert 'holds(this, "FAMILY_MANAGE")' in FM.split("get canEditOrgFamily()", 1)[1][:80]

    def test_the_popup_edits_only_the_name_and_the_remarks(self):
        popup = HTML.split('<template x-if="famEdit.open">', 1)[1].split("</template>", 1)[0]
        assert re.findall(r'x-model="([^"]+)"', popup) == ["famEdit.name", "famEdit.remarks"]

    def test_the_saved_values_show_everywhere(self):
        hook = JS.split("_famEditSaved(data)", 1)[1].split("},", 1)[0]
        assert "this.family" in hook and "this.orgSelectedFamily" in hook and "this.orgFamilies" in hook
        assert "this._famEditSaved(data)" in FM.replace("if (typeof this._famEditSaved === \"function\") ", "")

    def test_the_remarks_are_shown(self):
        assert 'x-text="family.remarks"' in HTML and 'x-text="orgSelectedFamily.remarks"' in HTML


class TestTheFamilyDirectoryTab:
    """The admin console's Family Directory (#famDir)."""

    def test_the_tab_the_link_the_title_the_loader_and_the_live_refresh_are_wired(self):
        assert "x-show=\"activeTab === 'famDir'\"" in ADMIN
        assert "activeTab = 'famDir'; fdEnter()" in ADMIN and 'x-show="fdCanView"' in ADMIN
        assert 'famDir: "Family Directory"' in ADMIN_JS
        assert "famDir: () => this.fdEnter()" in ADMIN_JS
        assert re.search(r"famDir: \{ reload: \(h\) => h\.fdLoad\(\{ silent: true \}\)", ADMIN_JS)
        assert 'family_group: ["orgDashboard", "famDir"]' in ADMIN_JS

    def test_every_action_is_offered_only_with_family_manage(self):
        tab = ADMIN.split("activeTab === 'famDir'", 2)[2].split("VIEW: Organization Hierarchy", 1)[0]
        # the two header buttons each carry the permission test ...
        for action in ('@click="famEditOpen(f)"', '@click="fdAddOpen()"'):
            line = next(l for l in tab.splitlines() if action in l)
            assert 'x-show="fdCanManage"' in line, action
        # ... and the whole actions column (make head / admin, remove) is one cell with it
        cell = next(l for l in tab.splitlines() if '@click="fdMakeHead(m)"' in l or '<td x-show="fdCanManage"' in l)
        assert '<td x-show="fdCanManage"' in tab
        assert FM.count('get fdCanManage() { return holds(this, "FAMILY_MANAGE"); }') == 1

    def test_the_list_is_the_scope_filtered_family_endpoint_with_a_search(self):
        assert "`${API}/families?${p}`" in FM and 'p.set("q"' in FM and 'p.set("status_code"' in FM
        sig = inspect.getsource(R.list_families)
        assert 'require_permission("FAMILY_VIEW")' in sig and "actor_scope_org_pks(cur, user)" in sig and "fg.family_name ILIKE" in sig

    def test_the_actions_use_the_family_endpoints_the_server_guards(self):
        for call in ("/transfer-head", "/admins", "/members"):
            assert call in FM
        assert 'JSON_BODY(isAdmin ? "DELETE" : "POST"' in FM and 'JSON_BODY("DELETE", { person_pk: m.person_pk })' in FM

    def test_each_destructive_action_asks_first(self):
        assert FM.count("await NSSDialog.confirm(question, opts)") == 1           # one helper, used by make-head / admin / remove
        assert FM.count("_fdAct(") >= 4

    def test_a_search_text_is_matched_safely(self):
        src = inspect.getsource(R.list_families)
        assert 'replace("%", "\\\\%")' in src and "upper(fg.family_id) = upper(%s)" in src


class TestAddingAMemberInTheFamilyDirectory:
    """Owner 2026-12-24: "only include 3 person: the new member, the relation of that new person to, an existing member ... all 3
    mandatory ... from this calculate all relation"; the system account (NSS Admin) is never offered."""

    TAB = ADMIN.split("activeTab === 'famDir'", 2)[2].split("VIEW: Organization Hierarchy", 1)[0]

    def test_the_form_asks_exactly_the_three_things(self):
        panel = self.TAB.split('<div class="ms-panel" x-show="fd.add.open"', 1)[1].split("fdAddSave()", 1)[0]
        assert "1. New member" in panel and "2. Relation" in panel and "3. Existing member" in panel
        assert re.findall(r'x-model="(fd\.add\.\w+)"', panel) == ["fd.add.q", "fd.add.relation", "fd.add.memberPk", "fd.add.remarks"]
        assert "Related to the family as" not in panel and "linkType" not in panel and "of the head'" not in panel

    def test_all_three_are_mandatory_on_the_page(self):
        save = FM.split("async fdAddSave()", 1)[1].split("a.saving = true", 1)[0]
        assert "!a.person" in save and "!a.relation" in save and "!a.memberPk" in save

    def test_the_links_are_made_by_the_shared_rules_with_the_member_as_viewer(self):
        save = FM.split("async fdAddSave()", 1)[1].split("fdAddClose();", 1)[0]
        assert "inferLinks(r.relType, a.graph, a.memberPk, personName)" in save
        assert "relationship_type_code: r.relType" in save and "createInferredLinks(pk, a.person.person_pk, links.inferred)" in save
        chosen = FM.split("async fdAddMemberChosen()", 1)[1].split("async fdAddSave()", 1)[0]
        assert "/graph?viewer_person_pk=" in chosen                     # the tree as the chosen member sees it
        assert '@change="fdAddMemberChosen()"' in self.TAB

    def test_the_words_map_to_relationship_types_the_rules_know(self):
        rows = re.findall(r'code: "([A-Z]+)", relType: "([A-Z]+)"', FM.split("const RELATIONS = [", 1)[1].split("];", 1)[0])
        assert dict(rows) == {"WIFE": "SPOUSE", "HUSBAND": "SPOUSE", "SON": "SON", "DAUGHTER": "DAUGHTER", "FATHER": "FATHER",
                              "MOTHER": "MOTHER", "BROTHER": "BROTHER", "SISTER": "SISTER"}

    def test_the_members_table_names_the_relation_as_the_tree_sees_it_from_the_head(self):
        assert 'x-text="fdRelationLabel(m)"' in self.TAB
        assert "viewer_person_pk=${encodeURIComponent(head.person_pk)}" in FM

    def test_the_picker_never_offers_the_system_account(self):
        from api.routers import person as P
        assert "exclude_system_account=True" in inspect.getsource(P.search_persons_selectable)
        assert "is_system_account = TRUE" in P._NOT_THE_SYSTEM_ACCOUNT_SQL
        assert "exclude_system_account" not in inspect.getsource(P.search_persons)    # the admin search still finds every person


class TestOneCopyOfTheFamilyLinkRules:
    """Owner 2026-12-24: "check the existing family relation code.. use that code dont create new code". The rules that turn
    "Mother of X" into links (also to X's brothers and sisters, and as spouse of X's father) were in dashboard.js; they now live
    once in family-manage.js and both pages use them. The server code is unchanged: it stores the links, the graph names them."""

    def test_the_member_dashboard_uses_the_shared_rules(self):
        rel = JS.split("onRelTypeChange() {", 1)[1].split("\n        },", 1)[0]
        assert "NSSFamilyLinks.inferLinks(this.addMemberRelType, this.graphMembers, this.viewerPersonPk" in rel
        assert 'relType === "FATHER" || relType === "MOTHER"' not in JS                   # no second copy left behind
        assert "NSSFamilyLinks.createInferredLinks(" in JS.split("async confirmAddMember()", 1)[1]

    def test_the_rules_are_in_one_place(self):
        assert FM.count("function inferLinks(") == 1 and FM.count("async function createInferredLinks(") == 1
        assert "window.NSSFamilyLinks = { inferLinks, createInferredLinks };" in FM
        rules = FM.split("function inferLinks(", 1)[1].split("async function createInferredLinks(", 1)[0]
        assert "PARENT_OF viewer's siblings" in rules and "this." not in rules       # pure: graph + viewer in, links out

    def test_the_server_adds_no_relation_logic_of_its_own(self):
        from api.schemas.family import AddFamilyMemberRequest as A
        assert "relation_to_member" not in A.model_fields and A.model_fields["relationship_type_code"].is_required()
        assert "_relationship_from_relation" not in inspect.getsource(R)

    def test_mother_of_one_brother_is_mother_of_the_other_too(self):
        """The screenshot case: Mamata added as Mother of Sambit, whose brother is Sandeep."""
        import shutil, subprocess, json
        node = shutil.which("node")
        if not node:
            pytest.skip("node is not installed")
        script = (
            "global.window = {}; global.NSSAuth = {}; global.NSS = {};"
            f"eval(require('fs').readFileSync({json.dumps(str(ROOT / 'frontend/assets/js/family-manage.js'))}, 'utf8'));"
            "const g = [{person_pk: 'sandeep', relationship_label: 'Brother', first_name: 'Sandeep'},"
            "           {person_pk: 'father', relationship_label: 'Father', first_name: 'Father'}];"
            "const out = window.NSSFamilyLinks.inferLinks('MOTHER', g, 'sambit');"
            "console.log(JSON.stringify(out));"
        )
        out = json.loads(subprocess.run([node, "-e", script], capture_output=True, text=True, check=True).stdout)
        assert (out["linkType"], out["linkTarget"]) == ("PARENT_OF", "sambit")                 # Mamata -> Sambit
        made = {(l["type"], l["person_b_pk"]) for l in out["inferred"]}
        assert ("PARENT_OF", "sandeep") in made                                                # Mamata -> Sandeep too
        assert ("SPOUSE_OF", "father") in made                                                 # and the father's wife


def test_the_javascript_parses():
    import shutil, subprocess
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not installed")
    for rel in ("family-manage.js", "dashboard.js", "admin.js"):
        out = subprocess.run([node, "--check", str(ROOT / "frontend" / "assets" / "js" / rel)], capture_output=True, text=True)
        assert out.returncode == 0, (rel, out.stderr)
