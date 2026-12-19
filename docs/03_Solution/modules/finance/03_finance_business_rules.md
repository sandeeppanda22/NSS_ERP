# NSS ERP — Finance Business Rules

**Document ID:** SOL-FIN-003
**Version:** 1.0.0
**Status:** DRAFT — SOURCE ALIGNED
**Module:** Finance
**Parent System:** Nilachala Saraswata Sangha ERP

**Related Documents:**
- SOL-FIN-001 — Finance Module Design
- SOL-FIN-002 — Finance ERD
- SOL-DB-001 — Database Design Standards

**Primary Authoritative References:**
- NSS Bye-Laws — Section F: Funds (REF-003-F[A], F[b], F[c])
- NSS Bye-Laws — Section G: Accounts and Audit
- Mahila Sangha Bye-Laws — Section 7: Funds (REF-MS-7(i), 7(ii), 7(iii))

---

# 1. Rule Classification

Every Finance rule shall identify its authority.

| Classification | Meaning |
|----------------|---------|
| **BYE-LAW** | Directly established by authoritative Bye-Laws |
| **ERP-FROZEN** | Explicitly established as an NSS ERP design rule |
| **CROSS-MODULE** | Inherited from another frozen ERP module |
| **PENDING** | Requires further business/source decision |

The ERP shall not represent an ERP design decision as a statutory
provision unless the authoritative source actually establishes it.

---

# 2. Financial Year

## FIN-BR-001 — Financial Year Authority

**Classification:** ERP-FROZEN

The NSS ERP Finance Module shall use Financial Year as the primary
financial accounting and reporting period.

Calendar Year shall not be the primary Finance reporting period.

---

## FIN-BR-002 — Financial Year Period

**Classification:** ERP-FROZEN

The NSS ERP Financial Year shall run:

```
01 April YYYY
     through
31 March YYYY+1
```

Example:

```
FY 2026-27
01-Apr-2026 to 31-Mar-2027
```

---

## FIN-BR-003 — One Financial Year per Transaction

**Classification:** ERP-FROZEN

Every financial transaction shall belong to exactly one Financial Year.

---

## FIN-BR-004 — Financial Year Boundary

**Classification:** ERP-FROZEN

A transaction dated on or before 31 March belongs to the Financial Year
ending on that 31 March.

A transaction dated on or after 1 April belongs to the new Financial
Year.


**Implementation note (owner request 2026-11-25: "year closing should be Sakha and Kendra wise").** The year stays one calendar record; each Sangha - every Sakha, and the Kendra - closes its own books for it (`finance_year_closing`: OPEN -> CLOSING -> CLOSED) through its own finance administrators. CLOSING takes no new entry or transfer for that Sangha; CLOSED needs nothing unfinished. The year closes only when every Sangha with activity in it has closed (the NSS-wide close closes the finished ones with it and names the others; the last Sangha to close closes a CLOSING year by itself). `api/services/finance_year_closing.py`, `api/routers/finance_closing.py`.
---

## FIN-BR-005 — Event Across Financial Years

**Classification:** ERP-FROZEN

A special event may span more than one Financial Year.

Financial transactions shall nevertheless belong to the Financial Year
in which the financial activity occurs.

The event does not create an alternative accounting year.

---

# 3. Financial Scope

## FIN-BR-006 — Financial Scope Required

**Classification:** ERP-FROZEN

Every financial transaction shall belong to a Financial Scope.

---

## FIN-BR-007 — Financial Scope Is Not Organization

**Classification:** ERP-FROZEN

Financial Scope shall not be treated as synonymous with Organization.

One Organization may have multiple Financial Scopes.

Example:

```
Kendra
 +-- Regular Kendra Finance
 +-- Janmautsaba Finance
 +-- Specific-Purpose Finance
```

---

## FIN-BR-008 — Organizational Financial Scope

**Classification:** ERP-FROZEN

A Financial Scope may be associated with an Organization.

The Organization Module remains authoritative for organizational identity
and hierarchy.

Finance shall not create an alternative organizational hierarchy.

---

## FIN-BR-009 — Special-Event Financial Scope

**Classification:** ERP-FROZEN

An approved special event may have an independent Financial Scope.

Examples include:

- Janmautsaba
- Rasautsaba
- Camps
- Conferences
- Other approved programmes

The event does not receive a separate Finance subsystem.

---

## FIN-BR-010 — Special-Event Scope Independence

