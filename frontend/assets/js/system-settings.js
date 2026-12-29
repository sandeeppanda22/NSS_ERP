/**
 * NSS ERP — System Settings: the settings list, the ID sequences and the Festival Calendar
 * (owner 2026-12-29: moved from the admin console's System Settings tab to the Settings page).
 *
 * The SAME code that used to live in admin.js, moved here unchanged (one copy, no duplicate), installed
 * into the Settings page with NSSSystemSettings.install(target) - the property-descriptor pattern of
 * audit-diagnostics.js, so the getters (fcDatesFiltered, canManageSettings ...) stay live getters.
 * Needs from the host: currentUser (NSSLayout.mixin) and showToast(msg, type).
 * Endpoints (unchanged): /api/v1/foundation/system-settings, /id-sequences, /festival-calendar-dates.
 */
(function () {
    "use strict";

    function systemSettingsMixin() {
        return {
            get canManageSettings() {
                return this.currentUser &&
                    this.currentUser.permissions.includes("FOUNDATION_MANAGE");
            },

            // SOL-ARCH-013: adding/confirming festival calendar dates is a
            // narrower authority than general Foundation settings — only
            // NSS_ERP_ADMIN holds FOUNDATION_CALENDAR_MANAGE.
            get canManageCalendar() {
                return this.currentUser &&
                    this.currentUser.permissions.includes("FOUNDATION_CALENDAR_MANAGE");
            },

            // ═══════════════════════════════════════════════════════
            //  SYSTEM SETTINGS  (Tier-1 parity — settings + sequences)
            // ═══════════════════════════════════════════════════════
            ssSettings: [],
            ssSequences: [],
            ssSettingsLoading: false,
            settingsError: "",

            async loadSystemSettings() {
                // Always refetch on tab open (was latched behind a one-shot
                // `ssLoaded`). reloadSettings() already has its own in-flight
                // flag, so a double-click can't fire two overlapping loads.
                if (this.ssSettingsLoading) return;
                await this.reloadSettings();
            },

            // opts.silent (live refresh): no spinner/error flash. The Sequences panel is
            // re-read together with the settings but id_sequence_master is NOT on the
            // live feed (counter churn), so counter values refresh only with a settings change.
            async reloadSettings(opts = {}) {
                if (!opts.silent) this.ssSettingsLoading = true;
                try {
                    const [setRes, seqRes] = await Promise.all([
                        NSSAuth.apiFetch("/api/v1/foundation/settings"),
                        NSSAuth.apiFetch("/api/v1/foundation/sequences"),
                    ]);
                    if (setRes.status === 403 || seqRes.status === 403) {
                        if (!opts.silent) this.settingsError = "You do not have permission to view system settings.";
                        return;
                    }
                    if (setRes.ok) this.ssSettings = await setRes.json();
                    if (seqRes.ok) this.ssSequences = await seqRes.json();
                } catch (err) {
                    if (!opts.silent) this.settingsError = "Failed to load system settings.";
                } finally {
                    if (!opts.silent) this.ssSettingsLoading = false;
                }
            },

            // ── Setting add/edit modal ──────────────────────────────────
            ssModalOpen: false,
            ssModalMode: "edit",     // "edit" | "add"
            ssModalSaving: false,
            ssModalError: "",
            settingForm: { setting_key: "", setting_value: "", description: "", data_type: "STRING" },

            openEditSetting(s) {
                this.ssModalMode = "edit";
                this.ssModalError = "";
                this.settingForm = {
                    setting_key: s.setting_key,
                    setting_value: s.setting_value,
                    description: s.description || "",
                    data_type: s.data_type || "STRING",
                };
                this.ssModalOpen = true;
            },

            openAddSetting() {
                this.ssModalMode = "add";
                this.ssModalError = "";
                this.settingForm = { setting_key: "", setting_value: "", description: "", data_type: "STRING" };
                this.ssModalOpen = true;
            },

            closeSettingModal() {
                this.ssModalOpen = false;
            },

            async saveSetting() {
                this.ssModalError = "";
                const val = (this.settingForm.setting_value || "").trim();
                if (!val) { this.ssModalError = "Value is required."; return; }
                if (this.ssModalMode === "add" && !(this.settingForm.setting_key || "").trim()) {
                    this.ssModalError = "Key is required."; return;
                }
                this.ssModalSaving = true;
                try {
                    let res;
                    if (this.ssModalMode === "add") {
                        res = await NSSAuth.apiFetch("/api/v1/foundation/settings", {
                            method: "POST",
                            headers: { "Content-Type": "application/json" },
                            body: JSON.stringify({
                                setting_key: this.settingForm.setting_key.trim(),
                                setting_value: val,
                                data_type: this.settingForm.data_type,
                                description: this.settingForm.description.trim() || null,
                            }),
                        });
                    } else {
                        res = await NSSAuth.apiFetch(`/api/v1/foundation/settings/${encodeURIComponent(this.settingForm.setting_key)}`, {
                            method: "PATCH",
                            headers: { "Content-Type": "application/json" },
                            body: JSON.stringify({
                                setting_value: val,
                                description: this.settingForm.description.trim() || null,
                            }),
                        });
                    }
                    if (!res.ok) {
                        const data = await res.json().catch(() => ({}));
                        this.ssModalError = NSS.errorMessage(data, res.status);
                        return;
                    }
                    this.ssModalOpen = false;
                    await this.reloadSettings();
                    this.showToast(this.ssModalMode === "add" ? "Setting added." : "Setting updated.");
                } catch (err) {
                    this.ssModalError = err.message || "Failed to save setting.";
                } finally {
                    this.ssModalSaving = false;
                }
            },

            // ── Sequence add/edit modal ─────────────────────────────────
            seqModalOpen: false,
            seqModalMode: "edit",     // "edit" | "add"
            seqModalSaving: false,
            seqModalError: "",
            seqForm: { sequence_code: "", sequence_name: "", prefix: "", padding_length: 8, description: "" },

            openEditSequence(q) {
                this.seqModalMode = "edit";
                this.seqModalError = "";
                this.seqForm = {
                    sequence_code: q.sequence_code,
                    sequence_name: q.sequence_name || "",
                    prefix: q.prefix || "",
                    padding_length: (q.padding_length ?? 0),
                    description: q.description || "",
                };
                this.seqModalOpen = true;
            },

            openAddSequence() {
                this.seqModalMode = "add";
                this.seqModalError = "";
                this.seqForm = { sequence_code: "", sequence_name: "", prefix: "", padding_length: 8, description: "" };
                this.seqModalOpen = true;
            },

            closeSequenceModal() {
                this.seqModalOpen = false;
            },

            // Preview of the next identifier the sequence would mint, e.g. SKH00001.
            seqPreview() {
                const p = (this.seqForm.prefix || "").trim().toUpperCase();
                const pad = Number(this.seqForm.padding_length) || 0;
                return p + String(1).padStart(pad, "0");
            },

            async saveSequence() {
                this.seqModalError = "";
                const name = (this.seqForm.sequence_name || "").trim();
                const prefix = (this.seqForm.prefix || "").trim();
                const pad = Number(this.seqForm.padding_length);
                if (!name) { this.seqModalError = "Sequence name is required."; return; }
                if (!prefix) { this.seqModalError = "Prefix is required."; return; }
                if (!Number.isInteger(pad) || pad < 0 || pad > 12) {
                    this.seqModalError = "Padding must be a whole number between 0 and 12."; return;
                }
                if (this.seqModalMode === "add" && !(this.seqForm.sequence_code || "").trim()) {
                    this.seqModalError = "Sequence code is required."; return;
                }
                this.seqModalSaving = true;
                try {
                    let res;
                    if (this.seqModalMode === "add") {
                        res = await NSSAuth.apiFetch("/api/v1/foundation/sequences", {
                            method: "POST",
                            headers: { "Content-Type": "application/json" },
                            body: JSON.stringify({
                                sequence_code: this.seqForm.sequence_code.trim(),
                                sequence_name: name,
                                prefix: prefix,
                                padding_length: pad,
                                description: this.seqForm.description.trim() || null,
                            }),
                        });
                    } else {
                        res = await NSSAuth.apiFetch(`/api/v1/foundation/sequences/${encodeURIComponent(this.seqForm.sequence_code)}`, {
                            method: "PATCH",
                            headers: { "Content-Type": "application/json" },
                            body: JSON.stringify({
                                sequence_name: name,
                                prefix: prefix,
                                padding_length: pad,
                                description: this.seqForm.description.trim() || null,
                            }),
                        });
                    }
                    if (!res.ok) {
                        const data = await res.json().catch(() => ({}));
                        this.seqModalError = NSS.errorMessage(data, res.status);
                        return;
                    }
                    this.seqModalOpen = false;
                    await this.reloadSettings();
                    this.showToast(this.seqModalMode === "add" ? "Sequence added." : "Sequence updated.");
                } catch (err) {
                    this.seqModalError = err.message || "Failed to save sequence.";
                } finally {
                    this.seqModalSaving = false;
                }
            },

            // ═══════════════════════════════════════════════════════
            //  FESTIVAL CALENDAR  (SOL-ARCH-013) — nss.festival_calendar_date
            // ═══════════════════════════════════════════════════════
            fcDates: [],
            fcFestivals: [],
            fcLoading: false,
            fcError: "",
            fcFilterYear: "",

            // opts.silent (live refresh): no spinner/error flash; the year filter stays.
            async loadFestivalCalendar(opts = {}) {
                if (this.fcLoading) return;
                if (!opts.silent) { this.fcLoading = true; this.fcError = ""; }
                try {
                    const [fRes, dRes] = await Promise.all([
                        NSSAuth.apiFetch("/api/v1/foundation/festivals"),
                        NSSAuth.apiFetch("/api/v1/foundation/festival-calendar-dates"),
                    ]);
                    if (fRes.status === 403 || dRes.status === 403) {
                        if (!opts.silent) this.fcError = "You do not have permission to view the festival calendar.";
                        return;
                    }
                    if (fRes.ok) this.fcFestivals = await fRes.json();
                    if (dRes.ok) this.fcDates = await dRes.json();
                } catch (err) {
                    if (!opts.silent) this.fcError = "Failed to load the festival calendar.";
                } finally {
                    if (!opts.silent) this.fcLoading = false;
                }
            },

            get fcDatesFiltered() {
                if (!this.fcFilterYear) return this.fcDates;
                const y = Number(this.fcFilterYear);
                return this.fcDates.filter(d => d.calendar_year === y);
            },

            // ── Add/edit modal ──────────────────────────────────────────
            fcModalOpen: false,
            fcModalMode: "edit",     // "edit" | "add"
            fcModalSaving: false,
            fcModalError: "",
            fcForm: {
                festival_calendar_date_pk: null, festival_code: "DOLA_PURNIMA",
                calendar_year: new Date().getFullYear(), observed_date: "",
                is_confirmed: false, source_reference: "", remarks: "",
            },

            openAddFestivalDate() {
                this.fcModalMode = "add";
                this.fcModalError = "";
                this.fcForm = {
                    festival_calendar_date_pk: null, festival_code: "DOLA_PURNIMA",
                    calendar_year: new Date().getFullYear(), observed_date: "",
                    is_confirmed: false, source_reference: "", remarks: "",
                };
                this.fcModalOpen = true;
            },

            openEditFestivalDate(d) {
                this.fcModalMode = "edit";
                this.fcModalError = "";
                this.fcForm = {
                    festival_calendar_date_pk: d.festival_calendar_date_pk,
                    festival_code: d.festival_code,
                    calendar_year: d.calendar_year,
                    observed_date: d.observed_date,
                    is_confirmed: d.is_confirmed,
                    source_reference: d.source_reference || "",
                    remarks: d.remarks || "",
                };
                this.fcModalOpen = true;
            },

            closeFestivalDateModal() {
                this.fcModalOpen = false;
            },

            async saveFestivalDate() {
                this.fcModalError = "";
                if (!this.fcForm.observed_date) { this.fcModalError = "Observed date is required."; return; }
                const year = Number(this.fcForm.calendar_year);
                if (!Number.isInteger(year) || year < 1900 || year > 2200) {
                    this.fcModalError = "Calendar year must be between 1900 and 2200."; return;
                }
                this.fcModalSaving = true;
                try {
                    let res;
                    if (this.fcModalMode === "add") {
                        res = await NSSAuth.apiFetch("/api/v1/foundation/festival-calendar-dates", {
                            method: "POST",
                            headers: { "Content-Type": "application/json" },
                            body: JSON.stringify({
                                festival_code: this.fcForm.festival_code,
                                calendar_year: year,
                                observed_date: this.fcForm.observed_date,
                                is_confirmed: !!this.fcForm.is_confirmed,
                                source_reference: this.fcForm.source_reference.trim() || null,
                                remarks: this.fcForm.remarks.trim() || null,
                            }),
                        });
                    } else {
                        res = await NSSAuth.apiFetch(
                            `/api/v1/foundation/festival-calendar-dates/${encodeURIComponent(this.fcForm.festival_calendar_date_pk)}`,
                            {
                                method: "PATCH",
                                headers: { "Content-Type": "application/json" },
                                body: JSON.stringify({
                                    observed_date: this.fcForm.observed_date,
                                    is_confirmed: !!this.fcForm.is_confirmed,
                                    source_reference: this.fcForm.source_reference.trim() || null,
                                    remarks: this.fcForm.remarks.trim() || null,
                                }),
                            },
                        );
                    }
                    if (!res.ok) {
                        const data = await res.json().catch(() => ({}));
                        this.fcModalError = NSS.errorMessage(data, res.status);
                        return;
                    }
                    this.fcModalOpen = false;
                    await this.loadFestivalCalendar();
                    this.showToast(this.fcModalMode === "add" ? "Festival date recorded." : "Festival date updated.");
                } catch (err) {
                    this.fcModalError = err.message || "Failed to save festival date.";
                } finally {
                    this.fcModalSaving = false;
                }
            },

            // One-click confirm from the list row — no need to open the modal
            // just to flip is_confirmed TRUE once the admin has verified the date.
            async confirmFestivalDate(d) {
                try {
                    const res = await NSSAuth.apiFetch(
                        `/api/v1/foundation/festival-calendar-dates/${encodeURIComponent(d.festival_calendar_date_pk)}`,
                        {
                            method: "PATCH",
                            headers: { "Content-Type": "application/json" },
                            body: JSON.stringify({ is_confirmed: true }),
                        },
                    );
                    if (!res.ok) {
                        const data = await res.json().catch(() => ({}));
                        this.showToast(NSS.errorMessage(data, res.status), "error");
                        return;
                    }
                    await this.loadFestivalCalendar();
                    this.showToast("Festival date confirmed.");
                } catch (err) {
                    this.showToast("Failed to confirm festival date.", "error");
                }
            },
        };
    }

    window.NSSSystemSettings = {
        install(target) {
            const descriptors = Object.getOwnPropertyDescriptors(systemSettingsMixin());
            for (const key of Object.keys(descriptors)) {
                if (Object.prototype.hasOwnProperty.call(target, key)) continue;
                Object.defineProperty(target, key, descriptors[key]);
            }
            return target;
        },
    };
})();
