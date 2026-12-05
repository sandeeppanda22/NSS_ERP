/**
 * NSS ERP — User Guide page (/guide), owner request 2026-12-04.
 *
 * Alpine component for guide.html. All text comes from GET /api/v1/guide
 * (database-driven); this file only lays it out, searches it and remembers
 * the reader's choices (large text). No inline event handlers: the page runs
 * under the CSP (script-src has no 'unsafe-inline').
 *
 * Plain-language rule for this page: no jargon in the labels, big targets,
 * one topic open at a time so a reader is never lost in a long list.
 */

const GUIDE_LARGE_TEXT_KEY = "nss_guide_large_text";

function guidePage() {
    return {
        loading: true,
        error: "",
        data: null,
        tab: "member",
        query: "",
        openTopicCode: null,
        largeText: false,

        init() {
            NSSAuth.requireAuth();
            if (!NSSAuth.isLoggedIn()) return;
            this.largeText = localStorage.getItem(GUIDE_LARGE_TEXT_KEY) === "1";
            this.load();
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

        // ── Tabs and size ───────────────────────────────────────

        showTab(name) {
            this.tab = name;
            this.openTopicCode = null;
        },

        toggleLargeText() {
            this.largeText = !this.largeText;
            localStorage.setItem(GUIDE_LARGE_TEXT_KEY, this.largeText ? "1" : "0");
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

        // Topics of one audience grouped by section, in the order the server sent them.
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

        memberSections() {
            return this.data ? this.sectionsFor(this.data.member_topics) : [];
        },

        adminSections() {
            return this.data ? this.sectionsFor(this.data.admin_topics) : [];
        },

        memberFaqs() {
            return this.data ? (this.data.member_faqs || []).filter((f) => this.faqMatches(f)) : [];
        },

        adminFaqs() {
            return this.data ? (this.data.admin_faqs || []).filter((f) => this.faqMatches(f)) : [];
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
