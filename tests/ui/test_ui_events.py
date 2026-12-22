"""
Programmes & Events screens (Tier 8; SOL-MOD21-006, §17 / §18) - DB-free: source parsing of admin.html / dashboard.html and the
three scripts (events-admin.js, events-member.js, event-register.js), plus the pure helpers run under node. Nothing is opened in a
browser.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from api.schemas.events import (Collection, EventDetail, EventSummary, MyRegistration, Notice, ProgrammeTypeResponse,
                                VenueResponse)
from api.services import event_service as ES

FE = Path(__file__).resolve().parents[2] / "frontend"
JS = FE / "assets" / "js"
ADMIN_HTML = (FE / "admin.html").read_text(encoding="utf-8")
DASH_HTML = (FE / "dashboard.html").read_text(encoding="utf-8")
ADMIN_JS = (JS / "admin.js").read_text(encoding="utf-8")
DASH_JS = (JS / "dashboard.js").read_text(encoding="utf-8")
EVT_ADMIN = (JS / "events-admin.js").read_text(encoding="utf-8")
EVT_MEMBER = (JS / "events-member.js").read_text(encoding="utf-8")
EVT_REG = (JS / "event-register.js").read_text(encoding="utf-8")
ATT_REG = (JS / "attendance-register.js").read_text(encoding="utf-8")
CONFIG = (JS / "nss-config.js").read_text(encoding="utf-8")
BADGES = (FE / "assets" / "css" / "badges.css").read_text(encoding="utf-8")
NODE = shutil.which("node")


def _between(text: str, start: str, end: str) -> str:
    i = text.index(start)
    return text[i:text.index(end, i)]


def _admin_events() -> str:
    return _between(ADMIN_HTML, "VIEW: Programmes & Events (Tier 8", "<!-- /evtEvents -->")


def _admin_venues() -> str:
    return _between(ADMIN_HTML, "VIEW: Event venues", "<!-- /evtVenues -->")


def _admin_types() -> str:
    return _between(ADMIN_HTML, "VIEW: Programme types", "<!-- /evtTypes -->")


def _admin_all() -> str:
    return _between(ADMIN_HTML, "VIEW: Programmes & Events (Tier 8", "<!-- /evtTypes -->")


def _member() -> str:
    return _between(DASH_HTML, "<!-- ── Events (Programmes & Events", "<!-- ── Pranami (Finance")


def _defined(*sources: str, prefix: str) -> set:
    out = set()
    for src in sources:
        out |= set(re.findall(rf"\b({prefix}[A-Za-z]*)\s*[(:]", src)) | set(re.findall(rf"\bget ({prefix}[A-Za-z]*)\(", src))
    return out


class TestWiring:
    def test_both_pages_load_the_scripts_after_the_attendance_register(self):
        for html, mixin in ((ADMIN_HTML, "events-admin.js"), (DASH_HTML, "events-member.js")):
            att = html.index('<script src="/assets/js/attendance-register.js"></script>')
            reg = html.index('<script src="/assets/js/event-register.js"></script>')
            mix = html.index(f'<script src="/assets/js/{mixin}"></script>')
            assert att < reg < mix                                   # the register's poller reads NSSAttendanceRegister.LIVE_POLL
            assert html.index('<script src="/assets/js/nss-config.js"></script>') < mix       # LEVELS reads NSS at load time

    def test_the_register_serves_events_and_meetings_through_one_hook_per_kind(self):
        # One register (event-register.js), two kinds: each mixin brings its own "is it on screen" hook, the register dispatches.
        # (Checked mixin by mixin, not as one exact chain: the chain grows whenever a page gains a mixin - the Homes, 2026-12-21.)
        for mixin in ("NSSAttendanceRegister.install(", "NSSEventRegister.install(", "NSSGovMeetings.install(", "NSSEventsAdmin.install({"):
            assert mixin in ADMIN_JS, mixin
        for mixin in ("NSSAttendanceRegister.install(", "NSSEventRegister.install(", "NSSGovMeetings.install(", "NSSEventsMember.install({"):
            assert mixin in DASH_JS, mixin
        for js, name in ((EVT_ADMIN, "admin"), (EVT_MEMBER, "member")):
            assert "_evtRegisterShown()" in js and "_evrShown()" not in js, name
        shown = _between(EVT_REG, "_evrShown() {", "},")
        assert "this._gmRegisterShown" in shown and "this._evtRegisterShown" in shown
        assert 'this.evrOpen(pk, "event")' in EVT_MEMBER and 'this.evrOpen(pk, "event")' in EVT_ADMIN

    def test_admin_tabs_have_titles_loaders_and_an_area(self):
        for tab in ("evtEvents", "evtVenues", "evtTypes"):
            assert re.search(rf'{tab}: "[^"]+"', ADMIN_JS), tab
            assert re.search(rf"{tab}: \(\) => this\.can(View|Configure)Events && this\.evtEnterTab\(\"{tab}\"\)", ADMIN_JS), tab
            assert re.search(rf"{tab}: \{{ reload: \(h\) => h\.evtLiveReload\(\), busy: \(h\) => h\.evtLiveBusy\(\) \}}", ADMIN_JS), tab
            assert f"evtEnterTab('{tab}')" in ADMIN_HTML, tab
        assert 'if (/^evt[A-Z]/.test(tab)) return "events";' in ADMIN_JS
        assert "events: this.canViewEvents," in ADMIN_JS
        assert "&& !this.canViewEvents) {" in ADMIN_JS                       # an events-only admin is not sent to /dashboard

    def test_programme_types_need_event_configure_in_the_sidebar(self):
        nav = _between(ADMIN_HTML, "Programmes & Events group", "Audit & Diagnostics group")
        assert '<template x-if="canViewEvents">' in nav
        assert nav.index('<template x-if="canConfigureEvents">') < nav.index("evtEnterTab('evtTypes')")

    def test_member_tab_has_a_title_a_nav_item_and_a_notice_badge(self):
        assert 'events: "Events"' in DASH_JS
        assert "switchTab('events')" in DASH_HTML and 'x-text="evmUnseenCount()"' in DASH_HTML
        assert "this._loadEventNoticeCount()" in DASH_JS


class TestLiveFeed:
    EVENT_TABLES = {"programme_type", "event_location", "event", "event_participant_type", "event_day", "event_session", "event_history",
                    "event_registration"}

    def test_every_event_table_on_the_feed_reaches_an_admin_tab(self):
        from api.routers.live import LIVE_FEED_TABLES

        block = _between(ADMIN_JS, "// LIVE_TABLE_TABS:begin", "// LIVE_TABLE_TABS:end")
        assert self.EVENT_TABLES <= set(LIVE_FEED_TABLES)
        for table in self.EVENT_TABLES:
            assert re.search(rf"\n    {table}: \[[^\]]*\"evt", block), table

    def test_attendance_stays_off_the_feed(self):
        from api.routers.live import LIVE_FEED_TABLES

        assert "event_attendance" not in LIVE_FEED_TABLES and "event_attendance_marker" not in LIVE_FEED_TABLES
        assert "advisory_board_meeting" not in LIVE_FEED_TABLES and "advisory_board_decision" not in LIVE_FEED_TABLES   # §19: gone

    def test_the_member_page_follows_its_events_and_the_badge_in_the_background(self):
        block = _between(DASH_JS, "// LIVE_TABLE_TABS:begin", "// LIVE_TABLE_TABS:end")
        for table in ("event", "event_history", "event_registration"):
            assert re.search(rf"\n    {table}: \[[^\]]*\"eventsBadge\"", block), table
        assert re.search(r"eventsBadge: \{ background: true, reload: \(h\) => h\._loadEventNoticeCount\(\)", DASH_JS)


class TestPanelsAgreeWithTheMixinsAndTheApi:
    def test_every_admin_identifier_is_defined(self):
        panel = _admin_all()
        used = set(re.findall(r"\b(evt[A-Z][A-Za-z]*)\b", panel)) - {"evtEvents", "evtVenues", "evtTypes"}
        assert used - _defined(EVT_ADMIN, prefix="evt") == set()
        used_r = set(re.findall(r"\b(evr[A-Z][A-Za-z]*)\b", panel))
        assert used_r - _defined(EVT_REG, prefix="evr") == set()

    def test_every_member_identifier_is_defined(self):
        panel = _member()
        assert set(re.findall(r"\b(evm[A-Z][A-Za-z]*)\b", panel)) - _defined(EVT_MEMBER, prefix="evm") == set()
        assert set(re.findall(r"\b(evr[A-Z][A-Za-z]*)\b", panel)) - _defined(EVT_REG, prefix="evr") == set()
        state = set(re.findall(r"\b([a-zA-Z]+):", EVT_MEMBER[EVT_MEMBER.index("evm: {"):EVT_MEMBER.index("},", EVT_MEMBER.index("evm: {"))]))
        assert set(re.findall(r"\bevm\.([a-zA-Z]+)", panel)) <= state

    @pytest.mark.parametrize("pattern,model", [
        (r"\bevtSelected\.([a-z_]+)", EventDetail),
        (r"\bevm\.detail\.([a-z_]+)", EventDetail),
        (r"\bevtSelected\.collection\.([a-z_]+)", Collection),
        (r"\bevm\.detail\.my_registration\.([a-z_]+)", MyRegistration),
    ])
    def test_the_fields_read_off_an_event_exist_in_the_api_model(self, pattern, model):
        text = _admin_all() + _member()
        fields = set(re.findall(pattern, text))
        assert fields and fields <= set(model.model_fields), fields - set(model.model_fields)

    def test_the_list_rows_notices_decisions_venues_and_types_read_real_fields(self):
        member = _member()
        lists = _between(member, "<!-- Upcoming / past events -->", "<!-- One event -->")
        assert set(re.findall(r"\be\.([a-z_]+)", lists)) <= set(EventSummary.model_fields)
        assert set(re.findall(r"\bn\.([a-z_]+)", member)) <= set(Notice.model_fields) | {"fresh"}     # `fresh`: unread when the list was opened (page-side)
        mine = _between(member, "<!-- My registrations -->", "<!-- Notices -->")
        assert set(re.findall(r"\br\.([a-z_]+)", mine)) <= set(MyRegistration.model_fields)
        assert set(re.findall(r"\bv\.([a-z_]+)", _admin_venues())) <= set(VenueResponse.model_fields)
        assert set(re.findall(r"\bt\.([a-z_]+)", _admin_types())) <= set(ProgrammeTypeResponse.model_fields)
        admin_list = _between(_admin_events(), "<!-- Events list -->", "<!-- One event -->")
        assert set(re.findall(r"\be\.([a-z_]+)", admin_list)) <= set(EventSummary.model_fields)

    def test_the_mixins_call_only_routes_the_routers_have(self):
        from api.routers.attendance import router as att_router
        from api.routers.events import router

        norm = lambda p: re.sub(r"\{[^}]+\}", "{x}", p)                     # noqa: E731
        # a ${...} not right after "/" is a query-string suffix (e.g. the venue search), not part of the path
        path_of = lambda lit: norm(re.sub(r"\$\{[^}]+\}", "{x}", re.sub(r"(?<!/)\$\{.*$", "", lit)))    # noqa: E731
        paths = {norm(r.path.replace("/api/v1/events", "")) for r in router.routes}
        for src in (EVT_ADMIN, EVT_MEMBER):
            for lit in set(re.findall(r"`\$\{API\}([^`?]*)", src)):
                assert path_of(lit) in paths, lit
        att = {norm(r.path) for r in att_router.routes}
        for lit in set(re.findall(r"`(/api/v1/attendance/events/[^`?]*)", EVT_ADMIN)):
            assert path_of(lit) in att, lit

    def test_the_register_calls_only_routes_both_kinds_have(self):
        # event-register.js builds every URL as <the kind's base>/<suffix>: each suffix must exist under BOTH bases.
        from api.routers.attendance import router as att_router
        from api.routers.governance_meetings import router as gm_router

        norm = lambda p: re.sub(r"\{[^}]+\}", "{x}", p)                     # noqa: E731
        routes = {norm(r.path) for r in att_router.routes} | {norm(r.path) for r in gm_router.routes}
        suffixes = set(re.findall(r"`\$\{(?:this\._evrBase|kindOf\(this\.evrKind\)\.base\(pk\))\}(/[a-z-]+)", EVT_REG))
        assert suffixes == {"/register", "/marks", "/member-lookup", "/live"}
        for base in ("/api/v1/attendance/events/{x}", "/api/v1/governance/meetings/{x}"):
            for suffix in suffixes:
                assert base + suffix in routes, base + suffix


class TestTheRulesShownAreTheServers:
    def test_status_labels_and_badges_cover_every_server_value(self):
        for name, values in (("EVENT_STATUS_LABELS", ES.STATUSES), ("EVENT_STATUS_BADGE_MAP", ES.STATUSES),
                             ("EVENT_REGISTRATION_LABELS", ES.REGISTRATION_STATUSES), ("EVENT_REGISTRATION_BADGE_MAP", ES.REGISTRATION_STATUSES),
                             ("EVENT_HISTORY_LABELS", ES.HISTORY_ACTIONS), ("EVENT_NOTICE_LABELS", ES.NOTICE_ACTIONS)):
            block = _between(CONFIG, f"{name}:", "}")
            for v in values:
                assert re.search(rf"\b{v}:", block), (name, v)

    def test_badges_reuse_existing_classes(self):
        for cls in set(re.findall(r'"(badge-[a-z-]+)"', _between(CONFIG, "EVENT_STATUS_LABELS", "eventStatusLabel("))):
            assert f".{cls}" in BADGES, cls

    def test_the_organizer_levels_match_the_server_and_never_offer_the_advisory_board(self):
        assert 'const LEVELS = ["KENDRA", ...NSS.SAKHA_LIKE_ORG_TYPES, "ANCHALIKA_SANGHA", "ZILLA_SANGHA", "PATHA_CHAKRA", "MAHILA_SANGHA"];' in EVT_ADMIN
        assert ES.DEFAULT_ORGANIZER_TYPES[0] == "KENDRA" and ES.DEFAULT_ORGANIZER_TYPES[-4:] == ("ANCHALIKA_SANGHA", "ZILLA_SANGHA", "PATHA_CHAKRA", "MAHILA_SANGHA")
        assert "ADVISORY_BOARD" not in re.search(r"const LEVEL_LABELS = \{.*?\};", EVT_ADMIN, re.S).group(0)
        # §21: the organizer is one of the caller's own organizations (the server never lists the Advisory Board), as the type allows
        assert "own.filter((o) => t.allowed_organizer_type_codes.includes(o.type_code))" in EVT_ADMIN
        assert ES.ADVISORY_BOARD_TYPE == "ADVISORY_BOARD" and "r[\"type_code\"] != ADVISORY_BOARD_TYPE" in (FE.parent / "api/services/event_service.py").read_text(encoding="utf-8")

    def test_a_new_event_starts_with_the_creators_own_organization(self):
        body = _between(EVT_ADMIN, "evtOpenCreate() {", "evtOpenEdit()")
        assert "this.evtRef.default_organizer" in body and "f.organizer_pk = def.organization_pk" in body

    def test_buttons_follow_the_servers_flags(self):
        panel = _admin_events()
        assert "if (!e || !e.can_manage) return {};" in EVT_ADMIN
        assert 'x-show="evtSelected.can_manage"' in panel and "evtMoves.publish" in panel
        assert "evtCanSetUpCollection" in panel and "this.canConfigureFinance" in EVT_ADMIN
        member = _member()
        assert "evm.detail.registration_problem" in member and 'x-show="evm.detail.can_mark"' in member

    def test_a_meeting_is_not_an_event_any_more(self):
        # SOL-MOD21-006 §19 / SOL-GOV-006 §12: no minutes, decisions, meeting type or system type left on the events screens.
        for text, name in ((_admin_all(), "admin.html"), (_member(), "dashboard.html"), (EVT_ADMIN, "events-admin.js"), (EVT_MEMBER, "events-member.js")):
            for gone in ("evtMinutes", "evtDecision", "evtIsMeeting", "evtCanSeeMinutes", "evtFormIsMeeting", "ADVISORY_BOARD_MEETING",
                         "is_system", "can_see_minutes", "my-decisions", "Decisions assigned to me", "advisory_board_decision_pk"):
                assert gone not in text, (name, gone)
        assert "EVENT_DECISION" not in CONFIG and "eventDecision" not in CONFIG

    def test_a_fee_is_paid_on_the_event_page_in_the_shared_popup(self):
        """Owner 18-12-2026: pay the Pranami on the event page itself - the Pranami tab's own pranamiPayFor(), the same popup."""
        body = _between(EVT_MEMBER, "async evmPay() {", "async evmPayFromList(")
        assert 'this.pranamiPayFor(d.collection.finance_head_pk, String(amount), "event")' in body
        assert "switchTab" not in body                                   # never a silent jump to another tab (owner bug report 18-12-2026)
        assert 'x-show="evm.payError" x-text="evm.payError"' in _member()
        assert 'x-show="!evmPayProblem(evm.detail)"' in _member() and 'class="evm-pay-wait" x-show="evmPayProblem(evm.detail)"' in _member()
        assert 'this.evm.payError = "";' in _between(EVT_MEMBER, "async evmAnswer(answer) {", "} catch")
        assert "evmPayFromList(r)" in _member() and "async pranamiPayFor(headPk, amount, from)" in DASH_JS

    @pytest.mark.skipif(NODE is None, reason="node not available")
    def test_why_the_pranami_cannot_be_paid_yet(self):
        script = f"""
        const window = {{}}; const NSS = {{}};
        {EVT_MEMBER}
        const t = window.NSSEventsMember.install({{}});
        const head = {{ finance_head_pk: "h", head_status: "ACTIVE", fixed_amount: "251.00" }};
        console.log(JSON.stringify([t.evmPayProblem({{ collection: null }}), t.evmPayProblem({{ collection: {{ ...head, finance_head_pk: null }} }}),
            t.evmPayProblem({{ collection: {{ ...head, head_status: "INACTIVE" }} }}), t.evmPayProblem({{ collection: {{ ...head, fixed_amount: null }} }}),
            t.evmPayProblem({{ collection: head }})]));
        """
        done = subprocess.run([NODE, "-e", script], capture_output=True, text=True, timeout=30)
        assert done.returncode == 0, done.stderr
        out = json.loads(done.stdout.strip().splitlines()[-1])
        assert "once the organizer's Treasurer has set up" in out[0] and "once the organizer's Treasurer has set up" in out[1] and "switched off" in out[2] and "no fixed amount" in out[3]
        assert out[4] is None

    def test_a_member_sees_a_live_pranami_head_even_without_the_flag(self):
        import inspect

        from api.routers import events as R
        src = inspect.getsource(R._detail)
        assert 'collection.get("finance_head_pk") and collection.get("head_status") == "ACTIVE"' in src

    def test_csp_safe_markup(self):
        for text in (_admin_all(), _member()):
            assert not re.search(r"\son[a-z]+=", text)
            assert 'x-init="init()"' not in text
            assert "<script" not in text

    def test_calendar_dates_on_the_admin_page_never_go_through_the_time_format(self):
        # admin.js's formatDate() prints a DATE AND TIME; a plain date must use NSS.formatDate.
        assert not re.search(r"[^.]formatDate\(", _admin_all())


