/**
 * NSS ERP — Google sign-in on the member's Personal tab (feature/sso-signin).
 *
 * Owner 2026-12-27: a G beside the email in Personal Information - in colour when Google
 * is linked, crossed out when not. Pressing it:
 *   not linked            -> a small panel: confirm the current password, then Google's popup
 *   linked                -> unlink (asks first)
 *   linked, no password   -> (registered with Google) asks to set a password first; a quiet
 *                            "Set a password" note sits under the email until one exists
 *
 * Google's popup is opened from this page's own button (NSSGoogle.requestLinkAccess), not a
 * Google-drawn button: Google cannot draw its button inside a tab that is hidden when the
 * page loads. The server decides everything (api/routers/google_auth.py).
 */

function googleLinkCard() {
    return {
        status: null,        // { enabled, linked, password_set, google_email, linked_at, last_used_at }
        googleReady: false,  // Google's script is loaded, so the popup can open on click

        linkOpen: false,     // the "confirm your password" step of linking
        password: "",

        pwOpen: false,       // the "set a password" form (registered with Google)
        newPassword: "",
        confirmPassword: "",

        busy: false,
        error: "",
        message: "",

        async init() {
            await this.load();
            if (window.NSSGoogle) {
                NSSGoogle.ready().then((cfg) => { this.googleReady = !!cfg; });
            }
        },

        async load() {
            try {
                const res = await NSSAuth.apiFetch("/api/v1/auth/google/link");
                if (res.ok) this.status = await res.json();
            } catch (_) {
                this.status = null;
            }
        },

        // ── The G beside the email (owner 2026-12-27) ─────────────────────
        // Shown when the server has Google on, or to a member who still has no password
        // (they need the "Set a password" note even if Google were switched off).
        googleShown() {
            return !!this.status && (this.status.enabled || !this.status.password_set);
        },

        googleLinked() {
            return !!(this.status && this.status.linked);
        },

        noPasswordYet() {
            return !!(this.status && !this.status.password_set);
        },

        googleTitle() {
            if (!this.status) return "";
            if (this.status.linked) {
                const used = this.linkedLine();
                return "Google sign-in is on (" + (this.status.google_email || "your Google account") + ")"
                    + (used ? ". " + used : "")
                    + (this.status.password_set ? ". Click to unlink." : ".");
            }
            return "Google sign-in is off. Click to link your Google account.";
        },

        // Linked -> unlink (a member with no password must set one first); not linked -> link.
        toggleGoogle() {
            this._clearMessages();
            if (this.googleLinked()) {
                if (!this.status.password_set) {
                    this.error = "Set a password first, so you can still sign in after Google is unlinked.";
                    this.pwOpen = true;
                    return;
                }
                this.unlink();
                return;
            }
            if (this.linkOpen) {
                this.cancelLink();
                return;
            }
            if (!this.googleReady) {
                this.error = "Google sign-in is still loading. Please try again in a moment.";
                return;
            }
            this.startLink();
        },

        // "Linked on 27 Dec 2026 · last used 27 Dec 2026, 10:05"
        linkedLine() {
            if (!this.status || !this.status.linked) return "";
            const parts = [];
            if (this.status.linked_at) parts.push("Linked on " + NSS.formatDob(this.status.linked_at));
            if (this.status.last_used_at) parts.push("last used " + NSS.formatDateTime(this.status.last_used_at));
            return parts.join(" · ");
        },

        _clearMessages() {
            this.error = "";
            this.message = "";
        },

        startLink() {
            this._clearMessages();
            this.linkOpen = true;
        },

        cancelLink() {
            this.linkOpen = false;
            this.password = "";
            this.error = "";
        },

        // Confirm the password, then Google's popup, then the server links the two.
        async linkWithGoogle() {
            this._clearMessages();
            if (!this.password) {
                this.error = "Type your current password first.";
                return;
            }
            this.busy = true;
            try {
                const accessToken = await NSSGoogle.requestLinkAccess();
                const res = await NSSAuth.apiFetch("/api/v1/auth/google/link", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ access_token: accessToken, password: this.password }),
                });
                const data = await res.json().catch(() => ({}));
                if (!res.ok) {
                    this.error = NSS.errorMessage(data, res.status);
                    return;
                }
                this.message = data.message || "Google account linked.";
                this.cancelLink();
                await this.load();
            } catch (err) {
                this.error = (err && err.message) || "Google sign-in could not be completed.";
            } finally {
                this.busy = false;
            }
        },

        async unlink() {
            const ok = await NSSDialog.confirm(
                "Unlink this Google account? You will still be able to sign in with your ID and password.",
                { title: "Unlink Google", confirmText: "Unlink", cancelText: "Keep it" }
            );
            if (!ok) return;
            this._clearMessages();
            this.busy = true;
            try {
                const res = await NSSAuth.apiFetch("/api/v1/auth/google/link", { method: "DELETE" });
                const data = await res.json().catch(() => ({}));
                if (!res.ok) {
                    this.error = NSS.errorMessage(data, res.status);
                    return;
                }
                this.message = "Google account unlinked.";
                await this.load();
            } catch (_) {
                this.error = "Unable to connect to server.";
            } finally {
                this.busy = false;
            }
        },

        startSetPassword() {
            this._clearMessages();
            this.pwOpen = true;
        },

        cancelSetPassword() {
            this.pwOpen = false;
            this.newPassword = "";
            this.confirmPassword = "";
            this.error = "";
        },

        // Registered with Google and no password yet: set the first one (owner 2026-12-27).
        async setPassword() {
            this._clearMessages();
            if (this.newPassword !== this.confirmPassword) {
                this.error = "The two passwords do not match.";
                return;
            }
            this.busy = true;
            try {
                const res = await NSSAuth.apiFetch("/api/v1/auth/google/set-password", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ new_password: this.newPassword }),
                });
                const data = await res.json().catch(() => ({}));
                if (!res.ok) {
                    this.error = NSS.errorMessage(data, res.status);
                    return;
                }
                this.message = data.message || "Password set.";
                this.cancelSetPassword();
                await this.load();
            } catch (_) {
                this.error = "Unable to connect to server.";
            } finally {
                this.busy = false;
            }
        },
    };
}
