/**
 * NSS ERP — Google sign-in on the browser side (feature/sso-signin).
 *
 * Everything waits for GET /api/v1/auth/google/config: with no GOOGLE_CLIENT_ID on the
 * server, nothing loads and nothing shows.
 *
 * 1. Sign-in button (option A). Drawn in every host that exists:
 *      #google-signin-button  (login page: sign in)
 *      #google-link-button    (member Personal tab: link a Google account)
 *    When Google returns a credential, the window event "nss-google-credential" is
 *    dispatched with the ID token as detail; pages listen with Alpine's
 *    @nss-google-credential.window. No inline handlers (CSP).
 *
 * 2. Register with Google (option (ii), owner 2026-12-26):
 *      NSSGoogle.ready()                -> Promise<config|null> (call at page start, so the
 *                                          click below can open the popup straight away -
 *                                          browsers block popups not opened from a click)
 *      NSSGoogle.requestProfileAccess() -> Promise<access token> from Google's consent popup
 *                                          (name, email, birthday, gender; scopes from the server)
 */
(function () {
    const GIS_SRC = "https://accounts.google.com/gsi/client";
    const BUTTON_HOSTS = ["google-signin-button", "google-link-button"];

    let readyPromise = null;
    let readyCfg = null;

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

    function ready() {
        if (!readyPromise) {
            readyPromise = (async () => {
                try {
                    const res = await fetch("/api/v1/auth/google/config");
                    if (!res.ok) return null;
                    const cfg = await res.json();
                    if (!cfg || !cfg.enabled || !cfg.client_id) return null;
                    await loadGis();
                    readyCfg = cfg;
                    return cfg;
                } catch (_) {
                    return null;
                }
            })();
        }
        return readyPromise;
    }

    async function drawButtons() {
        const hosts = BUTTON_HOSTS.map((id) => document.getElementById(id)).filter(Boolean);
        if (!hosts.length) return;
        const cfg = await ready();
        if (!cfg) return;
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

    function requestProfileAccess() {
        return new Promise((resolve, reject) => {
            const cfg = readyCfg;
            if (!cfg || !(window.google && window.google.accounts && window.google.accounts.oauth2)) {
                reject(new Error("Google sign-in is not available right now."));
                return;
            }
            const client = window.google.accounts.oauth2.initTokenClient({
                client_id: cfg.client_id,
                scope: cfg.registration_scopes,
                callback: (resp) => {
                    if (resp && resp.access_token) resolve(resp.access_token);
                    else reject(new Error("Google did not share your details."));
                },
                error_callback: (err) => {
                    reject(new Error(err && err.type === "popup_closed"
                        ? "The Google window was closed before finishing."
                        : "Google sign-in could not be completed."));
                },
            });
            // select_account: always show Google's account chooser, so "Use a different Google
            // account" really offers another one; consent: show the permissions again.
            client.requestAccessToken({ prompt: "select_account consent" });
        });
    }

    window.NSSGoogle = { ready, requestProfileAccess };

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", drawButtons);
    } else {
        drawButtons();
    }
})();
