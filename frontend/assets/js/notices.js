/**
 * NSS ERP - Notice board (owner request 2026-12-21). One mixin for both sides of the board on the member dashboard:
 *
 *   READ  - every member: the "Notice board" card on Home (pinned first, an unread dot, links, file downloads) and the bell count
 *           (unseen notices). Login only; the server decides which notices reach the member (the audience the poster chose).
 *   POST  - anyone holding NOTICE_MANAGE (the Kendra / Anchalika / Zilla admins and a Sakha's office bearers, who hold the Sakha
 *           admin role by seat): the "Post a notice" tab. The server bounds the poster to their own admin scope; this page only
 *           offers what the server will accept (organizations from /notices/manage/organizations, which is already in scope).
 *
 * NSSNotices.install(target) adds the members below to the dashboard's Alpine object without overwriting any it already has.
 * Pure helpers (fileProblem, safeUrl, sizeLabel) take plain values so node can test them. Files travel as base64 (the API takes JSON);
 * the limits below equal api/services/notice_service.py and are parity-tested.
 */
(function () {
    "use strict";

    const API = "/api/v1/notices";
    const MAX_FILES = 5;
    const MAX_LINKS = 5;
    const MAX_FILE_BYTES = 2097152;
    const FILE_TYPES = ["application/pdf", "image/png", "image/jpeg"];

    // ── Pure helpers ────────────────────────────────────────────────────────
    // Why a chosen file cannot be attached (or "" when it can): the same limits the server enforces.
    function fileProblem(file) {
        if (!file) return "No file was chosen.";
        if (!FILE_TYPES.includes(file.type)) return `${file.name}: only PDF, PNG and JPEG files can be attached.`;
        if (!file.size) return `${file.name}: the file is empty.`;
        if (file.size > MAX_FILE_BYTES) return `${file.name}: a file can be at most ${MAX_FILE_BYTES / 1048576} MB.`;
        return "";
    }
    // https only - the page renders a link only with the scheme the server accepts.
    function safeUrl(url) { return typeof url === "string" && /^https:\/\/\S+$/i.test(url) ? url : ""; }
    function sizeLabel(bytes) {
        const n = Number(bytes) || 0;
        return n >= 1048576 ? (n / 1048576).toFixed(1) + " MB" : Math.max(1, Math.round(n / 1024)) + " KB";
    }

    async function call(path, opts) {
        const res = await NSSAuth.apiFetch(path, opts);
        const data = res.status === 204 ? null : await res.json().catch(() => null);
        if (!res.ok) throw new Error(NSS.errorMessage(data, res.status));
        return data;
    }
    const JSON_BODY = (obj) => ({ method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(obj) });
    const newForm = () => ({
        show: false, mode: "create", pk: null, saving: false, error: "",
        title: "", body: "", organization_pk: "", pinned: false,
        targets: [], search: "", results: [], searching: false,
        links: [], files: [], existingFiles: [],
    });

    function noticesMixin() {
        return {
            // ── member side ────────────────────────────────────────────────
            ntc: { items: [], total: 0, unseen: 0, loading: false, error: "", openPk: null, loaded: false },

            async ntcLoadCount() {
                try { this.ntc.unseen = (await call(`${API}/unseen-count`)).unseen_count || 0; } catch { /* the badge keeps its last value */ }
            },
            async ntcLoad(opts = {}) {
                if (!opts.silent) { this.ntc.loading = true; this.ntc.error = ""; }
                try {
                    const d = await call(`${API}?limit=30`);
                    this.ntc.items = d.items; this.ntc.total = d.total; this.ntc.unseen = d.unseen_count; this.ntc.loaded = true;
                } catch (e) {
                    // A silent refresh keeps what is on screen, but the FIRST load must say why the card is empty.
                    if (!opts.silent || !this.ntc.loaded) this.ntc.error = e.message || "The notices could not be loaded.";
                } finally { this.ntc.loading = false; }
            },
            // Open / close one notice; opening an unread one marks it read (and lowers the bell count).
            async ntcToggle(n) {
                this.ntc.openPk = this.ntc.openPk === n.notice_pk ? null : n.notice_pk;
                if (this.ntc.openPk === n.notice_pk && n.unseen) {
                    n.unseen = false;
                    this.ntc.unseen = Math.max(0, this.ntc.unseen - 1);
                    try { await call(`${API}/${n.notice_pk}/seen`, { method: "POST" }); } catch { n.unseen = true; this.ntc.unseen += 1; }
                }
            },
            async ntcMarkAllSeen() {
                try {
                    await call(`${API}/seen`, { method: "POST" });
                    this.ntc.items.forEach((n) => { n.unseen = false; });
                    this.ntc.unseen = 0;
                } catch (e) { this.ntc.error = e.message; }
            },
            async ntcDownload(n, a) {
                try { await NSS.downloadFile(`${API}/${n.notice_pk}/attachments/${a.notice_attachment_pk}`, a.file_name); }
                catch (e) { this.ntc.error = e.message || "The file could not be downloaded."; }
            },
            ntcSafeUrl: safeUrl,
            ntcSize: sizeLabel,
            ntcWhen: (iso) => (iso ? NSS.formatDate(String(iso).slice(0, 10)) : ""),
            ntcPreview: (text) => { const t = String(text || "").replace(/\s+/g, " ").trim(); return t.length > 140 ? t.slice(0, 140) + "…" : t; },

            // ── posting side ───────────────────────────────────────────────
            get canManageNotices() {
                return ((this.currentUser || NSSAuth.getCachedUser() || {}).permissions || []).includes("NOTICE_MANAGE");
            },
            ntcMgr: { items: [], total: 0, status: "", q: "", loading: false, error: "", note: "", ref: null, form: newForm() },
            _ntcSearchTimer: null,

            async ntcMgrEnter(opts = {}) {
                if (!this.canManageNotices) return;
                if (!this.ntcMgr.ref) {
                    try { this.ntcMgr.ref = await call(`${API}/manage/reference`); } catch (e) { this.ntcMgr.error = e.message; }
                }
                await this.ntcMgrLoad(opts);
            },
            async ntcMgrLoad(opts = {}) {
                if (!opts.silent) { this.ntcMgr.loading = true; this.ntcMgr.error = ""; }
                try {
                    const p = new URLSearchParams({ limit: "50" });
                    if (this.ntcMgr.status) p.set("status", this.ntcMgr.status);
                    if (this.ntcMgr.q.trim()) p.set("q", this.ntcMgr.q.trim());
                    const d = await call(`${API}/manage?${p}`);
                    this.ntcMgr.items = d.items; this.ntcMgr.total = d.total;
                } catch (e) { if (!opts.silent) this.ntcMgr.error = e.message; } finally { this.ntcMgr.loading = false; }
            },
            ntcMgrBusy() { return !!(this.ntcMgr.form.show || this.ntcMgr.form.saving); },

            // The organizations the poster may post for: one is chosen for them when there is only one.
            ntcPostingOrgs() { return (this.ntcMgr.ref && this.ntcMgr.ref.posting_organizations) || []; },
            ntcLimits() { return (this.ntcMgr.ref && this.ntcMgr.ref.limits) || { max_links: MAX_LINKS, max_files: MAX_FILES, max_file_bytes: MAX_FILE_BYTES }; },

            ntcFormNew() {
                const f = newForm();
                f.show = true;
                const orgs = this.ntcPostingOrgs();
                if (orgs.length === 1) f.organization_pk = orgs[0].organization_pk;
                this.ntcMgr.form = f; this.ntcMgr.note = "";
            },
            ntcFormEdit(n) {
                const f = newForm();
                Object.assign(f, {
                    show: true, mode: "edit", pk: n.notice_pk, title: n.title, body: n.body, organization_pk: n.organization_pk, pinned: n.is_pinned,
                    targets: (n.targets || []).map((t) => ({ organization_pk: t.organization_pk, name: t.organization_name, include: t.include_sub_organizations })),
                    links: (n.links || []).map((l) => ({ label: l.link_label, url: l.link_url })),
                    existingFiles: (n.attachments || []).map((a) => ({ ...a })),
                });
                this.ntcMgr.form = f; this.ntcMgr.note = "";
            },
            ntcFormClose() { this.ntcMgr.form = newForm(); },

            // Audience picker: type-ahead over the organizations in the poster's own scope.
            ntcSearchOrgs() {
                clearTimeout(this._ntcSearchTimer);
                const f = this.ntcMgr.form;
                this._ntcSearchTimer = setTimeout(async () => {
                    f.searching = true;
                    try {
                        const p = new URLSearchParams({ limit: "20" });
                        if (f.search.trim()) p.set("search", f.search.trim());
                        const rows = await call(`${API}/manage/organizations?${p}`);
                        f.results = rows.filter((o) => !f.targets.some((t) => t.organization_pk === o.organization_pk));
                    } catch (e) { f.error = e.message; } finally { f.searching = false; }
                }, 250);
            },
            ntcAddTarget(o) {
                const f = this.ntcMgr.form;
                if (!f.targets.some((t) => t.organization_pk === o.organization_pk)) {
                    // An organization with others beneath it (Kendra, Anchalika, Zilla) reaches them too by default; a Sakha is just itself.
                    f.targets.push({ organization_pk: o.organization_pk, name: o.organization_name, include: o.organization_type_code !== "SAKHA_SANGHA" && o.organization_type_code !== "SAKHA_ASANA" });
                }
                f.results = f.results.filter((x) => x.organization_pk !== o.organization_pk); f.search = "";
            },
            ntcRemoveTarget(i) { this.ntcMgr.form.targets.splice(i, 1); },
            ntcAddLink() { if (this.ntcMgr.form.links.length < this.ntcLimits().max_links) this.ntcMgr.form.links.push({ label: "", url: "" }); },
            ntcRemoveLink(i) { this.ntcMgr.form.links.splice(i, 1); },

            // Files are read in the browser, checked against the same limits, kept in the form until Save, then sent one by one.
            async ntcPickFiles(event) {
                const f = this.ntcMgr.form; f.error = "";
                const room = this.ntcLimits().max_files - f.files.length - f.existingFiles.length;
                for (const file of Array.from(event.target.files || []).slice(0, Math.max(0, room))) {
                    const why = fileProblem(file);
                    if (why) { f.error = why; continue; }
                    const data = await new Promise((resolve, reject) => {
                        const r = new FileReader();
                        r.onload = () => resolve(String(r.result).split(",")[1] || "");
                        r.onerror = () => reject(new Error(`${file.name} could not be read.`));
                        r.readAsDataURL(file);
                    }).catch((e) => { f.error = e.message; return ""; });
                    if (data) f.files.push({ file_name: file.name, content_type: file.type, size: file.size, data_base64: data });
                }
                if (Array.from(event.target.files || []).length > room) f.error = f.error || `A notice can carry at most ${this.ntcLimits().max_files} files.`;
                event.target.value = "";
            },
            ntcRemoveStagedFile(i) { this.ntcMgr.form.files.splice(i, 1); },
            async ntcRemoveExistingFile(a) {
                const f = this.ntcMgr.form;
                try {
                    await call(`${API}/${f.pk}/attachments/${a.notice_attachment_pk}`, { method: "DELETE" });
                    f.existingFiles = f.existingFiles.filter((x) => x.notice_attachment_pk !== a.notice_attachment_pk);
                } catch (e) { f.error = e.message; }
            },

            async ntcSave() {
                const f = this.ntcMgr.form;
                if (f.saving) return;
                f.error = "";
                if (!f.title.trim() || !f.body.trim()) { f.error = "Add a title and the notice text."; return; }
                if (f.mode === "create" && !f.organization_pk) { f.error = "Choose the organization you are posting for."; return; }
                if (!f.targets.length) { f.error = "Choose at least one organization to send the notice to."; return; }
                const links = f.links.filter((l) => l.label.trim() || l.url.trim());
                if (links.some((l) => !l.label.trim() || !safeUrl(l.url.trim()))) { f.error = "Each link needs a label and an address starting with https://"; return; }
                f.saving = true;
                const targets = f.targets.map((t) => ({ organization_pk: t.organization_pk, include_sub_organizations: t.include }));
                const linkBody = links.map((l) => ({ label: l.label.trim(), url: l.url.trim() }));
                try {
                    let pk = f.pk;
                    if (f.mode === "create") {
                        const n = await call(API, JSON_BODY({ organization_pk: f.organization_pk, title: f.title.trim(), body: f.body.trim(), targets, links: linkBody, is_pinned: f.pinned }));
                        pk = n.notice_pk;
                    } else {
                        await call(`${API}/${pk}`, { method: "PATCH", headers: { "Content-Type": "application/json" },
                            body: JSON.stringify({ title: f.title.trim(), body: f.body.trim(), targets, links: linkBody }) });
                    }
                    // The notice is saved; each staged file is its own request. A file that fails is reported and the notice stays.
                    const failed = [];
                    for (const file of f.files) {
                        try { await call(`${API}/${pk}/attachments`, JSON_BODY({ file_name: file.file_name, content_type: file.content_type, data_base64: file.data_base64 })); }
                        catch (e) { failed.push(`${file.file_name}: ${e.message}`); }
                    }
                    this.ntcMgr.note = failed.length ? `Saved, but ${failed.join("; ")}` : (f.mode === "create" ? "The notice was posted." : "The notice was saved.");
                    this.ntcMgr.form = newForm();
                    await Promise.all([this.ntcMgrLoad({ silent: true }), this.ntcLoad({ silent: true })]);
                } catch (e) { f.error = e.message || "The notice could not be saved."; } finally { f.saving = false; }
            },
            async ntcPin(n, pinned) {
                try { await call(`${API}/${n.notice_pk}/${pinned ? "pin" : "unpin"}`, { method: "POST" }); await this.ntcMgrLoad({ silent: true }); }
                catch (e) { this.ntcMgr.error = e.message; }
            },
            async ntcArchive(n) {
                const ok = await NSSDialog.confirm(`Archive notice ${n.notice_id}? Members will no longer see it. This cannot be undone.`,
                    { title: "Archive notice", confirmText: "Archive", confirmClass: "danger" });
                if (!ok) return;
                try {
                    await call(`${API}/${n.notice_pk}/archive`, JSON_BODY({}));
                    this.ntcMgr.note = `Notice ${n.notice_id} was archived.`;
                    await this.ntcMgrLoad({ silent: true });
                } catch (e) { this.ntcMgr.error = e.message; }
            },
            ntcAudienceLabel(t) { return t.organization_name + (t.include_sub_organizations ? " and everything beneath it" : ""); },
        };
    }

    window.NSSNotices = {
        // exposed for the node-run tests
        fileProblem, safeUrl, sizeLabel, MAX_FILES, MAX_LINKS, MAX_FILE_BYTES, FILE_TYPES,
        install(target) {
            const descriptors = Object.getOwnPropertyDescriptors(noticesMixin());
            for (const key of Object.keys(descriptors)) {
                if (Object.prototype.hasOwnProperty.call(target, key)) continue;
                Object.defineProperty(target, key, descriptors[key]);
            }
            return target;
        },
    };
})();
