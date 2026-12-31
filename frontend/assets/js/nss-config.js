/**
 * NSS ERP — Shared Configuration & Display Mappings
 *
 * Single source of truth for display name overrides,
 * badge class lookups, and shared constants.
 *
 * Every page includes this before its own module JS.
 * Module JS can call NSS.typeBadgeClass(code) etc.
 * without duplicating the mapping logic.
 *
 * Design rule: value_code is the stable DB key.
 * Display names come from master_data.value_name (API)
 * unless overridden here per NSS Bye-Law terminology.
 */

const NSS = {
    /* ── Shared constants ──────────────────────────────────────
     * Single source of truth for values used across multiple JS files.
     * Avoids magic numbers scattered in register.js, admin.js, etc.
     */
    DEFAULT_COUNTRY_CODE: "+91",
    MAX_PAGE_SIZE: 500,
    PASSWORD_MIN_LENGTH: 8,
    REDIRECT_DELAY_MS: 1500,

    /* ── Sakha-like organization types (single JS definition) ──
     * Owner decision 2026-10-31: a Sakha Asana (SAKHA_ASANA) is a Sakha
     * Sangha without its own building and counts as a full Sakha
     * everywhere. Every "is this a Sakha?" check/filter in the frontend
     * uses this array / NSS.isSakhaLike(), never a hard-coded
     * "SAKHA_SANGHA". Python: api/helpers.py::SAKHA_LIKE_ORG_TYPES;
     * SQL: nss.fn_is_sakha_like_org_type().
     */
    SAKHA_LIKE_ORG_TYPES: ["SAKHA_SANGHA", "SAKHA_ASANA"],

    /** True for SAKHA_SANGHA and SAKHA_ASANA. */
    isSakhaLike(typeCode) {
        return this.SAKHA_LIKE_ORG_TYPES.includes(typeCode);
    },

    /** Append every Sakha-like type as a repeated ?type_code= on *params*
     *  (URLSearchParams) and return it — for the OR-matching org list endpoints. */
    appendSakhaLikeTypeCodes(params) {
        for (const t of this.SAKHA_LIKE_ORG_TYPES) params.append("type_code", t);
        return params;
    },

    /** Org types sharing one dashboard/tab "level": every Sakha-like type is
     *  the Sakha level; any other type is its own level. */
    orgLevelTypes(typeCode) {
        return this.isSakhaLike(typeCode) ? this.SAKHA_LIKE_ORG_TYPES : [typeCode];
    },

    /* ── Membership type display name overrides ──────────────
     * DB stores value_name from master_data.
     * These overrides map value_code → portal display label
     * when the Bye-Law term differs from the DB name.
     *
     * If a code is NOT in this map, use API's value_name as-is.
     * Authority: NSS Bye-Law §B, MBR-007
     */
    TYPE_DISPLAY_NAMES: {
        PROBATIONARY: "Darshaka",
        // REGULAR, ASSOCIATE, HONORARY — use DB value_name as-is
    },

    /**
     * Get display name for a membership type.
     * @param {string} code   - value_code (e.g. "PROBATIONARY")
     * @param {string} dbName - value_name from API (e.g. "Darshaka")
     * @returns {string} display label
     */
    typeDisplayName(code, dbName) {
        return this.TYPE_DISPLAY_NAMES[code] || dbName || code;
    },

    /* ── Badge class lookups ─────────────────────────────────
     * Maps value_code → CSS class from badges.css.
     * Keeps HTML templates clean: :class="NSS.statusBadgeClass(code)"
     */

    // Member Directory "Membership Status" filter: the lifecycle statuses a membership can
    // hold (owner 2026-11-18: Resigned is a post matter, not a membership status), in this
    // order. The values still come from master data (STATUS); this list only picks which to offer.
    // Suspended / Expelled / Deceased members cannot be marked at Sangha Puja (server: attendance.py).
    ATTENDANCE_BLOCKED_STATUSES: ["SUSPENDED", "EXPELLED", "DECEASED"],

    MEMBERSHIP_STATUS_FILTER: ["ACTIVE", "SUSPENDED", "LAPSED", "EXPELLED", "DECEASED"],

    STATUS_BADGE_MAP: {
        ACTIVE:              "badge-status-active",
        INACTIVE:            "badge-status-inactive",
        PROPOSED:            "badge-status-proposed",
        APPROVED:            "badge-status-approved",
        SUSPENDED:           "badge-status-suspended",
        LAPSED:              "badge-status-lapsed",
        TRANSFERRED:         "badge-status-transferred",
        RESIGNED:            "badge-status-resigned",
        EXPELLED:            "badge-status-expelled",
        DECEASED:            "badge-status-deceased",
        DISSOLVED:           "badge-status-dissolved",
        ARCHIVED:            "badge-status-archived",
        EXPIRED:             "badge-status-expired",
        CANCELLED:           "badge-status-cancelled",
        REPLACED:            "badge-status-replaced",
        RENEWAL_PENDING:     "badge-status-renewal-pending",
        ON_HOLD:             "badge-status-on-hold",
        DISCIPLINARY_REVIEW: "badge-status-disciplinary-review",
    },

    TYPE_BADGE_MAP: {
        PROBATIONARY: "badge-type-probationary",
        REGULAR:      "badge-type-regular",
        ASSOCIATE:    "badge-type-associate",
        HONORARY:     "badge-type-honorary",
    },

    AFF_BADGE_MAP: {
        ACTIVE:      "badge-aff-active",
        ARCHIVED:    "badge-aff-archived",
        REACTIVATED: "badge-aff-reactivated",
    },

    // Attendance status (Tier 6, 2026-10-27) — PRESENT/ABSENT/EXCUSED_ABSENCE.
    ATTENDANCE_STATUS_BADGE_MAP: {
        PRESENT:          "badge-att-present",
        ABSENT:           "badge-att-absent",
        EXCUSED_ABSENCE:  "badge-att-excused_absence",
    },

    // Attendance Review lifecycle (Tier 6, 2026-10-27).
    ATTENDANCE_REVIEW_STATUS_BADGE_MAP: {
        OPEN:                     "badge-attrev-open",
        DEFERRED:                 "badge-attrev-deferred",
        CLOSED:                   "badge-attrev-closed",
        ESCALATED_TO_PRESIDENT:   "badge-attrev-escalated_to_president",
        ESCALATED_TO_PARICHALAK:  "badge-attrev-escalated_to_parichalak",
    },

    GENDER_BADGE_MAP: {
        MALE:   "badge-gender-male",
        FEMALE: "badge-gender-female",
        OTHER:  "badge-gender-other",
    },

    // Per-member credential health (admin Credentials tab) — computed
    // server-side in GET /api/v1/admin/credentials/members.
    CREDENTIAL_STATE_BADGE_MAP: {
        OK:       "badge-cred-state-ok",
        EXPIRING: "badge-cred-state-expiring",
        LAPSED:   "badge-cred-state-lapsed",
        MISSING:  "badge-cred-state-missing",
    },

    // Individual Anumati/Parichaya Patra row status (timeline viewer).
    CREDENTIAL_STATUS_BADGE_MAP: {
        ACTIVE:    "badge-cred-status-active",
        EXPIRED:   "badge-cred-status-expired",
        LAPSED:    "badge-cred-status-lapsed",
        CANCELLED: "badge-cred-status-cancelled",
    },

    // user_account.account_status — a separate domain from the STATUS
    // master_data category, so it has its own badge prefix. Values are the
    // full set allowed by chk_user_account_status.
    ACCOUNT_BADGE_MAP: {
        ACTIVE:           "badge-account-active",
        LOCKED:           "badge-account-locked",
        INACTIVE:         "badge-account-inactive",
        PENDING_APPROVAL: "badge-account-pending-approval",
    },

    // acting_position_assignment.acting_status (chk_acting_position_assignment_status:
    // ASSIGNED/ACTIVE/ENDED/HISTORICAL/PENDING_APPROVAL/REJECTED). Added
    // 2026-10-24 — the admin Acting/Interim Cover table previously bound
    // acting_status === "ENDED" to badge-muted and everything else
    // (including PENDING_APPROVAL) to the DaisyUI success badge, wrongly
    // showing an admin-initiated PENDING_APPROVAL row as green/success. All
    // four non-default values get their own semantic badge below, reusing
    // existing badges.css classes (never inventing a new one): badge-
    // attention is the existing "needs action" amber badge, and badge-
    // claim-rejected is the existing red "rejected" badge. ASSIGNED/ACTIVE
    // (the "currently acting" states) are deliberately left unmapped — the
    // caller falls back to the plain DaisyUI success badge utility class
    // (literal badge- then success, deliberately not spelled out here with
    // quotes), which has no badges.css definition of its own (by design,
    // not an omission) and so must never appear as a quoted literal in
    // this file — see
    // tests/ui/test_ui_badges.py::test_js_map_classes_are_all_defined.
    ACTING_STATUS_BADGE_MAP: {
        PENDING_APPROVAL: "badge-attention",
        REJECTED: "badge-claim-rejected",
        ENDED: "badge-muted",
        HISTORICAL: "badge-muted",
    },

    /**
     * acting_position_assignment.acting_status -> badge CSS class, or null
     * for ASSIGNED/ACTIVE (the "currently acting" states) — the caller must
     * fall back to the plain DaisyUI success badge utility in that case
     * (kept out of this file as an unquoted literal; see the map comment
     * above for why).
     * @param {string} status
     * @returns {string|null} CSS class, or null meaning "use the success badge"
     */
    actingStatusBadgeClass(status) {
        return this.ACTING_STATUS_BADGE_MAP[status] || null;
    },

    // registration_claim.claim_status — full set per
    // chk_registration_claim_status.
    CLAIM_BADGE_MAP: {
        PENDING:  "badge-claim-pending",
        APPROVED: "badge-claim-approved",
        REJECTED: "badge-claim-rejected",
    },

    // membership_change_request.status — full set per
    // chk_mem_change_req_status (Sakha Transfer / Apply for Darshak).
    CHANGE_REQUEST_BADGE_MAP: {
        PENDING_SOURCE_RELEASE:      "badge-changereq-pending-release",
        PENDING_DESTINATION_ACCEPT:  "badge-changereq-pending-accept",
        COMPLETED:                   "badge-changereq-completed",
        REJECTED_BY_SOURCE:          "badge-changereq-rejected",
        REJECTED_BY_DESTINATION:     "badge-changereq-rejected",
    },

    // correspondence.status (CORRESPONDENCE_STATUS master_data value_code) —
    // the §6.2 precondition table's four states (api/routers/correspondence.py).
    CORRESPONDENCE_STATUS_BADGE_MAP: {
        REGISTERED:      "badge-corr-status-registered",
        PENDING_ACTION:  "badge-corr-status-pending_action",
        ACTIONED:        "badge-corr-status-actioned",
        CLOSED:          "badge-corr-status-closed",
    },

    // correspondence.direction — INWARD/OUTWARD only.
    CORRESPONDENCE_DIRECTION_BADGE_MAP: {
        INWARD:  "badge-corr-direction-inward",
        OUTWARD: "badge-corr-direction-outward",
    },

    // Human-readable label for the same status values — the raw codes
    // read awkwardly in a member-facing list (e.g. "PENDING_SOURCE_RELEASE").
    CHANGE_REQUEST_STATUS_LABELS: {
        PENDING_SOURCE_RELEASE:     "Awaiting your current Sakha",
        PENDING_DESTINATION_ACCEPT: "Awaiting destination Sakha",
        COMPLETED:                  "Completed",
        REJECTED_BY_SOURCE:         "Rejected by current Sakha",
        REJECTED_BY_DESTINATION:    "Rejected by destination Sakha",
    },

    /**
     * Lifecycle status → badge CSS class.
     * @param {string} code - status value_code
     * @returns {string} CSS class
     */
    statusBadgeClass(code) {
        return this.STATUS_BADGE_MAP[code] || "badge-muted";
    },

    /**
     * Membership type → badge CSS class.
     * @param {string} code - membership_type value_code
     * @returns {string} CSS class
     */
    typeBadgeClass(code) {
        return this.TYPE_BADGE_MAP[code] || "badge-muted";
    },

    /**
     * Affiliation status → badge CSS class.
     * @param {string} status - affiliation_status string
     * @returns {string} CSS class
     */
    affBadgeClass(status) {
        return this.AFF_BADGE_MAP[status] || "badge-muted";
    },

    /**
     * Attendance status → badge CSS class.
     * @param {string} code - PRESENT | ABSENT | EXCUSED_ABSENCE
     * @returns {string} CSS class
     */
    attStatusBadgeClass(code) {
        return this.ATTENDANCE_STATUS_BADGE_MAP[code] || "badge-muted";
    },

    /**
     * Attendance Review status → badge CSS class.
     * @param {string} code - OPEN | DEFERRED | CLOSED | ESCALATED_TO_PRESIDENT | ESCALATED_TO_PARICHALAK
     * @returns {string} CSS class
     */
    attReviewStatusBadgeClass(code) {
        return this.ATTENDANCE_REVIEW_STATUS_BADGE_MAP[code] || "badge-muted";
    },

    /**
     * Gender code → badge CSS class.
     * @param {string} code - gender value_code
     * @returns {string} CSS class
     */
    genderBadgeClass(code) {
        return this.GENDER_BADGE_MAP[code] || "badge-muted";
    },

    /**
     * Per-member credential health → badge CSS class.
     * @param {string} state - OK | EXPIRING | LAPSED | MISSING
     * @returns {string} CSS class
     */
    credentialStateBadgeClass(state) {
        return this.CREDENTIAL_STATE_BADGE_MAP[state] || "badge-muted";
    },

    /**
     * Individual Anumati/Parichaya Patra row status → badge CSS class.
     * @param {string} status - ACTIVE | EXPIRED | LAPSED | CANCELLED
     * @returns {string} CSS class
     */
    credentialStatusBadgeClass(status) {
        return this.CREDENTIAL_STATUS_BADGE_MAP[status] || "badge-muted";
    },

    /**
     * User account status → badge CSS class.
     * @param {string} status - user_account.account_status
     * @returns {string} CSS class
     */
    accountBadgeClass(status) {
        return this.ACCOUNT_BADGE_MAP[status] || "badge-muted";
    },

    /**
     * Registration claim status → badge CSS class.
     * @param {string} status - registration_claim.claim_status
     * @returns {string} CSS class
     */
    claimBadgeClass(status) {
        return this.CLAIM_BADGE_MAP[status] || "badge-muted";
    },

    /**
     * Membership change-request status → badge CSS class.
     * @param {string} status - membership_change_request.status
     * @returns {string} CSS class
     */
    changeRequestBadgeClass(status) {
        return this.CHANGE_REQUEST_BADGE_MAP[status] || "badge-muted";
    },

    /**
     * Membership change-request status → human-readable label.
     * @param {string} status - membership_change_request.status
     * @returns {string} label text
     */
    changeRequestStatusLabel(status) {
        return this.CHANGE_REQUEST_STATUS_LABELS[status] || status;
    },

    /**
     * Correspondence status (REGISTERED/PENDING_ACTION/ACTIONED/CLOSED)
     * → badge CSS class.
     * @param {string} status - correspondence.status_value_code
     * @returns {string} CSS class
     */
    correspondenceStatusBadgeClass(status) {
        return this.CORRESPONDENCE_STATUS_BADGE_MAP[status] || "badge-muted";
    },

    /**
     * Correspondence direction (INWARD/OUTWARD) → badge CSS class.
     * @param {string} direction - correspondence.direction
     * @returns {string} CSS class
     */
    correspondenceDirectionBadgeClass(direction) {
        return this.CORRESPONDENCE_DIRECTION_BADGE_MAP[direction] || "badge-muted";
    },

    // correspondence_approval_step.step_status — PENDING/APPROVED/REJECTED
    // (api/schemas/correspondence.py ApprovalStepResponse). Deliberately
    // reuses EXISTING badge classes rather than inventing a parallel
    // palette (frontend fix, 2026-10-23, owner item 5): PENDING maps to
    // the same outline-grey as badge-muted (a step that hasn't happened
    // yet is annotation, not yet a held state), APPROVED to the same
    // green as badge-status-active, REJECTED to the same red as
    // badge-claim-rejected.
    CORRESPONDENCE_STEP_BADGE_MAP: {
        PENDING:  "badge-muted",
        APPROVED: "badge-status-active",
        REJECTED: "badge-claim-rejected",
    },

    /**
     * Approval-chain step status (correspondence_approval_step.step_status)
     * → badge CSS class for the text pill next to an approver's name.
     * @param {string} status - PENDING | APPROVED | REJECTED
     * @returns {string} CSS class
     */
    correspondenceStepBadgeClass(status) {
        return this.CORRESPONDENCE_STEP_BADGE_MAP[status] || "badge-muted";
    },

    // ── Assets & Property (Module #22, Tier 6) ─────────────────────────
    // Lifecycle status of a property (REGISTERED/ACTIVE/UNDER_MAINTENANCE/
    // DISPOSED) or an asset (REGISTERED/IN_CUSTODY/UNDER_MAINTENANCE/RETIRED),
    // plus the custodianship row status (ACTIVE/ENDED). SOL-AP-003 values are
    // fixed (not master data), so labels live here, never as raw codes.
    ASSET_PROPERTY_STATUS_LABELS: {
        REGISTERED:        "Registered",
        ACTIVE:            "Active",
        IN_CUSTODY:        "In custody",
        UNDER_MAINTENANCE: "Under maintenance",
        DISPOSED:          "Disposed",
        RETIRED:           "Retired",
    },

    ASSET_PROPERTY_STATUS_BADGE_MAP: {
        REGISTERED:        "badge-ap-registered",
        ACTIVE:            "badge-ap-active",
        IN_CUSTODY:        "badge-ap-active",
        UNDER_MAINTENANCE: "badge-ap-maintenance",
        DISPOSED:          "badge-ap-terminal",
        RETIRED:           "badge-ap-terminal",
    },

    // custodianship.status — the ACTIVE row is the CURRENT custodian.
    ASSET_CUSTODIANSHIP_STATUS_LABELS: {
        ACTIVE: "Current",
        ENDED:  "Ended",
    },

    ASSET_CUSTODIANSHIP_BADGE_MAP: {
        ACTIVE: "badge-ap-active",
        ENDED:  "badge-ap-ended",
    },

    // The ONE client mirror of SOL-AP-003 §3.2 / §4.2 (the server —
    // api/routers/assets_property.py _PROPERTY/_ASSET.transitions plus the DB
    // guard trigger — stays the authority; this only decides which buttons to
    // offer). Keyed by the API path segment ({kind}). `terminal` is the
    // irreversible disposal/retirement that asks for a Governance decision
    // reference; `archivable` mirrors _ARCHIVABLE_STATUSES.
    ASSET_PROPERTY_LIFECYCLE: {
        properties: {
            terminal: "DISPOSED",
            transitions: {
                REGISTERED:        ["ACTIVE"],
                ACTIVE:            ["UNDER_MAINTENANCE", "DISPOSED"],
                UNDER_MAINTENANCE: ["ACTIVE", "DISPOSED"],
                DISPOSED:          [],
            },
        },
        assets: {
            terminal: "RETIRED",
            transitions: {
                REGISTERED:        ["IN_CUSTODY"],
                IN_CUSTODY:        ["UNDER_MAINTENANCE", "RETIRED"],
                UNDER_MAINTENANCE: ["IN_CUSTODY", "RETIRED"],
                RETIRED:           [],
            },
        },
    },
    ASSET_PROPERTY_ARCHIVABLE_STATUSES: ["REGISTERED", "DISPOSED", "RETIRED"],

    assetPropertyStatusLabel(status) {
        return this.ASSET_PROPERTY_STATUS_LABELS[status] || this.codeLabel(status);
    },

    assetPropertyStatusBadgeClass(status) {
        return this.ASSET_PROPERTY_STATUS_BADGE_MAP[status] || "badge-muted";
    },

    assetCustodianshipStatusLabel(status) {
        return this.ASSET_CUSTODIANSHIP_STATUS_LABELS[status] || this.codeLabel(status);
    },

    assetCustodianshipBadgeClass(status) {
        return this.ASSET_CUSTODIANSHIP_BADGE_MAP[status] || "badge-muted";
    },

    // ── Programmes & Events (Tier 8, SOL-MOD21-006) ───────────────────
    // Fixed values (the server's api/services/event_service.py is the authority and the DDL CHECKs back it),
    // so labels and badge classes live here, once, for the admin console and the member dashboard alike.
    // Badges reuse existing classes (badges.css) - nothing new to style.
    EVENT_STATUS_LABELS: {
        DRAFT: "Draft", PUBLISHED: "Published", ACTIVE: "Active", COMPLETED: "Completed", CANCELLED: "Cancelled",
    },
    EVENT_STATUS_BADGE_MAP: {
        DRAFT: "badge-muted", PUBLISHED: "badge-status-proposed", ACTIVE: "badge-status-active",
        COMPLETED: "badge-status-approved", CANCELLED: "badge-status-cancelled",
    },
    EVENT_REGISTRATION_LABELS: {
        REGISTERED: "Registered", PENDING_PAYMENT: "Waiting for payment", CONFIRMED: "Confirmed", CANCELLED: "Cancelled",
    },
    EVENT_REGISTRATION_BADGE_MAP: {
        REGISTERED: "badge-status-active", PENDING_PAYMENT: "badge-status-lapsed", CONFIRMED: "badge-status-approved",
        CANCELLED: "badge-status-cancelled",
    },
    // Governance meetings (SOL-GOV-006; parity-tested against api/services/meeting_service.py). A meeting is not an event.
    MEETING_STATUS_LABELS: { SCHEDULED: "Scheduled", HELD: "Held", CANCELLED: "Cancelled" },
    MEETING_STATUS_BADGE_MAP: { SCHEDULED: "badge-status-proposed", HELD: "badge-status-approved", CANCELLED: "badge-status-cancelled" },
    MEETING_KIND_LABELS: {
        BODY: "Meeting of a body", COMBINED: "Combined meeting (Kendra Governing Body and Advisory Board)",
        GENERAL_BODY: "General Body of the Kendra Sangha", MAHILA_GENERAL_BODY: "General Body of the Mahila Sangha",
    },
    MEETING_DECISION_LABELS: { OPEN: "Open", DONE: "Done" },
    MEETING_DECISION_BADGE_MAP: { OPEN: "badge-status-proposed", DONE: "badge-status-approved" },
    MEETING_HISTORY_LABELS: {
        SCHEDULED: "Scheduled", RESCHEDULED: "Rescheduled", CHANGED: "Details changed", CANCELLED: "Cancelled", HELD: "Recorded as held",
        MINUTES_RECORDED: "Minutes recorded", MINUTES_CORRECTED: "Minutes corrected",
    },
    MEETING_NOTICE_LABELS: { SCHEDULED: "Meeting called", RESCHEDULED: "Date changed", CANCELLED: "Cancelled" },
    // History actions and notices, in plain words.
    EVENT_HISTORY_LABELS: {
        CREATED: "Created", PUBLISHED: "Published", STARTED: "Started (its first day came)", RESCHEDULED: "Rescheduled",
        CANCELLED: "Cancelled", COMPLETED: "Completed", CORRECTED: "Corrected", COPIED: "Copied from another event",
    },
    EVENT_NOTICE_LABELS: {
        PUBLISHED: "New event", RESCHEDULED: "Dates changed", CANCELLED: "Cancelled",
        REGISTRATION_CONFIRMED: "Your registration is confirmed", REGISTRATION_CANCELLED: "Your registration was cancelled",
        ATTENDANCE_QUESTION: "Will you attend? (please answer)",
    },

    eventStatusLabel(status) { return this.EVENT_STATUS_LABELS[status] || this.codeLabel(status); },
    eventStatusBadgeClass(status) { return this.EVENT_STATUS_BADGE_MAP[status] || "badge-muted"; },
    eventRegistrationLabel(status) { return this.EVENT_REGISTRATION_LABELS[status] || this.codeLabel(status); },
    eventRegistrationBadgeClass(status) { return this.EVENT_REGISTRATION_BADGE_MAP[status] || "badge-muted"; },
    meetingStatusLabel(status) { return this.MEETING_STATUS_LABELS[status] || this.codeLabel(status); },
    meetingStatusBadgeClass(status) { return this.MEETING_STATUS_BADGE_MAP[status] || "badge-muted"; },
    meetingKindLabel(kind) { return this.MEETING_KIND_LABELS[kind] || this.codeLabel(kind); },
    meetingDecisionLabel(status) { return this.MEETING_DECISION_LABELS[status] || this.codeLabel(status); },
    meetingDecisionBadgeClass(status) { return this.MEETING_DECISION_BADGE_MAP[status] || "badge-muted"; },
    meetingHistoryLabel(action) { return this.MEETING_HISTORY_LABELS[action] || this.codeLabel(action); },
    meetingNoticeLabel(kind) { return this.MEETING_NOTICE_LABELS[kind] || this.codeLabel(kind); },
    eventHistoryLabel(action) { return this.EVENT_HISTORY_LABELS[action] || this.codeLabel(action); },
    // "Will you attend?" (SOL-MOD21-006 §20.2; parity-tested against event_service.ANSWERS)
    EVENT_ANSWER_LABELS: { YES: "Yes", MAYBE: "Maybe", NO: "No" },
    eventAnswerLabel(answer) { return this.EVENT_ANSWER_LABELS[answer] || this.codeLabel(answer); },

    // Patha Chakra (owner 2026-12-20, ORG-BR-110..120; patha-chakra.js). Badges reuse the existing badge-status-* classes (badges.css).
    PC_APPLICATION_STATUS: {
        AWAITING_ACCEPTANCE: { label: "Waiting for members to accept", badge: "badge-status-proposed" },
        SENT: { label: "With the Parichalak", badge: "badge-status-lapsed" },
        APPROVED: { label: "Approved", badge: "badge-status-active" },
        REJECTED: { label: "Rejected - change and send again", badge: "badge-status-cancelled" },
        WITHDRAWN: { label: "Withdrawn", badge: "badge-status-inactive" },
    },
    PC_MEMBER_STATUS: {
        INVITED: { label: "Invited", badge: "badge-status-proposed" },
        ACTIVE: { label: "Member", badge: "badge-status-active" },
        DECLINED: { label: "Declined", badge: "badge-status-inactive" },
        ENDED: { label: "Ended", badge: "badge-status-archived" },
    },
    PC_ANSWER_LABELS: { INVITED: "Not answered yet", ACCEPTED: "Accepted", DECLINED: "Declined", TAKEN_OFF: "Taken off" },
    PC_END_REASON_LABELS: { LEFT: "Left", REMOVED: "Removed", PARICHAYA_PATRA_NOT_VALID: "Parichaya Patra no longer valid" },
    PC_HISTORY_LABELS: {
        APPLICATION_MADE: "Application made", MEMBER_NAMED: "Named", MEMBER_TAKEN_OFF: "Taken off the list", MEMBER_ACCEPTED: "Accepted",
        MEMBER_DECLINED: "Declined", SENT: "Sent to the Parichalak", APPROVED: "Approved by the Parichalak",
        REJECTED: "Rejected by the Parichalak", CHANGED: "Changed", SENT_AGAIN: "Sent again", WITHDRAWN: "Withdrawn",
        MEMBER_INVITED: "Invited", MEMBER_JOINED: "Joined", INVITATION_DECLINED: "Declined the invitation", MEMBER_LEFT: "Left",
        MEMBER_REMOVED: "Removed", DROPPED_PARICHAYA_PATRA_NOT_VALID: "Dropped out: Parichaya Patra no longer valid",
        BECAME_INACTIVE: "Became inactive", REACTIVATION_ASKED: "Reactivation asked", REACTIVATED: "Reactivated by the Parichalak",
        REACTIVATION_REJECTED: "Reactivation rejected",
    },
    pcLabel(map, code) { const v = (this[map] || {})[code]; return (v && v.label) || v || this.codeLabel(code); },
    pcBadge(map, code) { const v = (this[map] || {})[code]; return (v && v.badge) || "badge-status-inactive"; },
    eventNoticeLabel(kind) { return this.EVENT_NOTICE_LABELS[kind] || this.codeLabel(kind); },
    // "10 Jan 2027" or "10 Jan 2027 – 12 Jan 2027" (a calendar date never goes through a time format).
    eventDateRange(start, end) {
        if (!start) return "";
        return !end || end === start ? this.formatDate(start) : `${this.formatDate(start)} – ${this.formatDate(end)}`;
    },
    // "Sat 19 Dec" from a calendar date's own parts (UTC arithmetic, so no time zone moves the day) - the member and admin event pages.
    weekdayDate(d) {
        if (!d) return "";
        const [y, m, day] = String(d).slice(0, 10).split("-").map(Number);
        const wd = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"][new Date(Date.UTC(y, m - 1, day)).getUTCDay()];
        const mon = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][m - 1] || "";
        return `${wd} ${day} ${mon}`;
    },
    // How many days an event runs, inclusive: "1 day", "10 days".
    eventDayCount(start, end) {
        if (!start) return "";
        const p = (s) => { const [y, m, d] = String(s).slice(0, 10).split("-").map(Number); return Date.UTC(y, m - 1, d); };
        const n = Math.round((p(end || start) - p(start)) / 86400000) + 1;
        return n === 1 ? "1 day" : `${n} days`;
    },

    // ── Finance (Tier 12) ──────────────────────────────────────────────
    // Lifecycle statuses of a financial year / scope / fund / transaction /
    // receipt / payment / transfer (SOL-FIN-005). Fixed values (not master
    // data), so labels and badge classes live here; one map serves all seven
    // entities because the same word means the same thing on each of them.
    // What each financial year status means, in a line (shown with the year on every Finance section; the rules are finance.py's lifecycle).
    FINANCE_YEAR_STATUS_MEANING: {
        PLANNED: "Created but not started: nothing can be recorded yet. It is opened when the year begins.",
        OPEN: "The working year: transactions and transfers can be recorded, approved and posted.",
        CLOSING: "Year-end: no new entries. Finish what is unfinished (drafts, pending approvals, transfers), then close it.",
        CLOSED: "Finished and final: available for reports and audit, nothing can be added.",
    },

    FINANCE_STATUS_LABELS: {
        PLANNED: "Planned", OPEN: "Open", CLOSING: "Closing", CLOSED: "Closed",
        DRAFT: "Draft", ACTIVE: "Active", INACTIVE: "Inactive",
        PENDING_APPROVAL: "Pending approval", APPROVED: "Approved", POSTED: "Posted", SETTLED: "Settled",
        REJECTED: "Rejected", CANCELLED: "Cancelled",
        ISSUED: "Issued", INITIATED: "Initiated", COMPLETED: "Completed", EXECUTED: "Executed",
        REFERRED: "Referred to Advisory Board", VIEWS_RECEIVED: "Advisory views on file", PASSED: "Passed",
        PARTLY_REIMBURSED: "Part reimbursed", REIMBURSED: "Reimbursed",
        PROPOSED: "Waiting for approval", WITHDRAWN: "Withdrawn",
        APPOINTED: "Auditor appointed", REPORT_RECEIVED: "Report received", PLACED_BEFORE_GB: "Before the Governing Body",
        PLACED_BEFORE_GENERAL_BODY: "Placed before the General Body",
        CREATED: "Created", PENDING: "Awaiting payment", PAID: "Paid", FAILED: "Failed", EXPIRED: "Expired",
    },

    FINANCE_STATUS_BADGE_MAP: {
        PLANNED: "badge-fin-neutral", DRAFT: "badge-fin-neutral",
        OPEN: "badge-fin-live", ACTIVE: "badge-fin-live", ISSUED: "badge-fin-live",
        PENDING_APPROVAL: "badge-fin-pending", CLOSING: "badge-fin-pending", INITIATED: "badge-fin-pending",
        APPROVED: "badge-fin-approved", EXECUTED: "badge-fin-approved",
        POSTED: "badge-fin-done", SETTLED: "badge-fin-done", COMPLETED: "badge-fin-done",
        CLOSED: "badge-fin-closed", INACTIVE: "badge-fin-closed",
        REJECTED: "badge-fin-bad", CANCELLED: "badge-fin-bad",
        REFERRED: "badge-fin-pending", VIEWS_RECEIVED: "badge-fin-approved", PASSED: "badge-fin-done",
        PARTLY_REIMBURSED: "badge-fin-pending", REIMBURSED: "badge-fin-done",
        PROPOSED: "badge-fin-pending", WITHDRAWN: "badge-fin-closed",
        APPOINTED: "badge-fin-neutral", REPORT_RECEIVED: "badge-fin-pending", PLACED_BEFORE_GB: "badge-fin-pending", PLACED_BEFORE_GENERAL_BODY: "badge-fin-done",
        CREATED: "badge-fin-neutral", PENDING: "badge-fin-pending", PAID: "badge-fin-done", FAILED: "badge-fin-bad", EXPIRED: "badge-fin-closed",
    },

    financeStatusLabel(status) {
        return this.FINANCE_STATUS_LABELS[status] || this.codeLabel(status);
    },

    financeStatusBadgeClass(status) {
        return this.FINANCE_STATUS_BADGE_MAP[status] || "badge-muted";
    },

    /**
     * Download a file the API serves behind a login (a PDF receipt): fetch it with the session's token, then hand the bytes to the
     * browser as a saved file. A plain link cannot work because the token travels in a header. Throws the server's own message
     * (NSS.extractError) when it refuses. The file name is the one the server names in Content-Disposition.
     */
    async downloadFile(url, fallbackName) {
        const res = await NSSAuth.apiFetch(url);
        if (!res.ok) throw new Error(await this.extractError(res));
        const blob = await res.blob();
        const named = /filename="?([^";]+)"?/i.exec(res.headers.get("Content-Disposition") || "");
        const href = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = href;
        a.download = (named && named[1]) || fallbackName || "download";
        document.body.appendChild(a);
        a.click();
        a.remove();
        setTimeout(() => URL.revokeObjectURL(href), 10000);
    },

    // Member contribution cards (Pranami tab): paid / part paid / due / any amount. Reuses the badge-fin-* colours
    // (green / amber / red / grey) and the matching card border class in badges.css (contrib-card-*).
    CONTRIBUTION_STATE: {
        PAID: { label: "Paid", badge: "badge-fin-live", card: "contrib-card-paid" },
        PART: { label: "Part paid", badge: "badge-fin-pending", card: "contrib-card-part" },
        DUE: { label: "Due", badge: "badge-fin-bad", card: "contrib-card-due" },
        OPEN: { label: "Any amount", badge: "badge-fin-neutral", card: "contrib-card-open" },
    },
    contributionState(state) {
        return this.CONTRIBUTION_STATE[state] || this.CONTRIBUTION_STATE.OPEN;
    },

    /**
     * Indian-rupee display of a decimal string / number ("1234567.5" -> "₹12,34,567.50").
     * Money travels as decimal STRINGS from the API; this is display only.
     * @returns {string}
     */
    formatMoney(value) {
        const n = Number(value);
        if (value === null || value === undefined || value === "" || Number.isNaN(n)) return "—";
        return new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", minimumFractionDigits: 2, maximumFractionDigits: 2 }).format(n);
    },

    /**
     * Button caption for moving a property/asset from `from` to `to`.
     * @returns {string}
     */
    assetPropertyTransitionLabel(from, to) {
        if (from === "UNDER_MAINTENANCE" && (to === "ACTIVE" || to === "IN_CUSTODY")) return "Return to service";
        const labels = {
            ACTIVE: "Activate", IN_CUSTODY: "Take into custody", UNDER_MAINTENANCE: "Mark under maintenance",
            DISPOSED: "Record disposal", RETIRED: "Record retirement",
        };
        return labels[to] || this.assetPropertyStatusLabel(to);
    },

    /**
     * Last-resort display for a code the UI has no friendly name for
     * ("TITLE_DEED" -> "Title Deed"). Used only where the API returns a bare
     * code with no *_name companion (e.g. a document's document_type_code).
     */
    codeLabel(code) {
        if (!code) return "";
        return String(code).toLowerCase().split("_")
            .map((w) => w.charAt(0).toUpperCase() + w.slice(1)).join(" ");
    },

    // Same step_status domain, but for the circular stepper-node icon
    // (frontend/assets/css/nss-layout.css .corr-stepper-icon — geometry
    // only). 2026-10-23: now points at the real badge classes for this
    // family (pending/approved/rejected/done, defined in badges.css — that
    // file's own single-source-of-truth header) instead of raw hex
    // duplicated locally in nss-layout.css — the two were
    // guaranteed to drift apart the first time either one changed.
    CORRESPONDENCE_STEP_ICON_MAP: {
        PENDING:  "badge-corr-step-pending",
        APPROVED: "badge-corr-step-approved",
        REJECTED: "badge-corr-step-rejected",
    },

    /**
     * Approval-chain step status → stepper-node icon CSS class.
     * @param {string} status - PENDING | APPROVED | REJECTED
     * @returns {string} CSS class
     */
    correspondenceStepIconClass(status) {
        return this.CORRESPONDENCE_STEP_ICON_MAP[status] || "badge-corr-step-pending";
    },

    // Sakha re-parent approval workflow (organization_reparent_request /
    // organization_reparent_step; owner rule 2026-10-30). Request status is
    // PENDING/APPROVED/REJECTED/CANCELLED; step status PENDING/APPROVED/
    // REJECTED reuses correspondenceStepBadgeClass. Shared by admin.js
    // (Assign Sakha) and dashboard.js (President approvals) so the chain
    // reads identically in both.
    REPARENT_ROLE_LABELS: {
        SAKHA_PRESIDENT: "Sakha President",
        SOURCE_PARENT_PRESIDENT: "Leaving Anchalika/Zilla President",
        DEST_PARENT_PRESIDENT: "Destination Anchalika/Zilla President",
        KENDRA_PRESIDENT: "Kendra President",
    },

    /** Request status → badge class (CANCELLED has no step equivalent). */
    reparentStatusBadgeClass(status) {
        return status === "CANCELLED" ? "badge-muted" : this.correspondenceStepBadgeClass(status);
    },

    /** "Step 2 - Destination Anchalika/Zilla President: <name> (fallback note)". */
    reparentStepLabel(step) {
        const role = this.REPARENT_ROLE_LABELS[step.step_role] || step.step_role;
        const who = step.assigned_person_name ? ": " + step.assigned_person_name : "";
        const note = step.fallback_reason ? " (routed to Kendra President - " + step.fallback_reason + ")" : "";
        return "Step " + step.step_order + " - " + role + who + note;
    },

    // Governance position (position_master.position_code) → badge CSS
    // class (frontend/assets/css/badges.css badge-position-*). Owner
    // decision 2026-10-23, item 5: "distinct but grouped" — Leadership
    // (President/VP/Parichalak, blue family), Secretary (Secretary/
    // Assistant/Joint, violet family), Finance (Treasurer/Cashier, amber
    // family), Mukhya Pujaka (ceremonial singleton, teal), Member (ordinary
    // seat, neutral gray). Used wherever a named office-bearer is shown
    // (the correspondence approval stepper; extend to the governance tabs'
    // own member/position lists if/when those get the same treatment).
    //
    // Separate owner decision, same date (2026-10-23): CASHIER is no
    // longer a governing-body composition position at any tier (TREASURER
    // replaced it everywhere — see api/routers/governance.py
    // _COMPOSITION_RULES and database/seed/08_governance/
    // 02_position_master.sql). CASHIER's badge class is kept here
    // unchanged — the position still exists for a future, person-to-event
    // assignment (conceptual only; Programmes & Events is unbuilt) — but a
    // reader should not expect CASHIER to appear in body-composition
    // contexts (governance tabs, correspondence approval stepper, etc.)
    // going forward.
    POSITION_BADGE_MAP: {
        PRESIDENT:            "badge-position-president",
        VICE_PRESIDENT:       "badge-position-vice_president",
        PARICHALAK:           "badge-position-parichalak",
        SECRETARY:            "badge-position-secretary",
        ASSISTANT_SECRETARY:  "badge-position-assistant_secretary",
        JOINT_SECRETARY:      "badge-position-joint_secretary",
        TREASURER:            "badge-position-treasurer",
        CASHIER:              "badge-position-cashier",
        MUKHYA_PUJAKA:        "badge-position-mukhya_pujaka",
        MEMBER:               "badge-position-member",
    },

    /**
     * Governance position code → badge CSS class.
     * @param {string} positionCode - position_master.position_code
     * @returns {string} CSS class
     */
    positionBadgeClass(positionCode) {
        return this.POSITION_BADGE_MAP[positionCode] || "badge-muted";
    },

    /* ── Governance body composition display (shared across the member
     * dashboard's Governance tab and the org-dashboard's Governance
     * section — dashboard.js and org-dashboard.js are separate Alpine
     * components with no shared-include mechanism between module JS files
     * in this static frontend, so this SORT/CAP/FILTER logic lives here in
     * nss-config.js, which every page already loads, rather than being
     * duplicated. Only the per-component modal open/close state stays
     * local to each file. Owner fix, 2026-10-23: within the capped
     * display, President and Secretary must never be the ones cut off,
     * regardless of API order. ──────────────────────────────── */

    GOV_MEMBER_CAP: 9,

    // Explicit requirement: President and Secretary are guaranteed a seat
    // within the cap. Keyed on position_master.position_code (stable),
    // never the display name (which can vary/translate).
    GOV_PRIORITY_POSITION_CODES: ["PRESIDENT", "SECRETARY"],

    /**
     * Sort a governance body's members so President/Secretary sort to the
     * front — never the ones trimmed off by a display cap. Returns a NEW
     * array (stable sort: everyone else keeps their original relative
     * order from the API).
     * @param {Array} members
     * @returns {Array}
     */
    sortGovMembersForDisplay(members) {
        const list = Array.isArray(members) ? members : [];
        const rank = (m) => {
            const i = this.GOV_PRIORITY_POSITION_CODES.indexOf(m && m.position_code);
            return i === -1 ? this.GOV_PRIORITY_POSITION_CODES.length : i;
        };
        return [...list].sort((a, b) => rank(a) - rank(b));
    },

    /**
     * At most `cap` members for an inline banner/card — President/Secretary
     * guaranteed a seat via sortGovMembersForDisplay.
     * @param {object} body - { members: [...] }
     * @param {number} [cap] - defaults to GOV_MEMBER_CAP
     * @returns {Array}
     */
    govBodyDisplayMembers(body, cap) {
        const n = cap || this.GOV_MEMBER_CAP;
        return this.sortGovMembersForDisplay((body && body.members) || []).slice(0, n);
    },

    /**
     * True when the body has more members than the inline cap — drives a
     * "Show all" control.
     * @param {object} body - { members: [...] }
     * @param {number} [cap] - defaults to GOV_MEMBER_CAP
     * @returns {boolean}
     */
    govBodyHasMore(body, cap) {
        const n = cap || this.GOV_MEMBER_CAP;
        return ((body && body.members) || []).length > n;
    },

    // ── Governance body card theme — per body-type colour (2026-10-24) ─────
    // Owner request: "lets give different different colors to all body
    // types. assignment page also.. match the governance body boxes
    // including show more." Reverses the earlier (2026-10-23) uniform-
    // violet decision for body-TYPE variety, while keeping the "one
    // consistent colour per type, everywhere that type appears" principle —
    // this is still a single shared definition, just keyed by
    // body_type_code instead of a bare constant. KENDRA_GOVERNING_BODY
    // keeps the original violet (it is the flagship body); every other
    // type below reuses a hue family already present in badges.css, never
    // an invented colour:
    //   KENDRA_GOVERNING_BODY        -> violet (unchanged)
    //   ADVISORY_BOARD                -> blue   (badge-corr-status-registered family)
    //   MAHILA_PARICHALANA_MANDALI    -> pink   (badge-gender-female family)
    //   SAKHA_GOVERNING_BODY          -> yellow (badge-position-treasurer/cashier family)
    //   SEVAK_SANGHA_EXECUTIVE        -> teal   (badge-status-approved family)
    //   ANCHALIKA_GOVERNING_BODY      -> green  (badge-status-active family, shared
    //   ZILLA_GOVERNING_BODY          -> green   with the other two Sangha-tier
    //   PATHA_CHAKRA_GOVERNING_BODY   -> green   bodies by owner's own choice)
    // Mahila was "rose" until 2026-10-24; the owner asked for "mahila
    // sangha may be pinkish color?" and rose-50 reads red-leaning, so it
    // moved to Tailwind's unambiguously pink `pink` family (the same hue
    // family badge-gender-female already uses). Nothing else mapped to
    // rose, so the rose branches and .btn-action.rose were removed rather
    // than left as a dead colour.
    // Sakha was "amber" until 2026-10-24 too; the owner then asked "for
    // local sakha may be slightly less shade of yellow" — amber reads
    // orange-leaning, so it moved to Tailwind's true `yellow` family.
    // Nothing else mapped to amber for body theming, so the amber branches
    // and .btn-action.amber / .gov-body-table-amber were removed the same
    // way (amber itself is still used elsewhere in the app — badges.css,
    // the dashboard stat tiles — just not by this body-type mapping).
    // Any unmapped/unknown body_type_code (and the KENDRA entry itself)
    // falls through to the "violet" default in the four functions below.
    GOV_BODY_COLOR_BY_TYPE: {
        ADVISORY_BOARD: "blue",
        MAHILA_PARICHALANA_MANDALI: "pink",
        SAKHA_GOVERNING_BODY: "yellow",
        SEVAK_SANGHA_EXECUTIVE: "teal",
        ANCHALIKA_GOVERNING_BODY: "green",
        ZILLA_GOVERNING_BODY: "green",
        PATHA_CHAKRA_GOVERNING_BODY: "green",
    },

    /**
     * Card background/border class for a governance body, keyed by
     * body_type_code. Replaces the old flat GOV_BODY_CARD_CLASS string.
     * Every case is a full, literal Tailwind class string (never built via
     * interpolation) so tailwind.config.js's content scan of this file
     * (frontend/assets/js/**\/*.js is a scanned path) actually sees it —
     * run `npm run css:build` after adding/changing a case here.
     * @param {string} bodyTypeCode
     * @returns {string}
     */
    govBodyCardClass(bodyTypeCode) {
        switch (this.GOV_BODY_COLOR_BY_TYPE[bodyTypeCode]) {
            case "blue": return "card bg-blue-50 border border-blue-200";
            case "pink": return "card bg-pink-50 border border-pink-200";
            case "yellow": return "card bg-yellow-50 border border-yellow-200";
            case "teal": return "card bg-teal-50 border border-teal-200";
            case "green": return "card bg-green-50 border border-green-200";
            default: return "card bg-violet-50 border border-violet-200";
        }
    },

    /** Card title text-colour class for a governance body. See govBodyCardClass(). */
    govBodyTitleClass(bodyTypeCode) {
        switch (this.GOV_BODY_COLOR_BY_TYPE[bodyTypeCode]) {
            case "blue": return "font-semibold text-blue-800";
            case "pink": return "font-semibold text-pink-800";
            case "yellow": return "font-semibold text-yellow-800";
            case "teal": return "font-semibold text-teal-800";
            case "green": return "font-semibold text-green-800";
            default: return "font-semibold text-violet-800";
        }
    },

    /**
     * Wrapper class for the TABLE panel inside a governance-body card
     * (owner ask, 2026-10-24: "evry body table has its own color naow, may
     * the table inside should match the theme" — the panel was hardcoded
     * bg-violet-100 everywhere regardless of the card's colour).
     *
     * Two things travel in the returned string:
     *   - the Tailwind panel utilities (bg-<colour>-100 etc.), which MUST
     *     appear as full literal strings per case, exactly like
     *     govBodyCardClass() — tailwind.config.js content-scans this file
     *     and an interpolated class silently fails to compile;
     *   - `gov-body-table` plus a `gov-body-table-<colour>` modifier, which
     *     are hand-written CSS in nss-layout.css (the thead heading colour)
     *     and so could safely be interpolated — kept literal anyway so the
     *     whole class string for a colour is readable in one place.
     *
     * Only use this where ONE body's type is actually in scope. Tables that
     * span several bodies (the delegation history list, "Awaiting My
     * Approval", the combined delegation confirmation table) keep plain
     * `gov-body-table`, i.e. the violet default.
     * @param {string} bodyTypeCode
     * @returns {string}
     */
    govBodyTableClass(bodyTypeCode) {
        switch (this.GOV_BODY_COLOR_BY_TYPE[bodyTypeCode]) {
            case "blue": return "overflow-x-auto bg-blue-100 rounded-xl shadow-sm gov-body-table gov-body-table-blue";
            case "pink": return "overflow-x-auto bg-pink-100 rounded-xl shadow-sm gov-body-table gov-body-table-pink";
            case "yellow": return "overflow-x-auto bg-yellow-100 rounded-xl shadow-sm gov-body-table gov-body-table-yellow";
            case "teal": return "overflow-x-auto bg-teal-100 rounded-xl shadow-sm gov-body-table gov-body-table-teal";
            case "green": return "overflow-x-auto bg-green-100 rounded-xl shadow-sm gov-body-table gov-body-table-green";
            default: return "overflow-x-auto bg-violet-100 rounded-xl shadow-sm gov-body-table";
        }
    },

    /**
     * Action-button class for a governance body. ".btn-action.<colour>" is
     * hand-written CSS in nss-layout.css (not a Tailwind utility), so this
     * one may build the class via interpolation safely — no content-scan
     * dependency, unlike the two functions above.
     */
    govBodyButtonClass(bodyTypeCode) {
        const color = this.GOV_BODY_COLOR_BY_TYPE[bodyTypeCode];
        return color ? `btn-action ${color}` : "btn-action violet";
    },

    /**
     * 'Jun 2024' from an ISO date string, or '—' when absent/unparseable.
     * Shared by EVERY governance surface (the member dashboard's Governance
     * tab, the org-dashboard's embedded Governance section in both
     * dashboard.html and admin.html) — the unified governance-body card
     * markup calls NSS.govMonthYear() so the one block works unchanged in
     * both Alpine components. dashboard.js keeps its own identical local
     * method because other dashboard.html markup still calls it unqualified.
     * @param {string} isoDate
     * @returns {string}
     */
    govMonthYear(isoDate) {
        if (!isoDate) return "—";
        const d = new Date(isoDate);
        if (isNaN(d)) return "—";
        return d.toLocaleDateString("en-GB", { month: "short", year: "numeric" });
    },

    /**
     * Merges a raw office-bearer list into ONE selectable row per DISTINCT
     * person, for the "Send Application" addressing picker (owner request,
     * 2026-10-25). Replaces officeBearerDropdownOptions() — a native
     * <option> cannot render a <span> badge at all (not a bug, an HTML
     * limitation), and treating the absent holder and their acting
     * delegate as two separate rows was also wrong whenever the delegate
     * happens to ALSO hold a substantive seat of their own (e.g. the Vice
     * President standing in for the absent President): that person was
     * appearing twice. Here every position a person currently holds —
     * substantive or acting, on however many different ob entries — folds
     * into ONE row carrying a list of {code, name, status} badges, so
     * "Vice President, Acting President" renders as two badges beside one
     * name, not two rows.
     *
     * status is one of:
     *   'substantive' — a real seat they hold outright.
     *   'acting'      — they are the live delegate covering someone else's
     *                   seat (acting_person_pk from _assemble_bodies_with_
     *                   members, api/routers/governance.py).
     *   'absent'      — this IS the seat's substantive holder, but it
     *                   currently has a live delegate covering it, so this
     *                   specific position cannot be picked.
     * A row is only disabled when EVERY position on it is 'absent' — the
     * Vice-President-acting-as-President case has one 'substantive' badge
     * and one 'acting' badge, so it stays selectable.
     * @param {Array} list - office-bearer rows: {person_pk, position_code,
     *   position_name, person_name, acting_person_pk, acting_person_name}
     * @returns {Array<{person_pk, person_name, disabled, positions:
     *   Array<{code, name, status}>}>}
     */
    officeBearerPickerRows(list) {
        const byPerson = new Map();
        const ensure = (pk, name) => {
            if (!byPerson.has(pk)) byPerson.set(pk, { person_pk: pk, person_name: name, positions: [] });
            return byPerson.get(pk);
        };
        (list || []).forEach((ob) => {
            if (ob.acting_person_pk && ob.acting_person_name) {
                ensure(ob.person_pk, ob.person_name).positions.push(
                    { code: ob.position_code, name: ob.position_name, status: "absent" },
                );
                ensure(ob.acting_person_pk, ob.acting_person_name).positions.push(
                    { code: ob.position_code, name: ob.position_name, status: "acting" },
                );
            } else {
                ensure(ob.person_pk, ob.person_name).positions.push(
                    { code: ob.position_code, name: ob.position_name, status: "substantive" },
                );
            }
        });
        return Array.from(byPerson.values()).map((row) => ({
            ...row,
            disabled: row.positions.every((p) => p.status === "absent"),
        }));
    },

    /**
     * Badge class for one officeBearerPickerRows() position entry — the
     * position's own colour (NSS.positionBadgeClass) for substantive/
     * acting, or the neutral badge-muted for an absent seat (it is not an
     * identity to colour-code, it is a "not currently available" notice).
     * @param {{code:string, status:string}} position
     * @returns {string}
     */
    officeBearerPositionBadgeClass(position) {
        return position.status === "absent" ? "badge-muted" : this.positionBadgeClass(position.code);
    },

    /**
     * Label text for one officeBearerPickerRows() position entry —
     * "Acting <Position>" / "<Position> (Absent)" / "<Position>".
     * @param {{name:string, status:string}} position
     * @returns {string}
     */
    officeBearerPositionLabel(position) {
        if (position.status === "acting") return `Acting ${position.name}`;
        if (position.status === "absent") return `${position.name} (Absent)`;
        return position.name;
    },

    /**
     * Free-text filter for a "Show all" governance body modal (client-side,
     * over the already-loaded composition) — matches against every column
     * the modal's table actually shows (owner request, 2026-10-23: the
     * search should cover "all related information from the body", not
     * just Sakha name): position, person name, Sangha Sevi ID, Sakha name,
     * and Anchalika/Zilla name.
     * @param {Array} members
     * @param {string} query
     * @returns {Array}
     */
    filterGovMembers(members, query) {
        const list = Array.isArray(members) ? members : [];
        const q = (query || "").trim().toLowerCase();
        if (!q) return list;
        return list.filter((m) => [
            m.position_name, m.person_name, m.sangha_sevi_id,
            m.sakha_name, m.anchalika_zilla_name,
        ].some((v) => (v || "").toLowerCase().includes(q)));
    },
    // Back-compat alias — same function, old Sakha-only name. Both callers
    // (dashboard.js, org-dashboard.js) have been updated to the new name;
    // kept only in case anything else still references it.
    filterGovMembersBySakha(members, query) {
        return this.filterGovMembers(members, query);
    },

    /* ── Document visibility rules ──────────────────────────────
     * Authority: NSS Bye-Law §B, MBR-019A/B
     *
     * Parichaya Patra:  All membership types (REGULAR, ASSOCIATE, HONORARY, PROBATIONARY)
     * Anumati Patra:    Darshaka (PROBATIONARY) and Regular only — NOT Associate (MBR-019A/B)
     *
     * Use these helpers in x-show / x-if to keep visibility
     * rules consistent across all pages.
     */

    /**
     * Whether Parichaya Patra section should be shown.
     * @param {string} typeCode - membership_type_code
     * @returns {boolean}
     */
    showParichayaPatra(typeCode) {
        return true; // All membership types receive Parichaya Patra
    },

    /**
     * Whether Anumati Patra section should be shown.
     * Darshaka (PROBATIONARY) receives Anumati Patra.
     * Associate does NOT (MBR-019A/B).
     * @param {string} typeCode - membership_type_code
     * @returns {boolean}
     */
    showAnumatiPatra(typeCode) {
        return typeCode !== "ASSOCIATE";
    },

    /* ── Table sorting ─────────────────────────────────────────────────
     * Shared click-to-sort primitive for every data table in the portal.
     *
     * Two modes, and the distinction matters for correctness:
     *
     *   CLIENT-SIDE (sortRows) — only valid when the table holds the
     *     COMPLETE result set. Sorting a single page of a server-paginated
     *     list reorders just the visible rows, which tells the user
     *     "A–Z" while showing them A–Z *within page 3*. That is wrong,
     *     not merely limited, so paginated tables must sort server-side
     *     by sending sort_by/sort_dir and re-fetching from page 1.
     *
     *   SERVER-SIDE — the same toggleSort/sortIcon state helpers apply;
     *     only the follow-up action differs (re-fetch vs re-slice).
     *
     * Ordering rules, applied uniformly so every table behaves alike:
     *   - Blank/null always sorts LAST, in both directions. A missing
     *     value is not "smallest"; burying it is what users expect.
     *   - Natural numeric ordering, so SS2 precedes SS10 and AMSAS9
     *     precedes AMSAS100. Plain string compare gets this backwards
     *     and it is the dominant ID shape in this system.
     *   - Real dates compare chronologically, not as display text.
     */

    SORT_DIR_ASC: "asc",
    SORT_DIR_DESC: "desc",

    /**
     * True for values that must always sink to the bottom of the list.
     * Note 0 and false are NOT blank — only null/undefined/empty string.
     * @param {*} v
     * @returns {boolean}
     */
    isBlankValue(v) {
        return v === null || v === undefined || (typeof v === "string" && v.trim() === "");
    },

    /**
     * Compare two cell values. Returns <0, 0 or >0 (ascending sense).
     * Blanks are handled by the caller so they can ignore direction.
     * @param {*} a
     * @param {*} b
     * @returns {number}
     */
    compareValues(a, b) {
        // Booleans: false before true.
        if (typeof a === "boolean" || typeof b === "boolean") {
            return (a ? 1 : 0) - (b ? 1 : 0);
        }

        // Real numbers compare numerically.
        if (typeof a === "number" && typeof b === "number") {
            return a - b;
        }

        const sa = String(a);
        const sb = String(b);

        // ISO date / datetime strings compare chronologically. Restricted
        // to the ISO shape on purpose — Date.parse() is far too willing,
        // and "SS1" or a bare number must not be read as a date.
        const iso = /^\d{4}-\d{2}-\d{2}([T ]|$)/;
        if (iso.test(sa) && iso.test(sb)) {
            const ta = Date.parse(sa);
            const tb = Date.parse(sb);
            if (!Number.isNaN(ta) && !Number.isNaN(tb)) return ta - tb;
        }

        // Everything else: natural compare, so embedded numbers order
        // numerically (SS2 < SS10) and case does not fragment the list.
        return sa.localeCompare(sb, undefined, {
            numeric: true,
            sensitivity: "base",
        });
    },

    /**
     * Sort a COMPLETE list of rows. Returns a new array — never mutates
     * the source, so Alpine re-renders predictably and the unsorted
     * order stays recoverable.
     *
     * @param {Array} rows
     * @param {string} key - property name, or any key your accessor knows
     * @param {string} dir - "asc" | "desc"
     * @param {function} [accessor] - (row, key) => value, for computed
     *        columns such as a joined full name
     * @returns {Array} new sorted array
     */
    sortRows(rows, key, dir, accessor) {
        if (!Array.isArray(rows) || !key) return Array.isArray(rows) ? rows : [];
        const get = accessor || ((row, k) => (row ? row[k] : undefined));
        const factor = dir === this.SORT_DIR_DESC ? -1 : 1;

        return [...rows].sort((ra, rb) => {
            const a = get(ra, key);
            const b = get(rb, key);

            // Blanks last regardless of direction — hence before `factor`.
            const ba = this.isBlankValue(a);
            const bb = this.isBlankValue(b);
            if (ba && bb) return 0;
            if (ba) return 1;
            if (bb) return -1;

            return factor * this.compareValues(a, b);
        });
    },

    /**
     * Next sort state for a header click. First click on a new column
     * sorts ascending; clicking the active column flips direction.
     *
     * @param {string} currentKey - currently sorted key ("" if none)
     * @param {string} currentDir - "asc" | "desc"
     * @param {string} clickedKey
     * @returns {{key: string, dir: string}}
     */
    toggleSort(currentKey, currentDir, clickedKey) {
        if (currentKey !== clickedKey) {
            return { key: clickedKey, dir: this.SORT_DIR_ASC };
        }
        return {
            key: clickedKey,
            dir: currentDir === this.SORT_DIR_ASC
                ? this.SORT_DIR_DESC
                : this.SORT_DIR_ASC,
        };
    },

    /**
     * Arrow glyph for a header. Inactive columns get a faint neutral
     * marker so it is discoverable that the header is clickable at all.
     * @param {string} currentKey
     * @param {string} currentDir
     * @param {string} columnKey
     * @returns {string}
     */
    sortIcon(currentKey, currentDir, columnKey) {
        if (currentKey !== columnKey) return "↕";
        return currentDir === this.SORT_DIR_DESC ? "↓" : "↑";
    },

    /**
     * Screen-reader / aria-sort value for a header cell.
     * @param {string} currentKey
     * @param {string} currentDir
     * @param {string} columnKey
     * @returns {string}
     */
    // Two-letter avatar initials from a full name ("Ram Kumar Das" -> "RD"); "?" when empty.
    initials(name) {
        const parts = String(name || "").trim().split(/\s+/).filter(Boolean);
        if (!parts.length) return "?";
        if (parts.length === 1) return parts[0][0].toUpperCase();
        return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase();
    },

    sortAria(currentKey, currentDir, columnKey) {
        if (currentKey !== columnKey) return "none";
        return currentDir === this.SORT_DIR_DESC ? "descending" : "ascending";
    },

    /* ── Shared utility functions ──────────────────────────────────── */

    /**
     * Format a person name from an object with first_name, middle_name, last_name.
     * @param {object} m - object with name fields
     * @returns {string}
     */
    formatName(m) {
        return [m.first_name, m.middle_name, m.last_name].filter(Boolean).join(" ");
    },

    /**
     * Format phone number: "+91 9876543210" or just the number.
     * @param {string} code - country_phone_code
     * @param {string} number - mobile_number
     * @returns {string}
     */
    formatPhone(code, number) {
        if (!number) return "";
        return code ? `${code} ${number}` : number;
    },

    /* ── Country-wise mobile rules ──────────────────────────────
     * MIRRORS api/helpers.py COUNTRY_PHONE_RULES. Keep the two in
     * sync — there is no build step sharing one source across
     * Python and the browser. Keyed by dial code (country_phone_code).
     * Unknown codes fall back to a permissive 7–15 digit range.
     * Authority: MBR-CONTACT-01.
     */
    COUNTRY_PHONE_RULES: {
        "+91":  { name: "India",        min: 10, max: 10, pattern: /^[6-9]\d{9}$/, hint: "10 digits, starting 6–9" },
        "+1":   { name: "US/Canada",    min: 10, max: 10, pattern: /^[2-9]\d{9}$/, hint: "10 digits" },
        "+44":  { name: "UK",           min: 10, max: 10, hint: "10 digits" },
        "+971": { name: "UAE",          min: 9,  max: 9,  hint: "9 digits" },
        "+65":  { name: "Singapore",    min: 8,  max: 8,  pattern: /^[689]\d{7}$/, hint: "8 digits" },
        "+61":  { name: "Australia",    min: 9,  max: 9,  hint: "9 digits" },
        "+966": { name: "Saudi Arabia", min: 9,  max: 9,  hint: "9 digits" },
        "+974": { name: "Qatar",        min: 8,  max: 8,  hint: "8 digits" },
        "+973": { name: "Bahrain",      min: 8,  max: 8,  hint: "8 digits" },
        "+968": { name: "Oman",         min: 8,  max: 8,  hint: "8 digits" },
        "+60":  { name: "Malaysia",     min: 9,  max: 10, hint: "9–10 digits" },
        "+49":  { name: "Germany",      min: 10, max: 11, hint: "10–11 digits" },
        "+33":  { name: "France",       min: 9,  max: 9,  hint: "9 digits" },
        "+81":  { name: "Japan",        min: 10, max: 10, hint: "10 digits" },
        "+86":  { name: "China",        min: 11, max: 11, hint: "11 digits" },
        "+880": { name: "Bangladesh",   min: 10, max: 10, hint: "10 digits" },
        "+977": { name: "Nepal",        min: 10, max: 10, hint: "10 digits" },
        "+94":  { name: "Sri Lanka",    min: 9,  max: 9,  hint: "9 digits" },
        "+975": { name: "Bhutan",       min: 8,  max: 8,  hint: "8 digits" },
    },
    DEFAULT_PHONE_RULE: { name: null, min: 7, max: 15, hint: "7–15 digits" },
    COUNTRY_PHONE_CODE_PATTERN: /^\+[0-9]{1,4}$/,
    EMAIL_PATTERN: /^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$/,

    /**
     * Validate a mobile number against its country's rule (MBR-CONTACT-01).
     * No-op when no number is supplied. Returns an error string on an
     * invalid value, or "" when valid.
     * @param {string} code - country_phone_code (e.g. "+91")
     * @param {string} number - national mobile number (digits only)
     * @returns {string} error message, or "" if valid
     */
    validateMobile(code, number) {
        if (!number) return "";
        if (!code) return "A country phone code (e.g. +91) is required with a mobile number.";
        if (!this.COUNTRY_PHONE_CODE_PATTERN.test(code))
            return `Country phone code "${code}" is invalid — expected a form like +91.`;
        if (!/^[0-9]+$/.test(number))
            return "Mobile number must contain digits only (no spaces, dashes, or country code).";
        const rule = this.COUNTRY_PHONE_RULES[code] || this.DEFAULT_PHONE_RULE;
        const label = rule.name || "This";
        const n = number.length;
        if (n < rule.min || n > rule.max)
            return `${label} (${code}) mobile number must be ${rule.hint} — got ${n} digits.`;
        if (rule.pattern && !rule.pattern.test(number))
            return `"${number}" is not a valid ${label} (${code}) mobile number — expected ${rule.hint}.`;
        return "";
    },

    /**
     * Validate email format (MBR-CONTACT-02). No-op when empty.
     * @param {string} email
     * @returns {string} error message, or "" if valid
     */
    validateEmail(email) {
        if (!email) return "";
        if (email.length > 254 || !this.EMAIL_PATTERN.test(email))
            return `"${email}" is not a valid email address.`;
        return "";
    },

    /**
     * Hint string for a dial code's expected mobile length (for placeholders).
     * @param {string} code - country_phone_code
     * @returns {string}
     */
    mobileHint(code) {
        return (this.COUNTRY_PHONE_RULES[code] || this.DEFAULT_PHONE_RULE).hint;
    },

    /**
     * Format ISO date string to locale date (e.g. "22 Sep 2026").
     * @param {string} dateStr - ISO date or datetime string
     * @returns {string}
     */
    formatDate(dateStr) {
        if (!dateStr) return "";
        // A plain calendar date (YYYY-MM-DD) is formatted from its own parts: new Date() reads it as
        // midnight UTC, which a time-zone shift can move to another day (or show as a time).
        const plain = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(dateStr).slice(0, 10));
        if (plain && String(dateStr).length <= 10) {
            return Number(plain[3]) + " " + ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][Number(plain[2]) - 1] + " " + plain[1];
        }
        return new Date(dateStr).toLocaleDateString("en-GB", {
            day: "numeric", month: "short", year: "numeric"
        });
    },

    /**
     * Date of birth (and any other calendar date) as "15 Jan 2000" — never a time. Accepts a date
     * or a datetime string and keeps only its date part, so no time-zone can shift it.
     * @param {string} dateStr
     * @returns {string} "" when empty
     */
    // An ID box (Person ID / Sangha Sevi ID: P1, SS1) shows capitals as the person types (owner 2026-12-26). Used as
    // @input="field = NSS.upperCaseInput($event.target)"; the cursor stays where it was, so typing in the middle works.
    upperCaseInput(el) {
        const v = String(el.value || "").toUpperCase();
        if (v !== el.value) {
            const start = el.selectionStart, end = el.selectionEnd;
            el.value = v;
            if (start !== null && end !== null) el.setSelectionRange(start, end);
        }
        return v;
    },

    // Keep a clicked row where it is on screen while the list around it changes (owner 2026-12-31: "some times the page shifting
    // instead of the box"): opening a directory row closes the one open above it, which pulled the clicked row up from under the
    // pointer. Runs `change`, then for a short while scrolls the page by however much the row has moved, so only the box opens.
    keepInPlace(el, change) {
        if (!el) return change();
        const scroller = (() => {
            for (let e = el.parentElement; e; e = e.parentElement) {
                const oy = getComputedStyle(e).overflowY;
                if ((oy === "auto" || oy === "scroll") && e.scrollHeight > e.clientHeight) return e;
            }
            return null;   // the window scrolls
        })();
        const top = el.getBoundingClientRect().top;
        // A closing card makes the page shorter. Scrolled down inside it, the page would then be shorter than where it is scrolled
        // to, and the browser snaps it back up (owner 2026-12-31: "the page is getting centred"). So the list keeps its height for
        // now; the extra space goes away by itself as the person scrolls back up, never more than the scroll position needs.
        const list = el.closest(".dir-list") || el.parentElement;
        const before = list ? list.offsetHeight : 0;
        const result = change();
        if (list && !scroller) {
            list.style.minHeight = before + "px";
            // the list's real height, measured from its last row - never by letting go of the held height (that alone makes the
            // browser pull the page up)
            const naturalHeight = () => {
                const kids = [...list.children].filter((k) => k.offsetParent !== null);
                if (!kids.length) return 0;
                const pad = parseFloat(getComputedStyle(list).paddingBottom) || 0;
                return Math.ceil(kids[kids.length - 1].getBoundingClientRect().bottom - list.getBoundingClientRect().top + pad);
            };
            const release = () => {
                const natural = naturalHeight();
                const extra = list.offsetHeight - natural;                       // the held space below the rows
                // the page must stay at least as tall as where it is scrolled to: keep just enough of the space for that; at the very
                // top nothing can be pulled up, so nothing is kept
                const keep = window.scrollY <= 0 ? 0
                    : Math.max(0, Math.ceil(window.scrollY + window.innerHeight - (document.documentElement.scrollHeight - extra)));
                if (keep > 0) { list.style.minHeight = (natural + keep) + "px"; return false; }
                list.style.minHeight = "";
                window.removeEventListener("scroll", onScroll);
                return true;
            };
            let queued = false;
            const onScroll = () => { if (!queued) { queued = true; requestAnimationFrame(() => { queued = false; release(); }); } };
            if (list._nssRelease) window.removeEventListener("scroll", list._nssRelease);
            list._nssRelease = onScroll;
            setTimeout(() => { if (!release()) window.addEventListener("scroll", onScroll, { passive: true }); }, 500);
        }
        const until = performance.now() + 450;   // the open / close transition plus the details arriving
        const hold = () => {
            const moved = el.getBoundingClientRect().top - top;
            if (Math.abs(moved) >= 1) { if (scroller) scroller.scrollTop += moved; else window.scrollBy(0, moved); }
            if (performance.now() < until) requestAnimationFrame(hold);
        };
        requestAnimationFrame(hold);
        return result;
    },

    formatDob(dateStr) {
        if (!dateStr) return "";
        return NSS.formatDate(String(dateStr).slice(0, 10));
    },

    /**
     * Format ISO datetime string to locale date+time.
     * @param {string} dateStr - ISO datetime string
     * @returns {string}
     */
    formatDateTime(dateStr) {
        if (!dateStr) return "";
        return new Date(dateStr).toLocaleString("en-GB", {
            day: "numeric", month: "short", year: "numeric",
            hour: "2-digit", minute: "2-digit"
        });
    },

    /**
     * Escape HTML special characters to prevent XSS.
     * @param {string} s - raw string
     * @returns {string} escaped string
     */
    escapeHtml(s) {
        if (!s) return "";
        return String(s)
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;")
            .replace(/'/g, "&#39;");
    },

    /**
     * A readable sentence for a bare HTTP status, used only when the
     * server sent no `detail` at all (network failure, gateway error,
     * non-JSON body). The user must never be shown a raw status code as
     * the whole message.
     * @param {number} status
     * @returns {string}
     */
    statusMessage(status) {
        switch (status) {
            case 400:
                return "The request could not be processed. Please check the values and try again.";
            case 401:
                return "Your session has ended. Please sign in again.";
            case 403:
                return "You do not have permission to do this.";
            case 404:
                return "The requested record could not be found. It may have been removed.";
            case 409:
                return "That change conflicts with existing data. Please refresh the page and try again.";
            case 422:
                return "Some of the values entered are not valid. Please review them and try again.";
            case 429:
                return "Too many requests in a short time. Please wait a moment and try again.";
            case 500:
            case 502:
            case 503:
            case 504:
                return "The server could not complete the request. Nothing was saved — please try again in a moment.";
            default:
                return status
                    ? "Something went wrong and the request could not be completed. Please try again."
                    : "Could not reach the server. Please check your connection and try again.";
        }
    },

    /**
     * Normalise ANY API error body into a single readable sentence.
     *
     * The backend's error handlers (api/error_handlers.py) already flatten
     * validation errors to a string, so the string branch is the normal
     * path. The array/object branches are a safety net for responses that
     * bypass those handlers — previously `detail.join(" ")` was applied to
     * Pydantic's list of OBJECTS, which renders as the literal text
     * "[object Object] [object Object]".
     *
     * @param {object} data - parsed JSON body (may be {})
     * @param {number} status - HTTP status
     * @returns {string}
     */
    errorMessage(data, status) {
        const detail = data ? data.detail : null;

        if (typeof detail === "string" && detail.trim()) return detail.trim();

        if (Array.isArray(detail)) {
            const parts = detail.map((d) => {
                if (typeof d === "string") return d;
                if (d && typeof d === "object") {
                    const loc = Array.isArray(d.loc)
                        ? d.loc.filter(
                              (p) => !["body", "query", "path", "header", "cookie"].includes(p)
                          )
                        : [];
                    const raw = loc.length ? String(loc[loc.length - 1]) : "";
                    const field = raw
                        .replace(/_master_data_pk$|_pk$/, "")
                        .replace(/_/g, " ")
                        .trim();
                    const msg = d.msg || "is not valid";
                    if (!field) return msg;
                    return `${field.charAt(0).toUpperCase()}${field.slice(1)}: ${msg}.`;
                }
                return "";
            }).filter(Boolean);
            if (parts.length) return parts.join(" ");
        }

        if (detail && typeof detail === "object" && detail.msg) {
            return String(detail.msg);
        }

        return this.statusMessage(status);
    },

    /**
     * Extract a readable error message from a failed fetch Response.
     * @param {Response} res - fetch Response object
     * @returns {Promise<string>} error message — always a non-empty string
     */
    async extractError(res) {
        let data = {};
        try {
            data = await res.json();
        } catch {
            /* empty or non-JSON body — fall through to statusMessage */
        }
        return this.errorMessage(data, res.status);
    },

    /**
     * Check health endpoint and set component.health state.
     * @param {object} component - Alpine component with health.loading, health.connected
     */
    async fetchHealth(component) {
        component.health.loading = true;
        try {
            const res = await fetch("/api/v1/bootstrap/health");
            if (!res.ok) throw new Error(res.statusText);
            const data = await res.json();
            component.health.connected = data.database === "connected";
        } catch {
            component.health.connected = false;
        } finally {
            component.health.loading = false;
        }
    },
};

