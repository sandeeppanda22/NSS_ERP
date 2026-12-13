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
 *   - Events I mark: the events I am NAMED to mark (being named is the authority), opening the shared live attendance
 *     register (event-register.js);
 *   - Decisions assigned to me (Advisory Board, §11): only my own.
 *
 * Nothing is decided here: the server returns `registration_problem`, `can_mark` and the like, and refuses the rest.
 */
(function () {
    "use strict";

    const API = "/api/v1/events";

    async function call(path, opts) {
        const res = await NSSAuth.apiFetch(path, opts);
        const data = res.status === 204 ? null : await res.json().catch(() => null);
        if (!res.ok) throw new Error(NSS.errorMessage(data, res.status));
        return data;
    }

    function eventsMemberMixin() {
        return {
            evm: {
                view: "upcoming",           // upcoming | past | mine | notices | marking | decisions | detail | register
                back: "upcoming",           // where "Back" returns from a detail / the register
                items: [], total: 0, q: "", loading: false, error: "", note: "",
                detail: null, participantType: "", acting: false,
                mine: [], notices: [], unseen: 0, marking: [], decisions: [],
            },

            evmStatusLabel: (s) => NSS.eventStatusLabel(s),
            evmStatusBadge: (s) => NSS.eventStatusBadgeClass(s),
            evmRegLabel: (s) => NSS.eventRegistrationLabel(s),
            evmRegBadge: (s) => NSS.eventRegistrationBadgeClass(s),
            evmNoticeLabel: (k) => NSS.eventNoticeLabel(k),
            evmDates: (e) => NSS.eventDateRange(e.start_date, e.end_date),
            evmUnseenCount() { return this.evm.unseen || 0; },

            // The register is on screen only on this tab's register view (event-register.js host hook).
            _evrShown() { return this.tab === "events" && this.evm.view === "register"; },
            _afterEventAttendanceSaved() { return null; },

            async _loadEvents(opts = {}) {
                const v = this.evm.view;
                if (v === "detail" || v === "register") {
                    if (v === "detail" && this.evm.detail && opts.silent) return this.evmOpen(this.evm.detail.event_pk, { silent: true });
                    return null;
                }
                if (!opts.silent) { this.evm.loading = true; this.evm.error = ""; }
                try {
                    if (v === "upcoming" || v === "past") {
                        const p = new URLSearchParams({ when: v, page_size: "50" });
                        if (this.evm.q.trim()) p.set("q", this.evm.q.trim());
                        const d = await call(`${API}/published?${p}`);
                        this.evm.items = d.items; this.evm.total = d.total;
                    } else if (v === "mine") {
                        this.evm.mine = await call(`${API}/my-registrations`);
                    } else if (v === "notices") {
                        const d = await call(`${API}/notices`);
                        this.evm.notices = d.items; this.evm.unseen = d.unseen_count;
                        if (d.unseen_count) { await call(`${API}/notices/seen`, { method: "POST" }); this.evm.unseen = 0; }
                    } else if (v === "marking") {
                        this.evm.marking = (await call(`${API}/my-marking`)).items;
                    } else if (v === "decisions") {
                        this.evm.decisions = await call(`${API}/my-decisions`);
                    }
                } catch (e) { this.evm.error = e.message; } finally { this.evm.loading = false; }
                return null;
            },
            // The sidebar badge: how many notices I have not seen (background, on page load and with the live feed).
            async _loadEventNoticeCount() {
                try { this.evm.unseen = (await call(`${API}/notices`)).unseen_count; } catch (e) { /* the badge simply stays as it was */ }
            },
            evmShow(view) {
                if (view !== "register") this.evrClose();
                this.evm.view = view; this.evm.note = ""; this.evm.error = "";
                return this._loadEvents();
            },

            async evmOpen(pk, opts = {}) {
                if (!opts.silent) { this.evm.back = ["detail", "register"].includes(this.evm.view) ? this.evm.back : this.evm.view; this.evm.loading = true; this.evm.error = ""; }
                try {
                    const d = await call(`${API}/published/${pk}`);
                    this.evm.detail = d;
                    if (!this.evm.participantType || !d.participant_types.some((p) => p.code === this.evm.participantType)) {
                        this.evm.participantType = d.participant_types.length ? d.participant_types[0].code : "";
                    }
                    this.evm.view = "detail";
                } catch (e) { this.evm.error = e.message; } finally { this.evm.loading = false; }
            },
            evmBack() { this.evrClose(); return this.evmShow(this.evm.back || "upcoming"); },

            async evmRegister() {
                const d = this.evm.detail;
                this.evm.acting = true; this.evm.error = ""; this.evm.note = "";
                try {
                    const reg = await call(`${API}/published/${d.event_pk}/register`, { method: "POST", body: JSON.stringify({ participant_type_code: this.evm.participantType }) });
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
            // A paid event's fee is paid like any contribution, on the Pranami tab (money stays in Finance, P&E-ARCH-001).
            evmPay() { this.switchTab("pranami"); },

            async evmOpenRegister(pk) {
                this.evm.back = this.evm.view === "register" ? this.evm.back : this.evm.view;
                this.evm.view = "register";
                await this.evrOpen(pk);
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
