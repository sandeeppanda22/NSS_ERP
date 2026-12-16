-- =====================================================
-- NSS ERP
-- Module: Programmes & Events (Module #21, Tier 8)
-- File: 10_event_attendance_response.sql
-- Table: nss.event_attendance_response
-- Depth: 3 (depends on event, sangha_sevi)
-- Version: 1.0 (2026-12-16)
-- Authority: SOL-MOD21-006 §20.2 (owner 15/16-12-2026, approved 16-12-2026).
-- Owner: NSS_ERP_ADMIN
-- Note: The member's answer to "Will you attend?": YES / NO / MAYBE.
--       Who is ASKED (the organizing body's members, §20.2.2) is worked out
--       live from membership, never copied per member - publishing an event
--       writes no row per member. A row exists only once a member answers.
--       One row per member per event; changing the answer UPDATEs it (the
--       audit trail keeps every earlier answer). Answers change only while the
--       event is PUBLISHED and before its first day (§20.2.5): the API checks
--       the date, trg_event_attendance_response_guard (13_programmes_events_guards.sql)
--       backstops the status. YES is also a registration (event_registration,
--       §20.2.4) - that row is written by the API in the same transaction.
--       Not watched-off: answers ARE on the live feed (counts on the event page);
--       they are not ballots and carry no secrecy.
-- =====================================================

CREATE TABLE IF NOT EXISTS nss.event_attendance_response
(
    event_attendance_response_pk UUID PRIMARY KEY
        DEFAULT gen_random_uuid(),

    event_pk UUID NOT NULL,

    sangha_sevi_pk UUID NOT NULL,

    answer VARCHAR(10) NOT NULL,

    answered_at TIMESTAMPTZ NOT NULL
        DEFAULT CURRENT_TIMESTAMP,

    -- ── Audit ───────────────────────────────────────────

    is_active BOOLEAN NOT NULL
        DEFAULT TRUE,

    created_at TIMESTAMPTZ NOT NULL
        DEFAULT CURRENT_TIMESTAMP,

    created_by_sangha_sevi_pk UUID NULL,

    updated_at TIMESTAMPTZ NULL,

    updated_by_sangha_sevi_pk UUID NULL,

    -- ── Constraints ─────────────────────────────────────

    CONSTRAINT uq_event_attendance_response_member UNIQUE (event_pk, sangha_sevi_pk),

    CONSTRAINT chk_event_attendance_response_answer
        CHECK (answer IN ('YES', 'NO', 'MAYBE')),

    CONSTRAINT fk_event_attendance_response_event
        FOREIGN KEY (event_pk)
        REFERENCES nss.event (event_pk) ON DELETE RESTRICT,

    CONSTRAINT fk_event_attendance_response_member
        FOREIGN KEY (sangha_sevi_pk)
        REFERENCES nss.sangha_sevi (sangha_sevi_pk) ON DELETE RESTRICT
);

CREATE INDEX IF NOT EXISTS idx_event_attendance_response_event
    ON nss.event_attendance_response (event_pk, answer);

CREATE INDEX IF NOT EXISTS idx_event_attendance_response_member
    ON nss.event_attendance_response (sangha_sevi_pk);
