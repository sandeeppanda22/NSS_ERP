/**
 * Programmes & Events - the member dashboard's "Events" tab (Tier 8; SOL-MOD21-006 decisions #10, #15, answers A / B, §17).
 * Mixed into `dashboardApp()` (dashboard.js). Every member sees:
 *
 *   - Upcoming / Past events of every Sakha (decision #15), each opening to its days, sessions, venue and registration;
 *   - My registrations: register as one of the event's participant types, cancel your own, and - for a paid event - pay
 *     its fee on the Pranami tab (owner 13-12-2026: the card shows whoever organizes the event); the registration is
 *     confirmed when Finance books the payment;
 *   - Notices (answer A, in-app only): new / rescheduled / cancelled events and changes to my registrations, with a count
 *     badge on the sidebar; opening them marks them seen;
 *   - "Will you attend?" (§20.2): the organizing body's members answer Yes / No / Maybe on the event; Yes registers them, a
 *     Maybe may pay the Pranami in advance; an open question is a notice until it is answered;
 *   - Events I mark: the events I am NAMED to mark (being named is the authority), opening the shared live attendance
 *     register (event-register.js).
 * A meeting is not an event (SOL-MOD21-006 §19): meetings, minutes and decisions are on the Governance / Advisory Board
 * tabs (governance-meetings.js).
 *
 * Nothing is decided here: the server returns `registration_problem`, `can_mark` and the like, and refuses the rest.
 */
