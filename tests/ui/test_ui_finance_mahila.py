"""
The central Mahila Sangha's screens (owner decision 2026-12-09) - DB-free: source checks plus a node run of the audit mixin as someone who reaches the
Mahila Sangha and not the Kendra. Nothing here opens a browser.

  * the audit tab is shown to the Kendra's side AND to whoever reaches the Mahila Sangha, and nobody else;
  * the Mahila audit walks FOUR steps - the Governing Body approves straight after the report, no placement and no Advisory Board letter;
  * a caller who reaches only the Mahila Sangha starts ITS audit (the server's default would be the Kendra) and has it chosen and locked in the Finance forms.
"""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

FE = Path(__file__).resolve().parents[2] / "frontend"
AUDIT_JS = (FE / "assets/js/finance-audit.js").read_text(encoding="utf-8")
GM_JS = (FE / "assets/js/governance-meetings.js").read_text(encoding="utf-8")
FIN_JS = (FE / "assets/js/finance.js").read_text(encoding="utf-8")
SETUP_JS = (FE / "assets/js/finance-setup.js").read_text(encoding="utf-8")
DASH_JS = (FE / "assets/js/dashboard.js").read_text(encoding="utf-8")
ADMIN_HTML = (FE / "admin.html").read_text(encoding="utf-8")
NODE = shutil.which("node")


def _panel() -> str:
    start = ADMIN_HTML.index("VIEW: Finance - the Kendra's annual audit")
    return ADMIN_HTML[start:ADMIN_HTML.index("<!-- ═════════ Sinking Fund dues ═════════ -->", start)]


class TestWhoSeesWhat:
    def test_the_reference_feeds_a_mahila_getter(self):
        assert "get finMahilaOrg()" in FIN_JS and "mahila_organization" in FIN_JS

    def test_the_audit_tab_and_link_are_for_the_kendra_side_or_the_mahila_sangha(self):
        assert re.search(r'<a class="nav-item" x-show="finKendraSide \|\| finMahilaOrg"[^>]*finEnterTab\(\'finAudit\'\)', ADMIN_HTML)
        assert "activeTab === 'finAudit' && (finKendraSide || finMahilaOrg)" in _panel()

    def test_the_other_kendra_procedures_stay_the_kendras_alone(self):
        assert re.search(r'<a class="nav-item" x-show="finKendraSide" [^>]*finEnterTab\(\'finSinking\'\)', ADMIN_HTML)       # Sinking Fund dues: not the Mahila Sangha's

    def test_someone_who_reaches_only_the_mahila_sangha_has_it_chosen_and_locked(self):
        body = re.search(r"get finSetupScopeOrg\(\) \{(.*?)\n            \},", SETUP_JS, re.S).group(1)
        assert "this.finMahilaOrg" in body and "!this.finKendraSide" in body and '"MAHILA_SANGHA"' in body
        assert "NSS_ERP_MAHILA_FINANCE_ADMIN" in SETUP_JS            # the Treasurer-only lock does not apply to a Finance administrator

    def test_the_member_dashboard_knows_the_two_roles(self):
        assert "NSS_ERP_MAHILA_FINANCE_ADMIN:" in DASH_JS and "NSS_ERP_MAHILA_FINANCE_VIEWER:" in DASH_JS


class TestTheMahilaAuditScreen:
    def test_the_gb_form_is_the_kendras_and_the_approval_form_serves_both(self):
        panel = _panel()
        assert "finAudit.status === 'REPORT_RECEIVED' && !finAuditIsMahila" in panel                   # place before the Governing Body: Kendra only
        assert "finAuditIsMahila && finAudit.status === 'REPORT_RECEIVED'" in panel                    # the Governing Body approves right after the report
        assert "finAudit.not_subject_to_audit && !finAuditIsMahila" in panel                           # clause 17 is the Kendra's

    def test_the_start_form_asks_whose_accounts_only_when_there_is_a_choice(self):
        panel = _panel()
        assert 'x-show="finAuditHolders.length > 1"' in panel and "finAuditStart.org" in panel

    def test_the_request_names_the_sangha(self):
        assert "organization_pk: f.org || null" in AUDIT_JS