class TestTheSharedLiveRegister:
    def test_it_uses_the_puja_registers_poll_policy_and_conflict_contract(self):
        assert "NSSAttendanceRegister.LIVE_POLL.ACTIVE_MS" in EVT_REG and "NSSAttendanceRegister.livePollDelay(" in EVT_REG
        assert "_attPollDelay" in ATT_REG and "livePollDelay(" in _between(ATT_REG, "_attPollDelay", "}")
        assert "expected_version" in EVT_REG and "overwrite" in EVT_REG and "409" in EVT_REG
        assert "If-None-Match" in EVT_REG and "since" in EVT_REG

    def test_whole_event_and_per_day_marks_are_both_offered(self):
        assert 'const WHOLE = "WHOLE";' in EVT_REG and "get evrDayOptions()" in EVT_REG


class TestWhoIsExpectedAndTheMoney:
    """SOL-MOD21-006 §20 (approved 16-12-2026): the question on the member's page, the numbers and the money on the admin's."""

    @pytest.mark.parametrize("pattern,model", [
        (r"\bevtNumbers\.([a-z_]+)", "EventNumbers"),
        (r"\bevtMoney\.([a-z_]+)", "EventMoney"),
        (r"\bevtMoney\.scope\.([a-z_]+)", "EventScope"),
        (r"\bevtMoneyDetail\.([a-z_]+)", "EventMoneyDetail"),
        (r"\bh\.([a-z_]+)", "MoneyHead"),
        (r"\bt\.(transaction_[a-z_]+|member_name|amount|financial_transaction_pk|description)\b", "MoneyEntry"),
        (r"\bo\.([a-z_]+)", "SubScopeOption"),
    ])
    def test_the_admin_reads_only_what_the_api_returns(self, pattern, model):
        from api.schemas import events as SE
        block = _between(_admin_events(), "<!-- Who is expected", "<!-- Registrations -->") + _between(_admin_events(), "Where its money is kept", "</select>")
        fields = set(re.findall(pattern, block)) - {"scope", "length"}
        allowed = set(getattr(SE, model).model_fields) | {"heads"}
        assert fields and fields <= allowed, fields - allowed

    def test_the_member_reads_the_question_fields(self):
        from api.schemas.events import EventDetail
        for f in ("asked", "my_answer", "answer_problem"):
            assert f"evm.detail.{f}" in _member() and f in EventDetail.model_fields
        assert "evmAnswer(a)" in _member() and "/answer`" in EVT_MEMBER and 'method: "PUT"' in EVT_MEMBER

    def test_no_participant_type_is_chosen_any_more(self):
        assert "evm.participantType" not in _member() + EVT_MEMBER                     # every member is a participant (§20.1)
        assert "evtToggleParticipantType(" not in _admin_events()
        assert "JSON.stringify({})" in EVT_MEMBER

    def test_the_answer_and_notice_labels_cover_the_server(self):
        block = _between(CONFIG, "EVENT_ANSWER_LABELS:", "}")
        for a in ES.ANSWERS:
            assert re.search(rf"\b{a}:", block), a
        assert "ATTENDANCE_QUESTION:" in _between(CONFIG, "EVENT_NOTICE_LABELS:", "}")

    def test_the_link_and_the_collection_follow_the_servers_flags(self):
        panel = _admin_events()
        assert 'x-show="evtSelected.can_set_finance_link && !evtLink.show"' in panel
        assert "e.money && e.money.scope" in EVT_ADMIN                     # the Pranami head goes INTO the linked sub-scope
        assert "`${API}/${this.evtSelected.event_pk}/finance-link`" in EVT_ADMIN and "`${API}/${this.evtSelected.event_pk}/money`" in EVT_ADMIN
        assert "body.financial_scope_pk = f.financial_scope_pk" in EVT_ADMIN and 'f.mode === "create"' in EVT_ADMIN

    def test_the_finance_scope_form_makes_global_scopes_and_year_sub_scopes(self):
        fin = (JS / "finance.js").read_text(encoding="utf-8")
        assert "financial_year_pk: f.spans_years ? null" in fin and "parent_scope_pk: f.spans_years ? null" in fin
        assert "!s.financial_year_pk && (s.organization_pk || null) === (org || null)" in fin       # FIN-BR-069: a global scope of the same Sangha
        assert "finScopeParentOptions" in ADMIN_HTML and 'x-model="finScopeForm.spans_years"' in ADMIN_HTML


