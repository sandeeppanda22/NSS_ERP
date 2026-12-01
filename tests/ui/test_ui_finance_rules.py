"""
Finance "Approval Rules" screen (SOL-FIN-006, owner decisions 2026-11-27 / 2026-11-30) - DB-free and browser-free: the wiring of the tab
(source parsing) and the pure / small-state logic of ``frontend/assets/js/finance-rules.js`` run under node. Nothing here opens a browser.
"""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

FE = Path(__file__).resolve().parents[2] / "frontend"
RULES_JS = (FE / "assets/js/finance-rules.js").read_text(encoding="utf-8")
ADMIN_JS = (FE / "assets/js/admin.js").read_text(encoding="utf-8")
ADMIN_HTML = (FE / "admin.html").read_text(encoding="utf-8")
FIN_JS = (FE / "assets/js/finance.js").read_text(encoding="utf-8")
CONFIG_JS = (FE / "assets/js/nss-config.js").read_text(encoding="utf-8")
DASH_HTML = (FE / "dashboard.html").read_text(encoding="utf-8")
DASH_JS = (FE / "assets/js/dashboard.js").read_text(encoding="utf-8")
NODE = shutil.which("node")


def _tab_block() -> str:
    start = ADMIN_HTML.index("<!-- ═════════ Approval Rules ═════════ -->")
    return ADMIN_HTML[start:ADMIN_HTML.index("<!-- ═════════ Annual Audit ═════════ -->", start)]


class TestWiring:
    def test_the_script_is_loaded_before_the_page_starts(self):
        assert '<script src="/assets/js/finance-rules.js"></script>' in ADMIN_HTML

    def test_the_tab_is_in_every_list_that_names_the_finance_tabs(self):
        assert '"finRules"' in ADMIN_JS.split("const FINANCE_TABS")[1].split("]")[0]
        assert "finRules: \"Finance Approval Rules\"" in ADMIN_JS
        assert "'finRules'" in ADMIN_HTML.split("includes(activeTab) && canViewFinance")[0].rsplit("[", 1)[1]
        assert 'finRules: () => this.canViewFinance && this.finEnterTab("finRules")' in ADMIN_JS

    def test_the_mixin_is_installed_with_the_others(self):
        assert "NSSFinanceRules.install(" in ADMIN_JS

    def test_entering_and_the_live_refresh_reach_the_screen(self):
        assert 'this.activeTab === "finRules"' in FIN_JS and "this.finRulesEnter()" in FIN_JS
        assert 'tab === "finRules"' in FIN_JS and "this.finRulesReload()" in FIN_JS
        assert "this.finRulesBusy()" in FIN_JS
        assert re.search(r'finRules: \{ reload: \(h\) => h\.finLiveReload\(\), busy: \(h\) => h\.finLiveBusy\(\) \}', ADMIN_JS)

    def test_the_rule_tables_refresh_the_tab(self):
        for table in ("finance_approval_rule", "finance_approval_rule_change"):
            assert f'{table}: ["finRules"]' in ADMIN_JS, table

    def test_the_sidebar_link_is_for_everyone_with_finance(self):
        link = ADMIN_HTML[ADMIN_HTML.index("activeTab === 'finRules' }\" @click=\"finEnterTab('finRules')\"") - 60:][:200]
        assert "x-show" not in link.split(">")[0]                                      # not hidden like the Kendra-only tabs

    def test_the_new_statuses_have_a_label_and_a_badge(self):
        assert 'PROPOSED: "Waiting for approval"' in CONFIG_JS and 'WITHDRAWN: "Withdrawn"' in CONFIG_JS
        assert 'PROPOSED: "badge-fin-pending"' in CONFIG_JS and 'WITHDRAWN: "badge-fin-closed"' in CONFIG_JS

    def test_a_row_of_proposals_is_wholly_clickable(self):
        assert '@click="finRuleChangeOpen(c.finance_approval_rule_change_pk)"' in _tab_block()

    def test_locked_bye_law_steps_cannot_be_edited_on_the_page(self):
        block = _tab_block()
        assert ':disabled="s.locked || i === 0"' in block and "Locked - from the Bye-Law" in block

    def test_no_inline_event_handlers_under_the_csp(self):
        assert not re.search(r"\son(click|change|input|submit)=", _tab_block())

    def test_every_page_identifier_is_defined_in_the_mixin(self):
        used = set(re.findall(r"\b(finRule[A-Za-z]*|finRules[A-Za-z]*)\b", _tab_block())) - {"finRules"}        # "finRules" is the tab's own name
        # a definition is a member at the start of a line (method, getter, field) or a further field after a comma on the same line
        defined = set(re.findall(r"(?:^\s{12}(?:async |get )?|,\s+)(finRule[A-Za-z]*|finRules[A-Za-z]*)\s*[(:]", RULES_JS, re.M))
        assert used - defined == set(), used - defined


