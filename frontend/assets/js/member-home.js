/**
 * NSS ERP - Member Home (owner request 2026-12-21: "a home page ... where all the information will be there for the
 * user to see instead of going to every single tab").
 *
 * One summary card per area; every card links to its full tab. NOTHING here is a second implementation: the Home reads
 * the state the other tabs already keep (`pranamiPay`, `myAttStats`, `parichayaPatras`, `familyMembers`, `myGovPositions`,
 * the pending-item counts ...) and calls their existing loaders. The only data it fetches itself is the short list of
 * upcoming events and the "Will you attend?" questions, from the same endpoints the Events tab uses.
 *
 * NSSMemberHome.install(target) adds the members below to the dashboard's Alpine object without overwriting any it
 * already has. Pure helpers (homeSoonestExpiry, homeDueTotal ...) take plain values so they can be tested with node.
 */
(function () {
    "use strict";

    const EVENTS_API = "/api/v1/events";
    const EXPIRY_WARNING_DAYS = 60;

    // ── Pure helpers ────────────────────────────────────────────────────────
    // Whole days from `today` (a YYYY-MM-DD string) to `date` (YYYY-MM-DD); negative when past; null when no date.
    function daysUntil(date, today) {
        if (!date) return null;
        const a = Date.parse(String(date).slice(0, 10) + "T00:00:00Z");
        const b = Date.parse(String(today).slice(0, 10) + "T00:00:00Z");
        if (!isFinite(a) || !isFinite(b)) return null;
        return Math.round((a - b) / 86400000);
    }
    // The sum still due over the contribution cards the member can see (a card with no fixed amount has no due figure).
    function dueTotal(heads) {
        return (heads || []).reduce((sum, h) => (h && h.state !== "PAID" && h.due_amount != null ? sum + Number(h.due_amount || 0) : sum), 0);
    }
    // The newest posted payment of the member's own Pranami list.
    function lastPayment(items) {
        return (items || []).slice().sort((a, b) => String(b.transaction_date || "").localeCompare(String(a.transaction_date || "")))[0] || null;
    }
    // The credential (Parichaya Patra / Anumati Patra record) that ends first among the ACTIVE ones, with its days left.
    function soonestExpiry(records, today) {
        let best = null;
        for (const r of records || []) {
            if (!r || !r.valid_to || (r.status && String(r.status).toUpperCase() !== "ACTIVE")) continue;
            const days = daysUntil(r.valid_to, today);
            if (days === null) continue;
            if (!best || days < best.days) best = { record: r, days };
        }
        return best;
    }

    // Every receipt of the member's own entries, newest first; each keeps what it was paid for.
    function flattenReceipts(items) {
        const out = [];
        for (const i of items || []) {
            for (const r of i.receipts || []) {
                out.push({ financial_receipt_pk: r.financial_receipt_pk, receipt_number: r.receipt_number, receipt_date: r.receipt_date || i.transaction_date,
                    head: i.finance_head_name || i.transaction_category || "Pranami", amount: i.amount });
            }
        }
        return out.sort((a, b) => String(b.receipt_date || "").localeCompare(String(a.receipt_date || "")));
    }
    // The colour of a puja dot from its attendance status code.
    function attendanceTone(code) {
        const c = String(code || "").toUpperCase();
        return c.indexOf("PRESENT") >= 0 ? "good" : c.indexOf("ABSENT") >= 0 ? "low" : c.indexOf("EXCUS") >= 0 ? "mid" : "none";
    }
    // Total paid per financial year, the latest `count` years in order, each with its share of the biggest (for the bar height).
    function yearBars(items, count) {
        const totals = {};
        for (const i of items || []) {
            const y = i.year_code || "—";
            totals[y] = (totals[y] || 0) + Number(i.amount || 0);
        }
        const years = Object.keys(totals).sort().slice(-count);
        const max = Math.max(1, ...years.map((y) => totals[y]));
        return years.map((y) => ({ year: y, total: totals[y], share: Math.max(6, Math.round((totals[y] / max) * 100)) }));
    }
    // President / Secretary / Treasurer of the Sakha's own governing body (first body that has members).
    function sakhaBearers(bodies) {
        const wanted = ["PRESIDENT", "SECRETARY", "TREASURER"];
        const body = (bodies || []).find((b) => (b.members || []).some((m) => wanted.includes(m.position_code)));
        if (!body) return [];
        return wanted.map((code) => (body.members || []).find((m) => m.position_code === code && m.person_name))
            .filter(Boolean).map((m) => ({ position_code: m.position_code, position_name: m.position_name, person_name: m.person_name }));
    }

    // Today as YYYY-MM-DD in the browser's OWN time zone (toISOString() is UTC: after midnight IST it would still say yesterday).
    function todayIso(now) {
        const d = now || new Date();
        return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
    }
    // "Good morning" / "Good afternoon" / "Good evening" by the hour.
    function greeting(hour) { return hour < 12 ? "Good morning" : hour < 17 ? "Good afternoon" : "Good evening"; }

    function memberHomeMixin() {
        return {
            // events: the next few published events; asks: "Will you attend?" questions; loaded: first load finished
            home: { events: [], asks: [], festivals: [], loaded: false, loading: false, error: "" },

            // ── The cards ────────────────────────────────────────────────────
            // Needs your attention: one line per kind of thing waiting, only the ones above zero.
            get homeAttention() {
                const rows = [];
                const add = (key, label, count, tab, tone) => { if (count > 0) rows.push({ key, label, count, tab, tone }); };
                add("pending", "Pending items waiting for your decision", this.myTotalPendingItemsCount(), "pendingItems", "amber");
                add("notices", "New notices on the notice board", (this.ntc && this.ntc.unseen) || 0, "_notices", "cyan");
                add("ask", "Events asking: will you attend?", this.home.asks.length, "events", "violet");
                add("evnotices", "New event notifications", this.evmUnseenCount(), "events", "blue");
                add("pc", "Patha Chakra invitations and decisions", this.pcBadgeCount || 0, "pathaChakra", "teal");
                add("fin", "Finance approvals waiting for you", this.finApprovalsCount(), "finApprovals", "green");
                add("apps", "Applications waiting for your decision", this.myPendingApplicationApprovalsCount(), "sendApplication", "rose");
                return rows;
            },
            get homeAttentionTotal() { return this.homeAttention.reduce((s, r) => s + r.count, 0); },

            homeDueTotal() { return dueTotal(this.pranamiPay.heads); },
            homeDueCards() { return (this.pranamiPay.heads || []).filter((h) => h.state !== "PAID" && h.due_amount != null && Number(h.due_amount) > 0); },
            homeLastPayment() { return lastPayment((this.pranami.data || {}).items); },

            homeNextEvents() { return this.home.events.slice(0, 3); },

            // The Patras that apply to this member, and the one ending first.
            homeCredentials() {
                const today = todayIso();
                const rows = [];
                const pp = soonestExpiry(this.parichayaPatras, today);
                if (pp) rows.push({ name: "Parichaya Patra", number: pp.record.document_number, valid_to: pp.record.valid_to, days: pp.days });
                if (NSS.showAnumatiPatra(this.member.membership_type_code)) {
                    const ap = soonestExpiry(this.anumatiPatras, today);
                    if (ap) rows.push({ name: "Anumati Patra", number: ap.record.document_number, valid_to: ap.record.valid_to, days: ap.days });
                }
                return rows;
            },
            homeExpiryWarning(c) { return c.days !== null && c.days <= EXPIRY_WARNING_DAYS; },
            homeExpiryText(c) {
                if (c.days < 0) return "Expired " + NSS.formatDate(c.valid_to);
                if (c.days === 0) return "Expires today";
                return "Valid till " + NSS.formatDate(c.valid_to) + (c.days <= EXPIRY_WARNING_DAYS ? " (" + c.days + " day" + (c.days === 1 ? "" : "s") + " left)" : "");
            },

            homeFamilyCount() { return (this.familyMembers || []).length; },
            // The head is the family member flagged `is_head` (the Family tab finds him the same way).
            homeFamilyHead() {
                const h = (this.familyMembers || []).find((m) => m.is_head);
                return h ? NSS.formatName(h) : "";
            },
            // The banner's tags (owner 21-12-2026: "always show the governing body posts a member holds"): every post held today, highest
            // first, then every role assigned by hand - roles that come from a seat are not repeated. ONE rule with the admin Home
            // (NSSLayout.postTags). { label, kind } - kind picks the tag colour (seat / acting / role / finance).
            homeSeats() { return NSSLayout.postTags(this.user); },
            homeBodyCount() { return (this.myGovPositions || []).length; },
            homeMyAttendance() { return this.myAttStats && this.myAttStats.attendance_percentage !== null && this.myAttStats.attendance_percentage !== undefined ? this.myAttStats.attendance_percentage + "%" : "—"; },
            // The other members of the member's own family group: name and percentage (the weekly list is on the Attendance tab).
            homeFamilyAttendance() { return (this.myFamilyAtt || []).slice(0, 4); },
            homeDate: (d) => NSS.formatDate(d),

            // ── Figures for the charts (owner 2026-12-21: richer, professional look) ──
            // Attendance as a number for the ring (0 when there is none yet).
            homeAttendancePct() { const p = this.myAttStats && this.myAttStats.attendance_percentage; return p === null || p === undefined ? 0 : Math.max(0, Math.min(100, Number(p))); },
            homePct(p) { return p === null || p === undefined ? 0 : Math.max(0, Math.min(100, Number(p))); },
            // The tone of an attendance figure: good from 75, mid from 50, low below, none when there is no figure (CSS hm-*-good / -mid ...).
            homePctClass(p) { return p === null || p === undefined ? "none" : p >= 75 ? "good" : p >= 50 ? "mid" : "low"; },
            // What the member paid in the latest year with a payment, to draw paid against still due.
            homePaidTotal() {
                const items = (this.pranami.data || {}).items || [];
                const years = items.map((i) => i.year_code).filter(Boolean).sort();
                const latest = years[years.length - 1];
                return items.filter((i) => !latest || i.year_code === latest).reduce((s, i) => s + Number(i.amount || 0), 0);
            },
            homePaidShare() { const paid = this.homePaidTotal(), due = this.homeDueTotal(); return paid + due > 0 ? Math.round((paid / (paid + due)) * 100) : 0; },
            // "In 5 days" / "Today" / "Ongoing" for the first upcoming event.
            homeNextEventText() {
                const e = this.home.events[0];
                if (!e) return "None planned";
                const days = daysUntil(e.start_date, todayIso());
                return days === null ? "" : days < 0 ? "Ongoing" : days === 0 ? "Today" : days === 1 ? "Tomorrow" : "In " + days + " days";
            },
            homeInitials() { return this.initials || ""; },

            // ── The page header and the four key figures (owner 2026-12-21 redesign) ──
            homeGreeting() { return greeting(new Date().getHours()); },
            homeFirstName() {
                const first = (this.person && this.person.first_name) || String(this.user.person_name || "").trim().split(/\s+/)[0];
                return first || "";
            },
            // "Monday, 21 Dec 2026": the weekday from the local date + the app's one date format (NSS.formatDate, which carries the year).
            homeToday() {
                const iso = todayIso();
                const weekday = new Date(`${iso}T12:00:00`).toLocaleDateString("en-GB", { weekday: "long" });
                return `${weekday}, ${NSS.formatDate(iso)}`;
            },
            homeMembershipType() {
                return this.member.membership_type_name ? NSS.typeDisplayName(this.member.membership_type_code, this.member.membership_type_name) : "";
            },
            // The small line under each figure.
            homeAttentionSub() {
                const n = this.homeAttentionTotal;
                return n === 0 ? "Nothing is waiting for you" : `${n} item${n === 1 ? "" : "s"} need${n === 1 ? "s" : ""} your action`;
            },
            homePranamiSub() {
                const due = this.homeDueCards().length, last = this.homeLastPayment();
                if (due > 0) return `${due} contribution${due === 1 ? "" : "s"} due`;
                if (last) return `Last paid ${NSS.formatMoney(last.amount)} on ${NSS.formatDate(last.transaction_date)}`;
                return "Nothing is due";
            },
            homeAttendanceCounts() {
                const s = this.myAttStats || {};
                const present = Number(s.present_count || 0), absent = Number(s.absent_count || 0), excused = Number(s.excused_count || 0);
                return { present, absent, excused, total: present + absent + excused };
            },
            homeAttendanceSub() {
                const c = this.homeAttendanceCounts();
                return c.total ? `${c.present} present of ${c.total} puja${c.total === 1 ? "" : "s"}` : "No pujas marked yet";
            },
            // The fourth figure: the next event, else the next festival, else "None planned".
            homeNextUp() {
                const e = this.home.events[0];
                if (e) return { label: "Next event", value: this.homeNextEventText(), sub: e.event_name, eventPk: e.event_pk };
                const f = this.home.festivals[0];
                if (f) return { label: "Next festival", value: this.homeFestivalWhen(f), sub: `${f.festival_name} · ${NSS.formatDate(f.observed_date)}`, eventPk: null };
                return { label: "Next event", value: "None planned", sub: "Nothing on the calendar yet", eventPk: null };
            },
            homeOpenNextUp() {
                const n = this.homeNextUp();
                if (n.eventPk) this.homeOpenEvent(n.eventPk); else this.homeGo("events");
            },
            // Is there anything at all to show in the Pranami card beyond its headline?
            homeHasPranamiHistory() { return this.homeYearBars().length > 0 || this.homeRecentReceipts().length > 0; },

            // ── 1. Quick actions ──
            // One row of buttons that open the screens a member uses most. Nothing is done from here: a button only opens its tab.
            homeQuickActions() {
                const last = this.homeLastReceipt();
                const rows = [
                    { key: "pay", label: "Pay Pranami", tone: "green", run: () => this.homeGo("pranami") },
                    { key: "transfer", label: "Apply for transfer", tone: "blue", run: () => this.homeGo("membership") },
                    { key: "sakha", label: "Find a Sakha", tone: "teal", run: () => this.homeGo("findOrg") },
                    { key: "directory", label: "Member Directory", tone: "purple", run: () => this.homeGo("memberDirectory") },
                    { key: "guide", label: "User Guide", tone: "amber", run: () => { window.location.href = "/guide"; } },
                ];
                if (last) rows.splice(1, 0, { key: "receipt", label: "Download last receipt", tone: "rose", run: () => this.pranamiDownloadReceipt(last.financial_receipt_pk, last.receipt_number) });
                if (this.canManageNotices) rows.push({ key: "notice", label: "Post a notice", tone: "orange", run: () => this.homeGo("noticePost") });
                return rows;
            },

            // ── 2. Recent receipts ──
            // Every receipt of the member's own Pranami, newest first (each carries the entry's head and amount).
            homeReceipts() { return flattenReceipts((this.pranami.data || {}).items); },
            homeRecentReceipts() { return this.homeReceipts().slice(0, 3); },
            homeLastReceipt() { return this.homeReceipts()[0] || null; },

            // ── 3. Puja attendance strip ──
            // The last 8 pujas, oldest to newest, one coloured dot each.
            homePujaStrip() {
                return (this.myAttRecords || []).slice().sort((a, b) => String(a.puja_date).localeCompare(String(b.puja_date))).slice(-8)
                    .map((r) => ({ key: r.attendance_pk, date: r.puja_date, label: r.attendance_status_name || r.attendance_status_code, tone: attendanceTone(r.attendance_status_code) }));
            },

            // ── 4. Pranami by financial year ──
            // Paid per year, the latest five, each bar as a share of the biggest.
            homeYearBars() { return yearBars((this.pranami.data || {}).items, 5); },

            // ── 5. My Sakha ──
            homeSakhaName() { return this.member.organization_name || ""; },
            homeLocalSakhaId() { const p = (this.parichayaPatras || []).find((x) => x.local_sakha_erp_id); return p ? p.local_sakha_erp_id : ""; },
            // The President, Secretary and Treasurer of the member's own Sakha, from the governance body the Governance tab already loads.
            homeSakhaBearers() { return sakhaBearers(this.mySakhaBodies); },

            // ── 6. Membership journey ──
            homeJourney() { return (this.journeyEvents || []).slice(-5); },
            homeMemberSince() {
                const first = (this.journeyEvents || []).map((e) => e.event_date).filter(Boolean).sort()[0];
                return first ? NSS.formatDate(first) : "";
            },

            // ── 7. My requests ──
            homeRequests() { return (this.myChangeRequests || []).slice(0, 3); },
            homeRequestLabel: (r) => (r.request_type === "DARSHAK" ? "Apply for Darshak" : "Sakha Transfer"),

            // ── 8. Festivals ──
            homeFestivalWhen(f) {
                const days = daysUntil(f.observed_date, todayIso());
                return days === null ? "" : days === 0 ? "Today" : days === 1 ? "Tomorrow" : "In " + days + " days";
            },

            // ── Loading ───────────────────────────────────────────────────────
            // Each part is loaded on its own, so one slow or failed part never blocks the others (a failed part shows its own dash).
            async homeEnter(opts = {}) {
                if (!opts.silent) this.home.loading = !this.home.loaded;
                const jobs = [
                    this._loadPranami({ silent: true }),
                    this._loadPendingItems(),
                    this._loadEventNoticeCount(),
                    this.pcLoadBadge(),
                    this._loadFinApprovals({ silent: true }),
                    this._homeLoadEvents(),
                    this._homeLoadFestivals(),
                    this.ntcLoad({ silent: true }),
                    this._loadMySakhaBodies(),
                    this._loadMyChangeRequests({ silent: true }),
                ];
                if (this.member && this.member.sangha_sevi_pk) {
                    jobs.push(this._loadMyAttStats(), this._loadMyAttRecords(), this._loadMyFamilyAtt(), this._fetchMembershipDetail());
                }
                if (this.user && this.user.person_pk) jobs.push(this._loadMyGovPositions());
                await Promise.allSettled(jobs.map((j) => Promise.resolve(j)));
                this.home.loaded = true;
                this.home.loading = false;
            },

            // The next events and the questions waiting - the same endpoints as the Events tab; nothing is marked as seen from here.
            async _homeLoadEvents() {
                try {
                    const [list, notices] = await Promise.all([
                        NSSAuth.apiFetch(`${EVENTS_API}/published?when=upcoming&page_size=3`).then((r) => (r.ok ? r.json() : { items: [] })),
                        NSSAuth.apiFetch(`${EVENTS_API}/notices`).then((r) => (r.ok ? r.json() : { items: [] })),
                    ]);
                    this.home.events = list.items || [];
                    this.home.asks = (notices.items || []).filter((n) => n.kind === "ATTENDANCE_QUESTION");
                    this.home.error = "";
                } catch (e) {
                    this.home.error = "Some of your events could not be loaded.";
                }
            },

            // The next three festival dates (login-only read; the admin Festival Calendar stays behind its own permission).
            async _homeLoadFestivals() {
                try {
                    const res = await NSSAuth.apiFetch("/api/v1/foundation/festival-calendar/upcoming?limit=3");
                    this.home.festivals = res.ok ? await res.json() : [];
                } catch (e) { this.home.festivals = []; }
            },

            // Open an event from its Home card: the Events tab, straight onto that event.
            homeOpenEvent(pk) {
                this.switchTab("events");
                this.$nextTick(() => this.evmOpen(pk));
            },
            // The Pay button: the Pranami tab, where the payment is made.
            homeGo(tab) {
                // "_notices" is the Notice board card on this same page: scroll to it instead of changing tab.
                if (tab === "_notices") { const el = document.getElementById("home-notice-board"); if (el) el.scrollIntoView({ behavior: "smooth", block: "start" }); return; }
                this.switchTab(tab);
            },
        };
    }

    window.NSSMemberHome = {
        // exposed for the node-run tests
        daysUntil, dueTotal, lastPayment, soonestExpiry, flattenReceipts, attendanceTone, yearBars, sakhaBearers, todayIso, greeting,
        install(target) {
            const descriptors = Object.getOwnPropertyDescriptors(memberHomeMixin());
            for (const key of Object.keys(descriptors)) {
                if (Object.prototype.hasOwnProperty.call(target, key)) continue;
                Object.defineProperty(target, key, descriptors[key]);
            }
            return target;
        },
    };
})();
