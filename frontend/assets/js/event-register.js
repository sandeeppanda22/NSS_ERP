/**
 * Shared live attendance register - the one implementation of "mark who was present", for TWO kinds of register:
 *
 *   - "event"   (Programmes & Events, Tier 8; SOL-MOD21-006 §7 / §17): /api/v1/attendance/events/{pk}/...; the rows are
 *               the registered members, a mark is per day or for the WHOLE event;
 *   - "meeting" (Governance meetings, SOL-GOV-006 M-14 / M-15): /api/v1/governance/meetings/{pk}/...; the rows are the
 *               body's seated members (`roster`; a General Body has none - `search_only`, everyone is found by search),
 *               one mark per person (no days, key `<sangha_sevi_pk>|WHOLE`). The server's twin is api/services/live_register.py.
 *
 * Mixed into BOTH hosts:
 *
 *   - admin.js      `adminApp()`     - an event's detail in Administration > Programmes & Events (the organizer's admins),
 *                                      and a meeting's page in Governance > Meetings (the convening body's Secretary);
 *   - dashboard.js  `dashboardApp()` - the member dashboard's Events tab, for the members NAMED as markers of an event
 *                                      (being named is the authority; no admin access needed), and a meeting opened from the
 *                                      Governance / Advisory Board tab.
 *
 * Only one register is open at a time (`evrKind` says which).
 * Owner decisions it follows:
 *   - PRESENT only (removing a mark is a soft delete on the server); a mark is per day or for the WHOLE event (§17.1);
 *   - anyone may be marked, registered or not (walk-ins), found by Sangha Sevi ID or name;
 *   - marking is LIVE like the weekly Sangha Puja register (§17.2, "use this for all types of attendance marker"): the
 *     same poll policy and delay (NSSAttendanceRegister.LIVE_POLL / livePollDelay, attendance-register.js), the same
 *     since + ETag contract (GET /api/v1/attendance/events/{pk}/live) and the same "someone else changed this" check
 *     (expected_version -> 409 detail.conflicts -> the marker confirms -> overwrite_keys).
 *
 * The server decides who may mark and when (event_service.marking_problem / meeting_service); the page only shows
 * `can_mark` and the reason. Host hooks, one per kind (install() never overwrites a property the host owns):
 * `_evtRegisterShown()` / `_gmRegisterShown()` (is that register on screen?) and optionally `_afterEventAttendanceSaved()` /
 * `_afterMeetingAttendanceSaved()`.
 */
