/**
 * NSS ERP - the admin console Home (owner request 2026-12-21: "a home page ... where all the information will be there"; "lets do admin").
 *
 * The admin console's landing tab: a banner with the admin's posts and roles and four key figures, the things waiting for this admin,
 * the financial year, upcoming events, an organization snapshot, the admin's own dashboards and the coming festivals. Same design as the
 * member Home (assets/css/nss-home.css) and the same pure helpers (window.NSSMemberHome: todayIso, greeting, daysUntil) - nothing twice.
 *
 * It owns NO count of its own: the waiting items are the console's existing badge counts (claimsPendingCount, changeRequestsPendingCount,
 * geoEntriesPendingCount, credsLapsedCount) and their existing loaders; the year is finance.js's finCurrentYear / finSummary. The only
 * reads it makes itself: GET /admin/dashboard-stats (the organization snapshot, the same endpoint the member dashboard's admin tiles use),
 * GET /events (the next few events in scope) and the login-only GET /foundation/festival-calendar/upcoming. Every card shows only for
 * an admin who holds the permission behind it; the server still decides everything.
 *
 * NSSAdminHome.install(target) adds the members below to adminPanel() without overwriting any it already has.
 */
(function () {
    "use strict";

    const H = () => window.NSSMemberHome;               // the shared pure helpers (member-home.js, loaded before this file)

    // One { label, count, tab, tone[, section] } per kind of thing waiting - only those this admin can act on, only above zero. Pure.
    // section: the Settings section to open (a request to close a login lives under Settings > Members of my Sakha).
    function attentionRows(c) {
        const rows = [];
        const add = (key, ok, label, count, tab, tone, section) => {
            if (ok && count > 0) rows.push(section ? { key, label, count, tab, tone, section } : { key, label, count, tab, tone });
        };
        add("claims", c.canClaims, "Registrations waiting for approval", c.claims, "claims", "amber");
        add("changes", c.canChanges, "Sakha transfer / Darshak requests", c.changes, "changeRequests", "violet");
        add("geo", c.canGeo, "New locations to approve", c.geo, "geoApprovals", "cyan");
        add("creds", c.canCreds, "Members whose credential has lapsed", c.creds, "credentials", "rose");
        add("finance", c.canFinance, "Finance entries and transfers awaiting approval", c.finance, "finTransactions", "green");
        add("closures", c.canClosures, "Requests to close a login", c.closures, "settings", "rose", "members");
        return rows;
    }

    function adminHomeMixin() {
        return {
            adh: { stats: null, statsError: "", events: [], festivals: [], loaded: false },

            // ── Banner ─────────────────────────────────────────────────────
            adhGreeting() { return H().greeting(new Date().getHours()); },
            adhFirstName() { return String((this.currentUser && this.currentUser.person_name) || "").trim().split(/\s+/)[0] || ""; },
            adhToday() {
                const iso = H().todayIso();
                return `${new Date(`${iso}T12:00:00`).toLocaleDateString("en-GB", { weekday: "long" })}, ${NSS.formatDate(iso)}`;
            },
            adhInitials() {
                const name = this.currentUser && this.currentUser.person_name;
                return name ? NSS.initials(name) : "";             // the one initials rule (nss-config.js)
            },
            // The banner's tags: every post, then every role assigned by hand - ONE rule shared with the member Home (NSSLayout.postTags).
            adhPosts() { return NSSLayout.postTags(this.currentUser); },

            // ── Needs your attention ───────────────────────────────────────
            get adhAttention() {
                return attentionRows({
                    canClaims: this.canOpenClaims, claims: this.claimsPendingCount || 0,
                    canChanges: this.canViewChangeRequests, changes: this.changeRequestsPendingCount || 0,
                    canGeo: this.canApproveGeoEntries, geo: this.geoEntriesPendingCount || 0,
                    canCreds: this.canViewCredentials, creds: this.credsLapsedCount || 0,
                    canFinance: this.canViewFinance, finance: this.canViewFinance ? (this.finPending || 0) : 0,
                    canClosures: this.canManageUsers, closures: this.closureRequestsPendingCount || 0,
                });
            },
            get adhAttentionTotal() { return this.adhAttention.reduce((s, r) => s + r.count, 0); },

            // Open a tab exactly as its sidebar item does: switch, then run that tab's own loader. A Settings row names
            // its section first (stWant, settings.js), so the tab opens on it.
            adhGo(tab, section) {
                if (section && typeof this.stWant === "function") this.stWant(section);
                this.activeTab = tab;
                const loader = this._tabLoaders()[tab];
                if (loader) loader();
                window.scrollTo({ top: 0, behavior: "smooth" });
            },

            // ── Finance ────────────────────────────────────────────────────
            adhYear() { return this.canViewFinance ? this.finCurrentYear : null; },
            adhYearMeaning() { const y = this.adhYear(); return y ? (NSS.FINANCE_YEAR_STATUS_MEANING[y.status] || "") : ""; },
            adhIncome() { return this.finSummary ? Number(this.finSummary.income_total || 0) : 0; },
            adhExpense() { return this.finSummary ? Number(this.finSummary.expense_total || 0) : 0; },
            adhNet() { return this.finSummary ? Number(this.finSummary.net || 0) : 0; },
            // Income and spending as shares of the bigger one (the two bars of the finance card).
            adhMoneyShare(v) { const max = Math.max(this.adhIncome(), this.adhExpense(), 1); return Math.round((v / max) * 100); },

            // ── Organization snapshot (GET /admin/dashboard-stats) ─────────
            adhHasStats() { return !!this.adh.stats; },
            adhStatTiles() {
                const s = this.adh.stats;
                if (!s) return [];
                const tiles = [
                    { key: "members", label: "Members", value: s.members, tone: "teal" },
                    { key: "families", label: "Families", value: s.families, tone: "rose" },
                    { key: "sakhas", label: "Sakhas", value: s.sakha_sanghas, tone: "blue" },
                    { key: "anchalika", label: "Anchalika Sanghas", value: s.anchalika_sanghas, tone: "violet" },
                    { key: "zilla", label: "Zilla Sanghas", value: s.zilla_sanghas, tone: "cyan" },
                    { key: "pc", label: "Patha Chakras", value: s.patha_chakras, tone: "orange" },
                    { key: "mahila", label: "Mahila Sanghas", value: s.mahila_sanghas, tone: "rose" },
                    { key: "renewals", label: "Renewals due", value: s.renewals_due, tone: "amber" },
                ];
                return tiles.filter((t) => t.value !== undefined && t.value !== null && (t.value > 0 || ["members", "families", "sakhas"].includes(t.key)));
            },
            adhAttendance() { const s = this.adh.stats; return s && s.attendance_pct !== null && s.attendance_pct !== undefined ? `${s.attendance_pct}%` : "—"; },

            // ── The four key figures ───────────────────────────────────────
            // Chosen by what this admin can see: what waits, then members / Sakhas / attendance (general admins), else the financial year
            // and the next event (finance- or events-only admins).
            adhKpis() {
                const k = [{ key: "wait", icon: "clock", tone: "amber", label: "Waiting for you", value: String(this.adhAttentionTotal),
                    sub: this.adhAttentionTotal ? `${this.adhAttention.length} kind${this.adhAttention.length === 1 ? "" : "s"} of item` : "Nothing is waiting", go: null }];
                const s = this.adh.stats;
                if (s) {
                    k.push({ key: "members", icon: "users", tone: "green", label: "Members", value: Number(s.members || 0).toLocaleString("en-IN"),
                        sub: `${s.families} famil${s.families === 1 ? "y" : "ies"}`, go: "memberDir" });
                    k.push({ key: "sakhas", icon: "building", tone: "blue", label: "Sakhas", value: String(s.sakha_sanghas),
                        sub: [s.anchalika_sanghas ? `${s.anchalika_sanghas} Anchalika` : "", s.zilla_sanghas ? `${s.zilla_sanghas} Zilla` : ""].filter(Boolean).join(" · ") || "In your area",
                        go: "organizations" });
                    k.push({ key: "att", icon: "check", tone: "violet", label: "Puja attendance", value: this.adhAttendance(),
                        sub: s.attendance_tracked ? "Across your Sakhas" : "Not marked yet", go: this.canViewAttendance ? "attWatchList" : null });
                    return k;
                }
                const y = this.adhYear();
                if (y) {
                    k.push({ key: "year", icon: "rupee", tone: "green", label: "Financial year", value: y.year_code, sub: NSS.financeStatusLabel(y.status), go: "finStructure" });
                    k.push({ key: "income", icon: "rupee", tone: "blue", label: "Income this year", value: NSS.formatMoney(this.adhIncome()), sub: `Spent ${NSS.formatMoney(this.adhExpense())}`, go: "finOverview" });
                }
                const e = this.adh.events[0];
                k.push({ key: "event", icon: "calendar", tone: "violet", label: "Next event", value: e ? this.adhWhen(e.start_date) : "None planned",
                    sub: e ? e.event_name : "Nothing on the calendar yet", go: this.canViewEvents ? "evtEvents" : null });
                return k.slice(0, 4);
            },
            adhKpiGo(k) { if (k.go) this.adhGo(k.go); },

            // ── Events and festivals ───────────────────────────────────────
            adhWhen(date) {
                const d = H().daysUntil(date, H().todayIso());
                return d === null ? "" : d < 0 ? "Ongoing" : d === 0 ? "Today" : d === 1 ? "Tomorrow" : `In ${d} days`;
            },
            adhDay: (d) => (d ? String(Number(String(d).slice(8, 10))) : ""),
            adhMonth: (d) => (d ? ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][Number(String(d).slice(5, 7)) - 1] || "" : ""),
            adhOpenEvent(pk) { this.adhGo("evtEvents"); this.$nextTick(() => this.evtOpen(pk)); },

            // ── Quick actions: each opens a screen this admin can use ──────
            adhQuickActions() {
                const a = [];
                const p = (this.currentUser && this.currentUser.permissions) || [];
                if (this.canOpenClaims) a.push({ key: "claims", label: "Registration approvals", tone: "amber", run: () => this.adhGo("claims") });
                if (this.hasGeneralAdminAccess) a.push({ key: "members", label: "Member Directory", tone: "teal", run: () => this.adhGo("memberDir") });
                if (p.includes("ADMIN_USER_MANAGE")) a.push({ key: "create", label: "Create person", tone: "blue", run: () => this.adhGo("create") });
                if (this.canViewEvents) a.push({ key: "events", label: "Programmes & Events", tone: "violet", run: () => this.adhGo("evtEvents") });
                if (this.canViewFinance) a.push({ key: "finance", label: "Finance overview", tone: "green", run: () => this.adhGo("finOverview") });
                if (this.canViewCorrespondence) a.push({ key: "corr", label: "Correspondence", tone: "cyan", run: () => this.adhGo("correspondence") });
                if (p.includes("NOTICE_MANAGE")) a.push({ key: "notice", label: "Post a notice", tone: "orange", run: () => this.adhPostNotice() });
                return a;
            },
            // The notice board's posting screen lives on the member dashboard (one place, notices.js): open it there.
            adhPostNotice() { sessionStorage.setItem("nss_dashboard_tab", "noticePost"); window.location.href = "/dashboard"; },

            // ── Loading: every part on its own, so one slow part never blocks the others ──
            async adhEnter(opts = {}) {
                const jobs = [this._adhLoadFestivals()];
                // The notice board card: the notices addressed to this admin as a member (notices.js, login only).
                if (this.currentUser && this.currentUser.sangha_sevi_id) jobs.push(this.ntcLoad({ silent: !!opts.silent }));
                if (this.hasGeneralAdminAccess) jobs.push(this._adhLoadStats(), this.loadClaimsPendingCount(), this.loadGeoEntriesPendingCount());
                if (this.canViewChangeRequests) jobs.push(this.loadChangeRequestsPendingCount());
                if (this.canViewCredentials) jobs.push(this.refreshCredsLapsedCount());
                if (this.canViewFinance) jobs.push(this.finLoadYears().then(() => this.finLoadSummary({ silent: !!opts.silent })));
                if (this.canViewEvents) jobs.push(this._adhLoadEvents());
                await Promise.allSettled(jobs.map((j) => Promise.resolve(j)));
                this.adh.loaded = true;
            },
            async _adhLoadStats() {
                try {
                    const res = await NSSAuth.apiFetch("/api/v1/admin/dashboard-stats");
                    if (!res.ok) throw new Error(await NSS.extractError(res));
                    this.adh.stats = await res.json(); this.adh.statsError = "";
                } catch (e) { this.adh.statsError = e.message || "The organization figures could not be loaded."; }
            },
            async _adhLoadEvents() {
                try {
                    const p = new URLSearchParams({ date_from: H().todayIso(), page_size: "50" });
                    const res = await NSSAuth.apiFetch(`/api/v1/events?${p}`);
                    const items = res.ok ? ((await res.json()).items || []) : [];
                    // The list comes newest first; the Home wants the nearest first, and not the cancelled ones.
                    this.adh.events = items.filter((e) => e.status !== "CANCELLED")
                        .sort((a, b) => String(a.start_date).localeCompare(String(b.start_date))).slice(0, 4);
                } catch { this.adh.events = []; }
            },
            async _adhLoadFestivals() {
                try {
                    const res = await NSSAuth.apiFetch("/api/v1/foundation/festival-calendar/upcoming?limit=3");
                    this.adh.festivals = res.ok ? await res.json() : [];
                } catch { this.adh.festivals = []; }
            },
        };
    }

    window.NSSAdminHome = {
        attentionRows,                                   // exposed for the node-run tests
        install(target) {
            const descriptors = Object.getOwnPropertyDescriptors(adminHomeMixin());
            for (const key of Object.keys(descriptors)) {
                if (Object.prototype.hasOwnProperty.call(target, key)) continue;
                Object.defineProperty(target, key, descriptors[key]);
            }
            return target;
        },
    };
})();
