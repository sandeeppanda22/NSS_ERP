# Finance Module

Solution-layer design for the Finance module — the common financial-management framework for
NSS. Six files (the sixth, SOL-FIN-006, is `APPROVED` by the owner, not frozen), `v1.0.0 DRAFT — SOURCE ALIGNED` (ERD is tagged `DRAFT —
LOGICAL DESIGN`; the document-level `Status` field remains `DRAFT` throughout, same convention
as every other module).

## Documents

| # | File | Document ID | Covers |
|--:|------|--------------|--------|
| 1 | `01_finance_design.md` | `SOL-FIN-001` | Purpose, source authority, module scope, the Financial Scope Independence principle (`FIN-ARCH-001`) |
| 2 | `02_finance_erd.md` | `SOL-FIN-002` | Entity-relationship design (logical) |
| 3 | `03_finance_business_rules.md` | `SOL-FIN-003` | Business rules `FIN-BR-001`–`FIN-BR-069` (069 = global scope / year sub-scope, owner 16-12-2026) |
| 4 | `04_finance_table_design.md` | `SOL-FIN-004` | Table design — 7 original tables, plus section 22A for the 18 added as built (25 total) |
| 5 | `05_finance_lifecycle.md` | `SOL-FIN-005` | Lifecycle rules |
| 6 | `06_finance_approval_rules.md` | `SOL-FIN-006` | Approval rules: who approves an entry or a transfer at every level, as data; changing them (approved 2026-12-01, not yet frozen) |

## Source authority

Derives from `REF-003-F[A]`/`F[b]`/`F[c]` (NSS Bye-Law, Section F — Funds of the Kendra Sangha)
and `REF-MS-7(i)`–`(iii)` (Mahila Sangha Bye-Law, Clause 7 — Funds). The module explicitly does
not supersede either Bye-Law — where a conflict exists, the authoritative provision prevails.

## Tables (7)

`financial_year`, `financial_scope`, `fund_master`, `financial_transaction`,
`financial_receipt`, `financial_payment`, `financial_transfer`.

## Key design points

- **Financial Scope ≠ Organization** (`FIN-ARCH-001`) — a Financial Scope is an explicit
  financial context (organizational, special-event, or specific-purpose) that an organization
  may have several of (e.g. "Regular Kendra Finance" and "Janmautsaba 2027 Finance" as two
  separate scopes under one Kendra). Common financial framework — no independent finance system
  per module.
- **Unified financial transaction model** (`FIN-BR-011`) — `financial_transaction` is the single
  transaction table; `financial_receipt`/`financial_payment`/`financial_transfer` attach as
  evidence/detail rather than duplicating the ledger.
- **Business identifier convention followed correctly** — unlike the `_id`/`_code` conflict
  flagged elsewhere (`docs/PROJECT_DOCUMENTATION.md` → "Open questions / TODOs",
  `DATABASE_DESIGN_STANDARDS.md`), this module's own §4.3
  explicitly specifies `year_code` (not `year_id`) alongside the UUID `financial_year_pk`,
  matching the project's actual frozen `_code` convention.

## Backend/DDL reality

Implemented on `develop` (Tier 12; `develop` = `feature/tier12-finance`, not yet in a tagged release): DDL in `database/ddl/14_finance/` (25 tables, files 01-30, build Phase 11i), API in eleven routers under `/api/v1/finance` (122 endpoints, counted from `app.routes` 2026-12-02): `finance.py` (31), `finance_setup.py` (17: accounts, per-Sangha finance heads, contributions, events), `finance_upi.py` (15: UPI payment requests, webhook, member pay), `finance_authority.py` (6: Bye-Law disbursement controls for Kendra / central Mahila money — see FIN-BR-040/045/046; online payment gateway and digital payment integration remain listed as NOT frozen in the business rules §20 and were added on the owner's instruction of 2026-11-10), `finance_approval.py` (13) + `finance_approval_rules.py` (10) (approval steps for entries and transfers; the rules are data with change control, SOL-FIN-006), `finance_receipt_pdf.py` (3), `finance_budget.py` (10), `finance_sinking.py` (7), `finance_closing.py` (2), `finance_audit.py` (8); admin UI group "Finance" (`frontend/assets/js/finance.js` plus seven mixins, incl. `finance-rules.js`) and a member-facing "Pranami" tab in `dashboard.html`, seeds in `database/seed/12_finance/` (01-08) and `database/seed/00_bootstrap/08`-`11`. **The central Mahila Sangha (owner 2026-12-09, see the implementation note at the end of `03_finance_business_rules.md`):** its Treasurer and Secretary hold `NSS_ERP_MAHILA_FINANCE_ADMIN` and its President and Joint Secretary the view-only `NSS_ERP_MAHILA_FINANCE_VIEWER` by seat; its annual budget estimate is a plain plan (no steps); its annual audit has four steps (Governing Body approves, then the Secretary places it before the General Body; `finance_year_audit.audit_basis` = `MAHILA`); a female member can pay its online Pranami. Local Mahila Sanghas get nothing from this. Decisions the design left open (payment methods as `master_data`, `NUMERIC(14,2)` amounts, status CHECK lists, proposed RBAC grants, maker-checker) are listed in `CLAUDE.md` -> Open items and `database/ddl/14_finance/README.md`; none of them amends the frozen design documents. The owner's 2026-11-20 DB run covered the earlier finance suites; the newest work (approval rules, transfer approval, audit, closing, sinking, budget) is confirmed only by DB-free tests.

## Not yet reconciled

The cross-module consolidation docs
(`docs/03_Solution/database/DATABASE_DESIGN_STANDARDS.md`, `docs/03_Solution/security/
SECURITY_ARCHITECTURE.md`) were written for the original seven-table design. The built schema has 25 Finance tables (`database/ddl/14_finance/README.md`; SOL-FIN-002 section 26A and SOL-FIN-004 section 22A map the added tables). Not a
contradiction, just an update those docs may not list.