**Classification:** ERP-FROZEN

A special-event Financial Scope shall remain separately identifiable
from the organization's regular financial activity where separate
tracking is required.

The event shall continue to use the common Finance Module.

A separate Finance system shall not be created for each event.

---

# 4. Transaction Model

## FIN-BR-011 — Unified Financial Transaction Model

**Classification:** ERP-FROZEN

Finance shall use a common financial transaction model rather than
creating independent transaction tables for every income source.

The logical transaction shall contain, directly or through controlled
relationships:

- Financial Year
- Financial Scope
- Fund/category
- Transaction type/classification
- Amount
- Transaction date
- Reference
- Source/destination context where applicable
- Audit information

---

## FIN-BR-012 — Income Classification

**Classification:** BYE-LAW

Income shall be represented through controlled transaction
classification.

Statutory income categories (NSS Bye-Law F[A]):

- Monthly subscriptions and special subscriptions from members
- Annual Pranamis of all kinds from all Sakha Sanghas including Mahila
- Special Pranamis for Sinking Fund
- Donations or Pranamis from devotees
- Government/Semi-Government/official grants
- Sale proceeds of published books/journals
- Specific-purpose donations/Pranamis
- Income from immovable properties
- Miscellaneous income

---

## FIN-BR-013 — Separate Source Classification

**Classification:** ERP-FROZEN

A unified transaction model shall not mean that all income sources lose
their statutory distinction.

Pranami, donation, grant, publication income, Sinking Fund contribution,
etc. must remain separately identifiable for reporting and utilization
where required.

---

## FIN-BR-014 — No Separate Table per Income Source

**Classification:** ERP-FROZEN

The ERP shall not create a separate primary transaction table merely
because the statutory source category differs.

```
NOT:
  pranami_transaction
  donation_transaction
  grant_transaction
  publication_income_transaction

PREFERRED:
  financial_transaction
       +
  controlled classification
```

The exact physical implementation remains subject to Table Design.

---

# 5. Fund Model

## FIN-BR-015 — Fund as Controlled Financial Entity

**Classification:** ERP-FROZEN

Finance shall represent a Fund as a controlled financial entity/category
capable of carrying:

- Identity
- Purpose
- Scope
- Restriction status
- Utilization rules
- Financial activity

The final physical representation shall be determined in
04_finance_table_design.md.

---

## FIN-BR-016 — Statutory Fund Categories

**Classification:** BYE-LAW

The Finance classification model shall support the statutory fund
sources established by the NSS Bye-Laws (F[A](i) through F[A](ix)).

---

## FIN-BR-017 — No Unapproved Fund Category

**Classification:** ERP-FROZEN

The ERP shall not represent an internally invented category as a
statutory fund category.

Additional operational classifications may be introduced only as
approved ERP classifications and shall not be misrepresented as Bye-Law
categories.

---

## FIN-BR-018 — Fund Is Not Necessarily Organization

**Classification:** ERP-FROZEN

A Fund shall not be assumed to belong one-to-one to an Organization.

A Financial Scope may contain multiple Funds.

---

# 6. Restricted Funds

## FIN-BR-019 — Specific-Purpose Restriction

**Classification:** BYE-LAW

Any funds raised or donations received for a specific purpose shall be
spent and utilized only for that particular purpose.

Source: F[c](iv), MS-7(iii)(j)

---

## FIN-BR-020 — Restricted Fund Identification

**Classification:** ERP-FROZEN

A restricted/purpose-specific financial activity shall carry an explicit
restriction or purpose classification.

The system shall not treat such money as unrestricted merely because it
is stored in the common Finance transaction model.

---

## FIN-BR-021 — Utilization Enforcement

**Classification:** ERP-FROZEN

The Finance system shall validate utilization against the applicable
restriction before an expense/payment is approved.

The enforcement mechanism shall operate through:

```
Fund / Financial Category
        |
Purpose / Restriction
        |
Expense / Payment
```

The exact database constraint versus application/service enforcement is a
Table/API implementation decision.

---

## FIN-BR-022 — Publication Income Separation

**Classification:** BYE-LAW

Publication proceeds of the Kendra Sangha shall be shown in a separate
account and used only for "Satsikshya Bistar" in consultation with the
Parichalak.

Source: F[A](vi)

The Finance system shall preserve this separate financial identity.

---

# 7. Sinking Fund

## FIN-BR-023 — Sakha-Specific Sinking Fund

**Classification:** BYE-LAW