@pytest.mark.skipif(NODE is None, reason="node not available")
class TestAuditMixinAsTheMahilaTreasurer:
    def _run(self, scenario: str, kendra=False, mahila=True):
        script = f"""
        global.window = global; global.NSS = {{ formatDate: (d) => "D(" + d + ")", financeStatusLabel: (s) => s }};
        global.NSSDialog = {{ confirm: async () => true }};
        const calls = [];
        {GM_JS}
        {AUDIT_JS}
        const host = {{
            linkLoads: [], gmLinkLoad(link) {{ this.linkLoads.push(link.purpose); }},
            finYears: [{{ financial_year_pk: "y1", year_code: "2026-27", status: "OPEN" }}, {{ financial_year_pk: "y0", year_code: "2025-26", status: "CLOSED" }}],
            canManageFinance: true, finKendraSide: {str(kendra).lower()}, finMahilaOrg: {json.dumps({"organization_pk": "m1", "organization_name": "Mahila Sangha"} if mahila else None)}, notes: [],
            _finNote(t) {{ this.notes.push(t); }},
            async finLoadYears() {{}},
            async _finGet(path) {{ return {{ items: host.audits || [] }}; }},
            async _finSend(method, path, body) {{ calls.push([method, path, body]); return host.reply(method, path, body); }},
            reply: () => ({{}}),
        }};
        NSSFinanceAudit.install(host); NSSGovMeetings.install(host);
        const pick = (link, m, d) => Object.assign(link, {{ meetingPk: m, decisionPk: d }});
        const detail = (over) => Object.assign({{ finance_year_audit_pk: "a1", audit_basis: "MAHILA", status: "APPOINTED", auditor_name: "A", auditor_firm: null,
            appointment_meeting_id: "GM1", report_reference: null, report_link: null }}, over || {{}});
        (async () => {{ {scenario} }})().then((out) => console.log(JSON.stringify(out)));
        """
        done = subprocess.run([NODE, "-e", script], capture_output=True, text=True, timeout=30)
        assert done.returncode == 0, done.stderr
        return json.loads(done.stdout.strip().splitlines()[-1])

    def test_it_may_act_and_is_offered_only_its_own_sangha(self):
        out = self._run("return { can: host.finAuditCanAct, holders: host.finAuditHolders };")
        assert out["can"] is True and out["holders"] == [{"value": "m1", "label": "Mahila Sangha"}]

    def test_the_kendra_side_and_the_mahila_sangha_together_get_a_choice(self):
        out = self._run("return host.finAuditHolders.map((h) => h.value);", kendra=True)
        assert out == ["", "m1"]

    def test_someone_who_reaches_neither_may_not_act(self):
        assert self._run("return host.finAuditCanAct;", kendra=False, mahila=False) is False

    def test_the_tracker_has_four_steps(self):
        out = self._run("""
            host.finAudit = detail({ status: "REPORT_RECEIVED" });
            const mid = host.finAuditSteps.map((s) => [s.key, s.done, s.current]);
            host.finAudit = detail({ status: "PLACED_BEFORE_GENERAL_BODY" });
            return { mid, last: host.finAuditSteps.map((s) => s.done), mahila: host.finAuditIsMahila };""")
        assert [k for k, _, _ in out["mid"]] == ["APPOINTED", "REPORT_RECEIVED", "APPROVED", "PLACED_BEFORE_GENERAL_BODY"]
        assert out["mid"][0][1] is True and out["mid"][1][2] is True and out["mid"][2][1:] == [False, False]
        assert out["last"] == [True, True, True, True] and out["mahila"] is True

    def test_the_kendras_tracker_keeps_its_five(self):
        out = self._run("host.finAudit = detail({ audit_basis: 'KENDRA', status: 'PLACED_BEFORE_GB' }); return host.finAuditSteps.map((s) => s.key);")
        assert out[2] == "PLACED_BEFORE_GB" and len(out) == 5

    def test_the_start_names_the_mahila_sangha_for_someone_who_reaches_only_it(self):
        out = self._run("""
            host.finAuditStartOpen();
            const f = host.finAuditStart;
            f.year = "y1"; f.name = "A. Auditor"; pick(f.link, "gm1", "gd1");
            host.reply = () => detail();
            await host.finAuditStartSubmit();
            return { org: f.org, sent: calls[0][2].organization_pk, purpose: f.link.purpose, meeting: calls[0][2].meeting };""")
        assert out["sent"] == "m1"
        assert out["purpose"] == "MAHILA_GOVERNING_BODY" and out["meeting"] == {"governance_meeting_pk": "gm1", "governance_meeting_decision_pk": "gd1"}

    def test_only_the_years_without_that_sangha_audit_are_offered(self):
        out = self._run("""
            host.audits = [{ financial_year_pk: "y1", organization_pk: "m1", audit_basis: "MAHILA" }, { financial_year_pk: "y0", organization_pk: "k1", audit_basis: "KENDRA" }];
            await host.finAuditsLoad();
            host.finAuditStartOpen();
            return host.finAuditYearChoices.map((y) => y.financial_year_pk);""")
        assert out == ["y0"]          # the Mahila Sangha has audited 2026-27 only; the Kendra's audit of 2025-26 does not count for it

    def test_the_governing_body_approval_walks_through_the_approval_endpoint(self):
        out = self._run("""
            host._finAuditSet(detail({ status: "REPORT_RECEIVED", report_reference: "R/1" }));
            const f = host.finAuditApproval; pick(f.link, "gm9", "gd9");
            host.reply = () => detail({ status: "APPROVED", approval_meeting_id: "GM9" });
            await host.finAuditApprovalSubmit();
            return { call: calls[0], note: host.notes[0], status: host.finAudit.status, purpose: f.link.purpose, loaded: host.linkLoads };""")
        assert out["call"] == ["POST", "/audits/a1/approval", {"meeting": {"governance_meeting_pk": "gm9", "governance_meeting_decision_pk": "gd9"}}]
        assert "Governing Body's approval" in out["note"] and out["status"] == "APPROVED"
        assert out["purpose"] == "MAHILA_GOVERNING_BODY" and out["loaded"] == ["MAHILA_GOVERNING_BODY", "MAHILA_GENERAL_BODY"]    # its own Governing Body, then (approved) its General Body
