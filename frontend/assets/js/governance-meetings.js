/**
 * Governance meetings - the screens (SOL-GOV-006, FROZEN 14-12-2026). A meeting is a Governance record, never an event
 * (SOL-MOD21-006 §19). ONE mixin for BOTH pages (§11):
 *
 *   - admin.js      `adminApp()`     - Governance > Meetings (tab `govMeetings`): every meeting the caller may see; an
 *                                      administrator outside the body sees only the date, status and attendance count (M-8a);
 *   - dashboard.js  `dashboardApp()` - the Governance tab (meetings of the member's bodies, decisions assigned to me, notices)
 *                                      and, for Advisory Board members, the Advisory Board tab (their Board's meetings, M-12).
 *
 * Both pages show the SAME markup (the block between `MEETINGS:begin` and `MEETINGS:end`, identical in admin.html and
 * dashboard.html - tests/ui/test_ui_governance_meetings.py fails when the copies differ).
 *
 * Who may do what is the server's (api/services/meeting_service.py): the convening body's seated Secretary schedules, holds,
 * records attendance, minutes and decisions (M-1, no permission or administrator stands in); the person a decision is
 * assigned to marks it done (M-11). The page only shows the buttons the reply allows (`is_secretary`, `can_hold`,
 * `can_mark_done`, `full_view`). Numbers (GM<n>, GMD<n>) are made by the server.
 *
 * Also here: the "meeting link" a Finance budget / audit step names (M-17 / M-18) - pick a HELD meeting of the right body and
 * its decision, or (the Secretary only) record the meeting now. finance-budget.js and finance-audit.js use gmLink*().
 *
 * Attendance uses the ONE live register (event-register.js, kind "meeting"); the host hook is `_gmRegisterShown()`.
 */