@pytest.mark.skipif(NODE is None, reason="node not available")
class TestUnderNode:
    def _run(self, src: str, body: str):
        script = f"""
        const window = {{}}; const document = {{ addEventListener() {{}}, removeEventListener() {{}} }}; const localStorage = {{}};
        {src}
        {body}
        """
        done = subprocess.run([NODE, "-e", script], capture_output=True, text=True, timeout=30)
        assert done.returncode == 0, done.stderr
        return json.loads(done.stdout.strip().splitlines()[-1])

    def test_register_rows_merge_registered_members_with_walk_ins(self):
        out = self._run("const NSS = {};" + EVT_REG, """
            const R = window.NSSEventRegister;
            const rows = R.registerRows(
                [{ sangha_sevi_pk: "b", member_name: "Bina", participant_type_name: "Participant" },
                 { sangha_sevi_pk: "a", member_name: "Asha", participant_type_name: "Volunteer" }],
                [{ sangha_sevi_pk: "a", member_name: "Asha" }, { sangha_sevi_pk: "c", sangha_sevi_id: "SS9", member_name: "Chitra", sakha_name: "X" }]);
            console.log(JSON.stringify({ names: rows.map(r => r.member_name), walkIn: rows.map(r => r.walkIn),
                keyWhole: R.key("a", null), keyDay: R.key("a", "d1") }));
        """)
        assert out == {"names": ["Asha", "Bina", "Chitra"], "walkIn": [False, False, True], "keyWhole": "a|WHOLE", "keyDay": "a|d1"}

    def test_merge_marks_keeps_the_newest_and_reports_what_changed(self):
        out = self._run("const NSS = {};" + EVT_REG, """
            const R = window.NSSEventRegister, map = {};
            const first = R.mergeMarks(map, [{ key: "a|WHOLE", version: "2026-12-13T10:00:00Z", is_active: true }]);
            const same = R.mergeMarks(map, [{ key: "a|WHOLE", version: "2026-12-13T10:00:00Z", is_active: true }]);
            const older = R.mergeMarks(map, [{ key: "a|WHOLE", version: "2026-12-13T09:00:00Z", is_active: false }]);
            const newer = R.mergeMarks(map, [{ key: "a|WHOLE", version: "2026-12-13T11:00:00Z", is_active: false }]);
            console.log(JSON.stringify({ first, same, older, newer, active: map["a|WHOLE"].is_active }));
        """)
        assert out == {"first": ["a|WHOLE"], "same": [], "older": [], "newer": ["a|WHOLE"], "active": False}

    def test_the_poll_delay_is_the_puja_policy(self):
        out = self._run(ATT_REG, """
            const D = window.NSSAttendanceRegister.livePollDelay;
            console.log(JSON.stringify([D(0, 0, 0), D(0, 59999, 0), D(0, 60000, 0), D(1, 0, 0), D(2, 0, 0), D(3, 0, 0), D(4, 0, 0), D(9, 0, 0), D(1, 0, 20000)]));
        """)
        assert out == [2000, 2000, 10000, 4000, 8000, 16000, 30000, 30000, 20000]

    def test_config_labels_and_date_range(self):
        out = self._run(CONFIG, """
            console.log(JSON.stringify([NSS.eventDateRange("2026-12-01", "2026-12-03"), NSS.eventDateRange("2026-12-01", "2026-12-01"),
                NSS.eventDateRange("", ""), NSS.eventStatusLabel("PUBLISHED"), NSS.eventRegistrationLabel("PENDING_PAYMENT"),
                NSS.eventStatusBadgeClass("NOPE")]));
        """)
        assert out == ["1 Dec 2026 – 3 Dec 2026", "1 Dec 2026", "", "Published", "Waiting for payment", "badge-muted"]


