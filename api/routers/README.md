# api/routers/

One FastAPI `APIRouter` per module, all included by `api/main.py`. **33 router modules, 463 endpoints**
(recounted 2026-12-14: 451 `@router.<verb>` decorators + 12 `add_api_route` routes; 415 / 32 on 2026-12-06 before Programmes & Events; a `@router.*` decorator grep alone undercounts by the 12 property/asset CRUD routes `assets_property.py::_register_entity_routes` adds with `add_api_route`). `governance.py`, `membership_change_request.py`, `correspondence.py`, `attendance.py`, `org_reparent.py` and `assets_property.py` are Tier 6 (released in v0.12.0); the eleven `finance*.py` routers are Tier 12 (on `develop`, not yet in a tagged release). Raw parameterized psycopg2 SQL, no ORM; response models live in
`api/schemas/`. See `api/README.md` for the per-endpoint tables.

| File | Prefix | Endpoints | Auth |
|------|--------|-----------|------|
| `bootstrap.py` | `/api/v1/bootstrap` | 4 | none |
| `foundation.py` | `/api/v1/foundation` | 34 (21 reads, 9 admin writes incl. add-only `POST /festivals` (`EVENT_MANAGE`), 4 member `propose` POSTs) | `FOUNDATION_VIEW` / `FOUNDATION_MANAGE` (festival-calendar writes: `FOUNDATION_CALENDAR_MANAGE`); `propose` endpoints: login only, active Sangha Sevi |
| `organization.py` | `/api/v1/organization` | 12 | `ORGANIZATION_VIEW` (incl. scope-filtered `/organizations/in-scope`); `/organizations/selectable` needs login only |
| `person.py` | `/api/v1/person` | 9 (list, detail, addresses GET/POST/PATCH/DELETE, search, search-selectable, `/{pk}/aadhaar` reveal) | `PERSON_VIEW` (list, search); login only (`/search-selectable`); self-or-`PERSON_VIEW` (detail, address reads; `aadhaar_last4`/`aadhaar_full_on_file` only for self or `PERSON_VIEW_SENSITIVE` in admin scope); address writes: self or `PERSON_MANAGE` in admin scope; `/{pk}/aadhaar` = `PERSON_VIEW_SENSITIVE` + admin scope, audited, per-user `AADHAAR_REVEAL_RATE_LIMIT` (GDR-011) |
| `family.py` | `/api/v1/family` | 16 | `get_current_user` + ownership checks; `FAMILY_VIEW`/`FAMILY_MANAGE` override |
| `membership.py` | `/api/v1/membership` | 9 | `MEMBERSHIP_VIEW` (list, search, darshak-summary); self-or-`MEMBERSHIP_VIEW` (per-member) |
| `auth.py` | `/api/v1/auth` | 10 | none for login/refresh/forgot/reset; JWT for the rest |
| `admin.py` | `/api/v1/admin` | 33 (incl. 4 `/credentials/members*` endpoints: list, timeline, issue, promote Darshak→Regular) | `require_any_permission(...)` per endpoint, plus scope checks |
| `registration.py` | `/api/v1/register` | 13 (incl. `/address-types`) | none (public) |
| `claim_approval.py` | `/api/v1/admin/claims` | 5 | `MEMBERSHIP_APPROVE` or `ADMIN_USER_MANAGE`, scope-filtered |
| `audit.py` | `/api/v1/audit` | 5 (`/change-log`, `/events`, `/events/facets`, `/events/{pk}`, `/live-change-markers`) | `AUDIT_VIEW` |
| `geo_approval.py` | `/api/v1/admin/geo-entries` | 4 | `FOUNDATION_MANAGE`, scope-filtered |
| `governance.py` | `/api/v1/governance` | 56 (bodies, body types, positions, assignments, acting assignments, elections, nominations, votes, results) | reads `GOVERNANCE_VIEW`/`GOVERNANCE_MANAGE`; writes `GOVERNANCE_MANAGE` + org scope; `/public/*`, `/elections/open-for-voting`, `/votes/self` need login only |
| `correspondence.py` | `/api/v1/correspondence` | 19 (adds dispatch, broadcast, member-facing my-applications / addressed-to-me / my-involvements, approval-steps) | `CORRESPONDENCE_VIEW` (reads) / `CORRESPONDENCE_MANAGE` (writes) + admin scope on `register_organization_pk` (`actor_scope_org_pks`/`require_org_in_scope`); status transitions per §6.2, reopen needs remarks; reference number from `next_correspondence_reference_number()` (needs the register org's `short_code`, else 422) |
| `attendance.py` | `/api/v1/attendance` | 26 (pujas, records, exceptions, reviews, watch-list, stats, + 4 event attendance: `/events/{pk}/register`, `/live`, `/marks`, `/member-lookup`) | `ATTENDANCE_VIEW` (reads, review actions) / `ATTENDANCE_MANAGE` (puja create, marking) + admin scope; review/exception authority is the live Secretary/President seat on the member's home Sakha governing body (`_require_review_authority`), `NSS_ERP_ADMIN` overrides |
| `events.py` | `/api/v1/events` | 43 (programme types, venues, events + lifecycle, days, sessions, registrations, markers, notices, member views; Programmes & Events, Module #21) | login + active Sangha Sevi for member views; `EVENT_VIEW`/`EVENT_MANAGE` + admin scope on the organizer; `EVENT_CONFIGURE` for programme types; rules in `api/services/event_service.py`; minutes/decisions code still names the removed `advisory_board_*` tables (SOL-GOV-006 not yet followed by the API) |
| `org_reparent.py` | `/api/v1/org-reparent` | 4 (list, detail, decide, cancel) | `get_current_user` only; deciding a step needs the LIVE office seat (`api/services/seat_service.py`, incl. acting cover) — no permission or `NSS_ERP_ADMIN` override. Requests are created by `PATCH /admin/organizations/{pk}` (HTTP 202) via `api/services/org_reparent_service.py` |
| `guide.py` | `/api/v1/guide` | 1 (`GET ''`) | login only (`get_current_user`); the server filters the in-app User Guide (`guide_topic`/`guide_step`/`guide_faq`, `database/ddl/15_guide/`): MEMBER rows for everyone, ADMIN rows only for topics whose `permission_code` the caller holds; page `frontend/guide.html` served at `/guide` |
| `live.py` | `/api/v1/live` | 1 (`GET /changes`) | login only (`get_current_user`); per-user `LIVE_CHANGES_RATE_LIMIT`; whitelisted table names + change numbers only (`LIVE_FEED_TABLES`), no data/ids |
| `assets_property.py` | `/api/v1/assets-property` | 26 (properties 6, assets 6, custodianship 3, maintenance 4, documents 3, property-only statutory records 4) | `ASSET_VIEW` (reads) / `ASSET_MANAGE` (writes) + admin scope on the record's EFFECTIVE custodian organization (active, or — for a DISPOSED/RETIRED record, whose custody the terminal transition ENDs in the same transaction — the last one; `_effective_custodian_join()`; GDR-010 §2F) (`actor_scope_org_pks`/`require_org_in_scope`); record with no effective custodian = global authority only; transfer needs scope over BOTH organizations; custodian must be a PHYSICAL organization (Sakha incl. Asana, Patha Chakra, Kendra, Nilachala Kutira, Smruti Mandira; owner rule 2026-11-02, GDR-010 §2C) — 422 otherwise; `ASSET_MANAGE` is held by ADMIN/KENDRA/SAKHA/PATHA_CHAKRA admins only (Anchalika/Zilla admins, Auditor, Report Viewer are view-only; the Mahila admin has none); optional informational `belongs_to_organization_pk` (any active organization, GDR-010 §2D; list filter of the same name, never widens scope); optional informational `acquisition_method_code` (master data `ACQUISITION_METHOD`, GDR-010 §2E; list filter of the same name); lists take `include_sub_organizations`; no member/public access |
| `membership_change_request.py` | `/api/v1/membership/change-requests` | 5 | `get_current_user`; Sakha Transfer / Apply for Darshak two-step release→accept workflow (MBR-048/049), scope-checked per Sakha |
| `membership_status.py` | `/api/v1/membership-status` | 6 | `get_current_user`; status change requests (ACTIVE/SUSPENDED/LAPSED/EXPELLED/DECEASED) filed by a Governing Body member or an admin in scope, decided by seat (`api/services/membership_status_service.py`) |
| `finance.py` | `/api/v1/finance` | 31 (years, scopes, funds, transactions + lifecycle `_STEPS`, receipts, payments, transfers, `/summary`, `/reference`, `/my-pranami`) | `FINANCE_VIEW`/`FINANCE_MANAGE`/`FINANCE_APPROVE` + admin scope on the scope's organization; `/my-pranami` login only (own records) |
| `finance_setup.py` | `/api/v1/finance` | 17 (receiving accounts, finance heads, contributions, events) | `FINANCE_VIEW` / `FINANCE_CONFIGURE` + scope |
| `finance_upi.py` | `/api/v1/finance` | 15 (payment requests, gateway webhook, member `my-pranami/*` pay / pay-multiple) | `FINANCE_*` + scope; member pay endpoints login only; webhook is signature-checked |
| `finance_authority.py` | `/api/v1/finance` | 6 (Bye-Law disbursement authority + countersign) | live governing-body seats (`api/services/finance_authority.py`), no permission override |
| `finance_approval.py` | `/api/v1/finance` | 13 (approval policy, bills, entry approve/reject + `/my-approvals`, transfer approval + `/my-transfer-approvals`) | login only; authority = the live seat resolved from the approval rules |
| `finance_approval_rules.py` | `/api/v1/finance` | 10 (`/approval-rules[/types\|/defaults]`, `/approval-rule-changes[...]`, `/my-rule-approvals`) | reads `FINANCE_VIEW` + scope; proposing = organization President (seat) or its admin, approving = President seat (`finance_rule_change.py`); the `/my-*` and decide endpoints are login only |
| `finance_receipt_pdf.py` | `/api/v1/finance` | 3 (PDF receipts, payment summary) | member's own receipt login only; admin receipt `FINANCE_VIEW` + scope |
| `finance_budget.py` | `/api/v1/finance` | 10 (annual budgets, Kendra steps + Sakha plans) | `FINANCE_VIEW`/`FINANCE_MANAGE` + scope |
| `finance_sinking.py` | `/api/v1/finance` | 7 (Sinking Fund reimbursement) | `FINANCE_VIEW`/`FINANCE_MANAGE` + scope, Kendra side only |
| `finance_closing.py` | `/api/v1/finance` | 2 (`/years/{pk}/closings` GET/POST) | `FINANCE_MANAGE` + scope + finance administrator |
| `finance_audit.py` | `/api/v1/finance` | 8 (annual audit: Kendra Section G, central Mahila Sangha clause 9) | `FINANCE_VIEW`/`FINANCE_MANAGE` + scope on the Kendra or the central Mahila Sangha |

## Non-obvious wiring

- **Read vs write pool.** `get_connection` (`nss_db_backend`, SELECT-only) for reads;
  `get_write_connection` (`nss_db_writer`, commit on success / rollback on exception) for any
  mutation and for `POST /auth/login`. Pure `GET`s under `admin`/`claim_approval`/`audit`/
  `register` use the read pool.
- **Two auth styles.** Blanket `require_permission(...)` (Foundation, Organization, list/search
  endpoints) versus ownership (`family.py`'s `_require_family_view/_manage/_head`; `person.py`/
  `membership.py` via `helpers.require_self_or_permission()`). Do not collapse them: ordinary
  members hold no role/permission and reach their own data only through the ownership path.
- **Cross-router reuse.** `registration.py` imports `fetch_countries`/`fetch_states`/
  `fetch_districts`/`fetch_postal_codes`/`fetch_master_data` from `foundation.py` and
  `fetch_organizations` from `organization.py`, so the public and permission-gated endpoints
  share one query.
- **Shared SQL** lives in `api/helpers.py` (`ORGANIZATION_ADDRESS_JOINS_SQL`, `PERSON_MASTER_DATA_JOINS_SQL`, `MEMBER_JOINS_SQL`,
  `USER_ACCOUNT_MEMBERSHIP_JOINS_SQL`) and the FAM-036 CTE in `api/services/family_majority.py` — splice these, do not copy them.
- **Scope vs permission (`admin.py`).** Holding `ORGANIZATION_MANAGE`/`ADMIN_USER_MANAGE` does not
  grant global reach; only `UserContext.is_super_admin()` (`NSS_ERP_ADMIN`) does. Everyone else is
  checked against their `admin_scope` subtree (`rbac_service.require_org_in_scope()` etc.).
- **Every write calls `helpers.log_audit()`** (writes `nss.system_event_log`) after the business
  SQL; the DB `fn_audit_trigger()` independently writes a second, generic row.
- Several module docstrings here are stale — see "Known gaps" in `api/README.md`.
