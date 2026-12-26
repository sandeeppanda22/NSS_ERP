/**
 * NSS ERP — Google sign-in button (feature/sso-signin, option A).
 *
 * Loads Google Identity Services only when the server says Google sign-in is on
 * (GET /api/v1/auth/google/config), and draws the button in every host that exists:
 *   #google-signin-button  (login page: sign in)
 *   #google-link-button    (member Personal tab: link a Google account)
 * When Google returns a credential, this script dispatches the window event
 * "nss-google-credential" with the ID token as detail. Pages listen with Alpine's
 * @nss-google-credential.window. No inline handlers (CSP).
 */
(function () {
    const GIS_SRC = "https://accounts.google.com/gsi/client";

    function loadGis() {
        return new Promise((resolve, reject) => {
            if (window.google && window.google.accounts && window.google.accounts.id) return resolve();
            const s = document.createElement("script");
            s.src = GIS_SRC;
            s.async = true;
            s.onload = () => resolve();
            s.onerror = () => reject(new Error("Google sign-in script failed to load"));
            document.head.appendChild(s);
        });
    }

    async function init() {
        const hosts = ["google-signin-button", "google-link-button"]
            .map((id) => document.getElementById(id))
            .filter(Boolean);
        if (!hosts.length) return;
        let cfg;
        try {
            const res = await fetch("/api/v1/auth/google/config");
            if (!res.ok) return;
            cfg = await res.json();
        } catch (_) {
            return;
        }
        if (!cfg || !cfg.enabled || !cfg.client_id) return;
        try {
            await loadGis();
        } catch (_) {
            return;
        }
        window.google.accounts.id.initialize({
            client_id: cfg.client_id,
            callback: (resp) => {
                window.dispatchEvent(new CustomEvent("nss-google-credential", { detail: resp.credential }));
            },
        });
        hosts.forEach((host) => {
            window.google.accounts.id.renderButton(host, {
                theme: "outline",
                size: "large",
                text: "signin_with",
                shape: "pill",
                width: 320,
            });
            host.hidden = false;
            host.style.display = "inline-block";   // lets a text-align:center parent centre the button
        });
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", init);
    } else {
        init();
    }
})();