class TestTheEventFormOwnerRules:
    """Owner 17-12-2026 (SOL-MOD21-006 §21): a new programme type from the dropdown, the event name from the type, the organizer
    fixed to the creator's own organization, and the venue chosen among the standing venues, own premises, another Sakha or another
    place; the festival-date, new-venue and new-type forms are popups in the middle of the screen."""

    def _form(self) -> str:
        return _between(_admin_events(), "<!-- Create / edit form -->", "<!-- Events list -->")

    def test_the_dropdown_offers_a_new_type_and_the_popup_posts_the_name_only(self):
        form = self._form()
        assert '<option :value="evtAddTypeValue">+ Add a new type…</option>' in form
        assert '<template x-if="evtTypeAdd.show">' in form and 'x-model="evtTypeAdd.name"' in form
        assert "`${API}/programme-types/quick`, { programme_type_name: a.name.trim() }" in EVT_ADMIN

    def test_the_organizer_is_never_searched(self):
        form = self._form()
        assert "corrOnOrgQueryInput(evtForm.organizer)" not in form and "Search an organization" not in form
        assert 'x-for="o in evtOwnOrganizers"' in form                 # a pick only among the caller's own organizations
        assert 'x-text="evtForm.organizer_name || \'None\'"' in form

    def test_the_venue_choices(self):
        form = self._form()
        assert 'x-for="v in evtFixedVenues"' in form and '<template x-if="evtOwnPremises">' in form
        assert '<option value="sakha">Another Sakha…</option>' in form and '<option value="other">Another place…</option>' in form
        assert "`${API}/venue-sakhas?q=" in EVT_ADMIN and 'x-text="evtVenueAddress"' in form
        assert "!evtForm.organizer_pk || evtVenueMissing" in form

    def test_the_three_small_forms_are_centred_popups(self):
        events, venues = _admin_events(), _admin_venues()
        for block, flag in ((events, "evtFestival.show"), (events, "evtTypeAdd.show"), (venues, "evtVenueForm.show")):
            part = block[block.index(f'<template x-if="{flag}">'):][:400]
            assert '<div class="modal-overlay"' in part and "modal-card" in part, flag
        assert "evtTypeAdd.show" in _between(EVT_ADMIN, "evtLiveBusy() {", "},")

    def test_the_reference_carries_what_the_form_reads(self):
        from api.schemas.events import EventReference, FixedVenue, OwnOrganizer
        assert {"own_organizers", "fixed_venues"} <= set(EventReference.model_fields)
        assert {"organization_pk", "organization_name", "type_code", "address", "has_premises"} <= set(OwnOrganizer.model_fields)
        assert {"event_location_pk", "location_name", "address", "organization_pk"} <= set(FixedVenue.model_fields)

    @pytest.mark.skipif(NODE is None, reason="node not available")
    def test_the_name_follows_the_type_until_it_is_typed_and_the_venue_body(self):
        script = f"""
        const window = {{}}; const NSS = {{ SAKHA_LIKE_ORG_TYPES: ["SAKHA_SANGHA", "SAKHA_ASANA"], codeLabel: (c) => c }};
        {EVT_ADMIN}
        const t = window.NSSEventsAdmin.install({{ currentUser: {{ permissions: ["EVENT_MANAGE"] }} }});
        t.evtRef = {{ programme_types: [
            {{ programme_type_pk: "p1", programme_type_name: "Gita Path", status: "ACTIVE", allowed_organizer_type_codes: ["SAKHA_SANGHA"] }},
            {{ programme_type_pk: "p2", programme_type_name: "UPBS", status: "ACTIVE", allowed_organizer_type_codes: ["KENDRA", "SAKHA_SANGHA"] }}],
          festival_dates: [], own_organizers: [{{ organization_pk: "s1", organization_name: "Ekamra", type_code: "SAKHA_SANGHA", has_premises: true, address: "Unit 4" }}],
          fixed_venues: [{{ event_location_pk: "v-k", location_name: "Satsikhya Mandira, Bhubaneswar", organization_pk: "k", address: "A/4" }}],
          default_organizer: {{ organization_pk: "s1", organization_name: "Ekamra" }} }};
        t.evtLoadSubScopes = () => null; t.evtEnsureVenues = () => null;
        t.evtOpenCreate();
        const out = {{ organizer: t.evtForm.organizer_name }};
        t.evtForm.programme_type_pk = "p1"; t.evtFormTypeChanged(); out.first = t.evtForm.event_name;
        t.evtForm.programme_type_pk = "p2"; t.evtFormTypeChanged(); out.second = t.evtForm.event_name;
        t.evtForm.event_name = "UPBS at Ekamra"; t.evtForm.programme_type_pk = "p1"; t.evtFormTypeChanged(); out.typed = t.evtForm.event_name;
        t.evtForm.programme_type_pk = "__add__"; t.evtFormTypeChanged(); out.addKeepsType = t.evtForm.programme_type_pk; out.popup = t.evtTypeAdd.show;
        out.ownOffered = !!t.evtOwnPremises;
        t.evtForm.venue_choice = "own"; out.own = t.evtVenueBody(); out.ownAddress = t.evtVenueAddress;
        t.evtForm.venue_choice = "v-k"; out.fixed = t.evtVenueBody(); out.fixedAddress = t.evtVenueAddress;
        t.evtForm.venue_choice = "sakha"; out.sakhaMissing = t.evtVenueMissing;
        t.evtSakhaVenuePick({{ organization_pk: "s2", organization_name: "Puri Sakha", address: "Puri" }}); out.sakha = t.evtVenueBody(); out.sakhaMissingAfter = t.evtVenueMissing;
        console.log(JSON.stringify(out));
        """
        done = subprocess.run([NODE, "-e", script], capture_output=True, text=True, timeout=30)
        assert done.returncode == 0, done.stderr
        out = json.loads(done.stdout.strip().splitlines()[-1])
        assert out["organizer"] == "Ekamra"
        assert out["first"] == "Gita Path" and out["second"] == "UPBS" and out["typed"] == "UPBS at Ekamra"
        assert out["addKeepsType"] == "p1" and out["popup"] is True
        assert out["ownOffered"] is True and out["own"] == {"event_location_pk": None, "venue_organization_pk": "s1"} and out["ownAddress"] == "Unit 4"
        assert out["fixed"] == {"event_location_pk": "v-k"} and out["fixedAddress"] == "A/4"
        assert out["sakhaMissing"] is True and out["sakha"] == {"event_location_pk": None, "venue_organization_pk": "s2"} and out["sakhaMissingAfter"] is False



