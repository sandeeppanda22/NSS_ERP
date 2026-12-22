"""
Governance meetings screens (SOL-GOV-006, FROZEN 14-12-2026) - DB-free: source parsing of admin.html / dashboard.html and
governance-meetings.js (plus its use of the shared register event-register.js and the Finance link in finance-budget.js /
finance-audit.js), and the pure helpers and the mixin run under node against a stand-in server. Nothing is opened in a browser.

  * ONE markup block (MEETINGS:begin .. MEETINGS:end) is shown on both pages and the two copies are identical;
  * ONE meeting-link box (MEETING_LINK:begin .. end) is used by every Finance step that names a meeting, all copies identical;
  * the page reads only fields the API returns, calls only routes the router has, and sends only what the models accept;
  * the vocabularies and the Finance step table are the server's (parity with api/services/meeting_service.py);
  * who may act is the server's: buttons follow is_secretary / can_hold / can_mark_done / full_view.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from api.schemas import governance_meetings as S
from api.services import meeting_service as MS

FE = Path(__file__).resolve().parents[2] / "frontend"
JS = FE / "assets" / "js"
ADMIN_HTML = (FE / "admin.html").read_text(encoding="utf-8")
DASH_HTML = (FE / "dashboard.html").read_text(encoding="utf-8")
ADMIN_JS = (JS / "admin.js").read_text(encoding="utf-8")
DASH_JS = (JS / "dashboard.js").read_text(encoding="utf-8")
GM_JS = (JS / "governance-meetings.js").read_text(encoding="utf-8")
EVT_REG = (JS / "event-register.js").read_text(encoding="utf-8")
ATT_REG = (JS / "attendance-register.js").read_text(encoding="utf-8")
CONFIG = (JS / "nss-config.js").read_text(encoding="utf-8")
BADGES = (FE / "assets" / "css" / "badges.css").read_text(encoding="utf-8")
NODE = shutil.which("node")

FEED_TABLES = ("governance_meeting", "governance_meeting_body", "governance_meeting_decision", "governance_meeting_history")


def _between(text: str, start: str, end: str) -> str:
    i = text.index(start)
    return text[i:text.index(end, i)]


def _block(html: str) -> str:
    return _between(html, "<!-- MEETINGS:begin -->", "<!-- MEETINGS:end -->")


def _norm(text: str) -> str:
    return "\n".join(line.strip() for line in text.strip().splitlines())


def _links(html: str) -> list[str]:
    return re.findall(r"<!-- MEETING_LINK:begin -->(.*?)<!-- MEETING_LINK:end -->", html, re.S)


def _defined(*sources: str, prefix: str) -> set:
    out = set()
    for src in sources:
        out |= set(re.findall(rf"\b({prefix}[A-Za-z]*)\s*[(:]", src)) | set(re.findall(rf"\bget ({prefix}[A-Za-z]*)\(", src))
    return out


class TestWiring:
    def test_both_pages_load_the_script_after_the_register_and_install_it_with_their_host(self):
        for html in (ADMIN_HTML, DASH_HTML):
            reg = html.index('<script src="/assets/js/event-register.js"></script>')
            gm = html.index('<script src="/assets/js/governance-meetings.js"></script>')
            assert reg < gm and html.index('<script src="/assets/js/nss-config.js"></script>') < gm
        # installed with their host - the host option closes the mixin chain, after as many ")" as there are mixins inside it
        assert 'NSSGovMeetings.install(' in ADMIN_JS and 'NSSEventsAdmin.install({' in ADMIN_JS and re.search(r'\}\)+, \{ host: "admin" \}\)', ADMIN_JS)
        assert 'NSSGovMeetings.install(' in DASH_JS and 'NSSEventsMember.install({' in DASH_JS and re.search(r'\}\)+, \{ host: "dashboard" \}\)', DASH_JS)
        # finance-budget.js / finance-audit.js build their step forms with NSSGovMeetings.newLink: it must be loaded first
        assert ADMIN_HTML.index("governance-meetings.js") < ADMIN_HTML.index("finance-budget.js") < ADMIN_HTML.index("finance-audit.js")

    def test_the_admin_tab_has_a_sidebar_item_a_title_a_loader_and_a_live_hook(self):
        nav = _between(ADMIN_HTML, "toggleNavGroup('governance')", "</template>")
        assert "activeTab = 'govMeetings'; gmEnter()" in nav
        assert 'govMeetings: "Meetings"' in ADMIN_JS
        assert "govMeetings: () => this.canViewGovernance && this.gmEnter()," in ADMIN_JS
        assert "govMeetings: { reload: (h) => h.gmLiveReload(), busy: (h) => h.gmLiveBusy() }" in ADMIN_JS
        assert "x-show=\"activeTab === 'govMeetings' && canViewGovernance\"" in ADMIN_HTML

    def test_the_dashboard_shows_it_on_the_governance_and_advisory_board_tabs(self):
        assert 'x-show="gmTabShown"' in DASH_HTML
        assert DASH_JS.count("this.gmEnter();") >= 4                                     # direct load + tab change, both tabs
        assert "await this.gmLoadRef({ silent: true });" in DASH_JS
        assert "!this.canViewAdvisoryBoardDashboard && !this.gmOnAdvisoryBoard" in DASH_JS   # an AB member may stay on the AB tab
        assert 'x-show="gmOnAdvisoryBoard && !canViewAdvisoryBoardDashboard" @click="switchTab(\'advisoryBoard\')"' in DASH_HTML
        assert 'x-show="canViewAdvisoryBoardDashboard"' in _between(DASH_HTML, "<div x-show=\"tab === 'advisoryBoard'\"", "═══ Governance Tab ═══")
        assert 'x-show="gmUnseen > 0"' in DASH_HTML

    def test_the_live_feed_reaches_both_pages_and_attendance_stays_off_it(self):
        from api.routers.live import LIVE_FEED_TABLES

        admin = _between(ADMIN_JS, "// LIVE_TABLE_TABS:begin", "// LIVE_TABLE_TABS:end")
        dash = _between(DASH_JS, "// LIVE_TABLE_TABS:begin", "// LIVE_TABLE_TABS:end")
        for table in FEED_TABLES:
            assert table in LIVE_FEED_TABLES, table
            assert re.search(rf'\n    {table}: \[[^\]]*"govMeetings"', admin), table
            assert re.search(rf'\n    {table}: \[[^\]]*"governance"[^\]]*"advisoryBoard"', dash), table
        assert "governance_meeting_attendance" not in LIVE_FEED_TABLES and "governance_meeting_notice_seen" not in LIVE_FEED_TABLES
        assert re.search(r"meetingsBadge: \{ background: true, reload: \(h\) => h\.gmLoadMine\(\{ silent: true \}\) \}", DASH_JS)
        assert "h.gmLiveBusy() ||" in DASH_JS and "h.gmLiveReload()]" in DASH_JS


class TestOneMarkupForBothPages:
    def test_the_two_copies_of_the_block_are_identical(self):
        assert _norm(_block(ADMIN_HTML)) == _norm(_block(DASH_HTML))
        assert ADMIN_HTML.count("<!-- MEETINGS:begin -->") == 1 and DASH_HTML.count("<!-- MEETINGS:begin -->") == 1

    def test_every_meeting_link_box_is_the_same_and_reads_its_own_form(self):
        boxes = _links(ADMIN_HTML)
        assert len(boxes) == 5                                       # budget pass + audit appoint / Governing Body / approval / General Body
        assert len({_norm(b) for b in boxes}) == 1
        for form in ("finBudgetPass", "finAuditStart", "finAuditGb", "finAuditApproval", "finAuditGeneral"):
            assert f'x-data="{{ get L() {{ return {form}.link; }} }}"' in ADMIN_HTML, form

    def test_the_block_binds_only_what_the_mixins_define(self):
        block = _block(ADMIN_HTML)
        used = set(re.findall(r"\b(gm[A-Z][A-Za-z]*)\b", block))
        assert used and used - _defined(GM_JS, prefix="gm") == set(), used - _defined(GM_JS, prefix="gm")
        used_r = set(re.findall(r"\b(evr[A-Z][A-Za-z]*)\b", block))
        assert used_r - _defined(EVT_REG, prefix="evr") == set()
        link_used = set(re.findall(r"\b(gm[A-Z][A-Za-z]*)\b", "".join(_links(ADMIN_HTML))))
        assert link_used - _defined(GM_JS, prefix="gm") == set()

    def test_csp_safe_and_the_x_show_rules(self):
        for text in (_block(ADMIN_HTML), "".join(_links(ADMIN_HTML))):
            assert not re.search(r"\son[a-z]+\s*=", text) and "<script" not in text and 'x-init="init()"' not in text
            for tag in re.findall(r"<[^>]*x-show=[^>]*>", text):
                assert not re.search(r"style=\"[^\"]*display\s*:\s*(flex|grid)", tag), tag
            # admin.js formatDate() prints a date AND time: a calendar date goes through gmDate / NSS.formatDate only
            assert not re.search(r"(?<![.\w])formatDate\(", text)

    def test_x_if_templates_have_one_root(self):
        for m in re.finditer(r"<template x-if=\"[^\"]+\">\s*<(\w+)", _block(ADMIN_HTML)):
            assert m.group(1) == "div", m.group(0)


class TestThePageReadsWhatTheApiReturns:
    @pytest.mark.parametrize("pattern,models", [
        (r"\bgmSelected\.([a-z_]+)", (S.MeetingDetail,)),
        (r"\bgmSelected\.presiding\.([a-z_]+)", (S.Presiding,)),
        (r"\bgmSelected\.quorum\.([a-z_]+)", (S.Quorum,)),
        (r"\bgmSelected\.frequency\.([a-z_]+)", (S.Frequency,)),
        (r"\bd\.([a-z_]+)", (S.DecisionResponse,)),
        (r"\bn\.([a-z_]+)", (S.MeetingNotice,)),
        (r"\bh\.([a-z_]+)", (S.HistoryEntry,)),
        (r"\ba\.([a-z_]+)", (S.AttendeeRow,)),
        (r"\br\.([a-z_]+)", (S.RosterPerson, S.MeetingMarkRow)),
    ])
    def test_fields_exist_in_the_models(self, pattern, models):
        allowed = set().union(*(m.model_fields for m in models)) | {"walkIn"}
        fields = set(re.findall(pattern, _block(ADMIN_HTML))) - {"length"}
        assert fields and fields <= allowed, fields - allowed

    def test_the_list_and_the_link_read_summary_fields(self):
        lst = _between(_block(ADMIN_HTML), "<!-- The list", "<!-- One meeting -->")
        assert set(re.findall(r"\bm\.([a-z_]+)", lst)) <= set(S.MeetingSummary.model_fields)
        box = _links(ADMIN_HTML)[0]
        assert set(re.findall(r"\bm\.([a-z_]+)", box)) <= set(S.MeetingSummary.model_fields)
        assert set(re.findall(r"\bd\.([a-z_]+)", box)) - {"slice"} <= set(S.DecisionResponse.model_fields)
        js_fields = set(re.findall(r"\b(?:m|b)\.(body_type_code|organization_pk|is_convening|meeting_kind|full_view|decisions)\b", GM_JS))
        assert js_fields <= set(S.MeetingDetail.model_fields) | set(S.MeetingBody.model_fields)

    def test_the_reference_fields_it_reads_exist(self):
        for field in set(re.findall(r"\br\.([a-z_]+)", _between(GM_JS, "get gmScheduleChoices()", "get gmCanSchedule()"))) \
                | set(re.findall(r"gmRef\.([a-z_]+)", GM_JS + _block(ADMIN_HTML))):
            assert field in S.MeetingReference.model_fields, field

    def test_it_calls_only_routes_the_router_has(self):
        from api.routers.governance_meetings import router

        norm = lambda p: re.sub(r"\{[^}]+\}", "{x}", p)                     # noqa: E731
        paths = {norm(r.path) for r in router.routes}
        lits = {re.sub(r"\$\{[^}]+\}", "{x}", "/api/v1/governance/meetings" + lit) for lit in re.findall(r"`\$\{API\}([^`?]*)", GM_JS)
                if not lit.startswith("${")}                                  # ${API}${query}: the list, its query string after it
        lits |= {re.sub(r"\$\{[^}]+\}", "{x}", lit) for lit in re.findall(r"`(/api/v1/governance/meetings/decisions/[^`?]*)`", GM_JS)}
        assert lits and lits <= paths, lits - paths
        assert "/api/v1/governance/meetings/decisions/{x}/done" in lits and "/api/v1/governance/meetings/{x}/held" in lits

    def test_what_it_sends_is_what_the_models_accept(self):
        bodies = {
            S.MeetingCreate: ("meeting_kind", "body_master_pk", "meeting_date", "start_time", "end_time", "event_location_pk", "place_text", "agenda", "event_pk"),
            S.MeetingUpdate: ("start_time", "end_time", "event_location_pk", "place_text", "agenda", "event_pk"),
            S.RescheduleBody: ("meeting_date", "start_time", "end_time", "reason"),
            S.MinutesBody: ("minutes_text", "minutes_recorded_on", "reason"),
            S.DecisionCreate: ("decision_text", "assigned_to_sangha_sevi_pk", "target_date", "finance_step"),
            S.DecisionUpdate: ("decision_text", "assigned_to_sangha_sevi_pk", "target_date", "reason"),
            S.DecisionDone: ("done_on", "done_note"),
            S.FinanceStep: ("step", "finance_budget_pk", "finance_year_audit_pk"),
            S.MeetingLink: ("governance_meeting_pk", "governance_meeting_decision_pk", "record_meeting"),
            S.MeetingRecordNow: ("meeting_date", "decision_text", "attendee_sangha_sevi_pks", "minutes_text", "place_text"),
        }
        for model, keys in bodies.items():
            assert set(keys) <= set(model.model_fields), (model.__name__, set(keys) - set(model.model_fields))
            for key in keys:
                assert re.search(rf"\b{key}\s*[:=]", GM_JS), (model.__name__, key)


class TestTheRulesShownAreTheServers:
    def test_labels_and_badges_cover_every_server_value(self):
        for name, values in (("MEETING_STATUS_LABELS", MS.STATUSES), ("MEETING_STATUS_BADGE_MAP", MS.STATUSES), ("MEETING_KIND_LABELS", MS.KINDS),
                             ("MEETING_DECISION_LABELS", MS.DECISION_STATUSES), ("MEETING_DECISION_BADGE_MAP", MS.DECISION_STATUSES),
                             ("MEETING_HISTORY_LABELS", MS.HISTORY_ACTIONS), ("MEETING_NOTICE_LABELS", MS.NOTICE_ACTIONS)):
            block = _between(CONFIG, f"{name}:", "}")
            for v in values:
                assert re.search(rf"\b{v}:", block), (name, v)
        for cls in set(re.findall(r'"(badge-[a-z-]+)"', _between(CONFIG, "MEETING_STATUS_LABELS", "MEETING_HISTORY_LABELS"))):
            assert f".{cls}" in BADGES, cls

    def test_the_finance_step_table_is_the_servers(self):
        table = _between(GM_JS, "const STEP_MEETINGS = {", "};")
        for purpose, (kind, body_type) in MS.STEP_MEETINGS.items():
            want = f'"{body_type}"' if body_type else "null"
            assert re.search(rf'{purpose}: \["{kind}", {want}\]', table), purpose
        labels = _between(GM_JS, "const STEP_LABELS = {", "};")
        for purpose in MS.STEP_MEETINGS:
            assert f'{purpose}: "{MS.step_label(purpose)}"' in labels, purpose

    def test_the_decision_steps_are_the_routers(self):
        pattern = S.FinanceStep.model_fields["step"].metadata[0].pattern
        steps = re.findall(r'step: "([A-Z_]+)"', _between(GM_JS, "const DECISION_STEPS = [", "];"))
        assert steps and all(re.fullmatch(pattern, s) for s in steps)
        from api.schemas.finance import AUDIT_STATUSES, BUDGET_STATUSES
        for status in re.findall(r'status: "([A-Z_]+)"', _between(GM_JS, "const DECISION_STEPS = [", "];")):
            assert status in AUDIT_STATUSES or status in BUDGET_STATUSES, status

    def test_buttons_follow_the_servers_flags(self):
        block = _block(ADMIN_HTML)
        assert "if (!m || !m.is_secretary) return {};" in GM_JS                 # every Secretary move needs the seat (M-1)
        assert ':disabled="!gmSelected.can_hold"' in block and "gmSelected.hold_problem" in block
        assert 'x-show="d.can_mark_done"' in block                                # the assignee marks done (M-11)
        assert 'x-show="!gmFull"' in block and 'x-show="gmFull"' in block          # the restricted administrator view (M-8a)
        assert 'x-show="gmOnDashboard && gmSitsOnBody"' in block                  # decisions assigned to me: body members (M-12)
        assert not re.search(r"(TREASURER|PRESIDENT)\b", GM_JS)                   # no seat logic on the page


@pytest.mark.skipif(NODE is None, reason="node not available")
class TestUnderNode:
    def _run(self, body: str, host: str = "admin"):
        script = f"""
        global.window = global; global.document = {{ hidden: false, addEventListener() {{}}, removeEventListener() {{}} }};
        global.NSS = {{ formatDate: (d) => "D(" + d + ")", meetingKindLabel: (k) => "K:" + k, errorMessage: (d, s) => (d && d.detail) || ("HTTP " + s) }};
        global.NSSDialog = {{ confirm: async () => true }};
        const calls = []; let replies = {{}};
        global.NSSAuth = {{ apiFetch: async (path, opts) => {{
            calls.push([(opts && opts.method) || "GET", path, opts && opts.body ? JSON.parse(opts.body) : null]);
            const key = Object.keys(replies).find((k) => path.startsWith(k));
            const data = key ? replies[key] : {{}};
            return {{ ok: true, status: 200, json: async () => data, headers: {{ get: () => null }} }};
        }} }};
        {ATT_REG}
        {EVT_REG}
        {GM_JS}
        const G = window.NSSGovMeetings;
        const h = G.install(window.NSSEventRegister.install({{ tab: "governance", activeTab: "govMeetings" }}), {{ host: "{host}" }});
        const body = (pk, type, org, conv) => ({{ body_master_pk: pk, body_name: pk, body_type_code: type, organization_pk: org || null, is_convening: conv !== false }});
        (async () => {{ {body} }})().then((out) => console.log(JSON.stringify(out)));
        """
        done = subprocess.run([NODE, "-e", script], capture_output=True, text=True, timeout=30)
        assert done.returncode == 0, done.stderr
        return json.loads(done.stdout.strip().splitlines()[-1])

    def test_which_meeting_a_finance_step_needs(self):
        out = self._run("""
            const kgb = { meeting_kind: "BODY", bodies: [body("k", "KENDRA_GOVERNING_BODY")] };
            const sakhaMahila = { meeting_kind: "BODY", bodies: [body("s", "MAHILA_PARICHALANA_MANDALI", "org1")] };
            const mahila = { meeting_kind: "BODY", bodies: [body("m", "MAHILA_PARICHALANA_MANDALI")] };
            const combined = { meeting_kind: "COMBINED", bodies: [body("k", "KENDRA_GOVERNING_BODY"), body("a", "ADVISORY_BOARD", null, false)] };
            return { kgb: G.purposesOf(kgb), sakhaMahila: G.purposesOf(sakhaMahila), mahila: G.purposesOf(mahila), combined: G.purposesOf(combined),
                     kgbSteps: G.decisionStepsFor(kgb).map((s) => s.step), combinedSteps: G.decisionStepsFor(combined).map((s) => s.step),
                     mahilaSteps: G.decisionStepsFor(mahila).map((s) => s.step + "/" + s.basis), ab: G.hasAdvisoryBoard(combined) };
        """)
        assert out == {"kgb": ["KENDRA_GOVERNING_BODY"], "sakhaMahila": [], "mahila": ["MAHILA_GOVERNING_BODY"], "combined": ["COMBINED"],
                       "kgbSteps": ["BUDGET_PASS", "AUDIT_GOVERNING_BODY"], "combinedSteps": ["AUDIT_APPROVAL"],
                       "mahilaSteps": ["AUDIT_APPROVAL/MAHILA"], "ab": True}

    def test_the_link_a_finance_step_sends(self):
        out = self._run("""
            const L = G.newLink("COMBINED");
            const a = G.linkPayload(L); L.meetingPk = "m1"; const b = G.linkPayload(L); L.decisionPk = "d1"; const c = G.linkPayload(L);
            const R = G.newLink("GENERAL_BODY"); R.mode = "record";
            const d = G.linkPayload(R); R.record.meeting_date = "2999-01-01"; const e = G.linkPayload(R);
            R.record.meeting_date = "2026-11-01"; const f = G.linkPayload(R);
            Object.assign(R.record, { decision_text: " Placed ", minutes_text: "  ", place_text: "" }); const g = G.linkPayload(R);
            return { a, b, c, d, e, f, g };
        """)
        assert out["a"] == {"error": "Choose the combined meeting of the Governing Body and the Advisory Board (a held one)."}
        assert out["b"] == {"error": "Choose the decision of that meeting this step rests on."}
        assert out["c"] == {"meeting": {"governance_meeting_pk": "m1", "governance_meeting_decision_pk": "d1"}}
        assert out["d"] == {"error": "Enter the date of a meeting of the General Body of the Kendra Sangha."}
        assert out["e"] == {"error": "The meeting date cannot be in the future."}
        assert out["f"] == {"error": "Enter the decision the meeting took."}
        assert out["g"] == {"meeting": {"record_meeting": {"meeting_date": "2026-11-01", "decision_text": "Placed", "attendee_sangha_sevi_pks": [],
                                                          "minutes_text": None, "place_text": None}}}

    def test_record_now_is_offered_to_the_convening_secretary_only(self):
        out = self._run("""
            const k = G.newLink("KENDRA_GOVERNING_BODY"), m = G.newLink("MAHILA_GENERAL_BODY");
            h.gmRef = { can_convene_combined: true, can_convene_mahila_general_body: false, my_bodies: [] };
            const kendraSecretary = [h.gmLinkCanRecord(k), h.gmLinkCanRecord(m)];
            h.gmRef = { can_convene_combined: false, can_convene_mahila_general_body: true, my_bodies: [] };
            return { kendraSecretary, mahilaSecretary: [h.gmLinkCanRecord(k), h.gmLinkCanRecord(m)] };
        """)
        assert out == {"kendraSecretary": [True, False], "mahilaSecretary": [False, True]}

    def test_the_link_lists_only_held_meetings_of_the_right_body_and_picks_a_lone_decision(self):
        out = self._run("""
            h.gmRef = { my_bodies: [] };
            replies["/api/v1/governance/meetings?"] = { items: [
                { governance_meeting_pk: "m1", meeting_kind: "BODY", bodies: [body("k", "KENDRA_GOVERNING_BODY")] },
                { governance_meeting_pk: "m2", meeting_kind: "BODY", bodies: [body("s", "SAKHA_GOVERNING_BODY", "org1")] }], total: 2 };
            replies["/api/v1/governance/meetings/m1"] = { full_view: true, decisions: [{ governance_meeting_decision_pk: "d1" }] };
            const L = G.newLink("KENDRA_GOVERNING_BODY");
            await h.gmLinkLoad(L);
            return { asked: calls[0][1], meetings: L.meetings.map((m) => m.governance_meeting_pk), meeting: L.meetingPk, decision: L.decisionPk };
        """)
        assert out == {"asked": "/api/v1/governance/meetings?status=HELD&meeting_kind=BODY", "meetings": ["m1"], "meeting": "m1", "decision": "d1"}

    def test_a_restricted_meeting_shows_no_decisions(self):
        out = self._run("""
            replies["/api/v1/governance/meetings/m1"] = { full_view: false };
            const L = G.newLink("KENDRA_GOVERNING_BODY"); L.meetingPk = "m1";
            await h.gmLinkMeetingChanged(L);
            return { restricted: L.restricted, decisions: L.decisions };
        """)
        assert out == {"restricted": True, "decisions": []}

    def test_the_dashboard_splits_advisory_board_meetings_from_the_rest(self):
        out = self._run("""
            const ab = { governance_meeting_pk: "a", meeting_date: "2026-12-01", full_view: true, bodies: [body("ab", "ADVISORY_BOARD")] };
            const sakha = { governance_meeting_pk: "s", meeting_date: "2026-12-02", full_view: true, bodies: [body("sg", "SAKHA_GOVERNING_BODY", "o")] };
            const restricted = { governance_meeting_pk: "r", meeting_date: "2026-12-03", full_view: false, bodies: [body("x", "SAKHA_GOVERNING_BODY", "o")] };
            h.gmItems = [ab, sakha, restricted];
            h.gmMyDecisions = [{ governance_meeting_pk: "a", decision_id: "GMD1" }, { governance_meeting_pk: "s", decision_id: "GMD2" }];
            h.gmRef = { my_bodies: [{ body_master_pk: "ab", body_type_code: "ADVISORY_BOARD", is_secretary: false }], sits_on_body: true };
            h.tab = "governance"; const gov = [h.gmRows.map((m) => m.governance_meeting_pk), h.gmDecisionRows.map((d) => d.decision_id)];
            h.tab = "advisoryBoard"; const adv = [h.gmRows.map((m) => m.governance_meeting_pk), h.gmDecisionRows.map((d) => d.decision_id), h.gmTabShown];
            h.gmRef = { my_bodies: [], sits_on_body: true };
            h.tab = "governance"; const notOnBoard = h.gmRows.map((m) => m.governance_meeting_pk);
            h.tab = "advisoryBoard"; const hidden = h.gmTabShown;
            return { gov, adv, notOnBoard, hidden };
        """, host="dashboard")
        assert out["gov"] == [["s"], ["GMD2"]]                       # the restricted row is the admin console's, never the dashboard's
        assert out["adv"] == [["a"], ["GMD1"], True]
        assert out["notOnBoard"] == ["s", "a"]                       # not on the Board: everything is on the Governance tab (newest first)
        assert out["hidden"] is False

    def test_the_admin_console_lists_everything_it_may_see_sorted(self):
        out = self._run("""
            h.gmItems = [{ governance_meeting_pk: "1", meeting_date: "2026-01-01", status: "HELD", full_view: false, bodies: [] },
                         { governance_meeting_pk: "2", meeting_date: "2026-03-01", status: "SCHEDULED", full_view: true, bodies: [] }];
            const byDate = h.gmRows.map((m) => m.governance_meeting_pk);
            h.gmSortBy("meeting_date"); const asc = h.gmRows.map((m) => m.governance_meeting_pk);
            h.gmSortBy("status"); const status = [h.gmRows.map((m) => m.status), h.gmSortMark("status")];
            return { byDate, asc, status };
        """)
        assert out == {"byDate": ["2", "1"], "asc": ["1", "2"], "status": [["SCHEDULED", "HELD"], " ▼"]}

    def test_what_the_secretary_may_call_and_do(self):
        out = self._run("""
            h.gmRef = { my_bodies: [{ body_master_pk: "b1", body_name: "Sakha GB", body_type_code: "SAKHA_GOVERNING_BODY", is_secretary: true },
                                    { body_master_pk: "b2", body_name: "Other", body_type_code: "X", is_secretary: false }],
                        can_convene_combined: true, can_convene_general_body: true, can_convene_mahila_general_body: false };
            const choices = h.gmScheduleChoices.map((c) => c.value);
            h.gmSelected = { status: "SCHEDULED", is_secretary: false }; const member = h.gmMoves;
            h.gmSelected = { status: "SCHEDULED", is_secretary: true }; const scheduled = h.gmMoves;
            h.gmSelected = { status: "HELD", is_secretary: true }; const held = h.gmMoves;
            return { choices, member, scheduled, held };
        """)
        assert out["choices"] == ["BODY:b1", "COMBINED", "GENERAL_BODY"]
        assert out["member"] == {}
        assert out["scheduled"] == {"edit": True, "reschedule": True, "cancel": True, "held": True, "minutes": False, "decisions": False, "register": False}
        assert out["held"]["minutes"] and out["held"]["decisions"] and out["held"]["register"] and not out["held"]["edit"]

    def test_scheduling_sends_the_create_body_and_opens_the_meeting(self):
        out = self._run("""
            replies["/api/v1/governance/meetings"] = { governance_meeting_pk: "m9", meeting_id: "GM9", full_view: true, status: "SCHEDULED", bodies: [] };
            h.gmForm = Object.assign(h.gmForm, { choice: "", meeting_date: "" }); await h.gmSubmitSchedule(); const noChoice = [calls.length, h.gmForm.error];
            Object.assign(h.gmForm, { choice: "BODY:b1", meeting_date: "2027-01-05", place_text: " Hall ", agenda: " 1. Accounts " });
            await h.gmSubmitSchedule();
            return { noChoice, post: calls[0], opened: h.gmView, note: h.gmNote };
        """)
        assert out["noChoice"] == [0, "Choose which meeting you are calling."]
        assert out["post"] == ["POST", "/api/v1/governance/meetings", {"meeting_kind": "BODY", "body_master_pk": "b1", "meeting_date": "2027-01-05",
                               "start_time": None, "end_time": None, "event_location_pk": None, "place_text": "Hall", "agenda": "1. Accounts", "event_pk": None}]
        assert out["opened"] == "meeting" and out["note"] == "Meeting GM9 is scheduled. The members have been notified."

    def test_reschedule_and_cancel_need_a_reason_and_minutes_corrections_too(self):
        out = self._run("""
            h.gmSelected = { governance_meeting_pk: "m1", meeting_date: "2027-01-05", status: "SCHEDULED", is_secretary: true, minutes_text: null };
            h.gmOpenAction("cancel"); await h.gmSubmitAction(); const cancel = [calls.length, h.gmAction.error];
            h.gmAction.reason = "Flood"; await h.gmSubmitAction(); const sent = calls[0];
            h.gmSelected = { governance_meeting_pk: "m1", status: "HELD", is_secretary: true, minutes_text: "Old" };
            h.gmEditMinutes(); h.gmMinutesForm.minutes_text = "New"; await h.gmSaveMinutes(); const minutes = [calls.length, h.gmMinutesForm.error];
            return { cancel, sent, minutes };
        """)
        assert out["cancel"] == [0, "Give the reason (the members are told)."]
        assert out["sent"] == ["POST", "/api/v1/governance/meetings/m1/cancel", {"reason": "Flood"}]
        assert out["minutes"] == [1, "Say why the minutes are corrected (the earlier text is kept)."]

    def test_a_decision_can_carry_its_finance_step(self):
        out = self._run("""
            replies["/api/v1/governance/meetings/m1"] = { governance_meeting_pk: "m1" };
            h.gmSelected = { governance_meeting_pk: "m1", meeting_kind: "BODY", status: "HELD", is_secretary: true, bodies: [body("k", "KENDRA_GOVERNING_BODY")] };
            const steps = h.gmDecisionSteps.map((s) => s.step);
            h.gmOpenDecision(null); h.gmDecisionForm.decision_text = "The budget is passed."; h.gmDecisionForm.step = "BUDGET_PASS";
            await h.gmSaveDecision(); const noTarget = [calls.length, h.gmDecisionForm.error];
            h.gmDecisionForm.targetPk = "b1"; await h.gmSaveDecision();
            return { steps, noTarget, post: calls[0] };
        """)
        assert out["steps"] == ["BUDGET_PASS", "AUDIT_GOVERNING_BODY"]
        assert out["noTarget"] == [0, "Choose which budget / audit this decision is the step of."]
        assert out["post"] == ["POST", "/api/v1/governance/meetings/m1/decisions", {"decision_text": "The budget is passed.", "assigned_to_sangha_sevi_pk": None,
                               "target_date": None, "finance_step": {"step": "BUDGET_PASS", "finance_budget_pk": "b1", "finance_year_audit_pk": None}}]

    def test_the_one_register_marks_a_meeting_without_days(self):
        out = self._run("""
            replies["/api/v1/governance/meetings/m1/register"] = { governance_meeting_pk: "m1", status: "HELD", can_mark: true, search_only: false,
                roster: [{ sangha_sevi_pk: "s1", member_name: "Asha" }], marks: [], server_time: "2026-12-15T10:00:00Z" };
            replies["/api/v1/governance/meetings/m1/marks"] = [{ key: "s1|WHOLE", sangha_sevi_pk: "s1", is_active: true, version: "2026-12-15T10:01:00Z" }];
            await h.evrOpen("m1", "meeting");
            const row = h.evrRows[0]; h.evrToggle(row); await h.evrSave();
            h._evrStopPolling();
            h.gmView = "meeting"; h.gmSection = "attendance"; const shown = h._evrShown(); h.gmSection = "minutes"; const hidden = h._evrShown();
            return { open: calls[0][1], key: h.evrKey(row), save: calls.find((c) => c[0] === "POST"), present: h.evrIsPresent(row), shown, hidden, pk: h.evrPk };
        """)
        assert out["open"] == "/api/v1/governance/meetings/m1/register" and out["key"] == "s1|WHOLE" and out["pk"] == "m1"
        assert out["save"] == ["POST", "/api/v1/governance/meetings/m1/marks",
                               {"records": [{"sangha_sevi_pk": "s1", "present": True, "expected_version": None}], "overwrite_keys": []}]
        assert out["present"] is True and out["shown"] is True and out["hidden"] is False
