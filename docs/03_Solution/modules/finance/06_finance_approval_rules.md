# NSS ERP — Finance Approval Rules

**Document ID:** SOL-FIN-006
**Status:** APPROVED by the project owner (first approved 2026-11-30; revised and re-approved 2026-12-01, on the owner's instruction). Not yet frozen. **Revised 2026-12-01 (owner):** every module decides only its own matters, so Finance no longer keeps a list of seats that stand in for an empty seat - Governance decides that (section 2A). Database, API and UI work follow the build order in section 12.
**Module:** Finance
**Date:** 2026-11-30 (revised 2026-12-01)
**Supersedes:** FIN-BR-044 "Other Organizational Levels" (PENDING) — this document decides the matrix for every level. The Sakha chain decided on 2026-11-17 and the 2026-11-27 transfer / payment decisions become rows of the table below.

**Authority convention (project rule):** where a Bye-Law sets the steps, the Bye-Law applies. Where it is silent, the ERP's own rule applies. Every rule is labelled:

| Label | Meaning |
|-------|---------|
| **SOURCE-DERIVED** | Directly in the Bye-Law (clause given) |
| **INTERPRETATION** | The Bye-Law's words read for the ERP; flagged so the owner can overrule |
| **OWNER RULE** | Decided by the project owner where the Bye-Law is silent |

---

## 1. What this covers

Who must approve a finance record before it takes effect, at every organizational level, for three kinds of record: **entry** (income / expense), **payment** and **transfer**. It does NOT change the Bye-Law disbursement controls for the Kendra and the central Mahila Sangha (Governing Body resolution, the President's written order, the Treasurer's disbursement, the Secretary's countersignature — FIN-BR-040, 042, 043), which stay as built and run AFTER the entry approval.

## 2. Rules are data, not code (FIN-AR-001, OWNER RULE)

The approval steps are rows in a rules table, not text in the program. A row says: for this level (default) or this organization (its own change) and record kind, step N is taken by this seat of this Governing Body. A new level, a new seat or a changed order is a new or edited row; no code change. Each row records its source (SOURCE-DERIVED with the clause, or OWNER RULE).

Rows whose source is SOURCE-DERIVED are **locked**: nobody can edit them in the application (By-Law Supremacy).

## 2A. Each module decides only its own matters (FIN-AR-010, OWNER RULE, owner 2026-12-01)

Finance decides only the **financial** part of an approval: which seats approve, in what order, and whether the first may approve alone inside the Treasurer's limit. Everything about the seats belongs to **Governance** and is read from there, never copied or re-decided in Finance:

- which **posts** a body has (a Sakha's Governing Body: President, Secretary, Treasurer; the Kendra's has more) - the seat dropdowns offer only those posts;
- **who sits** in a seat now - shown beside the seat ("President — name", "Treasurer — vacant");
- who has been **named to act on behalf** of an absent or vacant seat (Governance's "act on my behalf" delegation, and the admin-named acting person for a vacant seat, which the nominee accepts). That person is the approver for the seat, recorded as acting on behalf.

Finance keeps **no** list of stand-in seats. If nobody sits in a step's seat and nobody has been named to act for it, the step waits until Governance fills it. This withdraws the cover-seat lists of the 2026-11-30 version (the Secretary covering a vacant President seat, the Assistant Secretary and Joint Secretary at the Kendra and Mahila Sangha, the Secretary or President covering a missing Treasurer at the other levels): in each case the answer is now a person named in Governance.

## 3. The starting matrix

| Level | Step 1 | Step 2 | Source |
|-------|--------|--------|--------|
| Sakha, Sakha Asana | Treasurer (may approve alone inside the Treasurer's limit) | President | OWNER RULE (2026-11-17, 2026-11-30) |
| Kendra | Treasurer | Secretary | Treasurer + Secretary jointly operate the funds, F[b] (SOURCE-DERIVED, locked) |
| Central Mahila Sangha | Treasurer | Secretary | Treasurer + Secretary jointly operate the funds, 7(ii) (SOURCE-DERIVED, locked) |
| Anchalika, Zilla, Patha Chakra, Sevak Sangha and any other level with a Governing Body | Treasurer | President | OWNER RULE (the Bye-Law is silent; owner 2026-11-30) |

The same matrix applies to entries and transfers; payments follow their expense's approval (FIN-AR-006). An empty seat is never covered by another seat listed here: see section 2A.

## 4. How an approver is chosen (FIN-AR-002, OWNER RULE)

1. The person Governance says sits in the step's seat now, or acts in it on someone's behalf (the acting person comes first).
2. If nobody does, the step is **blocked** until Governance fills the seat or names someone. Nothing overrides this: not a permission, not the super administrator, and not another seat's holder.

The seat is read at the moment of deciding, so a person seated or named later takes the step automatically. This applies to the Treasurer seat at every level (FIN-AR-003): the Bye-Law names no stand-in for the Treasurer (C(i)(7), 6(viii)).

## 5. One person in both seats (FIN-AR-004, OWNER RULE)

When one person sits (or acts on behalf) in both the step-1 and step-2 seats, for example Treasurer and Secretary of the Kendra, one approval counts for both steps. This applies at every level.

## 6. Treasurer alone inside the limit (FIN-AR-005, OWNER RULE)

Where a level uses it, the Treasurer alone approves a spend (entry or transfer) up to the Sakha's default Treasurer limit, or the head's own limit for an entry. With no limit, both steps are needed. This stays as built for the Sakha; the Bye-Law levels (Kendra, central Mahila) do not use a Treasurer-alone limit, because the Bye-Law requires the joint operation of Treasurer and Secretary.

## 7. Payments follow the expense (FIN-AR-006, OWNER RULE)

A payment has no approval steps of its own. If it is for more than the approved entry, or for a different person than the entry names, the Treasurer must record a note saying why; without it the payment is refused. At the Kendra and central Mahila Sangha the Bye-Law disbursement controls still apply to the payment.

*Confirmed by the owner 2026-12-10* (asked whether a payment should get approval steps of its own: "no, as it is card based now" - the payment is evidence on an entry that was already approved). Nothing more is to be built for it.

## 8. Transfers (FIN-AR-007, OWNER RULE)

A transfer is approved by the SENDING organization's seats. The receiving organization takes no part.

## 9. Who may change the rules (FIN-AR-008, OWNER RULE, owner 2026-11-30)

- Rules belong to an **individual organization**. Every organization starts with the default rows of its level (section 3) and uses them until it changes them. A change by an organization applies to **that organization only**, never to other organizations of the same level.
- A change is proposed by the **President of that organization** or the **administrator of that organization**, and takes effect only with the **approval of that organization's President**. A President who proposes a change has given that approval.
- Every proposal, approval and change is audited. The previous version of a row is kept; nothing is overwritten.
- SOURCE-DERIVED rows cannot be changed by any organization (By-Law Supremacy). An INTERPRETATION row can be changed only with the owner's decision recorded against the row.
- An organization's own rows may not change a Bye-Law row, must keep the Treasurer as the first step, must give each step a different seat, and may name only posts the Governing Body really has (asked of Governance).

## 10. Level defaults (FIN-AR-009, OWNER RULE, owner 2026-11-30)

The default rows of a level (section 3) apply to **each** organization of that level. The system delivers the first version of the defaults when the database is built (a seed: starting data loaded by the build, as for positions and roles); after that the defaults can be changed **in the application**.

- A change to a level default is proposed by the **NSS ERP Administrator** and takes effect only with the approval of the **Kendra President**. Every proposal, approval and change is audited and the old version is kept.
- A default change reaches every organization of that level that has **not** made its own change (section 9). It never overwrites an organization's own rows.
- SOURCE-DERIVED rows are locked here too (section 9).
- A build never replaces a default that has been changed in the application: the seed only fills defaults that do not exist yet.

**Confirmed by the owner 2026-11-30:** (a) the NSS ERP Administrator proposes and the Kendra President approves a default change; (b) an organization's own change stays in force when a default changes.

## 11. Not changed by this document

The Bye-Law disbursement controls; the Kendra annual budget (FIN-BR-041) and annual audit (Section G); the Sakha's income on a head flagged "no approval needed"; reading a person's own receipts.

## 12. Build order once approved

1. This document frozen. 2. Database: the rules table, the proposal table, seed rows from section 3. 3. API: the approval service reads the rules instead of the built-in Sakha chain; endpoints to propose and approve a change. 4. UI: view and edit the rules; a page for approvals. 5. Tests for every row of the matrix, vacancy, acting on behalf, one-person-two-seats, the lock on SOURCE-DERIVED rows, and the change approval.

**Where it stands (2026-12-01; committed in `375d7c5` on `develop`, 2026-12-02 check).** Steps 2-4 are written and unit-tested without a database; nothing has run against the project database or in a browser, and a full database rebuild is needed first (the two approval-step tables changed their CHECKs).
- Database: `ddl/14_finance/28_` (transfer approval steps), `29_` (rules: seat, body type, order, the alone-within-limit flag, source, lock, version), `30_` (proposed changes), `seed/12_finance/08_finance_approval_rule_seed.sql` (the starting matrix; all-or-nothing per type and kind). There is no table of stand-in seats (section 2A).
- API: `api/services/finance_rules.py` (reads the rules, asks Governance who sits or acts in a seat), `finance_approval.py` (entries and transfers decided by the rule, one person in both seats approves once), `finance_rule_change.py` + `routers/finance_approval_rules.py` (proposals, the Bye-Law locks, approval by the President's seat), transfer approval endpoints, the payment note. Governance supplies: the posts of a body (`governance.body_type_posts`), the holder of a seat and the person named to act on its behalf (`seat_service.live_seat_holder`).
- UI: admin console tab "Approval Rules" (`finance-rules.js`): seats are offered from the body's own posts, each with who sits there now; the member dashboard's "Finance approvals" tab lists entries, transfers and proposed rule changes.
- Open: the Mahila Sangha under a Sakha (a local Mahila Sangha) has no creation path yet, so it uses no rule; a level whose Governing Body has no Treasurer seat yet waits until Governance seats or names one.