class TestTheDashboardApprovalsTab:
    def test_the_three_lists_are_loaded_and_counted(self):
        for path in ("/api/v1/finance/my-approvals", "/api/v1/finance/my-transfer-approvals", "/api/v1/finance/my-rule-approvals"):
            assert path in DASH_JS, path
        assert "a.items.length + a.transfers.length + a.rules.length" in DASH_JS

    def test_each_kind_has_its_decide_buttons(self):
        for call in ("finApprovalDecide(it, 'APPROVED')", "finTransferDecide(tr, 'APPROVED')", "finRuleChangeDecide(rc, 'APPROVED')",
                     "finTransferDecide(tr, 'REJECTED')", "finRuleChangeDecide(rc, 'REJECTED')"):
            assert call in DASH_HTML, call

    def test_the_decision_paths_are_real_routes(self):
        from api.main import app

        served = {r.path for r in app.routes if getattr(r, "path", "")}
        for path in ("/api/v1/finance/transfers/{transfer_pk}/approve", "/api/v1/finance/transfers/{transfer_pk}/reject",
                     "/api/v1/finance/approval-rule-changes/{change_pk}/approve", "/api/v1/finance/approval-rule-changes/{change_pk}/reject"):
            assert path in served, path
            assert path.replace("{transfer_pk}", "${pk}").replace("{change_pk}", "${pk}").replace("/api/v1/finance", "/api/v1/finance") in DASH_JS, path

    def test_the_live_feed_refreshes_the_tab_when_a_change_is_proposed(self):
        assert 'finance_approval_rule_change: ["finApprovals"]' in DASH_JS


HARNESS = """
const fs = require('fs'), vm = require('vm');
global.window = {};
global.NSS = { codeLabel: (c) => c.split('_').map((w) => w[0] + w.slice(1).toLowerCase()).join(' ') };
vm.runInThisContext(fs.readFileSync(%(path)r, 'utf8'));
const calls = [];
const host = {
  isNssAdmin: false, finSetupScopeOrg: null, finSetupOrgLocked: false,
  _finNote: (m) => calls.push(['note', m]),
  _finGet: async (p) => { calls.push(['get', p]); return p.startsWith('/approval-rule-changes') ? { items: [] } : %(rule)s; },
  _finSend: async (m, p, b) => { calls.push([m, p, b]); return { message: 'Proposed.', finance_approval_rule_change_pk: 'c1', status: 'PROPOSED' }; },
  corrSelectOrg(picker, org) { picker.selected = org; }, corrClearPicker(picker) { picker.selected = null; },
};
window.NSSFinanceRules.install(host);
%(body)s
"""

SAKHA_RULE = json.dumps({
    "organization_pk": "o1", "record_kind": "ENTRY", "origin": "DEFAULT", "can_propose": True, "open_change_pk": None,
    "seat_options": [{"position_code": "TREASURER", "position_name": "Treasurer"}, {"position_code": "PRESIDENT", "position_name": "President"},
                     {"position_code": "SECRETARY", "position_name": "Secretary"}],
    "steps": [
        {"step_no": 1, "position_code": "TREASURER", "body_type_code": "SAKHA_GOVERNING_BODY", "alone_within_limit": True,
         "is_locked": False, "source_kind": "OWNER_RULE", "source_reference": None},
        {"step_no": 2, "position_code": "PRESIDENT", "body_type_code": "SAKHA_GOVERNING_BODY", "alone_within_limit": False,
         "is_locked": False, "source_kind": "OWNER_RULE", "source_reference": None},
    ],
})