Special Pranamis from Sakha Sanghas may establish a Sinking Fund in the
name of the respective Sakha Sangha under the control of the Kendra
Sangha.

Source: F[A](iii)

Therefore the Sinking Fund shall preserve:

```
Sinking Fund
    |
Respective Sakha (identity)
    |
Controlled by Kendra Sangha
```

---

## FIN-BR-024 — Sinking Fund Identity

**Classification:** ERP-FROZEN

Each Sakha-specific Sinking Fund shall remain separately identifiable.

The ERP shall not merge all Sakha Sinking Fund balances into one
undifferentiated balance.

---

## FIN-BR-025 — Kendra Control of Sinking Fund

**Classification:** BYE-LAW

The Sinking Fund associated with a respective Sakha remains under the
control of the Kendra Sangha.

Source: F[A](iii)

---

## FIN-BR-026 — Sinking Fund Expenditure and Reimbursement

**Classification:** BYE-LAW

Where the Kendra Sangha temporarily takes over Seva/Puja in a
Sakha/Asana Mandir and expenditure is incurred from the Sinking Fund,
the expenditure shall subsequently be reimbursed by the Sakha Sangha.

The Finance model shall therefore be capable of preserving:

```
Sinking Fund
     |
Kendra expenditure
     |
Reason / beneficiary Sakha
     |
Reimbursement obligation
     |
Subsequent reimbursement
```

**Implementation note (owner request 2026-11-24).** Built as `api/services/finance_sinking.py` + `api/routers/finance_sinking.py` (`/finance/sinking-reimbursements`), tables `finance_sinking_reimbursement` and `finance_sinking_reimbursement_entry`:

- *Kendra expenditure* is an ordinary EXPENSE entry from the Sakha's Sinking Fund (the Bye-Law disbursement controls for Kendra money already apply to it).
- *Reason / beneficiary Sakha*: registering a POSTED / SETTLED Sinking Fund expense as a take-over expenditure records the reason (required) and the Governing Body resolution (optional); the beneficiary Sakha is the one the fund names (FIN-BR-023/024), so it is not stored twice. A Sakha spending from its own fund owes nothing.
- *Reimbursement obligation*: the Sakha owes the expenditure's amount, fixed at registration; reference `SRB<n>`.
- *Subsequent reimbursement*: the Sakha's payments are ordinary income entries in the same fund (head `SINKING_REIMBURSEMENT`), linked to the obligation; part payments are allowed; they count once POSTED / SETTLED and what is still in progress is reserved so no more than is owed can be recorded. What has been reimbursed and the status (OPEN / PARTLY_REIMBURSED / REIMBURSED) are worked out from the books, never stored.
- *Sakha by Sakha*: the Kendra's page adds the dues up per Sakha (registered, reimbursed, still owed, spent but not registered yet), and every entry on a Sinking Fund names its Sakha - the expense form asks for it.
- Nothing beyond the Bye-Law is invented: no interest, no waiver, no due date ("subsequently").

---

# 8. Statutory Financial Flows

## FIN-BR-027 — Annual Pranamis from Sakha Sanghas

**Classification:** BYE-LAW

The Kendra Sangha's funds include annual Pranamis of all kinds from all
Sakha Sanghas including Mahila Sanghas.

Source: F[A](ii)

The Finance model shall support a traceable financial flow between the
contributing organizational context and Kendra financial records.

---

## FIN-BR-028 — Kendra-to-Mahila Financial Flow

**Classification:** BYE-LAW

The Mahila Bye-Laws recognize grants received from the Kendra Sangha as
one of its fund sources.

Source: MS-7(i)(d)

The Finance model shall support an authorized Kendra-to-Mahila financial
flow.

---

## FIN-BR-029 — Donations to Saraswata Matha / Guru Dhama

**Classification:** BYE-LAW

The Kendra Governing Body may sanction donations from Kendra funds to the
Saraswata Matha and Guru Dhama for specific purposes by following the
prescribed procedures.

Source: F[c](v)

Such a transaction shall preserve:

- Source financial scope
- Source fund
- Recipient
- Purpose
- Authorization
- Amount
- Financial Year
- Audit trail

---

## FIN-BR-030 — No Invented Transfer Types

**Classification:** ERP-FROZEN

The ERP shall not introduce statutory transfer types that are not
supported by the authoritative sources.

Operational transfers may exist where separately approved as ERP
functionality.

---

# 9. Receipt Model

