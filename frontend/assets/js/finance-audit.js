/**
 * Finance "Annual Audit" tab (Tier 12, owner request 2026-11-26; Bye-Law Section G, REF-003-G) - the audit of the Kendra's accounts.
 *
 * "The Accounts of the Kendra Sangha shall be audited every year by appointing a qualified Auditor by the Governing Body and the Audit Report shall be
 * placed first before the Governing Body and then in the combined meeting of the Governing Body and the Advisory Board for their approval only after
 * which the same will be placed before the General Body of the Kendra Sangha by the Secretary."
 * The screen walks the five steps the server enforces (api/services/finance_audit.py is the ONE home of the rules):
 *   Auditor appointed -> Report received -> Placed before the Governing Body -> Approved by the combined meeting -> Placed before the General Body.
 * The steps the Bye-Law places in a meeting (appointment, Governing Body, approval, General Body) name the HELD meeting and its decision
 * (SOL-GOV-006 M-17) - or, the convening body's Secretary only, record that meeting in the same save (M-18) - through the shared
 * meeting link of governance-meetings.js (gmLink*); the step's date is the meeting's. None can be skipped. Any financial year may be audited, whatever its status. Placing the report before
 * the Governing Body files a numbered letter to the Advisory Board in Correspondence by itself. The Parichalak's personal expenditure is not subject to
 * audit (Bye-Law clause 17) and is only shown, never counted.
 *
 * A seventh Finance mixin, mixed into `adminPanel()` (admin.js) beside the others, using their helpers (_finGet / _finSend / _finNote / finBadge /
 * finDate / finMoney / finLoadYears / canManageFinance / finKendraSide). The page decides nothing about who may act: the server checks FINANCE_VIEW /
 * FINANCE_MANAGE and admin scope on the Kendra (a Sakha admin simply sees no audit, and the sidebar hides the tab from them).
 */
