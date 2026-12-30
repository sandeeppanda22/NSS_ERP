-- =====================================================
-- NSS ERP
-- Module: Authentication & Security
-- File: 09_account_closure_request.sql
-- Table: nss.account_closure_request
-- Depth: 3 (depends on user_account, person)
-- Version: 1.0
-- Authority: Owner decision 2026-12-29 ("point 1: A"): a member may ASK
--            to close their own account from the Settings tab; an
--            administrator with ADMIN_USER_MANAGE or PERSON_MANAGE in scope
--            approves (the account is closed exactly as "Delete account"
--            closes it) or refuses with a reason. NOTHING is erased: the
--            Person, the membership and every record stay (AUTH-BR-010,
--            "History Never Deleted"); only the login, its roles and admin
--            scopes end.
-- Owner: Authentication & Security
--
-- Design decisions:
--   - request_status: PENDING -> APPROVED | REFUSED | WITHDRAWN (the member
--     takes it back). Final once decided.
--   - One PENDING request per account (partial unique index).
--   - A refusal carries the reason the member is shown.
--   - Who asked = created_by_sangha_sevi_pk; who decided =
--     decided_by_sangha_sevi_pk (both get their FK from the Phase 13c
--     audit-actor patch - never hand-written here).
--   - Soft delete + audit columns follow the standard pattern.
--
-- Dependencies:
--   - 06_authentication/01_user_account.sql
--   - 03_person/02_person.sql
-- =====================================================

CREATE TABLE IF NOT EXISTS nss.account_closure_request
(
    -- ── Identity ────────────────────────────────────────

    account_closure_request_pk UUID PRIMARY KEY
        DEFAULT gen_random_uuid(),

    user_account_pk UUID NOT NULL,

    person_pk UUID NOT NULL,

    -- ── The request ─────────────────────────────────────

    reason TEXT NULL,

    request_status VARCHAR(20) NOT NULL
        DEFAULT 'PENDING',

    -- ── The decision ────────────────────────────────────

    decided_at TIMESTAMPTZ NULL,

    decided_by_sangha_sevi_pk UUID NULL,

    decision_remarks TEXT NULL,

    -- ── Audit ───────────────────────────────────────────

    created_at TIMESTAMPTZ NOT NULL
        DEFAULT CURRENT_TIMESTAMP,

    created_by_sangha_sevi_pk UUID NULL,

    updated_at TIMESTAMPTZ NULL,

    updated_by_sangha_sevi_pk UUID NULL,

    deleted_at TIMESTAMPTZ NULL,

    deleted_by_sangha_sevi_pk UUID NULL,

    is_active BOOLEAN NOT NULL
        DEFAULT TRUE,

    -- ── Foreign Keys ────────────────────────────────────

    CONSTRAINT fk_account_closure_request_account
        FOREIGN KEY (user_account_pk)
        REFERENCES nss.user_account (user_account_pk),

    CONSTRAINT fk_account_closure_request_person
        FOREIGN KEY (person_pk)
        REFERENCES nss.person (person_pk),

    -- ── CHECK Constraints ───────────────────────────────

    CONSTRAINT chk_account_closure_request_status
        CHECK (request_status IN ('PENDING', 'APPROVED', 'REFUSED', 'WITHDRAWN')),

    -- PENDING has no decision time; every other status has one.
    CONSTRAINT chk_account_closure_request_decided
        CHECK ((request_status = 'PENDING') = (decided_at IS NULL)),

    -- A refusal always says why.
    CONSTRAINT chk_account_closure_request_refusal_reason
        CHECK (request_status <> 'REFUSED'
               OR LENGTH(TRIM(COALESCE(decision_remarks, ''))) > 0),

    CONSTRAINT chk_account_closure_request_reason_length
        CHECK (reason IS NULL OR LENGTH(reason) <= 1000),

    CONSTRAINT chk_account_closure_request_soft_delete
        CHECK
        (
            (is_active = TRUE AND deleted_at IS NULL)
            OR
            (is_active = FALSE AND deleted_at IS NOT NULL)
        )
);

-- ── Indexes ─────────────────────────────────────────────

-- One waiting request per account
CREATE UNIQUE INDEX IF NOT EXISTS uq_account_closure_request_one_pending
    ON nss.account_closure_request (user_account_pk)
    WHERE request_status = 'PENDING' AND is_active = TRUE;

CREATE INDEX IF NOT EXISTS idx_account_closure_request_status
    ON nss.account_closure_request (request_status, created_at);