@pytest.mark.skipif(NODE is None, reason="node is not installed")
class TestTheMixinUnderNode:
    def run(self, body: str, rule: str = SAKHA_RULE):
        script = HARNESS % {"path": str(FE / "assets/js/finance-rules.js"), "rule": rule, "body": f"(async () => {{ {body} }})().catch((e) => {{ console.error(e); process.exit(1); }});"}
        out = subprocess.run([NODE, "-e", script], capture_output=True, text=True, timeout=30)
        assert out.returncode == 0, out.stderr
        return json.loads(out.stdout.strip().splitlines()[-1])

    def test_the_proposal_sent_carries_only_what_the_server_wants(self):
        got = self.run("""
            host.finRulesOrg.selected = { organization_pk: 'o1' };
            await host.finRulesLoad();
            host.finRuleEditOpen();
            host.finRuleEdit.steps[1].position_code = 'SECRETARY';
            host.finRuleEdit.reason = '  Our Secretary signs  ';
            await host.finRuleEditSubmit();
            console.log(JSON.stringify(calls.filter((c) => c[0] === 'POST')));
        """)
        method, path, body = got[0]
        assert path == "/approval-rule-changes" and body["organization_pk"] == "o1" and "organization_type_code" not in body
        assert body["reason"] == "Our Secretary signs" and body["record_kind"] == "ENTRY"
        assert body["steps"][1] == {"step_no": 2, "position_code": "SECRETARY", "body_type_code": "SAKHA_GOVERNING_BODY",
                                    "alone_within_limit": False}
        assert set(body["steps"][0]) == {"step_no", "position_code", "body_type_code", "alone_within_limit"}      # no UI-only fields, no cover seats

    def test_a_level_default_is_proposed_by_type_not_by_organization(self):
        got = self.run("""
            host.finRulesMode = 'DEFAULT'; host.finRulesType = 'ZILLA_SANGHA';
            await host.finRulesLoad();
            host.finRuleEditOpen();
            host.finRuleEdit.steps[0].alone_within_limit = false;
            host.finRuleEdit.reason = 'why';
            await host.finRuleEditSubmit();
            console.log(JSON.stringify(calls.filter((c) => c[0] === 'POST')));
        """)
        body = got[0][2]
        assert body["organization_type_code"] == "ZILLA_SANGHA" and "organization_pk" not in body

    @pytest.mark.parametrize("edit, message", [
        ("host.finRuleEdit.steps[0].position_code = 'SECRETARY';", "first step is always the Treasurer"),
        ("host.finRuleEdit.steps[1].position_code = '';", "Choose the seat for step 2"),
        ("host.finRuleEdit.steps[1].position_code = 'TREASURER';", "different seat"),
        ("host.finRuleEdit.reason = 'because';", "Nothing has been changed"),
        ("host.finRuleEdit.steps[1].position_code = 'SECRETARY'; host.finRuleEdit.reason = '  ';", "Say why the rule is being changed"),
    ])
    def test_what_the_page_can_check_it_checks_before_asking(self, edit, message):
        got = self.run(f"""
            host.finRulesOrg.selected = {{ organization_pk: 'o1' }};
            await host.finRulesLoad();
            host.finRuleEditOpen();
            {edit}
            await host.finRuleEditSubmit();
            console.log(JSON.stringify({{ error: host.finRuleEdit.error, posts: calls.filter((c) => c[0] === 'POST').length }}));
        """)
        assert message in got["error"] and got["posts"] == 0

    def test_the_editor_offers_no_cover_picker_governance_decides_who_acts_for_a_seat(self):
        block = _tab_block()
        for gone in ("rule-chip", "Add a seat that can take over", "finRuleEditAddCover", "finRuleEditMoveCover", "finRuleEditTreasurerNoCover",
                     "finRuleCoverText", "who takes over"):
            assert gone not in block, gone
        for name in ("finRuleEditAddCover", "finRuleEditMoveCover", "finRuleEditRemoveCover", "finRuleEditTreasurerNoCover", "finRuleCoverText"):
            assert name not in RULES_JS, name

    def test_only_the_last_unlocked_step_can_be_removed_and_a_step_copies_the_body(self):
        got = self.run("""
            host.finRulesOrg.selected = { organization_pk: 'o1' };
            await host.finRulesLoad();
            host.finRuleEditOpen();
            host.finRuleEditAddStep();
            host.finRuleEditRemoveStep(0);                                           // not the last: refused
            const kept = host.finRuleEdit.steps.length;
            host.finRuleEdit.steps[2].locked = true; host.finRuleEditRemoveStep(2);  // locked: refused
            const lockedKept = host.finRuleEdit.steps.length;
            host.finRuleEdit.steps[2].locked = false; host.finRuleEditRemoveStep(2);
            console.log(JSON.stringify({ kept, lockedKept, now: host.finRuleEdit.steps.length, body: host.finRuleEdit.steps[0].body_type_code }));
        """)
        assert got == {"kept": 3, "lockedKept": 3, "now": 2, "body": "SAKHA_GOVERNING_BODY"}

    def test_a_step_opened_for_editing_carries_no_cover_and_no_ui_only_fields_to_the_server(self):
        got = self.run("""
            host.finRulesOrg.selected = { organization_pk: 'o1' };
            await host.finRulesLoad();
            host.finRuleEditOpen();
            console.log(JSON.stringify(host.finRuleEdit.steps.map((s) => Object.keys(s).sort())));
        """)
        assert all("cover" not in keys and "addCover" not in keys for keys in got)

    def test_two_steps_cannot_name_the_same_seat(self):
        got = self.run("""
            host.finRulesOrg.selected = { organization_pk: 'o1' };
            await host.finRulesLoad();
            host.finRuleEditOpen();
            host.finRuleEdit.steps[1].position_code = 'TREASURER'; host.finRuleEdit.reason = 'x';
            await host.finRuleEditSubmit();
            console.log(JSON.stringify(host.finRuleEdit.error));
        """)
        assert "different seat" in got

    def test_rejecting_needs_a_reason_and_withdrawing_does_not(self):
        got = self.run("""
            host.finRuleChange = { finance_approval_rule_change_pk: 'c1' };
            await host.finRuleChangeAct('reject');
            const refused = [host.finRuleDecision.error, calls.filter((c) => c[0] === 'POST').length];
            await host.finRuleChangeAct('withdraw');
            console.log(JSON.stringify({ refused, posted: calls.filter((c) => c[0] === 'POST').map((c) => c[1]) }));
        """)
        assert "reason" in got["refused"][0] and got["refused"][1] == 0
        assert got["posted"] == ["/approval-rule-changes/c1/withdraw"]

    def test_a_dropdown_seat_names_the_office_bearer_the_acting_delegate_and_a_vacancy(self):
        got = self.run("""
            host.finRule = { seat_options: [
              { position_code: 'PRESIDENT', position_name: 'President', holder_name: 'Asha', is_acting: true, substantive_name: 'Ravi', is_vacant: false },
              { position_code: 'SECRETARY', position_name: 'Secretary', holder_name: 'Sita', is_acting: false, substantive_name: null, is_vacant: false },
              { position_code: 'TREASURER', position_name: 'Treasurer', holder_name: null, is_acting: false, substantive_name: null, is_vacant: true },
              { position_code: 'VICE_PRESIDENT', position_name: 'Vice President', holder_name: null, is_acting: false, substantive_name: null, is_vacant: false } ] };
            console.log(JSON.stringify(host.finRule.seat_options.map((o) => host.finRuleSeatOption(o))));
        """)
        assert got == ["President — Asha (acting for Ravi)", "Secretary — Sita", "Treasurer — vacant", "Vice President"]

    def test_the_rule_table_shows_who_sits_in_the_seat_now(self):
        block = _tab_block()
        assert "finRuleHolder(s.position_code)" in block and "'Now: '" in block

    def test_an_empty_seat_points_to_governance(self):
        block = _tab_block()
        assert "its step waits until Governance seats someone or names a person to act on the seat's behalf" in block
        assert "whoever Governance says sits in that seat, or has been named to act on its behalf" in block

    def test_the_page_says_where_the_change_is_saved(self):
        assert 'Nothing is saved until you press "Propose this change"' in _tab_block()

    def test_a_seat_already_chosen_by_another_step_is_not_offered(self):
        got = self.run("""
            host.finRulesOrg.selected = { organization_pk: 'o1' };
            await host.finRulesLoad();
            host.finRuleEditOpen();                                                   // step 1 Treasurer, step 2 President
            host.finRuleEditAddStep();                                                // step 3, nothing chosen yet
            const codes = (i) => host.finRuleSeatChoices(i).map((o) => o.position_code);
            const before = [codes(0), codes(1), codes(2)];
            host.finRuleEdit.steps[2].position_code = 'SECRETARY';
            console.log(JSON.stringify({ before, after: [codes(0), codes(1), codes(2)] }));
        """)
        # step 3 may pick only what steps 1 and 2 have not; each step still sees its own seat
        assert got["before"][2] == ["SECRETARY"] and got["before"][1] == ["PRESIDENT", "SECRETARY"] and got["before"][0] == ["TREASURER", "SECRETARY"]
        assert got["after"][0] == ["TREASURER"] and got["after"][1] == ["PRESIDENT"] and got["after"][2] == ["SECRETARY"]

    def test_the_dropdowns_use_the_filtered_choices(self):
        block = _tab_block()
        assert 'x-for="o in finRuleSeatChoices(i)"' in block and 'x-for="o in finRule.seat_options"' not in block

    def test_add_a_step_disappears_when_every_post_of_the_body_is_used(self):
        got = self.run("""
            host.finRulesOrg.selected = { organization_pk: 'o1' };
            await host.finRulesLoad();
            host.finRuleEditOpen();                                  // Treasurer, President: Secretary is still free
            const two = host.finRuleCanAddStep;
            host.finRuleEditAddStep();                               // a blank third step takes the last free seat
            const blank = host.finRuleCanAddStep;
            host.finRuleEdit.steps[2].position_code = 'SECRETARY';   // all three posts used
            console.log(JSON.stringify({ two, blank, full: host.finRuleCanAddStep }));
        """)
        assert got == {"two": True, "blank": False, "full": False}

    def test_the_add_button_follows_it(self):
        assert 'x-show="finRuleCanAddStep"' in _tab_block()

    def test_each_step_has_its_own_colour_in_the_editor_and_in_the_tables(self):
        css = (FE / "assets/css/nss-theme.css").read_text(encoding="utf-8")
        colours = re.findall(r"\.nss-theme \.rule-step--n([1-5]) \{ --rs: (#[0-9A-Fa-f]{6}); --rs-tint: (#[0-9A-Fa-f]{6});", css)
        assert [c[0] for c in colours] == ["1", "2", "3", "4", "5"]
        assert len({c[1] for c in colours}) == 5 and len({c[2] for c in colours}) == 5            # five different colours and tints
        assert "var(--rs" in css and "var(--rs-tint" in css
        block = _tab_block()
        assert "'rule-step--n' + ((i % 5) + 1)" in block                                          # the editor cards
        assert block.count("'rule-step--n' + (((s.step_no - 1) % 5) + 1)") == 2                   # the rule in force and a proposal

    def test_the_page_does_not_refresh_under_a_form_being_filled_in(self):
        got = self.run("""
            const idle = host.finRulesBusy();
            host.finRuleEdit.show = true;
            console.log(JSON.stringify([idle, host.finRulesBusy()]));
        """)
        assert got == [False, True]
