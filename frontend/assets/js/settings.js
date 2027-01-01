/**
 * NSS ERP — the Settings tab (owner decisions 2026-12-28 / 12-29; a TAB, not a page, owner 2026-12-29 option B).
 *
 * ONE implementation, installed into BOTH the member dashboard (tab "settings") and the Admin Console (tab "settings")
 * with NSSSettings.install(host). The markup between SETTINGS:begin and SETTINGS:end is the same in dashboard.html and
 * admin.html (tests/ui/test_ui_settings_page.py compares the two copies). On both, every section the person may use is
 * shown - the server decides (GET /api/v1/settings -> sections) and every section's endpoint checks again:
 *   security       everyone           change / set password, Google sign-in, signed-in devices
 *   notifications  everyone           which messages reach me, by which channel
 *   members        a Sakha admin+     the members they can edit: their choices, a temporary / new password
 *   app            NSS ERP Administrator  email sending, Google sign-in, payments, account rules
 *   system         FOUNDATION_VIEW    the settings list, ID sequences, Festival Calendar (changes: FOUNDATION_MANAGE)
 *                                     (system-settings.js, NSSSystemSettings - installed here too)
 *
 * Every name starts with "st" (install() never overwrites what the host already has, so a shared name would be lost
 * silently). The exception is the toast: showToast / toast / toastType are given only to a host that has none (the
 * dashboard); the Admin Console keeps its own.
 * Host hooks: the page's live-refresh config calls stLiveReload() / stLiveBusy() for its "settings" tab.
 * Reuses, never copies: googleLinkCard() (google-link.js), the x-password-delivery piece (password-delivery.js).
 */
