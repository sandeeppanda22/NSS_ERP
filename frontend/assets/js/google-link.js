/**
 * NSS ERP — "Google sign-in" card on the member's Personal tab (feature/sso-signin, option A).
 *
 * A member who already has a password login links a Google account here, after typing the
 * current password. Unlinking needs no password. Each action is a server call; the server
 * decides everything (api/routers/google_auth.py). The card is its own Alpine scope.
 */

function googleLinkCard() {
    return {
        status: null,        // { enabled, linked, password_set, google_email, linked_at, last_used_at }
        password: "",
        newPassword: "",
        confirmPassword: "",
        busy: false,
        error: "",
        message: "",

        async init() {
            await this.load();
        },

        // Registered with Google and no password yet: set the first one (owner 2026-12-27).
        async setPassword() {
            this.error = "";
            this.message = "";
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
                this.newPassword = "";
                this.confirmPassword = "";
                await this.load();
            } catch (_) {
                this.error = "Unable to connect to server.";
            } finally {
                this.busy = false;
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

        // The Google button hands over the ID token; the typed password goes with it.
        async linkWith(credential) {
            this.error = "";
            this.message = "";
            if (!this.password) {
                this.error = "Type your current password first, then press the Google button.";
                return;
            }
            this.busy = true;
            try {
                const res = await NSSAuth.apiFetch("/api/v1/auth/google/link", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ credential: credential, password: this.password }),
                });
                const data = await res.json().catch(() => ({}));
                if (!res.ok) {
                    this.error = NSS.errorMessage(data, res.status);
                    return;
                }
                this.message = data.message || "Google account linked.";
                this.password = "";
                await this.load();
            } catch (_) {
                this.error = "Unable to connect to server.";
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
            this.error = "";
            this.message = "";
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
    };
}