(function () {
    "use strict";

    const STEPS = [
        { key: "APPOINTED", label: "Auditor appointed by the Governing Body" },
        { key: "REPORT_RECEIVED", label: "Audit Report received" },
        { key: "PLACED_BEFORE_GB", label: "Placed before the Governing Body" },
        { key: "APPROVED", label: "Approved by the combined meeting" },
        { key: "PLACED_BEFORE_GENERAL_BODY", label: "Placed before the General Body" },
    ];
    // The central Mahila Sangha's audit (Mahila Bye-Law clause 9, owner 2026-12-09): the Governing Body gives its final approval itself - no placement, no combined meeting.
    const MAHILA_STEPS = [
        { key: "APPOINTED", label: "Auditor appointed by the Governing Body" },
        { key: "REPORT_RECEIVED", label: "Audit Report received" },
        { key: "APPROVED", label: "Approved by the Governing Body" },
        { key: "PLACED_BEFORE_GENERAL_BODY", label: "Placed before the General Body" },
    ];
    const today = () => new Date().toISOString().slice(0, 10);
    // Which meeting each step happens in (meeting_service.STEP_MEETINGS purposes; the same table as finance_audit.STEP_PURPOSE, parity-tested).
    const PURPOSE = {
        KENDRA: { APPOINTED: "KENDRA_GOVERNING_BODY", PLACED_BEFORE_GB: "KENDRA_GOVERNING_BODY", APPROVED: "COMBINED", PLACED_BEFORE_GENERAL_BODY: "GENERAL_BODY" },
        MAHILA: { APPOINTED: "MAHILA_GOVERNING_BODY", APPROVED: "MAHILA_GOVERNING_BODY", PLACED_BEFORE_GENERAL_BODY: "MAHILA_GENERAL_BODY" },
    };
    const purposeOf = (basis, step) => (PURPOSE[basis] || PURPOSE.KENDRA)[step];
    const link = (purpose) => NSSGovMeetings.newLink(purpose);
    const newStart = (basis = "KENDRA") => ({ show: false, org: "", year: "", name: "", firm: "", notes: "", link: link(purposeOf(basis, "APPOINTED")), saving: false, error: "" });
    const newReport = () => ({ reference: "", date: "", link: "", saving: false, error: "" });
    const newStep = (basis, step) => ({ link: link(purposeOf(basis, step)), saving: false, error: "" });
    const newFix = () => ({ show: false, name: "", firm: "", report: "", link: "", reason: "", saving: false, error: "" });

    function financeAuditMixin() {
        return {
            finAudits: [], finAuditsLoading: false, finAuditsError: "",
            finAudit: null,                            // the open audit (GET /audits/{pk})
            finAuditError: "",
            finAuditStart: newStart(), finAuditReport: newReport(), finAuditGb: newStep("KENDRA", "PLACED_BEFORE_GB"),
            finAuditApproval: newStep("KENDRA", "APPROVED"), finAuditGeneral: newStep("KENDRA", "PLACED_BEFORE_GENERAL_BODY"),
            finAuditFix: newFix(),

            finAuditLabel(state) { return NSS.financeStatusLabel(state); },
            get finAuditToday() { return today(); },
            // The tab is the Kendra's and the central Mahila Sangha's (the sidebar shows it only to someone whose scope reaches one of them); the server checks scope on every call.
            get finAuditCanAct() { return this.canManageFinance && (this.finKendraSide || !!this.finMahilaOrg); },
            get finAuditIsMahila() { return !!this.finAudit && this.finAudit.audit_basis === "MAHILA"; },
            // Whose audit may be started here: the Kendra (empty value = the server's default Kendra) and / or the central Mahila Sangha, whichever the caller's scope reaches.
            get finAuditHolders() {
                const out = [];
                if (this.finKendraSide) out.push({ value: "", label: "The Kendra" });
                if (this.finMahilaOrg) out.push({ value: this.finMahilaOrg.organization_pk, label: this.finMahilaOrg.organization_name });
                return out;
            },
            get finAuditSteps() {
                const list = this.finAuditIsMahila ? MAHILA_STEPS : STEPS;
                const at = this.finAudit ? list.findIndex((s) => s.key === this.finAudit.status) : -1;
                const last = list.length - 1;
                return list.map((s, i) => ({ ...s, done: i < at || (i === at && i === last), current: i === at && i !== last }));
            },
            // Any year may be audited (owner 2026-11-26), but each Sangha has one audit a year: the years the chosen Sangha has none for yet, newest first.
            get finAuditYearChoices() {
                const org = this.finAuditStart.org || (this.finKendraSide ? "" : (this.finMahilaOrg ? this.finMahilaOrg.organization_pk : ""));
                const kendraRows = (a) => a.audit_basis !== "MAHILA";
                const taken = new Set(this.finAudits.filter((a) => (org ? a.organization_pk === org : kendraRows(a))).map((a) => a.financial_year_pk));
                return [...(this.finYears || [])].filter((y) => !taken.has(y.financial_year_pk))
                    .sort((a, b) => String(b.year_code).localeCompare(String(a.year_code)));
            },

            async finAuditEnter() {
                this.finAudit = null; this.finAuditError = "";
                this.finAuditStart = newStart(); this.finAuditFix = newFix();
                await Promise.all([this.finLoadYears(), this.finAuditsLoad()]);
            },
            async finAuditsLoad(opts = {}) {
                if (!opts.silent) { this.finAuditsLoading = true; this.finAuditsError = ""; }
                try {
                    this.finAudits = (await this._finGet("/audits")).items;
                } catch (err) {
                    if (!opts.silent) this.finAuditsError = err.message || "Failed to load the audits.";
                } finally {
                    this.finAuditsLoading = false;
                }
            },
            async finAuditOpen(pk) {
                this.finAuditError = "";
                try {
                    this._finAuditSet(await this._finGet(`/audits/${pk}`));
                } catch (err) {
                    this.finAuditError = err.message || "Failed to load it.";
                }
            },
            finAuditClose() {
                this.finAudit = null; this.finAuditError = "";
                return this.finAuditsLoad({ silent: true });
            },
            // The open one changed: show the server's new picture and reset the forms that belonged to the old one.
            // The step forms name the meeting of THIS audit's basis (Kendra / Mahila); the one the Bye-Law asks for now loads its held meetings.
            _finAuditSet(detail) {
                this.finAudit = detail;
                const basis = (detail && detail.audit_basis) || "KENDRA";
                this.finAuditReport = newReport();
                this.finAuditGb = newStep(basis, "PLACED_BEFORE_GB");
                this.finAuditApproval = newStep(basis, "APPROVED");
                this.finAuditGeneral = newStep(basis, "PLACED_BEFORE_GENERAL_BODY");
                this.finAuditFix = newFix();
                const next = detail && { REPORT_RECEIVED: basis === "MAHILA" ? this.finAuditApproval : this.finAuditGb,
                    PLACED_BEFORE_GB: this.finAuditApproval, APPROVED: this.finAuditGeneral }[detail.status];
                if (next) this.gmLinkLoad(next.link);
            },

            // ── Start: the Governing Body appoints the Auditor ─────
            finAuditStartOpen() {
                // A caller who reaches only the Mahila Sangha starts ITS audit (the server's default would be the Kendra).
                const only = !this.finKendraSide && this.finMahilaOrg ? this.finMahilaOrg.organization_pk : "";
                this.finAuditStart = { ...newStart(only ? "MAHILA" : "KENDRA"), show: true, org: only };
                this.gmLinkLoad(this.finAuditStart.link);
            },
            // Whose accounts decides which Governing Body appointed the Auditor: the link starts again for that body.
            finAuditStartOrgChanged() {
                const f = this.finAuditStart;
                f.year = "";
                f.link = link(purposeOf(f.org && this.finMahilaOrg && f.org === this.finMahilaOrg.organization_pk ? "MAHILA" : "KENDRA", "APPOINTED"));
                this.gmLinkLoad(f.link);
            },
            finAuditStartCancel() { this.finAuditStart = newStart(); },
            async finAuditStartSubmit() {
                const f = this.finAuditStart;
                if (!f.year) { f.error = "Choose the financial year."; return; }
                if (!f.name.trim()) { f.error = "Enter the Auditor's name."; return; }
                const meeting = this.gmLinkPayload(f.link);
                if (meeting.error) { f.error = meeting.error; return; }
                f.saving = true; f.error = "";
                try {
                    const detail = await this._finSend("POST", "/audits", {
                        financial_year_pk: f.year, organization_pk: f.org || null, auditor_name: f.name.trim(), auditor_firm: f.firm.trim() || null,
                        meeting: meeting.meeting, notes: f.notes.trim() || null,
                    });
                    this.finAuditStart = newStart();
                    this._finAuditSet(detail);
                    this._finNote("The audit has begun: the Governing Body's appointment of the Auditor is on record.");
                } catch (err) {
                    f.error = err.message || "Could not start the audit.";
                } finally {
                    f.saving = false;
                }
            },

            // One step of the chain: validate what the page can, send (the caller supplies the request, so every path is written out where it is used),
            // show the server's new picture. The server decides everything else.
            async _finAuditStep(form, send, note, check) {
                const problem = check();
                if (problem) { form.error = problem; return; }
                form.saving = true; form.error = "";
                try {
                    this._finAuditSet(await send(this.finAudit.finance_year_audit_pk));
                    this._finNote(note);
                } catch (err) {
                    form.error = err.message || "Could not record it.";
                } finally {
                    form.saving = false;
                }
            },
            finAuditReportSubmit() {
                const f = this.finAuditReport;
                return this._finAuditStep(f, (pk) => this._finSend("POST", `/audits/${pk}/report`, { report_reference: f.reference.trim(), report_date: f.date, report_link: f.link.trim() || null }),
                    "The Audit Report is on record.", () => !f.reference.trim() ? "Enter the Audit Report's reference." : !f.date ? "Enter the date of the report."
                        : f.link.trim() && !/^https:\/\//i.test(f.link.trim()) ? "The link must start with https://." : "");
            },
            // The three meeting steps send the meeting link (M-17 / M-18); the page checks only that one is named.
            finAuditGbSubmit() {
                const f = this.finAuditGb, m = this.gmLinkPayload(f.link);
                return this._finAuditStep(f, (pk) => this._finSend("POST", `/audits/${pk}/governing-body`, { meeting: m.meeting }),
                    "Placed before the Governing Body. A numbered letter to the Advisory Board has been filed in Correspondence for the combined meeting.",
                    () => m.error || "");
            },
            finAuditApprovalSubmit() {
                const f = this.finAuditApproval, m = this.gmLinkPayload(f.link);
                return this._finAuditStep(f, (pk) => this._finSend("POST", `/audits/${pk}/approval`, { meeting: m.meeting }),
                    this.finAuditIsMahila ? "The Governing Body's approval is on record." : "The combined meeting's approval is on record.",
                    () => m.error || "");
            },
            async finAuditGeneralSubmit() {
                const f = this.finAuditGeneral, m = this.gmLinkPayload(f.link);
                if (m.error) { f.error = m.error; return; }
                const ok = await NSSDialog.confirm(
                    "Record that the Secretary placed the approved Audit Report before the General Body? This is the last step.",
                    { title: "Place before the General Body", confirmText: "Record", confirmClass: "primary" });
                if (!ok) return;
                return this._finAuditStep(f, (pk) => this._finSend("POST", `/audits/${pk}/general-body`, { meeting: m.meeting }),
                    "The audit is complete: the report has been placed before the General Body.", () => "");
            },

            // ── Correct recorded text (with a reason; the status does not move) ──
            finAuditFixOpen() {
                const a = this.finAudit;
                this.finAuditFix = { ...newFix(), show: true, name: a.auditor_name || "", firm: a.auditor_firm || "",
                    report: a.report_reference || "", link: a.report_link || "" };
            },
            async finAuditFixSubmit() {
                const f = this.finAuditFix, a = this.finAudit;
                if (!f.reason.trim()) { f.error = "Say why it is being corrected."; return; }
                // Send only what differs from the record, so the server's "nothing to correct" is a real signal.
                const body = {};
                const same = (now, was) => (now || "").trim() === (was || "").trim();
                if (!same(f.name, a.auditor_name)) body.auditor_name = f.name.trim();
                if (!same(f.firm, a.auditor_firm)) body.auditor_firm = f.firm.trim();
                if (a.report_reference && !same(f.report, a.report_reference)) body.report_reference = f.report.trim();
                if (a.report_reference && !same(f.link, a.report_link)) body.report_link = f.link.trim();
                if (Object.keys(body).length === 0) { f.error = "Nothing has been changed."; return; }
                f.saving = true; f.error = "";
                try {
                    this._finAuditSet(await this._finSend("POST", `/audits/${a.finance_year_audit_pk}/correct`, { ...body, reason: f.reason.trim() }));
                    this._finNote("Corrected. The old and new text are kept in the audit trail.");
                } catch (err) {
                    f.error = err.message || "Could not correct it.";
                } finally {
                    f.saving = false;
                }
            },

            // Live refresh (finance.js finLiveBusy / finLiveReload): never replace the page under a form that is being filled in.
            finAuditBusy() {
                return [this.finAuditStart, this.finAuditFix].some((f) => f.show || f.saving)
                    || [this.finAuditGb, this.finAuditApproval, this.finAuditGeneral].some((f) => f.saving || this.gmLinkBusy(f.link))
                    || this.finAuditReport.saving || ["date", "reference", "link"].some((k) => String(this.finAuditReport[k] || "").trim() !== "");
            },
            async finAuditReload() {
                if (!this.finAudit) return this.finAuditsLoad({ silent: true });
                try { this._finAuditKeepForms(await this._finGet(`/audits/${this.finAudit.finance_year_audit_pk}`)); }
                catch { /* the open audit stays as it was; a manual reopen explains */ }
            },
            _finAuditKeepForms(detail) { this.finAudit = detail; },
        };
    }

    window.NSSFinanceAudit = {
        install(target) {
            const descriptors = Object.getOwnPropertyDescriptors(financeAuditMixin());
            for (const key of Object.keys(descriptors)) {
                if (Object.prototype.hasOwnProperty.call(target, key)) continue;
                Object.defineProperty(target, key, descriptors[key]);
            }
            return target;
        },
    };
})();
