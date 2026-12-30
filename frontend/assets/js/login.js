/**
 * NSS ERP — Login Page (Tier 5)
 *
 * Alpine.js component for the login form.
 * Calls POST /api/v1/auth/login, stores JWT tokens,
 * handles force_password_change, password_expiry_warning,
 * and forgot-password / reset-password flows.
 */

function loginApp() {
    return {
        login_id: "",
        password: "",
        remember: false,      // "Remember me": stay signed in after the browser closes + fill in the ID next time
        loading: false,
        error: "",

        // Force password change state
        showChangePassword: false,
        needsCurrentPassword: false,  // true after Google sign-in: the change card asks for the current password
        changeIsTemporary: false,     // ...and it is the temporary one an administrator emailed (owner 2026-12-28)
        currentPassword: "",
        newPassword: "",
        confirmPassword: "",
        changeLoading: false,
        changeError: "",
        changeSuccess: "",

        // Forgot password state
        showForgotPassword: false,
        forgotLoginId: "",
        forgotLoading: false,
        forgotError: "",
        forgotSuccess: "",
        forgotMaskedContact: "",
        forgotSentByEmail: false,   // the code was emailed (owner 2026-12-27)

        // Reset password (OTP) state
        showResetPassword: false,
        resetOtp: "",
        resetNewPassword: "",
        resetConfirmPassword: "",
        resetLoading: false,
        resetError: "",
        resetSuccess: "",

        // Debug OTP (development only — shown until email/SMS is integrated)
        debugOtp: "",

        // "Accept the Terms of Service and the Privacy Policy" (owner 2026-12-29): asked once per policy version, before
        // anything else after sign-in. Also reached as /login?accept=terms when a signed-in page finds it not accepted yet.
        showAcceptPolicies: false,
        acceptChecked: false,
        acceptLoading: false,
        acceptError: "",
        policyVersion: "",
        _pendingSignIn: null,        // { data, password } of the sign-in that waits for the acceptance

        init() {
            if (new URLSearchParams(window.location.search).get("accept") === "terms" && NSSAuth.isLoggedIn()) {
                this.askForPolicies();
                return;
            }
            NSSAuth.redirectIfLoggedIn("/dashboard");
            // "Remember me" was ticked last time: fill in the ID, keep the box ticked and start at the password
            const saved = NSSAuth.rememberedLoginId();
            if (saved) {
                this.login_id = saved;
                this.remember = true;
                this.$nextTick(() => { if (this.$refs.password) this.$refs.password.focus(); });
            }
        },

        // A signed-in page sent the member here: show the card only when the server still says so.
        async askForPolicies() {
            try {
                const res = await NSSAuth.apiFetch("/api/v1/auth/me");
                const me = res.ok ? await res.json() : null;
                if (me && !me.needs_policy_acceptance) {
                    window.location.href = "/dashboard";
                    return;
                }
                this.policyVersion = (me && me.policy_version) || "";
                this.showAcceptPolicies = true;
            } catch (_) {
                // apiFetch has already signed the member out if the session ended
            }
        },

        async acceptPolicies() {
            if (!this.acceptChecked) return;
            this.acceptError = "";
            this.acceptLoading = true;
            try {
                const res = await NSSAuth.apiFetch("/api/v1/auth/accept-policies", { method: "POST" });
                if (!res.ok) {
                    const data = await res.json().catch(() => ({}));
                    this.acceptError = NSS.errorMessage(data, res.status);
                    return;
                }
                this.showAcceptPolicies = false;
                const pending = this._pendingSignIn;
                this._pendingSignIn = null;
                if (pending) {
                    await this.continueSignIn(pending.data, pending.password);
                } else {
                    window.location.href = "/dashboard";
                }
            } catch (_) {
                this.acceptError = "Unable to connect to server.";
            } finally {
                this.acceptLoading = false;
            }
        },

        // "Do not accept": the app cannot be used without them, so the member is signed out.
        declinePolicies() {
            this._pendingSignIn = null;
            NSSAuth.logout();
        },

        // Shared by the password login and Google sign-in: store the session, then the
        // terms / force-change / expiry / dashboard steps. Google passes no password, so a forced
        // change asks for the current one on the card instead.
        async finishSignIn(data, loginId, password) {
            // Store tokens; "Remember me" decides whether they outlast the browser and whether the ID is filled in next time
            NSSAuth.startSession(this.remember, loginId);
            NSSAuth.setTokens(data.access_token, data.refresh_token);

            // The current Terms / Privacy Policy are not accepted yet (owner 2026-12-29): ask first, then go on.
            if (data.needs_policy_acceptance) {
                this._pendingSignIn = { data: data, password: password };
                this.policyVersion = data.policy_version || "";
                this.acceptChecked = false;
                this.showAcceptPolicies = true;
                return;
            }
            await this.continueSignIn(data, password);
        },

        // The steps after the session is stored (and the terms accepted): forced change, expiry warning, dashboard.
        async continueSignIn(data, password) {
            this.needsCurrentPassword = !password;
            // The password to replace is a temporary one an administrator emailed (owner 2026-12-28):
            // after Google sign-in the card asks for it by that name.
            this.changeIsTemporary = !!data.temporary_password;

            if (data.force_password_change) {
                this.currentPassword = password || "";
                this.showChangePassword = true;
                return;
            }

            if (data.password_expiry_warning) {
                const changeNow = await NSSDialog.confirm(
                    "Your password will expire soon. Would you like to change it now?",
                    { title: "Password Expiry", confirmText: "Change Now", cancelText: "Skip" }
                );
                if (!changeNow) {
                    window.location.href = "/dashboard";
                    return;
                }
                this.currentPassword = password || "";
                this.showChangePassword = true;
                return;
            }

            window.location.href = "/dashboard";
        },

        // "Sign in with Google": the ID token from google-sign-in.js goes to the server, which
        // accepts it only for a Google account already linked to a login (no account is created).
        async signInWithGoogle(credential) {
            this.error = "";
            this.loading = true;
            try {
                const res = await fetch("/api/v1/auth/google/login", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ credential: credential }),
                });
                if (!res.ok) {
                    const data = await res.json().catch(() => ({}));
                    this.error = NSS.errorMessage(data, res.status);
                    return;
                }
                const data = await res.json();
                // Keep the ID box's value (the remembered ID, if any): an empty one would make
                // "Remember me" forget the saved ID after a Google sign-in.
                await this.finishSignIn(data, this.login_id.trim(), "");
            } catch (err) {
                this.error = "Unable to connect to server.";
            } finally {
                this.loading = false;
            }
        },

        async login() {
            this.error = "";
            this.loading = true;

            try {
                const res = await fetch("/api/v1/auth/login", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({
                        login_id: this.login_id.trim(),
                        password: this.password,
                    }),
                });

                if (!res.ok) {
                    const data = await res.json().catch(() => ({}));
                    if (res.status === 403) {
                        // PENDING_APPROVAL — show specific message
                        this.error = data.detail || "Your account is pending approval.";
                    } else {
                        this.error = NSS.errorMessage(data, res.status);
                    }
                    return;
                }

                const data = await res.json();
                await this.finishSignIn(data, this.login_id.trim(), this.password);

            } catch (err) {
                this.error = "Unable to connect to server.";
            } finally {
                this.loading = false;
            }
        },

        async changePassword() {
            this.changeError = "";
            this.changeSuccess = "";

            if (this.newPassword !== this.confirmPassword) {
                this.changeError = "Passwords do not match.";
                return;
            }

            if (this.newPassword.length < NSS.PASSWORD_MIN_LENGTH) {
                this.changeError = `Password must be at least ${NSS.PASSWORD_MIN_LENGTH} characters.`;
                return;
            }

            this.changeLoading = true;

            try {
                const res = await NSSAuth.apiFetch("/api/v1/auth/change-password", {
                    method: "POST",
                    body: JSON.stringify({
                        current_password: this.currentPassword,
                        new_password: this.newPassword,
                    }),
                });

                if (!res.ok) {
                    const data = await res.json().catch(() => ({}));
                    this.changeError = NSS.errorMessage(data, res.status);
                    return;
                }

                this.changeSuccess = "Password changed. Redirecting...";
                setTimeout(() => {
                    window.location.href = "/dashboard";
                }, 1500);

            } catch (err) {
                this.changeError = err.message || "Failed to change password.";
            } finally {
                this.changeLoading = false;
            }
        },

        // ── Forgot Password ──────────────────────────────────

        openForgotPassword() {
            this.showForgotPassword = true;
            this.forgotLoginId = this.login_id || "";
            this.forgotError = "";
            this.forgotSuccess = "";
            this.forgotMaskedContact = "";
            this.debugOtp = "";
        },

        backToLogin() {
            this.showForgotPassword = false;
            this.showResetPassword = false;
            this.forgotError = "";
            this.forgotSuccess = "";
            this.resetError = "";
            this.resetSuccess = "";
            this.debugOtp = "";
        },

        async submitForgotPassword() {
            this.forgotError = "";
            this.forgotSuccess = "";
            this.debugOtp = "";
            this.forgotLoading = true;

            try {
                const res = await fetch("/api/v1/auth/forgot-password", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({
                        login_id: this.forgotLoginId.trim(),
                    }),
                });

                if (!res.ok) {
                    const data = await res.json().catch(() => ({}));
                    this.forgotError = NSS.errorMessage(data, res.status);
                    return;
                }

                const data = await res.json();

                // No email on record (owner 2026-12-27): nothing was sent - say so and stay here.
                if (data.no_email) {
                    this.forgotError = data.message;
                    return;
                }

                this.forgotSuccess = data.message;
                this.forgotMaskedContact = data.masked_contact || "";
                this.forgotSentByEmail = !!data.sent_by_email;

                // Development: show OTP directly
                if (data.otp_debug) {
                    this.debugOtp = data.otp_debug;
                }

                // Auto-navigate to reset step
                this.showForgotPassword = false;
                this.showResetPassword = true;
                this.resetOtp = "";
                this.resetNewPassword = "";
                this.resetConfirmPassword = "";
                this.resetError = "";
                this.resetSuccess = "";

            } catch (err) {
                this.forgotError = "Unable to connect to server.";
            } finally {
                this.forgotLoading = false;
            }
        },

        // ── Reset Password (with OTP) ────────────────────────

        async submitResetPassword() {
            this.resetError = "";
            this.resetSuccess = "";

            if (this.resetNewPassword !== this.resetConfirmPassword) {
                this.resetError = "Passwords do not match.";
                return;
            }

            if (this.resetNewPassword.length < NSS.PASSWORD_MIN_LENGTH) {
                this.resetError = `Password must be at least ${NSS.PASSWORD_MIN_LENGTH} characters.`;
                return;
            }

            this.resetLoading = true;

            try {
                const res = await fetch("/api/v1/auth/reset-password", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({
                        login_id: this.forgotLoginId.trim(),
                        otp: this.resetOtp.trim(),
                        new_password: this.resetNewPassword,
                    }),
                });

                if (!res.ok) {
                    const data = await res.json().catch(() => ({}));
                    this.resetError = NSS.errorMessage(data, res.status);
                    return;
                }

                this.resetSuccess = "Password reset successfully. Redirecting to login...";
                this.debugOtp = "";
                setTimeout(() => {
                    this.backToLogin();
                }, 2000);

            } catch (err) {
                this.resetError = "Unable to connect to server.";
            } finally {
                this.resetLoading = false;
            }
        },

        handleKeydown(event) {
            if (event.key === "Enter") {
                if (this.showResetPassword) {
                    this.submitResetPassword();
                } else if (this.showForgotPassword) {
                    this.submitForgotPassword();
                } else if (!this.showChangePassword) {
                    this.login();
                }
            }
        },
    };
}