## FIN-BR-031 — Receipt as Financial Evidence

**Classification:** ERP-FROZEN

A receipt shall represent evidence of an income/receipt transaction where
a receipt is required.

Receipt information shall remain traceable to its underlying financial
transaction.

---

## FIN-BR-032 — Receipt Is Not the Transaction

**Classification:** ERP-FROZEN

A receipt shall not replace the authoritative financial transaction.

Conceptually:

```
Financial Transaction
        |
Receipt / Evidence
```

A receipt may contain presentation/numbering information while the
transaction contains the financial fact.

---

## FIN-BR-033 — Receipt History

**Classification:** ERP-FROZEN

Issued receipts shall not be physically deleted.

Cancellation/correction shall preserve historical traceability.

---

## FIN-BR-034 — Receipt Numbering

**Classification:** PENDING

The exact receipt-number generation scheme is not frozen.

---

# 10. Payment Model

## FIN-BR-035 — Payment as Settlement Evidence

**Classification:** ERP-FROZEN

A Payment shall represent settlement/evidence associated with an
expense or outgoing financial transaction where required.

Conceptually:

```
Financial Transaction
        |
Payment / Evidence
```

---

## FIN-BR-036 — Payment Is Not Independent Financial Fact

**Classification:** ERP-FROZEN

A payment record shall not become a second authoritative representation
of the same financial transaction.

---

## FIN-BR-037 — Payment History

**Classification:** ERP-FROZEN

Completed payments shall not be physically deleted.

Corrections shall preserve historical traceability.

---

# 11. Financial Authorization

## FIN-BR-038 — Common RBAC

**Classification:** CROSS-MODULE

Finance shall use the common Authentication and Administration/RBAC
architecture.

Finance shall not create independent:

- Users
- Roles
- Permissions
- Organizational scopes

---

## FIN-BR-039 — Kendra Treasurer Authority

**Classification:** BYE-LAW

The Kendra Treasurer is responsible for the Kendra Sangha funds and for
maintaining proper cash and bank accounts covering receipts and
disbursements.

---

## FIN-BR-040 — Kendra Disbursement Authorization

**Classification:** BYE-LAW

The Kendra Treasurer may disburse funds only on the written orders of the
President for execution of a scheme approved by the Governing Body.

Therefore the Kendra Finance workflow must preserve the distinction
between:

```
Scheme approval (Governing Body)
      |
President's written order
      |
Treasurer disbursement
```

The ERP shall not collapse these into a single generic approval.

**Implementation (2026-11-10, committed since):** `finance_disbursement_authority` +
`api/services/finance_authority.py`. For a payment, or a transfer out, of a
Kendra scope the three steps are three recorded facts — the Governing Body
resolution/scheme and permitted purpose, the President's written order, and
the Treasurer's disbursement — never one approval. The resolution is a typed
reference (no lookup against the Governance module yet). Other levels are not
bound (FIN-BR-044).

---

## FIN-BR-041 — Kendra Annual Budget

**Classification:** BYE-LAW

The Kendra Governing Body shall pass an annual budget considering
anticipated income and expenditure.

The draft budget or financially consequential resolution shall be
referred to the Advisory Board for its considered views before final
Governing Body consideration.