class TestTheMoneySectionOfANewEvent:
    """Owner 17-12-2026 (SOL-MOD21-006 §22): the year sub-scope picked or made, and the fixed Pranami, in the same save."""

    def _form(self) -> str:
        return _between(_admin_events(), "<!-- Create / edit form -->", "<!-- Events list -->")

    def test_one_call_brings_the_options(self):
        assert "`${API}/money-options?organization_pk=" in EVT_ADMIN and "this.evtSubScopes = o.sub_scopes" in EVT_ADMIN
        from api.schemas.events import MoneyOptions
        assert {"finance_admin", "can_set_pranami", "year_code", "year_problem", "sub_scopes", "global_scopes", "accounts"} <= set(MoneyOptions.model_fields)

    def test_the_form_offers_to_make_the_sub_scope_and_set_the_pranami(self):
        form = self._form()
        assert '<h3 class="evt-form-card-title"><span class="evt-step">4</span> Money</h3>' in form
        assert '<template x-if="evtCanMakeSubScope">' in form and "'Make ' + evtNewSubScopeName + ' now'" in form
        assert 'x-model="evtForm.global_scope_pk"' in form and 'x-for="g in evtMoneyOptions.global_scopes"' in form
        assert 'x-model="evtForm.pranami_amount"' in form and 'x-for="a in evtMoneyOptions.accounts"' in form
        assert "No year sub-scope yet" in form and "Overview → Pranami collection" in form    # the hints for everyone else

    def test_the_body_sends_one_way_and_the_pranami_only_with_a_finance_role(self):
        body = _between(EVT_ADMIN, "async evtSubmitForm() {", "// ── Lifecycle")
        assert "f.financial_scope_pk === NEW_SCOPE" in body and "body.create_sub_scope = true" in body
        assert "this.evtCanSetPranami && amountOrNull(f.pranami_amount)" in body and "body.pranami_account_pk" in body



