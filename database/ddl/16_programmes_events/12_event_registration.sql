-- =====================================================
-- NSS ERP
-- Module: Programmes & Events (Module #21, Tier 8)
-- File: 12_event_registration.sql
-- Table: nss.event_registration
-- Depth: 3 (depends on event, sangha_sevi, master_data, financial_transaction)
-- Version: 1.0 (2026-12-12)
-- Authority: P&E-ARCH-001 (registration is common P&E infrastructure, money
--            stays in Finance; SOL-EVT-007 Gate G); SOL-MOD21-006 §6,
--            decision #10 + answer B (FROZEN 12-12-2026); BR-028/030/031.
-- Owner: NSS_ERP_ADMIN
-- Build order: runs AFTER the Finance tables (Phase 11i) - it points at
--       nss.financial_transaction - while the other P&E tables run BEFORE
--       Finance (financial_scope.event_pk points at nss.event).
-- Note: Any active member, from any Sakha, registers for a PUBLISHED / ACTIVE
--       event with registration open, as one of the event's participant types.
--       One live registration per member per event (re-registering after a
--       cancellation is allowed). Statuses:
--         REGISTERED       free event
--         PENDING_PAYMENT  paid event, not paid yet
--         CONFIRMED        paid: Finance booked the member's payment on the
--                          event's collection head; financial_transaction_pk
--                          records it (the one place Finance's booking calls P&E)
--         CANCELLED        by the member (reason optional) or an admin (reason
--                          required, enforced in the API)
--       P&E stores no amount and no money. Registering never changes anyone's
--       Sakha or membership (BR-030/031); attendance is separate (BR-028).
-- =====================================================

CREATE TABLE IF NOT EXISTS nss.event_registration
(
    event_registration_pk UUID PRIMARY KEY
        DEFAULT gen_random_uuid(),

    event_pk UUID NOT NULL,

    sangha_sevi_pk UUID NOT NULL,

    participant_type_master_data_pk UUID NOT NULL,

    status VARCHAR(20) NOT NULL,

    registered_at TIMESTAMPTZ NOT NULL
        DEFAULT CURRENT_TIMESTAMP,

    confirmed_at TIMESTAMPTZ NULL,

    -- The booked Finance transaction that confirmed a paid registration.
    financial_transaction_pk UUID NULL,

    cancelled_at TIMESTAMPTZ NULL,

    cancelled_by_sangha_sevi_pk UUID NULL,

    cancellation_reason TEXT NULL,

    -- ── Lifecycle / Audit ───────────────────────────────

    is_active BOOLEAN NOT NULL
        DEFAULT TRUE,

    created_at TIMESTAMPTZ NOT NULL
        DEFAULT CURRENT_TIMESTAMP,

    created_by_sangha_sevi_pk UUID NULL,

    updated_at TIMESTAMPTZ NULL,

    updated_by_sangha_sevi_pk UUID NULL,

    deleted_at TIMESTAMPTZ NULL,

    deleted_by_sangha_sevi_pk UUID NULL,

    -- ── Constraints ─────────────────────────────────────

    CONSTRAINT chk_event_registration_status
        CHECK (status IN ('REGISTERED', 'PENDING_PAYMENT', 'CONFIRMED', 'CANCELLED')),

    -- Confirmed <=> the booked payment is recorded (a later cancellation keeps it).
    CONSTRAINT chk_event_registration_confirmed_facts
        CHECK (
            (status <> 'CONFIRMED' OR (financial_transaction_pk IS NOT NULL AND confirmed_at IS NOT NULL))
            AND
            (financial_transaction_pk IS NULL OR status IN ('CONFIRMED', 'CANCELLED'))
        ),

    CONSTRAINT chk_event_registration_cancelled_facts
        CHECK ((status = 'CANCELLED') = (cancelled_at IS NOT NULL)),

    CONSTRAINT fk_event_registration_event
        FOREIGN KEY (event_pk)
        REFERENCES nss.event (event_pk) ON DELETE RESTRICT,

    CONSTRAINT fk_event_registration_member
        FOREIGN KEY (sangha_sevi_pk)
        REFERENCES nss.sangha_sevi (sangha_sevi_pk) ON DELETE RESTRICT,

    CONSTRAINT fk_event_registration_participant_type
        FOREIGN KEY (participant_type_master_data_pk)
        REFERENCES nss.master_data (master_data_pk) ON DELETE RESTRICT,

    CONSTRAINT fk_event_registration_transaction
        FOREIGN KEY (financial_transaction_pk)
        REFERENCES nss.financial_transaction (financial_transaction_pk) ON DELETE RESTRICT,

    CONSTRAINT chk_event_registration_soft_delete
        CHECK (
            (is_active = TRUE AND deleted_at IS NULL)
            OR
            (is_active = FALSE AND deleted_at IS NOT NULL)
        )
);

-- ── Indexes ─────────────────────────────────────────────

-- One live registration per member per event.
CREATE UNIQUE INDEX IF NOT EXISTS uq_event_registration_live
    ON nss.event_registration (event_pk, sangha_sevi_pk)
    WHERE is_active = TRUE AND status <> 'CANCELLED';

-- One booked payment confirms one registration.
CREATE UNIQUE INDEX IF NOT EXISTS uq_event_registration_transaction
    ON nss.event_registration (financial_transaction_pk)
    WHERE financial_transaction_pk IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_event_registration_member
    ON nss.event_registration (sangha_sevi_pk) WHERE is_active = TRUE;

CREATE INDEX IF NOT EXISTS idx_event_registration_event_status
    ON nss.event_registration (event_pk, status) WHERE is_active = TRUE;