**Implementation (2026-11-22, owner request).** `api/services/finance_budget.py`, `api/routers/finance_budget.py`, tables
`finance_budget` + `finance_budget_line`. One budget per Kendra per financial year, moving through four recorded facts that cannot be
skipped or reordered - DRAFT, REFERRED (date sent to the Advisory Board), VIEWS_RECEIVED (the Advisory Board's reference, date and
what it said) and PASSED (the Governing Body's resolution reference and date). Choices made where the Bye-Law is silent, each open
to the owner: the Advisory Board's views must be on file before the budget can pass but are *views, not a veto* ("considered views");
a budget can go back to draft until it has passed; a passed budget is final (a later change would be a new resolution, not modelled);
the budget guides and never blocks - spending above a line, or on a head with no line, is only flagged; the facts are recorded by
a Kendra finance user, with the references as the evidence, not by seat. Referring and the Advisory Board's reply each FILE A LETTER in the Correspondence
register automatically (owner request 2026-11-22: Kendra -> Advisory Board, then Advisory Board -> Kendra threaded as a reply), so the numbers are the register's own
and nobody types one. Not modelled: a "financially consequential resolution" other
than the annual budget, and a lookup of the resolution in the Governance module (the reference is free text).

---

## FIN-BR-042 — Mahila Financial Authority

**Classification:** BYE-LAW

The Mahila Governing Body shall maintain proper accounts of receipts,
including Pranamis, donations and grants, and disbursements on different
accounts, and shall prepare its annual budget estimate.

---

## FIN-BR-043 — Mahila Expenditure Support

**Classification:** BYE-LAW

Mahila expenditure shall be supported by the applicable Governing Body
resolution, and specific-purpose donations shall be used only for that
purpose.

Source: MS-7(iii)(i), MS-7(iii)(j)

---

## FIN-BR-044 — Other Organizational Levels

**Classification:** PENDING — **SUPERSEDED for approvals (owner 2026-12-10, on the owner's instruction)**

> **Status note (2026-12-10):** the approval matrix this rule left pending was decided and approved by the owner
> (2026-11-30, revised 2026-12-01) in SOL-FIN-006, `06_finance_approval_rules.md`: the approvers of an entry or a transfer at EVERY level
> are rows of data (Treasurer, then President / Secretary by level; the Bye-Law rows of the Kendra and the central Mahila Sangha locked).
> For the **approval matrix** this rule is therefore closed. It still stands, unchanged, for everything else it names: no annual budget
> steps, audit workflow or other procedure is invented for a level the Bye-Law does not cover (the annual budget and the annual audit are
> built only for the levels recorded in their own implementation notes). The original text is kept below.

The exact Finance authorization matrix for:

- Anchalika
- Zilla
- Sakha
- Special-event scopes
- Other financial scopes

shall be frozen only after the applicable authoritative rules and
approved organizational procedures are mapped.

No generic authority matrix shall be invented from the Kendra rules.

---

# 12. Financial Accounts

## FIN-BR-045 — Kendra Fund Accounts

**Classification:** BYE-LAW

Kendra funds are to be maintained in Post Office Savings Bank and/or
nationalized Commercial Bank accounts in the name of Nilachala Saraswata
Sangha, operated jointly by the Secretary and Treasurer.

Source: F[b]

**Implementation (2026-11-10):** joint operation is enforced as two signatures
by the persons CURRENTLY seated as Treasurer and Secretary of the Kendra
Governing Body (the Treasurer starts the disbursement, a different Secretary
countersigns before it can be COMPLETED). The ERP does not model the bank
mandate itself (FIN-BR-047 stays PENDING) and cannot verify that an account is
a Post Office / nationalised-bank account in the Sangha's name.

---

## FIN-BR-046 — Mahila Fund Accounts

**Classification:** BYE-LAW

Mahila funds are to be maintained in the prescribed postal/state-bank
arrangement and operated jointly by the Treasurer and Secretary.

Source: MS-7(ii)

**Implementation (2026-11-10):** same two-signature control for the central
Mahila Sangha (`MAHILA_PARICHALANA_MANDALI` seats), plus the Governing Body
resolution (MS-7(iii)(i)), a permitted purpose and the Parichalak consultation
flag (MS-7(iii)(a)). No President's order is required for Mahila money.

---

## FIN-BR-047 — Bank Account Model

**Classification:** PENDING

The exact ERP bank-account model remains pending.

The ERP must not assume that one Organization has only one bank account.

---

# 13. Expense and Utilization

## FIN-BR-048 — Kendra Utilization

**Classification:** BYE-LAW

Kendra funds shall be utilized according to Governing Body decisions and
for the purposes permitted by the Bye-Laws.

Source: F[c](i), F[c](ii)

Permitted purposes include:

- Management of Kendra Sangha
- Nilachala Kutir
- Smruti Mandir at Puri
- Sikshya Kendra at Biratung
- Affiliated Sakha Sanghas
- Institutions run or sponsored by Kendra Sangha
- Pancha Yagna / Atithi Satkar at Sikshya Kendra

---

## FIN-BR-049 — Specific-Purpose Utilization

**Classification:** BYE-LAW

Funds raised or donations received for a specific purpose shall be spent
and utilized for that particular purpose only.

Source: F[c](iv)

---

## FIN-BR-050 — Mahila Utilization

**Classification:** BYE-LAW

Mahila funds may be used for the purposes specified in its Bye-Laws,
subject to the applicable consultation, resolution and purpose
requirements.

Source: MS-7(iii)

---

# 14. Financial History

## FIN-BR-051 — No Physical Deletion

**Classification:** ERP-FROZEN

Financial transactions shall not be physically deleted merely because:

- A Financial Scope becomes inactive
- An Organization changes status
- An Event closes
- A Fund becomes inactive
- A Financial Year closes

---

## FIN-BR-052 — Corrections

**Classification:** ERP-FROZEN

Financial corrections shall preserve historical traceability.

The exact reversal/adjustment mechanism remains a Table/API design
decision.

---

# 15. Financial Reporting

## FIN-BR-053 — Financial-Year Reporting

**Classification:** ERP-FROZEN

Financial reports shall default to Financial Year.

---

## FIN-BR-054 — Scope Reporting

**Classification:** ERP-FROZEN

Reports shall support financial-scope-level reporting.

---

## FIN-BR-055 — Fund Reporting

**Classification:** ERP-FROZEN

Restricted and specific-purpose financial activity shall remain
separately reportable.

---

## FIN-BR-056 — Event Reporting

**Classification:** ERP-FROZEN

Special-event Financial Scopes shall be separately reportable where such
a scope has been established.

---

# 16. Audit

## FIN-BR-057 — Common Audit Architecture

**Classification:** CROSS-MODULE

Finance shall use the common Audit Module.

Finance shall not create a separate audit framework.

---

## FIN-BR-058 — Financial Audit Support

**Classification:** BYE-LAW

Finance shall preserve sufficient records to support the required annual
audit and presentation of audited accounts.

The Kendra Bye-Laws provide for audited statements of accounts to be
placed before the General Body.

---

# 17. Mahila Finance

## FIN-BR-059 — Common Finance Infrastructure

**Classification:** ERP-FROZEN

Mahila financial activity shall use the common Finance Module.

A separate Mahila Finance application/subsystem shall not be created.

---

## FIN-BR-060 — Mahila Fund Sources

**Classification:** BYE-LAW

Mahila financial sources include:

- Pranamis of various categories
- Voluntary donations from devotees and patronisers
- Specific-purpose donations
- Government/Semi-Government/Non-Official grants including Kendra Sangha
- Miscellaneous contributions
- Landed-property and other earnings

Source: MS-7(i)(a) through MS-7(i)(g)

---

## FIN-BR-061 — Mahila Specific-Purpose Funds

**Classification:** BYE-LAW

Specific-purpose Mahila donations shall remain separately identifiable
and shall be utilized only for the stated purpose.

Source: MS-7(iii)(j)

---

# 18. Special Events

## FIN-BR-062 — Event Finance Uses Common Finance

**Classification:** ERP-FROZEN

A special event shall use the common Finance Module.

---

## FIN-BR-063 — Event Financial Scope

**Classification:** ERP-FROZEN

Where separately tracked finances are required, the event shall have a
Financial Scope.

---

## FIN-BR-064 — Event Does Not Create Financial Year

**Classification:** ERP-FROZEN

An event shall not create its own accounting year.

All event transactions remain Financial-Year based.

---

## FIN-BR-069 — Global Scope and Year Sub-Scope

**Classification:** OWNER RULE (owner 16-12-2026, with SOL-MOD21-006 §20.5; not Bye-Law)

A Sangha may hold a **global scope** that spans years (no financial year), for example "Rasa" of Ekamra Sakha. Under
it sits one **year sub-scope** per financial year, for example "Rasa 2026": it has a financial year, its parent is the
global scope, and it belongs to the same Sangha. The heads that collect for that year collect into the sub-scope.

1. A sub-scope's parent is a global scope (no year) of the same Sangha; a global scope has at most one live
   sub-scope per financial year.
2. An event names one year sub-scope (`financial_scope.event_pk`). Its money in is the POSTED / SETTLED income on the
   sub-scope's heads; its money spent is the POSTED / SETTLED expense entries recorded in the sub-scope (FIN-BR-063).
3. Scopes and sub-scopes are made by a finance administrator, as every scope is. An events admin picks an existing
   sub-scope when creating the event; after that only the organizer's Treasurer (by seat) or a finance administrator
   changes the link.
4. A year sub-scope belongs to its year: it does NOT carry forward to the next year when its year closes (the scope
   carry-forward moves only scopes without a parent). Next year's activity gets next year's sub-scope under the same
   global scope.
5. Every other rule is unchanged: the active year (FIN-BR-064, the current-year rules), approvals, receipts and the
   Sangha-by-Sangha year closing.
6. **Funds live in the year sub-scope (owner 19-12-2026):** a global scope - no financial year and no parent - holds
   no funds of its own; a fund is created in the sub-scope for its year. The one exception is the Sangha's own general
   ORGANIZATION scope, which keeps the everyday funds - and it too holds none once it has sub-scopes. A scope that
   already holds funds cannot take sub-scopes, and cannot lose its year. One rule:
   `finance_contribution.global_scope_fund_problem` (page copy `finScopeHoldsFunds` in `finance.js`). The Years & Scopes
   list shows each global scope with its year sub-scopes indented under it (folds away).

---

# 19. Transaction Integrity

## FIN-BR-065 — Financial Transaction Identity

**Classification:** ERP-FROZEN

Each financial transaction shall have a unique system identity.

---

## FIN-BR-066 — Financial Scope Required (duplicate of FIN-BR-006)

**Classification:** SUPERSEDED — duplicate, resolved 2026-10-15 (owner-confirmed)

This rule restated FIN-BR-006 verbatim. Retained here only so the rule ID is
never silently removed; the canonical rule is **FIN-BR-006 §3** — all citations
(including the NOT NULL constraint on `financial_scope_pk` in SOL-FIN-004
§10.7) now point there instead.

---

## FIN-BR-067 — Financial Year Required (duplicate of FIN-BR-003)

**Classification:** SUPERSEDED — duplicate, resolved 2026-10-15 (owner-confirmed)

This rule restated FIN-BR-003 verbatim. Retained here only so the rule ID is
never silently removed; the canonical rule is **FIN-BR-003 §2** — all citations
(including the NOT NULL constraint on `financial_year_pk` in SOL-FIN-004
§10.6) now point there instead.

---

## FIN-BR-068 — Classification Required

**Classification:** ERP-FROZEN

Every financial transaction shall have an approved financial
classification.

---

# 20. Pending Accounting Decisions

The following are intentionally NOT frozen by this document:

```
1.  Double-entry accounting
2.  General ledger
3.  Chart of accounts
4.  Journal structure
5.  Bank reconciliation
6.  Cash ledger design
7.  Opening balances
8.  Closing balances
9.  Tax/GST/TDS
10. Vendor management
11. Invoice management
12. Online payment gateway
13. Digital payment integration
14. Budget database model
15. Exact receipt numbering
16. Exact payment numbering
17. Exact transfer workflow
18. Exact inter-organization accounting treatment
19. Exact bank-account schema
20. Detailed financial closing workflow
```

These shall not be implemented as frozen requirements until separately
approved.

---

# 21. Resolved Design Decisions

The seven previously unresolved ERD decisions are now treated as follows:

| # | Decision | Result |
|---|----------|--------|
| 1 | Transaction model | ERP-FROZEN: unified financial transaction model |
| 2 | Fund model | ERP-FROZEN: controlled Fund entity/category |
| 3 | Receipt model | ERP-FROZEN: receipt evidence linked to transaction |
| 4 | Payment model | ERP-FROZEN: payment evidence linked to transaction |
| 5 | Restricted-fund enforcement | ERP-FROZEN: explicit restriction + utilization validation |
| 6 | Financial authorization | Partially frozen: Kendra/Mahila source-derived; other scopes PENDING |
| 7 | Sinking Fund | BYE-LAW + ERP-FROZEN: Sakha-specific, Kendra-controlled |

---

# 22. Historical Schema Proposal

The previously proposed Finance tables:

```
pranami
pranami_receipt
donation
grant
publication_income
sinking_fund
financial_year
```

are historical design material.

They shall not automatically become the physical schema.

The final table design shall be derived from these Business Rules and the
Finance ERD.

---

# 23. Status

```
DOCUMENT STATUS:
DRAFT — SOURCE ALIGNED

VERSION:
1.0.0

DOCUMENT ID:
SOL-FIN-003

BUSINESS RULES:
INITIAL RULE SET ESTABLISHED (FIN-BR-001 through FIN-BR-068)

PHYSICAL TABLE DESIGN:
FROZEN — see SOL-FIN-004

DDL:
NOT YET CREATED

API:
NOT YET DESIGNED

UI:
NOT YET DESIGNED
```

---

# End of Document


---

## Implementation note: the Sakha approval chain (owner decision 2026-11-17 - not frozen governance)

FIN-BR-044 left the authorization matrix of every level other than Kendra and the central Mahila Sangha PENDING. On 2026-11-17 the
project owner decided it for the **Sakha / Sakha Asana** (and nothing else, so the matrix of other levels stays pending):

1. every income or spend is booked under a finance head;
2. income on a pre-defined head (Parichaya Patra, Anumati Patra, monthly / annual Pranami ...) needs **no approval**;
3. every other entry: the **Treasurer approves first**, then the **President**; when no President is seated (and no acting President
   covers) the **Secretary** gives the second approval;
4. the Treasurer approves a **spend** alone up to an amount set **per head** (with a Sakha-wide default); above it, or where there is no
   limit, the President / Secretary approves as well;
5. every spend is supported by **bills** that add up to its amount; reimbursing a member who paid on the Sangha's behalf names the member;
6. the authority is the **seat held at that moment**; there is no override by permission or by the super administrator, and a vacant
   Treasurer seat blocks the entry until it is filled.

Built in `api/services/finance_approval.py` / `api/routers/finance_approval.py`; the approvals page of the Treasurer / President is the
member dashboard tab "Finance approvals". Not covered: payments and transfers (they keep the ordinary lifecycle), file upload for bills
(the app has none yet), the Treasurer recording an entry without an admin role, and the Kendra annual-budget / audit chains.

---

## Implementation note: the central Mahila Sangha's finance (owner decision 2026-12-09 - not frozen governance; no new FIN-BR numbers assigned)

FIN-BR-042 (accounts and an annual budget estimate), FIN-BR-043 (expenditure support), FIN-BR-046 (fund accounts) and FIN-BR-050 / 059-061 (utilisation, sources, specific-purpose funds)
were already modelled by the generic Finance engine plus the Bye-Law disbursement controls (`api/services/finance_authority.py`: resolution, a permitted purpose,
the Parichalak consulted, the Treasurer starts and a different Secretary countersigns). On 2026-12-09 the owner approved closing the remaining gaps for the
**central** Mahila Sangha only (a `MAHILA_SANGHA` whose parent is the Kendra); a local per-Sakha Mahila Sangha gets nothing new from this (FIN-BR-044 stays as it is for every other level):

1. **Who may use the Mahila Sangha's Finance - by seat.** Source: Mahila Bye-Law 6(viii) (the Treasurer keeps proper accounts of all receipts and disbursements),
   6(vi)(1) (the Secretary keeps all records and accounts), 6(ii)(d) (the Governing Body keeps the accounts), 7(ii) (funds operated jointly by the Treasurer and the Secretary).
   - The Mahila Governing Body's **Treasurer and Secretary** hold the finance-administrator role `NSS_ERP_MAHILA_FINANCE_ADMIN` while they hold the seat (view, record and configure;
     set up scopes and funds) - the same shape as the Kendra's. The role is also assignable.
   - Its **President and Joint Secretary** hold the view-only role `NSS_ERP_MAHILA_FINANCE_VIEWER` while they hold the seat.
   - Approvals stay with the seats named by the approval rule (Treasurer, then Secretary, SOL-FIN-006); no permission replaces a seat.
2. **Annual budget estimate** (6(ii)(e), FIN-BR-042). The Bye-Law says only that the Governing Body prepares it - there is no referral and no resolution step. It is therefore
   a **plain plan** exactly like a Sakha's: a planned amount per head against what is booked, every change audited, no steps invented.
3. **Annual audit** (clause 9, `REF-MS-9`). The accounts are audited every year by a qualified auditor; the report goes to the Governing Body for **final approval**, and only
   then does the **Secretary** place it before the **General Body**. Four recorded facts, never skipped or reordered, dates in that order and never in the future:
   APPOINTED -> REPORT_RECEIVED -> APPROVED (the Governing Body's own approval; there is no Advisory Board and no combined meeting, so no letter is filed) ->
   PLACED_BEFORE_GENERAL_BODY. Like the Kendra's audit, the financial year's status gates nothing. One audit per Sangha per year.
4. **Member Pranami.** A **female member** (the same derived rule that decides Mahila membership: gender FEMALE) may pay the central Mahila Sangha's online-payable Pranami
   heads, next to those of her own Sakha and of the Kendra; the money lands in the Mahila Sangha's receiving account. A member who is not female does not see them.

Not covered: the "State Bank of India / postal savings" rule of 7(ii) is not enforced (the ERP cannot see where an account is held; FIN-BR-047 stays pending); landed properties held
in the President's name (7(i)(g)) stay in Assets & Property; local Mahila Sanghas.