class TestTheFourCardEventForm:
    """Owner 17-12-2026 (approved redesign): What, When & where, Who, Money - with the save bar at the bottom and a checklist."""

    def _form(self) -> str:
        return _between(_admin_events(), "<!-- Create / edit form -->", "<!-- Events list -->")

    def test_the_four_cards_in_order(self):
        form = self._form()
        titles = re.findall(r'<span class="evt-step">(\d)</span> ([^<]+)</h3>', form)
        assert titles == [("1", "What"), ("2", "When &amp; where"), ("3", "Who"), ("4", "Money")]
        cards = form.split('class="evt-form-card"')[1:]
        assert 'evtForm.programme_type_pk' in cards[0] and 'evtForm.description' in cards[0]
        assert 'evtForm.venue_choice' in cards[1] and 'evtForm.start_date' in cards[1] and 'evtFestivalPicked' in cards[1]
        assert 'evtForm.organizer_pk' in cards[2] and 'evtForm.registration_open' in cards[2]
        assert 'evtForm.planned_income' in cards[3] and 'evtForm.financial_scope_pk' in cards[3] and 'evtSetPranami(true)' in cards[3]

    def test_the_save_bar_stays_at_the_bottom_with_the_checklist(self):
        form = self._form()
        assert '<div class="evt-form-footer">' in form and 'x-for="c in evtChecklist"' in form
        css = _between(ADMIN_HTML, ".evt-form-footer {", "}")
        assert "position: sticky" in css and "bottom: 0" in css
        assert "@media (max-width: 640px)" in _between(ADMIN_HTML, ".evt-form-body {", ".evt-form-actions .btn-action")

    @pytest.mark.skipif(NODE is None, reason="node not available")
    def test_a_fixed_pranami_opens_registration_and_the_checklist(self):
        script = f"""
        const window = {{}}; const NSS = {{ SAKHA_LIKE_ORG_TYPES: ["SAKHA_SANGHA"], codeLabel: (c) => c }};
        {EVT_ADMIN}
        const t = window.NSSEventsAdmin.install({{ currentUser: {{ permissions: ["EVENT_MANAGE"] }} }});
        t.evtRef = {{ programme_types: [], festival_dates: [], own_organizers: [], fixed_venues: [] }};
        t.evtLoadSubScopes = () => null; t.evtEnsureVenues = () => null;
        t.evtOpenCreate();
        const out = {{}};
        out.start = t.evtChecklist.map(c => [c.label, c.ok]);
        t.evtSetPranami(true); out.fixed = [t.evtForm.registration_open, t.evtForm.registration_needs_payment];
        out.pranamiItem = t.evtChecklist.find(c => c.label === "Pranami").note;
        t.evtForm.registration_open = false; t.evtRegistrationToggled(); out.closed = t.evtForm.registration_needs_payment;
        t.evtSetPranami(false); out.none = t.evtForm.registration_needs_payment;
        t.evtForm.financial_scope_pk = "__new__"; out.money = t.evtChecklist.find(c => c.label === "Money").note;
        console.log(JSON.stringify(out));
        """
        done = subprocess.run([NODE, "-e", script], capture_output=True, text=True, timeout=30)
        assert done.returncode == 0, done.stderr
        out = json.loads(done.stdout.strip().splitlines()[-1])
        assert out["start"] == [["Type and name", False], ["Dates", False], ["Venue", False], ["Money", False]]
        assert out["fixed"] == [True, True] and out["pranamiItem"] == "set on the event's page later"
        assert out["closed"] is False and out["none"] is False and out["money"] == "to be made now"



