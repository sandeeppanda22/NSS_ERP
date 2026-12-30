/**
 * NSS ERP — Registration Page (Tier 5)
 *
 * Alpine.js component for multi-step registration form.
 * Steps:
 *   1. Personal details (name, DOB, gender, contact)
 *   2. Membership claim details (optional toggle)
 *      - Select Sakha first, then Local Sakha Number appears
 *      - Darshaka: Local Sakha Number optional
 *      - Non-Darshaka: Local Sakha Number required
 *      - Optional: attending another Sangha as Darshak
 *   3. Password creation
 *   4. Success screen (Person ID only — pending admin approval)
 *
 * Calls POST /api/v1/register (public — no auth required).
 * Loads dropdown data from Foundation master_data API.
 *
 * Authority: SOL-AUTH-006 (Registration Claim Business Rules)
 */

function registerApp() {
    return {
        step: 1,
        loading: false,
        error: "",
        confirmPassword: "",

        // "Previously registered? Add membership" flow — mode stays 'new'
        // for the ordinary wizard; switches to 'existing' once lookupExisting()
        // verifies a Person ID + DOB that has no account/claim/SS yet.
        // Submits to POST /register/claim instead of POST /register.
        mode: "new",

        // Standalone "Apply for Darshak" entry (step === 'darshak-entry') —
        // a dedicated, visitor-facing shortcut into the SAME wizard/claim
        // plumbing above. It only decides which branch to start (existing
        // Person ID via lookupExisting(), or a fresh person via the normal
        // step-1 wizard) and pre-locks the membership type to Darshaka
        // (PROBATIONARY) once personal/identity details are settled — no
        // new backend endpoint, no duplicate submit logic.
        darshakFlow: false,
        lookup: {
            person_id: "",
            date_of_birth: "",
            loading: false,
        },
        existingPerson: {
            person_pk: "",
            person_id: "",
            person_name: "",
        },

        // Dropdown data
        genders: [],
        maritalStatuses: [],
        bloodGroups: [],
        membershipTypes: [],
        sakhas: [],

        // Address lookup data
        regCountries: [],
        regStates: [],
        regDistricts: [],
        regCities: [],
        regPostalCodes: [],
        regPostOffices: [],
        regPostOfficesLoading: false,
        // The postal_code_pk resolved client-side from regPostalCodes once
        // the typed postal_code_value exactly matches a known PIN — scopes
        // the Post Office field, which has no meaning without a real PIN.
        regMatchedPostalCodePk: "",

        // Form data
        form: {
            first_name: "",
            middle_name: "",
            last_name: "",
            date_of_birth: "",
            gender_master_data_pk: "",
            marital_status_master_data_pk: "",
            blood_group_master_data_pk: "",
            country_phone_code: NSS.DEFAULT_COUNTRY_CODE,
            mobile_number: "",
            email: "",
            // Optional Aadhaar (GDR-011). Never persisted in the sessionStorage
            // draft (saveDraft strips it) and cleared after a successful submit.
            aadhaar_number: "",
            // Address
            country_pk: "",
            state_pk: "",
            district_pk: "",
            city_village_name: "",
            postal_code_value: "",
            post_office_name: "",
            address_line_1: "",
            address_line_2: "",
            landmark: "",
            // Membership
            has_membership: false,
            membership_type_master_data_pk: "",
            organization_pk: "",
            joining_date: "",
            // Legacy vs new (GDR-009): "yes" | "no" | "" (unanswered). The
            // payload's is_legacy_member is derived from it — never from
            // whether a number was typed.
            legacy_choice: "",
            claimed_local_sakha_number: "",
            claimed_credential_document_number: "",
            is_attending_as_darshak: false,
            darshak_organization_pk: "",
            darshak_legacy_choice: "",
            darshak_local_sakha_number: "",
            password: "",
            // Register with Google (owner 2026-12-26): the server's 30-minute ticket. With a
            // membership claim, the Google account becomes a login link when the claim is approved.
            google_ticket: "",
            google_email: "",
            // "I agree to the Terms of Service and the Privacy Policy" (owner 2026-12-29): ticked on page 2, which every
            // route through the form passes; sent as accept_policies and recorded by the server. Never restored from a draft.
            accept_policies: false,
            // a minor's parent or guardian: Sangha Sevi ID or Person ID (owner 2026-12-29)
            guardian_id: "",
        },

        // "Continue with Google" (shown only when the server has Google sign-in on)
        googleEnabled: false,
        googleLoading: false,
        googleError: "",
        googleErrorCode: "",   // ALREADY_MEMBER / ALREADY_REGISTERING from the server
        googleErrorEmail: "",  // the Google account's email, for the "already registered" card
        googleNotice: "",
        googleNotShared: [],   // optional details Google did not fill in, and why (shown on page 2)

        // Registration result
        result: {
            person_pk: "",
            person_id: "",
            person_name: "",
            message: "",
        },

        async init() {
            // Redirect if already logged in
            NSSAuth.redirectIfLoggedIn("/dashboard");

            await this.loadReferenceData();
            await this.restoreDraft();

            // Load Google's script now (not on click), so the button's popup is not blocked.
            if (window.NSSGoogle) {
                NSSGoogle.ready().then((cfg) => { this.googleEnabled = !!cfg; });
            }

            // Persist step + form (never the password) on every change, so
            // an accidental refresh resumes where the registrant left off
            // instead of silently dropping back to step 1 with a blank
            // form. Mirrors the sessionStorage pattern dashboard.js already
            // uses for its active-tab restore.
            this.$watch("form", () => this.saveDraft());
            this.$watch("step", () => this.saveDraft());
        },

        // Load a previously-saved draft (if any) and re-populate the
        // address cascade's dependent dropdowns to match it. Uses the
        // cascade's plain loadStates/loadDistricts/loadCities/loadPostalCodes
        // — NOT onCountryChange/onStateChange/onDistrictChange, which clear
        // child form fields on the assumption a human just changed the
        // parent dropdown; that would erase the very values being restored.
        async restoreDraft() {
            let draft;
            try {
                const raw = sessionStorage.getItem("nss_register_draft");
                if (!raw) return;
                draft = JSON.parse(raw);
            } catch (_) {
                return;
            }
            if (!draft || typeof draft !== "object" || !draft.form) return;

            const savedPostOffice = draft.form.post_office_name || "";
            Object.assign(this.form, draft.form, { password: "", accept_policies: false });
            this.confirmPassword = "";
            if ([1, 2, 3].includes(draft.step)) this.step = draft.step;

            await this._reloadAddressLists(savedPostOffice);
        },

        // Re-load the address cascade's dependent lists to match the values already in the
        // form (a restored draft, or an address filled in from Google). Uses the plain
        // loadStates/loadDistricts/loadCities/loadPostalCodes - NOT onCountryChange & co.,
        // which clear the child fields on the assumption a person just changed the parent.
        async _reloadAddressLists(postOfficeName) {
            if (this.form.country_pk) {
                await this._locCascade.loadStates(this, this.form.country_pk);
            }
            if (this.form.state_pk) {
                await this._locCascade.loadDistricts(this, this.form.state_pk);
            }
            if (this.form.district_pk) {
                // PIN suggestions are narrowed by district (owner 2026-10-30);
                // sparse city_village seed => few suggestions, free text still OK.
                await Promise.all([
                    this._locCascade.loadCities(this, this.form.district_pk),
                    this._locCascade.loadPostalCodes(this, this.form.district_pk),
                ]);
            }

            // Re-resolve the matched PIN against the just-reloaded list and
            // restore Post Office suggestions — mirrors onRegPostalCodeChange()
            // but without its form.post_office_name = "" reset.
            const code = (this.form.postal_code_value || "").trim();
            const match = code
                ? this.regPostalCodes.find(pc => (pc.postal_code || "").trim() === code)
                : null;
            this.regMatchedPostalCodePk = match ? match.postal_code_pk : "";
            this.form.post_office_name = postOfficeName || "";
            await this.loadRegPostOffices();
        },

        // Draft is cleared on successful registration (register()) so a
        // later visit to this page starts fresh rather than resuming a
        // completed signup.
        saveDraft() {
            if (this.step >= 4) return;
            if (this.mode === "existing") return; // don't clobber a 'new' draft with existing-mode state
            try {
                const { password, aadhaar_number, ...formNoPassword } = this.form;
                sessionStorage.setItem("nss_register_draft", JSON.stringify({
                    step: this.step,
                    form: formNoPassword,
                }));
            } catch (_) {
                // Storage unavailable (private browsing, quota) — the
                // registrant can still complete the form in one sitting.
            }
        },

        // Every dropdown this page needs, in one round trip — public,
        // no auth (this visitor has no JWT yet). See
        // GET /api/v1/register/reference-data (api/routers/registration.py).
        async loadReferenceData() {
            try {
                const res = await fetch("/api/v1/register/reference-data");
                if (res.ok) {
                    const data = await res.json();
                    this.genders = data.genders;
                    this.maritalStatuses = data.marital_statuses;
                    this.bloodGroups = data.blood_groups;
                    this.membershipTypes = data.membership_types;
                    this.sakhas = data.sakhas;
                    this.regCountries = data.countries;
                    if (data.minor_age_years) this.minorAgeYears = data.minor_age_years;
                }
            } catch (err) {
                console.error("Failed to load reference data:", err);
            }
        },

        // ── A minor's parent or guardian (owner 2026-12-29) ─────────────
        // Younger than minorAgeYears (from the server) and claiming membership: the Sangha Sevi ID or Person ID of a
        // parent or guardian who can sign in; they give consent from their own dashboard before approval. The server
        // decides again (api/services/guardian_consent_service.py); this only shows the field and asks for it.
        minorAgeYears: 18,
        _birthDate() {
            return this.mode === "existing" ? this.lookup.date_of_birth : this.form.date_of_birth;
        },
        isMinor() {
            const dob = this._birthDate();
            if (!dob) return false;
            const [y, m, d] = String(dob).slice(0, 10).split("-").map(Number);
            if (!y || !m || !d) return false;
            const now = new Date();
            let age = now.getFullYear() - y;
            if (now.getMonth() + 1 < m || (now.getMonth() + 1 === m && now.getDate() < d)) age -= 1;
            return age < this.minorAgeYears;
        },
        needsGuardian() {
            return !!this.form.has_membership && this.isMinor();
        },

        // ── Address cascade (shared utility) ────────────────────────────

        _locCascade: NSSLocation.create({
            fetchFn: fetch,
            basePath: '/api/v1/register',
            arrays: {
                countries: 'regCountries',
                states: 'regStates',
                districts: 'regDistricts',
                cities: 'regCities',
                postalCodes: 'regPostalCodes',
            },
            form: 'form',
        }),

        onRegCountryChange()     { this._locCascade.onCountryChange(this); this.onRegPostalCodeChange(); },
        onRegStateChange()       { this._locCascade.onStateChange(this); this.onRegPostalCodeChange(); },
        onRegDistrictChange()    { this._locCascade.onDistrictChange(this); this.onRegPostalCodeChange(); },

        // When the registrant picks (or types an exact match of) a known
        // city/village, auto-fill the PIN from the city_village→postal_code
        // mapping. If the name isn't on file, or the matched record has no
        // mapped PIN, the field is left untouched for the user to type by
        // hand (mapping gap — common outside Odisha).
        onRegCityVillageChange() {
            const name = (this.form.city_village_name || "").trim().toLowerCase();
            if (!name) return;
            const match = this.regCities.find(
                cv => (cv.city_village_name || "").trim().toLowerCase() === name
            );
            if (match && match.postal_code) {
                this.form.postal_code_value = match.postal_code;
            }
            this.onRegPostalCodeChange();
        },

        // When the typed PIN exactly matches a known postal_code row,
        // resolve its postal_code_pk client-side (the submit payload still
        // sends postal_code_value as text — this is only to scope the Post
        // Office suggestions, which have no meaning without a real PIN).
        // No match (a brand-new PIN) just clears Post Office — it will be
        // created without one, same as resolve_or_create_postal_code()
        // creating the PIN itself on submit.
        onRegPostalCodeChange() {
            const code = (this.form.postal_code_value || "").trim();
            const match = code
                ? this.regPostalCodes.find(pc => (pc.postal_code || "").trim() === code)
                : null;
            this.regMatchedPostalCodePk = match ? match.postal_code_pk : "";
            this.form.post_office_name = "";
            this.loadRegPostOffices();
        },

        async loadRegPostOffices() {
            this.regPostOffices = [];
            if (!this.regMatchedPostalCodePk) return;
            this.regPostOfficesLoading = true;
            try {
                const res = await fetch(`/api/v1/register/post-offices?postal_code_pk=${this.regMatchedPostalCodePk}`);
                if (res.ok) this.regPostOffices = await res.json();
            } catch (_) {
                // Suggestions only — a failed fetch just leaves the Post
                // Office field as free text with no datalist options.
            } finally {
                this.regPostOfficesLoading = false;
            }
        },

        // "Find a Sakha near me" (SOL-ARCH-010 Amendment, revised 2026-10-04) —
        // the registrant's address must NEVER hide a Sakha. A Darshak attends
        // a Sakha outside their home district, and ~1/3 of Sakhas have no
        // backfilled district_pk and would vanish under a hard filter. So we
        // keep the FULL list (loaded once by reference-data) and only RE-ORDER
        // it: Sakhas in the selected district first, then the selected state,
        // then everyone else — all still present and selectable.
        get sakhasNearFirst() {
            const dpk = this.form.district_pk;
            const spk = this.form.state_pk;
            const rank = (s) => (dpk && s.district_pk === dpk) ? 0
                              : (spk && s.state_pk === spk) ? 1 : 2;
            return [...this.sakhas].sort(
                (a, b) => rank(a) - rank(b) ||
                    (a.organization_name || "").localeCompare(b.organization_name || "")
            );
        },

        // ── Title Case helper ─────────────────────────────────────────

        /**
         * Capitalize first letter of every word (Title Case).
         * Applied live on name fields for UX; also enforced server-side.
         */
        toTitleCase(str) {
            return str.replace(/\b\w/g, c => c.toUpperCase());
        },

        onNameInput(field) {
            this.form[field] = this.toTitleCase(this.form[field]);
        },

        // ── Computed helpers ──────────────────────────────────────────

        /**
         * Check if the selected membership type is PROBATIONARY (Darshaka).
         */
        isDarshaka() {
            if (!this.form.membership_type_master_data_pk) return false;
            const selected = this.membershipTypes.find(
                t => t.master_data_pk === this.form.membership_type_master_data_pk
            );
            return selected && selected.value_code === "PROBATIONARY";
        },

        /**
         * Get membership type display name for a given pk.
         */
        membershipTypeName(pk) {
            const t = this.membershipTypes.find(m => m.master_data_pk === pk);
            if (!t) return "";
            return t.value_code === "PROBATIONARY" ? "Darshaka" : t.value_name;
        },

        /**
         * The Darshaka (PROBATIONARY) membership type's master_data_pk —
         * used by the standalone Darshak flow to pre-lock Step 2's
         * Membership Type instead of asking the applicant to pick it.
         */
        darshakaTypePk() {
            const t = this.membershipTypes.find(m => m.value_code === "PROBATIONARY");
            return t ? t.master_data_pk : "";
        },

        // ── Standalone "Apply for Darshak" entry ────────────────────────
        // Branches on whether the applicant already has a Person ID:
        //   - Yes: reuse the existing lookupExisting() → POST /register/claim
        //     path (verifies Person ID + DOB, then applies at a Sakha).
        //   - No: reuse the normal Step 1 wizard → POST /register with
        //     has_membership=true (creates the person, then applies at a
        //     Sakha). Both branches lock Step 2's membership type to
        //     Darshaka — no new endpoint, no duplicated submit logic.

        goDarshakEntry() {
            this.error = "";
            this.step = "darshak-entry";
        },

        startDarshakExisting() {
            this.darshakFlow = true;
            this.goLookupExisting();
        },

        startDarshakNew() {
            this.darshakFlow = true;
            this.error = "";
            this.form.has_membership = true;
            this.step = 1;
        },

        // ── "Previously registered? Add membership" flow ────────────────
        // For a person who registered earlier with has_membership=false:
        // no account exists for them (user decision, 2026-10-06), so they
        // can't log in to add membership — this public lookup, keyed on
        // Person ID + DOB, re-identifies them and skips straight to the
        // membership step instead of re-asking for personal details.

        goLookupExisting() {
            this.error = "";
            this.lookup = { person_id: "", date_of_birth: "", loading: false };
            this.step = "lookup";
        },

        async lookupExisting() {
            this.error = "";
            this.lookup.loading = true;
            try {
                const res = await fetch("/api/v1/register/lookup-existing", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({
                        person_id: this.lookup.person_id.trim(),
                        date_of_birth: this.lookup.date_of_birth,
                    }),
                });
                const data = await res.json().catch(() => ({}));
                if (!res.ok) {
                    this.error = NSS.errorMessage(data, res.status);
                    return;
                }
                this.existingPerson = {
                    person_pk: data.person_pk,
                    person_id: data.person_id,
                    person_name: data.person_name,
                };
                this.mode = "existing";
                this.form.has_membership = true;
                if (this.darshakFlow) {
                    this.form.membership_type_master_data_pk = this.darshakaTypePk();
                }
                this.step = 2;
            } catch (err) {
                this.error = "Unable to connect to server. Please try again.";
            } finally {
                this.lookup.loading = false;
            }
        },

        // ── Step navigation with validation ────────────────────────

        async goStep2() {
            this.error = "";

            if (!this.form.first_name.trim()) {
                this.error = "First name is required.";
                return;
            }

            if (!this.form.last_name.trim()) {
                this.error = "Last name is required.";
                return;
            }

            if (!this.form.date_of_birth) {
                this.error = "Date of birth is required.";
                return;
            }

            if (!this.form.gender_master_data_pk) {
                this.error = "Gender is required.";
                return;
            }

            if (!this.form.mobile_number && !this.form.email) {
                this.error = "At least one of mobile number or email is required.";
                return;
            }

            // Validate mobile (country-wise) + email format — MBR-CONTACT-01/02.
            const mobileErr = NSS.validateMobile(this.form.country_phone_code, this.form.mobile_number);
            if (mobileErr) {
                this.error = mobileErr;
                return;
            }
            const emailErr = NSS.validateEmail(this.form.email);
            if (emailErr) {
                this.error = emailErr;
                return;
            }
            // Optional Aadhaar (GDR-011): blank is fine, otherwise the shared validator.
            const aadhaarErr = NSS.aadhaar.validate(this.form.aadhaar_number);
            if (aadhaarErr) {
                this.error = aadhaarErr;
                return;
            }

            // ── Check for duplicate mobile/email before proceeding ────
            // POST with a JSON body, not GET with query params (2026-10-05) —
            // mobile number and email are PII and must not land in access logs.
            try {
                const body = {};
                if (this.form.mobile_number && this.form.country_phone_code) {
                    body.mobile_number = this.form.mobile_number;
                    body.country_phone_code = this.form.country_phone_code;
                }
                if (this.form.email) {
                    body.email = this.form.email.trim();
                }

                const res = await fetch("/api/v1/register/check-duplicate", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify(body),
                });
                if (res.ok) {
                    const data = await res.json();
                    const errors = [];
                    if (data.mobile_exists) {
                        errors.push("A person with this mobile number already exists.");
                    }
                    if (data.email_exists) {
                        errors.push("A person with this email already exists.");
                    }
                    if (errors.length > 0) {
                        this.error = errors.join(" ");
                        return;
                    }
                }
            } catch (_) {
                // Non-blocking — if the check fails, the backend will catch it on submit
            }

            if (this.darshakFlow) {
                this.form.membership_type_master_data_pk = this.darshakaTypePk();
            }
            this.step = 2;
        },

        goStep3() {
            this.error = "";

            if (this.form.has_membership) {
                if (!this.form.membership_type_master_data_pk) {
                    this.error = "Membership type is required.";
                    return;
                }
                if (!this.form.organization_pk) {
                    this.error = "Sakha selection is required.";
                    return;
                }

                // Legacy vs new (GDR-009): the question must be answered in every
                // flow; a legacy member must give their existing Local Sakha
                // Number, a new member gives none (auto-generated at approval).
                if (!this.form.legacy_choice) {
                    this.error = "Please tell us whether you were already a member of NSS before this system.";
                    return;
                }
                if (this.form.legacy_choice === "yes" && !this.form.claimed_local_sakha_number.trim()) {
                    this.error = "Local Sakha Number is required for an existing member.";
                    return;
                }

                // GDR-009 §2A: a legacy member also gives the Parichaya/Anumati
                // Patra number on their card (<n>/<yyyy>/<yyyy+1>); a new member
                // gives none — it is generated on approval.
                if (this.form.legacy_choice === "yes") {
                    const m = /^([1-9][0-9]*)\/([0-9]{4})\/([0-9]{4})$/.exec(this.form.claimed_credential_document_number.trim());
                    if (!m) {
                        this.error = (this.isDarshaka() ? "Anumati Patra" : "Parichaya Patra") + " Number is required in the form number/year/next year (e.g. 345/2026/2027).";
                        return;
                    }
                    if (Number(m[3]) !== Number(m[2]) + 1) {
                        this.error = "The two years in the card number must be consecutive (e.g. 345/2026/2027).";
                        return;
                    }
                }

                // Darshak attendance: must have org + its own local number
                if (this.form.is_attending_as_darshak) {
                    if (!this.form.darshak_organization_pk) {
                        this.error = "Select the Sakha you are attending as Darshak.";
                        return;
                    }
                    if (!this.form.darshak_legacy_choice) {
                        this.error = "Please tell us whether you were already a Darshak at that Sakha.";
                        return;
                    }
                    if (this.form.darshak_legacy_choice === "yes" && !this.form.darshak_local_sakha_number.trim()) {
                        this.error = "Local Sakha Number at the Darshak Sakha is required for an existing Darshak.";
                        return;
                    }
                }
            }

            // A minor who claims membership names a parent or guardian (owner 2026-12-29).
            if (this.needsGuardian() && !this.form.guardian_id.trim()) {
                this.error = `You are under ${this.minorAgeYears}. Enter the Sangha Sevi ID or Person ID of your parent or guardian.`;
                return;
            }

            // The Terms of Service and the Privacy Policy must be accepted (owner 2026-12-29).
            if (!this.form.accept_policies) {
                this.error = "Please tick the box to agree to the Terms of Service and the Privacy Policy.";
                return;
            }

            // Registering with Google (owner 2026-12-27): no password page - submit from here.
            if (this.withGoogle()) {
                return this.register();
            }
            this.step = 3;
        },

        // True while this registration uses a Google account (new registration only).
        withGoogle() {
            return !!this.form.google_ticket && this.mode !== "existing";
        },

        // Step 1's Next button: the address is required unless registering with Google.
        step1Incomplete() {
            const f = this.form;
            if (!f.first_name.trim() || !f.last_name.trim() || !f.date_of_birth || !f.gender_master_data_pk) return true;
            if (!f.mobile_number && !f.email) return true;
            if (this.withGoogle()) return false;
            return !f.country_pk || !f.state_pk || !f.district_pk || !f.city_village_name.trim()
                || !f.postal_code_value.trim() || !f.address_line_1.trim();
        },

        // Legacy-vs-new claim fields (GDR-009) shared by POST /register and
        // POST /register/claim: the explicit flag comes from the radio answer,
        // and the Local Sakha Number + Patra number are sent only for a legacy
        // member (the server 422s a number sent with legacy=false).
        applyLegacyFields(payload) {
            const legacy = this.form.legacy_choice === "yes";
            payload.is_legacy_member = legacy;
            if (legacy) {
                payload.claimed_local_sakha_number = this.form.claimed_local_sakha_number.trim();
                payload.claimed_credential_document_number = this.form.claimed_credential_document_number.trim();
            }
            if (this.form.is_attending_as_darshak && this.form.darshak_organization_pk) {
                const dLegacy = this.form.darshak_legacy_choice === "yes";
                payload.darshak_is_legacy_member = dLegacy;
                if (dLegacy) payload.darshak_local_sakha_number = this.form.darshak_local_sakha_number.trim();
            }
        },

        // ── Reset membership-dependent fields when type changes ────

        onMembershipTypeChange() {
            // Reset Local Sakha Number when switching types
            this.form.legacy_choice = "";
            this.form.claimed_local_sakha_number = "";
            this.form.claimed_credential_document_number = "";
            // Reset darshak fields
            this.form.is_attending_as_darshak = false;
            this.form.darshak_organization_pk = "";
            this.form.darshak_legacy_choice = "";
            this.form.darshak_local_sakha_number = "";
        },

        // ── Password validation ────────────────────────────────────

        isPasswordValid() {
            const pw = this.form.password;
            return (
                pw.length >= NSS.PASSWORD_MIN_LENGTH &&
                /[A-Z]/.test(pw) &&
                /\d/.test(pw) &&
                this.confirmPassword === pw
            );
        },

        // ── Submit registration ────────────────────────────────────

        async register() {
            if (this.mode === "existing") {
                return this.submitExistingClaim();
            }
            return this.submitNewRegistration();
        },

        // Previously-registered person adding membership — POST /register/claim.
        async submitExistingClaim() {
            this.error = "";

            if (!this.isPasswordValid()) {
                this.error = "Please fix password issues before submitting.";
                return;
            }

            this.loading = true;
            try {
                const payload = {
                    person_id: this.existingPerson.person_id,
                    date_of_birth: this.lookup.date_of_birth,
                    membership_type_master_data_pk: this.form.membership_type_master_data_pk,
                    organization_pk: this.form.organization_pk,
                    password: this.form.password,
                    accept_policies: !!this.form.accept_policies,
                };
                if (this.needsGuardian()) payload.guardian_id = this.form.guardian_id.trim().toUpperCase();
                if (this.form.joining_date) payload.joining_date = this.form.joining_date;
                this.applyLegacyFields(payload);
                if (this.form.is_attending_as_darshak && this.form.darshak_organization_pk) {
                    payload.is_attending_as_darshak = true;
                    payload.darshak_organization_pk = this.form.darshak_organization_pk;
                }

                const res = await fetch("/api/v1/register/claim", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify(payload),
                });

                if (!res.ok) {
                    const data = await res.json().catch(() => ({}));
                    this.error = NSS.errorMessage(data, res.status);
                    return;
                }

                const data = await res.json();
                this.result = {
                    person_pk: data.person_pk,
                    person_id: data.person_id,
                    person_name: data.person_name,
                    message: data.message,
                };
                this.step = 4;
            } catch (err) {
                this.error = "Unable to connect to server. Please try again.";
            } finally {
                this.loading = false;
            }
        },

        // "Continue with Google": Google's consent popup -> the server reads name, email,
        // birthday and gender -> fill in what came back (every field stays editable).
        async continueWithGoogle() {
            this.googleError = "";
            this.googleErrorCode = "";
            this.googleErrorEmail = "";
            this.googleNotice = "";
            this.googleLoading = true;
            try {
                const accessToken = await NSSGoogle.requestProfileAccess();
                const res = await fetch("/api/v1/auth/google/registration-profile", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ access_token: accessToken }),
                });
                const data = await res.json().catch(() => ({}));
                if (!res.ok) {
                    this.googleError = NSS.errorMessage(data, res.status);
                    // ALREADY_MEMBER -> a "You are already registered" card with "Go to sign in"
                    this.googleErrorCode = (data.detail && data.detail.code) || "";
                    this.googleErrorEmail = (data.detail && data.detail.email) || "";
                    return;
                }
                if (data.first_name) this.form.first_name = data.first_name;
                if (data.last_name) this.form.last_name = data.last_name;
                if (data.email) this.form.email = data.email;
                if (data.date_of_birth) this.form.date_of_birth = data.date_of_birth;
                if (data.gender_master_data_pk) this.form.gender_master_data_pk = data.gender_master_data_pk;
                // Mobile and address are not asked of Google (owner 2026-12-29): the mobile is typed on page 2
                // (optional), the address under "Check or edit my details" or later (optional).
                this.form.google_ticket = data.google_ticket;
                this.form.google_email = data.email || "";
                this.googleNotShared = data.not_shared || [];

                const missing = data.missing || [];
                if (missing.length) {
                    // Something the next page cannot do without: stay here and say what.
                    this.googleNotice = "Google did not give your " + missing.join(", ")
                        + ". Please fill it in, then press Next.";
                    return;
                }
                this.googleNotice = "";
                // Straight to page 2 (owner 2026-12-27): the same checks as Next (incl. the
                // duplicate mobile / email check); a problem keeps the member here with the message.
                await this.goStep2();
            } catch (err) {
                this.googleError = (err && err.message) || "Google sign-in could not be completed.";
            } finally {
                this.googleLoading = false;
            }
        },

        // Stop using the Google account for this registration (the typed details stay).
        forgetGoogle() {
            this.form.google_ticket = "";
            this.form.google_email = "";
            this.googleNotice = "";
            this.googleNotShared = [];
        },

        async submitNewRegistration() {
            this.error = "";
            const withGoogle = this.withGoogle();

            if (!withGoogle && !this.isPasswordValid()) {
                this.error = "Please fix password issues before submitting.";
                return;
            }
            // With Google the mobile is typed on this page (optional): the same check page 1 makes.
            if (withGoogle && (this.form.mobile_number || "").trim()) {
                const mobileErr = NSS.validateMobile(this.form.country_phone_code, this.form.mobile_number);
                if (mobileErr) { this.error = mobileErr; return; }
            }

            this.loading = true;

            try {
                // Build payload — only send non-empty optional fields. Registering with
                // Google sends no password (owner 2026-12-27).
                const payload = {
                    first_name: this.form.first_name.trim(),
                    has_membership: this.form.has_membership,
                    accept_policies: !!this.form.accept_policies,
                };
                if (!withGoogle) payload.password = this.form.password;

                if (this.form.middle_name) payload.middle_name = this.form.middle_name.trim();
                if (this.form.last_name) payload.last_name = this.form.last_name.trim();
                if (this.form.date_of_birth) payload.date_of_birth = this.form.date_of_birth;
                if (this.form.gender_master_data_pk) payload.gender_master_data_pk = this.form.gender_master_data_pk;
                if (this.form.marital_status_master_data_pk) payload.marital_status_master_data_pk = this.form.marital_status_master_data_pk;
                if (this.form.blood_group_master_data_pk) payload.blood_group_master_data_pk = this.form.blood_group_master_data_pk;

                // Contact
                if (this.form.mobile_number) {
                    payload.country_phone_code = this.form.country_phone_code;
                    payload.mobile_number = this.form.mobile_number;
                }
                if (this.form.email) payload.email = this.form.email.trim();
                if (this.form.google_ticket) payload.google_ticket = this.form.google_ticket;
                const aadhaarValue = NSS.aadhaar.payloadValue(this.form.aadhaar_number, false);
                if (aadhaarValue !== undefined) payload.aadhaar_number = aadhaarValue;

                // Address — mandatory for a registration filled in by hand (user decision,
                // 2026-10-03): sent unconditionally so the backend's own 422 is the single
                // source of truth if the Next button's gate is ever bypassed. Registering
                // with Google it is optional (owner 2026-12-27): only filled boxes are sent.
                const addressFields = {
                    country_pk: this.form.country_pk,
                    state_pk: this.form.state_pk,
                    district_pk: this.form.district_pk,
                    city_village_name: (this.form.city_village_name || "").trim(),
                    postal_code_value: (this.form.postal_code_value || "").trim(),
                    address_line_1: (this.form.address_line_1 || "").trim(),
                };
                for (const [key, value] of Object.entries(addressFields)) {
                    if (!withGoogle || value) payload[key] = value;
                }
                if ((this.form.address_line_2 || "").trim()) payload.address_line_2 = this.form.address_line_2.trim();
                if ((this.form.landmark || "").trim()) payload.landmark = this.form.landmark.trim();

                // Membership claim
                if (this.form.has_membership) {
                    payload.membership_type_master_data_pk = this.form.membership_type_master_data_pk;
                    payload.organization_pk = this.form.organization_pk;
                    if (this.needsGuardian()) payload.guardian_id = this.form.guardian_id.trim().toUpperCase();
                    if (this.form.joining_date) {
                        payload.joining_date = this.form.joining_date;
                    }

                    // Legacy flags + existing numbers (admin verifies at approval)
                    this.applyLegacyFields(payload);

                    // Darshak attendance
                    if (this.form.is_attending_as_darshak && this.form.darshak_organization_pk) {
                        payload.is_attending_as_darshak = true;
                        payload.darshak_organization_pk = this.form.darshak_organization_pk;
                    }
                }

                const res = await fetch("/api/v1/register", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify(payload),
                });

                if (!res.ok) {
                    const data = await res.json().catch(() => ({}));
                    this.error = NSS.errorMessage(data, res.status);
                    return;
                }

                const data = await res.json();
                this.result = {
                    person_pk: data.person_pk,
                    person_id: data.person_id,
                    person_name: data.person_name,
                    message: data.message,
                };
                this.step = 4;
                this.form.aadhaar_number = "";
                this.forgetGoogle();
                sessionStorage.removeItem("nss_register_draft");

            } catch (err) {
                this.error = "Unable to connect to server. Please try again.";
            } finally {
                this.loading = false;
            }
        },
    };
}
