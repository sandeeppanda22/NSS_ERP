/**
 * NSS ERP — shared personal-information display and edit fields.
 *
 * ONE place that decides how a person's details look, on every page (admin Profile Details,
 * admin person directory, the member's own profile). Two Alpine directives:
 *
 *   READ view   <div class="data-rows" x-person-info.hide-empty="NSSPersonInfo.fromPerson(person)"></div>
 *   EDIT fields <div x-person-form="'profileEdit.form'" data-fields="first_name,date_of_birth,..."
 *                    data-layout="grid"></div>
 *
 * The read view takes a plain "view model" (see NSSPersonInfo.fromPerson / fromForm), so each page
 * only adapts its own data shape; the labels, order and formats live here. Date of birth is a
 * calendar date: it is shown as "15 Jan 2000" through NSS.formatDob, never with a time.
 *
 * The edit fields bind (x-model) to the object named by the directive's expression, e.g.
 * 'profileEdit.form' → x-model="profileEdit.form.first_name". Dropdown lists are read from the
 * page's own `genders`, `maritalStatuses`, `bloodGroups` and `relationships` arrays. Who may edit
 * which field, the save call and any extra field (e.g. Aadhaar, a reason) stay on each page.
 *
 * Text is written with textContent (no HTML from data); the edit markup is built only from the
 * constant field table below plus the developer-supplied path.
 */
