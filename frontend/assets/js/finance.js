/**
 * Finance admin screens (Tier 12) — mixed into `adminPanel()` (admin.js), which
 * owns the sidebar, the tab state and the /admin entry guard.
 *
 * Four tabs share this one mixin (prefix `fin`):
 *   finOverview      summary dashboard (totals, pending work, per-fund balances, per-category totals)
 *   finStructure     financial years, financial scopes and the funds of a scope
 *   finTransactions  the unified transaction list/detail with receipt + payment evidence
 *   finTransfers     transfers between two financial scopes
 *
 * Authorization is the server's (api/routers/finance.py): FINANCE_VIEW reads,
 * FINANCE_MANAGE records / edits / submits, FINANCE_APPROVE approves / posts /
 * executes / cancels / opens and closes — all bounded by admin scope on the
 * financial scope's organization. This file only HIDES controls the API would
 * refuse (canManageFinance / canApproveFinance, and the lifecycle buttons come
 * from the server's own table via GET /finance/reference, so they can never
 * drift from it) and shows the server's message verbatim (NSS.extractError /
 * NSS.errorMessage) for everything else.
 *
 * Money arrives as decimal strings and is shown with NSS.formatMoney. Payment
 * methods (UPI, cash, ...) are master data served by /finance/reference.
 * Every loader captures a sequence number and discards its response when the
 * user has since moved on (stale-response guard), like assets-property.js.
 */