(function () {
    "use strict";

    const API = "/api/v1/governance/meetings";
    const today = () => new Date().toISOString().slice(0, 10);
    const ADVISORY_BOARD = "ADVISORY_BOARD";
    const LINK_CACHE_MS = 30000;

    // Which meeting a Finance step happens in: purpose -> [meeting kind, body type of the NSS-wide convening body or null].
    // The same table as meeting_service.STEP_MEETINGS (parity-tested).
    const STEP_MEETINGS = {
        KENDRA_GOVERNING_BODY: ["BODY", "KENDRA_GOVERNING_BODY"],
        COMBINED: ["COMBINED", null],
        GENERAL_BODY: ["GENERAL_BODY", null],
        MAHILA_GOVERNING_BODY: ["BODY", "MAHILA_PARICHALANA_MANDALI"],
        MAHILA_GENERAL_BODY: ["MAHILA_GENERAL_BODY", null],
    };
    const STEP_LABELS = {
        KENDRA_GOVERNING_BODY: "a meeting of the Kendra Governing Body",
        COMBINED: "the combined meeting of the Governing Body and the Advisory Board",
        GENERAL_BODY: "a meeting of the General Body of the Kendra Sangha",
        MAHILA_GOVERNING_BODY: "a meeting of the Mahila Sangha's Governing Body",
        MAHILA_GENERAL_BODY: "a meeting of the Mahila Sangha's General Body",
    };
    // From the meeting's side (M-18): the Finance steps a decision of this meeting can carry, and what each needs.
    // step = DecisionCreate.finance_step.step; target = the budget / audit list; status = what it must be at; basis = the audit's.
    const DECISION_STEPS = [
        { purpose: "KENDRA_GOVERNING_BODY", step: "BUDGET_PASS", target: "budget", status: "VIEWS_RECEIVED", label: "This decision passes the Kendra's annual budget" },
        { purpose: "KENDRA_GOVERNING_BODY", step: "AUDIT_GOVERNING_BODY", target: "audit", basis: "KENDRA", status: "REPORT_RECEIVED", label: "The Audit Report is placed before the Governing Body" },
        { purpose: "COMBINED", step: "AUDIT_APPROVAL", target: "audit", basis: "KENDRA", status: "PLACED_BEFORE_GB", label: "This combined meeting approves the Audit Report" },
        { purpose: "GENERAL_BODY", step: "AUDIT_GENERAL_BODY", target: "audit", basis: "KENDRA", status: "APPROVED", label: "The approved Audit Report is placed before the General Body" },
        { purpose: "MAHILA_GOVERNING_BODY", step: "AUDIT_APPROVAL", target: "audit", basis: "MAHILA", status: "REPORT_RECEIVED", label: "The Governing Body approves the Mahila Sangha's Audit Report" },
        { purpose: "MAHILA_GENERAL_BODY", step: "AUDIT_GENERAL_BODY", target: "audit", basis: "MAHILA", status: "APPROVED", label: "The approved Audit Report is placed before the General Body" },
    ];

    // ── Pure helpers (DB-free tests run them under node) ──
    function conveningBody(m) {
        const bodies = (m && m.bodies) || [];
        return bodies.find((b) => b.is_convening) || bodies[0] || null;
    }
    function hasAdvisoryBoard(m) { return ((m && m.bodies) || []).some((b) => b.body_type_code === ADVISORY_BOARD); }
    /** Is meeting *m* the kind of meeting the Finance step *purpose* needs? (The server decides; this only narrows the list.) */
    function fitsPurpose(m, purpose) {
        const need = STEP_MEETINGS[purpose];
        if (!need || !m || m.meeting_kind !== need[0]) return false;
        if (need[1] === null) return true;
        const b = conveningBody(m);
        return !!b && b.body_type_code === need[1] && !b.organization_pk;
    }
    /** The purposes meeting *m* serves (usually one). */
    function purposesOf(m) { return Object.keys(STEP_MEETINGS).filter((p) => fitsPurpose(m, p)); }
    /** The Finance steps a decision of meeting *m* can carry. */
    function decisionStepsFor(m) {
        const ps = purposesOf(m);
        return DECISION_STEPS.filter((s) => ps.includes(s.purpose));
    }
    /** The MeetingLink a Finance step sends, or {error}. Pure. */
    function linkPayload(link) {
        if (!link) return { error: "Name the meeting." };
        const label = STEP_LABELS[link.purpose] || "the meeting";
        if (link.mode === "record") {
            const r = link.record || {};
            if (!r.meeting_date) return { error: `Enter the date of ${label}.` };
            if (r.meeting_date > today()) return { error: "The meeting date cannot be in the future." };
            if (!String(r.decision_text || "").trim()) return { error: "Enter the decision the meeting took." };
            return { meeting: { record_meeting: {
                meeting_date: r.meeting_date, decision_text: r.decision_text.trim(), attendee_sangha_sevi_pks: [],
                minutes_text: String(r.minutes_text || "").trim() || null, place_text: String(r.place_text || "").trim() || null,
            } } };
        }
        if (!link.meetingPk) return { error: `Choose ${label} (a held one).` };
        if (!link.decisionPk) return { error: "Choose the decision of that meeting this step rests on." };
        return { meeting: { governance_meeting_pk: link.meetingPk, governance_meeting_decision_pk: link.decisionPk } };
    }
    const newLink = (purpose) => ({
        purpose: purpose || "", mode: "pick", loading: false, meetings: [], meetingPk: "", decisions: [], decisionPk: "",
        restricted: false, decisionsLoading: false, error: "",
        record: { meeting_date: "", decision_text: "", minutes_text: "", place_text: "" },
    });

    const picker = () => ({ query: "", results: [], selected: null, searching: false, _timer: null });
    const newForm = () => ({ show: false, choice: "", meeting_date: "", start_time: "", end_time: "", event_location_pk: "", place_text: "",
        agenda: "", upbs: picker(), saving: false, error: "" });
    const newAction = () => ({ kind: "", meeting_date: "", start_time: "", end_time: "", event_location_pk: "", place_text: "", agenda: "",
        upbs: picker(), reason: "", saving: false, error: "" });
    const newMinutes = () => ({ editing: false, minutes_text: "", minutes_recorded_on: "", reason: "", saving: false, error: "" });
    const newDecision = () => ({ show: false, pk: null, decision_text: "", originalText: "", assignee: picker(), target_date: "", reason: "",
        step: "", targetPk: "", targets: [], targetsLoading: false, targetsNote: "", saving: false, error: "" });
    const newDone = () => ({ pk: null, done_on: "", done_note: "", saving: false, error: "" });
    const blankFilter = () => ({ body_master_pk: "", status: "", meeting_kind: "", date_from: "", date_to: "" });

    async function call(path, opts) {
        const res = await NSSAuth.apiFetch(path, opts);
        const data = res.status === 204 ? null : await res.json().catch(() => null);
        if (!res.ok) throw new Error(NSS.errorMessage(data, res.status));
        return data;
    }
    const send = (method, path, body) => call(path, { method, body: body === undefined ? undefined : JSON.stringify(body) });
    const time5 = (t) => (t ? String(t).slice(0, 5) : "");

    function governanceMeetingsMixin(host) {
        return {
            gmHost: host,                       // "admin" | "dashboard"
            gmRef: null, gmRefLoading: false,
            gmView: "list",                     // list | meeting | decisions | notices
            gmItems: [], gmTotal: 0, gmLoading: false, gmError: "", gmNote: "",
            gmFilter: blankFilter(), gmSort: { key: "meeting_date", dir: "desc" },
            gmSelected: null, gmSection: "overview", gmDetailLoading: false, gmDetailError: "",
            gmForm: newForm(), gmAction: newAction(), gmMinutesForm: newMinutes(), gmDecisionForm: newDecision(), gmDoneForm: newDone(),
            gmHistory: [], gmMyDecisions: [], gmNotices: [], gmUnseen: 0,
            gmVenues: [], gmVenuesTried: false,
            gmLinkCache: {},

            // ── What the caller is (from GET /reference) ──
            get gmOnDashboard() { return this.gmHost === "dashboard"; },
            get gmMyBodies() { return (this.gmRef && this.gmRef.my_bodies) || []; },
            get gmOnAdvisoryBoard() { return this.gmMyBodies.some((b) => b.body_type_code === ADVISORY_BOARD); },
            get gmSitsOnBody() { return !!(this.gmRef && this.gmRef.sits_on_body); },
            // Where the block is on screen: the admin tab, or the dashboard's Governance / Advisory Board tab.
            get gmPlace() {
                if (!this.gmOnDashboard) return "admin";
                return this.tab === "advisoryBoard" ? "advisory" : "governance";
            },
            get gmTabShown() {
                return this.gmOnDashboard ? (this.tab === "governance" || (this.tab === "advisoryBoard" && this.gmOnAdvisoryBoard))
                    : this.activeTab === "govMeetings";
            },
            // M-12: Advisory Board members see their Board's meetings (and the combined meeting) in the Advisory Board tab,
            // everything else in the Governance tab; the admin console lists everything the caller may see.
            gmBelongsHere(m) {
                if (this.gmPlace === "admin") return true;
                if (!m.full_view) return false;
                const ab = this.gmOnAdvisoryBoard && hasAdvisoryBoard(m);
                return this.gmPlace === "advisory" ? ab : !ab;
            },
            get gmRows() {
                const rows = this.gmItems.filter((m) => this.gmBelongsHere(m));
                const { key, dir } = this.gmSort;
                const val = (m) => (key === "attendance_count" ? m.attendance_count : String(m[key] || "").toLowerCase());
                return rows.sort((a, b) => (val(a) < val(b) ? -1 : val(a) > val(b) ? 1 : 0) * (dir === "asc" ? 1 : -1));
            },
            gmSortBy(key) { this.gmSort = { key, dir: this.gmSort.key === key && this.gmSort.dir === "desc" ? "asc" : "desc" }; },
            gmSortMark(key) { return this.gmSort.key === key ? (this.gmSort.dir === "asc" ? " ▲" : " ▼") : ""; },
            _gmMeetingOf(pk) { return this.gmItems.find((m) => m.governance_meeting_pk === pk) || null; },
            _gmHereByPk(pk) {
                const m = this._gmMeetingOf(pk);
                if (this.gmPlace === "admin") return true;
                const ab = !!m && this.gmOnAdvisoryBoard && hasAdvisoryBoard(m);
                return this.gmPlace === "advisory" ? ab : !ab;
            },
            get gmDecisionRows() { return this.gmMyDecisions.filter((d) => this._gmHereByPk(d.governance_meeting_pk)); },
            get gmNoticeRows() { return this.gmNotices.filter((n) => this._gmHereByPk(n.governance_meeting_pk)); },
            get gmShowBlock() {
                if (!this.gmRef) return false;
                if (this.gmPlace === "admin") return true;
                if (this.gmPlace === "advisory") return this.gmOnAdvisoryBoard;
                return this.gmMyBodies.length > 0 || this.gmRows.length > 0 || this.gmNoticeRows.length > 0;
            },
            get gmBodyOptions() {
                const seen = new Map();
                for (const m of this.gmItems) for (const b of m.bodies || []) if (!seen.has(b.body_master_pk)) seen.set(b.body_master_pk, b.body_name);
                return [...seen.entries()].map(([value, label]) => ({ value, label })).sort((a, b) => a.label.localeCompare(b.label));
            },
            // What the caller may call (the Secretary's choices, M-1).
            get gmScheduleChoices() {
                const r = this.gmRef;
                if (!r) return [];
                const out = this.gmMyBodies.filter((b) => b.is_secretary).map((b) => ({ value: `BODY:${b.body_master_pk}`, label: b.body_name }));
                if (r.can_convene_combined) out.push({ value: "COMBINED", label: NSS.meetingKindLabel("COMBINED") });
                if (r.can_convene_general_body) out.push({ value: "GENERAL_BODY", label: NSS.meetingKindLabel("GENERAL_BODY") });
                if (r.can_convene_mahila_general_body) out.push({ value: "MAHILA_GENERAL_BODY", label: NSS.meetingKindLabel("MAHILA_GENERAL_BODY") });
                return out;
            },
            get gmCanSchedule() { return this.gmScheduleChoices.length > 0; },
            get gmFormKind() { return (this.gmForm.choice || "").split(":")[0]; },

            gmStatusLabel: (s) => NSS.meetingStatusLabel(s),
            gmStatusBadge: (s) => NSS.meetingStatusBadgeClass(s),
            gmDecisionLabel: (s) => NSS.meetingDecisionLabel(s),
            gmDecisionBadge: (s) => NSS.meetingDecisionBadgeClass(s),
            gmDate: (d) => (d ? NSS.formatDate(d) : "—"),
            gmTime(m) { const a = time5(m && m.start_time), b = time5(m && m.end_time); return a ? (b ? `${a} – ${b}` : a) : ""; },
            gmBodiesText(m) { return ((m && m.bodies) || []).map((b) => b.body_name).join(" + "); },
            gmHistoryLabel: (a) => NSS.meetingHistoryLabel(a),
            gmNoticeLabel: (k) => NSS.meetingNoticeLabel(k),
            _gmNote(text) { this.gmNote = text; clearTimeout(this._gmNoteTimer); this._gmNoteTimer = setTimeout(() => { this.gmNote = ""; }, 6000); },

            // ── Loading ──
            async gmLoadRef(opts = {}) {
                if (this.gmRef && !opts.force) return this.gmRef;
                this.gmRefLoading = true;
                try { this.gmRef = await call(`${API}/reference`); } catch (e) { if (!opts.silent) this.gmError = e.message; } finally { this.gmRefLoading = false; }
                return this.gmRef;
            },
            // Tab entry (admin sidebar, a dashboard tab change, a refresh).
            async gmEnter() {
                await this.gmLoadRef();
                if (this.gmView === "meeting" && this.gmSelected) return this.gmOpen(this.gmSelected.governance_meeting_pk, { keepSection: true });
                if (this.gmView === "meeting") this.gmView = "list";
                return Promise.all([this.gmLoad(), this.gmOnDashboard ? this.gmLoadMine({ silent: true }) : null]);
            },
            async gmLoad(opts = {}) {
                if (!opts.silent) { this.gmLoading = true; this.gmError = ""; }
                try {
                    const p = new URLSearchParams();
                    for (const [k, v] of Object.entries(this.gmFilter)) if (v) p.set(k, v);
                    const d = await call(`${API}${p.toString() ? `?${p}` : ""}`);
                    this.gmItems = d.items; this.gmTotal = d.total;
                } catch (e) { if (!opts.silent) { this.gmError = e.message; this.gmItems = []; } } finally { this.gmLoading = false; }
            },
            gmApplyFilters() { return this.gmLoad(); },
            gmClearFilters() { this.gmFilter = blankFilter(); return this.gmLoad(); },
            // The dashboard's own lists: decisions assigned to me (members of a body only, M-12) and the notices count.
            async gmLoadMine(opts = {}) {
                try {
                    const [decisions, notices] = await Promise.all([
                        this.gmSitsOnBody ? call(`${API}/my-decisions`) : Promise.resolve([]),
                        call(`${API}/notices`),
                    ]);
                    this.gmMyDecisions = decisions; this.gmNotices = notices.items; this.gmUnseen = notices.unseen_count;
                } catch (e) { if (!opts.silent) this.gmError = e.message; }
            },
            gmUnseenHere() { return this.gmNoticeRows.filter((n) => n.unseen).length; },
            async gmShow(view) {
                if (view !== "meeting") {
                    if (this.evrKind === "meeting") this.evrClose();
                    this.gmSelected = null;
                }
                this.gmView = view; this.gmError = "";
                if (view === "list") return this.gmLoad();
                if (view === "decisions") return this.gmLoadMine();
                if (view === "notices") {
                    await this.gmLoadMine();
                    if (this.gmUnseen) { try { await send("POST", `${API}/notices/seen`); this.gmUnseen = 0; } catch (e) { /* the count simply stays */ } }
                }
                return null;
            },

            // ── Schedule (the Secretary) ──
            gmOpenSchedule() {
                const f = newForm();
                f.show = true;
                if (this.gmScheduleChoices.length === 1) f.choice = this.gmScheduleChoices[0].value;
                this.gmForm = f;
                this.gmEnsureVenues();
            },
            async gmSubmitSchedule() {
                const f = this.gmForm;
                if (!f.choice) { f.error = "Choose which meeting you are calling."; return; }
                if (!f.meeting_date) { f.error = "Enter the meeting date."; return; }
                const [kind, bodyPk] = f.choice.split(":");
                const body = { meeting_kind: kind, body_master_pk: bodyPk || null, meeting_date: f.meeting_date, start_time: f.start_time || null,
                    end_time: f.end_time || null, event_location_pk: f.event_location_pk || null, place_text: f.place_text.trim() || null,
                    agenda: f.agenda.trim() || null, event_pk: kind === "GENERAL_BODY" && f.upbs.selected ? f.upbs.selected.event_pk : null };
                f.saving = true; f.error = "";
                try {
                    const m = await send("POST", API, body);
                    this.gmForm = newForm();
                    this._gmNote(`Meeting ${m.meeting_id} is scheduled. The members have been notified.`);
                    await this.gmOpen(m.governance_meeting_pk);
                } catch (e) { f.error = e.message; } finally { f.saving = false; }
            },
            async gmEnsureVenues() {
                if (this.gmVenuesTried) return;
                this.gmVenuesTried = true;
                try { this.gmVenues = await call("/api/v1/events/venues"); } catch (e) { this.gmVenues = []; }   // no events access: the place is typed
            },
            // The year's Utkal Pradeshik Bhakta Sammilani (REF-003-E[b]): a published event, found by name.
            gmUpbsInput(p) {
                clearTimeout(p._timer); p.selected = null;
                const q = (p.query || "").trim();
                if (q.length < 2) { p.results = []; return; }
                p._timer = setTimeout(async () => {
                    p.searching = true;
                    try { p.results = (await call(`/api/v1/events/published?when=all&page_size=10&q=${encodeURIComponent(q)}`)).items; }
                    catch (e) { p.results = []; } finally { p.searching = false; }
                }, 300);
            },
            gmUpbsPick(p, e) { p.selected = e; p.query = `${e.event_name} (${e.event_id})`; p.results = []; },

            // ── One meeting ──
            async gmOpen(pk, opts = {}) {
                if (!opts.keepSection) { this.gmSection = "overview"; this.gmDetailLoading = true; }
                this.gmDetailError = ""; this.gmView = "meeting";
                try {
                    this.gmSelected = await call(`${API}/${pk}`);
                    if (!opts.keepSection) { this.gmAction = newAction(); this.gmMinutesForm = newMinutes(); this.gmDecisionForm = newDecision(); this.gmDoneForm = newDone(); }
                    await this.gmLoadSection(this.gmSection);
                } catch (e) { this.gmDetailError = e.message; } finally { this.gmDetailLoading = false; }
            },
            gmBack() { if (this.evrKind === "meeting") this.evrClose(); this.gmSelected = null; this.gmView = "list"; return this.gmLoad(); },
            get gmFull() { return !!(this.gmSelected && this.gmSelected.full_view); },
            get gmIsSecretary() { return !!(this.gmSelected && this.gmSelected.is_secretary); },
            get gmMoves() {
                const m = this.gmSelected;
                if (!m || !m.is_secretary) return {};
                const s = m.status;
                return { edit: s === "SCHEDULED", reschedule: s === "SCHEDULED", cancel: s === "SCHEDULED", held: s === "SCHEDULED",
                    minutes: s === "HELD", decisions: s === "HELD", register: s === "HELD" };
            },
            get gmSections() {
                if (!this.gmFull) return [];
                return [["overview", "Overview"], ["attendance", "Attendance"], ["minutes", "Minutes"], ["decisions", "Decisions"], ["history", "History"]]
                    .map(([key, label]) => ({ key, label }));
            },
            async gmShowSection(s) { this.gmSection = s; await this.gmLoadSection(s); },
            async gmLoadSection(s) {
                const m = this.gmSelected;
                if (!m) return;
                if (s !== "attendance" && this.evrKind === "meeting") this.evrClose();
                try {
                    if (s === "history" && m.full_view) this.gmHistory = await call(`${API}/${m.governance_meeting_pk}/history`);
                    else if (s === "attendance" && this.gmMoves.register
                        && (!this.evrEvent || this.evrKind !== "meeting" || this.evrPk !== m.governance_meeting_pk)) await this.evrOpen(m.governance_meeting_pk, "meeting");
                    else if (s === "minutes" && !this.gmMinutesForm.editing) this.gmMinutesForm = { ...newMinutes(), minutes_text: m.minutes_text || "", minutes_recorded_on: m.minutes_recorded_on || today() };
                } catch (e) { this.gmDetailError = e.message; }
            },
            // The meeting register is on screen (event-register.js host hook).
            _gmRegisterShown() { return this.gmTabShown && this.gmView === "meeting" && this.gmSection === "attendance"; },
            async _afterMeetingAttendanceSaved() {
                if (this.gmSelected) { try { this.gmSelected = await call(`${API}/${this.gmSelected.governance_meeting_pk}`); } catch (e) { /* the page stays */ } }
            },

            // Edit / reschedule / cancel / held (SCHEDULED only; the Secretary).
            gmOpenAction(kind) {
                const m = this.gmSelected, a = newAction();
                a.kind = kind;
                if (kind === "edit") {
                    Object.assign(a, { start_time: time5(m.start_time), end_time: time5(m.end_time), event_location_pk: m.event_location_pk || "",
                        place_text: m.place_text || "", agenda: m.agenda || "" });
                    if (m.event_pk) { a.upbs.selected = { event_pk: m.event_pk, event_id: m.event_id, event_name: m.event_name }; a.upbs.query = `${m.event_name || ""} (${m.event_id || ""})`; }
                    this.gmEnsureVenues();
                }
                if (kind === "reschedule") Object.assign(a, { meeting_date: m.meeting_date, start_time: time5(m.start_time), end_time: time5(m.end_time) });
                this.gmAction = a;
            },
            async gmSubmitAction() {
                const a = this.gmAction, pk = this.gmSelected.governance_meeting_pk;
                if ((a.kind === "reschedule" || a.kind === "cancel") && !a.reason.trim()) { a.error = "Give the reason (the members are told)."; return; }
                if (a.kind === "reschedule" && !a.meeting_date) { a.error = "Enter the new date."; return; }
                a.saving = true; a.error = "";
                try {
                    if (a.kind === "edit") {
                        this.gmSelected = await send("PATCH", `${API}/${pk}`, { start_time: a.start_time || null, end_time: a.end_time || null,
                            event_location_pk: a.event_location_pk || null, place_text: a.place_text.trim() || null, agenda: a.agenda.trim() || null,
                            event_pk: a.upbs.selected ? a.upbs.selected.event_pk : null });
                        this._gmNote("Meeting saved.");
                    } else if (a.kind === "reschedule") {
                        this.gmSelected = await send("POST", `${API}/${pk}/reschedule`, { meeting_date: a.meeting_date, start_time: a.start_time || null,
                            end_time: a.end_time || null, reason: a.reason.trim() });
                        this._gmNote("Meeting rescheduled. The members have been notified.");
                    } else if (a.kind === "cancel") {
                        this.gmSelected = await send("POST", `${API}/${pk}/cancel`, { reason: a.reason.trim() });
                        this._gmNote("Meeting cancelled. The members have been notified.");
                    }
                    this.gmAction = newAction();
                } catch (e) { a.error = e.message; } finally { a.saving = false; }
            },
            async gmMarkHeld() {
                const m = this.gmSelected;
                if (!(await NSSDialog.confirm(`Record ${m.meeting_id} as held on ${NSS.formatDate(m.meeting_date)}? This is final; attendance, minutes and decisions are recorded after it.`,
                    { title: "Meeting held", confirmText: "Record as held" }))) return;
                try {
                    this.gmSelected = await send("POST", `${API}/${m.governance_meeting_pk}/held`);
                    this._gmNote("Recorded as held. Now record who attended, the minutes and the decisions.");
                    await this.gmShowSection("attendance");
                } catch (e) { this.gmDetailError = e.message; }
            },

            // Minutes (a correction keeps the old text, M-9).
            get gmMinutesCorrection() { return !!(this.gmSelected && this.gmSelected.minutes_text); },
            gmEditMinutes() { const m = this.gmSelected; this.gmMinutesForm = { ...newMinutes(), editing: true, minutes_text: m.minutes_text || "", minutes_recorded_on: m.minutes_recorded_on || today() }; },
            async gmSaveMinutes() {
                const f = this.gmMinutesForm;
                if (!f.minutes_text.trim()) { f.error = "Write the minutes."; return; }
                if (this.gmMinutesCorrection && !f.reason.trim()) { f.error = "Say why the minutes are corrected (the earlier text is kept)."; return; }
                f.saving = true; f.error = "";
                try {
                    this.gmSelected = await send("PUT", `${API}/${this.gmSelected.governance_meeting_pk}/minutes`,
                        { minutes_text: f.minutes_text, minutes_recorded_on: f.minutes_recorded_on || null, reason: f.reason.trim() || null });
                    this.gmMinutesForm = newMinutes();
                    this._gmNote(this.gmMinutesCorrection ? "Minutes saved." : "Minutes recorded.");
                } catch (e) { f.error = e.message; } finally { f.saving = false; }
            },

            // Decisions (assigned within the body only, M-10; the Finance step may ride on it, M-18).
            get gmDecisionSteps() { return decisionStepsFor(this.gmSelected); },
            gmOpenDecision(d) {
                const f = newDecision();
                f.show = true;
                if (d) {
                    Object.assign(f, { pk: d.governance_meeting_decision_pk, decision_text: d.decision_text, originalText: d.decision_text, target_date: d.target_date || "" });
                    if (d.assigned_to_sangha_sevi_pk) {
                        f.assignee.selected = { sangha_sevi_pk: d.assigned_to_sangha_sevi_pk, member_name: d.assigned_to_name, sangha_sevi_id: d.assigned_to_sangha_sevi_id };
                        f.assignee.query = d.assigned_to_name || d.assigned_to_sangha_sevi_id || "";
                    }
                }
                this.gmDecisionForm = f;
            },
            gmAssigneeInput() {
                const a = this.gmDecisionForm.assignee;
                clearTimeout(a._timer); a.selected = null;
                const q = (a.query || "").trim();
                if (q.length < 2) { a.results = []; return; }
                a._timer = setTimeout(async () => {
                    a.searching = true;
                    try { a.results = await call(`${API}/${this.gmSelected.governance_meeting_pk}/member-lookup?q=${encodeURIComponent(q)}`); }
                    catch (e) { a.results = []; } finally { a.searching = false; }
                }, 300);
            },
            gmAssigneePick(m) { const a = this.gmDecisionForm.assignee; a.selected = m; a.query = m.member_name || m.sangha_sevi_id; a.results = []; },
            gmAssigneeClear() { const a = this.gmDecisionForm.assignee; a.selected = null; a.query = ""; a.results = []; },
            // Choosing a Finance step loads the budgets / audits waiting for it (FINANCE_VIEW; anyone else is told plainly).
            async gmDecisionStepChanged() {
                const f = this.gmDecisionForm;
                f.targetPk = ""; f.targets = []; f.targetsNote = "";
                const s = DECISION_STEPS.find((x) => x.step === f.step && this.gmDecisionSteps.includes(x));
                if (!s) return;
                f.targetsLoading = true;
                try {
                    if (s.target === "budget") {
                        const d = await call(`/api/v1/finance/budgets?status=${s.status}`);
                        f.targets = d.items.filter((b) => b.has_steps !== false).map((b) => ({ pk: b.finance_budget_pk, label: `${b.organization_name || "Kendra"} · ${b.year_code}` }));
                    } else {
                        const d = await call(`/api/v1/finance/audits?status=${s.status}`);
                        f.targets = d.items.filter((a) => (a.audit_basis || "KENDRA") === s.basis).map((a) => ({ pk: a.finance_year_audit_pk, label: `${a.organization_name || "Kendra"} · ${a.year_code} · ${a.auditor_name}` }));
                    }
                    if (f.targets.length === 1) f.targetPk = f.targets[0].pk;
                    if (!f.targets.length) f.targetsNote = s.target === "budget" ? "No budget is waiting to be passed (the Advisory Board's views must be on file first)." : "No audit is waiting for this step.";
                } catch (e) {
                    f.targetsNote = "Only someone with access to the Kendra's finance can record the Finance step here.";
                } finally { f.targetsLoading = false; }
            },
            async gmSaveDecision() {
                const f = this.gmDecisionForm, m = this.gmSelected;
                if (!f.decision_text.trim()) { f.error = "Write the decision."; return; }
                if (f.pk && f.decision_text.trim() !== f.originalText.trim() && !f.reason.trim()) { f.error = "Say why the decision's text is changed."; return; }
                if (!f.pk && f.step && !f.targetPk) { f.error = "Choose which budget / audit this decision is the step of."; return; }
                const body = { decision_text: f.decision_text.trim(), assigned_to_sangha_sevi_pk: f.assignee.selected ? f.assignee.selected.sangha_sevi_pk : null,
                    target_date: f.target_date || null };
                f.saving = true; f.error = "";
                try {
                    if (f.pk) await send("PATCH", `/api/v1/governance/meetings/decisions/${f.pk}`, { ...body, reason: f.reason.trim() || null });
                    else {
                        if (f.step) {
                            const s = DECISION_STEPS.find((x) => x.step === f.step);
                            body.finance_step = { step: f.step, finance_budget_pk: s.target === "budget" ? f.targetPk : null, finance_year_audit_pk: s.target === "audit" ? f.targetPk : null };
                        }
                        const d = await send("POST", `${API}/${m.governance_meeting_pk}/decisions`, body);
                        this._gmNote(f.step ? `Decision ${d.decision_id} recorded, and the Finance step with it.` : `Decision ${d.decision_id} recorded.`);
                    }
                    this.gmDecisionForm = newDecision();
                    this.gmSelected = await call(`${API}/${m.governance_meeting_pk}`);
                } catch (e) { f.error = e.message; } finally { f.saving = false; }
            },
            // Done: the person it is assigned to (M-11), from the meeting page or "Decisions assigned to me".
            gmOpenDone(d) { this.gmDoneForm = { ...newDone(), pk: d.governance_meeting_decision_pk, done_on: today() }; },
            async gmSaveDone() {
                const f = this.gmDoneForm;
                f.saving = true; f.error = "";
                try {
                    await send("POST", `/api/v1/governance/meetings/decisions/${f.pk}/done`, { done_on: f.done_on || null, done_note: f.done_note.trim() || null });
                    this.gmDoneForm = newDone();
                    this._gmNote("Marked as done.");
                    if (this.gmSelected) this.gmSelected = await call(`${API}/${this.gmSelected.governance_meeting_pk}`);
                    if (this.gmOnDashboard) await this.gmLoadMine({ silent: true });
                } catch (e) { f.error = e.message; } finally { f.saving = false; }
            },

            // ── Live refresh (admin.js / dashboard.js LIVE_REFRESH_CONFIG) ──
            gmLiveReload() {
                if (this.gmView === "meeting" && this.gmSelected) return this.gmOpen(this.gmSelected.governance_meeting_pk, { keepSection: true });
                return Promise.all([this.gmLoad({ silent: true }), this.gmOnDashboard ? this.gmLoadMine({ silent: true }) : null]);
            },
            gmLiveBusy() {
                return !!(this.gmForm.show || this.gmAction.kind || this.gmMinutesForm.editing || this.gmMinutesForm.saving || this.gmDecisionForm.show
                    || this.gmDoneForm.pk || (this.evrKind === "meeting" && (this.evrDirtyCount || 0) > 0));
            },

            // ── The meeting link of a Finance step (finance-budget.js / finance-audit.js) ──
            gmNewLink(purpose) { return newLink(purpose); },
            gmLinkLabel(link) { return STEP_LABELS[link && link.purpose] || "the meeting"; },
            // "Record the meeting now" is offered only to the convening body's seated Secretary (M-18): the Kendra Secretary
            // convenes the Kendra's meetings, the Mahila Secretary the Mahila Sangha's.
            gmLinkCanRecord(link) {
                const r = this.gmRef;
                if (!r || !link) return false;
                return link.purpose.startsWith("MAHILA") ? !!r.can_convene_mahila_general_body : !!r.can_convene_combined;
            },
            async gmLinkLoad(link, opts = {}) {
                if (!link || !link.purpose || link.loading) return;
                if (!this.gmRef) await this.gmLoadRef({ silent: true });
                const cached = this.gmLinkCache[link.purpose];
                if (cached && !opts.force && Date.now() - cached.at < LINK_CACHE_MS) { link.meetings = cached.items; return; }
                link.loading = true; link.error = "";
                try {
                    const kind = STEP_MEETINGS[link.purpose][0];
                    const d = await call(`${API}?status=HELD&meeting_kind=${kind}`);
                    const items = d.items.filter((m) => fitsPurpose(m, link.purpose));
                    this.gmLinkCache = { ...this.gmLinkCache, [link.purpose]: { at: Date.now(), items } };
                    link.meetings = items;
                    if (items.length === 1 && !link.meetingPk) { link.meetingPk = items[0].governance_meeting_pk; await this.gmLinkMeetingChanged(link); }
                } catch (e) { link.error = e.message; } finally { link.loading = false; }
            },
            async gmLinkMeetingChanged(link) {
                link.decisions = []; link.decisionPk = ""; link.restricted = false;
                if (!link.meetingPk) return;
                link.decisionsLoading = true;
                try {
                    const m = await call(`${API}/${link.meetingPk}`);
                    link.restricted = !m.full_view;
                    link.decisions = m.decisions || [];
                    if (link.decisions.length === 1) link.decisionPk = link.decisions[0].governance_meeting_decision_pk;
                } catch (e) { link.error = e.message; } finally { link.decisionsLoading = false; }
            },
            gmLinkSetMode(link, mode) { link.mode = mode; link.error = ""; if (mode === "record" && !link.record.meeting_date) link.record.meeting_date = today(); },
            gmLinkPayload(link) { return linkPayload(link); },
            gmLinkBusy(link) { return !!link && (link.mode === "record" ? !!(link.record.decision_text || "").trim() : !!link.meetingPk); },
        };
    }

    window.NSSGovMeetings = {
        STEP_MEETINGS, STEP_LABELS, DECISION_STEPS, conveningBody, hasAdvisoryBoard, fitsPurpose, purposesOf, decisionStepsFor, linkPayload, newLink,
        install(target, opts = {}) {
            const descriptors = Object.getOwnPropertyDescriptors(governanceMeetingsMixin(opts.host === "dashboard" ? "dashboard" : "admin"));
            for (const k of Object.keys(descriptors)) {
                if (Object.prototype.hasOwnProperty.call(target, k)) continue;
                Object.defineProperty(target, k, descriptors[k]);
            }
            return target;
        },
    };
})();