class TestTheMemberEventsTab:
    """Owner 18-12-2026 (approved redesign): a tab bar with counts, event cards, notices coloured by kind and grouped by when."""

    NOTICE_KINDS = ("PUBLISHED", "RESCHEDULED", "CANCELLED", "REGISTRATION_CONFIRMED", "REGISTRATION_CANCELLED", "ATTENDANCE_QUESTION")

    def test_one_tab_bar_with_counts(self):
        member = _member()
        assert 'x-for="t in evmTabs"' in member and 'class="evm-tab-count"' in member
        assert "overflow-x: auto" in _between(DASH_HTML, ".evm-tabbar {", "}")             # it scrolls sideways on a phone

    def test_cards_replace_the_tables(self):
        member = _member()
        for marker in ("<!-- Upcoming / past events -->", "<!-- My registrations -->", "<!-- Events I mark"):
            block = member[member.index(marker):][:4000]
            assert 'class="evm-cards"' in block and "<table" not in block.split("<!--", 2)[1], marker

    def test_every_notice_kind_has_its_colour_and_a_label(self):
        labels = _between(CONFIG, "EVENT_NOTICE_LABELS:", "}")
        for kind in self.NOTICE_KINDS:
            assert re.search(rf"\b{kind}:", labels), kind
            assert ".evm-kind-" + kind.lower().replace("_", "-") + " {" in DASH_HTML, kind
            assert ".evm-tone-" + kind.lower().replace("_", "-") + " {" in DASH_HTML, kind          # the card's tint (owner 18-12-2026)
        assert ":class=\"[evmNoticeTone(n.kind), { 'is-unseen': n.fresh }]\"" in _member()

    def test_the_question_is_answered_from_its_notice(self):
        member = _member()
        assert "evmAnswerFrom(n, 'YES')" in member and "evmAnswerFrom(n, 'MAYBE')" in member and "evmAnswerFrom(n, 'NO')" in member
        assert "`${API}/published/${n.event_pk}/answer`" in EVT_MEMBER and "[` Reason: ${n.reason}`, false]" in EVT_MEMBER

    @pytest.mark.skipif(NODE is None, reason="node not available")
    def test_when_and_groups_under_node(self):
        script = f"""
        const window = {{}}; const NSS = {{ formatDate: (d) => "F:" + d }};
        {EVT_MEMBER}
        const t = window.NSSEventsMember.install({{}});
        const now = new Date(2026, 11, 18, 12, 0, 0).getTime();
        const ago = (ms) => new Date(now - ms).toISOString();
        const out = {{ ago: [t.evmAgo(ago(20000), now), t.evmAgo(ago(5 * 60000), now), t.evmAgo(ago(2 * 3600000), now),
                             t.evmAgo(ago(30 * 3600000), now), t.evmAgo(ago(3 * 86400000), now), t.evmAgo("2026-11-01T10:00:00Z", now)] }};
        t.evm.notices = [{{ event_pk: "a", kind: "RESCHEDULED", at: ago(3600000) }}, {{ event_pk: "b", kind: "CANCELLED", at: ago(3 * 86400000) }},
                         {{ event_pk: "c", kind: "REGISTRATION_CONFIRMED", at: ago(30 * 86400000) }}];
        out.groups = t.evmNoticeGroups(now).map((g) => [g.label, g.items.length]);
        out.day = [t.evmDay("2026-12-08"), t.evmMonth("2026-12-08")];
        out.kind = t.evmKindClass("REGISTRATION_CONFIRMED");
        t.evm.unseen = 2; t.evm.mineLoaded = true; t.evm.mine = [{{ status: "CONFIRMED" }}, {{ status: "CANCELLED" }}];
        out.tabs = t.evmTabs.map((x) => [x.view, x.count]);
        console.log(JSON.stringify(out));
        """
        done = subprocess.run([NODE, "-e", script], capture_output=True, text=True, timeout=30)
        assert done.returncode == 0, done.stderr
        out = json.loads(done.stdout.strip().splitlines()[-1])
        assert out["ago"] == ["Just now", "5 min ago", "2 h ago", "Yesterday", "3 days ago", "F:2026-11-01"]
        assert out["groups"] == [["Today", 1], ["This week", 1], ["Earlier", 1]]
        assert out["day"] == ["8", "Dec"] and out["kind"] == "evm-kind evm-kind-registration-confirmed"
        assert out["tabs"] == [["upcoming", None], ["past", None], ["mine", 1], ["notices", 2], ["marking", None]]


    @pytest.mark.skipif(NODE is None, reason="node not available")
    def test_a_refresh_comes_back_to_the_same_place(self):
        """Owner bug report 18-12-2026: whatever Events view was refreshed, it opened on Upcoming."""
        script = f"""
        const store = {{}};
        const sessionStorage = {{ getItem: (k) => (k in store ? store[k] : null), setItem: (k, v) => {{ store[k] = String(v); }} }};
        const window = {{}}; const NSS = {{}};
        {EVT_MEMBER}
        const out = {{ fresh: window.NSSEventsMember.install({{}}).evm.view }};
        store.nss_dashboard_events_place = JSON.stringify({{ view: "notices", back: "upcoming", pk: null }});
        out.notices = window.NSSEventsMember.install({{}}).evm.view;
        store.nss_dashboard_events_place = JSON.stringify({{ view: "detail", back: "past", pk: "e1" }});
        const t = window.NSSEventsMember.install({{}});
        out.detail = [t.evm.view, t.evm.back, t.evm.placePk];
        store.nss_dashboard_events_place = JSON.stringify({{ view: "detail", back: "past", pk: null }});
        out.noPk = window.NSSEventsMember.install({{}}).evm.view;
        store.nss_dashboard_events_place = "not json";
        out.broken = window.NSSEventsMember.install({{}}).evm.view;
        const u = window.NSSEventsMember.install({{ evrClose() {{}} }});
        u._loadEvents = () => null; u.evmShow("marking");
        out.saved = JSON.parse(store.nss_dashboard_events_place).view;
        console.log(JSON.stringify(out));
        """
        done = subprocess.run([NODE, "-e", script], capture_output=True, text=True, timeout=30)
        assert done.returncode == 0, done.stderr
        out = json.loads(done.stdout.strip().splitlines()[-1])
        assert out == {"fresh": "upcoming", "notices": "notices", "detail": ["detail", "past", "e1"], "noPk": "upcoming",
                       "broken": "upcoming", "saved": "marking"}


    @pytest.mark.skipif(NODE is None, reason="node not available")
    def test_each_notification_is_one_sentence(self):
        """Owner 18-12-2026: "the content should be strictly like a notification" - one short sentence each, names in bold."""
        script = f"""
        const window = {{}};
        {CONFIG}
        NSS.eventDateRange = (a, b) => a + "~" + b;
        {EVT_MEMBER}
        const t = window.NSSEventsMember.install({{}});
        const base = {{ event_pk: "k", event_name: "Kishor Puja", organizer_name: "Ekamra Saraswata Sangha", start_date: "2026-12-19", end_date: "2026-12-28" }};
        const say = (kind, extra) => t.evmNotificationParts({{ ...base, kind, ...(extra || {{}}) }}).map((p) => (p[1] ? "*" + p[0] + "*" : p[0])).join("");
        console.log(JSON.stringify([say("PUBLISHED"), say("ATTENDANCE_QUESTION"), say("RESCHEDULED", {{ reason: "khih" }}),
            say("CANCELLED", {{ reason: "xaxx" }}), say("REGISTRATION_CONFIRMED"), say("REGISTRATION_CANCELLED")]));
        """
        done = subprocess.run([NODE, "-e", script], capture_output=True, text=True, timeout=30)
        assert done.returncode == 0, done.stderr
        assert json.loads(done.stdout.strip().splitlines()[-1]) == [
            "*Ekamra Saraswata Sangha* announced *Kishor Puja*, 2026-12-19~2026-12-28.",
            "*Will you attend Kishor Puja?* Please answer by Sat 19 Dec.",
            "*Kishor Puja* moved to 2026-12-19~2026-12-28. Reason: khih",
            "*Kishor Puja* has been cancelled. Reason: xaxx",
            "Your registration for *Kishor Puja* is confirmed.",
            "Your registration for *Kishor Puja* was cancelled.",
        ]
        member = _member()
        assert 'x-for="(p, i) in evmNotificationParts(n)"' in member and "'evm-notice-name': p[1]" in member and "x-html" not in member

    @pytest.mark.skipif(NODE is None, reason="node not available")
    def test_new_events_stay_on_upcoming_and_the_cards_carry_the_chips(self):
        """Option A: a "new event" shows only while unread (Upcoming lists the event); its card says New / Please answer instead."""
        script = f"""
        const window = {{}}; const NSS = {{}};
        {EVT_MEMBER}
        const t = window.NSSEventsMember.install({{}});
        t.evm.notices = [
          {{ event_pk: "a", kind: "PUBLISHED", at: "2026-12-18T04:00:00Z", unseen: true, fresh: true }},
          {{ event_pk: "b", kind: "PUBLISHED", at: "2026-12-18T04:00:00Z", unseen: false, fresh: false }},
          {{ event_pk: "b", kind: "RESCHEDULED", at: "2026-12-18T04:10:00Z", unseen: false, fresh: false }},
          {{ event_pk: "c", kind: "ATTENDANCE_QUESTION", at: "2026-12-18T04:00:00Z", unseen: false, fresh: false }} ];
        const shown = t.evmNoticeGroups(new Date("2026-12-18T12:00:00Z").getTime()).flatMap((g) => g.items.map((n) => n.event_pk + ":" + n.kind));
        console.log(JSON.stringify({{ shown, isNew: ["a", "b"].map((pk) => t.evmIsNew({{ event_pk: pk }})),
            asks: ["a", "c"].map((pk) => t.evmAsks({{ event_pk: pk }})), any: t.evmHasNotifications }}));
        """
        done = subprocess.run([NODE, "-e", script], capture_output=True, text=True, timeout=30)
        assert done.returncode == 0, done.stderr
        out = json.loads(done.stdout.strip().splitlines()[-1])
        assert sorted(out["shown"]) == ["a:PUBLISHED", "b:RESCHEDULED", "c:ATTENDANCE_QUESTION"]   # b's old "new event" is gone
        assert out["isNew"] == [True, False] and out["asks"] == [False, True] and out["any"] is True
        upcoming = _between(_member(), "<!-- Upcoming / past events -->", "<!-- One event -->")
        assert 'x-show="evmIsNew(e)">New</span>' in upcoming and 'x-show="evmAsks(e)">Please answer</span>' in upcoming