(function () {
    "use strict";

    const BASE = "/api/v1/finance";
    const JSON_HEADERS = { "Content-Type": "application/json" };
    const MONEY_RE = /^\d+(\.\d{1,2})?$/;
    // finance_contribution.FUND_HOLDING_GLOBAL_SCOPE_TYPES (parity-tested): the year-less scope types that still hold funds themselves.
    const FUND_HOLDING_GLOBAL_SCOPE_TYPES = ["ORGANIZATION"];

    const blank = (v) => {
        const t = (v == null ? "" : String(v)).trim();
        return t === "" ? null : t;
    };
    const isoToday = () => {
        const d = new Date();
        return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
    };
    const emptyPicker = (extra) => ({ query: "", results: [], searching: false, selected: null, ...(extra || {}) });

    // Verbs for the lifecycle buttons, keyed by the TARGET status.
    const STEP_VERBS = {
        OPEN: "Open year", CLOSING: "Start closing", CLOSED: "Close",
        ACTIVE: "Activate", INACTIVE: "Deactivate",
        PENDING_APPROVAL: "Submit for approval", APPROVED: "Approve", REJECTED: "Reject",
        POSTED: "Post", SETTLED: "Mark settled", CANCELLED: "Cancel",
        ISSUED: "Issue receipt", INITIATED: "Initiate payment", COMPLETED: "Mark completed", EXECUTED: "Execute",
    };

    // Route segment of an entity's collection when it is not simply "<entity>s".
    const PLURAL = { year: "years", payment_request: "payment-requests" };

    const newTx = () => ({ show: false, saving: false, error: "", entity: "", pk: "", label: "", target: "", remarks: "", remarksRequired: false });
    const newYearForm = () => ({ show: false, saving: false, error: "", start_year: "" });
    const newScopeForm = () => ({
        show: false, saving: false, error: "", scope_name: "", scope_type: "ORGANIZATION",
        organization: emptyPicker(), financial_year_pk: "", parent_scope_pk: "",
        spans_years: false,          // FIN-BR-069: a GLOBAL scope (e.g. Rasa) has no year; its year sub-scopes go under it
    });
    const newScopeEdit = () => ({ show: false, saving: false, error: "", name: "" });
    const newFundForm = () => ({
        show: false, saving: false, error: "", fund_name: "", fund_type: "GENERAL",
        financial_scope_pk: "",      // the Funds tab picks the scope here; inside a scope's detail it is that scope
        is_restricted: false, restriction_purpose: "", organization: emptyPicker({ typeCodes: NSS.SAKHA_LIKE_ORG_TYPES }),
    });
    const newFundEdit = () => ({ pk: "", saving: false, error: "", name: "", purpose: "" });
    // One bill supporting a spend (owner 2026-11-17): the record, plus an optional https link; no file upload yet.
    const newBillForm = () => ({ show: false, saving: false, error: "", vendor_name: "", bill_number: "", bill_date: "", amount: "", document_url: "", description: "" });
    const newTxnForm = () => ({
        show: false, mode: "create", pk: "", saving: false, error: "",
        financial_year_pk: "", financial_scope_pk: "", fund_master_pk: "", sakha_pk: "", transaction_type: "INCOME",
        finance_head_pk: "", amount: "", transaction_date: "", description: "", sangha_sevi_id: "", member: emptyPicker(),   // member = the picker box (finMemberInput, finance-setup.js)
    });
    const newReceiptForm = () => ({
        show: false, saving: false, error: "", receipt_date: "", amount: "", received_from: "",
        payment_method_code: "", instrument_reference: "",
    });
    // The Bye-Law disbursement panel (Kendra / central Mahila money): one panel for payments AND transfers.
    const newAuth = () => ({
        show: false, saving: false, error: "", kind: "", pk: "", title: "", state: null,
        form: { resolution_reference: "", resolution_date: "", scheme_description: "", purpose_code: "",
                parichalak_consulted: false, president_order_reference: "", president_order_date: "" },
    });
    const newPaymentForm = () => ({
        show: false, saving: false, error: "", payment_date: "", amount: "", paid_to: "",
        payment_method_code: "", instrument_reference: "",
    });
    const newTransferForm = () => ({
        show: false, saving: false, error: "", financial_year_pk: "", source_scope_pk: "", destination_scope_pk: "",
        source_fund_pk: "", destination_fund_pk: "", amount: "", transfer_date: "", purpose: "",
    });

    function financeMixin() {
        return {
            // ── Permissions (the live /auth/me payload) ────────────────
            _finPerms() {
                return (this.currentUser || NSSAuth.getCachedUser() || {}).permissions || [];
            },
            get canViewFinance() {
                const p = this._finPerms();
                return p.includes("FINANCE_VIEW") || p.includes("FINANCE_MANAGE") || p.includes("FINANCE_APPROVE") || p.includes("FINANCE_CONFIGURE");
            },
            // Heads, contributions, events, receiving accounts and the Treasurer's limits (it approves nothing).
            get canConfigureFinance() {
                return this._finPerms().includes("FINANCE_CONFIGURE");
            },
            get canManageFinance() {
                const p = this._finPerms();
                return p.includes("FINANCE_MANAGE") || p.includes("FINANCE_APPROVE");
            },
            // Scopes and funds are set up by a finance ADMINISTRATOR only (owner 2026-11-22); the server decides (finRef.finance_admin) and enforces it.
            get canAdministerFinance() {
                return this.canManageFinance && !!(this.finRef && this.finRef.finance_admin);
            },
            get canApproveFinance() {
                return this._finPerms().includes("FINANCE_APPROVE");
            },

            // ── Reference data (pick-lists + the server's lifecycle table) ──
            finRef: null,
            finNotice: "",
            finTx: newTx(),          // the one lifecycle dialog (remarks) shared by every entity
            finAuth: newAuth(),

            async finLoadRef() {
                if (this.finRef) return;
                try {
                    this.finRef = await this._finGet("/reference");
                } catch { /* non-fatal: the pick-lists stay empty and the next open retries */ }
            },
            // The Kendra's own procedures (annual budget, Sinking Fund dues) are shown only to someone whose admin scope reaches the Kendra (finRef.kendra_side).
            get finKendraSide() { return !!(this.finRef && this.finRef.kendra_side); },
            // The central Mahila Sangha {organization_pk, organization_name} when the caller's scope reaches it (owner 2026-12-09): its annual budget and audit
            // are shown to them, and a user who reaches no other Sangha has it chosen and locked in the forms (finSetupScopeOrg, finance-setup.js).
            get finMahilaOrg() { return (this.finRef && this.finRef.mahila_organization) || null; },
            get finPaymentMethods() { return (this.finRef && this.finRef.payment_methods) || []; },
            get finFundTypes() { return (this.finRef && this.finRef.fund_types) || []; },
            get finScopeTypes() { return (this.finRef && this.finRef.scope_types) || []; },
            get finTxnTypes() { return (this.finRef && this.finRef.transaction_types) || []; },
            get finStatuses() { return (this.finRef && this.finRef.statuses) || {}; },
            // Permitted purposes for the body that governs the open payment / transfer (KENDRA_* or MAHILA_* codes).
            get finAuthPurposes() {
                const basis = this.finAuth.state && this.finAuth.state.bye_law_basis;
                const all = (this.finRef && this.finRef.disbursement_purposes) || [];
                return basis ? all.filter((p) => p.code.startsWith(basis + "_")) : [];
            },
            get finAuthEditable() {
                const st = this.finAuth.state;
                return !!st && st.applies && !(st.authority && st.authority.treasurer_signed_at)
                    && ["DRAFT", "PENDING_APPROVAL", "APPROVED"].includes(st.status) && this.canManageFinance;
            },
            get finAuthCanCountersign() {
                const st = this.finAuth.state;
                return !!st && st.applies && !!st.authority && !!st.authority.treasurer_signed_at
                    && !st.authority.secretary_signed_at && this.canManageFinance;
            },

            finLabel(status) { return NSS.financeStatusLabel(status); },
            finBadge(status) { return NSS.financeStatusBadgeClass(status); },
            finMoney(v) { return NSS.formatMoney(v); },
            finCode(code) { return NSS.codeLabel(code); },
            // A transaction's purpose: the finance head's name (customizable per Sangha), else the snapshot code of its head.
            finHeadLabel(row) { return (row && (row.finance_head_name || NSS.codeLabel(row.transaction_category))) || ""; },

            // ── Small request helpers ─────────────────────────────────
            async _finGet(path, params) {
                const qs = params ? "?" + new URLSearchParams(Object.entries(params).filter(([, v]) => v !== "" && v != null)) : "";
                const res = await NSSAuth.apiFetch(BASE + path + qs);
                if (!res.ok) throw new Error(await NSS.extractError(res));
                return res.json();
            },
            async _finSend(method, path, body) {
                const res = await NSSAuth.apiFetch(BASE + path, {
                    method, headers: JSON_HEADERS, body: body === undefined ? undefined : JSON.stringify(body),
                });
                if (!res.ok) { const e = new Error(await NSS.extractError(res)); e.status = res.status; throw e; }      // callers may react to a 409
                return res.status === 204 ? null : res.json();
            },
            _finNote(text) {
                this.finNotice = text;
                clearTimeout(this._finNoticeTimer);
                this._finNoticeTimer = setTimeout(() => { this.finNotice = ""; }, 6000);
            },
            _finMoneyOk(value, label) {
                if (!MONEY_RE.test(String(value || "").trim()) || Number(value) <= 0) {
                    return `${label} must be a positive amount with at most two decimals.`;
                }
                return "";
            },

            // ── Lifecycle buttons from the server's own table ─────────
            // entity: year | scope | fund | transaction | receipt | payment | transfer
            finActions(entity, status) {
                if (!this.finRef) return [];
                return (this.finRef.transitions[entity] || [])
                    .filter((t) => t.from === status)
                    .filter((t) => (t.permission === "FINANCE_APPROVE" ? this.canApproveFinance
                        : (t.permission === "FINANCE_CONFIGURE" ? this.canConfigureFinance : this.canManageFinance)))
                    // A Sakha's entries are approved by its Treasurer / President from their own page, never from this button.
                    .filter((t) => !(entity === "transaction" && t.to === "APPROVED" && this.finApproval && this.finApproval.applies))
                    .map((t) => ({ to: t.to, label: STEP_VERBS[t.to] || NSS.codeLabel(t.to), remarks: t.remarks, danger: ["REJECTED", "CANCELLED", "CLOSED", "INACTIVE"].includes(t.to) }));
            },

            finAskTransition(entity, pk, label, action) {
                this.finTx = {
                    ...newTx(), show: true, entity, pk, label, target: action.to,
                    remarksRequired: !!action.remarks, verb: action.label,
                };
            },
            finCancelTransition() { this.finTx = newTx(); },

            async finConfirmTransition() {
                const t = this.finTx;
                if (t.remarksRequired && !blank(t.remarks)) {
                    t.error = "Please give a reason (remarks).";
                    return;
                }
                t.saving = true; t.error = "";
                try {
                    const done = await this._finSend("POST", `/${PLURAL[t.entity] || t.entity + "s"}/${t.pk}/transition`,
                        { status: t.target, remarks: blank(t.remarks) });
                    // A year that opens or closes moves the scopes still in use (and so their funds) on to the open year, by itself.
                    const moved = done && done.carried_over
                        ? ` ${done.carried_over.scopes} scope(s) and their ${done.carried_over.funds} fund(s) moved on to ${done.carried_over.to_year_code}.` : "";
                    const note = `${t.label}: ${NSS.financeStatusLabel(t.target)}.${moved}`;
                    this.finTx = newTx();
                    this._finNote(note);
                    await this._finReloadAfter(t.entity);
                } catch (err) {
                    t.error = err.message || "The change was refused.";
                } finally {
                    t.saving = false;
                }
            },

            async _finReloadAfter(entity) {
                if (entity === "head" || entity === "account") { await this.finSetupReload(); return; }
                if (entity === "payment_request") { await this.finReqReload(); return; }
                if (entity === "year") { await this.finLoadYears(); if (this.activeTab === "finOverview") await this.finLoadSummary(); return; }
                if (entity === "fund" && this.activeTab === "finFunds") { await this.finFundsReload(); return; }      // finance-funds.js
                if (entity === "scope" || entity === "fund") {
                    await this.finLoadScopes({ silent: true });
                    if (this.finScope) await this.finReloadScope();
                    return;
                }
                if (entity === "transfer") { await this.finLoadTransfers({ silent: true }); if (this.finTransfer) await this.finReloadTransfer(); return; }
                await this.finLoadTxns({ silent: true });                         // transaction / receipt / payment
                if (this.finTxn) await this.finReloadTxn();
            },

            // ── Bye-Law disbursement authority (Kendra / central Mahila money) ──
            // kind: payment | transfer. The server decides whether the controls apply to this record's level.
            async finAuthOpen(kind, pk, title) {
                this.finAuth = { ...newAuth(), show: true, kind, pk, title };
                await this.finAuthReload();
            },
            async finAuthReload() {
                const a = this.finAuth;
                try {
                    a.state = await this._finGet(`/${a.kind}s/${a.pk}/authority`);
                    const cur = a.state.authority;
                    if (cur) {
                        a.form = {
                            resolution_reference: cur.resolution_reference, resolution_date: cur.resolution_date,
                            scheme_description: cur.scheme_description, purpose_code: cur.purpose_code,
                            parichalak_consulted: !!cur.parichalak_consulted,
                            president_order_reference: cur.president_order_reference || "",
                            president_order_date: cur.president_order_date || "",
                        };
                    }
                    a.error = "";
                } catch (err) {
                    a.error = err.message || "Could not load the Bye-Law authority.";
                }
            },
            finAuthClose() { this.finAuth = newAuth(); },
            async finAuthSave() {
                const a = this.finAuth, f = a.form;
                if (blank(f.resolution_reference) === null || !f.resolution_date || blank(f.scheme_description) === null || !f.purpose_code) {
                    a.error = "Give the Governing Body resolution (reference, date), the scheme and the purpose.";
                    return;
                }
                a.saving = true; a.error = "";
                try {
                    a.state = await this._finSend("PUT", `/${a.kind}s/${a.pk}/authority`, {
                        resolution_reference: f.resolution_reference.trim(), resolution_date: f.resolution_date,
                        scheme_description: f.scheme_description.trim(), purpose_code: f.purpose_code,
                        parichalak_consulted: !!f.parichalak_consulted,
                        president_order_reference: blank(f.president_order_reference), president_order_date: f.president_order_date || null,
                    });
                    this._finNote("Bye-Law authority recorded.");
                } catch (err) {
                    a.error = err.message || "Could not record the authority.";
                } finally {
                    a.saving = false;
                }
            },
            async finAuthCountersign() {
                const a = this.finAuth;
                a.saving = true; a.error = "";
                try {
                    a.state = await this._finSend("POST", `/${a.kind}s/${a.pk}/countersign`);
                    this._finNote("Countersigned. Funds are operated jointly by the Treasurer and the Secretary.");
                    await this._finReloadAfter(a.kind);
                } catch (err) {
                    a.error = err.message || "Could not countersign.";
                } finally {
                    a.saving = false;
                }
            },

            // ── Tab entry ─────────────────────────────────────────────
            async finEnterTab(tab) {
                if (tab) this.activeTab = tab;
                this.finNotice = "";
                this.finTx = newTx();
                this.finAuth = newAuth();
                await Promise.all([this.finLoadRef(), this.finLoadYears()]);          // the year strip is on every Finance section
                if (this.activeTab === "finOverview") {
                    await this.finLoadYears();
                    await this.finLoadSummary();
                } else if (this.activeTab === "finStructure") {
                    this.finScope = null; this.finScopeForm = newScopeForm(); this.finYearForm = newYearForm();
                    await Promise.all([this.finLoadYears(), this.finLoadScopes()]);
                    await this.finClosingsLoad();                    // finance-closing.js: Sangha by Sangha
                } else if (this.activeTab === "finFunds") {
                    await this.finFundsEnter();                      // finance-funds.js
                } else if (this.activeTab === "finBudget") {
                    await this.finBudgetEnter();                     // finance-budget.js
                } else if (this.activeTab === "finRules") {
                    await this.finRulesEnter();                      // finance-rules.js
                } else if (this.activeTab === "finAudit") {
                    await this.finAuditEnter();                      // finance-audit.js
                } else if (this.activeTab === "finSinking") {
                    await this.finSinkingEnter();                    // finance-sinking.js
                } else if (this.activeTab === "finTransactions") {
                    this.finTxn = null; this.finTxnForm = newTxnForm();
                    if (!this._finTxnYearChosen) { this.finTxnYear = this.finActiveYearPk; this._finTxnYearChosen = true; }           // the active year first; "All years" is one click away
                    await Promise.all([this.finLoadYears(), this.finLoadScopeOptions(), this.finLoadTxns()]);
                } else if (this.activeTab === "finTransfers") {
                    this.finTransfer = null; this.finTransferForm = newTransferForm();
                    if (!this._finTransferYearChosen) { this.finTransferYear = this.finActiveYearPk; this._finTransferYearChosen = true; }
                    await Promise.all([this.finLoadYears(), this.finLoadScopeOptions(), this.finLoadTransfers()]);
                } else if (this.activeTab === "finSetup") {
                    await this.finSetupEnter();                      // finance-setup.js
                } else if (this.activeTab === "finCollections") {
                    await this.finReqEnter();                        // finance-setup.js
                }
            },

            // Live refresh hooks (LIVE_REFRESH_CONFIG in admin.js)
            finLiveBusy() {
                return [this.finYearForm, this.finScopeForm, this.finScopeEdit, this.finFundForm, this.finTxnForm,
                    this.finReceiptForm, this.finPaymentForm, this.finTransferForm, this.finTx, this.finAuth, this.finBillForm]
                    .some((f) => f && (f.show || f.saving)) || !!this.finFundEdit.pk
                    || this.finSetupBusy() || this.finReqBusy() || this.finBudgetBusy() || this.finAuditBusy() || this.finRulesBusy() || this.finSinkingBusy();
            },
            async finLiveReload() {
                const tab = this.activeTab;
                if (!["finOverview", "finStructure", "finTransactions", "finTransfers"].includes(tab)) await this.finLoadYears();      // the strip (the others reload them below)
                if (tab === "finOverview") { await this.finLoadYears(); await this.finLoadSummary({ silent: true }); }
                else if (tab === "finStructure") {
                    await this.finLoadYears();
                    if (this.finScope) await this.finReloadScope(); else await this.finLoadScopes({ silent: true });
                    await this.finClosingsLoad({ silent: true });
                } else if (tab === "finFunds") {
                    await this.finFundsReload();
                } else if (tab === "finBudget") {
                    await this.finBudgetReload();
                } else if (tab === "finRules") {
                    await this.finRulesReload();
                } else if (tab === "finAudit") {
                    await this.finAuditReload();
                } else if (tab === "finSinking") {
                    await this.finSinkingReload();
                } else if (tab === "finTransactions") {
                    if (this.finTxn) await this.finReloadTxn(); else await this.finLoadTxns({ silent: true });
                } else if (tab === "finTransfers") {
                    if (this.finTransfer) await this.finReloadTransfer(); else await this.finLoadTransfers({ silent: true });
                } else if (tab === "finSetup") {
                    await this.finSetupReload();
                } else if (tab === "finCollections") {
                    await this.finReqReload();
                }
            },

            // ═════════════════════════════════════════════════════════
            // Years
            // ═════════════════════════════════════════════════════════
            finYears: [], finYearsError: "", finYearForm: newYearForm(),
            get finOpenYears() { return this.finYears.filter((y) => y.status === "OPEN"); },

            finYearsLoaded: false,
            async finLoadYears() {
                try {
                    this.finYears = (await this._finGet("/years")).items;
                    this.finYearsError = "";
                    this.finYearsLoaded = true;
                } catch (err) {
                    this.finYearsError = err.message || "Failed to load financial years.";
                }
            },
            // The financial year strip shown at the top of EVERY Finance section (owner 2026-11-23: "display this status at every finance section"): the
            // current year with its status and what that means, then the other years that are not CLOSED yet (the next one Planned, or one Closing). Closed
            // years are history and stay out of the strip. The current year is the one being worked: the OPEN one, else the one CLOSING, else the earliest
            // PLANNED, else (everything closed) the latest.
            get finCurrentYear() {
                const start = (y) => Number(String(y.year_code).slice(0, 4));
                const pick = (status, latest) => this.finYears.filter((y) => y.status === status).sort((a, b) => (latest ? start(b) - start(a) : start(a) - start(b)))[0];
                return pick("OPEN", true) || pick("CLOSING", true) || pick("PLANNED", false) || [...this.finYears].sort((a, b) => start(b) - start(a))[0] || null;
            },
            // Incoming and outgoing money is listed for the ACTIVE financial year first (owner 2026-11-25: "all the incoming and outgoing transactions should only
            // be the active FY"); the year filter still offers "All years" and the closed ones, because looking back is how audit works.
            get finActiveYearPk() { const y = this.finCurrentYear; return y ? y.financial_year_pk : ""; },
            get finOtherLiveYears() {
                const current = this.finCurrentYear;
                return this.finYears.filter((y) => y.status !== "CLOSED" && (!current || y.financial_year_pk !== current.financial_year_pk))
                    .sort((a, b) => Number(String(a.year_code).slice(0, 4)) - Number(String(b.year_code).slice(0, 4)));
            },
            finDate(date) { return date ? NSS.formatDate(date) : "-"; },
            // Wherever a record is CREATED the financial year is the CURRENT one, chosen for the user and not changeable (owner 2026-11-23: "pre-select the
            // current with no option to change"): a transaction or a transfer needs an OPEN year, so it is the open one; a scope and a budget take the current
            // year while it is not CLOSED. The lists and the summary keep their year filters: looking back at closed years is how audit works.
            get finEntryYear() { const y = this.finCurrentYear; return y && y.status === "OPEN" ? y : null; },
            get finScopeYear() { const y = this.finCurrentYear; return y && y.status !== "CLOSED" ? y : null; },
            // FIN-BR-069: a year sub-scope goes under a GLOBAL scope (no year) of the same Sangha.
            get finScopeParentOptions() {
                const f = this.finScopeForm;
                const org = this.finSetupScopeOrg ? this.finSetupScopeOrg.organization_pk : (f.organization.selected ? f.organization.selected.organization_pk : null);
                return this.finScopeOptions.filter((s) => !s.financial_year_pk && (s.organization_pk || null) === (org || null));
            },
            finYearLabel(year, none) { return year ? `${year.year_code} (${NSS.financeStatusLabel(year.status)})` : (none || "No financial year"); },
            finYearLabelFor(pk) { return this.finYearLabel(this.finYears.find((y) => y.financial_year_pk === pk), "-"); },
            finYearMeaning(status) { return NSS.FINANCE_YEAR_STATUS_MEANING[status] || ""; },
            // The latest financial year (by start). A new year is created only when it is CLOSED (owner 2026-11-23), and only the very next one; the server
            // enforces both (finance.py::check_next_year), the page just offers what it will accept.
            get finLatestYear() {
                return this.finYears.reduce((best, y) => (!best || Number(String(y.year_code).slice(0, 4)) > Number(String(best.year_code).slice(0, 4)) ? y : best), null);
            },
            // The dropdown: the NEXT financial year, alone - the one after the latest, or the current one when none exists yet (a year runs 1 April - 31 March);
            // nothing at all while the latest year is not CLOSED (finYearBlockedBy says which).
            get finYearChoices() {
                const latest = this.finLatestYear;
                if (latest && latest.status !== "CLOSED") return [];
                const now = new Date();
                const currentStart = now.getMonth() >= 3 ? now.getFullYear() : now.getFullYear() - 1;
                const next = latest ? Number(String(latest.year_code).slice(0, 4)) + 1 : currentStart;
                return next <= 2100 ? [{ value: String(next), label: `${next}-${String(next + 1).slice(2)}` }] : [];
            },
            get finYearBlockedBy() { const latest = this.finLatestYear; return latest && latest.status !== "CLOSED" ? latest : null; },
            finOpenYearForm() {
                const first = this.finYearChoices[0];
                this.finYearForm = { ...newYearForm(), show: true, start_year: first ? first.value : "" };
            },
            async finSubmitYear() {
                const f = this.finYearForm;
                const y = Number(f.start_year);
                if (!Number.isInteger(y) || y < 2000 || y > 2100) { f.error = "Enter a starting year between 2000 and 2100."; return; }
                f.saving = true; f.error = "";
                try {
                    const created = await this._finSend("POST", "/years", { start_year: y });
                    this.finYearForm = newYearForm();
                    this._finNote(`Financial year ${created.year_code} created (Planned). Open it to start recording.`);
                    await this.finLoadYears();
                } catch (err) {
                    f.error = err.message || "Could not create the financial year.";
                } finally {
                    f.saving = false;
                }
            },

            // ═════════════════════════════════════════════════════════
            // Summary
            // ═════════════════════════════════════════════════════════
            finSummary: null, finSummaryError: "", finSummaryLoading: false,
            finSumYear: "", finSumScope: "", _finSumSeq: 0,

            async finLoadSummary(opts = {}) {
                const seq = ++this._finSumSeq;
                if (!opts.silent) { this.finSummaryLoading = true; this.finSummaryError = ""; }
                try {
                    if (!this.finScopeOptions.length) await this.finLoadScopeOptions();
                    const data = await this._finGet("/summary", { financial_year_pk: this.finSumYear, financial_scope_pk: this.finSumScope });
                    if (seq !== this._finSumSeq) return;
                    this.finSummary = data;
                    if (!this.finSumYear && data.financial_year_pk) this.finSumYear = data.financial_year_pk;
                } catch (err) {
                    if (seq !== this._finSumSeq || opts.silent) return;
                    this.finSummary = null;
                    this.finSummaryError = err.message || "Failed to load the summary.";
                } finally {
                    if (seq === this._finSumSeq) this.finSummaryLoading = false;
                }
            },
            finSummaryChanged() { return this.finLoadSummary(); },
            get finPending() {
                return this.finSummary ? this.finSummary.pending_transactions + this.finSummary.pending_transfers : 0;
            },

            // ═════════════════════════════════════════════════════════
            // Scopes (+ funds of the open scope)
            // ═════════════════════════════════════════════════════════
            finScopes: [], finScopesTotal: 0, finScopesPage: 1, finScopesPageSize: 20,
            finScopeQ: "", finScopeTypeFilter: "", finScopeStatusFilter: "",
            finScopesLoading: false, finScopesError: "", _finScopeSeq: 0,
            finScopeForm: newScopeForm(), finScopeEdit: newScopeEdit(),
            finScope: null, finScopeDetailError: "",
            finFunds: [], finFundsError: "", finFundForm: newFundForm(), finFundEdit: newFundEdit(),
            // Every ACTIVE scope, for the pick-lists of the transaction / transfer forms and the summary.
            finScopeOptions: [], finFundOptions: {},          // scope_pk -> [ACTIVE funds]

            get finScopesTotalPages() { return Math.max(1, Math.ceil(this.finScopesTotal / this.finScopesPageSize)); },

            // Owner 19-12-2026 - the page's copy of finance_contribution.global_scope_fund_problem (parity-tested): a GLOBAL scope (no year, no parent)
            // holds no funds - they go in its year sub-scopes - except the Sangha's general ORGANIZATION scope, and no scope that has sub-scopes.
            finScopeIsGlobal(s) { return !!s && !s.financial_year_pk && !s.parent_scope_pk; },
            finScopeHoldsFunds(s) {
                if (!s || Number(s.sub_scope_count || 0) > 0) return false;
                return !(this.finScopeIsGlobal(s) && !FUND_HOLDING_GLOBAL_SCOPE_TYPES.includes(s.scope_type));
            },
            // The Years & Scopes list as a tree (the server already orders each global scope's year sub-scopes right under it): a sub-scope row is
            // indented, and a global scope's sub-scopes fold away with its arrow.
            finScopeCollapsed: {},
            finToggleScopeGroup(pk) { this.finScopeCollapsed = { ...this.finScopeCollapsed, [pk]: !this.finScopeCollapsed[pk] }; },
            get finScopeRows() {
                const shown = new Set(this.finScopes.map((s) => s.financial_scope_pk));
                return this.finScopes
                    .filter((s) => !(s.parent_scope_pk && shown.has(s.parent_scope_pk) && this.finScopeCollapsed[s.parent_scope_pk]))
                    .map((s) => ({ ...s, _child: !!s.parent_scope_pk, _orphan: !!s.parent_scope_pk && !shown.has(s.parent_scope_pk) }));
            },
            // A scope's name in a pick-list: a year sub-scope shows under which global scope it sits.
            finScopeOptionLabel(s) {
                const base = s.scope_code + " — " + s.scope_name + (s.status === "DRAFT" ? " (draft)" : "");
                return s.parent_scope_pk ? "   └ " + base : base;
            },

            async finLoadScopeOptions() {
                try {
                    this.finScopeOptions = (await this._finGet("/scopes", { status: "ACTIVE", page_size: 100 })).items;
                } catch { /* the pick-lists stay empty */ }
            },
            async finFundsFor(scopePk) {
                if (!scopePk) return [];
                if (!this.finFundOptions[scopePk]) {
                    try {
                        const items = (await this._finGet("/funds", { financial_scope_pk: scopePk, status: "ACTIVE", page_size: 100 })).items;
                        this.finFundOptions = { ...this.finFundOptions, [scopePk]: items };
                    } catch { return []; }
                }
                return this.finFundOptions[scopePk];
            },

            async finLoadScopes(opts = {}) {
                const seq = ++this._finScopeSeq;
                if (!opts.silent) { this.finScopesLoading = true; this.finScopesError = ""; }
                try {
                    const data = await this._finGet("/scopes", {
                        q: this.finScopeQ.trim(), scope_type: this.finScopeTypeFilter, status: this.finScopeStatusFilter,
                        page: this.finScopesPage, page_size: this.finScopesPageSize,
                    });
                    if (seq !== this._finScopeSeq) return;
                    this.finScopes = data.items; this.finScopesTotal = data.total;
                } catch (err) {
                    if (seq !== this._finScopeSeq || opts.silent) return;
                    this.finScopes = []; this.finScopesTotal = 0;
                    this.finScopesError = err.message || "Failed to load financial scopes.";
                } finally {
                    if (seq === this._finScopeSeq) this.finScopesLoading = false;
                }
            },
            finApplyScopeFilters() { this.finScopesPage = 1; return this.finLoadScopes(); },
            finClearScopeFilters() { this.finScopeQ = ""; this.finScopeTypeFilter = ""; this.finScopeStatusFilter = ""; return this.finApplyScopeFilters(); },
            finScopesPageBy(d) { this.finScopesPage = Math.min(Math.max(1, this.finScopesPage + d), this.finScopesTotalPages); return this.finLoadScopes(); },

            // A Sakha admin's admin scope names exactly one Sangha (finSetupScopeOrg, finance-setup.js): it is chosen for them and cannot be changed.
            _finOwnOrgPicker(extra) {
                const own = this.finSetupScopeOrg;
                return own ? { ...emptyPicker(extra), selected: own, query: own.organization_name } : emptyPicker(extra);
            },
            finOpenScopeForm() {
                this.finScope = null;
                this.finScopeForm = { ...newScopeForm(), show: true, organization: this._finOwnOrgPicker(),
                                      financial_year_pk: this.finScopeYear ? this.finScopeYear.financial_year_pk : "" };       // the current year, locked
                this.finLoadScopeOptions();          // the global scopes a year sub-scope may go under (FIN-BR-069)
            },
            async finSubmitScope() {
                const f = this.finScopeForm;
                if (!blank(f.scope_name)) { f.error = "The scope name is required."; return; }
                if (f.scope_type === "ORGANIZATION" && !f.organization.selected) { f.error = "An organization scope must name its organization."; return; }
                f.saving = true; f.error = "";
                try {
                    const body = {
                        // No code is sent: the server makes it from the Sangha's code and the name. Created ACTIVE (the same permission does both).
                        scope_name: f.scope_name.trim(), scope_type: f.scope_type, activate: true,
                        organization_pk: this.finSetupScopeOrg ? this.finSetupScopeOrg.organization_pk : (f.organization.selected ? f.organization.selected.organization_pk : null),
                        // FIN-BR-069: a global scope spans years (no year, no parent); any other scope is the current year's, and with a
                        // parent it is that global scope's year sub-scope (e.g. Rasa 2026 under Rasa).
                        financial_year_pk: f.spans_years ? null : (f.financial_year_pk || null),
                        parent_scope_pk: f.spans_years ? null : (f.parent_scope_pk || null),
                    };
                    const created = await this._finSend("POST", "/scopes", body);
                    this.finScopeForm = newScopeForm();
                    this._finNote(`Scope ${created.scope_code} created and active.`);
                    this.finFundOptions = {};
                    await Promise.all([this.finLoadScopes({ silent: true }), this.finLoadScopeOptions()]);
                    await this.finOpenScope(created.financial_scope_pk);
                } catch (err) {
                    f.error = err.message || "Could not create the scope.";
                } finally {
                    f.saving = false;
                }
            },

            async finOpenScope(pk) {
                this.finScopeDetailError = ""; this.finFundForm = newFundForm(); this.finFundEdit = newFundEdit(); this.finScopeEdit = newScopeEdit();
                try {
                    this.finScope = await this._finGet(`/scopes/${pk}`);
                    await this.finLoadFunds();
                } catch (err) {
                    this.finScope = null;
                    this.finScopesError = err.message || "Could not open the scope.";
                }
            },
            async finReloadScope() {
                if (!this.finScope) return;
                try {
                    this.finScope = await this._finGet(`/scopes/${this.finScope.financial_scope_pk}`);
                    await this.finLoadFunds();
                } catch (err) {
                    this.finScope = null;                      // gone / out of scope
                    await this.finLoadScopes({ silent: true });
                }
            },
            finBackToScopes() { this.finScope = null; this.finFunds = []; return this.finLoadScopes({ silent: true }); },

            finStartScopeEdit() { this.finScopeEdit = { ...newScopeEdit(), show: true, name: this.finScope.scope_name }; },
            async finSaveScopeEdit() {
                const e = this.finScopeEdit;
                if (!blank(e.name)) { e.error = "The name cannot be blank."; return; }
                e.saving = true; e.error = "";
                try {
                    this.finScope = await this._finSend("PATCH", `/scopes/${this.finScope.financial_scope_pk}`, { scope_name: e.name.trim() });
                    this.finScopeEdit = newScopeEdit();
                    this.finFundOptions = {};
                    await Promise.all([this.finLoadScopes({ silent: true }), this.finLoadScopeOptions()]);
                } catch (err) {
                    e.error = err.message || "Could not save the scope.";
                } finally {
                    e.saving = false;
                }
            },

            // Funds of the open scope
            async finLoadFunds() {
                if (!this.finScope) return;
                try {
                    this.finFunds = (await this._finGet("/funds", { financial_scope_pk: this.finScope.financial_scope_pk, page_size: 100 })).items;
                    this.finFundsError = "";
                } catch (err) {
                    this.finFundsError = err.message || "Failed to load funds.";
                }
            },
            get finFundNeedsSakha() { return this.finFundForm.fund_type === "SINKING_FUND"; },
            finOpenFundForm() { this.finFundForm = { ...newFundForm(), show: true, organization: this._finOwnOrgPicker({ typeCodes: NSS.SAKHA_LIKE_ORG_TYPES }) }; },
            async finSubmitFund() {
                const f = this.finFundForm;
                if (!blank(f.fund_name)) { f.error = "The fund name is required."; return; }
                if (f.is_restricted && !blank(f.restriction_purpose)) { f.error = "A restricted fund must state its purpose."; return; }
                if (this.finFundNeedsSakha && !f.organization.selected) { f.error = "A Sinking Fund must name its Sakha."; return; }
                const scopePk = f.financial_scope_pk || (this.finScope && this.finScope.financial_scope_pk);
                if (!scopePk) { f.error = "Choose the financial scope this fund belongs to."; return; }
                f.saving = true; f.error = "";
                try {
                    const created = await this._finSend("POST", "/funds", {
                        // No code is sent: the server makes it from the Sangha's code and the fund type's code (EKM-GEN).
                        fund_name: f.fund_name.trim(), fund_type: f.fund_type,
                        financial_scope_pk: scopePk, is_restricted: f.is_restricted,
                        restriction_purpose: f.is_restricted ? f.restriction_purpose.trim() : null,
                        organization_pk: f.organization.selected ? f.organization.selected.organization_pk : null,
                        activate: true,                      // active at once when its scope is active (the server decides)
                    });
                    this.finFundForm = newFundForm();
                    this._finNote(created.status === "ACTIVE" ? `Fund ${created.fund_code} created and active.`
                        : `Fund ${created.fund_code} created as a draft: its scope is not active yet.`);
                    this.finFundOptions = {};
                    await this._finReloadAfter("fund");
                } catch (err) {
                    f.error = err.message || "Could not create the fund.";
                } finally {
                    f.saving = false;
                }
            },
            finStartFundEdit(fund) {
                this.finFundEdit = { pk: fund.fund_master_pk, saving: false, error: "", name: fund.fund_name, purpose: fund.restriction_purpose || "", restricted: fund.is_restricted };
            },
            async finSaveFundEdit() {
                const e = this.finFundEdit;
                if (!blank(e.name)) { e.error = "The name cannot be blank."; return; }
                if (e.restricted && !blank(e.purpose)) { e.error = "A restricted fund must state its purpose."; return; }
                e.saving = true; e.error = "";
                try {
                    await this._finSend("PATCH", `/funds/${e.pk}`, { fund_name: e.name.trim(), restriction_purpose: e.restricted ? e.purpose.trim() : null });
                    this.finFundEdit = newFundEdit();
                    this.finFundOptions = {};
                    if (this.activeTab === "finFunds") await this.finFundsReload(); else await this.finLoadFunds();
                } catch (err) {
                    e.error = err.message || "Could not save the fund.";
                } finally {
                    e.saving = false;
                }
            },

            // ═════════════════════════════════════════════════════════
            // Transactions (+ receipts / payments)
            // ═════════════════════════════════════════════════════════
            finTxns: [], finTxnsTotal: 0, finTxnsPage: 1, finTxnsPageSize: 20,
            finTxnQ: "", finTxnYear: "", finTxnScope: "", finTxnTypeFilter: "", finTxnStatusFilter: "", finTxnFrom: "", finTxnTo: "",
            finTxnsLoading: false, finTxnsError: "", _finTxnSeq: 0,
            finTxnForm: newTxnForm(), finTxn: null, finTxnDetailError: "",
            // Sakha approval chain + bills of the open entry (GET /transactions/{pk}/approval and /bills)
            finApproval: null, finBills: { items: [], total_amount: "0", count: 0 }, finBillForm: newBillForm(),
            finReceipts: [], finPayments: [], finEvidenceError: "",
            finReceiptForm: newReceiptForm(), finPaymentForm: newPaymentForm(),
            finTxnFormFunds: [],
            finTxnFormHeads: [],     // ACTIVE heads the chosen scope's organization owns (GET /finance/heads?for_scope_pk=)

            get finTxnsTotalPages() { return Math.max(1, Math.ceil(this.finTxnsTotal / this.finTxnsPageSize)); },
            // Heads valid for the chosen type: an INCOME entry takes an income head, an EXPENSE an expense head, an ADJUSTMENT either.
            get finHeadChoices() {
                const t = this.finTxnForm.transaction_type;
                return t === "ADJUSTMENT" ? this.finTxnFormHeads : this.finTxnFormHeads.filter((h) => h.direction === t);
            },
            // How much of the open transaction is not yet covered by receipts / payments.
            get finReceiptRemaining() {
                if (!this.finTxn) return 0;
                const live = this.finReceipts.filter((r) => r.status !== "CANCELLED").reduce((s, r) => s + Number(r.amount), 0);
                return Math.max(0, Number(this.finTxn.amount) - live);
            },
            get finPaymentRemaining() {
                if (!this.finTxn) return 0;
                const live = this.finPayments.filter((p) => p.status !== "CANCELLED").reduce((s, p) => s + Number(p.amount), 0);
                return Math.max(0, Number(this.finTxn.amount) - live);
            },
            get finCanReceipt() {
                return !!this.finTxn && this.canManageFinance && this.finTxn.transaction_type === "INCOME"
                    && ["POSTED", "SETTLED"].includes(this.finTxn.status) && this.finReceiptRemaining > 0;
            },
            // Receipts and payments are switched off - and the person told why - once the transaction's year is closing or closed, or is no longer the active one
            // (owner 2026-11-25: "if the FY is closing or closed, the payment option will be disabled, with information to the user"). A Sangha that has closed
            // its own books for the year is told by the server when the button is used.
            get finTxnYearPause() {
                const t = this.finTxn;
                const y = t ? this.finYears.find((x) => x.financial_year_pk === t.financial_year_pk) : null;
                if (!y) return "";
                const word = { PLANNED: "not open yet", CLOSING: "closing", CLOSED: "closed" }[y.status];
                if (word) return `Financial year ${y.year_code} is ${word}: new receipts and payments are paused. They resume in the next financial year.`;
                if (this.finActiveYearPk && y.financial_year_pk !== this.finActiveYearPk) return `Financial year ${y.year_code} is no longer the active year: new receipts and payments are made in the active year only.`;
                return "";
            },
            get finCanPayment() {
                return !!this.finTxn && this.canManageFinance && this.finTxn.transaction_type === "EXPENSE"
                    && ["APPROVED", "POSTED", "SETTLED"].includes(this.finTxn.status) && this.finPaymentRemaining > 0;
            },

            async finLoadTxns(opts = {}) {
                const seq = ++this._finTxnSeq;
                if (!opts.silent) { this.finTxnsLoading = true; this.finTxnsError = ""; }
                try {
                    const data = await this._finGet("/transactions", {
                        q: this.finTxnQ.trim(), financial_year_pk: this.finTxnYear, financial_scope_pk: this.finTxnScope,
                        transaction_type: this.finTxnTypeFilter, status: this.finTxnStatusFilter,
                        date_from: this.finTxnFrom, date_to: this.finTxnTo,
                        page: this.finTxnsPage, page_size: this.finTxnsPageSize,
                    });
                    if (seq !== this._finTxnSeq) return;
                    this.finTxns = data.items; this.finTxnsTotal = data.total;
                } catch (err) {
                    if (seq !== this._finTxnSeq || opts.silent) return;
                    this.finTxns = []; this.finTxnsTotal = 0;
                    this.finTxnsError = err.message || "Failed to load transactions.";
                } finally {
                    if (seq === this._finTxnSeq) this.finTxnsLoading = false;
                }
            },
            finApplyTxnFilters() { this.finTxnsPage = 1; return this.finLoadTxns(); },
            finClearTxnFilters() {
                this.finTxnQ = ""; this.finTxnYear = this.finActiveYearPk; this.finTxnScope = ""; this.finTxnTypeFilter = "";
                this.finTxnStatusFilter = ""; this.finTxnFrom = ""; this.finTxnTo = "";
                return this.finApplyTxnFilters();
            },
            finTxnsPageBy(d) { this.finTxnsPage = Math.min(Math.max(1, this.finTxnsPage + d), this.finTxnsTotalPages); return this.finLoadTxns(); },

            // Create / edit
            async finOpenTxnForm(txn) {
                this.finTxn = txn ? this.finTxn : null;
                const open = this.finOpenYears;
                const f = { ...newTxnForm(), show: true };
                if (txn) {
                    Object.assign(f, {
                        mode: "edit", pk: txn.financial_transaction_pk, financial_year_pk: txn.financial_year_pk,
                        financial_scope_pk: txn.financial_scope_pk, fund_master_pk: txn.fund_master_pk || "",
                        transaction_type: txn.transaction_type, finance_head_pk: txn.finance_head_pk || "",
                        amount: String(txn.amount), transaction_date: txn.transaction_date, description: txn.description || "",
                        sangha_sevi_id: txn.sangha_sevi_id || "",
                        member: txn.sangha_sevi_id
                            ? { ...emptyPicker(), query: `${txn.person_name || ""} (${txn.sangha_sevi_id})`.trim(), selected: { sangha_sevi_id: txn.sangha_sevi_id } }
                            : emptyPicker(),
                    });
                } else if (this.finEntryYear) {
                    f.financial_year_pk = this.finEntryYear.financial_year_pk;          // the current year, locked
                    f.transaction_date = this._finClampDate(this.finEntryYear);
                }
                this.finTxnForm = f;
                await this.finTxnFormScopeChanged(true);
                this.finTxnFundChanged();                                             // an edited entry on a Sinking Fund shows its Sakha
            },
            _finClampDate(year) {
                const t = isoToday();
                return t < year.start_date ? year.start_date : t > year.end_date ? year.end_date : t;
            },
            finTxnFormYearChanged() {
                const y = this.finYears.find((x) => x.financial_year_pk === this.finTxnForm.financial_year_pk);
                if (y) this.finTxnForm.transaction_date = this._finClampDate(y);
            },
            async finTxnFormScopeChanged(keepFund) {
                if (!keepFund) { this.finTxnForm.fund_master_pk = ""; this.finTxnForm.finance_head_pk = ""; }
                const scope = this.finTxnForm.financial_scope_pk;
                this.finTxnFormFunds = await this.finFundsFor(scope);
                this.finTxnFormHeads = [];
                if (!scope) return;
                try {
                    this.finTxnFormHeads = (await this._finGet("/heads", { for_scope_pk: scope, page_size: 200 })).items;
                } catch { /* the head list stays empty; the server explains on save */ }
            },
            // An expense from a SINKING FUND is always on behalf of one Sakha (owner 2026-11-24: "adding expense should have the Sakha name, mandatory"): the
            // Sakha field is offered for an expense in a scope that holds Sinking Funds, choosing a Sakha narrows the funds to that Sakha's Sinking Fund, and
            // choosing a Sinking Fund fills the Sakha in. The server holds the same line (a Sinking Fund always names its Sakha, finance.py::_check_head).
            get finTxnSakhaChoices() {
                const seen = new Map();
                for (const f of this.finTxnFormFunds) if (f.fund_type === "SINKING_FUND" && f.organization_pk) seen.set(f.organization_pk, f.organization_name || f.organization_pk);
                return [...seen].map(([pk, name]) => ({ organization_pk: pk, organization_name: name })).sort((a, b) => a.organization_name.localeCompare(b.organization_name));
            },
            get finTxnNeedsSakha() { return this.finTxnForm.transaction_type === "EXPENSE" && this.finTxnSakhaChoices.length > 0; },
            get finTxnFundChoices() {
                const sakha = this.finTxnForm.sakha_pk;
                return sakha ? this.finTxnFormFunds.filter((f) => f.fund_type === "SINKING_FUND" && f.organization_pk === sakha) : this.finTxnFormFunds;
            },
            get finTxnFundIsSinking() {
                const fund = this.finTxnFormFunds.find((f) => f.fund_master_pk === this.finTxnForm.fund_master_pk);
                return !!fund && fund.fund_type === "SINKING_FUND";
            },
            finTxnSakhaChanged() {
                const f = this.finTxnForm;
                f.fund_master_pk = "";
                const funds = this.finTxnFundChoices;
                if (f.sakha_pk && funds.length === 1) f.fund_master_pk = funds[0].fund_master_pk;       // the Sakha has one Sinking Fund here: that is the fund
            },
            finTxnFundChanged() {
                const f = this.finTxnForm;
                const fund = this.finTxnFormFunds.find((x) => x.fund_master_pk === f.fund_master_pk);
                if (fund) f.sakha_pk = fund.fund_type === "SINKING_FUND" ? fund.organization_pk : "";       // no fund chosen yet: the Sakha stays as chosen
            },
            finTxnFormTypeChanged() {
                if (this.finTxnForm.transaction_type !== "EXPENSE" && !this.finTxnFundIsSinking) this.finTxnForm.sakha_pk = "";
                if (!this.finHeadChoices.some((h) => h.finance_head_pk === this.finTxnForm.finance_head_pk)) this.finTxnForm.finance_head_pk = "";
            },
            async finSubmitTxn() {
                const f = this.finTxnForm;
                if (!f.financial_year_pk || !f.financial_scope_pk) { f.error = "Choose the financial year and scope."; return; }
                if (!f.finance_head_pk) { f.error = "Choose the finance head (what this money is for)."; return; }
                if (this.finTxnFundIsSinking && !f.sakha_pk) { f.error = "Choose the Sakha this expense is for (required for a Sinking Fund)."; return; }
                if (f.sakha_pk && !this.finTxnFundIsSinking) { f.error = "Choose the Sinking Fund of that Sakha, or clear the Sakha."; return; }
                const bad = this._finMoneyOk(f.amount, "Amount");
                if (bad) { f.error = bad; return; }
                if (!f.transaction_date) { f.error = "Choose the transaction date."; return; }
                if (f.member.query.trim() && !f.sangha_sevi_id) { f.error = "Choose the member from the list that appears as you type, or clear the member box."; return; }
                f.saving = true; f.error = "";
                try {
                    const body = {
                        financial_year_pk: f.financial_year_pk, financial_scope_pk: f.financial_scope_pk,
                        fund_master_pk: f.fund_master_pk || null, transaction_type: f.transaction_type,
                        finance_head_pk: f.finance_head_pk, amount: f.amount.trim(),
                        transaction_date: f.transaction_date, description: blank(f.description),
                        // The member this money is from; it shows up in that member's own Pranami tab.
                        sangha_sevi_id: blank(f.sangha_sevi_id),
                    };
                    const saved = f.mode === "edit"
                        ? await this._finSend("PATCH", `/transactions/${f.pk}`, body)
                        : await this._finSend("POST", "/transactions", body);
                    this.finTxnForm = newTxnForm();
                    this._finNote(f.mode === "edit" ? `Transaction ${saved.transaction_reference} updated.` : `Transaction ${saved.transaction_reference} recorded as a draft.`);
                    await this.finLoadTxns({ silent: true });
                    await this.finOpenTxn(saved.financial_transaction_pk);
                } catch (err) {
                    f.error = err.message || "Could not save the transaction.";
                } finally {
                    f.saving = false;
                }
            },

            // Detail
            async finOpenTxn(pk) {
                this.finTxnDetailError = ""; this.finReceiptForm = newReceiptForm(); this.finPaymentForm = newPaymentForm(); this.finBillForm = newBillForm();
                try {
                    this.finTxn = await this._finGet(`/transactions/${pk}`);
                    await this._finLoadEvidence();
                } catch (err) {
                    this.finTxn = null;
                    this.finTxnsError = err.message || "Could not open the transaction.";
                }
            },
            async finReloadTxn() {
                if (!this.finTxn) return;
                try {
                    this.finTxn = await this._finGet(`/transactions/${this.finTxn.financial_transaction_pk}`);
                    await this._finLoadEvidence();
                } catch {
                    this.finTxn = null;                       // gone / out of scope
                    await this.finLoadTxns({ silent: true });
                }
            },
            async _finLoadEvidence() {
                const pk = this.finTxn.financial_transaction_pk;
                try {
                    if (this.finTxn.transaction_type === "INCOME") {
                        this.finReceipts = (await this._finGet("/receipts", { financial_transaction_pk: pk, page_size: 100 })).items;
                        this.finPayments = [];
                    } else if (this.finTxn.transaction_type === "EXPENSE") {
                        this.finPayments = (await this._finGet("/payments", { financial_transaction_pk: pk, page_size: 100 })).items;
                        this.finReceipts = [];
                    } else {
                        this.finReceipts = []; this.finPayments = [];
                    }
                    this.finEvidenceError = "";
                } catch (err) {
                    this.finEvidenceError = err.message || "Failed to load receipts / payments.";
                }
                try {
                    this.finApproval = await this._finGet(`/transactions/${pk}/approval`);
                    this.finBills = this.finTxn.transaction_type === "EXPENSE"
                        ? await this._finGet(`/transactions/${pk}/bills`) : { items: [], total_amount: "0", count: 0 };
                } catch { this.finApproval = null; this.finBills = { items: [], total_amount: "0", count: 0 }; }
            },

            // ── Approval status + bills (Sakha chain, owner 2026-11-17) ───────────
            get finBillsEditable() {
                return !!this.finTxn && this.canManageFinance && this.finTxn.transaction_type === "EXPENSE" && this.finTxn.status === "DRAFT";
            },
            // "Treasurer approves alone up to ₹5,000" / "Treasurer, then President" / "No approval needed".
            finApprovalRule() {
                const a = this.finApproval;
                if (!a || !a.applies) return "";
                if (a.requires === "NONE") return "No approval needed: income on this head posts when it is submitted.";
                if (a.requires === "TREASURER") return `The Treasurer approves this alone (it is within the limit of ${NSS.formatMoney(a.limit)}).`;
                // The seats come from the organization's rule (a Sakha's Treasurer then President, the Kendra's Treasurer then Secretary ...);
                // who sits in them is Governance's, and so is who acts for an empty one.
                const chain = ((a.rule_seats && a.rule_seats.length) ? a.rule_seats : ["TREASURER", "PRESIDENT"]).map((c) => NSS.codeLabel(c)).join(", then the ");
                return a.limit != null
                    ? `Above the Treasurer's limit of ${NSS.formatMoney(a.limit)}: approval is needed from the ${chain}, in that order.`
                    : `Approval is needed from the ${chain}, in that order.`;
            },
            finApprovalStepText(st) {
                const who = NSS.codeLabel(st.position_code);
                const cover = st.cover_reason === "ACTING_COVER" ? " (acting on behalf)" : "";
                return `${who}${cover} ${st.decision === "APPROVED" ? "approved" : "rejected"} — ${st.decided_by_name || ""}`;
            },
            finOpenBillForm() { this.finBillForm = { ...newBillForm(), show: true, bill_date: this.finTxn.transaction_date }; },
            finCancelBillForm() { this.finBillForm = newBillForm(); },
            async finSubmitBill() {
                const f = this.finBillForm;
                if (!blank(f.vendor_name)) { f.error = "Who issued the bill?"; return; }
                const bad = this._finMoneyOk(f.amount, "Bill amount");
                if (bad) { f.error = bad; return; }
                if (!f.bill_date) { f.error = "Choose the bill date."; return; }
                if (blank(f.document_url) && !/^https:\/\//i.test(f.document_url.trim())) { f.error = "The link must start with https://"; return; }
                f.saving = true; f.error = "";
                try {
                    await this._finSend("POST", `/transactions/${this.finTxn.financial_transaction_pk}/bills`, {
                        vendor_name: f.vendor_name.trim(), bill_number: blank(f.bill_number), bill_date: f.bill_date,
                        amount: f.amount.trim(), document_url: blank(f.document_url), description: blank(f.description),
                    });
                    this.finBillForm = newBillForm();
                    this._finNote("Bill added.");
                    await this.finReloadTxn();
                } catch (err) {
                    f.error = err.message || "Could not add the bill.";
                } finally {
                    f.saving = false;
                }
            },
            async finRemoveBill(b) {
                try {
                    await this._finSend("DELETE", `/transactions/${this.finTxn.financial_transaction_pk}/bills/${b.finance_transaction_bill_pk}`);
                    this._finNote("Bill removed.");
                    await this.finReloadTxn();
                } catch (err) {
                    this.finEvidenceError = err.message || "Could not remove the bill.";
                }
            },
            finBillSafeUrl(url) { return typeof url === "string" && /^https:\/\//i.test(url) ? url : ""; },
            finBackToTxns() { this.finTxn = null; return this.finLoadTxns({ silent: true }); },

            // A receipt as a PDF with the NSS logo (GET /finance/receipts/{pk}/pdf): an issued receipt, or a cancelled one (stamped).
            async finDownloadReceipt(r) {
                this.finEvidenceError = "";
                try {
                    await NSS.downloadFile(`${BASE}/receipts/${r.financial_receipt_pk}/pdf`, `NSS-Receipt-${r.receipt_number}.pdf`);
                } catch (err) {
                    this.finEvidenceError = err.message || "Could not download the receipt.";
                }
            },

            // Receipts
            finOpenReceiptForm() {
                const defaultMethod = (this.finPaymentMethods.find((m) => m.code === "UPI") || {}).code || "";
                this.finReceiptForm = {
                    ...newReceiptForm(), show: true, receipt_date: this.finTxn.transaction_date,
                    amount: this.finReceiptRemaining.toFixed(2), payment_method_code: defaultMethod,
                };
            },
            async finSubmitReceipt() {
                const f = this.finReceiptForm;
                const bad = this._finMoneyOk(f.amount, "Amount");
                if (bad) { f.error = bad; return; }
                if (!f.receipt_date) { f.error = "Choose the receipt date."; return; }
                f.saving = true; f.error = "";
                try {
                    const r = await this._finSend("POST", `/transactions/${this.finTxn.financial_transaction_pk}/receipts`, {
                        receipt_date: f.receipt_date, amount: f.amount.trim(), received_from: blank(f.received_from),
                        payment_method_code: f.payment_method_code || null, instrument_reference: blank(f.instrument_reference),
                    });
                    this.finReceiptForm = newReceiptForm();
                    this._finNote(`Receipt ${r.receipt_number} drafted. Issue it to make it official.`);
                    await this.finReloadTxn();
                } catch (err) {
                    f.error = err.message || "Could not draft the receipt.";
                } finally {
                    f.saving = false;
                }
            },

            // Payments
            finOpenPaymentForm() {
                const defaultMethod = (this.finPaymentMethods.find((m) => m.code === "UPI") || {}).code || "";
                this.finPaymentForm = {
                    ...newPaymentForm(), show: true, payment_date: this.finTxn.transaction_date,
                    amount: this.finPaymentRemaining.toFixed(2), payment_method_code: defaultMethod,
                };
            },
            async finSubmitPayment() {
                const f = this.finPaymentForm;
                const bad = this._finMoneyOk(f.amount, "Amount");
                if (bad) { f.error = bad; return; }
                if (!f.payment_date) { f.error = "Choose the payment date."; return; }
                f.saving = true; f.error = "";
                try {
                    const p = await this._finSend("POST", `/transactions/${this.finTxn.financial_transaction_pk}/payments`, {
                        payment_date: f.payment_date, amount: f.amount.trim(), paid_to: blank(f.paid_to),
                        payment_method_code: f.payment_method_code || null, instrument_reference: blank(f.instrument_reference),
                    });
                    this.finPaymentForm = newPaymentForm();
                    this._finNote(`Payment ${p.payment_reference} drafted. It needs approval before it is initiated.`);
                    await this.finReloadTxn();
                } catch (err) {
                    f.error = err.message || "Could not draft the payment.";
                } finally {
                    f.saving = false;
                }
            },

            // ═════════════════════════════════════════════════════════
            // Transfers
            // ═════════════════════════════════════════════════════════
            finTransfers: [], finTransfersTotal: 0, finTransfersPage: 1, finTransfersPageSize: 20,
            finTransferQ: "", finTransferYear: "", finTransferScope: "", finTransferStatusFilter: "",
            finTransfersLoading: false, finTransfersError: "", _finTransferSeq: 0,
            finTransferForm: newTransferForm(), finTransfer: null,
            finTransferSourceFunds: [], finTransferDestFunds: [],

            get finTransfersTotalPages() { return Math.max(1, Math.ceil(this.finTransfersTotal / this.finTransfersPageSize)); },

            async finLoadTransfers(opts = {}) {
                const seq = ++this._finTransferSeq;
                if (!opts.silent) { this.finTransfersLoading = true; this.finTransfersError = ""; }
                try {
                    const data = await this._finGet("/transfers", {
                        q: this.finTransferQ.trim(), financial_year_pk: this.finTransferYear, financial_scope_pk: this.finTransferScope,
                        status: this.finTransferStatusFilter, page: this.finTransfersPage, page_size: this.finTransfersPageSize,
                    });
                    if (seq !== this._finTransferSeq) return;
                    this.finTransfers = data.items; this.finTransfersTotal = data.total;
                } catch (err) {
                    if (seq !== this._finTransferSeq || opts.silent) return;
                    this.finTransfers = []; this.finTransfersTotal = 0;
                    this.finTransfersError = err.message || "Failed to load transfers.";
                } finally {
                    if (seq === this._finTransferSeq) this.finTransfersLoading = false;
                }
            },
            finApplyTransferFilters() { this.finTransfersPage = 1; return this.finLoadTransfers(); },
            finClearTransferFilters() {
                this.finTransferQ = ""; this.finTransferYear = this.finActiveYearPk; this.finTransferScope = ""; this.finTransferStatusFilter = "";
                return this.finApplyTransferFilters();
            },
            finTransfersPageBy(d) { this.finTransfersPage = Math.min(Math.max(1, this.finTransfersPage + d), this.finTransfersTotalPages); return this.finLoadTransfers(); },

            finOpenTransferForm() {
                this.finTransfer = null;
                const f = { ...newTransferForm(), show: true };
                if (this.finEntryYear) { f.financial_year_pk = this.finEntryYear.financial_year_pk; f.transfer_date = this._finClampDate(this.finEntryYear); }    // the current year, locked
                this.finTransferForm = f; this.finTransferSourceFunds = []; this.finTransferDestFunds = [];
            },
            finTransferFormYearChanged() {
                const y = this.finYears.find((x) => x.financial_year_pk === this.finTransferForm.financial_year_pk);
                if (y) this.finTransferForm.transfer_date = this._finClampDate(y);
            },
            async finTransferScopeChanged(side) {
                const f = this.finTransferForm;
                if (side === "source") { f.source_fund_pk = ""; this.finTransferSourceFunds = await this.finFundsFor(f.source_scope_pk); }
                else { f.destination_fund_pk = ""; this.finTransferDestFunds = await this.finFundsFor(f.destination_scope_pk); }
            },
            async finSubmitTransfer() {
                const f = this.finTransferForm;
                if (!f.financial_year_pk) { f.error = "Choose the financial year."; return; }
                if (!f.source_scope_pk || !f.destination_scope_pk) { f.error = "Choose the source and destination scopes."; return; }
                if (f.source_scope_pk === f.destination_scope_pk) { f.error = "A transfer needs two different scopes."; return; }
                const bad = this._finMoneyOk(f.amount, "Amount");
                if (bad) { f.error = bad; return; }
                if (!f.transfer_date) { f.error = "Choose the transfer date."; return; }
                if (!blank(f.purpose)) { f.error = "State the purpose of the transfer."; return; }
                f.saving = true; f.error = "";
                try {
                    const t = await this._finSend("POST", "/transfers", {
                        financial_year_pk: f.financial_year_pk, source_scope_pk: f.source_scope_pk,
                        destination_scope_pk: f.destination_scope_pk, source_fund_pk: f.source_fund_pk || null,
                        destination_fund_pk: f.destination_fund_pk || null, amount: f.amount.trim(),
                        transfer_date: f.transfer_date, purpose: f.purpose.trim(),
                    });
                    this.finTransferForm = newTransferForm();
                    this._finNote(`Transfer ${t.transfer_reference} recorded as a draft.`);
                    await this.finLoadTransfers({ silent: true });
                    await this.finOpenTransfer(t.financial_transfer_pk);
                } catch (err) {
                    f.error = err.message || "Could not save the transfer.";
                } finally {
                    f.saving = false;
                }
            },
            async finOpenTransfer(pk) {
                try {
                    this.finTransfer = await this._finGet(`/transfers/${pk}`);
                } catch (err) {
                    this.finTransfer = null;
                    this.finTransfersError = err.message || "Could not open the transfer.";
                }
            },
            async finReloadTransfer() {
                if (!this.finTransfer) return;
                try {
                    this.finTransfer = await this._finGet(`/transfers/${this.finTransfer.financial_transfer_pk}`);
                } catch {
                    this.finTransfer = null;
                    await this.finLoadTransfers({ silent: true });
                }
            },
            finBackToTransfers() { this.finTransfer = null; return this.finLoadTransfers({ silent: true }); },
        };
    }

    /**
     * Mix the Finance screens into a host Alpine component. Uses property
     * DESCRIPTORS (not spread) so getters stay live, and never overwrites a
     * property the host already owns — same contract as NSSAssetsProperty.install().
     */
    window.NSSFinance = {
        install(target) {
            const descriptors = Object.getOwnPropertyDescriptors(financeMixin());
            for (const key of Object.keys(descriptors)) {
                if (Object.prototype.hasOwnProperty.call(target, key)) continue;
                Object.defineProperty(target, key, descriptors[key]);
            }
            return target;
        },
    };
})();
