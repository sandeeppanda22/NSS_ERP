/**
 * NSS ERP — Shared layout mixin for authenticated pages.
 *
 * Provides:
 *   - sidebarOpen toggle
 *   - currentUser loaded from /api/v1/auth/me
 *   - Topbar user-info HTML (rendered via Alpine x-html)
 *   - Sidebar footer user-info HTML
 *   - Shared logout
 *   - Collapsible sidebar nav groups (navGroupsCollapsed / isNavGroupCollapsed /
 *     toggleNavGroup), persisted to localStorage
 *
 * Usage in Alpine component:
 *   function myPageApp() {
 *       return {
 *           ...NSSLayout.mixin(),
 *           // page-specific data...
 *           async init() {
 *               await NSSLayout.initAuth(this);
 *               if (!this.currentUser) return;
 *               // page-specific init...
 *           },
 *       };
 *   }
 *
 * In HTML topbar:
 *   <div class="topbar-user-info" x-show="currentUser" x-html="topbarUserInfo()"></div>
 *
 * In HTML sidebar footer:
 *   <div class="sidebar-footer" x-show="currentUser" x-html="sidebarFooterInfo()"></div>
 */

// localStorage key for which sidebar nav groups the user has folded shut.
// Shared across admin.html/dashboard.html so a collapse choice made on one
// page persists when navigating to the other.
const NSS_NAV_GROUPS_STORAGE_KEY = "nss_nav_groups_collapsed";

function _loadCollapsedNavGroups() {
    try {
        const raw = localStorage.getItem(NSS_NAV_GROUPS_STORAGE_KEY);
        const parsed = raw ? JSON.parse(raw) : [];
        return Array.isArray(parsed) ? parsed : [];
    } catch {
        return [];
    }
}

