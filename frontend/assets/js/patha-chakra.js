/**
 * NSS ERP — Patha Chakra on the member dashboard (owner 2026-12-20, ORG-BR-110..120; API /api/v1/patha-chakra).
 *
 * One tab, "Patha Chakra", for everyone:
 *   - a member: apply for a Patha Chakra (name, area, the members he names by their Sangha Sevi ID), answer the invitations he gets,
 *     follow his applications (each one's members, answers and the sequential history), see his Patha Chakra and leave it;
 *   - its office bearers (by seat): invite members, remove one (the President, with a reason), ask for reactivation;
 *   - the Parichalak (the live seat): the applications waiting for his decision, approve or reject with a reason;
 *   - the NSS ERP Administrator: start an application by the same steps and see all of them.
 * The SERVER decides who may do what (`can_*` in every response); this page only shows it and never repeats a rule.
 *
 * NSSPathaChakra.install(target) adds the members below to the dashboard's Alpine object without overwriting any it already has.
 */
(function () {
    const B = "/api/v1/patha-chakra";

    const newForm = () => ({ pk: null, proposed_name: "", country_pk: "", state_pk: "", district_pk: "", include_myself: true,
                             members: [], lookup: "", lookupError: "", results: [], searching: false, searched: false, saving: false, error: "" });

    function pathaChakraMixin() {
        return {
            pc: { loading: false, error: "", notice: "", view: "home", my: null, app: null, chakra: null, list: [], acting: false,
                  remarks: "", addId: "", addError: "" },
            pcForm: newForm(),
            pcCountries: [], pcStates: [], pcDistricts: [],
            pcBadgeCount: 0,
            _pcLoc: null,

            // ── loading ───────────────────────────────────────────────
            async _pcGet(path) {
                const res = await NSSAuth.apiFetch(`${B}${path}`);
                const data = await res.json().catch(() => ({}));
                if (!res.ok) throw new Error(NSS.errorMessage(data, res.status));
                return data;
            },
            async _pcSend(method, path, body) {
                const res = await NSSAuth.apiFetch(`${B}${path}`, { method, body: JSON.stringify(body || {}) });
                const data = await res.json().catch(() => ({}));
                if (!res.ok) throw new Error(NSS.errorMessage(data, res.status));
                return data;
            },
            // Entering the tab (and the live feed's reload): my place, and - for the Parichalak / the administrator - the list.
            async pcEnter(opts = {}) {
                if (!opts.silent) { this.pc.loading = true; this.pc.error = ""; }
                try {
                    const my = await this._pcGet("/my");
                    this.pc.my = my;
                    this.pcBadgeCount = this._pcBadge(my);
                    if (my.is_parichalak || my.can_start_as_admin) {
                        this.pc.list = (await this._pcGet("/applications")).items;
                    }
                    if (this.pc.view === "application" && this.pc.app) await this.pcOpenApplication(this.pc.app.patha_chakra_application_pk, { silent: true });
                    if (this.pc.view === "chakra" && this.pc.chakra) await this.pcOpenChakra(this.pc.chakra.organization_pk, { silent: true });
                } catch (err) {
                    if (!opts.silent) this.pc.error = err.message || "Could not load the Patha Chakra page.";
                } finally {
                    this.pc.loading = false;
                }
            },
            // The sidebar count: invitations waiting for my answer, plus applications waiting for the Parichalak's decision.
            _pcBadge(my) {
                if (!my) return 0;
                const invited = (my.invitations || []).length + (my.applications || []).filter((a) => a.my_answer === "INVITED").length;
                return invited + (my.is_parichalak ? (my.awaiting_my_decision || 0) : 0);
            },
            async pcLoadBadge() {
                try { this.pcBadgeCount = this._pcBadge(await this._pcGet("/my")); } catch { /* the badge simply stays as it was */ }
            },
            pcHome() { this.pc.view = "home"; this.pc.app = null; this.pc.chakra = null; this.pc.notice = ""; this.pc.remarks = ""; },
            _pcNote(text) { this.pc.notice = text; },

            // ── an application ────────────────────────────────────────
            async pcOpenApplication(pk, opts = {}) {
                try {
                    this.pc.app = await this._pcGet(`/applications/${pk}`);
                    this.pc.view = "application";
                    if (!opts.silent) { this.pc.remarks = ""; this.pc.notice = ""; }
                } catch (err) { this.pc.error = err.message; }
            },
            async _pcAct(fn, done) {
                if (this.pc.acting) return;
                this.pc.acting = true; this.pc.error = "";
                try {
                    const out = await fn();
                    if (done) this._pcNote(done);
                    await this.pcEnter({ silent: true });
                    return out;
                } catch (err) {
                    this.pc.error = err.message || "That did not work.";
                } finally {
                    this.pc.acting = false;
                }
            },
            pcAnswerApplication(pk, accept) {
                return this._pcAct(async () => { this.pc.app = await this._pcSend("POST", `/applications/${pk}/answer`, { accept }); },
                    accept ? "You accepted. The application goes to the Parichalak once at least three members have accepted."
                           : "You declined.");
            },
            pcSendApplication(pk) {
                return this._pcAct(async () => { this.pc.app = await this._pcSend("POST", `/applications/${pk}/send`); },
                    "Sent to the Parichalak.");
            },
            async pcWithdrawApplication(pk) {
                const ok = await NSSDialog.confirm("Withdraw this application? It cannot be sent again; you would start a new one.",
                                                   { title: "Withdraw", confirmText: "Withdraw", confirmClass: "btn-error" });
                if (!ok) return;
                return this._pcAct(async () => { this.pc.app = await this._pcSend("POST", `/applications/${pk}/withdraw`, {}); }, "Withdrawn.");
            },
            pcDecide(pk, approve) {
                const remarks = (this.pc.remarks || "").trim();
                if (!approve && !remarks) { this.pc.error = "Say why the application is rejected."; return; }
                return this._pcAct(async () => {
                    this.pc.app = await this._pcSend("POST", `/applications/${pk}/decide`, { approve, remarks: remarks || null });
                    this.pc.remarks = "";
                }, approve ? "Approved." : "Rejected; the applicant can change it and send it again.");
            },

            // ── the application form (new, or a change of one waiting / rejected) ─────────
            _pcLocation() {
                if (!this._pcLoc) {
                    // The public registration lists: every member can read them (the Foundation ones need a permission).
                    this._pcLoc = NSSLocation.create({ fetchFn: (...args) => NSSAuth.apiFetch(...args), basePath: "/api/v1/register",
                                                       arrays: { countries: "pcCountries", states: "pcStates", districts: "pcDistricts" },
                                                       form: "pcForm" });
                }
                return this._pcLoc;
            },
            async pcStartApplication() {
                this.pcForm = newForm();
                // Only someone who can himself be named is on the list at the start: the NSS ERP Administrator's own account is no
                // Sangha Sevi member (owner 2026-12-23 screenshot: "NSS Admin is not an active Sangha Sevi" yet "Add myself" worked)
                this.pcForm.include_myself = !!(this.pc.my && this.pc.my.can_apply);
                this.pc.view = "apply"; this.pc.notice = ""; this.pc.error = "";
                await this._pcLocation().loadCountries(this);
            },
            async pcStartChange(app) {
                this.pcForm = { ...newForm(), pk: app.patha_chakra_application_pk, proposed_name: app.proposed_name,
                                country_pk: app.country_pk || "", state_pk: app.state_pk || "", district_pk: app.district_pk || "",
                                current: (app.members || []).filter((m) => m.answer !== "TAKEN_OFF"), take_off: [] };
                this.pc.view = "apply"; this.pc.notice = ""; this.pc.error = "";
                const loc = this._pcLocation();
                await loc.loadCountries(this);
                if (app.country_pk) await loc.loadStates(this, app.country_pk);
                if (app.state_pk) await loc.loadDistricts(this, app.state_pk);
                this.pcForm.state_pk = app.state_pk || ""; this.pcForm.district_pk = app.district_pk || "";
            },
            pcCountryChanged() { this._pcLocation().onCountryChange(this); },
            pcStateChanged() { this._pcLocation().onStateChange(this); },
            // Name a member by his exact Sangha Sevi ID; the server says why he cannot be named, if so.
            async pcLookupMember() {
                const f = this.pcForm;
                const id = (f.lookup || "").trim();
                f.lookupError = "";
                if (!id) return;
                // Enter on a NAME picks the only match; on an ID (SS12) it looks that member up
                if (!/^[A-Za-z]{1,4}\d+$/.test(id)) {
                    const usable = (f.results || []).filter((r) => !r.problem);
                    if (usable.length === 1) this.pcPickMember(usable[0]);
                    else if (!(f.results || []).length && id.length >= 3) f.lookupError = "Pick a member from the list below the box.";
                    return;
                }
                try {
                    const found = await this._pcGet(`/member-lookup?sangha_sevi_id=${encodeURIComponent(id)}`);
                    if (found.problem) { f.lookupError = `${found.name} ${found.problem}.`; return; }
                    const named = [...f.members, ...(f.current || [])].some((m) => m.sangha_sevi_pk === found.sangha_sevi_pk);
                    if (named) { f.lookupError = `${found.name} is already on the list.`; return; }
                    const isMe = found.sangha_sevi_pk === (this.currentUser || {}).sangha_sevi_pk;
                    // Typing my own ID is "Add myself" (owner 2026-12-23): it puts me back on the list, it does not name me twice
                    if (isMe && !f.pk) {
                        if (f.include_myself) { f.lookupError = "You are on the list already; add the others."; return; }
                        f.include_myself = true; f.lookup = ""; return;
                    }
                    f.members = [...f.members, found];
                    f.lookup = "";
                } catch (err) {
                    f.lookupError = err.message || "No active Sangha Sevi with that ID.";
                }
            },
            pcDropNamed(pk) { this.pcForm.members = this.pcForm.members.filter((m) => m.sangha_sevi_pk !== pk); },
            // Name a member by NAME (owner 2026-12-23): type 3+ letters, pick from the list (name + his Sakha). A Sangha Sevi ID still works.
            pcSearchInput() {
                const f = this.pcForm;
                clearTimeout(this._pcSearchTimer);
                f.lookupError = "";
                const q = (f.lookup || "").trim();
                if (q.length < 3) { f.results = []; f.searching = false; f.searched = false; return; }
                f.searching = true;
                this._pcSearchTimer = setTimeout(async () => {
                    try {
                        const found = await this._pcGet(`/member-search?q=${encodeURIComponent(q)}`);
                        if ((this.pcForm.lookup || "").trim() === q) { this.pcForm.results = found; this.pcForm.searched = true; }
                    } catch (err) {
                        this.pcForm.results = []; this.pcForm.lookupError = err.message || "Could not search.";
                    } finally {
                        this.pcForm.searching = false;
                    }
                }, 250);
            },
            pcPickMember(found) {
                const f = this.pcForm;
                f.lookupError = "";
                if (found.problem) { f.lookupError = `${found.name} ${found.problem}.`; return; }
                const named = [...f.members, ...(f.current || [])].some((m) => m.sangha_sevi_pk === found.sangha_sevi_pk);
                if (named) { f.lookupError = `${found.name} is already on the list.`; return; }
                if (found.sangha_sevi_pk === (this.currentUser || {}).sangha_sevi_pk && !f.pk) {
                    if (f.include_myself) { f.lookupError = "You are on the list already; add the others."; return; }
                    f.include_myself = true;
                } else {
                    f.members = [...f.members, found];
                }
                f.lookup = ""; f.results = []; f.searched = false;
            },
            pcTakeOff(pk) {
                const f = this.pcForm;
                f.take_off = [...(f.take_off || []), pk];
                f.current = (f.current || []).filter((m) => m.sangha_sevi_pk !== pk);
            },
            // How many the application will name (the applicant counts, unless an administrator leaves himself out).
            get pcNamedCount() {
                const f = this.pcForm;
                const me = f.pk ? 0 : ((this.pc.my && this.pc.my.can_start_as_admin && !f.include_myself) ? 0 : 1);
                return f.members.length + (f.current || []).length + me;
            },
            async pcSubmitForm() {
                const f = this.pcForm;
                if (!f.proposed_name.trim()) { f.error = "Give the Patha Chakra a name."; return; }
                if (!(f.country_pk && f.state_pk && f.district_pk)) { f.error = "Choose its country, state and district."; return; }
                f.saving = true; f.error = "";
                try {
                    let app;
                    if (f.pk) {
                        app = await this._pcSend("PATCH", `/applications/${f.pk}`, {
                            proposed_name: f.proposed_name.trim(), country_pk: f.country_pk, state_pk: f.state_pk, district_pk: f.district_pk,
                            add_member_sangha_sevi_pks: f.members.map((m) => m.sangha_sevi_pk), take_off_member_sangha_sevi_pks: f.take_off || [],
                        });
                        this._pcNote("Changed. The members newly named are asked to accept; send it to the Parichalak when three have accepted.");
                    } else {
                        app = await this._pcSend("POST", "/applications", {
                            proposed_name: f.proposed_name.trim(), country_pk: f.country_pk, state_pk: f.state_pk, district_pk: f.district_pk,
                            member_sangha_sevi_pks: f.members.map((m) => m.sangha_sevi_pk), include_myself: f.include_myself,
                        });
                        this._pcNote(`Application ${app.application_id} made. Each member you named is asked to accept.`);
                    }
                    this.pc.app = app;
                    this.pc.view = "application";
                    await this.pcEnter({ silent: true });
                } catch (err) {
                    f.error = err.message || "Could not save the application.";
                } finally {
                    f.saving = false;
                }
            },

            // ── a Patha Chakra and its members ────────────────────────
            async pcOpenChakra(orgPk, opts = {}) {
                try {
                    this.pc.chakra = await this._pcGet(`/${orgPk}`);
                    this.pc.view = "chakra";
                    if (!opts.silent) { this.pc.remarks = ""; this.pc.addId = ""; this.pc.addError = ""; this.pc.notice = ""; }
                } catch (err) { this.pc.error = err.message; }
            },
            async pcAddMember() {
                const id = (this.pc.addId || "").trim();
                this.pc.addError = "";
                if (!id || !this.pc.chakra) return;
                try {
                    const found = await this._pcGet(`/member-lookup?sangha_sevi_id=${encodeURIComponent(id)}`);
                    if (found.problem) { this.pc.addError = `${found.name} ${found.problem}.`; return; }
                    await this._pcAct(async () => {
                        this.pc.chakra = await this._pcSend("POST", `/${this.pc.chakra.organization_pk}/members`, { sangha_sevi_pk: found.sangha_sevi_pk });
                        this.pc.addId = "";
                    }, `${found.name} is invited and is asked to accept.`);
                } catch (err) { this.pc.addError = err.message; }
            },
            pcRemoveMember(memberPk) {
                const remarks = (this.pc.remarks || "").trim();
                if (!remarks) { this.pc.error = "Say why the member is removed (type it in the box above the list)."; return; }
                return this._pcAct(async () => {
                    this.pc.chakra = await this._pcSend("POST", `/members/${memberPk}/remove`, { remarks });
                    this.pc.remarks = "";
                }, "Removed.");
            },
            pcAskReactivation() {
                const orgPk = this.pc.chakra && this.pc.chakra.organization_pk;
                return this._pcAct(async () => {
                    this.pc.app = await this._pcSend("POST", `/${orgPk}/reactivation`, { remarks: (this.pc.remarks || "").trim() || null });
                    this.pc.view = "application";
                }, "Sent to the Parichalak for reactivation.");
            },
            pcAnswerInvitation(memberPk, accept) {
                return this._pcAct(() => this._pcSend("POST", `/members/${memberPk}/answer`, { accept }),
                                   accept ? "You joined the Patha Chakra." : "You declined the invitation.");
            },
            async pcLeave(memberPk) {
                const ok = await NSSDialog.confirm("Leave this Patha Chakra? Your Sakha membership is not affected.",
                                                   { title: "Leave", confirmText: "Leave", confirmClass: "btn-error" });
                if (!ok) return;
                await this._pcAct(() => this._pcSend("POST", `/members/${memberPk}/leave`, {}), "You left the Patha Chakra.");
                this.pcHome();
            },

            // ── display helpers ───────────────────────────────────────
            pcAppStatus(code) { return NSS.pcLabel("PC_APPLICATION_STATUS", code); },
            pcAppBadge(code) { return NSS.pcBadge("PC_APPLICATION_STATUS", code); },
            pcMemberStatus(code) { return NSS.pcLabel("PC_MEMBER_STATUS", code); },
            pcMemberBadge(code) { return NSS.pcBadge("PC_MEMBER_STATUS", code); },
            pcAnswer(code) { return NSS.PC_ANSWER_LABELS[code] || NSS.codeLabel(code); },
            pcStep(code) { return NSS.PC_HISTORY_LABELS[code] || NSS.codeLabel(code); },
            pcEndReason(code) { return NSS.PC_END_REASON_LABELS[code] || NSS.codeLabel(code); },
            pcWhen(ts) { return ts ? NSS.formatDateTime(ts) : ""; },
            pcAwaitingDecision() { return (this.pc.list || []).filter((a) => a.application_status === "SENT"); },
            pcMyActiveMembership() { return this.pc.my && this.pc.my.membership; },
        };
    }

    window.NSSPathaChakra = {
        install(target) {
            const descriptors = Object.getOwnPropertyDescriptors(pathaChakraMixin());
            for (const key of Object.keys(descriptors)) {
                if (Object.prototype.hasOwnProperty.call(target, key)) continue;
                Object.defineProperty(target, key, descriptors[key]);
            }
            return target;
        },
    };
})();
