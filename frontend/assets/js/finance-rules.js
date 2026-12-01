/**
 * Finance "Approval Rules" tab (Tier 12, owner decisions 2026-11-27 / 2026-11-30; SOL-FIN-006).
 *
 * WHO approves a finance record is data - but only the FINANCIAL part: an organization's own copy of the rule, else the default of its
 * organization type, naming the seats in order (api/services/finance_rules.py reads it, api/services/finance_rule_change.py holds the rules
 * of CHANGING it). Everything about the seats belongs to Governance and is shown, never kept here: which posts a body has, who sits in a seat
 * now and who has been named to act on its behalf (owner decision 2026-12-01). This screen shows the rule in force - each step with its seat,
 * who sits in it now, and where it comes from (a Bye-Law row is locked) - and lets the right person PROPOSE a change. A proposal takes effect
 * only with the approval of that organization's President (for a level default, the Kendra President); a President's own proposal is an
 * approval. The page decides nothing: the server checks the seat or the role on every call and says so in plain words.
 *
 * An eighth Finance mixin, mixed into `adminPanel()` (admin.js) beside the others, using their helpers (_finGet / _finSend / _finNote /
 * finBadge / finLabel / finSetupScopeOrg / isNssAdmin) and the shared organization picker (corrOnOrgQueryInput / corrSelectOrg / corrClearPicker).
 */