/* ── Asset/property custodian-eligible organization types (single JS definition) ──
 * Owner rule 2026-11-02 (GDR-010 §2C): property and assets are HELD only by
 * PHYSICAL organizations — Sakha (incl. Sakha Asana), Patha Chakra, Kendra,
 * Nilachala Kutira, Smruti Mandira. Conceptual groupings (Anchalika/Zilla
 * Sangha), wing organizations and the Advisory Board never are. Built from
 * NSS.SAKHA_LIKE_ORG_TYPES so the Sakha pair stays defined once. Every
 * custodian picker passes these as repeated ?type_code=. Python:
 * api/helpers.py::ASSET_CUSTODIAN_ORG_TYPES; SQL:
 * nss.fn_is_asset_custodian_org_type().
 */
NSS.ASSET_CUSTODIAN_ORG_TYPES = [...NSS.SAKHA_LIKE_ORG_TYPES, "PATHA_CHAKRA", "KENDRA", "NILACHALA_KUTIRA", "SMRUTI_MANDIRA"];

/** True for the organization types that may hold property/assets. */
NSS.isAssetCustodianOrgType = (typeCode) => NSS.ASSET_CUSTODIAN_ORG_TYPES.includes(typeCode);

/* ── Aadhaar number: the ONE client-side validator (GDR-011) ──────────────
 * Mirrors api/services/aadhaar_service.py::normalise_aadhaar() rule for rule:
 * spaces/hyphens stripped, exactly 12 ASCII digits, first digit not 0/1,
 * Verhoeff checksum. Used by register.html, the admin Create Person / Profile
 * Details / claim-edit forms and nothing else (the member self-service profile
 * takes no Aadhaar). The server stays authoritative; this only gives inline
 * feedback. tests/ui/test_ui_aadhaar.py runs this block under node against the
 * Python service's vectors. Never log, store or echo a value passed in here.
 */