const NSSLayout = {
    // ── Which ONE identity chip the top bar shows (owner 19-12-2026) ─────────
    // "If a person has multiple roles, display only the highest governance position's role." One ladder for seats and roles:
    //   1 Kendra Governing Body seat | NSS ERP Administrator, Kendra Administrator (a person never holds both)
    //   2 Advisory Board / central Mahila Parichalana Mandali seat | their administrators
    //   3 Anchalika / Zilla Governing Body seat | their administrators
    //   4 Sakha Governing Body seat | Sakha Administrator
    //   5 Sevak Sangha Executive / local Mahila Parichalana Mandali seat | their administrators (the Sakha Admin role on that wing)
    //   6 Patha Chakra Governing Body seat | Patha Chakra Administrator
    //   7 Attendance Marker, Auditor, Report Viewer
    // The highest seat (level, then President before Secretary ... before Member) is compared with the highest role; on a tie the
    // SEAT is shown ("Treasurer · Ekamra Saraswata Sangha"), because the seat is what gives the role. The Sakha Treasurer role is never
    // a chip (it only comes with the Treasurer seat). Finance roles stand alone: the highest one is shown as a SECOND chip.
    WING_ORG_TYPES: ["SEVAK_SANGHA", "MAHILA_SANGHA"],
    FINANCE_ROLE_ORDER: ["NSS_ERP_KENDRA_FINANCE_ADMIN", "NSS_ERP_MAHILA_FINANCE_ADMIN", "NSS_ERP_MAHILA_FINANCE_VIEWER", "NSS_ERP_SAKHA_FINANCE_ADMIN"],
    NEVER_A_CHIP: ["NSS_ERP_SAKHA_TREASURER"],

    seatLevel(seat) {
        switch (seat.body_type_code) {
            case "KENDRA_GOVERNING_BODY": return 1;
            case "ADVISORY_BOARD": return 2;
            case "MAHILA_PARICHALANA_MANDALI": return seat.organization_pk ? 5 : 2;     // NSS-wide body = the central one
            case "ANCHALIKA_GOVERNING_BODY":
            case "ZILLA_GOVERNING_BODY": return 3;
            case "SAKHA_GOVERNING_BODY": return 4;
            case "SEVAK_SANGHA_EXECUTIVE": return 5;
            case "PATHA_CHAKRA_GOVERNING_BODY": return 6;
            default: return 8;
        }
    },
    roleLevel(scope) {
        switch (scope.role_code) {
            case "NSS_ERP_ADMIN":
            case "NSS_ERP_KENDRA_ADMIN": return 1;
            case "NSS_ERP_KENDRA_MAHILA_SANGHA_ADMIN":
            case "NSS_ERP_ADVISORY_BOARD_ADMIN": return 2;
            case "NSS_ERP_ANCHALIKA_ADMIN":
            case "NSS_ERP_ZILLA_ADMIN": return 3;
            case "NSS_ERP_SAKHA_ADMIN": return NSSLayout.WING_ORG_TYPES.includes(scope.organization_type_code) ? 5 : 4;
            case "NSS_ERP_PATHA_CHAKRA_ADMIN": return 6;
            case "NSS_ERP_ATTENDANCE_MARKER":
            case "NSS_ERP_AUDITOR":
            case "NSS_ERP_REPORT_VIEWER": return 7;
            default: return null;                     // finance roles, the Sakha Treasurer role: not on this ladder
        }
    },
    seatLabel(seat) {
        const place = seat.organization_name || seat.body_name || seat.body_type_name || "";
        const title = (seat.is_acting ? "Acting " : "") + (seat.position_name || seat.position_code);
        return place ? `${title} · ${place}` : title;
    },
    // EVERY governance post the person holds today (owner 21-12-2026: "always show the governing body posts a member holds"), on the same
    // ladder as the top bar (level, then President before Secretary ... before Member), one { label, code, acting } each. The top bar still
    // shows only the highest (identityChips below); the member Home lists them all. Pure: no DOM, testable with node.
    sortedSeats(user) {
        const seats = (user && user.seats) || [];
        return [...seats].sort((a, b) =>
            (NSSLayout.seatLevel(a) - NSSLayout.seatLevel(b)) || ((a.position_order ?? 99) - (b.position_order ?? 99))
            || NSSLayout.seatLabel(a).localeCompare(NSSLayout.seatLabel(b)));
    },
    seatChips(user) {
        return NSSLayout.sortedSeats(user).map((s) => ({ label: NSSLayout.seatLabel(s), code: s.position_code, acting: !!s.is_acting }));
    },
    // The tags of a Home banner (member AND admin, owner 2026-12-21): every post held today (seatChips), then every role ASSIGNED by hand
    // ("Role · where"). A role that comes from a seat (§63, scope.by_seat - e.g. Sakha Administrator / Sakha Finance Administrator for a
    // Sakha President) is not listed: the post that gives it is already shown. kind = seat | acting | role | finance (the tag colour).
    postTags(user) {
        const out = NSSLayout.seatChips(user).map((s) => ({ label: s.label, kind: s.acting ? "acting" : "seat" }));
        const seen = new Set();
        for (const s of (user && user.scopes) || []) {
            if (s.by_seat || NSSLayout.NEVER_A_CHIP.includes(s.role_code)) continue;
            const label = (s.role_name || s.role_code) + (s.organization_name ? ` · ${s.organization_name}` : "");
            if (seen.has(label)) continue;
            seen.add(label);
            out.push({ label, kind: NSSLayout.FINANCE_ROLE_ORDER.includes(s.role_code) ? "finance" : "role" });
        }
        return out;
    },
    // The highest finance role, or null (shared by the top bar's second chip and the member Home).
    financeChip(user) {
        const scopes = (user && user.scopes) || [];
        const finance = scopes.filter((s) => NSSLayout.FINANCE_ROLE_ORDER.includes(s.role_code))
            .sort((a, b) => NSSLayout.FINANCE_ROLE_ORDER.indexOf(a.role_code) - NSSLayout.FINANCE_ROLE_ORDER.indexOf(b.role_code))[0];
        return finance ? { label: finance.role_name || finance.role_code, cls: "" } : null;
    },
    // The chips, in order: [the highest seat or role] + [the highest finance role], each { label, cls }. A seat chip takes the
    // predefined governance position badge (badges.css badge-position-*, via NSS.positionBadgeClass; owner 19-12-2026: "use predefined
    // badges for gb positions"); a role chip keeps the plain role-badge look (cls ""). Pure: no DOM, testable with node.
    identityChips(user) {
        const scopes = (user && user.scopes) || [];
        const chips = [];
        const seat = NSSLayout.sortedSeats(user)[0];
        const role = scopes.filter((s) => NSSLayout.roleLevel(s) !== null)
            .sort((a, b) => NSSLayout.roleLevel(a) - NSSLayout.roleLevel(b))[0];
        if (seat && (!role || NSSLayout.seatLevel(seat) <= NSSLayout.roleLevel(role))) {
            const cls = typeof NSS !== "undefined" && NSS.positionBadgeClass ? NSS.positionBadgeClass(seat.position_code) : "";
            chips.push({ label: NSSLayout.seatLabel(seat), cls });
        } else if (role) chips.push({ label: role.role_name || role.role_code, cls: "" });
        const finance = NSSLayout.financeChip(user);
        if (finance) chips.push(finance);
        return chips;
    },

    /**
     * Returns the shared Alpine data properties to spread into your component.
     *
     * NOTE: JS spread operator {...obj} does NOT preserve getters — it evaluates
     * them once and copies the value. So we use regular methods instead of getters.
     * In HTML, use x-html="topbarUserInfo()" (with parentheses).
     */
    mixin() {
        return {
            sidebarOpen: false,
            authLoading: true,
            currentUser: null,
            // Set when the profile could not be refreshed but the session is
            // still valid (rate limited / server blip) — see initAuth.
            authWarning: null,

            // ── Collapsible sidebar nav groups ──────────────────
            // Folded-group keys, persisted to localStorage so the layout
            // stays how the user left it across reloads/tabs.
            navGroupsCollapsed: _loadCollapsedNavGroups(),

            isNavGroupCollapsed(key) {
                return this.navGroupsCollapsed.includes(key);
            },

            toggleNavGroup(key) {
                const idx = this.navGroupsCollapsed.indexOf(key);
                if (idx === -1) this.navGroupsCollapsed.push(key);
                else this.navGroupsCollapsed.splice(idx, 1);
                try {
                    localStorage.setItem(
                        NSS_NAV_GROUPS_STORAGE_KEY,
                        JSON.stringify(this.navGroupsCollapsed)
                    );
                } catch {
                    // Private-mode/quota errors are non-fatal — the fold
                    // just won't persist across reloads.
                }
            },

            /**
             * Topbar user-info HTML.
             * Shows: avatar initials, person name, SS ID, sakha ERP ID,
             * sakha name, role badges.
             *
             * The avatar lives here (not just in the Personal tab's own
             * identity card) so every tab shows who's logged in — the
             * Personal tab used to repeat a near-identical banner above
             * every single tab, which was the duplication being fixed.
             */
            topbarUserInfo() {
                const u = this.currentUser;
                if (!u) return "";
                let html = "";

                // Avatar initials: NSS.initials (nss-config.js), the ONE rule - the sidebar's user box and the member pages use it too
                if (u.person_name) {
                    html += `<span class="user-avatar">${this._esc(NSS.initials(u.person_name))}</span>`;
                }

                // Person name
                if (u.person_name) {
                    html += `<span class="user-name">${this._esc(u.person_name)}</span>`;
                }

                // Sangha Sevi ID (e.g. SS1)
                if (u.sangha_sevi_id) {
                    html += `<span class="user-ss-id">${this._esc(u.sangha_sevi_id)}</span>`;
                }

                // Sakha ERP ID (e.g. ESS123)
                if (u.local_sakha_erp_id) {
                    html += `<span class="user-sakha-id data-erp-no">${this._esc(u.local_sakha_erp_id)}</span>`;
                }

                // Sakha name
                if (u.sakha_name) {
                    html += `<span class="user-sakha-name">${this._esc(u.sakha_name)}</span>`;
                }

                // Identity chips (owner 19-12-2026): ONE chip for the highest governance seat or role, plus the highest finance role
                // on its own - the ladder and the rules are NSSLayout.identityChips above. Display only: the user's roles, scopes and
                // admin tabs are untouched.
                for (const chip of NSSLayout.identityChips(u)) {
                    html += `<span class="role-badge${chip.cls ? " " + this._esc(chip.cls) : ""}">${this._esc(chip.label)}</span>`;
                }

                return html;
            },

            /**
             * Sidebar footer user-info HTML.
             * Shows: avatar initials, person name, SS ID, logout button.
             */
            sidebarFooterInfo() {
                const u = this.currentUser;
                if (!u) return "";
                // owner 2026-12-23 audit: this box showed "SA" (the first two letters) for Sandeep Kumar Panda while the top bar showed "SP"
                const initials = this._esc(u.person_name ? NSS.initials(u.person_name) : "U");
                const name = this._esc(u.person_name || "Loading...");
                const ssId = this._esc(u.sangha_sevi_id || "");

                return `
                    <div class="avatar">${initials}</div>
                    <div class="user-info">
                        <div class="user-name">${name}</div>
                        <div class="user-id">${ssId}</div>
                    </div>
                    <button class="logout-btn" type="button" data-nss-action="logout" title="Sign out">
                        <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor" width="18" height="18">
                            <path stroke-linecap="round" stroke-linejoin="round" d="M8.25 9V5.25A2.25 2.25 0 0 1 10.5 3h6a2.25 2.25 0 0 1 2.25 2.25v13.5A2.25 2.25 0 0 1 16.5 21h-6a2.25 2.25 0 0 1-2.25-2.25V15m-3 0-3-3m0 0 3-3m-3 3H15" />
                        </svg>
                    </button>
                `;
            },

            /**
             * Simple HTML escaper to prevent XSS from user data.
             */
            _esc(str) {
                if (!str) return "";
                const div = document.createElement("div");
                div.textContent = str;
                return div.innerHTML;
            },

            logout() {
                NSSAuth.logout();
            },
        };
    },

    /**
     * Shared auth initialization. Call from init().
     * Loads /api/v1/auth/me and sets this.currentUser.
     * Returns true if auth succeeded, false if redirected to login.
     *
     * Only a genuine authentication/authorization refusal (401/403) ends the
     * session. A 429 from the rate limiter, a 5xx, or a dropped connection are
     * transient: the credentials are still good, so the session is kept and the
     * cached profile (nss_user) renders the layout instead. Treating those as
     * "session invalid" cleared the tokens and dumped the user back on /login
     * mid-task — reachable in normal use, because the default limiter allows
     * 60 requests/minute per IP and a few quick tab switches exceed that.
     *
     * @param {Object} component - The Alpine component (this)
     * @param {Object} [opts] - Options
     * @param {string[]} [opts.requiredPermissions] - At least one required
     * @param {string} [opts.redirectUrl] - Where to send unauthorized users (default: /login)
     */
    async initAuth(component, opts = {}) {
        if (!NSSAuth.requireAuth()) {
            component.authLoading = false;
            return false;
        }

        const endSession = () => {
            NSSAuth.clearTokens();
            window.location.href = opts.redirectUrl || "/login";
            component.authLoading = false;
            return false;
        };

        try {
            let res = await NSSAuth.apiFetch("/api/v1/auth/me");

            if (res.status === 429) {
                // One polite retry, honouring Retry-After when the server
                // sends one (slowapi does), capped so init cannot hang.
                const after = parseInt(
                    (res.headers && res.headers.get("Retry-After")) || "", 10
                );
                const waitMs = Math.min(
                    Number.isFinite(after) ? after * 1000 : 1000, 5000
                );
                await new Promise(r => setTimeout(r, waitMs));
                res = await NSSAuth.apiFetch("/api/v1/auth/me");
            }

            if (res.ok) {
                component.currentUser = await res.json();
                NSSAuth.setCachedUser(component.currentUser);
                // The current Terms of Service / Privacy Policy are not accepted yet (owner 2026-12-29): a member
                // who is still signed in (e.g. "Remember me") is asked on the sign-in page before using the app.
                if (component.currentUser && component.currentUser.needs_policy_acceptance) {
                    window.location.href = "/login?accept=terms";
                    component.authLoading = false;
                    return false;
                }
            } else if (res.status === 401 || res.status === 403) {
                return endSession();
            } else {
                // Transient (429 after retry, 5xx). Keep the session and fall
                // back to the last known profile so the page still renders.
                const cached = NSSAuth.getCachedUser();
                if (!cached) return endSession();
                component.currentUser = cached;
                component.authWarning =
                    "Could not refresh your profile just now — showing the last " +
                    "loaded version. Reload in a moment to update it.";
            }
        } catch {
            // Network-level failure: apiFetch only throws once it has already
            // decided the session is unrecoverable, or the request never left
            // the browser. Without a cached profile there is nothing to render.
            const cached = NSSAuth.getCachedUser();
            if (!cached || !NSSAuth.isLoggedIn()) return endSession();
            component.currentUser = cached;
            component.authWarning =
                "Could not reach the server — showing the last loaded version " +
                "of your profile.";
        } finally {
            component.authLoading = false;
        }

        // Permission guard
        if (opts.requiredPermissions && opts.requiredPermissions.length) {
            const perms = component.currentUser.permissions || [];
            const hasAny = opts.requiredPermissions.some(p => perms.includes(p));
            if (!hasAny) {
                window.location.href = opts.redirectUrl || "/dashboard";
                return false;
            }
        }

        return true;
    },
};

/**
 * Delegated handler for layout actions rendered through Alpine's x-html.
 *
 * The sidebar footer markup is injected as an HTML string, so it cannot carry
 * an inline onclick= handler: the Content-Security-Policy script-src directive
 * deliberately omits 'unsafe-inline' (see
 * docs/03_Solution/security/TIER5_SECURITY_AUDIT.md item A2). A single
 * document-level listener keyed on data-nss-action is also independent of
 * whether Alpine initialises directives inside x-html content.
 *
 * Add new layout actions here rather than reintroducing inline handlers.
 */
document.addEventListener("click", (event) => {
    const target = event.target.closest("[data-nss-action]");
    if (!target) return;

    if (target.dataset.nssAction === "logout") {
        event.preventDefault();
        NSSAuth.logout();
    }
});