(function () {
    "use strict";

    const KINDS = [
        { key: "ENTRY", label: "Pranami in and out", help: "Who approves Pranami received (a donation, for example) or paid out (an expense, for example)." },
        { key: "TRANSFER", label: "Moving Pranami between accounts", help: "Who approves moving Pranami from one of this Sangha's accounts to another of its accounts." },
    ];
    const SOURCE_LABELS = { SOURCE_DERIVED: "Bye-Law", INTERPRETATION: "Reading of the Bye-Law", OWNER_RULE: "NSS rule" };
    const SOURCE_BADGES = { SOURCE_DERIVED: "badge-fin-approved", INTERPRETATION: "badge-fin-pending", OWNER_RULE: "badge-fin-neutral" };
    const newOrg = () => ({ query: "", results: [], searching: false, selected: null, typeCodes: [] });
    const newEdit = () => ({ show: false, steps: [], reason: "", saving: false, error: "" });
    const newDecision = () => ({ remarks: "", saving: false, error: "" });

    // The steps of the proposal as the server wants them: nothing the page invented (locks, labels) goes over the wire.
    function stepsForServer(steps) {
        return steps.map((s, i) => ({
            step_no: i + 1, position_code: s.position_code, body_type_code: s.body_type_code, alone_within_limit: !!s.alone_within_limit,
        }));
    }
    // What the page can check before asking: the server checks everything again and is the authority.
    function editProblem(edit, current) {
        const steps = edit.steps;
        if (steps.length === 0) return "A rule needs at least one step.";
        if (steps[0].position_code !== "TREASURER") return "The first step is always the Treasurer's.";
        for (const [i, s] of steps.entries()) {
            if (!s.position_code) return `Choose the seat for step ${i + 1}.`;
        }
        if (new Set(steps.map((s) => s.position_code)).size !== steps.length) return "Each step must be approved by a different seat.";
        const same = JSON.stringify(stepsForServer(steps)) === JSON.stringify(stepsForServer(current));
        if (same) return "Nothing has been changed.";
        if (!edit.reason.trim()) return "Say why the rule is being changed.";
        return "";
    }

    function financeRulesMixin() {
        return {
            finRulesMode: "ORG",                      // ORG = one organization's own copy; DEFAULT = the starting rule of a type (NSS ERP Administrator)
            finRulesOrg: newOrg(), finRulesKind: "ENTRY", finRulesType: "", finRulesTypes: [],
            finRule: null, finRuleLoading: false, finRuleError: "",
            finRuleChanges: [], finRuleChange: null, finRuleChangeError: "", finRuleDecision: newDecision(),
            finRuleEdit: newEdit(),

            get finRulesKinds() { return KINDS; },
            get finRulesKindHelp() { return (KINDS.find((k) => k.key === this.finRulesKind) || {}).help || ""; },
            get finRulesCanPickDefaults() { return !!this.isNssAdmin; },
            // The organization whose rule is shown: a Sakha admin's own (chosen and locked), else the one picked.
            get finRulesOrgPk() {
                const own = this.finSetupScopeOrg;
                if (own) return own.organization_pk;
                return this.finRulesOrg.selected ? this.finRulesOrg.selected.organization_pk : "";
            },
            get finRulesHasTarget() { return this.finRulesMode === "DEFAULT" ? !!this.finRulesType : !!this.finRulesOrgPk; },
            finRuleSourceLabel(kind) { return SOURCE_LABELS[kind] || kind; },
            finRuleSourceBadge(kind) { return SOURCE_BADGES[kind] || "badge-muted"; },
            finRuleSeat(code) {
                const o = ((this.finRule && this.finRule.seat_options) || []).find((s) => s.position_code === code);
                return o ? o.position_name : NSS.codeLabel(code);
            },
            // Who sits in a seat NOW, in words: the person acting on behalf (an absent or vacant seat, named under Governance) when there is one.
            finRuleHolder(code) {
                const o = ((this.finRule && this.finRule.seat_options) || []).find((s) => s.position_code === code);
                if (!o) return "";
                if (o.holder_name) return o.holder_name + (o.is_acting ? (o.substantive_name ? ` (acting for ${o.substantive_name})` : " (acting)") : "");
                return o.is_vacant ? "vacant" : "";
            },
            // A seat in a dropdown: the title and, when an organization is shown, the office-bearer ("President — Name", "Treasurer — vacant").
            finRuleSeatOption(o) {
                const who = this.finRuleHolder(o.position_code);
                return who ? `${o.position_name} — ${who}` : o.position_name;
            },
            // A new step needs a seat no other step has: when every post of the body is used (a Sakha has three), there is nothing to add.
            get finRuleCanAddStep() {
                const e = this.finRuleEdit;
                const used = new Set(e.steps.map((s) => s.position_code).filter(Boolean));
                const free = ((this.finRule && this.finRule.seat_options) || []).filter((o) => !used.has(o.position_code));
                return e.steps.length < 5 && free.length > e.steps.filter((s) => !s.position_code).length;
            },
            // The seats step *i* may choose: not one already chosen by another step (each step has a different seat), but always its own.
            finRuleSeatChoices(i) {
                const taken = new Set(this.finRuleEdit.steps.filter((_, j) => j !== i).map((s) => s.position_code).filter(Boolean));
                return ((this.finRule && this.finRule.seat_options) || []).filter((o) => !taken.has(o.position_code));
            },
            finRuleChangeRowLabel(c) {
                return `${c.change_reference} · ${(KINDS.find((k) => k.key === c.record_kind) || {}).label || c.record_kind}`;
            },

            // ── Enter / load ──────────────────────────────────────
            async finRulesEnter() {
                this.finRule = null; this.finRuleError = ""; this.finRuleChange = null; this.finRuleChangeError = "";
                this.finRuleEdit = newEdit(); this.finRuleDecision = newDecision();
                const own = this.finSetupScopeOrg;
                if (own) { this.finRulesOrg.selected = own; this.finRulesOrg.query = own.organization_name; }
                if (this.finRulesCanPickDefaults && this.finRulesTypes.length === 0) {
                    try { this.finRulesTypes = (await this._finGet("/approval-rules/types")).items; } catch { /* the picker stays empty; a retry reopens the tab */ }
                }
                if (this.finRulesHasTarget) await this.finRulesLoad();
            },
            finRulesSetMode(mode) {
                this.finRulesMode = mode;
                this.finRule = null; this.finRuleError = ""; this.finRuleChange = null; this.finRuleChanges = []; this.finRuleEdit = newEdit();
                if (this.finRulesHasTarget) return this.finRulesLoad();
            },
            finRulesSetKind(kind) {
                this.finRulesKind = kind;
                this.finRuleChange = null; this.finRuleEdit = newEdit();
                if (this.finRulesHasTarget) return this.finRulesLoad();
            },
            finRulesPickOrg(org) {
                this.corrSelectOrg(this.finRulesOrg, org);
                return this.finRulesLoad();
            },
            finRulesClearOrg() {
                this.corrClearPicker(this.finRulesOrg);
                this.finRule = null; this.finRuleChanges = []; this.finRuleChange = null; this.finRuleEdit = newEdit();
            },
            async finRulesLoad(opts = {}) {
                if (!this.finRulesHasTarget) return;
                if (!opts.silent) { this.finRuleLoading = true; this.finRuleError = ""; }
                try {
                    const params = { record_kind: this.finRulesKind };
                    this.finRule = this.finRulesMode === "DEFAULT"
                        ? await this._finGet("/approval-rules/defaults", { ...params, organization_type_code: this.finRulesType })
                        : await this._finGet("/approval-rules", { ...params, organization_pk: this.finRulesOrgPk });
                    await this.finRuleChangesLoad();
                } catch (err) {
                    if (!opts.silent) { this.finRule = null; this.finRuleError = err.message || "Failed to load the rule."; }
                } finally {
                    this.finRuleLoading = false;
                }
            },
            async finRuleChangesLoad() {
                try {
                    const items = (await this._finGet("/approval-rule-changes", this.finRulesMode === "DEFAULT" ? {} : { organization_pk: this.finRulesOrgPk })).items;
                    this.finRuleChanges = this.finRulesMode === "DEFAULT" ? items.filter((c) => !c.organization_pk && c.organization_type_code === this.finRulesType) : items;
                } catch {
                    this.finRuleChanges = [];
                }
            },

            // ── Propose a change ──────────────────────────────────
            finRuleEditOpen() {
                if (!this.finRule) return;
                this.finRuleEdit = {
                    ...newEdit(), show: true,
                    steps: this.finRule.steps.map((s) => ({
                        position_code: s.position_code, body_type_code: s.body_type_code, alone_within_limit: s.alone_within_limit,
                        locked: s.is_locked, source_kind: s.source_kind, source_reference: s.source_reference,
                    })),
                };
            },
            finRuleEditCancel() { this.finRuleEdit = newEdit(); },
            finRuleEditAddStep() {
                const e = this.finRuleEdit;
                e.steps.push({ position_code: "", body_type_code: e.steps[0].body_type_code, alone_within_limit: false, locked: false,
                               source_kind: "OWNER_RULE", source_reference: null });
            },
            finRuleEditRemoveStep(i) {
                const e = this.finRuleEdit;
                if (e.steps.length > 1 && i === e.steps.length - 1 && !e.steps[i].locked) e.steps.splice(i, 1);
            },
            async finRuleEditSubmit() {
                const e = this.finRuleEdit;
                const problem = editProblem(e, this.finRule.steps);
                if (problem) { e.error = problem; return; }
                e.saving = true; e.error = "";
                try {
                    const body = {
                        record_kind: this.finRulesKind, steps: stepsForServer(e.steps), reason: e.reason.trim(),
                        ...(this.finRulesMode === "DEFAULT" ? { organization_type_code: this.finRulesType } : { organization_pk: this.finRulesOrgPk }),
                    };
                    const made = await this._finSend("POST", "/approval-rule-changes", body);
                    this.finRuleEdit = newEdit();
                    this._finNote(made.message || "Proposed.");
                    await this.finRulesLoad({ silent: true });
                    this.finRuleChange = made;
                } catch (err) {
                    e.error = err.message || "Could not propose the change.";
                } finally {
                    e.saving = false;
                }
            },

            // ── One proposal: read, decide, withdraw ──────────────
            async finRuleChangeOpen(pk) {
                this.finRuleChangeError = ""; this.finRuleDecision = newDecision();
                try {
                    this.finRuleChange = await this._finGet(`/approval-rule-changes/${pk}`);
                } catch (err) {
                    this.finRuleChangeError = err.message || "Failed to load the proposal.";
                }
            },
            finRuleChangeClose() { this.finRuleChange = null; this.finRuleChangeError = ""; this.finRuleDecision = newDecision(); },
            async finRuleChangeAct(action) {
                const c = this.finRuleChange, d = this.finRuleDecision;
                if (!c) return;
                if (action === "reject" && !d.remarks.trim()) { d.error = "Give a reason when you reject a change."; return; }
                d.saving = true; d.error = "";
                try {
                    const pk = c.finance_approval_rule_change_pk, body = { remarks: d.remarks.trim() || null };
                    // each action is its own literal request, so every path is written out where it is used
                    const send = {
                        approve: () => this._finSend("POST", `/approval-rule-changes/${pk}/approve`, body),
                        reject: () => this._finSend("POST", `/approval-rule-changes/${pk}/reject`, body),
                        withdraw: () => this._finSend("POST", `/approval-rule-changes/${pk}/withdraw`, body),
                    }[action];
                    const done = await send();
                    this.finRuleDecision = newDecision();
                    this.finRuleChange = done;
                    this._finNote(done.message || "Done.");
                    await this.finRulesLoad({ silent: true });
                } catch (err) {
                    d.error = err.message || "Could not record it.";
                } finally {
                    d.saving = false;
                }
            },

            // Live refresh (finance.js finLiveBusy / finLiveReload): never replace the page under a form that is being filled in.
            finRulesBusy() {
                return this.finRuleEdit.show || this.finRuleEdit.saving || this.finRuleDecision.saving || this.finRuleDecision.remarks.trim() !== "";
            },
            async finRulesReload() {
                await this.finRulesLoad({ silent: true });
                if (this.finRuleChange) {
                    try { this.finRuleChange = await this._finGet(`/approval-rule-changes/${this.finRuleChange.finance_approval_rule_change_pk}`); } catch { /* it stays as it was */ }
                }
            },
        };
    }

    window.NSSFinanceRules = {
        install(target) {
            const descriptors = Object.getOwnPropertyDescriptors(financeRulesMixin());
            for (const key of Object.keys(descriptors)) {
                if (Object.prototype.hasOwnProperty.call(target, key)) continue;
                Object.defineProperty(target, key, descriptors[key]);
            }
            return target;
        },
        // exposed for the node-run tests: the pure parts
        _stepsForServer: stepsForServer,
        _editProblem: editProblem,
    };
})();