(function () {
    "use strict";

    // ── view-model adapters ───────────────────────────────────────────

    function joinName(p) {
        return [p.first_name, p.middle_name, p.last_name].filter(Boolean).join(" ");
    }

    /** View model from an API person object (GET /person/persons/{pk}, the admin person list). */
    function fromPerson(p, opts) {
        p = p || {};
        opts = opts || {};
        return {
            full_name: p.display_name || p.full_name || joinName(p) || opts.fullName || "",
            person_code: p.person_id || "",
            dob: p.date_of_birth || "",
            gender: p.gender_name || "",
            marital: p.marital_status_name || "",
            blood: p.blood_group_name || "",
            mobile: p.mobile_number ? NSS.formatPhone(p.country_phone_code, p.mobile_number) : "",
            email: p.email || "",
            emergency: {
                name: p.emergency_contact_name || "",
                relation: p.emergency_relationship_name || "",
                phone: p.emergency_contact_phone || "",
            },
            remarks: p.remarks || "",
        };
    }

    function nameOf(list, pk) {
        if (!pk) return "";
        const hit = (list || []).find((g) => g.master_data_pk === pk);
        return hit ? hit.value_name : "";
    }

    /** View model from an edit-form object whose dropdowns hold master-data keys (admin Profile Details). */
    function fromForm(f, lists) {
        f = f || {};
        lists = lists || {};
        return {
            full_name: joinName(f),
            person_code: "",
            dob: f.date_of_birth || "",
            gender: nameOf(lists.genders, f.gender_master_data_pk),
            marital: nameOf(lists.maritalStatuses, f.marital_status_master_data_pk),
            blood: nameOf(lists.bloodGroups, f.blood_group_master_data_pk),
            mobile: f.mobile_number ? ((f.country_phone_code || "") + " " + f.mobile_number).trim() : "",
            email: f.email || "",
            emergency: {
                name: f.emergency_contact_name || "",
                relation: nameOf(lists.relationships, f.emergency_relationship_master_data_pk),
                phone: f.emergency_contact_phone || "",
            },
            remarks: f.remarks || "",
        };
    }

    // ── read view ─────────────────────────────────────────────────────

    function node(tag, cls, text) {
        const n = document.createElement(tag);
        if (cls) n.className = cls;
        if (text != null) n.textContent = text;
        return n;
    }

    function addRow(host, label, value, mono, hideEmpty) {
        const has = value !== "" && value != null;
        if (!has && hideEmpty) return;
        const row = node("div", "data-row");
        row.appendChild(node("span", "data-label", label));
        row.appendChild(node("span", "data-value" + (mono && has ? " mono" : ""), has ? value : "—"));
        host.appendChild(row);
    }

    function addEmergency(host, e, hideEmpty) {
        e = e || {};
        if (!e.name && !e.phone && hideEmpty) return;
        const row = node("div", "data-row");
        row.appendChild(node("span", "data-label", "Emergency Contact"));
        const val = node("span", "data-value");
        if (!e.name && !e.phone) {
            val.textContent = "—";
        } else {
            val.style.textAlign = "right";
            val.appendChild(node("span", null, e.name || "—"));
            if (e.relation) {
                const rel = node("span", null, " (" + e.relation + ")");
                rel.style.color = "#64748b";
                val.appendChild(rel);
            }
            if (e.phone) {
                const ph = node("span", "mono", e.phone);
                ph.style.display = "block";
                ph.style.color = "#64748b";
                ph.style.fontSize = "0.78rem";
                val.appendChild(ph);
            }
        }
        row.appendChild(val);
        host.appendChild(row);
    }

    // The rows, in order, by key - data-rows="..." on the element draws only those (a page that adds its
    // own row in the middle, e.g. the member's Email row with the Google button, draws the rest in two parts).
    const ROW_KEYS = ["name", "code", "dob", "gender", "marital", "blood", "mobile", "email", "emergency", "remarks"];

    function renderView(host, vm, opts) {
        vm = vm || {};
        opts = opts || {};
        const hideEmpty = !!opts.hideEmpty;
        const want = (key) => !opts.rows || opts.rows.includes(key);
        host.textContent = "";
        if (!opts.noName && want("name")) addRow(host, "Full Name", vm.full_name, false, false);
        if (!opts.noCode && want("code")) addRow(host, "Person Code", vm.person_code, true, true);
        if (want("dob")) addRow(host, "Date of Birth", NSS.formatDob(vm.dob), false, hideEmpty);
        if (want("gender")) addRow(host, "Gender", vm.gender, false, hideEmpty);
        if (want("marital")) addRow(host, "Marital Status", vm.marital, false, hideEmpty);
        if (want("blood")) addRow(host, "Blood Group", vm.blood, false, hideEmpty);
        if (want("mobile")) addRow(host, "Mobile", vm.mobile, true, hideEmpty);
        if (want("email")) addRow(host, "Email", vm.email, false, hideEmpty);
        if (want("emergency")) addEmergency(host, vm.emergency, hideEmpty);
        if (want("remarks")) addRow(host, "Remarks", vm.remarks, false, hideEmpty);
    }

    // ── edit fields ───────────────────────────────────────────────────

    const GROUP = 'class="form-group" style="margin-bottom: 0.25rem;"';

    function text(label, path, key, extra) {
        return "<div " + GROUP + '><label class="form-label">' + label + "</label>" +
            '<input type="' + ((extra && extra.type) || "text") + '" class="form-input" x-model="' + path + "." + key + '"' +
            ((extra && extra.placeholder) ? ' placeholder="' + extra.placeholder + '"' : "") + "></div>";
    }

    function select(label, path, key, list) {
        return "<div " + GROUP + '><label class="form-label">' + label + "</label>" +
            '<select class="nss-select" x-model="' + path + "." + key + '"><option value="">Select...</option>' +
            '<template x-for="g in ' + list + '" :key="g.master_data_pk"><option :value="g.master_data_pk" x-text="g.value_name"></option></template>' +
            "</select></div>";
    }

    const FIELDS = {
        first_name: (p) => text("First Name *", p, "first_name"),
        middle_name: (p) => text("Middle Name", p, "middle_name"),
        last_name: (p) => text("Last Name", p, "last_name"),
        date_of_birth: (p) => '<div class="form-group" style="margin-bottom: 0.25rem; position: relative;" ' +
            "x-data=\"nssDatePicker('" + p + ".date_of_birth', { maxToday: true })\" " +
            'data-dp-input-class="form-input nss-dp-input"><label class="form-label">Date of Birth</label></div>',
        gender: (p) => select("Gender", p, "gender_master_data_pk", "genders"),
        marital_status: (p) => select("Marital Status", p, "marital_status_master_data_pk", "maritalStatuses"),
        blood_group: (p) => select("Blood Group", p, "blood_group_master_data_pk", "bloodGroups"),
        mobile: (p) => "<div " + GROUP + '><label class="form-label">Mobile Number</label>' +
            '<div style="display: flex; gap: 0.35rem;">' +
            '<input type="text" class="form-input" x-model="' + p + '.country_phone_code" placeholder="+91" style="width: 5rem;">' +
            '<input type="text" class="form-input" x-model="' + p + '.mobile_number" placeholder="Mobile number" style="flex: 1;">' +
            "</div></div>",
        email: (p) => text("Email", p, "email", { type: "email", placeholder: "Email address" }),
        emergency_contact_name: (p) => text("Emergency Contact Name", p, "emergency_contact_name"),
        emergency_contact_phone: (p) => text("Emergency Contact Phone", p, "emergency_contact_phone"),
        emergency_relationship: (p) => select("Relationship", p, "emergency_relationship_master_data_pk", "relationships"),
        remarks: (p) => '<div class="form-group" style="margin-bottom: 0.25rem; grid-column: 1 / -1;"><label class="form-label">Remarks</label>' +
            '<textarea class="form-input" rows="2" x-model="' + p + '.remarks"></textarea></div>',
    };

    const ALL_FIELDS = Object.keys(FIELDS);
    const PATH_OK = /^[A-Za-z_$][\w$]*(\.[A-Za-z_$][\w$]*)*$/;

    function buildForm(path, fields, layout) {
        const cells = fields.map((f) => FIELDS[f](path)).join("");
        const style = layout === "stack"
            ? "display: flex; flex-direction: column; gap: 0.75rem;"
            : "display: grid; grid-template-columns: repeat(auto-fit, minmax(13rem, 1fr)); gap: 0.5rem;";
        return '<div style="' + style + '">' + cells + "</div>";
    }

    document.addEventListener("alpine:init", () => {
        Alpine.directive("person-info", (el, { expression, modifiers }, { evaluate, effect }) => {
            const rows = (el.getAttribute("data-rows") || "").split(",").map((s) => s.trim()).filter(Boolean);
            const unknown = rows.filter((r) => !ROW_KEYS.includes(r));
            if (unknown.length) throw new Error("x-person-info: unknown row(s) " + unknown.join(", "));
            const opts = {
                hideEmpty: modifiers.includes("hide-empty"),   // skip rows with no value (else show "—")
                noName: modifiers.includes("no-name"),         // the page already shows the name
                noCode: modifiers.includes("no-code"),         // the page already shows the person code
                rows: rows.length ? rows : null,               // data-rows: only these (default: all)
            };
            effect(() => renderView(el, evaluate(expression), opts));
        });

        Alpine.directive("person-form", (el, { expression }, { evaluate }) => {
            const path = String(evaluate(expression) || "");
            if (!PATH_OK.test(path)) throw new Error("x-person-form: bad model path '" + path + "'");
            const wanted = (el.getAttribute("data-fields") || "").split(",").map((s) => s.trim()).filter(Boolean);
            const fields = wanted.length ? wanted : ALL_FIELDS;
            const unknown = fields.filter((f) => !FIELDS[f]);
            if (unknown.length) throw new Error("x-person-form: unknown field(s) " + unknown.join(", "));
            // Build the boxes, then make them live. Alpine has already walked past this element by the time a custom
            // directive runs, so boxes written here would stay plain (no x-model, no date picker, empty and deaf to typing).
            // 1) The date picker's input and calendar are added by nssDatePickerExpand(), which otherwise runs only once
            //    at page load; it is safe to run again on new HTML (it skips what it already built).
            // 2) Alpine's own x-html does the same for what it inserts: initialise the new children, not this element
            //    again (_x_ignoreSelf), or this directive would run itself in a loop.
            el.innerHTML = buildForm(path, fields, el.getAttribute("data-layout") || "grid");
            if (typeof nssDatePickerExpand === "function") nssDatePickerExpand(el);
            el._x_ignoreSelf = true;
            Alpine.initTree(el);
            delete el._x_ignoreSelf;
        });
    });

    window.NSSPersonInfo = { fromPerson, fromForm, FIELD_NAMES: ALL_FIELDS, renderView };
})();
