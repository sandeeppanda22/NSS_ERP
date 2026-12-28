/**
 * NSS ERP — "how does this person get their password?" for the admin screens (owner 2026-12-28).
 *
 * ONE piece used by all five places an administrator used to type a password:
 *   Create Person & Account, Create Sangha Sevi (with a login), Create Account (for a Sangha Sevi
 *   with no login), Reset Password, Reactivate.
 *
 *   <div x-password-delivery="'createForm'" data-field="password" data-person="createForm.person_pk"></div>
 *
 *   x-password-delivery   the form object (a path on the page's data) that holds the choice:
 *                           form.password_delivery   "EMAIL" | "TYPED" | "" (not chosen yet)
 *                           form.<field>             the typed password (TYPED only)
 *                           form.force_password_change
 *   data-field            name of the typed-password key in that form (default "password")
 *   data-person / data-account
 *                         path of the person's pk, or of the user account's pk (Reset Password
 *                         knows the account, not the person); asked of
 *                         GET /api/v1/admin/password-delivery whenever it changes
 *
 * The choice: "Email a temporary password" (offered when mail is set up AND the person has an email
 * on record; then the default) or "Type a password myself". The server does the rest
 * (api/services/temp_password_service.py): it makes the password, emails it, and the member must set
 * their own at first sign-in. The page helpers below are the only place that knows the rules:
 *   NSSPasswordDelivery.ready(form, field)    -> is there enough to submit? (the Submit button's :disabled)
 *   NSSPasswordDelivery.fields(form, field)   -> the request fields to send (never a password when emailed)
 *   NSSPasswordDelivery.sentNote(data)        -> " Temporary password emailed to sa***@gmail.com." or ""
 */

function nssPasswordDelivery(modelPath, field, personPath, accountPath) {
    return {
        opts: null,                 // the server's answer for the person: { email_available, masked_email, reason, valid_days }
        optsLoading: false,

        _get(path) {
            let obj = this;
            for (const part of String(path || "").split(".")) {
                if (obj == null) return undefined;
                obj = obj[part];
            }
            return obj;
        },

        model() { return this._get(modelPath) || {}; },
        mode() { return this.model().password_delivery || ""; },
        emailOk() { return !!(this.opts && this.opts.email_available); },

        // Choose the default (and correct a choice that cannot work for this person).
        applyDefault() {
            const m = this.model();
            if (!m || this.opts === null) return;
            const want = m.password_delivery;
            if (!want || (want === "EMAIL" && !this.emailOk())) {
                m.password_delivery = this.emailOk() ? "EMAIL" : "TYPED";
            }
        },

        async load() {
            const personPk = personPath ? this._get(personPath) : null;
            const accountPk = accountPath ? this._get(accountPath) : null;
            if (!personPk && !accountPk) { this.opts = null; return; }
            this.optsLoading = true;
            try {
                const q = personPk ? "person_pk=" + encodeURIComponent(personPk) : "user_account_pk=" + encodeURIComponent(accountPk);
                const res = await NSSAuth.apiFetch("/api/v1/admin/password-delivery?" + q);
                this.opts = res.ok ? await res.json() : null;
            } catch (_) {
                this.opts = null;
            } finally {
                this.optsLoading = false;
            }
            // A different person: start again from the default for THEM.
            const m = this.model();
            if (m) m.password_delivery = "";
            this.applyDefault();
        },

        init() {
            this.load();
            this.$watch(() => (personPath ? this._get(personPath) : null) || (accountPath ? this._get(accountPath) : null),
                        () => this.load());
            // The page empties the form after a save (password_delivery back to ""): pick the default again.
            this.$watch(() => this.model().password_delivery, (v) => { if (!v) this.applyDefault(); });
        },

        hint() {
            if (this.optsLoading) return "Checking the email address...";
            if (!this.opts) return "";
            if (this.emailOk()) {
                return "Sent to " + this.opts.masked_email + ". It works for " + this.opts.valid_days
                    + " days; they must set their own password when they first sign in.";
            }
            return this.opts.reason || "";
        },
    };
}

const NSSPasswordDelivery = {
    ready(form, field) {
        form = form || {};
        return form.password_delivery === "EMAIL" || !!form[field || "password"];
    },

    fields(form, field) {
        form = form || {};
        field = field || "password";
        if (form.password_delivery === "EMAIL") {
            return { password_delivery: "EMAIL", force_password_change: true };
        }
        return { password_delivery: "TYPED", [field]: form[field] || "", force_password_change: !!form.force_password_change };
    },

    sentNote(data) {
        return data && data.temporary_password_sent_to
            ? " Temporary password emailed to " + data.temporary_password_sent_to + "." : "";
    },

    // The markup (same pattern as x-person-form: written into the element, then made live).
    html(modelPath, field, personPath, accountPath) {
        const q = (s) => JSON.stringify(s == null ? "" : s).replace(/"/g, "&quot;");
        const M = modelPath;
        return '<div class="pwd-delivery" x-data="nssPasswordDelivery(' + q(M) + ', ' + q(field) + ', '
            + q(personPath) + ', ' + q(accountPath) + ')">'
            + '<label class="form-label">Password</label>'
            + '<label class="pwd-choice" :class="emailOk() ? \'\' : \'pwd-choice-off\'">'
            +   '<input type="radio" value="EMAIL" :disabled="!emailOk()" x-model="' + M + '.password_delivery">'
            +   '<span><strong>Email a temporary password</strong>'
            +     '<span class="pwd-sub" x-text="hint()"></span></span>'
            + '</label>'
            + '<label class="pwd-choice">'
            +   '<input type="radio" value="TYPED" x-model="' + M + '.password_delivery">'
            +   '<span><strong>Type a password myself</strong></span>'
            + '</label>'
            + '<template x-if="mode() === \'TYPED\'"><div class="pwd-typed">'
            +   '<input type="password" class="form-input" x-pw-reveal x-model="' + M + '.' + field + '"'
            +     ' placeholder="Min 8 chars, 1 uppercase, 1 digit" autocomplete="new-password">'
            +   '<label class="remember-label"><input type="checkbox" class="nss-checkbox" x-model="' + M + '.force_password_change">'
            +     ' Ask them to change it at first sign-in</label>'
            + '</div></template>'
            + '</div>';
    },
};

document.addEventListener("alpine:init", () => {
    Alpine.directive("password-delivery", (el, { expression }, { evaluate }) => {
        const path = String(evaluate(expression) || "");
        if (!/^[A-Za-z_$][\w$]*(\.[A-Za-z_$][\w$]*)*$/.test(path)) throw new Error("x-password-delivery: bad model path '" + path + "'");
        const field = el.getAttribute("data-field") || "password";
        // Same reason as x-person-form: Alpine has already walked past this element, so initialise the new children.
        el.innerHTML = NSSPasswordDelivery.html(path, field, el.getAttribute("data-person"), el.getAttribute("data-account"));
        el._x_ignoreSelf = true;
        Alpine.initTree(el);
        delete el._x_ignoreSelf;
    });
});