(function () {
    "use strict";

    const WHOLE = "WHOLE";
    const FLASH_MS = 1600;

    const key = (seviPk, dayPk) => `${seviPk}|${dayPk || WHOLE}`;

    // Where each kind of register lives, and how its reply names things. Pure.
    const KINDS = {
        event: { base: (pk) => `/api/v1/attendance/events/${pk}`, pk: (d) => d.event_pk, people: (d) => d.registered, days: true },
        meeting: { base: (pk) => `/api/v1/governance/meetings/${pk}`, pk: (d) => d.governance_meeting_pk, people: (d) => d.roster, days: false },
    };
    const kindOf = (k) => KINDS[k] || KINDS.event;

    /** The rows of the register: everyone registered, plus anyone already marked (walk-ins). Pure. */
    function registerRows(registered, marks) {
        const rows = new Map();
        for (const p of registered || []) {
            rows.set(p.sangha_sevi_pk, { ...p, walkIn: false });
        }
        for (const m of marks || []) {
            if (!rows.has(m.sangha_sevi_pk)) {
                rows.set(m.sangha_sevi_pk, {
                    sangha_sevi_pk: m.sangha_sevi_pk, sangha_sevi_id: m.sangha_sevi_id, member_name: m.member_name,
                    sakha_name: m.sakha_name, participant_type_name: "", registration_status: "", walkIn: true,
                });
            }
        }
        return [...rows.values()].sort((a, b) => (a.member_name || "").localeCompare(b.member_name || ""));
    }

    /** Merge live / saved mark rows into the {key: mark} map: a row we already have, or an older one, is skipped. Pure; returns the changed keys. */
    function mergeMarks(map, rows) {
        const changed = [];
        for (const r of rows || []) {
            const cur = map[r.key];
            if (cur && (cur.version === r.version || Date.parse(r.version) < Date.parse(cur.version))) continue;
            map[r.key] = r;
            changed.push(r.key);
        }
        return changed;
    }

    function eventRegisterMixin() {
        return {
            evrKind: "event",                   // "event" | "meeting"
            evrEvent: null,                     // GET .../register (an event's or a meeting's)
            evrLoading: false, evrError: "", evrNote: "",
            evrDay: WHOLE,                      // the day being marked: an event_day_pk or "WHOLE" (a meeting: always WHOLE)
            evrMarks: {},                       // key -> the latest mark row (is_active false = removed)
            evrPending: {},                     // key -> present true / false: the marker's unsaved taps
            evrWalkIns: [],                     // members added by search, not on the list and not yet marked
            evrSaving: false,
            evrFlash: {},                       // key -> true briefly after someone else's change arrived
            evrLookup: { query: "", results: [], searching: false, _timer: null },
            evrLiveReconnecting: false,

            get evrPk() { return this.evrEvent ? kindOf(this.evrKind).pk(this.evrEvent) : null; },
            get _evrBase() { return kindOf(this.evrKind).base(this.evrPk); },
            get evrSearchOnly() { return !!(this.evrEvent && this.evrEvent.search_only); },
            get evrRows() {
                const rows = registerRows(this.evrEvent ? kindOf(this.evrKind).people(this.evrEvent) : [], Object.values(this.evrMarks).filter((m) => m.is_active));
                const seen = new Set(rows.map((r) => r.sangha_sevi_pk));
                for (const w of this.evrWalkIns) if (!seen.has(w.sangha_sevi_pk)) rows.push(w);
                return rows;
            },
            get evrDayOptions() {
                const days = (this.evrEvent && this.evrEvent.days) || [];
                return [{ value: WHOLE, label: "Whole event" }, ...days.map((d) => ({ value: d.event_day_pk, label: `Day ${d.day_number} - ${NSS.formatDate(d.day_date)}` }))];
            },
            get evrDayPk() { return this.evrDay === WHOLE ? null : this.evrDay; },
            get evrCanMark() { return !!(this.evrEvent && this.evrEvent.can_mark); },
            get evrDirtyCount() { return Object.keys(this.evrPending).length; },
            get evrPresentCount() { return this.evrRows.filter((r) => this.evrIsPresent(r)).length; },

            evrKey(row) { return key(row.sangha_sevi_pk, this.evrDayPk); },
            evrServerPresent(row) { const m = this.evrMarks[this.evrKey(row)]; return !!(m && m.is_active); },
            evrIsPresent(row) {
                const k = this.evrKey(row);
                return Object.prototype.hasOwnProperty.call(this.evrPending, k) ? this.evrPending[k] : this.evrServerPresent(row);
            },
            evrMarkedBy(row) { const m = this.evrMarks[this.evrKey(row)]; return m && m.is_active ? (m.marked_by_name || m.marked_by_sangha_sevi_id || "") : ""; },

            async evrOpen(pk, kind = "event") {
                this._evrStopPolling();
                this.evrKind = KINDS[kind] ? kind : "event";
                this.evrEvent = null; this.evrError = ""; this.evrNote = "";
                this.evrMarks = {}; this.evrPending = {}; this.evrWalkIns = []; this.evrFlash = {};
                this.evrDay = WHOLE;
                this.evrLoading = true;
                try {
                    const res = await NSSAuth.apiFetch(`${kindOf(this.evrKind).base(pk)}/register`);
                    const data = await res.json();
                    if (!res.ok) throw new Error(NSS.errorMessage(data, res.status));
                    this.evrEvent = data;
                    mergeMarks(this.evrMarks, data.marks);
                    if (kindOf(this.evrKind).days) {
                        const todayDay = (data.days || []).find((d) => d.day_date === new Date().toISOString().slice(0, 10));
                        this.evrDay = (data.days || []).length > 1 ? (todayDay ? todayDay.event_day_pk : WHOLE) : ((data.days || [])[0] || {}).event_day_pk || WHOLE;
                    }
                    this._evrPollSince = data.server_time;
                    this._evrStartPolling();
                } catch (e) {
                    this.evrError = e.message || "Could not open the attendance register.";
                } finally {
                    this.evrLoading = false;
                }
            },
            evrClose() { this._evrStopPolling(); this.evrEvent = null; this.evrPending = {}; this.evrWalkIns = []; },

            evrToggle(row) {
                if (!this.evrCanMark) return;
                const k = this.evrKey(row);
                const next = !this.evrIsPresent(row);
                if (next === this.evrServerPresent(row)) delete this.evrPending[k];
                else this.evrPending[k] = next;
                this.evrPending = { ...this.evrPending };
                this._evrTouch();
            },
            evrMarkAll(present) {
                if (!this.evrCanMark) return;
                for (const row of this.evrRows) {
                    const k = this.evrKey(row);
                    if (present === this.evrServerPresent(row)) delete this.evrPending[k];
                    else this.evrPending[k] = present;
                }
                this.evrPending = { ...this.evrPending };
                this._evrTouch();
            },
            evrDiscard() { this.evrPending = {}; this.evrWalkIns = []; },

            async evrSave(overwriteKeys = []) {
                if (!this.evrEvent || !this.evrDirtyCount || this.evrSaving) return;
                this.evrSaving = true; this.evrError = ""; this.evrNote = "";
                const records = Object.entries(this.evrPending).map(([k, present]) => {
                    const [seviPk, day] = k.split("|");
                    const cur = this.evrMarks[k];
                    const rec = { sangha_sevi_pk: seviPk, present, expected_version: cur ? cur.version : null };
                    if (kindOf(this.evrKind).days) rec.event_day_pk = day === WHOLE ? null : day;
                    return rec;
                });
                try {
                    const res = await NSSAuth.apiFetch(`${this._evrBase}/marks`, {
                        method: "POST", body: JSON.stringify({ records, overwrite_keys: overwriteKeys }),
                    });
                    const data = await res.json();
                    if (res.status === 409 && data.detail && data.detail.conflicts) {
                        const lines = data.detail.conflicts.map((c) => {
                            const row = this.evrRows.find((r) => r.sangha_sevi_pk === c.sangha_sevi_pk);
                            const who = c.changed_by_name || c.changed_by_sangha_sevi_id || "another marker";
                            return `${(row && row.member_name) || c.sangha_sevi_pk}: ${c.currently_present ? "marked present" : "mark removed"} by ${who}`;
                        });
                        this.evrSaving = false;
                        const ok = await NSSDialog.confirm(`Someone else changed these marks since you opened the register:\n\n${lines.join("\n")}\n\nSave yours anyway?`,
                            { title: "Marks changed by someone else", confirmText: "Save mine" });
                        if (ok) return this.evrSave(data.detail.conflicts.map((c) => c.key));
                        for (const c of data.detail.conflicts) delete this.evrPending[c.key];
                        this.evrPending = { ...this.evrPending };
                        await this._evrPollNow();
                        return;
                    }
                    if (!res.ok) throw new Error(NSS.errorMessage(data, res.status));
                    mergeMarks(this.evrMarks, data);
                    this.evrMarks = { ...this.evrMarks };
                    for (const r of data) delete this.evrPending[r.key];
                    this.evrPending = { ...this.evrPending };
                    this.evrNote = "Attendance saved.";
                    this._evrTouch();
                    const after = this.evrKind === "meeting" ? this._afterMeetingAttendanceSaved : this._afterEventAttendanceSaved;
                    if (typeof after === "function") await after.call(this);
                } catch (e) {
                    this.evrError = e.message || "Could not save the attendance.";
                } finally {
                    this.evrSaving = false;
                }
            },

            // ── Find someone not on the list (GET .../member-lookup: Sangha Sevi ID, Local Sakha Number or name) ──
            evrLookupInput() {
                clearTimeout(this.evrLookup._timer);
                const q = (this.evrLookup.query || "").trim();
                if (q.length < 2 || !this.evrEvent) { this.evrLookup.results = []; return; }
                this.evrLookup._timer = setTimeout(async () => {
                    this.evrLookup.searching = true;
                    try {
                        const res = await NSSAuth.apiFetch(`${this._evrBase}/member-lookup?q=${encodeURIComponent(q)}`);
                        this.evrLookup.results = res.ok ? await res.json() : [];
                    } finally { this.evrLookup.searching = false; }
                }, 300);
            },
            evrAddWalkIn(member) {
                if (!this.evrRows.some((r) => r.sangha_sevi_pk === member.sangha_sevi_pk)) {
                    this.evrWalkIns.push({ ...member, participant_type_name: "", registration_status: "", walkIn: true });
                }
                const row = this.evrRows.find((r) => r.sangha_sevi_pk === member.sangha_sevi_pk);
                if (row && !this.evrIsPresent(row)) this.evrToggle(row);
                this.evrLookup = { query: "", results: [], searching: false, _timer: null };
            },

            // ── Live poll: the weekly register's policy and contract (attendance-register.js) ──
            _evrPollGen: 0, _evrPollTimer: null, _evrPollEtag: null, _evrPollSince: null,
            _evrPollFailures: 0, _evrPollRetryAfterMs: 0, _evrPollBusy: false, _evrPolling: false, _evrActivityAt: 0, _evrVis: null,

            _evrTouch() { this._evrActivityAt = Date.now(); },
            // Is the open register on screen? Dispatches to the host hook of its kind (admin.js / dashboard.js mixins define them).
            _evrShown() {
                const hook = this.evrKind === "meeting" ? this._gmRegisterShown : this._evtRegisterShown;
                return typeof hook === "function" ? !!hook.call(this) : true;
            },

            _evrStartPolling() {
                this._evrStopPolling();
                this._evrPollGen++;
                this._evrPolling = true;
                this._evrTouch();
                this._evrVis = () => { if (!document.hidden && this.evrEvent && this._evrPolling) { this._evrTouch(); this._evrSchedule(0); } };
                document.addEventListener("visibilitychange", this._evrVis);
                this._evrSchedule(NSSAttendanceRegister.LIVE_POLL.ACTIVE_MS);
            },
            _evrStopPolling() {
                this._evrPollGen++;
                clearTimeout(this._evrPollTimer);
                this._evrPollTimer = null;
                this._evrPolling = false;
                if (this._evrVis) document.removeEventListener("visibilitychange", this._evrVis);
                this._evrVis = null;
                this._evrPollEtag = null; this._evrPollFailures = 0; this._evrPollRetryAfterMs = 0; this._evrPollBusy = false;
                this.evrLiveReconnecting = false;
            },
            _evrSchedule(ms) {
                clearTimeout(this._evrPollTimer);
                if (!this.evrEvent || !this._evrPolling) return;
                const gen = this._evrPollGen;
                this._evrPollTimer = setTimeout(() => this._evrPollOnce(gen), ms);
            },
            async _evrPollNow() { if (this._evrPolling) await this._evrPollOnce(this._evrPollGen); },
            async _evrPollOnce(gen) {
                if (gen !== this._evrPollGen || !this.evrEvent) return;
                if (document.hidden || !this._evrShown()) { this._evrSchedule(NSSAttendanceRegister.LIVE_POLL.IDLE_MS); return; }
                if (this._evrPollBusy) return;
                this._evrPollBusy = true;
                try {
                    const base = `${this._evrBase}/live`;
                    const url = this._evrPollSince ? `${base}?since=${encodeURIComponent(this._evrPollSince)}` : base;
                    const res = await NSSAuth.apiFetch(url, this._evrPollEtag ? { headers: { "If-None-Match": this._evrPollEtag } } : {});
                    if (gen !== this._evrPollGen) return;
                    if (res.status !== 304) {
                        if (!res.ok) {
                            const ra = Number(res.headers && res.headers.get && res.headers.get("Retry-After"));
                            this._evrPollRetryAfterMs = res.status === 429 && ra > 0 ? ra * 1000 : 0;
                            throw new Error(`Live update failed (${res.status})`);
                        }
                        const data = await res.json();
                        if (gen !== this._evrPollGen) return;
                        const changed = mergeMarks(this.evrMarks, data.changed);
                        if (changed.length) {
                            this.evrMarks = { ...this.evrMarks };
                            for (const k of changed) {
                                if (this.evrPending[k] === !!this.evrMarks[k].is_active) delete this.evrPending[k];   // our tap now matches: not unsaved any more
                                this.evrFlash = { ...this.evrFlash, [k]: true };
                                setTimeout(() => { const f = { ...this.evrFlash }; delete f[k]; this.evrFlash = f; }, FLASH_MS);
                            }
                            this.evrPending = { ...this.evrPending };
                            this._evrTouch();
                        }
                        this._evrPollSince = data.server_time;
                        this._evrPollEtag = res.headers.get("ETag") || null;
                    }
                    this._evrPollFailures = 0; this._evrPollRetryAfterMs = 0; this.evrLiveReconnecting = false;
                } catch (e) {
                    if (gen !== this._evrPollGen) return;
                    this._evrPollFailures++;
                    this.evrLiveReconnecting = true;
                } finally {
                    if (gen === this._evrPollGen) {
                        this._evrPollBusy = false;
                        this._evrSchedule(NSSAttendanceRegister.livePollDelay(this._evrPollFailures, Date.now() - this._evrActivityAt, this._evrPollRetryAfterMs));
                    }
                }
            },
        };
    }

    window.NSSEventRegister = {
        WHOLE, KINDS, key, registerRows, mergeMarks,
        install(target) {
            const descriptors = Object.getOwnPropertyDescriptors(eventRegisterMixin());
            for (const k of Object.keys(descriptors)) {
                if (Object.prototype.hasOwnProperty.call(target, k)) continue;
                Object.defineProperty(target, k, descriptors[k]);
            }
            return target;
        },
    };
})();
