/**
 * NSS ERP — User Guide page (/guide), owner request 2026-12-04; redone 2026-12-06 in the app's own shell
 * (sidebar, top bar, cards: the same as the dashboard and the Admin Console).
 *
 * Alpine component for guide.html. All text comes from GET /api/v1/guide (database-driven); this file only
 * lays it out, searches it and remembers the reader's choices (large text). No inline event handlers: the
 * page runs under the CSP (script-src has no 'unsafe-inline').
 *
 * ONE piece of markup serves the member guide and the admin guide: `tab` says which one is shown.
 */

const GUIDE_LARGE_TEXT_KEY = "nss_guide_large_text";
const GUIDE_FAQ_SECTION = "__questions";

function guidePage() {
    return {
        ...NSSLayout.mixin(),

        loading: true,
        error: "",
        data: null,
        tab: "member",
        query: "",
        openTopicCode: null,
        activeSection: null,       // null = everything; a section title; or GUIDE_FAQ_SECTION
        largeText: false,
        zoom: null,                // address of the picture shown full size
        FAQ_SECTION: GUIDE_FAQ_SECTION,

        async init() {
            if (!NSSAuth.requireAuth()) return;
            if (!NSSAuth.isLoggedIn()) return;
            this.largeText = localStorage.getItem(GUIDE_LARGE_TEXT_KEY) === "1";
            // Close the full-size picture with the Escape key too.
            window.addEventListener("keydown", (e) => { if (e.key === "Escape") this.zoom = null; });
            const signedIn = await NSSLayout.initAuth(this);
            if (!signedIn) return;
            await this.load();
        },

        async load() {
            this.loading = true;
            this.error = "";
            try {
                const res = await NSSAuth.apiFetch("/api/v1/guide");
                if (!res.ok) {
                    this.error = "The guide could not be loaded. Please try again in a moment.";
                    return;
                }
                this.data = await res.json();
                if (!this.data.show_admin_guide && this.tab === "admin") this.tab = "member";
            } catch (e) {
                this.error = "The guide could not be loaded. Check your connection and try again.";
            } finally {
                this.loading = false;
            }
        },

        // ── Tabs, section filter and size ───────────────────────

        showTab(name) {
            this.tab = name;
            this.openTopicCode = null;
            this.activeSection = null;
        },

        toggleLargeText() {
            this.largeText = !this.largeText;
            localStorage.setItem(GUIDE_LARGE_TEXT_KEY, this.largeText ? "1" : "0");
        },

        // ── The data of the tab being read ──────────────────────

        tabTopics() {
            if (!this.data) return [];
            return this.tab === "admin" ? this.data.admin_topics : this.data.member_topics;
        },

        tabFaqs() {
            if (!this.data) return [];
            const faqs = this.tab === "admin" ? this.data.admin_faqs : this.data.member_faqs;
            return (faqs || []).filter((f) => this.faqMatches(f));
        },

        topicCount(which) {
            if (!this.data) return 0;
            return (which === "admin" ? this.data.admin_topics : this.data.member_topics).length;
        },

        // ── Search (plain text match on title, summary, steps, questions, answers) ──

        matches(text) {
            const q = this.query.trim().toLowerCase();
            if (!q) return true;
            return String(text || "").toLowerCase().includes(q);
        },

        topicMatches(topic) {
            if (this.matches(topic.title) || this.matches(topic.summary)) return true;
            return topic.steps.some((s) => this.matches(s.text));
        },

        faqMatches(faq) {
            return this.matches(faq.question) || this.matches(faq.answer);
        },

        // Topics grouped by section, in the order the server sent them (only the ones that match the search).
        sectionsFor(topics) {
            const sections = [];
            const byName = {};
            for (const topic of topics || []) {
                if (!this.topicMatches(topic)) continue;
                if (!byName[topic.section_title]) {
                    byName[topic.section_title] = { title: topic.section_title, topics: [] };
                    sections.push(byName[topic.section_title]);
                }
                byName[topic.section_title].topics.push(topic);
            }
            return sections;
        },

        // What the page shows: every section, or only the one chosen in the sidebar (none when "Questions" is chosen).
        visibleSections() {
            if (this.activeSection === GUIDE_FAQ_SECTION) return [];
            const all = this.sectionsFor(this.tabTopics());
            return this.activeSection === null ? all : all.filter((s) => s.title === this.activeSection);
        },

        showFaqs() {
            return this.activeSection === null || this.activeSection === GUIDE_FAQ_SECTION;
        },

        // ── Topic accordion (one open at a time) ────────────────

        isOpen(topic) {
            return this.openTopicCode === topic.topic_code;
        },

        toggleTopic(topic) {
            this.openTopicCode = this.isOpen(topic) ? null : topic.topic_code;
        },

        // A missing picture shows a short text instead of a broken image. The flag is cleared again
        // if the picture does load, so one early error can never hide a picture that works.
        pictureFailed(event) {
            console.warn("Guide picture did not load:", event.target.currentSrc || event.target.src);
            const figure = event.target.closest("figure");
            if (figure) figure.classList.add("guide-picture-missing");
        },

        pictureLoaded(event) {
            const figure = event.target.closest("figure");
            if (figure) figure.classList.remove("guide-picture-missing");
        },

        printPage() {
            window.print();
        },
    };
}
