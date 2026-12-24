/**
 * NSS ERP - families, managed (owner 2026-12-23: "there is no option for admin to edit the family details ... it is scope based";
 * "yes everything").
 *
 * Two mixins, installed into the pages' Alpine objects (they never overwrite a member the page already has):
 *
 *   NSSFamilyEdit.install(target)       the ONE "Edit family details" pop-up (FAM-048: the family name and the remarks), used by
 *                                       the member dashboard (its own Family tab + the organization Family Register) and by the
 *                                       admin console's Family Directory. PATCH /api/v1/family/families/{pk}. A page that shows the
 *                                       family elsewhere refreshes it in `_famEditSaved(data)`.
 *   NSSFamilyDirectory.install(target)  the admin console's Family Directory tab (#famDir): every family in the admin's area (the
 *                                       list endpoint is scope-filtered), one family opened below its row with its members, head
 *                                       history and family admins, and every FAMILY_MANAGE action - edit details, add / remove a
 *                                       member, make a member the head, appoint / revoke a family admin (FAM-054: FAMILY_MANAGE
 *                                       also covers the head-only actions, so a family that lost its head can get a new one).
 *
 * The server decides every action (api/routers/family.py: head / family admin, or FAMILY_MANAGE limited to families whose effective
 * Sakha is in the admin's scope - ADMIN-BR-076); this page only shows the buttons to someone who can use them.
 */
