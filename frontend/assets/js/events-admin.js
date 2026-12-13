/**
 * Programmes & Events - the admin console screens (Tier 8; SOL-MOD21-006, FROZEN 12-12-2026, §17 / §18 addenda).
 * Mixed into `adminApp()` (admin.js) like the other module mixins. Three tabs:
 *
 *   evtEvents - the events of the organizations inside the admin's scope (drafts included): create (the organizer is the
 *               admin's own organization by default, §18), edit, publish / reschedule / cancel / complete / correct / copy,
 *               days and sessions, registrations, attendance markers, the live attendance register (event-register.js),
 *               the Finance collection, history, and an Advisory Board meeting's minutes and decisions;
 *   evtVenues - the reusable venue list;
 *   evtTypes  - programme types and the organizer levels each may be organized by (EVENT_CONFIGURE).
 *
 * The page decides nothing about who may act: the server checks EVENT_VIEW / EVENT_MANAGE / EVENT_CONFIGURE and admin scope
 * on the organizer, and returns `can_manage` / `can_mark` on each event; buttons follow those flags. Every rule lives once,
 * in api/services/event_service.py.
 */
(function () {
    "use strict";

    const API = "/api/v1/events";
    const today = () => new Date().toISOString().slice(0, 10);
    // The organizer LEVELS a programme type may be opened to (§18). Sakha-like types from the ONE definition (nss-config.js).
    const LEVEL_LABELS = {
        KENDRA: "Kendra", SAKHA_SANGHA: "Sakha Sangha", SAKHA_ASANA: "Sakha Asana", ANCHALIKA_SANGHA: "Anchalika Sangha",
        ZILLA_SANGHA: "Zilla Sangha", PATHA_CHAKRA: "Patha Chakra", MAHILA_SANGHA: "Mahila Sangha (central)",
    };
    const LEVELS = ["KENDRA", ...NSS.SAKHA_LIKE_ORG_TYPES, "ANCHALIKA_SANGHA", "ZILLA_SANGHA", "PATHA_CHAKRA", "MAHILA_SANGHA"];
    const MEETING = "ADVISORY_BOARD_MEETING";

    const picker = (typeCodes) => ({ query: "", results: [], selected: null, searching: false, _timer: null, typeCodes: typeCodes || [] });
    const newEventForm = () => ({
        show: false, mode: "create", pk: null, programme_type_pk: "", event_name: "", description: "", organizer: picker(),
        event_location_pk: "", start_date: "", end_date: "", festival_calendar_date_pk: "", participant_type_codes: ["PARTICIPANT"],
        registration_open: false, registration_closes_on: "", registration_needs_payment: false, saving: false, error: "", draft: true,
    });
    const newAction = () => ({ kind: "", start_date: "", end_date: "", reason: "", event_name: "", description: "", saving: false, error: "" });
    const newSession = () => ({ show: false, pk: null, session_name: "", description: "", event_day_pk: "", start_time: "", end_time: "", event_location_pk: "", saving: false, error: "" });
    const newVenue = () => ({ show: false, pk: null, location_name: "", address_text: "", pin_code: "", map_link: "", notes: "", saving: false, error: "" });
    const newType = () => ({ show: false, pk: null, programme_type_code: "", programme_type_name: "", description: "", levels: [...LEVELS], is_annual: false,
        default_festival_master_pk: "", is_system: false, saving: false, error: "" });
    const newCollection = () => ({ show: false, accounts: [], collection_account_pk: "", fixed_amount: "", saving: false, error: "" });
    const newDecision = () => ({ show: false, pk: null, decision_text: "", assignee: { query: "", results: [], selected: null, _timer: null },
        target_date: "", reason: "", saving: false, error: "" });
    const newFestival = () => ({ show: false, festival_name: "", festival_master_pk: "", calendar_year: "", observed_date: "", saving: false, error: "" });

    async function call(path, opts) {
        const res = await NSSAuth.apiFetch(path, opts);
        const data = res.status === 204 ? null : await res.json().catch(() => null);
        if (!res.ok) throw new Error(NSS.errorMessage(data, res.status));
        return data;
    }
    const send = (method, path, body) => call(path, { method, body: body === undefined ? undefined : JSON.stringify(body) });

    function eventsAdminMixin() {
        return {
            // ── Permissions (from /auth/me; the server re-checks everything) ──
            get canViewEvents() { const p = (this.currentUser && this.currentUser.permissions) || []; return p.includes("EVENT_VIEW") || p.includes("EVENT_MANAGE"); },
            get canManageEvents() { return ((this.currentUser && this.currentUser.permissions) || []).includes("EVENT_MANAGE"); },
            get canConfigureEvents() { return ((this.currentUser && this.currentUser.permissions) || []).includes("EVENT_CONFIGURE"); },

            evtRef: null,
            evtNotice: "",
            // list
            evtItems: [], evtTotal: 0, evtPage: 1, evtLoading: false, evtError: "",
            evtFilter: { status: "", programme_type_code: "", q: "", date_from: "", date_to: "" },
            // detail
            evtSelected: null, evtDetailLoading: false, evtDetailError: "", evtSection: "overview",
            evtForm: newEventForm(), evtAction: newAction(), evtSession: newSession(), evtDayEdit: { pk: null, event_location_pk: "", notes: "", saving: false, error: "" },
            evtRegistrations: [], evtRegistrationCounts: {}, evtRegCancel: { pk: null, reason: "", saving: false, error: "" },
            evtMarkers: [], evtMarkerPick: { query: "", results: [], _timer: null, error: "" },
            evtHistory: [],
            evtMinutes: null, evtMinutesForm: { minutes_text: "", minutes_recorded_on: "", reason: "", saving: false, error: "" },
            evtDecisions: [], evtDecisionForm: newDecision(),
            evtCollection: newCollection(),
            evtFestival: newFestival(),
            // venues
            evtVenues: [], evtVenuesLoading: false, evtVenuesError: "", evtVenueQ: "", evtVenueForm: newVenue(),
            // programme types
            evtTypes: [], evtTypesLoading: false, evtTypesError: "", evtTypeForm: newType(),

            evtLevelLabel(code) { return LEVEL_LABELS[code] || NSS.codeLabel(code); },
            get evtLevelOptions() { return LEVELS.map((code) => ({ code, label: LEVEL_LABELS[code] })); },
            get evtProgrammeTypes() { return ((this.evtRef && this.evtRef.programme_types) || []).filter((t) => t.status === "ACTIVE"); },
            get evtParticipantTypes() { return (this.evtRef && this.evtRef.participant_types) || []; },
            get evtFestivalDates() { return (this.evtRef && this.evtRef.festival_dates) || []; },
            get evtFestivals() { return ((this.evtRef && this.evtRef.festivals) || []).filter((f) => !f.is_erp_reference_date); },
            get evtFormType() { return this.evtProgrammeTypes.find((t) => t.programme_type_pk === this.evtForm.programme_type_pk) || null; },
            get evtFormIsMeeting() { return !!(this.evtFormType && this.evtFormType.programme_type_code === MEETING); },
            get evtIsMeeting() { return !!(this.evtSelected && this.evtSelected.is_advisory_board_meeting); },
            get evtCanSeeMinutes() { return !!(this.evtRef && this.evtRef.can_see_minutes); },
            evtDates(e) { return NSS.eventDateRange(e.start_date, e.end_date); },
            evtStatusLabel: (s) => NSS.eventStatusLabel(s),
            evtStatusBadge: (s) => NSS.eventStatusBadgeClass(s),
            evtRegLabel: (s) => NSS.eventRegistrationLabel(s),
            evtRegBadge: (s) => NSS.eventRegistrationBadgeClass(s),
            // What may be done to the open event now (the server refuses anything else and says why).
            get evtMoves() {
                const e = this.evtSelected;
                if (!e || !e.can_manage) return {};
                const s = e.status;
                return {
                    edit: s !== "COMPLETED" && s !== "CANCELLED",
                    publish: s === "DRAFT",
                    reschedule: s === "PUBLISHED" || s === "ACTIVE",
                    cancel: s === "DRAFT" || s === "PUBLISHED" || s === "ACTIVE",
                    complete: s === "ACTIVE" && today() >= e.end_date,
                    correct: s === "COMPLETED" || s === "CANCELLED",
                    copy: true,
                };
            },

            _evtNote(text) { this.evtNotice = text; clearTimeout(this._evtNoteTimer); this._evtNoteTimer = setTimeout(() => { this.evtNotice = ""; }, 5000); },

            async evtLoadRef() { try { this.evtRef = await call(`${API}/reference`); } catch (e) { this.evtError = e.message; } },

            // ── Tab entry (sidebar, a refresh, the live feed) ──
            async evtEnterTab(tab) {
                if (tab) this.activeTab = tab;
                const t = tab || this.activeTab;
                if (!this.evtRef) await this.evtLoadRef();
                if (t === "evtEvents") { this.evtSelected = null; this.evtForm = newEventForm(); await this.evtLoad(); }
                else if (t === "evtVenues") await this.evtLoadVenues();
                else if (t === "evtTypes") await this.evtLoadTypes();
            },
            evtLiveReload() {
                if (this.activeTab === "evtEvents") return this.evtSelected ? this.evtOpen(this.evtSelected.event_pk, { keepSection: true }) : this.evtLoad();
                if (this.activeTab === "evtVenues") return this.evtLoadVenues();
                if (this.activeTab === "evtTypes") return Promise.all([this.evtLoadTypes(), this.evtLoadRef()]);
                return null;
            },
            evtLiveBusy() {
                return !!(this.evtForm.show || this.evtAction.kind || this.evtSession.show || this.evtDayEdit.pk || this.evtRegCancel.pk
                    || this.evtVenueForm.show || this.evtTypeForm.show || this.evtCollection.show || this.evtDecisionForm.show
                    || this.evtMinutesForm.saving || this.evtFestival.show || (this.evrDirtyCount || 0) > 0);
            },

            // ── Events list ──
            async evtLoad() {
                this.evtLoading = true; this.evtError = "";
                try {
                    const p = new URLSearchParams({ page: String(this.evtPage), page_size: "25" });
                    for (const [k, v] of Object.entries(this.evtFilter)) if (v) p.set(k, v);
                    const data = await call(`${API}?${p}`);
                    this.evtItems = data.items; this.evtTotal = data.total;
                } catch (e) { this.evtError = e.message; this.evtItems = []; } finally { this.evtLoading = false; }
            },
            evtApplyFilters() { this.evtPage = 1; return this.evtLoad(); },
            evtClearFilters() { this.evtFilter = { status: "", programme_type_code: "", q: "", date_from: "", date_to: "" }; return this.evtApplyFilters(); },

            // ── One event ──
            async evtOpen(pk, opts = {}) {
                this.evtDetailLoading = !opts.keepSection; this.evtDetailError = "";
                if (!opts.keepSection) this.evtSection = "overview";
                try {
                    this.evtSelected = await call(`${API}/${pk}`);
                    await this.evtLoadSection(this.evtSection);
                } catch (e) { this.evtDetailError = e.message; } finally { this.evtDetailLoading = false; }
            },
            evtBack() { this.evrClose(); this.evtSelected = null; this.evtAction = newAction(); return this.evtLoad(); },
            async evtShowSection(section) { this.evtSection = section; await this.evtLoadSection(section); },
            async evtLoadSection(section) {
                const pk = this.evtSelected && this.evtSelected.event_pk;
                if (!pk) return;
                if (section !== "attendance") this.evrClose();
                try {
                    if (section === "registrations") {
                        const d = await call(`${API}/${pk}/registrations`); this.evtRegistrations = d.items; this.evtRegistrationCounts = d.counts;
                    } else if (section === "markers") {
                        this.evtMarkers = await call(`${API}/${pk}/markers`);
                    } else if (section === "history") {
                        this.evtHistory = await call(`${API}/${pk}/history`);
                    } else if (section === "attendance") {
                        if (!this.evrEvent || this.evrEvent.event_pk !== pk) await this.evrOpen(pk);
                    } else if (section === "minutes" && this.evtIsMeeting && this.evtCanSeeMinutes) {
                        this.evtMinutes = await call(`${API}/${pk}/minutes`);
                        this.evtMinutesForm = { minutes_text: this.evtMinutes.minutes_text || "", minutes_recorded_on: this.evtMinutes.minutes_recorded_on || today(), reason: "", saving: false, error: "" };
                        this.evtDecisions = await call(`${API}/${pk}/decisions`);
                    }
                } catch (e) { this.evtDetailError = e.message; }
            },
            // The register is on screen only on this tab's Attendance section (event-register.js host hook).
            _evrShown() { return this.activeTab === "evtEvents" && this.evtSection === "attendance"; },
            _afterEventAttendanceSaved() { return null; },

            // ── Create / edit ──
            evtOpenCreate() {
                const f = newEventForm();
                const def = this.evtRef && this.evtRef.default_organizer;
                if (def) f.organizer.selected = { organization_pk: def.organization_pk, organization_name: def.organization_name };
                f.organizer.query = def ? def.organization_name : "";
                f.show = true;
                this.evtForm = f;
                this.evtEnsureVenues();
            },
            evtOpenEdit() {
                const e = this.evtSelected;
                const f = newEventForm();
                Object.assign(f, {
                    show: true, mode: "edit", pk: e.event_pk, draft: e.status === "DRAFT", programme_type_pk: e.programme_type_pk, event_name: e.event_name,
                    description: e.description || "", event_location_pk: e.event_location_pk || "", start_date: e.start_date, end_date: e.end_date,
                    festival_calendar_date_pk: e.festival_calendar_date_pk || "", participant_type_codes: e.participant_types.map((p) => p.code),
                    registration_open: e.registration_open, registration_closes_on: e.registration_closes_on || "",
                    registration_needs_payment: e.registration_needs_payment,
                });
                f.organizer.selected = { organization_pk: e.organizer_organization_pk, organization_name: e.organizer_name };
                f.organizer.query = e.organizer_name;
                this.evtForm = f;
                this.evtEnsureVenues();
            },
            evtCancelForm() { this.evtForm = newEventForm(); },
            // Choosing a type narrows the organizer search to the levels it allows (never the Advisory Board, §18).
            evtFormTypeChanged() {
                const t = this.evtFormType;
                this.evtForm.organizer.typeCodes = t ? t.allowed_organizer_type_codes.filter((c) => c !== "ADVISORY_BOARD") : [];
                const fest = t && t.default_festival_master_pk && this.evtFestivalDates.find((d) => d.festival_master_pk === t.default_festival_master_pk && d.observed_date >= today());
                if (fest && !this.evtForm.festival_calendar_date_pk) this.evtFestivalPicked(fest.festival_calendar_date_pk);
            },
            // A festival date suggests the start date (§10); it stays changeable.
            evtFestivalPicked(pk) {
                this.evtForm.festival_calendar_date_pk = pk;
                const d = this.evtFestivalDates.find((x) => x.festival_calendar_date_pk === pk);
                if (d && this.evtForm.draft) { this.evtForm.start_date = d.observed_date; if (!this.evtForm.end_date || this.evtForm.end_date < d.observed_date) this.evtForm.end_date = d.observed_date; }
            },
            evtToggleParticipantType(code) {
                const list = this.evtForm.participant_type_codes;
                this.evtForm.participant_type_codes = list.includes(code) ? list.filter((c) => c !== code) : [...list, code];
            },
            async evtSubmitForm() {
                const f = this.evtForm;
                f.saving = true; f.error = "";
                const body = {
                    event_name: f.event_name, description: f.description || null, event_location_pk: f.event_location_pk || null,
                    festival_calendar_date_pk: f.festival_calendar_date_pk || null, participant_type_codes: f.participant_type_codes,
                    registration_open: f.registration_open, registration_closes_on: f.registration_closes_on || null,
                    registration_needs_payment: f.registration_needs_payment,
                };
                if (f.mode === "create" || f.draft) {
                    Object.assign(body, { programme_type_pk: f.programme_type_pk, start_date: f.start_date, end_date: f.end_date || null });
                    if (!this.evtFormIsMeeting && f.organizer.selected) body.organizer_organization_pk = f.organizer.selected.organization_pk;
                }
                try {
                    const e = f.mode === "create" ? await send("POST", API, body) : await send("PATCH", `${API}/${f.pk}`, body);
                    this.evtForm = newEventForm();
                    this._evtNote(f.mode === "create" ? `Event ${e.event_id} created as a draft.` : "Event saved.");
                    this.evtSelected = e; this.evtSection = "overview";
                } catch (err) { f.error = err.message; } finally { f.saving = false; }
            },

            // ── Lifecycle ──
            async evtPublish() {
                if (!(await NSSDialog.confirm("Publish this event? Every member will see it and be notified.", { title: "Publish event", confirmText: "Publish" }))) return;
                try { this.evtSelected = await send("POST", `${API}/${this.evtSelected.event_pk}/publish`); this._evtNote("Event published."); }
                catch (e) { this.evtDetailError = e.message; }
            },
            async evtComplete() {
                if (!(await NSSDialog.confirm("Mark this event as completed? This is final; attendance can still be added for 7 days.", { title: "Complete event", confirmText: "Complete" }))) return;
                try { this.evtSelected = await send("POST", `${API}/${this.evtSelected.event_pk}/complete`); this._evtNote("Event completed."); }
                catch (e) { this.evtDetailError = e.message; }
            },
            evtOpenAction(kind) {
                const e = this.evtSelected;
                const a = newAction();
                a.kind = kind;
                if (kind === "reschedule") { a.start_date = e.start_date; a.end_date = e.end_date; }
                if (kind === "correct") { a.event_name = e.event_name; a.description = e.description || ""; }
                this.evtAction = a;
            },
            async evtSubmitAction() {
                const a = this.evtAction, pk = this.evtSelected.event_pk;
                a.saving = true; a.error = "";
                try {
                    if (a.kind === "reschedule") this.evtSelected = await send("POST", `${API}/${pk}/reschedule`, { start_date: a.start_date, end_date: a.end_date || null, reason: a.reason });
                    else if (a.kind === "cancel") this.evtSelected = await send("POST", `${API}/${pk}/cancel`, { reason: a.reason });
                    else if (a.kind === "correct") this.evtSelected = await send("POST", `${API}/${pk}/correct`, { event_name: a.event_name, description: a.description || null, reason: a.reason });
                    else if (a.kind === "copy") {
                        const copy = await send("POST", `${API}/${pk}/copy`, { start_date: a.start_date, end_date: a.end_date || null, event_name: a.event_name || null });
                        this._evtNote(`Copied to ${copy.event_id}, a new draft.`);
                        this.evtSelected = copy;
                    }
                    if (a.kind !== "copy") this._evtNote({ reschedule: "Event rescheduled; members are notified.", cancel: "Event cancelled.", correct: "Event corrected." }[a.kind]);
                    this.evtAction = newAction();
                    this.evtSection = "overview";
                } catch (e) { a.error = e.message; } finally { a.saving = false; }
            },

            // ── Days and sessions ──
            evtEditDay(d) { this.evtDayEdit = { pk: d.event_day_pk, event_location_pk: d.event_location_pk || "", notes: d.notes || "", saving: false, error: "" }; this.evtEnsureVenues(); },
            async evtSaveDay() {
                const d = this.evtDayEdit;
                d.saving = true; d.error = "";
                try {
                    this.evtSelected = await send("PATCH", `${API}/${this.evtSelected.event_pk}/days/${d.pk}`, { event_location_pk: d.event_location_pk || null, notes: d.notes || null });
                    this.evtDayEdit = { pk: null, event_location_pk: "", notes: "", saving: false, error: "" };
                } catch (e) { d.error = e.message; } finally { d.saving = false; }
            },
            evtOpenSession(s) {
                const f = newSession();
                f.show = true;
                if (s) Object.assign(f, { pk: s.event_session_pk, session_name: s.session_name, description: s.description || "", event_day_pk: s.event_day_pk || "",
                    start_time: (s.start_time || "").slice(0, 5), end_time: (s.end_time || "").slice(0, 5), event_location_pk: s.event_location_pk || "" });
                this.evtSession = f;
                this.evtEnsureVenues();
            },
            async evtSaveSession() {
                const f = this.evtSession, pk = this.evtSelected.event_pk;
                f.saving = true; f.error = "";
                const body = { session_name: f.session_name, description: f.description || null, event_day_pk: f.event_day_pk || null,
                    start_time: f.start_time || null, end_time: f.end_time || null, event_location_pk: f.event_location_pk || null };
                try {
                    this.evtSelected = f.pk ? await send("PATCH", `${API}/${pk}/sessions/${f.pk}`, body) : await send("POST", `${API}/${pk}/sessions`, body);
                    this.evtSession = newSession();
                } catch (e) { f.error = e.message; } finally { f.saving = false; }
            },
            async evtRemoveSession(s) {
                if (!(await NSSDialog.confirm(`Remove the session "${s.session_name}"?`, { title: "Remove session", confirmText: "Remove", confirmClass: "danger" }))) return;
                try { this.evtSelected = await send("DELETE", `${API}/${this.evtSelected.event_pk}/sessions/${s.event_session_pk}`); }
                catch (e) { this.evtDetailError = e.message; }
            },

            // ── Registrations ──
            async evtCancelRegistration() {
                const r = this.evtRegCancel;
                r.saving = true; r.error = "";
                try {
                    await send("POST", `${API}/registrations/${r.pk}/cancel`, { reason: r.reason });
                    this.evtRegCancel = { pk: null, reason: "", saving: false, error: "" };
                    await this.evtLoadSection("registrations");
                } catch (e) { r.error = e.message; } finally { r.saving = false; }
            },

            // ── Attendance markers (found with the event's member lookup) ──
            evtMarkerInput() {
                clearTimeout(this.evtMarkerPick._timer);
                const q = (this.evtMarkerPick.query || "").trim();
                if (q.length < 2) { this.evtMarkerPick.results = []; return; }
                this.evtMarkerPick._timer = setTimeout(async () => {
                    try { this.evtMarkerPick.results = await call(`/api/v1/attendance/events/${this.evtSelected.event_pk}/member-lookup?q=${encodeURIComponent(q)}`); }
                    catch (e) { this.evtMarkerPick.error = e.message; }
                }, 300);
            },
            async evtAddMarker(m) {
                try {
                    this.evtMarkers = await send("POST", `${API}/${this.evtSelected.event_pk}/markers`, { sangha_sevi_pk: m.sangha_sevi_pk });
                    this.evtMarkerPick = { query: "", results: [], _timer: null, error: "" };
                } catch (e) { this.evtMarkerPick.error = e.message; }
            },
            async evtRemoveMarker(m) {
                if (!(await NSSDialog.confirm(`Stop ${m.member_name || m.sangha_sevi_id} marking attendance at this event?`, { title: "Remove marker", confirmText: "Remove", confirmClass: "danger" }))) return;
                try { this.evtMarkers = await send("DELETE", `${API}/${this.evtSelected.event_pk}/markers/${m.event_attendance_marker_pk}`); }
                catch (e) { this.evtMarkerPick.error = e.message; }
            },

            // ── Finance collection (POST /finance/events, §8): the organizer's Treasurer or Finance admin ──
            get evtCanSetUpCollection() { return !!(this.evtSelected && this.evtSelected.can_manage && this.canConfigureFinance && !this.evtSelected.collection); },
            async evtOpenCollection() {
                const c = newCollection();
                c.show = true;
                try {
                    const d = await call(`/api/v1/finance/accounts?organization_pk=${this.evtSelected.organizer_organization_pk}&status=ACTIVE`);
                    c.accounts = d.items;
                    if (c.accounts.length === 1) c.collection_account_pk = c.accounts[0].financial_account_pk;
                } catch (e) { c.error = e.message; }
                this.evtCollection = c;
            },
            async evtSaveCollection() {
                const c = this.evtCollection, e = this.evtSelected;
                c.saving = true; c.error = "";
                try {
                    await send("POST", "/api/v1/finance/events", { organization_pk: e.organizer_organization_pk, event_pk: e.event_pk,
                        collection_account_pk: c.collection_account_pk, fixed_amount: c.fixed_amount || null });
                    this.evtCollection = newCollection();
                    this._evtNote("Collection set up. Members who register can pay it on their Pranami tab.");
                    await this.evtOpen(e.event_pk, { keepSection: true });
                } catch (err) { c.error = err.message; } finally { c.saving = false; }
            },

            // ── Festivals: an event admin ADDS one for their own event (§10; never a system-rule festival) ──
            evtOpenFestival() { const f = newFestival(); f.show = true; f.calendar_year = String(new Date().getFullYear()); this.evtFestival = f; },
            async evtSaveFestival() {
                const f = this.evtFestival;
                f.saving = true; f.error = "";
                try {
                    let code;
                    if (f.festival_master_pk) code = (this.evtRef.festivals.find((x) => x.festival_master_pk === f.festival_master_pk) || {}).festival_code;
                    if (!code) {
                        const made = await send("POST", "/api/v1/foundation/festivals", { festival_name: f.festival_name });
                        code = made.festival_code;
                    }
                    const date = await send("POST", "/api/v1/foundation/festival-calendar-dates",
                        { festival_code: code, calendar_year: Number(f.calendar_year), observed_date: f.observed_date });
                    await this.evtLoadRef();
                    this.evtFestival = newFestival();
                    if (this.evtForm.show) this.evtFestivalPicked(date.festival_calendar_date_pk);
                } catch (e) { f.error = e.message; } finally { f.saving = false; }
            },

            // ── Advisory Board minutes and decisions (§11) ──
            async evtSaveMinutes() {
                const f = this.evtMinutesForm;
                f.saving = true; f.error = "";
                try {
                    this.evtMinutes = await send("PUT", `${API}/${this.evtSelected.event_pk}/minutes`,
                        { minutes_text: f.minutes_text, minutes_recorded_on: f.minutes_recorded_on, reason: f.reason || null });
                    f.reason = "";
                    this._evtNote("Minutes saved.");
                } catch (e) { f.error = e.message; } finally { f.saving = false; }
            },
            evtOpenDecision(d) {
                const f = newDecision();
                f.show = true;
                if (d) {
                    Object.assign(f, { pk: d.advisory_board_decision_pk, decision_text: d.decision_text, target_date: d.target_date || "" });
                    if (d.assigned_to_sangha_sevi_pk) { f.assignee.selected = { sangha_sevi_pk: d.assigned_to_sangha_sevi_pk, member_name: d.assigned_to_name, sangha_sevi_id: d.assigned_to_sangha_sevi_id }; f.assignee.query = d.assigned_to_name || ""; }
                }
                this.evtDecisionForm = f;
            },
            evtAssigneeInput() {
                const a = this.evtDecisionForm.assignee;
                clearTimeout(a._timer); a.selected = null;
                const q = (a.query || "").trim();
                if (q.length < 2) { a.results = []; return; }
                a._timer = setTimeout(async () => {
                    try { a.results = await call(`/api/v1/attendance/events/${this.evtSelected.event_pk}/member-lookup?q=${encodeURIComponent(q)}`); } catch (e) { a.results = []; }
                }, 300);
            },
            async evtSaveDecision() {
                const f = this.evtDecisionForm, pk = this.evtSelected.event_pk;
                f.saving = true; f.error = "";
                const body = { decision_text: f.decision_text, assigned_to_sangha_sevi_pk: f.assignee.selected ? f.assignee.selected.sangha_sevi_pk : null, target_date: f.target_date || null };
                try {
                    if (f.pk) await send("PATCH", `${API}/decisions/${f.pk}`, { ...body, reason: f.reason || null });
                    else await send("POST", `${API}/${pk}/decisions`, body);
                    this.evtDecisionForm = newDecision();
                    this.evtDecisions = await call(`${API}/${pk}/decisions`);
                } catch (e) { f.error = e.message; } finally { f.saving = false; }
            },
            async evtDecisionDone(d) {
                if (!(await NSSDialog.confirm(`Mark decision ${d.decision_id} as done?`, { title: "Decision done", confirmText: "Done" }))) return;
                try {
                    await send("POST", `${API}/decisions/${d.advisory_board_decision_pk}/done`, {});
                    this.evtDecisions = await call(`${API}/${this.evtSelected.event_pk}/decisions`);
                } catch (e) { this.evtDetailError = e.message; }
            },

            // ── Venues ──
            async evtLoadVenues() {
                this.evtVenuesLoading = true; this.evtVenuesError = "";
                try { this.evtVenues = await call(`${API}/venues${this.evtVenueQ ? `?q=${encodeURIComponent(this.evtVenueQ)}` : ""}`); }
                catch (e) { this.evtVenuesError = e.message; } finally { this.evtVenuesLoading = false; }
            },
            async evtEnsureVenues() { if (!this.evtVenues.length) await this.evtLoadVenues(); },
            evtOpenVenue(v) {
                const f = newVenue();
                f.show = true;
                if (v) Object.assign(f, { pk: v.event_location_pk, location_name: v.location_name, address_text: v.address_text || "", pin_code: v.pin_code || "",
                    map_link: v.map_link || "", notes: v.notes || "" });
                this.evtVenueForm = f;
            },
            async evtSaveVenue() {
                const f = this.evtVenueForm;
                f.saving = true; f.error = "";
                const body = { location_name: f.location_name, address_text: f.address_text || null, pin_code: f.pin_code || null, map_link: f.map_link || null, notes: f.notes || null };
                try {
                    const v = f.pk ? await send("PATCH", `${API}/venues/${f.pk}`, body) : await send("POST", `${API}/venues`, body);
                    this.evtVenueForm = newVenue();
                    await this.evtLoadVenues();
                    if (this.evtForm.show && !f.pk) this.evtForm.event_location_pk = v.event_location_pk;
                } catch (e) { f.error = e.message; } finally { f.saving = false; }
            },
            async evtRemoveVenue(v) {
                if (!(await NSSDialog.confirm(`Remove the venue "${v.location_name}"?`, { title: "Remove venue", confirmText: "Remove", confirmClass: "danger" }))) return;
                try { await send("DELETE", `${API}/venues/${v.event_location_pk}`); await this.evtLoadVenues(); }
                catch (e) { this.evtVenuesError = e.message; }
            },

            // ── Programme types (EVENT_CONFIGURE) ──
            async evtLoadTypes() {
                this.evtTypesLoading = true; this.evtTypesError = "";
                try { this.evtTypes = await call(`${API}/programme-types?include_inactive=true`); }
                catch (e) { this.evtTypesError = e.message; } finally { this.evtTypesLoading = false; }
            },
            evtOpenType(t) {
                const f = newType();
                f.show = true;
                if (t) Object.assign(f, { pk: t.programme_type_pk, programme_type_code: t.programme_type_code, programme_type_name: t.programme_type_name,
                    description: t.description || "", levels: [...t.allowed_organizer_type_codes], is_annual: t.is_annual,
                    default_festival_master_pk: t.default_festival_master_pk || "", is_system: t.is_system });
                this.evtTypeForm = f;
            },
            evtToggleLevel(code) {
                const f = this.evtTypeForm;
                f.levels = f.levels.includes(code) ? f.levels.filter((c) => c !== code) : [...f.levels, code];
            },
            async evtSaveType() {
                const f = this.evtTypeForm;
                f.saving = true; f.error = "";
                const body = { programme_type_name: f.programme_type_name, description: f.description || null, is_annual: f.is_annual,
                    default_festival_master_pk: f.default_festival_master_pk || null };
                if (!f.is_system) body.allowed_organizer_type_codes = f.levels;
                try {
                    if (f.pk) await send("PATCH", `${API}/programme-types/${f.pk}`, body);
                    else await send("POST", `${API}/programme-types`, { ...body, programme_type_code: f.programme_type_code.trim().toUpperCase() });
                    this.evtTypeForm = newType();
                    await Promise.all([this.evtLoadTypes(), this.evtLoadRef()]);
                } catch (e) { f.error = e.message; } finally { f.saving = false; }
            },
            async evtSwitchType(t) {
                const on = t.status !== "ACTIVE";
                if (!(await NSSDialog.confirm(on ? `Switch ${t.programme_type_name} on again?` : `Switch ${t.programme_type_name} off? Its events stay; no new ones can be made.`,
                    { title: on ? "Switch on" : "Switch off", confirmText: on ? "Switch on" : "Switch off" }))) return;
                try {
                    await send("PATCH", `${API}/programme-types/${t.programme_type_pk}`, { status: on ? "ACTIVE" : "INACTIVE" });
                    await Promise.all([this.evtLoadTypes(), this.evtLoadRef()]);
                } catch (e) { this.evtTypesError = e.message; }
            },
        };
    }

    window.NSSEventsAdmin = {
        LEVELS, LEVEL_LABELS,
        install(target) {
            const descriptors = Object.getOwnPropertyDescriptors(eventsAdminMixin());
            for (const k of Object.keys(descriptors)) {
                if (Object.prototype.hasOwnProperty.call(target, k)) continue;
                Object.defineProperty(target, k, descriptors[k]);
            }
            return target;
        },
    };
})();
