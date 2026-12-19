/**
 * Programmes & Events - the admin console screens (Tier 8; SOL-MOD21-006, FROZEN 12-12-2026, §17 / §18 addenda).
 * Mixed into `adminApp()` (admin.js) like the other module mixins. Three tabs:
 *
 *   evtEvents - the events of the organizations inside the admin's scope (drafts included): create (the organizer is the
 *               admin's own organization by default, §18), edit, publish / reschedule / cancel / complete / correct / copy,
 *               days and sessions, registrations, attendance markers, the live attendance register (event-register.js),
 *               the Finance collection and history. A meeting is not an event (SOL-MOD21-006 §19): meetings live in
 *               Governance > Meetings (governance-meetings.js);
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

    const newEventForm = () => ({
        show: false, mode: "create", pk: null, programme_type_pk: "", event_name: "", description: "",
        // §21 (owner 17-12-2026): the organizer is the creator's own organization (fixed; a pick only among their own); the event
        // name starts as the programme type's name; the venue is a standing venue, the organizer's own premises, another Sakha or
        // another place from the venue list.
        organizer_pk: "", organizer_name: "", name_auto: "", type_prev: "",
        venue_choice: "", venue_sakha: { query: "", results: [], selected: null, _timer: null },
        event_location_pk: "", start_date: "", end_date: "", festival_calendar_date_pk: "", participant_type_codes: ["PARTICIPANT"],
        registration_open: false, registration_closes_on: "", registration_needs_payment: false, saving: false, error: "", draft: true,
        // §20.5: the plan (two totals) and - when creating - the year sub-scope the event's money is kept in
        planned_income: "", planned_spending: "", financial_scope_pk: "",
        // §22: "make this year's sub-scope" (financial_scope_pk = NEW_SCOPE) under a global scope ("" = named after the type), and the fixed Pranami
        global_scope_pk: "", pranami_amount: "", pranami_account_pk: "",
    });
    const newLink = () => ({ show: false, financial_scope_pk: "", saving: false, error: "" });
    const amountOrNull = (v) => (v === "" || v === null || v === undefined ? null : String(v).trim() || null);
    const newAction = () => ({ kind: "", start_date: "", end_date: "", reason: "", event_name: "", description: "", saving: false, error: "" });
    const newSession = () => ({ show: false, pk: null, session_name: "", description: "", event_day_pk: "", start_time: "", end_time: "", event_location_pk: "", saving: false, error: "" });
    const newVenue = () => ({ show: false, pk: null, location_name: "", address_text: "", pin_code: "", map_link: "", notes: "", saving: false, error: "" });
    const newType = () => ({ show: false, pk: null, programme_type_code: "", programme_type_name: "", description: "", levels: [...LEVELS], is_annual: false,
        default_festival_master_pk: "", saving: false, error: "" });
    const newCollection = () => ({ show: false, accounts: [], collection_account_pk: "", fixed_amount: "", saving: false, error: "" });
    const newTypeAdd = () => ({ show: false, name: "", saving: false, error: "" });
    const ADD_TYPE = "__add__";                     // the dropdown's "+ Add a new type" option
    const NEW_SCOPE = "__new__";                    // the Money section's "Make this year's sub-scope" option (§22)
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
            evtCollection: newCollection(),
            evtFestival: newFestival(),
            evtTypeAdd: newTypeAdd(),
            // §20.5: the year sub-scopes the organizer may name, the link form and "see the details"
            evtSubScopes: [], evtMoneyOptions: null, evtNewScopeValue: NEW_SCOPE, evtLink: newLink(), evtMoneyDetail: null, evtMoneyLoading: false,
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
            evtAddTypeValue: ADD_TYPE,
            // §21: the caller's own organizations the chosen type allows - the organizer is one of them, never another.
            get evtOwnOrganizers() {
                const t = this.evtFormType, own = (this.evtRef && this.evtRef.own_organizers) || [];
                return t ? own.filter((o) => t.allowed_organizer_type_codes.includes(o.type_code)) : own;
            },
            get evtFormOrganizer() { return ((this.evtRef && this.evtRef.own_organizers) || []).find((o) => o.organization_pk === this.evtForm.organizer_pk) || null; },
            get evtFixedVenues() { return (this.evtRef && this.evtRef.fixed_venues) || []; },
            // "Own premises": the organizer's, when it has an address and is not already one of the standing venues.
            get evtOwnPremises() {
                const o = this.evtFormOrganizer;
                if (!o || !o.has_premises || this.evtFixedVenues.some((v) => v.organization_pk === o.organization_pk)) return null;
                return o;
            },
            // The address shown under the venue choice (always the organization's for premises).
            get evtVenueAddress() {
                const f = this.evtForm, c = f.venue_choice;
                if (!c) return "";
                if (c === "own") return (this.evtOwnPremises && this.evtOwnPremises.address) || "";
                if (c === "sakha") return (f.venue_sakha.selected && f.venue_sakha.selected.address) || "";
                if (c === "other") { const v = this.evtVenues.find((x) => x.event_location_pk === f.event_location_pk); return (v && v.address_text) || ""; }
                const fixed = this.evtFixedVenues.find((v) => v.event_location_pk === c);
                return (fixed && fixed.address) || "";
            },
            get evtVenueMissing() { const f = this.evtForm; return (f.venue_choice === "sakha" && !f.venue_sakha.selected) || (f.venue_choice === "other" && !f.event_location_pk); },
            evtDates(e) { return NSS.eventDateRange(e.start_date, e.end_date); },
            // ── The event page (owner 18-12-2026 redesign; screen only) ──
            evtMoreOpen: false,                                   // the header's "More" menu (Copy, Cancel)
            evtDayCount: (e) => (e ? NSS.eventDayCount(e.start_date, e.end_date) : ""),
            evtWeekdayDate: (d) => NSS.weekdayDate(d),
            // How the asked members answered, as the parts of one bar (Yes / Maybe / No / No reply), each with its share of "asked".
            get evtAnswerParts() {
                const n = this.evtNumbers;
                if (!n) return [];
                const asked = Number(n.asked) || 0;
                return [["yes", "Yes", n.yes], ["maybe", "Maybe", n.maybe], ["no", "No", n.no], ["noreply", "No reply", n.no_reply]]
                    .map(([key, label, count]) => ({ key, label, count: Number(count) || 0, pct: asked ? Math.round(((Number(count) || 0) * 100) / asked) : 0 }));
            },
            // A share in per cent for a progress bar (0 when there is no plan), never above 100.
            evtPct(part, whole) { const w = Number(whole); return w > 0 ? Math.min(100, Math.round((Number(part) || 0) * 100 / w)) : 0; },
            evtDaySessions(d) { return ((this.evtSelected && this.evtSelected.sessions) || []).filter((s) => s.event_day_pk === d.event_day_pk); },
            // A day with nothing of its own (no venue, note or session) is a chip; the others are listed with their sessions.
            evtDayPlain(d) { return !d.location_name && !d.notes && this.evtDaySessions(d).length === 0; },
            get evtAttendanceStarted() { return !!(this.evtSelected && this.evtSelected.start_date <= today()); },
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
                    || this.evtVenueForm.show || this.evtTypeForm.show || this.evtCollection.show || this.evtLink.show
                    || this.evtFestival.show || this.evtTypeAdd.show || (this.evrKind === "event" && (this.evrDirtyCount || 0) > 0));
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
                if (!opts.keepSection) { this.evtSection = "overview"; this.evtMoneyDetail = null; this.evtLink = newLink(); }
                try {
                    this.evtSelected = await call(`${API}/${pk}`);
                    await this.evtLoadSection(this.evtSection);
                } catch (e) { this.evtDetailError = e.message; } finally { this.evtDetailLoading = false; }
            },
            evtBack() { this.evrClose(); this.evtSelected = null; this.evtAction = newAction(); this.evtLink = newLink(); this.evtMoneyDetail = null; return this.evtLoad(); },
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
                        if (!this.evrEvent || this.evrKind !== "event" || this.evrPk !== pk) await this.evrOpen(pk, "event");
                    }
                } catch (e) { this.evtDetailError = e.message; }
            },
            // The register is on screen only on this tab's Attendance section (event-register.js host hook).
            _evtRegisterShown() { return this.activeTab === "evtEvents" && this.evtSection === "attendance"; },
            _afterEventAttendanceSaved() { return null; },

            // ── Create / edit ──
            evtOpenCreate() {
                const f = newEventForm();
                const own = (this.evtRef && this.evtRef.own_organizers) || [];
                const def = (this.evtRef && this.evtRef.default_organizer) || own[0] || null;
                if (def) { f.organizer_pk = def.organization_pk; f.organizer_name = def.organization_name; }
                else f.error = "You have no organization of your own that can organize an event.";
                f.show = true;
                this.evtForm = f;
                this.evtEnsureVenues();
                if (def) this.evtLoadSubScopes(def.organization_pk);
            },
            // §20.5.2 + §22: what the Money section offers for the organizer - the year sub-scopes to pick and, for a finance
            // administrator, the global scopes a new one may go under, the current year and the receiving accounts (one call).
            async evtLoadSubScopes(orgPk) {
                this.evtSubScopes = []; this.evtMoneyOptions = null;
                if (!orgPk || !this.canManageEvents) return;
                try {
                    const o = await call(`${API}/money-options?organization_pk=${encodeURIComponent(orgPk)}`);
                    this.evtMoneyOptions = o; this.evtSubScopes = o.sub_scopes;
                    const f = this.evtForm;
                    if (f.show && f.mode === "create" && o.accounts.length && !f.pranami_account_pk) f.pranami_account_pk = o.accounts[0].financial_account_pk;
                } catch (e) { this.evtSubScopes = []; this.evtMoneyOptions = null; }
            },
            get evtCanMakeSubScope() { const o = this.evtMoneyOptions; return !!(o && o.finance_admin && !o.year_problem); },
            get evtCanSetPranami() { const o = this.evtMoneyOptions; return !!(o && o.can_set_pranami && o.accounts.length); },
            // The name the new year sub-scope will get: the chosen global scope's (else the programme type's) + the year, e.g. "Rasa 2026-27".
            get evtNewSubScopeName() {
                const o = this.evtMoneyOptions, f = this.evtForm;
                if (!o) return "";
                const g = o.global_scopes.find((x) => x.financial_scope_pk === f.global_scope_pk);
                const base = g ? g.scope_name : (this.evtFormType ? this.evtFormType.programme_type_name : "the programme");
                return `${base} ${o.year_code || ""}`.trim();
            },
            evtFormSubScopesNeeded() { if (this.evtForm.organizer_pk && !this.evtMoneyOptions) this.evtLoadSubScopes(this.evtForm.organizer_pk); },
            // ── The four-card form (owner 17-12-2026): the Pranami is a choice in the Money card; a fixed one opens registration ──
            evtSetPranami(fixed) {
                const f = this.evtForm;
                f.registration_needs_payment = !!fixed;
                if (fixed) f.registration_open = true;                       // members pay the Pranami when they register (§20.4)
            },
            evtRegistrationToggled() { if (!this.evtForm.registration_open) this.evtForm.registration_needs_payment = false; },
            // What publishing will need, shown beside the Save button; it never blocks the draft (the server checks again on Publish).
            get evtChecklist() {
                const f = this.evtForm;
                const money = f.financial_scope_pk === NEW_SCOPE ? "to be made now" : (f.financial_scope_pk ? "chosen" : "");
                const items = [
                    { label: "Type and name", ok: !!(f.programme_type_pk && f.event_name.trim()) },
                    { label: "Dates", ok: !!f.start_date },
                    { label: "Venue", ok: !!f.venue_choice && !this.evtVenueMissing, note: "needed to publish" },
                ];
                if (f.mode === "create") {
                    items.push({ label: "Money", ok: !!money, optional: true, note: money || "not set (optional)" });
                    if (f.registration_needs_payment) {
                        const now = this.evtCanSetPranami && amountOrNull(f.pranami_amount) && f.financial_scope_pk;
                        items.push({ label: "Pranami", ok: !!now, optional: true, note: now ? `Rs. ${f.pranami_amount}` : "set on the event's page later" });
                    }
                }
                return items;
            },
            // Only someone with more than one organization of their own picks among them; nobody names another organization.
            evtOrganizerPicked() {
                const o = this.evtFormOrganizer;
                this.evtForm.organizer_name = o ? o.organization_name : "";
                if (this.evtForm.venue_choice === "own" && !this.evtOwnPremises) this.evtForm.venue_choice = "";
                Object.assign(this.evtForm, { financial_scope_pk: "", global_scope_pk: "", pranami_account_pk: "" });   // the money belongs to the organizer
                this.evtLoadSubScopes(this.evtForm.organizer_pk);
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
                    planned_income: e.planned_income || "", planned_spending: e.planned_spending || "",
                });
                Object.assign(f, { organizer_pk: e.organizer_organization_pk, organizer_name: e.organizer_name, type_prev: e.programme_type_pk });
                // The venue choice the stored venue stands for (§21).
                const vo = e.location_organization_pk;
                if (vo && this.evtFixedVenues.some((v) => v.organization_pk === vo)) f.venue_choice = e.event_location_pk;
                else if (vo && vo === e.organizer_organization_pk) f.venue_choice = "own";
                else if (vo) {
                    f.venue_choice = "sakha";
                    f.venue_sakha.selected = { organization_pk: vo, organization_name: e.location_name, address: e.location_address };
                    f.venue_sakha.query = e.location_name;
                } else if (e.event_location_pk) f.venue_choice = "other";
                this.evtForm = f;
                this.evtEnsureVenues();
            },
            evtCancelForm() { this.evtForm = newEventForm(); },
            // Choosing a type: "+ Add a new type" opens the popup (§21); otherwise the type's name becomes the event name unless the
            // user has typed their own, and the organizer stays one of their own organizations the type allows (§18).
            evtFormTypeChanged() {
                const f = this.evtForm;
                if (f.programme_type_pk === ADD_TYPE) { f.programme_type_pk = f.type_prev; this.evtTypeAdd = Object.assign(newTypeAdd(), { show: true }); return; }
                f.type_prev = f.programme_type_pk;
                const t = this.evtFormType;
                if (t && (!f.event_name.trim() || f.event_name === f.name_auto)) { f.event_name = t.programme_type_name; f.name_auto = t.programme_type_name; }
                if (f.mode === "create" && t && !this.evtOwnOrganizers.some((o) => o.organization_pk === f.organizer_pk)) {
                    const first = this.evtOwnOrganizers[0];
                    f.organizer_pk = first ? first.organization_pk : "";
                    this.evtOrganizerPicked();
                }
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
                    event_name: f.event_name, description: f.description || null, ...this.evtVenueBody(),
                    festival_calendar_date_pk: f.festival_calendar_date_pk || null, participant_type_codes: f.participant_type_codes,
                    registration_open: f.registration_open, registration_closes_on: f.registration_closes_on || null,
                    registration_needs_payment: f.registration_needs_payment,
                    planned_income: amountOrNull(f.planned_income), planned_spending: amountOrNull(f.planned_spending),
                };
                if (f.mode === "create" && f.financial_scope_pk === NEW_SCOPE) {
                    body.create_sub_scope = true;
                    if (f.global_scope_pk) body.global_scope_pk = f.global_scope_pk;
                } else if (f.mode === "create" && f.financial_scope_pk) body.financial_scope_pk = f.financial_scope_pk;
                // §22: the fixed Pranami, set in the same save by a finance administrator (else afterwards on the event's page)
                if (f.mode === "create" && f.registration_open && f.registration_needs_payment && this.evtCanSetPranami && amountOrNull(f.pranami_amount)) {
                    body.pranami_amount = amountOrNull(f.pranami_amount); body.pranami_account_pk = f.pranami_account_pk || null;
                }
                if (f.mode === "create" || f.draft) {
                    Object.assign(body, { programme_type_pk: f.programme_type_pk, start_date: f.start_date, end_date: f.end_date || null });
                    if (f.organizer_pk) body.organizer_organization_pk = f.organizer_pk;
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
                this.evtMoreOpen = false;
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
            // The Pranami head goes INTO the event's year sub-scope (§20.5), so the event must name one first.
            get evtCanSetUpCollection() {
                const e = this.evtSelected;
                return !!(e && e.can_manage && this.canConfigureFinance && !(e.collection && e.collection.finance_head_pk) && e.money && e.money.scope);
            },
            get evtNumbers() { return (this.evtSelected && this.evtSelected.numbers) || null; },
            get evtMoney() { return (this.evtSelected && this.evtSelected.money) || null; },
            // planned minus actual, shown only when a plan is set
            evtLeft(planned, actual) { return planned === null || planned === undefined || planned === "" ? null : Number(planned) - Number(actual || 0); },

            // ── Where the event's money is kept (§20.5.2-3) ──
            async evtOpenLink() {
                const e = this.evtSelected;
                this.evtLink = { ...newLink(), show: true, financial_scope_pk: e.money && e.money.scope ? e.money.scope.financial_scope_pk : "" };
                await this.evtLoadSubScopes(e.organizer_organization_pk);
            },
            async evtSaveLink() {
                const f = this.evtLink;
                if (!f.financial_scope_pk) { f.error = "Choose the year's sub-scope."; return; }
                f.saving = true; f.error = "";
                try {
                    this.evtSelected = await send("PUT", `${API}/${this.evtSelected.event_pk}/finance-link`, { financial_scope_pk: f.financial_scope_pk });
                    this.evtLink = newLink(); this.evtMoneyDetail = null;
                    this._evtNote("The event's money is kept in the chosen sub-scope.");
                } catch (e) { f.error = e.message; } finally { f.saving = false; }
            },
            // "See the details" (§20.5.5): the money head by head, with the entries behind each.
            async evtToggleMoneyDetail() {
                if (this.evtMoneyDetail) { this.evtMoneyDetail = null; return; }
                this.evtMoneyLoading = true;
                try { this.evtMoneyDetail = await call(`${API}/${this.evtSelected.event_pk}/money`); }
                catch (e) { this.evtDetailError = e.message; } finally { this.evtMoneyLoading = false; }
            },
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

            // The venue part of the event's body (§21): a listed place or a standing venue by its pk, premises by the organization.
            evtVenueBody() {
                const f = this.evtForm, c = f.venue_choice;
                if (c === "own") return { event_location_pk: null, venue_organization_pk: f.organizer_pk };
                if (c === "sakha") return { event_location_pk: null, venue_organization_pk: f.venue_sakha.selected ? f.venue_sakha.selected.organization_pk : null };
                if (c === "other") return { event_location_pk: f.event_location_pk || null };
                return { event_location_pk: c || null };
            },
            evtVenueChoiceChanged() {
                const f = this.evtForm;
                if (f.venue_choice !== "other") f.event_location_pk = "";
                if (f.venue_choice !== "sakha") f.venue_sakha = { query: "", results: [], selected: null, _timer: null };
            },
            // "Another Sakha": every Sakha with a premises address, searched by name (NSS-wide).
            evtSakhaVenueInput() {
                const v = this.evtForm.venue_sakha;
                v.selected = null; clearTimeout(v._timer);
                if (v.query.trim().length < 2) { v.results = []; return; }
                v._timer = setTimeout(async () => {
                    try { v.results = await call(`${API}/venue-sakhas?q=${encodeURIComponent(v.query.trim())}`); } catch (e) { v.results = []; }
                }, 250);
            },
            evtSakhaVenuePick(org) { const v = this.evtForm.venue_sakha; v.selected = org; v.query = org.organization_name; v.results = []; },

            // ── A new programme type from the dropdown (§21): the name only, NSS-wide, anyone who creates events ──
            async evtSaveTypeAdd() {
                const a = this.evtTypeAdd;
                a.saving = true; a.error = "";
                try {
                    const t = await send("POST", `${API}/programme-types/quick`, { programme_type_name: a.name.trim() });
                    await this.evtLoadRef();
                    this.evtTypeAdd = newTypeAdd();
                    if (this.evtForm.show) { this.evtForm.programme_type_pk = t.programme_type_pk; this.evtFormTypeChanged(); }
                } catch (e) { a.error = e.message; } finally { a.saving = false; }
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
                    if (this.evtForm.show && !f.pk) { this.evtForm.venue_choice = "other"; this.evtForm.event_location_pk = v.event_location_pk; }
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
                    default_festival_master_pk: t.default_festival_master_pk || "" });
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
                    default_festival_master_pk: f.default_festival_master_pk || null, allowed_organizer_type_codes: f.levels };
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