(function () {
    "use strict";

    const SECTIONS = [
        { key: "security", label: "Sign-in & security" },
        { key: "notifications", label: "Notifications" },
        { key: "members", label: "Members of my Sakha" },
        { key: "app", label: "App settings" },
        { key: "system", label: "System settings" },
    ];
    const SECTION_KEY = "nss_settings_section";
    const EMPTY_PW = () => ({ current_password: "", new_password: "", confirm_password: "" });
    const EMPTY_MEMBER_PW = () => ({ new_password: "", password_delivery: "", force_password_change: true });

    function settingsMixin() {
        return {
            ST_SECTIONS: SECTIONS,
            stLoading: false,
            stError: "",
            stOverview: null,          // { sections, is_super_admin, password_set, google_enabled, mail_enabled }
            stSection: "security",
            _stWanted: "",

            // Only for a host without its own toast (the dashboard); the Admin Console keeps its showToast().
            toast: "",
            toastType: "success",
            showToast(msg, type = "success") {
                this.toast = msg;
                this.toastType = type;
                setTimeout(() => { this.toast = ""; }, 3500);
            },

            // Ask for a section before the tab opens (e.g. the G beside the email opens "Sign-in & security").
            stWant(key) {
                this._stWanted = key;
            },

            // Opening the tab: read which sections this person has, then show the wanted / last / first one.
            async stEnter() {
                this.stLoading = !this.stOverview;
                this.stError = "";
                try {
                    const res = await NSSAuth.apiFetch("/api/v1/settings");
                    if (!res.ok) throw new Error(await NSS.extractError(res));
                    this.stOverview = await res.json();
                } catch (err) {
                    this.stError = err.message || "The settings could not be loaded. Please try again in a moment.";
                    return;
                } finally {
                    this.stLoading = false;
                }
                const wanted = [this._stWanted, sessionStorage.getItem(SECTION_KEY), this.stSection, "security"]
                    .find((k) => k && this.stHas(k));
                this._stWanted = "";
                this.stGo(wanted || "security");
            },

            stHas(key) {
                return !!(this.stOverview && this.stOverview.sections.includes(key));
            },

            stVisibleSections() {
                return SECTIONS.filter((s) => this.stHas(s.key));
            },

            stGo(key) {
                if (!this.stHas(key)) return;
                this.stSection = key;
                sessionStorage.setItem(SECTION_KEY, key);
                if (key === "security") { this.stLoadSessions(); this.stLoadClosure(); }
                else if (key === "notifications") this.stLoadPrefs();
                else if (key === "members") this.stLoadClosureRequests();
                else if (key === "app") this.stAppLoad();
                else if (key === "system") { this.loadSystemSettings(); this.loadFestivalCalendar(); }
            },

            // Live refresh (the host's "settings" tab): the System section, and the requests to close a login.
            stLiveReload() {
                if (this.stSection === "security") return this.stLoadClosure();
                if (this.stSection === "members") return this.stLoadClosureRequests();
                if (this.stSection !== "system") return null;
                return Promise.all([this.reloadSettings({ silent: true }), this.loadFestivalCalendar({ silent: true })]);
            },
            stLiveBusy() {
                return !!(this.ssModalOpen || this.seqModalOpen || this.fcModalOpen || this.stClosureBusy);
            },

            // ── Close my login (owner 2026-12-29): a request an administrator decides; nothing is erased ──
            stClosure: null,            // my latest request, or null
            stClosureReason: "",
            stClosureBusy: false,
            stClosureError: "",
            stClosureBlocked: "",       // why this login can never be closed (the NSS Admin system account), else ""
            stClosureRequests: [],      // members' waiting requests (Members of my Sakha, ADMIN_USER_MANAGE / PERSON_MANAGE)
            stClosureRemarks: {},

            async stLoadClosure() {
                try {
                    const res = await NSSAuth.apiFetch("/api/v1/account-closure/mine");
                    if (res.ok) {
                        const data = await res.json();
                        this.stClosure = data.request;
                        this.stClosureBlocked = data.cannot_ask_reason || "";
                    }
                } catch (_) { /* the card keeps what it showed */ }
            },

            async _stClosureCall(url, body) {
                this.stClosureError = "";
                this.stClosureBusy = true;
                try {
                    const res = await NSSAuth.apiFetch(url, { method: "POST", body: body ? JSON.stringify(body) : undefined });
                    const data = await res.json().catch(() => ({}));
                    if (!res.ok) {
                        this.stClosureError = NSS.errorMessage(data, res.status);
                        return null;
                    }
                    return data;
                } catch (_) {
                    this.stClosureError = "Unable to connect to server.";
                    return null;
                } finally {
                    this.stClosureBusy = false;
                }
            },

            async stAskClosure() {
                const ok = await NSSDialog.confirm(
                    "Ask for your login to be closed? After an administrator approves, you can no longer sign in. Your membership and records are kept.",
                    { title: "Close my login", confirmText: "Ask to close", confirmClass: "danger" }
                );
                if (!ok) return;
                const data = await this._stClosureCall("/api/v1/account-closure", { reason: this.stClosureReason.trim() || null });
                if (data) {
                    this.stClosure = data.request;
                    this.stClosureReason = "";
                    this.showToast("Your request has been sent to an administrator.");
                }
            },

            async stWithdrawClosure() {
                const data = await this._stClosureCall("/api/v1/account-closure/mine/withdraw");
                if (data) {
                    this.stClosure = data.request;
                    this.showToast("Your request has been taken back.");
                }
            },

            async stLoadClosureRequests() {
                try {
                    const res = await NSSAuth.apiFetch("/api/v1/account-closure");
                    if (res.ok) {
                        this.stClosureRequests = (await res.json()).items || [];
                        // the host's badge (Admin Console sidebar / Home, dashboard Pending Items) follows at once
                        this.closureRequestsPendingCount = this.stClosureRequests.length;
                    }
                } catch (_) { /* keep what is shown */ }
            },

            // approve: true closes the member's login; false refuses (a reason is required)
            async stDecideClosure(r, approve) {
                const pk = r.account_closure_request_pk;
                const remarks = (this.stClosureRemarks[pk] || "").trim();
                if (!approve && !remarks) {
                    await NSSDialog.alert("Say why the request is refused.", "Close a login");
                    return;
                }
                if (approve) {
                    const ok = await NSSDialog.confirm(
                        `Close ${r.person_name}'s login? They can no longer sign in. Their membership and records stay.`,
                        { title: "Close a login", confirmText: "Close the login", confirmClass: "danger" }
                    );
                    if (!ok) return;
                }
                const data = await this._stClosureCall(`/api/v1/account-closure/${pk}/${approve ? "approve" : "refuse"}`,
                                                       { remarks: remarks || null });
                if (data) {
                    delete this.stClosureRemarks[pk];
                    this.showToast(approve ? "The login has been closed." : "The request has been refused.");
                    await this.stLoadClosureRequests();
                } else if (this.stClosureError) {
                    await NSSDialog.alert(this.stClosureError, "Close a login");
                }
            },

            // ── Sign-in & security: my password ─────────────────────
            stPwForm: EMPTY_PW(),
            stPwLoading: false,
            stPwError: "",
            stPwSuccess: "",

            async stChangePassword() {
                this.stPwError = "";
                this.stPwSuccess = "";
                if (this.stPwForm.new_password !== this.stPwForm.confirm_password) {
                    this.stPwError = "The two new passwords do not match.";
                    return;
                }
                this.stPwLoading = true;
                try {
                    const res = await NSSAuth.apiFetch("/api/v1/auth/change-password", {
                        method: "POST",
                        body: JSON.stringify({
                            current_password: this.stPwForm.current_password,
                            new_password: this.stPwForm.new_password,
                        }),
                    });
                    if (!res.ok) {
                        const data = await res.json().catch(() => ({}));
                        this.stPwError = NSS.errorMessage(data, res.status);
                        return;
                    }
                    this.stPwSuccess = "Password changed. A confirmation has been sent to your email.";
                    this.stPwForm = EMPTY_PW();
                } catch (err) {
                    this.stPwError = err.message || "The password could not be changed.";
                } finally {
                    this.stPwLoading = false;
                }
            },

            // ── Sign-in & security: signed-in devices ───────────────
            stSessions: [],
            stSessionsLoading: false,
            stSessionsError: "",

            async stLoadSessions() {
                this.stSessionsLoading = true;
                this.stSessionsError = "";
                try {
                    const res = await NSSAuth.apiFetch("/api/v1/auth/sessions");
                    if (!res.ok) throw new Error(await NSS.extractError(res));
                    const data = await res.json();
                    this.stSessions = Array.isArray(data) ? data : (data.sessions || []);
                } catch (err) {
                    this.stSessionsError = err.message || "Your devices could not be loaded.";
                } finally {
                    this.stSessionsLoading = false;
                }
            },

            async stRevokeSession(sessionPk) {
                const ok = await NSSDialog.confirm(
                    "Sign out this device? It will need to sign in again.",
                    { title: "Sign out device", confirmText: "Sign out", confirmClass: "btn-error" }
                );
                if (!ok) return;
                this.stSessionsError = "";
                try {
                    const res = await NSSAuth.apiFetch(`/api/v1/auth/sessions/${sessionPk}`, { method: "DELETE" });
                    if (!res.ok) throw new Error(await NSS.extractError(res));
                    await this.stLoadSessions();
                } catch (err) {
                    this.stSessionsError = err.message || "The device could not be signed out.";
                }
            },

            // ── Notifications (mine, and a member's - one implementation) ──
            stPrefs: null,             // { categories, channels, preferences }
            stPrefsError: "",
            stPrefsSaving: false,

            async stLoadPrefs() {
                this.stPrefsError = "";
                try {
                    const res = await NSSAuth.apiFetch("/api/v1/settings/notifications");
                    if (!res.ok) throw new Error(await NSS.extractError(res));
                    this.stPrefs = await res.json();
                } catch (err) {
                    this.stPrefsError = err.message || "Your choices could not be loaded.";
                }
            },

            // The table on screen: a member's when one is open under "Members of my Sakha", else mine.
            stPrefsShown() {
                return this.stSection === "members" ? this.stMPrefs : this.stPrefs;
            },

            stPrefCell(data, category, channel) {
                if (!data) return null;
                return data.preferences.find((p) => p.category === category && p.channel === channel) || null;
            },

            // One PUT for either me or a member; returns the refreshed choices or throws.
            async _stPutPref(url, category, channel, enabled) {
                const res = await NSSAuth.apiFetch(url, {
                    method: "PUT",
                    body: JSON.stringify({ category, channel, enabled }),
                });
                if (!res.ok) throw new Error(await NSS.extractError(res));
                return res.json();
            },

            async stTogglePref(category, channel) {
                if (this.stSection === "members") return this.stMTogglePref(category, channel);
                const cell = this.stPrefCell(this.stPrefs, category, channel);
                if (!cell || !cell.can_change || this.stPrefsSaving) return;
                this.stPrefsSaving = true;
                this.stPrefsError = "";
                try {
                    this.stPrefs = await this._stPutPref("/api/v1/settings/notifications", category, channel, !cell.enabled);
                    this.showToast("Saved.");
                } catch (err) {
                    this.stPrefsError = err.message || "The choice could not be saved.";
                } finally {
                    this.stPrefsSaving = false;
                }
            },

            // ── The phone switch (owner 2026-12-29): text messages for everyone by default, or WhatsApp instead ──
            // ONE switch per member, for all their messages; the same code for mine and a member's.
            async stTogglePhone() {
                const data = this.stPrefsShown();
                if (!data || !data.phone || this.stPrefsSaving) return;
                const forMember = this.stSection === "members";
                if (forMember && !this.stMSelected) return;
                const url = forMember
                    ? `/api/v1/settings/members/${this.stMSelected.person_pk}/notifications/phone`
                    : "/api/v1/settings/notifications/phone";
                this.stPrefsSaving = true;
                this.stPrefsError = "";
                this.stMPrefsError = "";
                try {
                    const res = await NSSAuth.apiFetch(url, {
                        method: "PUT",
                        body: JSON.stringify({ use_whatsapp: !data.phone.use_whatsapp }),
                    });
                    if (!res.ok) throw new Error(await NSS.extractError(res));
                    const fresh = await res.json();
                    if (forMember) this.stMPrefs = fresh; else this.stPrefs = fresh;
                    this.showToast(fresh.phone.use_whatsapp ? "WhatsApp chosen instead of text messages." : "Text messages chosen.");
                } catch (err) {
                    const msg = err.message || "The choice could not be saved.";
                    if (forMember) this.stMPrefsError = msg; else this.stPrefsError = msg;
                } finally {
                    this.stPrefsSaving = false;
                }
            },

            // The line under the switch: why nothing may reach the mobile yet.
            stPhoneNote(phone) {
                if (!phone) return "";
                if (!phone.has_mobile) return "There is no mobile number on record yet. Add one in the profile to get messages on the phone.";
                const chosen = (phone.options || []).find((o) => o.code === phone.channel);
                if (chosen && !chosen.available) {
                    return (phone.channel === "WHATSAPP" ? "WhatsApp messages are" : "Text messages are")
                        + " not set up yet, so nothing is sent to the mobile for now. The choice is kept.";
                }
                return "";
            },

            // ── Members of my Sakha (a Sakha admin and above) ───────
            stMQuery: "",
            stMResults: [],
            stMSearching: false,
            stMSearched: false,
            stMError: "",
            stMSelected: null,         // { user_account_pk, person_pk, sangha_sevi_id, person_name }
            stMPrefs: null,
            stMPrefsError: "",
            stMPwForm: EMPTY_MEMBER_PW(),
            stMPwLoading: false,
            stMPwError: "",
            stMPwSuccess: "",

            async stMSearch() {
                const q = this.stMQuery.trim();
                if (q.length < 2) { this.stMError = "Type at least two letters of a name or an ID."; return; }
                this.stMSearching = true;
                this.stMError = "";
                try {
                    const params = new URLSearchParams({ search: q, page: 1, page_size: 20 });
                    const res = await NSSAuth.apiFetch(`/api/v1/admin/users?${params}`);
                    if (!res.ok) throw new Error(await NSS.extractError(res));
                    this.stMResults = (await res.json()).users || [];
                    this.stMSearched = true;
                } catch (err) {
                    this.stMError = err.message || "The search did not work. Please try again.";
                } finally {
                    this.stMSearching = false;
                }
            },

            async stMPick(u) {
                this.stMSelected = u;
                this.stMPrefs = null;
                this.stMPrefsError = "";
                this.stMPwForm = EMPTY_MEMBER_PW();
                this.stMPwError = "";
                this.stMPwSuccess = "";
                try {
                    const res = await NSSAuth.apiFetch(`/api/v1/settings/members/${u.person_pk}/notifications`);
                    if (!res.ok) throw new Error(await NSS.extractError(res));
                    this.stMPrefs = await res.json();
                } catch (err) {
                    this.stMPrefsError = err.message || "This member's choices could not be loaded.";
                }
            },

            stMBack() {
                this.stMSelected = null;
                this.stMPrefs = null;
            },

            async stMTogglePref(category, channel) {
                const cell = this.stPrefCell(this.stMPrefs, category, channel);
                if (!cell || !cell.can_change || !this.stMSelected) return;
                this.stMPrefsError = "";
                try {
                    this.stMPrefs = await this._stPutPref(`/api/v1/settings/members/${this.stMSelected.person_pk}/notifications`,
                        category, channel, !cell.enabled);
                    this.showToast("Saved for " + (this.stMSelected.person_name || this.stMSelected.sangha_sevi_id) + ".");
                } catch (err) {
                    this.stMPrefsError = err.message || "The choice could not be saved.";
                }
            },

            // The member's password: the SAME reset the User Accounts page uses (email a temporary one, or type one).
            async stMResetPassword() {
                if (!this.stMSelected) return;
                this.stMPwError = "";
                this.stMPwSuccess = "";
                this.stMPwLoading = true;
                try {
                    const res = await NSSAuth.apiFetch(`/api/v1/admin/users/${this.stMSelected.user_account_pk}/reset-password`, {
                        method: "POST",
                        body: JSON.stringify(NSSPasswordDelivery.fields(this.stMPwForm, "new_password")),
                    });
                    const data = await res.json().catch(() => ({}));
                    if (!res.ok) { this.stMPwError = NSS.errorMessage(data, res.status); return; }
                    this.stMPwSuccess = data.message || "Password reset.";
                    this.stMPwForm = EMPTY_MEMBER_PW();
                } catch (err) {
                    this.stMPwError = err.message || "The password could not be reset.";
                } finally {
                    this.stMPwLoading = false;
                }
            },

            // ── App settings (NSS ERP Administrator) ────────────────
            stApp: null,               // { groups, settings, payment_refs, encryption_ready }
            stAppLoading: false,
            stAppError: "",
            stAppDraft: {},            // key -> what is typed in the box
            stAppBusyKey: "",
            stAppTestTo: "",
            stAppTesting: false,
            stAppTestMsg: "",
            stAppTestError: "",

            async stAppLoad() {
                this.stAppLoading = true;
                this.stAppError = "";
                try {
                    const res = await NSSAuth.apiFetch("/api/v1/settings/app");
                    if (!res.ok) throw new Error(await NSS.extractError(res));
                    this._stAppSet(await res.json());
                } catch (err) {
                    this.stAppError = err.message || "The app settings could not be loaded.";
                } finally {
                    this.stAppLoading = false;
                }
            },

            _stAppSet(data) {
                this.stApp = data;
                const draft = {};
                for (const s of data.settings) draft[s.key] = s.secret ? "" : (s.value || "");
                this.stAppDraft = draft;
            },

            stAppGroup(code) {
                return this.stApp ? this.stApp.settings.filter((s) => s.group === code) : [];
            },

            stAppSourceText(s) {
                if (s.unreadable) return "Saved here but can't be read - please enter it again";
                if (s.source === "PAGE") return s.secret ? "Set here" : "Saved here";
                if (s.source === "ENV") return s.secret ? "Set in the server environment" : "From the server environment";
                return "Not set";
            },

            stAppChanged(s) {
                const typed = (this.stAppDraft[s.key] || "").trim();
                return s.secret ? typed !== "" : typed !== (s.value || "");
            },

            async stAppSave(s) {
                const value = (this.stAppDraft[s.key] || "").trim();
                if (!value) return;
                this.stAppBusyKey = s.key;
                this.stAppError = "";
                try {
                    const res = await NSSAuth.apiFetch(`/api/v1/settings/app/${encodeURIComponent(s.key)}`, {
                        method: "PUT",
                        body: JSON.stringify({ value }),
                    });
                    if (!res.ok) throw new Error(await NSS.extractError(res));
                    this._stAppSet(await res.json());
                    this.showToast(s.label + " saved.");
                } catch (err) {
                    this.stAppError = err.message || "The setting could not be saved.";
                } finally {
                    this.stAppBusyKey = "";
                }
            },

            async stAppClear(s) {
                const ok = await NSSDialog.confirm(
                    `Clear "${s.label}"? The server environment's value (if any) will be used again.`,
                    { title: "Clear setting", confirmText: "Clear" }
                );
                if (!ok) return;
                this.stAppBusyKey = s.key;
                this.stAppError = "";
                try {
                    const res = await NSSAuth.apiFetch(`/api/v1/settings/app/${encodeURIComponent(s.key)}`, { method: "DELETE" });
                    if (!res.ok) throw new Error(await NSS.extractError(res));
                    this._stAppSet(await res.json());
                    this.showToast(s.label + " cleared.");
                } catch (err) {
                    this.stAppError = err.message || "The setting could not be cleared.";
                } finally {
                    this.stAppBusyKey = "";
                }
            },

            async stAppTest() {
                this.stAppTesting = true;
                this.stAppTestMsg = "";
                this.stAppTestError = "";
                try {
                    const res = await NSSAuth.apiFetch("/api/v1/settings/app/test-email", {
                        method: "POST",
                        body: JSON.stringify({ to: this.stAppTestTo.trim() || null }),
                    });
                    const data = await res.json().catch(() => ({}));
                    if (!res.ok) { this.stAppTestError = NSS.errorMessage(data, res.status); return; }
                    this.stAppTestMsg = `Test email sent to ${data.sent_to} through ${data.provider}. Check that inbox (and Spam).`;
                } catch (err) {
                    this.stAppTestError = err.message || "The test email could not be sent.";
                } finally {
                    this.stAppTesting = false;
                }
            },
        };
    }

    // Copy property DESCRIPTORS (getters stay getters) and never overwrite what the host has (audit-diagnostics.js pattern).
    // The System section's code comes with it (system-settings.js), so a host installs one thing.
    function install(target) {
        const source = settingsMixin();
        for (const key of Object.keys(source)) {
            if (Object.prototype.hasOwnProperty.call(target, key)) continue;
            Object.defineProperty(target, key, Object.getOwnPropertyDescriptor(source, key));
        }
        return window.NSSSystemSettings.install(target);
    }

    window.NSSSettings = { install, SECTIONS };
})();