(function () {
    "use strict";

    const API = "/api/v1/events";
    // Where the member was on this tab (a list, an open event, the register), kept for the browser tab like the dashboard's own
    // 'nss_dashboard_tab', so a refresh comes back to the same place (owner bug report 18-12-2026).
    const PLACE_KEY = "nss_dashboard_events_place";
    const LIST_VIEWS = ["upcoming", "past", "mine", "notices", "marking"];
    function savedPlace() {
        try {
            const p = JSON.parse((typeof sessionStorage !== "undefined" && sessionStorage.getItem(PLACE_KEY)) || "null");
            if (!p || (!LIST_VIEWS.includes(p.view) && !(["detail", "register"].includes(p.view) && p.pk))) return null;
            return { view: p.view, back: LIST_VIEWS.includes(p.back) ? p.back : "upcoming", pk: p.pk || null };
        } catch (e) { return null; }
    }
    function rememberPlace(evm) {
        try {
            if (typeof sessionStorage === "undefined") return;
            const pk = evm.view === "detail" ? (evm.detail && evm.detail.event_pk) : evm.view === "register" ? evm.placePk : null;
            sessionStorage.setItem(PLACE_KEY, JSON.stringify({ view: evm.view, back: evm.back, pk: pk || null }));
        } catch (e) { /* private mode: a refresh simply starts on Upcoming */ }
    }

    async function call(path, opts) {
        const res = await NSSAuth.apiFetch(path, opts);
        const data = res.status === 204 ? null : await res.json().catch(() => null);
        if (!res.ok) throw new Error(NSS.errorMessage(data, res.status));
        return data;
    }

    // Pure: one notification as one short sentence, like a phone notification (owner 18-12-2026). Parts are [text, bold] pairs so the
    // page shows the names in bold without building HTML. `dates` / `weekday` format a range / a day.
    function notificationParts(n, dates, weekday) {
        const ev = n.event_name, reason = n.reason ? [[` Reason: ${n.reason}`, false]] : [];
        switch (n.kind) {
            case "PUBLISHED": return [[n.organizer_name, true], [" announced ", false], [ev, true], [`, ${dates(n)}.`, false]];
            case "ATTENDANCE_QUESTION": return [[`Will you attend ${ev}?`, true], [` Please answer by ${weekday(n.start_date)}.`, false]];
            case "RESCHEDULED": return [[ev, true], [` moved to ${dates(n)}.`, false], ...reason];
            case "CANCELLED": return [[ev, true], [" has been cancelled.", false], ...reason];
            case "REGISTRATION_CONFIRMED": return [["Your registration for ", false], [ev, true], [" is confirmed.", false]];
            case "REGISTRATION_CANCELLED": return [["Your registration for ", false], [ev, true], [" was cancelled.", false], ...reason];
            default: return [[ev, true], [".", false]];
        }
    }
    // Pure: what the Notifications list shows - changes and questions; a "new event" only while it is fresh (unread when the list was
    // opened), because Upcoming already lists the event (owner 18-12-2026, option A).
    function visibleNotifications(notices) { return (notices || []).filter((n) => n.kind !== "PUBLISHED" || n.fresh); }

    function eventsMemberMixin() {
        const place = savedPlace();
        return {
            evm: {
                view: place ? place.view : "upcoming",   // upcoming | past | mine | notices | marking | detail | register
                back: place ? place.back : "upcoming",   // where "Back" returns from a detail / the register
                placePk: place ? place.pk : null,        // the event a restored detail / register reopens
                items: [], total: 0, q: "", loading: false, error: "", note: "", payError: "",   // payError: why the Pranami cannot be paid, shown in the response card
                detail: null, acting: false,
                mine: [], notices: [], unseen: 0, marking: [],
                mineLoaded: false,          // the "My registrations" count on the tab bar, loaded once in the background
            },

            // ── The tab's look (owner 17-12-2026 redesign; screen only) ──
            // The tab bar with its counts (shown once known; notices from the sidebar's unseen count).
            get evmTabs() {
                const e = this.evm;
                return [
                    { view: "upcoming", label: "Upcoming", count: null },
                    { view: "past", label: "Past", count: null },
                    { view: "mine", label: "My registrations", count: e.mineLoaded ? e.mine.filter((r) => r.status !== "CANCELLED").length : null },
                    { view: "notices", label: "Notifications", count: e.unseen || null, dot: (e.unseen || 0) > 0 },
                    { view: "marking", label: "Events I mark", count: null },
                ];
            },
            evmTabActive(view) { return this.evm.view === view || (view === "marking" && this.evm.view === "register"); },
            // A calendar date's own parts (never through a time zone): "18" / "Dec".
            evmDay: (d) => (d ? String(Number(String(d).slice(8, 10))) : ""),
            evmMonth: (d) => (d ? ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][Number(String(d).slice(5, 7)) - 1] || "" : ""),
            // ── The event page (owner 18-12-2026 redesign) ──
            // "Sat 19 Dec" and "10 days": the ONE definition in nss-config.js, shared with the admin event page.
            evmWeekdayDate: (d) => NSS.weekdayDate(d),
            evmDayCount: (e) => (e ? NSS.eventDayCount(e.start_date, e.end_date) : ""),
            evmDaySessions(d) { return ((this.evm.detail && this.evm.detail.sessions) || []).filter((s) => s.event_day_pk === d.event_day_pk); },
            // A day with nothing of its own (no session, venue or note) is a chip; the others open into a short list.
            evmDayPlain(d) { return !d.location_name && !d.notes && this.evmDaySessions(d).length === 0; },
            evmTime: (s) => (s.start_time ? s.start_time.slice(0, 5) : "") + (s.end_time ? "–" + s.end_time.slice(0, 5) : ""),
            // How long ago a notice happened: "Just now", "5 min ago", "2 h ago", "Yesterday", "3 days ago", else the date.
            evmAgo(at, now) {
                const t = new Date(at).getTime(), n = now === undefined ? Date.now() : now;
                if (!isFinite(t)) return "";
                const min = Math.floor((n - t) / 60000);
                if (min < 1) return "Just now";
                if (min < 60) return `${min} min ago`;
                const h = Math.floor(min / 60);
                if (h < 24) return `${h} h ago`;
                const days = Math.floor(h / 24);
                if (days === 1) return "Yesterday";
                if (days < 7) return `${days} days ago`;
                return NSS.formatDate(String(at).slice(0, 10));
            },
            // Notifications grouped Today / This week / Earlier, newest first (the server's order); each change its own short line.
            evmNoticeGroups(now) {
                const n = now === undefined ? Date.now() : now, start = new Date(n); start.setHours(0, 0, 0, 0);
                const today = start.getTime(), week = today - 6 * 86400000;
                const groups = [{ label: "Today", items: [] }, { label: "This week", items: [] }, { label: "Earlier", items: [] }];
                for (const x of visibleNotifications(this.evm.notices)) {
                    const t = new Date(x.at).getTime();
                    groups[t >= today ? 0 : t >= week ? 1 : 2].items.push(x);
                }
                return groups.filter((g) => g.items.length);
            },
            get evmHasNotifications() { return visibleNotifications(this.evm.notices).length > 0; },
            evmNotificationParts(n) { return notificationParts(n, (x) => this.evmDates(x), (d) => this.evmWeekdayDate(d)); },
            // The small icon of a notification, by kind (styles .evm-kind-* in dashboard.html).
            // The tint of a notification card, by kind (.evm-tone-* in dashboard.html).
            evmNoticeTone: (kind) => "evm-tone-" + String(kind || "").toLowerCase().replace(/_/g, "-"),
            evmKindClass: (kind) => `evm-kind evm-kind-${String(kind || "").toLowerCase().replace(/_/g, "-")}`,
            // The chips on an Upcoming card: a new event not seen yet, and a question still to answer (from the same notifications).
            evmIsNew(e) { return this.evm.notices.some((n) => String(n.event_pk) === String(e.event_pk) && n.kind === "PUBLISHED" && n.unseen); },
            evmAsks(e) { return this.evm.notices.some((n) => String(n.event_pk) === String(e.event_pk) && n.kind === "ATTENDANCE_QUESTION"); },
            // "Will you attend?" answered straight from its notification (the same PUT as on the event, §20.2).
            async evmAnswerFrom(n, answer) {
                this.evm.acting = true; this.evm.error = ""; this.evm.note = "";
                try {
                    await call(`${API}/published/${n.event_pk}/answer`, { method: "PUT", body: JSON.stringify({ answer }) });
                    this.evm.note = `Thank you. You answered ${this.evmAnswerLabel(answer)} for ${n.event_name}.`;
                    // the question goes; the rest of the list stays as it was opened
                    this.evm.notices = this.evm.notices.filter((x) => !(x.kind === "ATTENDANCE_QUESTION" && String(x.event_pk) === String(n.event_pk)));
                } catch (e) { this.evm.error = e.message; } finally { this.evm.acting = false; }
            },

            evmStatusLabel: (s) => NSS.eventStatusLabel(s),
            evmStatusBadge: (s) => NSS.eventStatusBadgeClass(s),
            evmRegLabel: (s) => NSS.eventRegistrationLabel(s),
            evmRegBadge: (s) => NSS.eventRegistrationBadgeClass(s),
            evmNoticeLabel: (k) => NSS.eventNoticeLabel(k),
            evmDates: (e) => NSS.eventDateRange(e.start_date, e.end_date),
            evmUnseenCount() { return this.evm.unseen || 0; },

            // The register is on screen only on this tab's register view (event-register.js host hook).
            _evtRegisterShown() { return this.tab === "events" && this.evm.view === "register"; },
            _afterEventAttendanceSaved() { return null; },

            async _loadEvents(opts = {}) {
                const v = this.evm.view;
                if (v === "detail" || v === "register") {
                    if (v === "detail" && this.evm.detail && opts.silent) return this.evmOpen(this.evm.detail.event_pk, { silent: true });
                    // After a page refresh: reopen the event / register the member was on (nothing open yet, its pk kept).
                    if (v === "detail" && !this.evm.detail && this.evm.placePk) return this._evmRestore();
                    if (v === "register" && !this.evrPk && this.evm.placePk) return this._evmRestore();
                    return null;
                }
                if (!opts.silent) { this.evm.loading = true; this.evm.error = ""; }
                try {
                    if (v === "upcoming" || v === "past") {
                        const p = new URLSearchParams({ when: v, page_size: "50" });
                        if (this.evm.q.trim()) p.set("q", this.evm.q.trim());
                        const d = await call(`${API}/published?${p}`);
                        this.evm.items = d.items; this.evm.total = d.total;
                        if (!this.evm.mineLoaded) {                     // the tab bar's "My registrations" count, once, in the background
                            call(`${API}/my-registrations`).then((m) => { this.evm.mine = m; this.evm.mineLoaded = true; }).catch(() => null);
                        }
                    } else if (v === "mine") {
                        this.evm.mine = await call(`${API}/my-registrations`); this.evm.mineLoaded = true;
                    } else if (v === "notices") {
                        const d = await call(`${API}/notices`);
                        // `fresh` = unread when the list was opened: those stay bold (and a new event stays listed) while it is open
                        this.evm.notices = d.items.map((n) => ({ ...n, fresh: !!n.unseen })); this.evm.unseen = d.unseen_count;
                        if (d.unseen_count) {
                            await call(`${API}/notices/seen`, { method: "POST" });
                            this.evm.unseen = 0; this.evm.notices = this.evm.notices.map((n) => ({ ...n, unseen: false }));
                        }
                    } else if (v === "marking") {
                        this.evm.marking = (await call(`${API}/my-marking`)).items;
                    }
                } catch (e) { this.evm.error = e.message; } finally { this.evm.loading = false; }
                return null;
            },
            // The sidebar badge and the Upcoming cards' New / Please answer chips (background, on page load and with the live feed). An open
            // Notifications list is left as it was opened, so nothing vanishes under the member's eyes.
            async _loadEventNoticeCount() {
                try {
                    const d = await call(`${API}/notices`);
                    this.evm.unseen = d.unseen_count;
                    if (this.evm.view !== "notices") this.evm.notices = d.items.map((n) => ({ ...n, fresh: !!n.unseen }));
                } catch (e) { /* the badge simply stays as it was */ }
            },
            evmShow(view) {
                if (view !== "register") this.evrClose();
                this.evm.view = view; this.evm.note = ""; this.evm.error = "";
                rememberPlace(this.evm);
                return this._loadEvents();
            },
            // A refresh on an open event or its register reopens it; one that can no longer be opened falls back to its list.
            async _evmRestore() {
                const pk = this.evm.placePk;
                if (this.evm.view === "register") {
                    try { await this.evmOpenRegister(pk); return null; } catch (e) { return this.evmShow(this.evm.back || "marking"); }
                }
                await this.evmOpen(pk);
                if (!this.evm.detail) { const err = this.evm.error; await this.evmShow(this.evm.back || "upcoming"); this.evm.error = err; }
                return null;
            },

            async evmOpen(pk, opts = {}) {
                if (!opts.silent) { this.evm.back = ["detail", "register"].includes(this.evm.view) ? this.evm.back : this.evm.view; this.evm.loading = true; this.evm.error = ""; }
                try {
                    const d = await call(`${API}/published/${pk}`);
                    this.evm.detail = d;
                    if (!opts.silent) this.evm.payError = "";
                    this.evm.view = "detail";
                    rememberPlace(this.evm);
                } catch (e) { this.evm.error = e.message; } finally { this.evm.loading = false; }
            },
            evmBack() { this.evrClose(); return this.evmShow(this.evm.back || "upcoming"); },

            async evmRegister() {
                const d = this.evm.detail;
                this.evm.acting = true; this.evm.error = ""; this.evm.note = "";
                try {
                    // every member is a participant (§20.1): nothing to choose
                    const reg = await call(`${API}/published/${d.event_pk}/register`, { method: "POST", body: JSON.stringify({}) });
                    this.evm.note = reg.status === "PENDING_PAYMENT"
                        ? "Registered. Pay the fee on your Pranami tab to confirm your place."
                        : "You are registered.";
                    await this.evmOpen(d.event_pk, { silent: true });
                } catch (e) { this.evm.error = e.message; } finally { this.evm.acting = false; }
            },
            async evmCancelMine(reg) {
                if (!(await NSSDialog.confirm(`Cancel your registration for ${reg.event_name}?`, { title: "Cancel registration", confirmText: "Cancel registration", confirmClass: "danger" }))) return;
                this.evm.acting = true; this.evm.error = "";
                try {
                    await call(`${API}/my-registrations/${reg.event_registration_pk}/cancel`, { method: "POST", body: JSON.stringify({}) });
                    this.evm.note = "Registration cancelled.";
                    if (this.evm.view === "detail") await this.evmOpen(reg.event_pk, { silent: true }); else await this._loadEvents();
                } catch (e) { this.evm.error = e.message; } finally { this.evm.acting = false; }
            },
            // "Will you attend?" (§20.2): the organizing body's members answer Yes / No / Maybe until the first day; Yes registers them.
            evmAnswerLabel: (a) => NSS.eventAnswerLabel(a),
            async evmAnswer(answer) {
                const d = this.evm.detail;
                this.evm.acting = true; this.evm.error = ""; this.evm.note = ""; this.evm.payError = "";
                try {
                    this.evm.detail = await call(`${API}/published/${d.event_pk}/answer`, { method: "PUT", body: JSON.stringify({ answer }) });
                    const r = this.evm.detail.my_registration;
                    this.evm.note = answer === "YES"
                        ? (r && r.status === "PENDING_PAYMENT" ? "Thank you. You are registered: pay the Pranami on your Pranami tab to confirm your place." : "Thank you. You are registered.")
                        : `Thank you. You answered ${this.evmAnswerLabel(answer)}.`;
                    this._loadEventNoticeCount();
                } catch (e) { this.evm.error = e.message; } finally { this.evm.acting = false; }
            },
            // The event's fixed Pranami is paid right here, in the same payment popup as the Pranami tab (owner 18-12-2026), by the same
            // dashboard.js pranamiPayFor(); the money still goes through Finance (P&E-ARCH-001). When it cannot be paid yet, the page says why
            // (owner bug report 18-12-2026: "it's not opening the popup" - it used to switch to the Pranami tab without a word).
            evmPayProblem(d) {
                const c = d && d.collection;
                if (!c || !c.finance_head_pk) return "You can pay the Pranami here once the organizer's Treasurer has set up its collection.";
                if (c.head_status && c.head_status !== "ACTIVE") return "The Pranami collection for this event is switched off at the moment.";
                if (!((d.my_registration && d.my_registration.fixed_amount) || c.fixed_amount)) return "This event's Pranami has no fixed amount yet.";
                return null;
            },
            async evmPay() {
                const d = this.evm.detail;
                this.evm.error = ""; this.evm.payError = "";
                const problem = this.evmPayProblem(d);
                if (problem) { this.evm.payError = problem; return; }
                const amount = (d.my_registration && d.my_registration.fixed_amount) || d.collection.fixed_amount;
                if (!(await this.pranamiPayFor(d.collection.finance_head_pk, String(amount), "event"))) this.evm.payError = this.pranamiPay.error;
            },
            // "Pay Pranami" on a My registrations card: open the event, then pay there.
            async evmPayFromList(r) { await this.evmOpen(r.event_pk); if (this.evm.detail) await this.evmPay(); },

            async evmOpenRegister(pk) {
                this.evm.back = this.evm.view === "register" ? this.evm.back : this.evm.view;
                this.evm.view = "register"; this.evm.placePk = pk;
                rememberPlace(this.evm);
                await this.evrOpen(pk, "event");
            },
        };
    }

    window.NSSEventsMember = {
        install(target) {
            const descriptors = Object.getOwnPropertyDescriptors(eventsMemberMixin());
            for (const k of Object.keys(descriptors)) {
                if (Object.prototype.hasOwnProperty.call(target, k)) continue;
                Object.defineProperty(target, k, descriptors[k]);
            }
            return target;
        },
    };
})();