/* AADHAAR-BEGIN */
NSS.aadhaar = (() => {
    const D = [
        [0, 1, 2, 3, 4, 5, 6, 7, 8, 9], [1, 2, 3, 4, 0, 6, 7, 8, 9, 5],
        [2, 3, 4, 0, 1, 7, 8, 9, 5, 6], [3, 4, 0, 1, 2, 8, 9, 5, 6, 7],
        [4, 0, 1, 2, 3, 9, 5, 6, 7, 8], [5, 9, 8, 7, 6, 0, 4, 3, 2, 1],
        [6, 5, 9, 8, 7, 1, 0, 4, 3, 2], [7, 6, 5, 9, 8, 2, 1, 0, 4, 3],
        [8, 7, 6, 5, 9, 3, 2, 1, 0, 4], [9, 8, 7, 6, 5, 4, 3, 2, 1, 0],
    ];
    const P = [
        [0, 1, 2, 3, 4, 5, 6, 7, 8, 9], [1, 5, 7, 6, 2, 8, 3, 0, 9, 4],
        [5, 8, 0, 3, 7, 9, 6, 1, 4, 2], [8, 9, 1, 6, 0, 4, 3, 5, 2, 7],
        [9, 4, 5, 3, 1, 2, 6, 8, 7, 0], [4, 2, 8, 6, 5, 7, 3, 9, 0, 1],
        [2, 7, 9, 3, 8, 0, 6, 4, 1, 5], [7, 0, 4, 6, 9, 1, 3, 2, 5, 8],
    ];
    // Same wording as api/services/aadhaar_service.py MALFORMED_MESSAGE (a parity test compares them).
    const MESSAGE = "Aadhaar number must be exactly 12 digits (spaces or hyphens allowed), must not start with 0 or 1 and must pass the Verhoeff checksum.";

    function verhoeffValid(digits) {
        if (!/^[0-9]+$/.test(digits || "")) return false;
        let c = 0;
        const rev = digits.split("").reverse();
        for (let i = 0; i < rev.length; i++) c = D[c][P[i % 8][Number(rev[i])]];
        return c === 0;
    }

    /** The 12 plain digits when valid, else null. */
    function normalise(raw) {
        if (typeof raw !== "string") return null;
        const digits = raw.replace(/[\s-]/g, "");
        if (!/^[0-9]{12}$/.test(digits) || "01".includes(digits[0]) || !verhoeffValid(digits)) return null;
        return digits;
    }

    /** "" when blank (the field is optional) or valid, else the error text. */
    function validate(raw) {
        if (!raw || !String(raw).trim()) return "";
        return normalise(raw) ? "" : MESSAGE;
    }

    /** Display grouping while typing: digits only, at most 12, "XXXX XXXX XXXX". */
    function group(raw) {
        const digits = String(raw || "").replace(/\D/g, "").slice(0, 12);
        return (digits.match(/.{1,4}/g) || []).join(" ");
    }

    /** Masked display of a stored last-4. */
    function mask(last4) {
        return last4 ? "XXXX-XXXX-" + last4 : "";
    }

    /**
     * Value to put in a request body, or undefined to omit the key.
     * Blank -> omit (register/create: none; PATCH: no change). `clear` ->
     * "" (PATCH only: remove the stored number). Otherwise the 12 digits.
     */
    function payloadValue(raw, clear) {
        if (clear) return "";
        const v = String(raw || "").trim();
        return v ? (normalise(v) || v) : undefined;
    }

    return { MESSAGE, verhoeffValid, normalise, validate, group, mask, payloadValue };
})();
/* AADHAAR-END */