class TestTheMemberEventPage:
    """Owner 18-12-2026 (approved redesign): header, fact tiles, About + Programme beside a "Your response" card."""

    def _page(self) -> str:
        return _between(_member(), "<!-- One event -->", "<!-- My registrations -->")

    def test_the_layout(self):
        page = self._page()
        assert '<div class="evm-facts">' in page and page.count('class="evm-fact"') == 5
        for label in ("When", "Where", "Organized by", "Festival", "Pranami"):
            assert f'<div class="evm-fact-label">{label}</div>' in page, label
        assert page.index('<aside class="evm-detail-side">') < page.index('<div class="evm-detail-main">')     # the response first on a phone
        assert "position: sticky" in _between(DASH_HTML, ".evm-detail-side {", "}")
        assert "@media (max-width: 900px)" in _between(DASH_HTML, ".evm-detail-body {", ".evm-detail-main { grid-row: 2; }")

    def test_the_response_card_keeps_every_server_rule(self):
        page = self._page()
        for needle in ("evmAnswer(a)", "evm.detail.answer_problem", "evm.detail.registration_problem", 'x-show="evm.detail.can_mark"',
                       "evmRegister()", "evmCancelMine(evm.detail.my_registration)", "evmPay()", "evmOpenRegister(evm.detail.event_pk)"):
            assert needle in page, needle
        assert 'class="evm-seg"' in page and "'is-on': evm.detail.my_answer === a" in page

    def test_plain_days_are_chips(self):
        page = self._page()
        assert 'evm.detail.days.filter((x) => evmDayPlain(x))' in page and 'evm.detail.days.filter((x) => !evmDayPlain(x))' in page

    @pytest.mark.skipif(NODE is None, reason="node not available")
    def test_the_date_helpers_under_node(self):
        script = f"""
        const window = {{}};
        {CONFIG}
        {EVT_MEMBER}
        const t = window.NSSEventsMember.install({{}});
        t.evm.detail = {{ sessions: [{{ event_day_pk: "d2", start_time: "06:00:00", end_time: "08:30:00" }}] }};
        console.log(JSON.stringify([t.evmWeekdayDate("2026-12-19"), t.evmWeekdayDate("2026-12-28"),
            t.evmDayCount({{ start_date: "2026-12-19", end_date: "2026-12-28" }}), t.evmDayCount({{ start_date: "2026-12-19", end_date: "2026-12-19" }}),
            t.evmDayPlain({{ event_day_pk: "d1" }}), t.evmDayPlain({{ event_day_pk: "d2" }}), t.evmDayPlain({{ event_day_pk: "d3", notes: "x" }}),
            t.evmTime(t.evm.detail.sessions[0])]));
        """
        done = subprocess.run([NODE, "-e", script], capture_output=True, text=True, timeout=30)
        assert done.returncode == 0, done.stderr
        assert json.loads(done.stdout.strip().splitlines()[-1]) == ["Sat 19 Dec", "Mon 28 Dec", "10 days", "1 day", True, False, False, "06:00–08:30"]



class TestTheAdminEventPage:
    """Owner 18-12-2026 (approved redesign): actions in the header (Copy / Cancel under More), a tab bar, fact tiles, the expected figures
    with an answer bar, money tiles with progress, the Pranami collection inside Money, days as chips."""

    def _page(self) -> str:
        return _between(_admin_events(), "<!-- One event -->", "<!-- Registrations -->")

    def test_the_actions_sit_in_the_header_with_copy_and_cancel_under_more(self):
        page = self._page()
        head = _between(page, '<div class="evt-detail-head">', "<!-- Reschedule / Cancel / Correct / Copy")
        for needle in ("evtPublish()", "evtComplete()", "evtOpenEdit()", "evtOpenAction('reschedule')", "evtOpenAction('correct')"):
            assert needle in head, needle
        menu = _between(head, '<div class="evt-more-menu"', "</div>")
        assert "evtOpenAction('copy')" in menu and "evtOpenAction('cancel')" in menu
        assert '@click.outside="evtMoreOpen = false"' in head and "this.evtMoreOpen = false;" in _between(EVT_ADMIN, "evtOpenAction(kind) {", "},")

    def test_the_overview_blocks(self):
        page = self._page()
        assert '<div class="evt-tabbar" role="tablist">' in page and 'x-text="evtSelected.registered_count"' in page
        for label in ("When", "Where", "Organizer", "Registration"):
            assert f'<div class="evt-fact-label">{label}</div>' in page, label
        assert 'x-for="p in evtAnswerParts"' in page and "evtPct(evtMoney.money_in, evtMoney.planned_income)" in page
        money = _between(page, "<!-- The event's money", "<!-- Days and sessions")
        assert "Pranami collection" in money and "evtCanSetUpCollection" in money       # the collection now lives inside Money
        assert "evtSelected.days.filter((x) => evtDayPlain(x))" in page and "evtEditDay(d)" in page

    @pytest.mark.skipif(NODE is None, reason="node not available")
    def test_the_answer_bar_and_the_progress_under_node(self):
        script = f"""
        const window = {{}};
        {CONFIG}
        {EVT_ADMIN}
        const t = window.NSSEventsAdmin.install({{ currentUser: {{ permissions: [] }} }});
        Object.defineProperty(t, "evtNumbers", {{ get: () => ({{ asked: 4, yes: 2, maybe: 1, no: 0, no_reply: 1 }}) }});
        console.log(JSON.stringify({{ parts: t.evtAnswerParts.map((p) => [p.key, p.count, p.pct]),
            pct: [t.evtPct("250", "1000"), t.evtPct("2000", "1000"), t.evtPct("10", null), t.evtPct("0", "0")],
            when: [t.evtWeekdayDate("2026-12-19"), t.evtDayCount({{ start_date: "2026-12-19", end_date: "2026-12-28" }})] }}));
        """
        done = subprocess.run([NODE, "-e", script], capture_output=True, text=True, timeout=30)
        assert done.returncode == 0, done.stderr
        out = json.loads(done.stdout.strip().splitlines()[-1])
        assert out["parts"] == [["yes", 2, 50], ["maybe", 1, 25], ["no", 0, 0], ["noreply", 1, 25]]
        assert out["pct"] == [25, 100, 0, 0] and out["when"] == ["Sat 19 Dec", "10 days"]

    def test_the_registered_tile_beside_expected_and_present(self):
        """Owner 18-12-2026: a Registered tile in the same row as Expected and Present, own Sakha and other Sakhas in colours."""
        page = self._page()
        kpis = _between(page, '<div class="evt-kpis">', "<!-- How the asked members answered -->")
        assert kpis.index('<div class="evt-kpi-label">Registered</div>') < kpis.index('<div class="evt-kpi-label">Expected</div>') < kpis.index('<div class="evt-kpi-label">Present</div>')
        assert 'x-text="evtNumbers.registered"' in kpis and "evtPct(evtNumbers.registered_home, evtNumbers.registered)" in kpis
        assert "evt-legend-dot is-home" in kpis and "evt-legend-dot is-away" in kpis and "evtHomeAway" not in EVT_ADMIN + ADMIN_HTML
        from api.schemas.events import EventNumbers
        assert {"registered_home", "registered"} <= set(EventNumbers.model_fields)