(function () {
    "use strict";

    const API = "/api/v1/family";

    async function call(path, opts) {
        const res = await NSSAuth.apiFetch(path, opts);
        const data = await res.json().catch(() => ({}));
        if (!res.ok) throw new Error(NSS.errorMessage(data, res.status));
        return data;
    }
    const JSON_BODY = (method, body) => ({ method, body: JSON.stringify(body || {}) });

    function holds(page, permission) {
        return (((page.currentUser || page.user || (typeof NSSAuth !== "undefined" && NSSAuth.getCachedUser && NSSAuth.getCachedUser()) || {})
            .permissions) || []).includes(permission);
    }
    function personName(m) {
        return [m.first_name, m.middle_name, m.last_name].filter(Boolean).join(" ") || m.person_name || m.person_id || "";
    }

    function install(target, mixin) {
        const descriptors = Object.getOwnPropertyDescriptors(mixin());
        for (const key of Object.keys(descriptors)) {
            if (Object.prototype.hasOwnProperty.call(target, key)) continue;
            Object.defineProperty(target, key, descriptors[key]);
        }
        return target;
    }

    // ── 1. The edit pop-up (both pages) ───────────────────────────────────────────────────────────────
    function editMixin() {
        return {
            famEdit: { open: false, pk: null, family_id: "", name: "", remarks: "", saving: false, error: "" },
            // an administrator who may change families he does not belong to (the server still checks his area)
            get canEditOrgFamily() { return holds(this, "FAMILY_MANAGE"); },
            famEditOpen(f) {
                if (!f) return;
                this.famEdit = { open: true, pk: f.family_group_pk, family_id: f.family_id, name: f.family_name || "",
                                 remarks: f.remarks || "", saving: false, error: "" };
            },
            famEditClose() { this.famEdit.open = false; this.famEdit.error = ""; },
            async famEditSave() {
                const e = this.famEdit;
                if (!e.name.trim()) { e.error = "Give the family a name."; return; }
                e.saving = true; e.error = "";
                try {
                    const data = await call(`${API}/families/${e.pk}`, JSON_BODY("PATCH", { family_name: e.name.trim(), remarks: e.remarks.trim() }));
                    if (typeof this._famEditSaved === "function") this._famEditSaved(data);
                    this.famEditClose();
                } catch (err) {
                    e.error = err.message || "Could not save the family details.";
                } finally {
                    e.saving = false;
                }
            },
        };
    }

    // ── 2. The admin console's Family Directory ───────────────────────────────────────────────────────
    const emptyAdd = () => ({ open: false, q: "", results: [], searching: false, person: null, relation: "", memberPk: "",
                              graph: [], graphLoading: false, remarks: "", saving: false, error: "" });
    // Owner 2026-12-24: a new member is added by THREE things - the new person, the relation, an existing member ("Sushree -
    // Wife of - Sandeep"). The links are made by the SAME rules as the member's own Family tab (inferLinks below, moved from
    // dashboard.js), with the existing member as the viewer: relType is the RELATIONSHIP_TYPE code those rules take.
    const RELATIONS = [
        { code: "WIFE", relType: "SPOUSE", name: "Wife", gender: "FEMALE" }, { code: "HUSBAND", relType: "SPOUSE", name: "Husband", gender: "MALE" },
        { code: "SON", relType: "SON", name: "Son", gender: "MALE" }, { code: "DAUGHTER", relType: "DAUGHTER", name: "Daughter", gender: "FEMALE" },
        { code: "FATHER", relType: "FATHER", name: "Father", gender: "MALE" }, { code: "MOTHER", relType: "MOTHER", name: "Mother", gender: "FEMALE" },
        { code: "BROTHER", relType: "BROTHER", name: "Brother", gender: "MALE" }, { code: "SISTER", relType: "SISTER", name: "Sister", gender: "FEMALE" },
    ];

    function directoryMixin() {
        return {
            fd: { list: [], loading: false, error: "", search: "", status: "", limit: 200, selected: null, members: [], heads: [],
                  admins: [], headGraph: [], detailLoading: false, detailError: "", note: "", busy: false, add: emptyAdd() },
            _fdTimer: null,

            get fdCanView() { return holds(this, "FAMILY_VIEW"); },
            get fdCanManage() { return holds(this, "FAMILY_MANAGE"); },
            get fdFiltersActive() { return !!(this.fd.search.trim() || this.fd.status); },
            fdMemberName(m) { return personName(m); },
            fdCurrentMembers() { return (this.fd.members || []).filter((m) => m.is_current !== false); },
            fdIsFamilyAdmin(personPk) {
                return (this.fd.admins || []).some((a) => a.person_pk === personPk && !a.effective_to);
            },
            fdHeadName() {
                const h = this.fdCurrentMembers().find((m) => m.is_head);
                return h ? personName(h) : "—";
            },
            // "Mother", "Daughter-in-Law" ... from the family tree as seen by the head; the head is "Head"; the stored type when
            // the tree has no line to the person yet
            fdRelationLabel(m) {
                if (m.is_head) return "Head";
                const g = (this.fd.headGraph || []).find((x) => x.person_pk === m.person_pk);
                return (g && g.relationship_label) || m.relationship_type_name || m.relationship_type_code || "—";
            },

            async fdEnter() {
                await this.fdLoad();
            },
            async fdLoad(opts = {}) {
                if (!opts.silent) { this.fd.loading = true; this.fd.error = ""; }
                try {
                    const p = new URLSearchParams({ limit: String(this.fd.limit) });
                    if (this.fd.search.trim()) p.set("q", this.fd.search.trim());
                    if (this.fd.status) p.set("status_code", this.fd.status);
                    this.fd.list = await call(`${API}/families?${p}`);
                    if (this.fd.selected) {
                        const again = this.fd.list.find((f) => f.family_group_pk === this.fd.selected.family_group_pk);
                        if (again) { this.fd.selected = again; if (opts.silent) await this._fdLoadDetail(again, { silent: true }); }
                    }
                } catch (e) {
                    if (!opts.silent) this.fd.error = e.message || "Could not load the families.";
                } finally {
                    this.fd.loading = false;
                }
            },
            fdSearchInput() {
                clearTimeout(this._fdTimer);
                this._fdTimer = setTimeout(() => this.fdLoad(), 300);
            },
            fdClearFilters() { this.fd.search = ""; this.fd.status = ""; this.fdLoad(); },

            async fdSelect(f) {
                if (this.fd.selected && this.fd.selected.family_group_pk === f.family_group_pk) { this.fd.selected = null; return; }
                this.fd.selected = f; this.fd.note = "";
                await this._fdLoadDetail(f);
            },
            async _fdLoadDetail(f, opts = {}) {
                if (!opts.silent) { this.fd.detailLoading = true; this.fd.detailError = ""; this.fd.members = []; this.fd.heads = []; this.fd.admins = []; }
                try {
                    const pk = f.family_group_pk;
                    const [members, heads, admins] = await Promise.all([
                        call(`${API}/families/${pk}/members`),
                        call(`${API}/families/${pk}/head-history`),
                        call(`${API}/families/${pk}/admins`).catch(() => []),
                    ]);
                    if (!this.fd.selected || this.fd.selected.family_group_pk !== pk) return;
                    this.fd.members = members; this.fd.heads = heads; this.fd.admins = admins;
                    // the relations as the family tree names them, seen from the head (the same /graph the member's tab uses)
                    const head = (members || []).find((m) => m.is_head && m.is_current !== false);
                    this.fd.headGraph = head
                        ? await call(`${API}/families/${pk}/graph?viewer_person_pk=${encodeURIComponent(head.person_pk)}`).catch(() => [])
                        : [];
                } catch (e) {
                    this.fd.detailError = e.message || "Could not load this family.";
                } finally {
                    this.fd.detailLoading = false;
                }
            },
            async _fdAfterChange(note) {
                this.fd.note = note || "";
                await this.fdLoad({ silent: true });
                if (this.fd.selected) await this._fdLoadDetail(this.fd.selected, { silent: true });
            },
            // the shared edit pop-up saved: show the new name / remarks here
            _famEditSaved(data) {
                if (this.fd.selected && this.fd.selected.family_group_pk === data.family_group_pk) this.fd.selected = { ...this.fd.selected, ...data };
                this.fd.list = (this.fd.list || []).map((f) => (f.family_group_pk === data.family_group_pk ? { ...f, ...data } : f));
                this.fd.note = "The family details were saved.";
            },

            // ── the head, the family admins and removing a member ───────────────
            async _fdAct(question, opts, work, note) {
                const ok = await NSSDialog.confirm(question, opts);
                if (!ok) return;
                this.fd.busy = true; this.fd.detailError = "";
                try {
                    await work();
                    await this._fdAfterChange(note);
                } catch (e) {
                    this.fd.detailError = e.message || "That did not work.";
                } finally {
                    this.fd.busy = false;
                }
            },
            fdMakeHead(m) {
                const pk = this.fd.selected.family_group_pk;
                return this._fdAct(`Make ${personName(m)} the head of ${this.fd.selected.family_name}?`,
                    { title: "Change the family head", confirmText: "Make head" },
                    () => call(`${API}/families/${pk}/transfer-head`, JSON_BODY("POST", { person_pk: m.person_pk, remarks: "Changed by an administrator" })),
                    `${personName(m)} is now the head of the family.`);
            },
            fdToggleAdmin(m) {
                const pk = this.fd.selected.family_group_pk;
                const isAdmin = this.fdIsFamilyAdmin(m.person_pk);
                return this._fdAct(isAdmin ? `Remove ${personName(m)} as a family admin?` : `Make ${personName(m)} a family admin?`,
                    { title: isAdmin ? "Revoke family admin" : "Appoint family admin", confirmText: isAdmin ? "Revoke" : "Appoint",
                      confirmClass: isAdmin ? "danger" : "primary" },
                    () => call(`${API}/families/${pk}/admins`, JSON_BODY(isAdmin ? "DELETE" : "POST", { person_pk: m.person_pk })),
                    isAdmin ? `${personName(m)} is no longer a family admin.` : `${personName(m)} is now a family admin.`);
            },
            fdRemoveMember(m) {
                const pk = this.fd.selected.family_group_pk;
                return this._fdAct(`Remove ${personName(m)} from ${this.fd.selected.family_name}? The history is kept.`,
                    { title: "Remove a member", confirmText: "Remove", confirmClass: "danger" },
                    () => call(`${API}/families/${pk}/members`, JSON_BODY("DELETE", { person_pk: m.person_pk })),
                    `${personName(m)} was removed from the family.`);
            },

            // ── adding a member: find the person, choose the relationship, optionally link him in the tree ──
            fdAddOpen() { this.fd.add = { ...emptyAdd(), open: true }; },
            fdAddClose() { clearTimeout(this._fdAddTimer); this.fd.add = emptyAdd(); },
            fdAddSearch() {
                const a = this.fd.add;
                clearTimeout(this._fdAddTimer);
                const q = a.q.trim();
                if (q.length < 2) { a.results = []; a.searching = false; return; }
                a.searching = true;
                this._fdAddTimer = setTimeout(async () => {
                    try {
                        const data = await call(`/api/v1/person/search-selectable?q=${encodeURIComponent(q)}&limit=10`);
                        const inFamily = new Set(this.fdCurrentMembers().map((m) => m.person_pk));
                        if (this.fd.add.q.trim() === q) this.fd.add.results = (data.persons || []).filter((p) => !inFamily.has(p.person_pk));
                    } catch (e) {
                        this.fd.add.results = []; this.fd.add.error = e.message || "Could not search.";
                    } finally {
                        this.fd.add.searching = false;
                    }
                }, 300);
            },
            fdAddPick(p) { this.fd.add.person = p; this.fd.add.results = []; this.fd.add.q = ""; this.fd.add.relation = ""; this.fd.add.error = ""; },
            fdAddPersonName() { return this.fd.add.person ? personName(this.fd.add.person) : ""; },
            // the relation words that fit the person's recorded gender (all of them when it is not recorded)
            fdRelationChoices() {
                const p = this.fd.add.person || {};
                const g = (p.gender_code || p.gender_name || "").toUpperCase();
                return RELATIONS.filter((r) => !g || (g !== "MALE" && g !== "FEMALE") || r.gender === g);
            },
            fdAddSentence() {
                const a = this.fd.add, r = RELATIONS.find((x) => x.code === a.relation);
                const m = this.fdCurrentMembers().find((x) => x.person_pk === a.memberPk);
                return a.person && r && m ? `${personName(a.person)} is the ${r.name.toLowerCase()} of ${personName(m)}.` : "";
            },
            async fdAddMemberChosen() {
                // the existing member is the "viewer" of the shared link rules, exactly as on the member's own Family tab
                const a = this.fd.add, pk = a.memberPk;
                a.error = ""; a.graph = [];
                if (!pk) return;
                a.graphLoading = true;
                try {
                    const g = await call(`${API}/families/${this.fd.selected.family_group_pk}/graph?viewer_person_pk=${encodeURIComponent(pk)}`);
                    if (this.fd.add.memberPk === pk) this.fd.add.graph = g || [];
                } catch (e) {
                    a.error = e.message || "Could not read this family's tree.";
                } finally {
                    a.graphLoading = false;
                }
            },
            async fdAddSave() {
                const a = this.fd.add;
                if (!a.person) { a.error = "Choose the new member."; return; }
                if (!a.relation) { a.error = "Choose the relation."; return; }
                if (!a.memberPk) { a.error = "Choose the existing member the relation is to."; return; }
                if (a.graphLoading) { a.error = "Still reading the family tree - try again in a moment."; return; }
                const r = RELATIONS.find((x) => x.code === a.relation);
                a.saving = true; a.error = "";
                try {
                    // the same links the member's own Family tab makes: the main link + the inferred ones (both parents of a
                    // child, a parent of every brother and sister, the other parent as spouse ...) - NSSFamilyLinks.inferLinks
                    const pk = this.fd.selected.family_group_pk;
                    const links = inferLinks(r.relType, a.graph, a.memberPk, personName);
                    const body = { person_pk: a.person.person_pk, relationship_type_code: r.relType, remarks: a.remarks.trim() || null };
                    if (links.linkType && links.linkTarget) { body.link_type = links.linkType; body.link_target_person_pk = links.linkTarget; }
                    await call(`${API}/families/${pk}/members`, JSON_BODY("POST", body));
                    await createInferredLinks(pk, a.person.person_pk, links.inferred);
                    const note = `${personName(a.person)} was added. ${this.fdAddSentence()}`;
                    this.fdAddClose();
                    await this._fdAfterChange(note);
                } catch (e) {
                    a.error = e.message || "Could not add the member.";
                } finally {
                    a.saving = false;
                }
            },
        };
    }

    // ── 3. The family-tree links of a new relative (moved unchanged from dashboard.js onRelTypeChange, owner 2026-12-24:
    //    "use that code, don't create new code"). relType is the RELATIONSHIP_TYPE code of the new person AS SEEN BY viewerPk;
    //    graph is GET /families/{pk}/graph?viewer_person_pk=viewerPk. Returns the main link (link_type / link_target_person_pk
    //    of POST /members, the new person is person_a) and the inferred links (POST /links; a null end = the new person).
    //    In-law types need the spouse connector and stay in dashboard.js (onInlawSpouseChange).
    function inferLinks(relType, graph, viewerPk, name) {
        const out = { linkType: "", linkTarget: "", inferred: [] };
        if (!relType) return out;
        name = name || personName;
        graph = graph || [];
        
        
        

        // Helper: find existing members by their relationship label from graph
        const findByRelLabel = (label) => {
            return graph.filter(g => g.relationship_label === label);
        };

        const inferred = [];

        // ── FATHER / MOTHER ──────────────────────────────
        // Main link: new parent PARENT_OF viewer
        // Inferred: SPOUSE_OF with existing opposite parent
        // Inferred: PARENT_OF each sibling
        if (relType === "FATHER" || relType === "MOTHER") {
            out.linkType = "PARENT_OF";
            out.linkTarget = viewerPk;

            // Spouse with existing opposite parent
            const oppositeLabel = relType === "FATHER" ? "Mother" : "Father";
            const existingOpposite = findByRelLabel(oppositeLabel);
            if (existingOpposite.length > 0) {
                inferred.push({
                    type: "SPOUSE_OF",
                    description: `Spouse of ${name(existingOpposite[0])} (${oppositeLabel})`,
                    person_a_pk: null, // will be new person
                    person_b_pk: existingOpposite[0].person_pk,
                });
            }

            // PARENT_OF viewer's siblings (new parent is their parent too)
            const siblings = findByRelLabel("Brother").concat(findByRelLabel("Sister"));
            for (const sib of siblings) {
                inferred.push({
                    type: "PARENT_OF",
                    description: `Parent of ${name(sib)} (${sib.relationship_label})`,
                    person_a_pk: null, // will be new person
                    person_b_pk: sib.person_pk,
                });
            }

            out.inferred = inferred;
        }

        // ── SPOUSE ───────────────────────────────────────
        // Main link: new person SPOUSE_OF viewer
        if (relType === "SPOUSE") {
            out.linkType = "SPOUSE_OF";
            out.linkTarget = viewerPk;
                                        }

        // ── BROTHER / SISTER ─────────────────────────────
        // A sibling shares the same parents as the viewer.
        // If the viewer already has a parent on file: keep the
        // existing (working) behaviour — infer PARENT_OF links from
        // each existing parent to the new sibling (new person is
        // person_b — child).
        // If the viewer has NO parent on file (owner decision,
        // 2026-10-22): there's nothing to anchor a PARENT_OF link
        // to, so send a direct SIBLING_OF link between the viewer
        // and the new person instead — the backend now supports
        // this (api/routers/family.py insert_family_link_edge /
        // SIBLING_OF link_type). This is what previously left
        // `inferred` empty and made the sibling invisible in the
        // tree view.
        if (relType === "BROTHER" || relType === "SISTER") {
            const fathers = findByRelLabel("Father");
            const mothers = findByRelLabel("Mother");
            const parents = [...fathers, ...mothers];

            if (parents.length > 0) {
                // Use first parent as the main link
                out.linkType = "PARENT_OF";
                // Direction: person_a (new member) is parent of person_b (target)
                // BUT siblings are CHILDREN of the parent, not parents themselves.
                // The main link creates: new_person PARENT_OF target — wrong direction!
                // We need: parent PARENT_OF new_sibling
                // So DON'T use the main link — use inferred links for all parents.
                out.linkType = "";
                out.linkTarget = "";

                for (const parent of parents) {
                    inferred.push({
                        type: "PARENT_OF",
                        description: `${name(parent)} (${parent.relationship_label}) is parent of new ${relType.toLowerCase()}`,
                        person_a_pk: parent.person_pk, // existing parent
                        person_b_pk: null, // will be new person
                    });
                }
            } else {
                // No parent in the graph yet — create a direct
                // SIBLING_OF edge between the viewer and the new
                // person so they're still visible in the tree.
                // SIBLING_OF is symmetric (like SPOUSE_OF), so it
                // can use the main link_type/link_target_person_pk
                // fields rather than the inferred-links array.
                out.linkType = "SIBLING_OF";
                out.linkTarget = viewerPk;
            }

            out.inferred = inferred;
        }

        // ── SON / DAUGHTER ────────────────────────────────
        // Inferred: viewer PARENT_OF new child
        // Inferred: viewer's spouse PARENT_OF new child (if spouse exists)
        if (relType === "SON" || relType === "DAUGHTER") {
            // Can't use main link (it puts new member as person_a = parent, wrong direction)
            // Use inferred links instead
            inferred.push({
                type: "PARENT_OF",
                description: `You are parent of new ${relType.toLowerCase()}`,
                person_a_pk: viewerPk, // viewer is parent
                person_b_pk: null, // will be new person
            });

            // If viewer has a spouse, they're also a parent
            const spouseLabels = findByRelLabel("Wife").concat(findByRelLabel("Husband"));
            if (spouseLabels.length > 0) {
                const spouse = spouseLabels[0];
                inferred.push({
                    type: "PARENT_OF",
                    description: `${name(spouse)} (${spouse.relationship_label}) is also parent`,
                    person_a_pk: spouse.person_pk,
                    person_b_pk: null, // will be new person
                });
            }

            out.inferred = inferred;
        }

        // ── GRANDFATHER / GRANDMOTHER ────────────────────
        // Main link: new grandparent PARENT_OF existing parent
        // Inferred: SPOUSE_OF existing opposite grandparent
        if (relType === "GRANDFATHER" || relType === "GRANDMOTHER") {
            const fathers = findByRelLabel("Father");
            const mothers = findByRelLabel("Mother");
            const parents = [...fathers, ...mothers];
            if (parents.length > 0) {
                out.linkType = "PARENT_OF";
                out.linkTarget = parents[0].person_pk;

                const oppositeGrandLabel = relType === "GRANDFATHER" ? "Grandmother" : "Grandfather";
                const existingGrand = findByRelLabel(oppositeGrandLabel);
                if (existingGrand.length > 0) {
                    inferred.push({
                        type: "SPOUSE_OF",
                        description: `Spouse of ${name(existingGrand[0])} (${oppositeGrandLabel})`,
                        person_a_pk: null,
                        person_b_pk: existingGrand[0].person_pk,
                    });
                }
                out.inferred = inferred;
            }
        }

        // ── GRANDSON / GRANDDAUGHTER ─────────────────────
        // Inferred: viewer's child PARENT_OF new grandchild
        if (relType === "GRANDSON" || relType === "GRANDDAUGHTER") {
            const sons = findByRelLabel("Son");
            const daughters = findByRelLabel("Daughter");
            const children = [...sons, ...daughters];
            if (children.length > 0) {
                inferred.push({
                    type: "PARENT_OF",
                    description: `${name(children[0])} (${children[0].relationship_label}) is parent of new ${relType.toLowerCase()}`,
                    person_a_pk: children[0].person_pk,
                    person_b_pk: null,
                });
                out.inferred = inferred;
            }
        }

        // ── In-law types are now handled by onInlawSpouseChange() ──
        // (FATHER_IN_LAW, MOTHER_IN_LAW, SON_IN_LAW, DAUGHTER_IN_LAW,
        //  BROTHER_IN_LAW, SISTER_IN_LAW — all deferred to spouse selector)

        // ── STEP-FATHER / STEP-MOTHER ────────────────────
        // Parent's new spouse. Link: SPOUSE_OF existing parent
        if (relType === "STEP_FATHER" || relType === "STEP_MOTHER") {
            const targetLabel = relType === "STEP_FATHER" ? "Mother" : "Father";
            const existing = findByRelLabel(targetLabel);
            if (existing.length > 0) {
                out.linkType = "SPOUSE_OF";
                out.linkTarget = existing[0].person_pk;
            }
            out.inferred = inferred;
        }

        // ── STEP-SON / STEP-DAUGHTER ─────────────────────
        // Spouse's child from another relationship. Link: spouse PARENT_OF new child
        if (relType === "STEP_SON" || relType === "STEP_DAUGHTER") {
            const spouses = findByRelLabel("Wife").concat(findByRelLabel("Husband"));
            if (spouses.length > 0) {
                inferred.push({
                    type: "PARENT_OF",
                    description: `${name(spouses[0])} (${spouses[0].relationship_label}) is parent`,
                    person_a_pk: spouses[0].person_pk,
                    person_b_pk: null,
                });
            }
            out.inferred = inferred;
        }

        // ── UNCLE / AUNT ─────────────────────────────────
        // Parent's sibling. Link: grandparent PARENT_OF new uncle/aunt
        if (relType === "UNCLE" || relType === "AUNT") {
            const grandfathers = findByRelLabel("Grandfather");
            const grandmothers = findByRelLabel("Grandmother");
            const grandparents = [...grandfathers, ...grandmothers];
            for (const gp of grandparents) {
                inferred.push({
                    type: "PARENT_OF",
                    description: `${name(gp)} (${gp.relationship_label}) is parent of new ${relType.toLowerCase()}`,
                    person_a_pk: gp.person_pk,
                    person_b_pk: null,
                });
            }
            out.inferred = inferred;
        }

        // ── NEPHEW / NIECE ───────────────────────────────
        // Sibling's child. Link: existing sibling PARENT_OF new nephew/niece
        if (relType === "NEPHEW" || relType === "NIECE") {
            const brothers = findByRelLabel("Brother");
            const sisters = findByRelLabel("Sister");
            const siblings = [...brothers, ...sisters];
            if (siblings.length > 0) {
                inferred.push({
                    type: "PARENT_OF",
                    description: `${name(siblings[0])} (${siblings[0].relationship_label}) is parent of new ${relType.toLowerCase()}`,
                    person_a_pk: siblings[0].person_pk,
                    person_b_pk: null,
                });
            }
            out.inferred = inferred;
        }

        // ── COUSIN ───────────────────────────────────────
        // Parent's sibling's child. Link: existing uncle/aunt PARENT_OF new cousin
        if (relType === "COUSIN") {
            const uncles = findByRelLabel("Uncle");
            const aunts = findByRelLabel("Aunt");
            const unclesAunts = [...uncles, ...aunts];
            if (unclesAunts.length > 0) {
                inferred.push({
                    type: "PARENT_OF",
                    description: `${name(unclesAunts[0])} (${unclesAunts[0].relationship_label}) is parent of new cousin`,
                    person_a_pk: unclesAunts[0].person_pk,
                    person_b_pk: null,
                });
            }
            out.inferred = inferred;
        }

        // ── GUARDIAN / WARD / OTHER ──────────────────────
        // No automatic graph links — these are non-standard.
        // User must manually set tree link if desired.
        if (relType === "GUARDIAN" || relType === "WARD" || relType === "OTHER") {
            // No inferred links
            out.inferred = [];
        }

        return out;
    }

    // POST /links for each inferred link once the new person is a member (moved from dashboard.js confirmAddMember, step 2).
    async function createInferredLinks(familyPk, newPersonPk, inferred) {
        for (const link of inferred || []) {
            try {
                const linkPayload = {
                    person_a_pk: link.person_a_pk || newPersonPk,
                    person_b_pk: link.person_b_pk || newPersonPk,
                    link_type: link.type,
                };
                await NSSAuth.apiFetch(
                    `/api/v1/family/families/${familyPk}/links`,
                    {
                        method: "POST",
                        headers: { "Content-Type": "application/json" },
                        body: JSON.stringify(linkPayload),
                    }
                );
            } catch (linkErr) {
                console.warn("[Family] Failed to create inferred link:", link, linkErr);
            }
        }
    }

    window.NSSFamilyEdit = { install: (target) => install(target, editMixin) };
    window.NSSFamilyDirectory = { install: (target) => install(target, directoryMixin), personName };
    window.NSSFamilyLinks = { inferLinks, createInferredLinks };
})();
