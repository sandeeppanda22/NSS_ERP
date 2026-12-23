# NSS ERP — API Contract Reference

---

## Document Metadata

| Item | Value |
|---|---|
| Document Name | API Contract Reference |
| Document ID | SOL-API-001 |
| Domain | Cross-Module |
| Repository Path | docs/03_Solution/api/API_CONTRACT.md |
| Version | 1.1.0 |
| Status | Draft |
| Authority | NSS ERP Architecture |
| Effective Date | TBD |

---

# 1. Overview

The NSS ERP exposes a REST API (FastAPI, raw `psycopg2`, no ORM) of **463 endpoints** across 33 router modules (recounted 2026-12-14: 451 `@router.<verb>` decorators in `api/routers/*.py` + the 12 `add_api_route` routes of `assets_property.py`; 415 / 32 on 2026-12-06 and 413 / 31 at `375d7c5`, 2026-12-02, before Programmes & Events; a `@router.*` decorator grep undercounts by the 12 `add_api_route` CRUD routes of `assets_property.py`; 252 / 17 at the first Tier 6 merge). Tiers 0-4 were originally read-only and unauthenticated; **Tier 5
(released as v0.11.0)** added JWT authentication, RBAC, write endpoints, and gated almost everything:

- **Only the 4 Tier 0 `bootstrap.py` endpoints and the 13 `/api/v1/register` endpoints (public
  self-registration + its reference-data lookups) plus `POST /auth/login|refresh|forgot-password|
  reset-password` are reachable without a JWT.** Everything else needs
  `Authorization: Bearer <access token>`.
- Read endpoints connect as `nss_db_backend` (SELECT-only, `get_connection`); write endpoints
  connect as `nss_db_writer` (`get_write_connection`, SELECT + INSERT/UPDATE on every `nss` table,
  no DELETE/DDL).
- Authorization is one of three models, stated per endpoint below: a blanket
  `require_permission("X")`/`require_any_permission(...)` gate; an **ownership** check
  (the caller reaches their own record — `family.py`'s `family_relationship`/`family_admin`
  rows, or "self or permission" on Person/Membership sub-resources); or plain
  `get_current_user` (any valid JWT).
- Every `nss.*` INSERT/UPDATE/DELETE is additionally captured by a DB-level audit trigger into
  `nss.system_event_log`; `field_change_log` is readable only through `GET /api/v1/audit/change-log`.

**Tier 6 (on `feature/tier6-governance`, not yet merged or released)** adds `governance.py` (56
endpoints, section 12c), `membership_change_request.py` (5, section 8b), `correspondence.py`
(19, section 12d), four admin credential endpoints (the `T6` rows in section 12) and
`membership.py`'s `GET /directory`. It also adds `attendance.py` (22, section 12e; 21 + `GET /my-family`) and `org_reparent.py` (4, section 12f; the latter and the 2026-10-30/31 person-address / `/register/address-types` additions are committed on `feature/tier6-governance`).

Tier 5 endpoints (sections 10-14) are summarized here only at table level — see the routers
(`api/routers/auth.py`, `admin.py`, `claim_approval.py`, `registration.py`, `audit.py`), their
module docstrings, and `docs/03_Solution/security/TIER5_SECURITY_AUDIT.md` for request/response
detail; no standalone Tier 5 contract document exists yet.

**Base URL:** `http://localhost:8001`

**API prefix:** `/api/v1/<module>`

**Content type:** `application/json`

---

# 2. Common Conventions

## 2.1 Pagination

All list endpoints **except Bootstrap's and Foundation's** (which return full, unpaginated
lists — Foundation's largest table is ~700 rows) support:

| Parameter | Type | Default | Constraint |
|---|---|---|---|
| `limit` | int | 100 | 1 ≤ limit ≤ 500 |
| `offset` | int | 0 | offset ≥ 0 |

- `limit=0` or `limit > 500` → `422 Unprocessable Entity`
- `offset=-1` → `422`
- `offset` beyond total rows → empty list `[]`, not error

**Envelope exception — Person and Membership list/search:** `GET /person/persons`,
`GET /person/search`, `GET /membership/members`, and `GET /membership/search`
do **not** return a bare array. They return `{persons|members: [...], total: N}`.
`total` is the true row count matching the filters, independent of the
`limit`/MAX_LIMIT cap on the array — the array alone cannot reveal whether more
rows exist beyond the page returned. Callers must compare `total` to
`len(persons|members)` to detect truncation. `/person/search` and
`/membership/search` additionally accept `limit`/`offset` like the list
endpoints (default 50, max 500) — previously they had a hardcoded `LIMIT 50`
with no way to page past it and no `total`.

## 2.2 Error Responses

| Status | Meaning |
|---|---|
| 200 / 201 | Success / created |
| 400 | Business-rule violation (Tier 5 write endpoints) |
| 401 | Missing, invalid or expired JWT (Tier 5) |
| 403 | Authenticated but lacks the required permission/ownership/admin scope (Tier 5) |
| 404 | Resource not found (valid UUID, no match) |
| 409 | Conflict — duplicate/unique violation (Tier 5 write endpoints) |
| 422 | Validation error (bad UUID, bad parameter) — `api/error_handlers.py` rewrites FastAPI/Pydantic and DB-integrity errors into human-readable messages |
| 429 | Rate limit exceeded |

**Sorting:** list endpoints on Person, Membership and Admin (users, claims, organizations)
accept optional `sort_by`/`sort_dir`, validated against a per-endpoint column whitelist
(`api/helpers.py`); an unknown `sort_by` returns `422`.

## 2.3 Audit Column Exclusion

No endpoint returns audit columns:

```text
created_at, updated_at, deleted_at,
created_by_sangha_sevi_pk, updated_by_sangha_sevi_pk, deleted_by_sangha_sevi_pk
```

## 2.4 Sensitive Data

- `aadhaar_encrypted` and `aadhaar_hash` are never returned.
- `aadhaar_last4` appears only in Person detail, not list/search.

## 2.5 UUID Path Parameters

All `{pk}` parameters expect a valid UUID v4. Malformed UUIDs return `422`.

---

# 3. Tier 0 — Bootstrap

**Router prefix:** `/api/v1/bootstrap`

| # | Method | Path | Description | Response Model |
|---|---|---|---|---|
| 1 | GET | `/health` | Database connectivity check | `HealthResponse` |
| 2 | GET | `/roles` | List RBAC roles | `list[RoleResponse]` |
| 3 | GET | `/permissions` | List RBAC permissions | `list[PermissionResponse]` |
| 4 | GET | `/roles/{role_pk}/permissions` | Permissions assigned to a role (404 if role not found) | `list[PermissionResponse]` |

**Auth:** none — the only fully unauthenticated router. `permission_master`/`role_permission`
are now seeded, so `/permissions` and `/roles/{pk}/permissions` return real rows.

---

# 4. Tier 1 — Foundation

**Router prefix:** `/api/v1/foundation` — 33 endpoints (see the Tier 5 write/extension rows below): reads gated by
`require_permission("FOUNDATION_VIEW")`, `nss_db_backend`), admin writes gated by
`require_permission("FOUNDATION_MANAGE")` (`nss_db_writer`, each logs via `log_audit()`), and four member `propose` endpoints gated by `get_current_user` only.
`field_change_log` is deliberately **not** exposed here (no `/foundation/change-log`).

| # | Method | Path | Filters | Description | Response Model |
|---|---|---|---|---|---|
| 5 | GET | `/categories` | — | List master categories | `list[CategoryResponse]` |
| 6 | GET | `/categories/{pk}` | — | Category detail | `CategoryResponse` |
| 7 | GET | `/master-data` | `category_code`, `category_pk`, `include_inactive` (switched-off values too; only with `FOUNDATION_MANAGE`) | List master data | `list[MasterDataResponse]` |
| 8 | GET | `/master-data/{pk}` | — | Master data detail | `MasterDataResponse` |
| 9 | GET | `/settings` | — | List system settings | `list[SettingResponse]` |
| 10 | GET | `/settings/{key}` | — | Setting by key | `SettingResponse` |
| 11 | GET | `/sequences` | — | List ID sequences | `list[SequenceResponse]` |
| 12 | GET | `/countries` | — | List countries | `list[CountryResponse]` |
| 13 | GET | `/countries/{pk}` | — | Country detail | `CountryResponse` |
| 14 | GET | `/states` | `country_pk` | List states | `list[StateResponse]` |
| 15 | GET | `/states/{pk}` | — | State detail | `StateResponse` |
| 16 | GET | `/districts` | `state_pk` | List districts | `list[DistrictResponse]` |
| 17 | GET | `/districts/{pk}` | — | District detail | `DistrictResponse` |
| 18 | GET | `/cities` | `district_pk` | List cities/villages | `list[CityVillageResponse]` |
| 19 | GET | `/postal-codes` | `state_pk`, `country_pk` | List postal codes | `list[PostalCodeResponse]` |
| 20 | GET | `/postal-code-mappings` | `postal_code_pk`, `city_village_pk` | List postal code mappings | `list[PostalCodeMappingResponse]` |
| 21 | GET | `/documents` | `document_type_code` | List document masters | `list[DocumentResponse]` |
| 47 | POST | `/master-data` | — | Add a master-data value (`FOUNDATION_MANAGE`, 201) | `MasterDataResponse` |
| 48 | PATCH | `/master-data/{pk}` | — | Edit a master-data value, or switch it off / on with `is_active` (`FOUNDATION_MANAGE`; soft: `deleted_at` is set / cleared; a switched-off value cannot be edited until switched on) | `MasterDataResponse` |
| 49 | POST | `/settings` | — | Add a system setting (`FOUNDATION_MANAGE`, 201) | `SettingResponse` |
| 50 | PATCH | `/settings/{key}` | — | Edit a system setting (`FOUNDATION_MANAGE`) | `SettingResponse` |
| 51 | POST | `/sequences` | — | Add an ID sequence (`FOUNDATION_MANAGE`, 201) | `SequenceResponse` |
| 52 | PATCH | `/sequences/{sequence_code}` | — | Edit an ID sequence (`FOUNDATION_MANAGE`) | `SequenceResponse` |
| 109 | GET | `/sakha-postal-codes` | `state_pk`, `district_pk`, `postal_code_pk` | Sakha-to-postal-code links (`FOUNDATION_VIEW`) | `list[SakhaPostalCodeResponse]` |
| 110 | GET | `/festivals` | — | Active festivals that can carry calendar dates (`FOUNDATION_VIEW`) | `list[FestivalMasterResponse]` |
| 111 | GET | `/festival-calendar-dates` | `festival_code`, `calendar_year` | Observed festival dates, newest year first (`FOUNDATION_VIEW`) | `list[FestivalCalendarDateResponse]` |
| 112 | POST | `/festival-calendar-dates` | — | Record a festival/year date (`FOUNDATION_CALENDAR_MANAGE`, NSS_ERP_ADMIN only, 201) | `FestivalCalendarDateResponse` |
| 113 | PATCH | `/festival-calendar-dates/{pk}` | — | Edit an observed date (`FOUNDATION_CALENDAR_MANAGE`) | `FestivalCalendarDateResponse` |
| 121 | GET | `/post-offices` | `postal_code_pk` (required) | Active APPROVED post offices under a PIN (`FOUNDATION_VIEW`) | `list[PostOfficeResponse]` |
| 122 | POST | `/districts/propose` | — | Member proposes an unseen district for a state; stored `entry_status='PENDING'` (`get_current_user`; caller must hold an active Sangha Sevi, else 403; 201) | `PendingDistrictResponse` |
| 123 | POST | `/postal-codes/propose` | — | Same, for a PIN (201) | pending-row response |
| 124 | POST | `/post-offices/propose` | — | Same, for a post office under a PIN (201) | pending-row response |
| 125 | POST | `/city-villages/propose` | — | Same, for a city/village (201) | pending-row response |

Endpoints 47-52, 109-113 and 121-125 are numbered out of sequence (after the Tier 4 numbering) for the same reason as
`/children-stats` below. See `docs/03_Solution/api/FOUNDATION_API_CONTRACT.md` §3.4.

---

# 5. Tier 2 — Organization

**Router prefix:** `/api/v1/organization` — all 8 endpoints gated by
`require_permission("ORGANIZATION_VIEW")`.

| # | Method | Path | Filters | Description | Response Model |
|---|---|---|---|---|---|
| 22 | GET | `/types` | — | List organization types | `list[OrganizationTypeResponse]` |
| 23 | GET | `/statuses` | — | List lifecycle statuses | `list[StatusResponse]` |
| 24 | GET | `/organizations` | `type_code`, `status_code`, `limit`, `offset` | List organizations | `list[OrganizationResponse]` |
| 25 | GET | `/organizations/{pk}` | — | Organization detail | `OrganizationResponse` |
| 26 | GET | `/organizations/{pk}/children` | — | Direct children of org | `list[OrganizationResponse]` |
| 27 | GET | `/hierarchy` | `limit`, `offset` | Recursive org tree | `list[OrganizationHierarchyNodeResponse]` |
| 43 | GET | `/organizations/{pk}/children-stats` | — | Per-direct-child family/member/person counts (dynamic Sakha majority rule, FAM-036) | `list[OrgChildStatsResponse]` |
| 114 | GET | `/organizations/selectable` | `type_code` (repeatable), `country_pk`, `state_pk`, `district_pk`, `postal_code_pk`, `limit`, `offset` | Member-facing active-org lookup for dropdowns; auth only, not `ORGANIZATION_VIEW` | `list[OrganizationResponse]` |
| — | GET | `/organizations/in-scope` | `search`, `type_code` (repeatable), `limit`, `offset` | Scope-filtered (`actor_scope_org_pks`) searchable org list for the admin Correspondence pickers (`ORGANIZATION_VIEW`) | `list[OrganizationResponse]` |
| 115 | GET | `/organizations/{pk}/wings` | — | Wing-body summary (member count per wing; only MAHILA_SANGHA reports a count) (`ORGANIZATION_VIEW`) | `OrgWingSummaryResponse` |
| 116 | GET | `/organizations/{pk}/wings/{wing_type_code}/members` | `limit`, `offset` | Wing roster across the subtree; 422 for KUMARI_SANGHA/SEVAK_SANGHA (`ORGANIZATION_VIEW`) | `WingMemberListResponse` |
| 53 | GET | `/organizations/{pk}/stats` | — | Whole-subtree totals for the org itself (`member_count`, `family_count`, `sakha_sanghas`, `mahila_sanghas`, `renewals_due`; member/family counts use the same FAM-036 majority rule as `/children-stats`); 403 if the org is outside the caller's admin scope (ADMIN-BR-076); backs the Org Dashboard | `OrgStatsResponse` |

**Note:** `/children-stats` (Tier 4, added on top of Family + Membership) is numbered out of
the original 22–27 sequence to avoid renumbering every endpoint added after Tier 2 in this
table; see `docs/03_Solution/api/ORGANIZATION_API_CONTRACT.md` §3.2.4 for the full contract.

---

# 6. Tier 3 — Person

**Router prefix:** `/api/v1/person`

| # | Method | Path | Filters | Description | Response Model |
|---|---|---|---|---|---|
| 28 | GET | `/persons` | `gender_code`, `marital_status_code`, `blood_group_code`, `limit`, `offset` | List persons (summary) | `PersonListResponse` (`{persons, total}`, see §2.1) |
| 29 | GET | `/persons/{pk}` | — | Person detail; `aadhaar_last4`/`aadhaar_full_on_file` null unless self or `PERSON_VIEW_SENSITIVE` in admin scope (GDR-011) | `PersonDetailResponse` |
| 30 | GET | `/persons/{pk}/addresses` | — | Person addresses | `list[PersonAddressResponse]` |
| 30a | POST | `/persons/{pk}/addresses` | — | Add an address (201); body `PersonAddressCreateRequest` | `PersonAddressResponse` |
| 30b | PATCH | `/persons/{pk}/addresses/{person_address_pk}` | — | Partial address update; body `PersonAddressUpdateRequest` | `PersonAddressResponse` |
| 30c | DELETE | `/persons/{pk}/addresses/{person_address_pk}` | — | Soft-delete an address | `MessageResponse` |
| 30d | GET | `/persons/{pk}/aadhaar` | — | **Aadhaar reveal (GDR-011, Proposed):** `PERSON_VIEW_SENSITIVE` + admin scope; decrypted 12 digits; 403 for the person themself and for everyone else; 404 `Full Aadhaar not on record`; 429 per-user (`AADHAAR_REVEAL_RATE_LIMIT`, default 10/min); 500 (no value) if decryption fails; audited as `VIEW_SENSITIVE` without the value | `PersonAadhaarResponse` (`{person_pk, aadhaar_number}`) |
| 120 | GET | `/search-selectable?q=` | `q` (min 2 chars, required), `limit` (default 50), `offset` | Same search as #31 but gated on authentication only, for the family-head add-member picker | `PersonListResponse` |
| 31 | GET | `/search?q=` | `q` (min 2 chars, required), `limit` (default 50), `offset` | Trigram + prefix search across name + ID + contact | `PersonListResponse` (`{persons, total}`, see §2.1) |

**Auth:** list (#28) and search (#31) require `require_permission("PERSON_VIEW")`; detail (#29)
and addresses (#30) use `get_current_user` plus an ownership check — the person themself or a
holder of `PERSON_VIEW`. A separate `PERSON_VIEW_SENSITIVE` permission is seeded but not wired to
any endpoint (Aadhaar masking is unconditional).

**Address writes (#30a-#30c):** `get_current_user` plus the person themself, or `PERSON_MANAGE`
within admin scope (ADMIN-BR-076). Geography FKs (`city_village_pk`, `postal_code_pk`,
`post_office_pk`) must be APPROVED, or PENDING and proposed by the address owner (registration
`submitted_by_person_pk`, or `submitted_by_sangha_sevi_pk` of one of their Sangha Sevi rows).
At most one active primary (`uq_person_primary_address`): the first address is auto-primary,
`is_primary=true` demotes the old primary, and the primary cannot be un-primaried or removed
(409) while other active addresses exist.

**Security notes:**

- Summary endpoints exclude `aadhaar_last4`, `aadhaar_encrypted`, `aadhaar_hash`
- Detail includes `aadhaar_last4` (masked in UI as `XXXX XXXX <last4>`)
- `aadhaar_encrypted` and `aadhaar_hash` are never exposed via API

---

# 7. Tier 4 — Family

**Router prefix:** `/api/v1/family` — 16 endpoints (7 original reads, 1 new read, 8 Tier 5
writes). **All use `get_current_user` plus an ownership model**, not a blanket permission: a
person reaches their own family through their `family_relationship`/`family_admin` row
(`_require_family_view`/`_require_family_manage`/`_require_family_head`), with
`FAMILY_VIEW`/`FAMILY_MANAGE` as the admin override for families the caller doesn't belong to;
`GET /families` (browse-all) requires `FAMILY_VIEW` outright. Writes use `get_write_connection`.

| # | Method | Path | Filters | Description | Response Model |
|---|---|---|---|---|---|
| 32 | GET | `/families` | `sakha_code`, `status_code`, `limit`, `offset` | List families | `list[FamilyGroupResponse]` |
| 33 | GET | `/families/{pk}` | — | Family detail | `FamilyGroupResponse` |
| 34 | GET | `/families/{pk}/members` | — | Current family members | `list[FamilyMemberResponse]` |
| 35 | GET | `/families/{pk}/head-history` | — | Family head history | `list[FamilyHeadHistoryResponse]` |
| 44 | GET | `/families/{pk}/graph` | `viewer_person_pk` (required) | Dynamic per-viewer relationship labels via BFS graph traversal over `family_link` (PARENT_OF/SPOUSE_OF edges) | `list[FamilyGraphMemberResponse]` |
| 45 | GET | `/families/{pk}/sakha-alignment` | — | FAM-036 majority-rule "effective Sakha" for the family, per-Sakha member counts, per-member mismatch flags | `FamilySakhaAlignmentResponse` |
| 46 | GET | `/person/{person_pk}/membership-summary` | — | Lightweight membership snapshot for a person (sangha_sevi_id, type/status, current Sakha, latest Parichaya/Anumati Patra); bridges family context to membership context; access: the person, a current relative, or `FAMILY_VIEW` | `PersonMembershipSummaryResponse` |

Tier 5 additions (numbered 55-63, see the continuation table at the end of this section):

| # | Method | Path | Rule | Description |
|---|---|---|---|---|
| 55 | GET | `/person/{person_pk}/families` | the person, a current relative, or `FAMILY_VIEW` | Families a person belongs to |
| 56 | POST | `/families` | any authenticated user | Create a family; caller becomes founding member + head (`SELF` relationship), `family_id` auto-generated |
| 57 | POST | `/families/{pk}/members` | head / family admin / `FAMILY_MANAGE` | Add a member |
| 58 | DELETE | `/families/{pk}/members` | head / family admin / `FAMILY_MANAGE` | Remove a member (FAM-048) |
| 59 | POST | `/families/{pk}/links` | head / family admin / `FAMILY_MANAGE` | Create `family_link` graph edges |
| 60 | GET | `/families/{pk}/admins` | family view rule | List `family_admin` rows |
| 61 | POST | `/families/{pk}/admins` | current head / `FAMILY_MANAGE` | Assign a Family Admin (FAM-046) |
| 62 | DELETE | `/families/{pk}/admins` | current head / `FAMILY_MANAGE` | Revoke a Family Admin (FAM-050) |
| 63 | POST | `/families/{pk}/transfer-head` | current head only | Transfer the head role |

**Note:** `/graph`, `/sakha-alignment`, and `/person/{pk}/membership-summary` are numbered
out of the original 32–35 sequence, following the same out-of-sequence numbering convention
used for Organization's `/children-stats` (§5) — added after Tier 4 Membership without
renumbering earlier endpoints.

**Notes:**

- Members endpoint returns only `is_current=TRUE` relationships
- Head history ordered by `effective_from DESC` (most recent first)
- Sub-resource endpoints return `404` if the parent family does not exist
- `/graph` returns `404` if the family does not exist; returns `[]` if the family has no
  `family_link` rows (no graph data) even though it has members
- `/graph`'s BFS traversal caps at `max_depth=6` (see `api/services/family_graph.py`); path
  patterns not in the `PATH_LABELS` lookup table degrade to a generic `"Relative"` label
  rather than erroring
- `/sakha-alignment`'s `is_aligned` is always `true` by construction — the family's
  "effective" Sakha is *defined* as the majority, so it cannot disagree with itself; per-member
  `is_home_sakha` is the field that actually flags a mismatch
- `/person/{pk}/membership-summary` returns an all-empty-fields `200` (not `404`) when the
  person has no `sangha_sevi` record — the person PK itself is not validated against `person`
- Anumati Patra is omitted from the membership summary when `membership_type_code == "ASSOCIATE"`
  (MBR-019A/B)

---

# 8. Tier 4 — Membership

**Router prefix:** `/api/v1/membership` — 8 endpoints. List (#36), search (#38) and
`darshak-summary` (#54) require `require_permission("MEMBERSHIP_VIEW")`; member detail (#37) and
the four per-member sub-resources (#39-#42) use `get_current_user` with a "self or
`MEMBERSHIP_VIEW`" ownership check (`require_self_or_permission()`), so a member can read their
own Member Dashboard data.

| # | Method | Path | Filters | Description | Response Model |
|---|---|---|---|---|---|
| 36 | GET | `/members` | `type_code`, `status_code`, `org_code`, `org_type_code`, `q`, `limit`, `offset`, `sort_by`, `sort_dir` | List members | `MemberListResponse` (`{members, total, status_counts}`, see §2.1; `status_counts` = one count per membership status under the same filters EXCEPT `status_code`, for the Member Directory tiles; `q` also matches a first / last-name prefix) |
| 37 | GET | `/members/{pk}` | — | Member detail | `MemberResponse` |
| 38 | GET | `/search?q=` | `q` (min 2 chars, required), `limit` (default 50), `offset` | Trigram + prefix search across all 3 identity tiers + name + contact | `MemberListResponse` (`{members, total}`, see §2.1) |
| 39 | GET | `/members/{pk}/affiliations` | — | Sakha affiliation history | `list[SakhaAffiliationResponse]` |
| 40 | GET | `/members/{pk}/parichaya-patra` | — | Parichaya Patra records | `list[ParichayaPatraResponse]` |
| 41 | GET | `/members/{pk}/anumati-patra` | — | Anumati Patra records | `list[AnumatiPatraResponse]` |
| 42 | GET | `/members/{pk}/journey` | — | Journey events (chronological) | `list[JourneyEventResponse]` |
| 54 | GET | `/organizations/{org_pk}/darshak-summary` | — | Two counts for an org's Darshak card: `home_probationary_count` (active Probationary members whose home Sakha is the org) and `attending_from_other_sakha_count` (cross-Sakha Darshak attendance affiliations, SOL-MEM-006) | `OrgDarshakSummaryResponse` |

**Search fields (endpoint #31 — Person):**

| Field | Match Type | Source Table |
|---|---|---|
| `person_id` (P1) | Prefix (ILIKE) | `person` |
| `first_name`, `last_name` | Trigram (`pg_trgm`, threshold 0.45) | `person` |
| `mobile_number` | Prefix (ILIKE) | `person` |
| `email` | Prefix (ILIKE) | `person` |

**Search fields (endpoint #38 — Membership):**

| Field | Match Type | Source Table |
|---|---|---|
| `sangha_sevi_id` (SS1) | Prefix (ILIKE) | `sangha_sevi` |
| `person_id` (P1) | Prefix (ILIKE) | `person` |
| `local_sakha_erp_id` (ESS1192) | Prefix (ILIKE) | `membership_sakha_affiliation` (active) |
| `first_name`, `last_name` | Trigram (`pg_trgm`) | `person` |
| `mobile_number` | Prefix (ILIKE) | `person` |
| `email` | Prefix (ILIKE) | `person` |
| `document_number` (345/2026/2027) | Prefix (ILIKE) | `parichaya_patra` (any status) |

**Three-tier identity in responses:**

```text
Tier 1: sangha_sevi_id        — on MemberResponse (permanent)
Tier 2: local_sakha_erp_id    — on MemberResponse (current, from active affiliation)
                                 on SakhaAffiliationResponse (per-period)
                                 on ParichayaPatraResponse (snapshot at issuance)
Tier 3: document_number       — on ParichayaPatraResponse (Kendra Number)
```

**Notes:**

- Email-like queries (containing `.` or `@`) use `re.split(r'[.@]', q)[0]` for
  trigram comparison parameters, preventing false positives (e.g. "aniket.mishra"
  would otherwise trigram-match "Ramesh Mishra" via the surname component)
- Affiliations ordered by `effective_from DESC`
- Parichaya Patra ordered by `valid_from DESC`
- Anumati Patra ordered by `valid_from DESC` — includes EXPIRED records for members
  who progressed from Probationary to Regular
- Journey events ordered by `event_date ASC` (chronological)
- Sub-resource endpoints return `404` if the parent member does not exist
- `membership_type_code` is returned as `PROBATIONARY` (UI displays as "Darshaka")

---

# 8b. Tier 6 — Membership Change Requests

**Router prefix:** `/api/v1/membership/change-requests` (`api/routers/membership_change_request.py`,
MBR-048 Sakha Transfer / MBR-049 Apply for Darshak) — 5 endpoints. A separate router from
`membership.py` because these are writes (auditing `get_write_connection`); `membership.py` stays
read-only. Workflow: `PENDING_SOURCE_RELEASE` -> source Sakha releases -> `PENDING_DESTINATION_ACCEPT`
-> destination accepts -> `COMPLETED`; either Sakha rejecting ends it (`REJECTED_BY_SOURCE` /
`REJECTED_BY_DESTINATION`). `request_type` is `TRANSFER` or `DARSHAK` (a Darshak request never
closes the home affiliation).

| Method | Path | Auth | Description |
|---|---|---|---|
| POST | `` (base path) | `get_current_user`; self, or `MEMBERSHIP_MANAGE` for another member | File a request (`sangha_sevi_pk`, `request_type`, `new_organization_pk`, `transfer_reason`); 201 |
| GET | `` (base path) | `get_current_user`; `MEMBERSHIP_VIEW`/`MEMBERSHIP_APPROVE` = admin view (scoped), otherwise forced to own rows, 403 with no `sangha_sevi_pk` | List (`status`, `organization_pk`, `page`, `page_size` ≤ 100) |
| GET | `/{change_request_pk}` | `get_current_user` | Detail |
| POST | `/{change_request_pk}/source-decision` | `MEMBERSHIP_APPROVE` + old Sakha in scope | `decision` = `RELEASE`/`REJECT`, `remarks` |
| POST | `/{change_request_pk}/destination-decision` | `MEMBERSHIP_APPROVE` + new Sakha in scope | `decision` = `ACCEPT`/`REJECT`, `remarks`; auto-numbers via `next_sakha_local_number()`, or `is_legacy_import` + `new_local_number` for a paper-register number |

Also in Tier 6: `GET /api/v1/membership/search` gained an optional `organization_pk` filter
(subtree-aware on `sangha_sevi.organization_pk`) used by governance nominee/voter pickers.

---

# 9. Tier 5 — Authentication

**Router prefix:** `/api/v1/auth` — 10 endpoints. JWT with a stateful `nss.user_session` row per login (Tier 5
A4; `logout` and `DELETE /sessions/{session_pk}` revoke it); Argon2 password hashing; 5-attempt/30-second login lockout.

| # | Method | Path | Auth | Description |
|---|---|---|---|---|
| 64 | POST | `/login` | none | Login with Sangha Sevi ID or Person ID (case-insensitive) → access + refresh JWT |
| 65 | POST | `/refresh` | refresh token | Issue a new access token |
| 66 | POST | `/logout` | JWT | Revokes the caller's `user_session` (no-op for pre-A4 tokens without `session_pk`) |
| 67 | POST | `/change-password` | JWT | Change own password (history-checked) |
| 68 | POST | `/forgot-password` | none | Issue a 6-digit OTP; rate-limited 3/hour, anti-enumeration generic response; `otp_debug` echoed only if `DEBUG_MODE=true` |
| 69 | POST | `/reset-password` | OTP | Reset password with the OTP |
| 70 | GET | `/me` | JWT | Current user, roles, permissions, admin scope; `seats` (owner 19-12-2026): every governance seat held today, substantive or acting (`body_type_code`, `organization_pk`/`_name`, `position_code`/`_name`, `position_order`, `is_acting`) - the top bar shows the highest seat or role (`NSSLayout.identityChips`) |
| 71 | PATCH | `/profile` | JWT | Update own profile fields |
| 134 | GET | `/sessions` | JWT | List own active (non-revoked, unexpired) sessions; `is_current` marks the caller's own |
| 135 | DELETE | `/sessions/{session_pk}` | JWT | Revoke one of own sessions (generic 404 if absent or not owned) |

---

# 10. Tier 5 — Registration (public)

**Router prefix:** `/api/v1/register` — 13 endpoints, all deliberately unauthenticated (the
registration page has no JWT yet). `POST ""` always creates a `person`; it creates
`user_account(PENDING_APPROVAL)` + `registration_claim` **only when `has_membership` is true**
(a membership-less registrant gets no account — it could never log in — and the typed password is
discarded). Such a person can later submit a claim through `/lookup-existing` + `/claim`, verified
by `person_id` + date of birth. **No `sangha_sevi` is created until an admin approves the claim.**

**Local Sakha Number (GDR-009, Approved 2026-11-01 on the owner's instruction):** the request states explicitly whether the person was already a member before this system. `is_legacy_member=true` ⇒ `claimed_local_sakha_number` required (422 if blank/malformed); `false` (default) ⇒ it must be blank (422 if sent) and the number is auto-generated at approval. The attendance Sakha has its own pair `darshak_is_legacy_member` / `darshak_local_sakha_number`. One validator: `helpers.validate_claim_local_numbers()`. Applies to `POST ""` and `POST /claim`.

**Patra number (GDR-009 §2A) and Darshaka attendance (§2B):** `claimed_credential_document_number` follows the same `is_legacy_member` flag — legacy ⇒ required, strictly `<seq>/<yyyy>/<yyyy+1>` (e.g. `345/2026/2027`; 422 if malformed or years not consecutive; 409 if already issued); otherwise it must be blank (422 if sent) and is no longer required for a new Regular/Associate member. A new member's Anumati (Darshaka) or Parichaya (Regular/Associate) Patra number is auto-minted at approval. Validator `helpers.resolve_legacy_patra_number()`. A PROBATIONARY (Darshaka) registrant sending `is_attending_as_darshak` ⇒ 422 ("A Darshaka who attends another Sakha must transfer to it; use Sakha Transfer").

| # | Method | Path | Description |
|---|---|---|---|
| 72 | POST | `` | Self-register |
| 73 | POST | `/check-duplicate` | Pre-submit contact-uniqueness check |
| 136 | POST | `/lookup-existing` | Verify a previously-registered, Sangha-Sevi-less person by `person_id` + `date_of_birth` (404 on mismatch; 409 if an account, pending claim or active Sangha Sevi already exists) |
| 137 | POST | `/claim` | Create `user_account(PENDING_APPROVAL)` + `registration_claim` for that person (re-verifies `person_id` + DOB; 201, same `RegisterResponse` as register) |
| 74 | GET | `/reference-data` | Countries, gender/marital-status/blood-group/membership-type master data and the Sakha list in one call |
| 75 | GET | `/states` | States for a country |
| 76 | GET | `/districts` | Districts for a state |
| 77 | GET | `/postal-codes` | Postal codes (`state_pk`, `country_pk` filters) |
| 117 | GET | `/countries` | Countries, so authenticated member screens can avoid the admin-only `FOUNDATION_VIEW` |
| 118 | GET | `/cities` | Cities/villages for a district (suggestions, not a hard-restricted list) |
| 119 | GET | `/sakhas` | "Find my Sakha": active Sakha Sangha list filtered by `country_pk`/`state_pk`/`district_pk`/`postal_code_pk` (max 500) |
| 126a | GET | `/address-types` | `ADDRESS_TYPE` master data for the member address editor (login not required, same as the other lookups) |
| 126 | GET | `/post-offices` | Post offices under a PIN (`postal_code_pk`, required) — suggestions for the registration location cascade; a typed name not on file is created on submit via `resolve_or_create_post_office()` |

---

# 11. Tier 5 — Claim Approval

**Router prefix:** `/api/v1/admin/claims` — 5 endpoints, all
`require_any_permission("MEMBERSHIP_APPROVE", "ADMIN_USER_MANAGE")`; list/detail are scoped to the
admin's `admin_scope` organizations unless NSS-WIDE.

| # | Method | Path | Description |
|---|---|---|---|
| 78 | GET | `` | List claims (status filter, pagination, sorting) |
| 79 | GET | `/{pk}` | Claim detail |
| 80 | PATCH | `/{pk}` | Edit claim fields before decision; `is_legacy_member` / `darshak_is_legacy_member` are validated TOGETHER with the numbers (to turn legacy into new send `false` and `""` for both numbers in one request; `claimed_credential_document_number` is validated with the same flag; for a Darshaka claim the stored attendance Sakha is cleared and supplying one is 422) — the admin's verification step (GDR-009) |
| 81 | POST | `/{pk}/approve` | Approve — creates `sangha_sevi` + `membership_sakha_affiliation`, activates the account. Local Sakha Number per GDR-009: legacy claim lacking a number ⇒ 422; non-legacy ⇒ auto-generated (Regular/Associate or Darshak series). Patra credential: a legacy member's existing number recorded, otherwise minted (Anumati for a Darshaka, Parichaya — issue date pinned to the confirmed Dola Purnima — for Regular/Associate); a claim holding an attendance Sakha for a Darshaka ⇒ 422. Cross-Sakha attendance affiliation (Regular/Associate only): legacy number or next Darshak number at that Sakha; skipped only if an open affiliation exists there, any other collision ⇒ 409 and the approval rolls back. `ClaimListItem`/`ClaimDetailResponse` carry `is_legacy_member` (+ `darshak_is_legacy_member` on detail) |
| 82 | POST | `/{pk}/reject` | Reject the claim |

---

# 12. Tier 5 — Administration

**Router prefix:** `/api/v1/admin` — 32 endpoints (28 Tier 5 + 4 Tier 6 credential endpoints). Permission sets per endpoint are listed in
the last column (`any of`).

| # | Method | Path | Description | Permission (any of) |
|---|---|---|---|---|
| 83 | GET | `/users` | List users (search, sort, pagination); only accounts tied to an active `sangha_sevi` | `ADMIN_USER_VIEW`, `ADMIN_USER_MANAGE`, `MEMBERSHIP_APPROVE` |
| 84 | POST | `/users` | Create a user account (with `create_sangha_sevi=true` also creates the Sangha Sevi **and its home affiliation**; `is_legacy_member` (default false) + `local_sakha_erp_id`: legacy ⇒ number required; otherwise it must be blank and is auto-generated, never skipped; 422 on mismatch, 409 if taken — GDR-009; `credential_document_number` follows the same flag: legacy ⇒ required `<seq>/<yyyy>/<yyyy+1>` card number, otherwise blank — otherwise the Anumati/Parichaya number is minted; the response always carries `credential_type`/`credential_document_number`) | `ADMIN_USER_MANAGE`, `PERSON_MANAGE` |
| 85 | GET | `/users/{pk}` | User detail | view set above |
| 86 | GET | `/users/check-account/{person_pk}` | Does a person already have a usable/soft-deleted login | `ADMIN_USER_VIEW`, `ADMIN_USER_MANAGE`, `PERSON_MANAGE` |
| 87 | POST | `/users/{pk}/reset-password` | Admin password reset | `ADMIN_USER_MANAGE`, `PERSON_MANAGE` |
| 88 | PATCH | `/users/{pk}/status` | Activate / suspend / etc. — only sets `account_status`; ACTIVE from `PENDING_APPROVAL` is 422 if a PENDING claim exists or the person has no active `sangha_sevi` | `ADMIN_USER_MANAGE`, `PERSON_MANAGE` |
| 89 | DELETE | `/users/{pk}` | Soft-delete a user | `ADMIN_USER_MANAGE`, `PERSON_MANAGE` |
| 90 | GET | `/users/{pk}/roles` | List role assignments | view set above |
| 91 | POST | `/users/{pk}/roles` | Assign a role (with scope) | `ADMIN_ROLE_MANAGE` |
| 92 | DELETE | `/users/{pk}/roles/{user_role_pk}` | Revoke a role assignment | `ADMIN_ROLE_MANAGE` |
| 93 | POST | `/persons` | Create a person (no account) | `PERSON_MANAGE` |
| 94 | GET | `/persons/check-contact` | Advisory duplicate-contact lookup | `ADMIN_USER_MANAGE`, `PERSON_MANAGE` |
| 95 | POST | `/sangha-sevi` | Provision a Sangha Sevi ID for a person | `ADMIN_USER_MANAGE`, `PERSON_MANAGE` |
| 96 | GET | `/sangha-sevi/check/{person_pk}` | Does the person already hold an SS ID | view set above |
| 97 | POST | `/sangha-sevi/check-batch` | Batch form of the above | view set above |
| 97a | POST | `/sangha-sevi/{person_pk}/restore` | Reactivate a deactivated Sangha Sevi (same ID) and reopen the affiliations its deactivation closed; the login is not restored. 404 none / 409 already active or nothing to reopen | `ADMIN_USER_MANAGE`, `PERSON_MANAGE` + scope |
| 98 | GET | `/sangha-sevi/without-account` | Paginated list of Sangha Sevis who can't log in yet | view set above |
| 99 | GET | `/organizations` | Org list for admin screens | view set above |
| 100 | POST | `/organizations` | Create an organization (ORG-BR-099/101-103 rules); type `MAHILA_SANGHA` (owner 2026-12-09) makes the Sakha's local Mahila Sangha - the Administrator for any Sakha, a Sakha admin for their own; 409 when it exists; no codes, the Sakha's detail copied; the system also creates it automatically on a woman's first Sakha affiliation | `ADMIN_USER_MANAGE`, `PERSON_MANAGE` |
| 101 | PATCH | `/organizations/{pk}` | Edit an org incl. `parent_organization_pk` re-parenting (a MAHILA_SANGHA moved under a Kendra is 422 when the central Mahila Sangha already exists); subtree-scoped (ADMIN-BR-076/077) | `ORGANIZATION_MANAGE`, `ORGANIZATION_VIEW` |
| 102 | PATCH | `/organizations/{pk}/short-code` | Edit the org short code; same subtree scoping | `ORGANIZATION_MANAGE`, `ORGANIZATION_VIEW` |
| 103 | GET | `/organizations/kumari-sevak-sakha-options` | Sakha choices for Kumari/Sevak/Mahila orgs (ORG-BR-101/102; `type_code` KUMARI_SANGHA, SEVAK_SANGHA or MAHILA_SANGHA) | `ADMIN_USER_MANAGE`, `PERSON_MANAGE` |
| 104 | GET | `/sakha-scope-options` | Sakha scope choices (ORG-BR-103) | `ADMIN_USER_MANAGE`, `PERSON_MANAGE` |
| 105 | GET | `/organizations/code-availability` | Is an org code free | `ADMIN_USER_MANAGE`, `PERSON_MANAGE` |
| 106 | GET | `/organizations/next-code` | Sequence-driven code preview | `ADMIN_USER_MANAGE`, `PERSON_MANAGE` |
| 107 | GET | `/dashboard-stats` | Counts scoped to the viewer's own admin scope | view set above |
| 127 | GET | `/persons/{pk}` | Raw editable field values for the Profile Details edit card (person must be inside the actor's scope) | `ADMIN_USER_MANAGE`, `PERSON_MANAGE` |
| 128 | PATCH | `/persons/{pk}` | Admin correction of a member's personal-info fields (same validation as registration; only non-null fields applied) | `ADMIN_USER_MANAGE`, `PERSON_MANAGE` |
| 129 | PATCH | `/patra/{patra_type}/{patra_pk}/document-number` | Correct the number on an issued Patra (`patra_type` = `parichaya` or `anumati`; MBR-030H; audit-logged old/new; Patra's Sakha must be in scope) | `MEMBERSHIP_MANAGE`, `ADMIN_USER_MANAGE` |
| T6 | GET | `/credentials/members` | Per-member credential health, one row per active Sangha Sevi (`state` = OK/EXPIRING/LAPSED/MISSING, `membership_type`, `search`, `page`, `page_size` ≤ 200; EXPIRING = `valid_to` within 60 days; MBR-019B; scoped, ADMIN-BR-076) | `MEMBERSHIP_VIEW`, `MEMBERSHIP_MANAGE`, `ADMIN_USER_MANAGE` |
| T6 | GET | `/credentials/members/{sangha_sevi_pk}/timeline` | Full Anumati + Parichaya credential history for one member, oldest first (`CredentialTimelineResponse`) | `MEMBERSHIP_VIEW`, `MEMBERSHIP_MANAGE`, `ADMIN_USER_MANAGE` |
| T6 | POST | `/credentials/members/{sangha_sevi_pk}/issue` | Issue/renew the one credential the member should hold, optional manual number (MBR-030H); 201 | `MEMBERSHIP_MANAGE`, `ADMIN_USER_MANAGE` |
| T6 | POST | `/credentials/members/{sangha_sevi_pk}/promote` | Promote Darshaka to Regular: expire the Anumati Patra, issue the Parichaya Patra (MBR-010) | `MEMBERSHIP_MANAGE`, `ADMIN_USER_MANAGE` |

`GET /users/{pk}` additionally returns read-only `auto_granted_scopes` (§63 composite auto-grants,
derived live by `rbac_service.load_composite_grants()`; no `user_role_pk`, nothing revocable).

Scope rule for both org `PATCH` endpoints: `NSS_ERP_ADMIN`/NSS-WIDE edits any org; any other
scoped admin edits only organizations inside their own scope subtree, regardless of which
permission they hold.

---

# 12b. Tier 5 — Geo-Entry Approval

**Router prefix:** `/api/v1/admin/geo-entries` (`api/routers/geo_approval.py`, Member-Assisted Geographic
Entry, SOL-ARCH-010 Amendment 2026-10-03) — 4 endpoints, all `FOUNDATION_MANAGE`, scope-filtered
(ADMIN-BR-076, anchored on the submitter's `sangha_sevi.organization_pk`). `{entity}` is one of
`district`, `postal-code`, `post-office`, `city-village`.

| # | Method | Path | Description |
|---|---|---|---|
| 130 | GET | `/{entity}` | List member-submitted entries (`status` = `PENDING` default / `APPROVED` / `CORRECTED`, `page`, `page_size` ≤ 100) |
| 131 | GET | `/{entity}/{entry_pk}` | Entry detail (404 / 403 outside scope) |
| 132 | POST | `/{entity}/{entry_pk}/approve` | PENDING → APPROVED (422 if not pending, 409 on duplicate of an approved row) |
| 133 | POST | `/{entity}/{entry_pk}/correct` | Find-or-create the canonical row, mark the entry CORRECTED and re-point dependent `person_address` FKs |

---

# 12c. Tier 6 — Governance

**Router prefix:** `/api/v1/governance` (`api/routers/governance.py`, Unified Body Governance,
SOL-GOV-002/004) — 56 endpoints. Gates: `GOVERNANCE_VIEW` + `GOVERNANCE_MANAGE` are the two new
permissions. "View" below means `require_any_permission("GOVERNANCE_VIEW","GOVERNANCE_MANAGE")`;
"Manage" means `require_permission("GOVERNANCE_MANAGE")`; "Login" is plain `get_current_user`.
A body/election with `organization_pk IS NULL` is NSS-wide and manageable only by `NSS_ERP_ADMIN`/NSS-WIDE;
org-scoped ones go through the subtree scope check (ADMIN-BR-076/077).

| Method | Path | Gate | Description |
|---|---|---|---|
| GET | `/bodies/sakha-scope-options` | Manage | Parent-Sakha picker data for Sakha-anchored bodies, scoped by the actor's admin scope (query `body_type_master_pk`) |
| GET | `/me/parichalak-status` | Login | Whether the caller currently holds the NSS-wide Parichalak seat (GOV-BR-043-A) |
| GET | `/body-types` | View | Body-type catalogue |
| POST | `/body-types` | Manage | Create (201) |
| PATCH | `/body-types/{body_type_master_pk}` | Manage | Update |
| DELETE | `/body-types/{body_type_master_pk}` | Manage | Deactivate (soft) |
| GET | `/positions` | View | Position catalogue |
| POST | `/positions` | Manage | Create (201) |
| PATCH | `/positions/{position_master_pk}` | Manage | Update |
| DELETE | `/positions/{position_master_pk}` | Manage | Deactivate (soft) |
| GET | `/bodies` | View | List bodies (`BodyListResponse`) |
| GET | `/bodies/{body_master_pk}` | View | Body detail |
| POST | `/bodies` | Manage | Create (201) |
| PATCH | `/bodies/{body_master_pk}` | Manage | Update |
| DELETE | `/bodies/{body_master_pk}` | Manage | Deactivate (soft) |
| GET | `/public/national-bodies` | Login | Up to 4 bodies with current composition: the NSS-wide Kendra GB, Advisory Board, central Mahila Parichalana Mandali, plus the viewer's own Sakha GB (dashboard Governance tab) |
| GET | `/public/my-sakha-bodies` | Login | Read-only panel of the viewer's own Sakha-level governance bodies, for any logged-in member |
| GET | `/public/sakha-office-bearers` | Login | Per-Sakha President and Secretary (with mobile) for the Find-a-Sakha directory |
| GET | `/bodies/{body_master_pk}/assignments` | View | Member assignments of a body |
| GET | `/bodies/{body_master_pk}/allowed-positions` | View | Positions the body may hold, seat limit and seats filled |
| GET | `/bodies/{body_master_pk}/inherited-positions` | View | Read-only office-holders inherited from another body (empty for most types) |
| GET | `/advisory-board/missing-nominations` | View | Active Sakha Sanghas with no current Advisory Board MEMBER nomination (NSS-wide admins and the Advisory Board admin) |
| GET | `/advisory-board/dashboard` | View | One-read Advisory Board dashboard (roster, seats/vacancies, office bearers, acting cover, unrepresented Sakhas); NSS-wide admins and the Advisory Board admin |
| GET | `/mukhya-pujaka` | View | The single NSS-wide Mukhya Pujaka post, hosting body, current holder |
| POST | `/bodies/{body_master_pk}/assignments` | Manage | Assign a member to a position (201; composition, singleton, membership, seat-limit checks) |
| POST | `/assignments/{body_member_assignment_pk}/end` | Manage | End an assignment |
| POST | `/assignments/{body_member_assignment_pk}/resign` | Login | Voluntary self-withdrawal; only the person named on the assignment may call it (no permission/scope override); sets `RESIGNED` |
| POST | `/assignments/{body_member_assignment_pk}/request-removal` | Manage | Forced-removal request for a Sakha-nominated representative (super-admin break-glass; sets `PENDING_REMOVAL`) |
| POST | `/assignments/{body_member_assignment_pk}/approve-removal` | Manage | Approve a pending removal (body's own sitting President only) |
| POST | `/assignments/{body_member_assignment_pk}/reject-removal` | Manage | Reject a pending removal (body's own sitting President only) |
| GET | `/bodies/{body_master_pk}/acting-assignments` | View | Acting assignments |
| POST | `/bodies/{body_master_pk}/acting-assignments` | Manage | Create an acting assignment (201) |
| POST | `/acting-assignments/{acting_position_assignment_pk}/end` | Manage | End an acting assignment |
| POST | `/acting-assignments/{acting_position_assignment_pk}/approve` | Login | The nominee named on an admin-initiated acting assignment approves it |
| POST | `/acting-assignments/{acting_position_assignment_pk}/reject` | Login | The nominee rejects it |
| GET | `/me/positions` | Login | Bodies on which the caller currently holds an office-bearer seat |
| POST | `/me/acting-delegations` | Login | Nominate another member of the same body to act on the caller's behalf |
| POST | `/me/acting-delegations/batch` | Login | Create several delegations at once |
| GET | `/me/acting-delegations` | Login | Delegations the caller has made |
| POST | `/me/acting-delegations/{acting_position_assignment_pk}/end` | Login | End a delegation the caller made |
| GET | `/me/pending-acting-approvals` | Login | Admin-initiated acting assignments awaiting the caller's own approval |
| GET | `/elections` | View | List elections |
| GET | `/elections/open-for-voting` | Login | Elections in VOTING this member may vote in (registered before `/elections/{election_pk}`) |
| GET | `/elections/{election_pk}` | View | Election detail |
| POST | `/elections` | Manage | Create (201) |
| PATCH | `/elections/{election_pk}/status` | Manage | Advance election status |
| GET | `/elections/{election_pk}/nominations` | View | List nominations |
| POST | `/elections/{election_pk}/nominations` | Manage | File a nomination (201) |
| PATCH | `/nominations/{election_nomination_pk}/status` | Manage | Accept/reject a nomination |
| POST | `/elections/{election_pk}/votes` | Manage | Officer-recorded vote (201) |
| POST | `/elections/{election_pk}/votes/self` | Login | Member casts their own ballot (201; voter taken from session, GOV-BR-043/045) |
| POST | `/elections/{election_pk}/votes/reset` | Manage | Hard-delete cast ballots (President unilateral, or admin with President approval); whole election or one position |
| GET | `/elections/{election_pk}/tally` | View | Live tally |
| GET | `/elections/{election_pk}/results` | View | Declared results |
| POST | `/elections/{election_pk}/results` | Manage | Declare a result (201) |
| POST | `/results/{election_result_pk}/apply` | Manage | Hand a declared winner off into a live `body_member_assignment` |

**§63 composite auto-grant.** Certain governance positions grant admin RBAC automatically,
computed live (nothing stored) by `rbac_service.load_composite_grants()` and merged into the
caller's scopes/permissions: Kendra GB members (all) -> `NSS_ERP_KENDRA_ADMIN`; Advisory Board
President/Secretary -> `NSS_ERP_ADVISORY_BOARD_ADMIN`; Sakha GB / Sevak Sangha Executive /
Anchalika / Zilla / Patha Chakra GB President and Secretary -> the matching org-scoped admin
role; Mahila Parichalana Mandali President/Joint Secretary -> `NSS_ERP_KENDRA_MAHILA_SANGHA_ADMIN`
(central) or `NSS_ERP_SAKHA_ADMIN` (per Sakha). Acting holders are added when not already covered.

---

# 12d. Tier 6 — Correspondence Register

**Router prefix:** `/api/v1/correspondence` (`api/routers/correspondence.py`, SOL-ADMIN-009) — 19
endpoints. Gates: `CORRESPONDENCE_VIEW` + `CORRESPONDENCE_MANAGE` are the two new permissions,
scoped to the record's `register_organization_pk` via `require_org_in_scope()`/
`actor_scope_org_pks()` — the same admin-scope model as Foundation/Person/Membership, not the
NSS-wide-only Governance footprint. "View" below means
`require_any_permission("CORRESPONDENCE_VIEW","CORRESPONDENCE_MANAGE")`; "Manage" means
`require_permission("CORRESPONDENCE_MANAGE")`.

| Method | Path | Gate | Description |
|---|---|---|---|
| POST | `/` | Manage | Register a new inward/outward entry (201); `reference_number` is minted server-side (CORR-EXT-001), initial status always `REGISTERED` |
| GET | `/` | View | List, scoped to the caller's admin-scope register(s); filters `register_organization_pk`, `direction`, `status` |
| GET | `/{correspondence_pk}` | View | Detail |
| GET | `/{correspondence_pk}/history` | View | Status history / path tracker |
| POST | `/{correspondence_pk}/dispatch` | Manage | Mint the recipient organization's linked INWARD counterpart for an OUTWARD row addressed to an ORGANIZATION (scope checked against the sender's register only; 409 if already dispatched) |
| POST | `/broadcast` | Manage | One circular to every active descendant organization of a chosen type, each auto-dispatched (OUTWARD only) |
| POST | `/my-applications` | Login | Member "Send Application" (active Sangha Sevi required); may create a 2-step `correspondence_approval_step` chain (Sakha President, then Kendra office-bearer) |
| GET | `/my-applications` | Login | The caller's own submitted applications |
| GET | `/my-applications/{correspondence_pk}` | Login | One of the caller's own applications (404 otherwise) |
| GET | `/addressed-to-me` | Login | Applications currently addressed to the caller as `recipient_person_pk` |
| GET | `/approval-steps/pending-for-me` | Login | Approval-chain steps awaiting the caller's decision |
| POST | `/approval-steps/{step_pk}/decision` | Login | Decide step 1 (Sakha President) or step 2 (Kendra office-bearer) |
| GET | `/my-involvements` | Login | Every correspondence row the caller is attached to in any role |
| POST | `/{correspondence_pk}/transition` | Login + directed authority (recipient, or `CORRESPONDENCE_MANAGE` + scope) | Move to a new status per the §6.2 seven-row precondition table; reopening (ACTIONED/CLOSED → PENDING_ACTION) requires non-empty `remarks` (§6.3); always timestamped `NOW()` (§6.4) |
| POST | `/{correspondence_pk}/responsible-party` | Login + directed authority (recipient, or `CORRESPONDENCE_MANAGE` + scope) | Assign/clear the responsible person or organization (§5.4); permitted at any status, never itself a transition |
| POST | `/{correspondence_pk}/documents` | Manage | Associate a `document_master` row under a purpose (ORIGINAL/RESPONSE/ATTACHMENT/SUPPORTING); 201 |
| GET | `/{correspondence_pk}/documents` | View | List associated documents |
| POST | `/{correspondence_pk}/finance-references` | Manage | Reference a Finance transaction (201); `financial_transaction_pk` existence is not yet enforced — Finance (Tier 12) does not exist yet, documented gap |
| GET | `/{correspondence_pk}/finance-references` | View | List finance references |

**Status lifecycle (§6.1):** `REGISTERED → PENDING_ACTION → ACTIONED → CLOSED`, with
`ACTIONED`/`CLOSED → PENDING_ACTION` reopen paths and `REGISTERED → ACTIONED`/`CLOSED` direct
paths; no other transition pair is valid. `REGISTERED → PENDING_ACTION` additionally requires a
responsible person/organization already set on the row, and now also fires automatically when one is first assigned; `REGISTERED`/`PENDING_ACTION → ACTIONED` fires automatically when an in-register reply naming the row is created (see the Amendment blockquotes in `08_correspondence_register_business_rules.md`).

---

# 12e. Tier 6 — Attendance

**Router prefix:** `/api/v1/attendance` (`api/routers/attendance.py`) — 26 endpoints (22 weekly puja + 4 event attendance, see Programmes & Events below). Gates: `ATTENDANCE_VIEW` / `ATTENDANCE_MANAGE` (+ admin scope; the per-Sakha `NSS_ERP_ATTENDANCE_MARKER` role holds both for marking). Attendance Review actions and exception creation additionally call `_require_review_authority()` — the live Secretary/President seat on the member's home Sakha `SAKHA_GOVERNING_BODY` (President only for escalate-to-parichalak, reopen, override, and closing a review already ESCALATED_TO_PRESIDENT); `NSS_ERP_ADMIN` overrides.

| Method | Path | Gate | Description |
|---|---|---|---|
| POST | `/pujas` | Manage | Create a Weekly Sangha Puja (201; one per Sakha per date) |
| GET | `/pujas` | View | List pujas |
| POST | `/pujas/{weekly_sangha_puja_pk}/attendance` | Manage | Mark PRESENT/ABSENT/EXCUSED_ABSENCE for members (201); 3 consecutive ABSENT opens a review |
| GET | `/pujas/{weekly_sangha_puja_pk}/live` | View or Manage + scope | Live-register poll (see below) |
| PATCH | `/records/{attendance_pk}` | Manage | Correct a record (approving an Excused Absence needs review authority) |
| GET | `/records` | View | List attendance records |
| POST | `/exceptions` | View + review authority | Create an attendance exception (201) |
| GET | `/exceptions` | View | List exceptions |
| GET | `/reviews`, `/reviews/{review_pk}` | View | Review list / detail |
| POST | `/reviews/{review_pk}/close`, `/defer`, `/revisit`, `/escalate-to-president`, `/escalate-to-parichalak`, `/reopen`, `/override` | View + review authority | Review workflow actions |
| GET | `/watch-list` | View | Members with >= 2 (default) consecutive ABSENT, not yet at the 3-absence review trigger |
| GET | `/stats/organizations/{organization_pk}` | View | Organization attendance stats |
| GET | `/stats/organizations/{organization_pk}/members` | View | Per-member attendance within an organization |
| GET | `/stats/members/{sangha_sevi_pk}` | View | One member's attendance stats |
| GET | `/my-family` | Login only | The caller own family group: per relative percentage, counts and the latest pujas (date + status); no remarks (ATT-045, 2026-12-06) |

**Live register (several markers of one Sakha, 2026-10-31).** `AttendanceRecordResponse` (from `GET /records` and the mark response) additionally carries `marked_by_name`, `marked_by_sangha_sevi_id`, `marked_at` and `version` (`version` == `marked_at` == the row's last change, `GREATEST(created_at, COALESCE(updated_at, created_at))`).

`GET /pujas/{weekly_sangha_puja_pk}/live?since=<ISO-8601>` (`ATTENDANCE_VIEW` or `ATTENDANCE_MANAGE` + `require_org_in_scope` on the puja's Sakha; 404 unknown puja; 422 bad `since`). Response: `{"server_time", "marked_count", "changed": [{"sangha_sevi_pk", "attendance_pk", "attendance_status_code", "version", "marked_by_name", "marked_by_sangha_sevi_id", "marked_at", "is_active"}]}`. `changed` = rows whose version is newer than `since` minus a 1 s overlap (every row when `since` is omitted); `is_active=false` = unmarked/removed. `server_time` is the DB clock and is the next `since`. An `ETag` fingerprinting the puja's whole state is returned; `If-None-Match` with the current ETag answers `304` with no body.

`POST /pujas/{pk}/attendance` is backwards compatible. New optional request fields: per item `expected_version` (the `version` the marker last saw, echoed verbatim; `null` = "I saw it unmarked") and body `overwrite_sangha_sevi_pks: [uuid]`. If ANY item names `expected_version` the request is conflict-checked under a per-puja advisory lock + `SELECT ... FOR UPDATE`: a member conflicts when the row is active, its current version differs from `expected_version` AND its current status differs from the requested one (identical status is not a conflict; a soft-deleted row counts as unmarked) and the member is not in `overwrite_sangha_sevi_pks`. A member ALSO conflicts when the version matches but the row is active, was last changed by a DIFFERENT member than the caller, and has a different status than requested (changing someone else's mark needs an explicit overwrite; editing your own never conflicts; a row with no recorded marker is not attributable and is left alone; owner 2026-11-01). Any unconfirmed conflict saves NOTHING and returns `409` with `{"detail": {"message": str, "conflicts": [{"sangha_sevi_pk", "current_status_code", "changed_by_name", "changed_by_sangha_sevi_id", "changed_at", "requested_status_code"}]}}`. No `expected_version` anywhere = the original last-write-wins behaviour. ATT-006..010, the EXCUSED_ABSENCE re-mark authority check, consecutive-absence detection, audit and the not-before-puja-date rule are unchanged.

**Rate limit (fix 1, 2026-11-01):** this route is limited per signed-in user (`LIVE_ATTENDANCE_RATE_LIMIT`, default `120/minute`, key = JWT `sub`, client IP when there is no valid token — `api/rate_limit.py::user_or_ip_key`) and that limit REPLACES the global per-IP `RATE_LIMIT` for it, so members sharing one WiFi IP do not share a budget (2 s polling = 30 requests/min per open register). The page also polls adaptively (fix 2, 2026-11-02: 2 s while visible and active, 10 s after 60 s with no change, paused when hidden, 4/8/16/30 s back-off on errors; a 429's `Retry-After` raises the wait) — `LIVE_POLL` in `frontend/assets/js/attendance-register.js`.

Authority: `docs/03_Solution/modules/attendance/` (frozen 2026-10-27). Automated tests: `tests/api/test_attendance.py` and `tests/security/test_attendance_security.py` (261 collected; written but not yet run against the DB); UI tests in `tests/ui/test_ui_attendance.py` (132 collected), also never run.

---

# 12g. Live-refresh change feed

**Router prefix:** `/api/v1/live` (`api/routers/live.py`) — 1 endpoint, owner decision 2026-11-03 ("make data refresh automatically"). Read pool, no DDL.

| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/changes` | login only (`get_current_user`; no module permission) | Current `change_seq` of every watched table (marker table; no `since`) |

**Response** (`LiveChangesResponse`): `{"changed": [{"table_name": "...", "change_seq": 123}]}` - every table on the whitelist with the change number of its latest COMMITTED write (read from `nss.live_change_marker`). There is no `since`/cursor (an old client's `since` is ignored): the client keeps the last `change_seq` it saw per table and treats a different value as a change; its first reply is only the baseline. 401 without a valid token.

**What it discloses:** only THAT a table on the `LIVE_FEED_TABLES` whitelist (module constant in `live.py`, authoritative) changed — never record data or ids, and never a table outside the list (credential, session, counter, internal and ballot tables are excluded). The client then re-runs its own scoped loaders, so permissions and admin scope are untouched. The whitelist covers registration/claim and change-request approvals, Correspondence, Governance (bodies, assignments, acting cover, elections, nominations, results), the org-dashboard stats tables, Assets & Property and Sakha re-parent approvals (batch 1), plus (batch 2, 55 tables in all) users and roles (`user_account`, `user_role`, `admin_scope`, `role_master`), person/membership/family tables, reference and geography data, system settings and the festival calendar. `user_account` is on the list but its trigger ignores routine login bookkeeping columns, so a login never bumps its marker.

**Change numbers:** `change_seq` comes from the single global sequence `nss.live_change_seq`, assigned by a statement-level trigger (`fn_live_change_marker()`, `ddl/12_live_refresh/`) in the writing transaction, so it appears at commit and disappears on rollback; one multi-row statement is one bump; numbers can have gaps. Two commits to the SAME table are ordered by number (they queue on that table's marker row); numbers of different tables are not commit-ordered, which is why there is no global cursor.

**Rate limit:** per signed-in user (`LIVE_CHANGES_RATE_LIMIT`, default `60/minute`, key = JWT `sub`, client IP without a valid token — `api/rate_limit.py::user_or_ip_key`); replaces the global per-IP `RATE_LIMIT` for this route. The page polls every 5 s while active (12/min), 15 s when idle, paused while hidden (`LIVE_FEED` in `frontend/assets/js/live-refresh.js`).

Tests: `tests/api/test_live_changes.py`, `tests/security/test_live_security.py`, `tests/ui/test_ui_live_refresh.py` plus `tests/db/test_live_change_marker.py` (integration items not yet run against the project DB).

---

# 12f. Tier 6 — Sakha Re-parent Approvals

**Router prefix:** `/api/v1/org-reparent` (`api/routers/org_reparent.py`) — 4 endpoints, all login-only (`get_current_user`); visibility is the requester, assigned approvers, Kendra Governing Body members, and admins whose scope contains the Sakha (404 otherwise). Owner rule 2026-10-30: re-parenting a Sakha under a different Anchalika/Zilla (SAKHA_SANGHA or SAKHA_ASANA) is direct only for Kendra Governing Body members and the `NSS_ERP_ADMIN` super administrator (by role); everyone else files a request via `PATCH /admin/organizations/{pk}` (see below). Approval authority (deciding a step) is the LIVE office seat (substantive holder or active acting delegate) — no permission and no `NSS_ERP_ADMIN` override.

| Method | Path | Notes |
|---|---|---|
| GET | `` (root) | List visible requests. Filters: `mine`, `awaiting_my_decision`, `sakha_pk`, `request_status`, `page`, `page_size` (max 100) |
| GET | `/{request_pk}` | Request with steps; each step carries `viewer_can_decide`, the request `viewer_can_cancel` |
| POST | `/{request_pk}/steps/{step_pk}/decide` | `{decision: APPROVE\|REJECT, remarks}`; remarks required on REJECT; earlier steps must be APPROVED; requester can never decide own request. Final APPROVE re-validates and applies the parent change atomically (if re-validation fails the request is CANCELLED with a system remark) |
| POST | `/{request_pk}/cancel` | Requester, Kendra GB member or NSS_ERP_ADMIN, while PENDING |

**Chain (owner 2026-10-31):** Sakha President -> leaving (current) Anchalika/Zilla President -> destination Anchalika/Zilla President -> Kendra President (final); `step_role` is one of `SAKHA_PRESIDENT`, `SOURCE_PARENT_PRESIDENT`, `DEST_PARENT_PRESIDENT`, `KENDRA_PRESIDENT`. The leaving step does not exist when the Sakha's current parent is the Kendra. A step with no seated President, or whose seat the requester holds, is assigned to the Kendra President instead (`fallback_reason`); consecutive Kendra steps collapse into one. One open request per Sakha (409).

**`PATCH /admin/organizations/{pk}` change:** for a SAKHA_SANGHA/SAKHA_ASANA whose `parent_organization_pk` changes, a caller who is neither a Kendra GB member nor NSS_ERP_ADMIN gets **HTTP 202** with `{message, updated_fields, parent_change_applied: false, parent_change_pending_approval: true, reparent_request}`; all other fields in the same PATCH apply immediately, the parent is unchanged until the chain approves. A Kendra GB member or NSS_ERP_ADMIN gets 200 with `parent_change_applied: true` (and any open request for that Sakha is cancelled as superseded). Optional `parent_change_reason`. Other org types are unchanged.

Automated tests: `tests/api/test_org_reparent.py` (60 collected; chain matrix extended 2026-10-31) and `tests/ui/test_ui_org_reparent.py` (13 collected, source-parsing) — written but never run against a DB.

---

# 12f2. Patha Chakra — application, Parichalak approval, membership

**Router prefix:** `/api/v1/patha-chakra` (`api/routers/patha_chakra.py`; rules in `api/services/patha_chakra_service.py`; schemas `api/schemas/patha_chakra.py`) — 17 endpoints (member-search added 2026-12-23), written 2026-12-21. Rules: ORG-BR-110..120 (`docs/03_Solution/modules/organization/04_organization_business_rules.md` section 37, APPROVED by the owner 20-12-2026). Tables: `ddl/02_organization/11`-`15`.

**Auth:** every endpoint is login-only (`get_current_user`, 401 otherwise). Authority inside is never a module permission: the member himself, the application's starter, the live **PARICHALAK** seat (substantive or acting, `seat_service`), the Patha Chakra's own Governing Body seats (President / Secretary), or the `NSS_ERP_ADMIN` super administrator where a rule names him. Who may not see an application or a Patha Chakra gets 404. **Every request first records the automatic steps** (`svc.catch_up`): an ACTIVE member whose Parichaya Patra is no longer valid is ENDED (ORG-BR-117), an ACTIVE Patha Chakra with fewer than three ACTIVE members becomes INACTIVE (ORG-BR-118) — so every route, reads included, uses the write connection.

| Method | Path | Notes |
|---|---|---|
| GET | `/my` | The caller's ACTIVE membership + his Patha Chakra, open invitations, the applications he started or is named on, `is_parichalak`, `awaiting_my_decision`, `can_apply` / `apply_problem`, `can_start_as_admin` |
| GET | `/member-lookup?sangha_sevi_id=` | Name a member by his exact Sangha Sevi ID (no browsing); `problem` says why he cannot be named (404 when none) |
| GET | `/member-search?q=` | Find members to name by NAME (owner 2026-12-23): at least 3 letters (422 below), at most 10 results ordered by name, each `{sangha_sevi_pk, sangha_sevi_id, name, sakha_name, problem}`; an exact Sangha Sevi ID also matches; login only (a Sangha Sevi, or the NSS ERP Administrator) |
| POST | `/applications` | Start a FOUNDING application: `proposed_name`, `country_pk` / `state_pk` / `district_pk` (the area, ORG-BR-099), `member_sangha_sevi_pks` (the others), `include_myself` (an administrator only). At least 3 named (counting the applicant); every one active with a valid Parichaya Patra and in no Patha Chakra (422 naming each, ORG-BR-111). A member applies for himself (ACCEPTED at once); the NSS ERP Administrator may name himself or only others (ORG-BR-112). `PCA<n>` |
| GET | `/applications` | The applications the caller may see (`?status=`): its starter, the members named, the Parichalak (once sent), the NSS ERP Administrator |
| GET | `/applications/{pk}` | One, with `members` (each answer) and `history` (the sequential view) and `can_change` / `can_send` / `can_withdraw` / `can_decide` / `my_answer` |
| PATCH | `/applications/{pk}` | The starter changes name / area, `add_member_sangha_sevi_pks`, `take_off_member_sangha_sevi_pks` — before it is sent, or after a REJECTION (then round + 1, back to AWAITING_ACCEPTANCE; acceptances kept; newly named members accept) |
| POST | `/applications/{pk}/answer` | `{accept}` — a named member with an open invitation |
| POST | `/applications/{pk}/send` | The starter, once at least 3 have accepted (each checked again); `SENT` (round 1) / `SENT_AGAIN` in the history |
| POST | `/applications/{pk}/withdraw` | The starter, before a decision |
| POST | `/applications/{pk}/decide` | `{approve, remarks}` — **only the Parichalak** (403 for everyone else, the NSS ERP Administrator included); a rejection needs `remarks`. Approving a FOUNDING one re-checks the accepted members and creates the Patha Chakra (code `PC<n>`, parent the Kendra, its area, ACTIVE) with its EMPTY Governing Body (ORG-BR-114) and the accepted as ACTIVE members; approving a REACTIVATION needs 3 valid members and makes it ACTIVE again |
| GET | `/{org_pk}` | The Patha Chakra: status, members (with each one's seat today), `active_member_count`, `my_positions`, `can_add_members` / `can_remove_members` / `can_ask_reactivation`, `history`. Visible to its members, its seat holders, the Parichalak, the NSS ERP Administrator |
| POST | `/{org_pk}/members` | `{sangha_sevi_pk}` — its seated President / Secretary, or the NSS ERP Administrator (ORG-BR-115 / 120), invites; the member accepts |
| POST | `/{org_pk}/reactivation` | Same people; only while INACTIVE and with 3 valid members again; files a REACTIVATION application straight to the Parichalak (ORG-BR-118) |
| POST | `/members/{pk}/answer` | `{accept}` — the invited member |
| POST | `/members/{pk}/leave` | The member himself (ORG-BR-116); under three -> INACTIVE at once |
| POST | `/members/{pk}/remove` | `{remarks}` (required) — its seated President only, never himself |

**Elsewhere:** `POST /admin/organizations` refuses `PATHA_CHAKRA` (422 "A Patha Chakra is started with 'Apply for a Patha Chakra' ..."); a Patha Chakra event asks its ACTIVE members with a valid Parichaya Patra (`event_service.patha_chakra_members_sql`); its office bearers, by seat, may give the Patha Chakra Administrator role to its own members (`role_assignment.py`, server rule — no `ADMIN_ROLE_MANAGE` grant or screen yet).

Automated tests: `tests/api/test_patha_chakra_service.py` (DB-free), `tests/security/test_patha_chakra_security.py` (DB-free: the route list + 401 on every route), `tests/api/test_patha_chakra.py` and `tests/db/test_patha_chakra_schema.py` (need a database) — written, not run against the project DB.

---

# 12f3. Notice board (owner request 2026-12-21)

**Router prefix:** `/api/v1/notices` (`api/routers/notices.py`; rules in `api/services/notice_service.py`; schemas `api/schemas/notices.py`) — 16 endpoints, written 2026-12-21 (uncommitted; nothing run). Tables `ddl/17_notices/` (Phase 11k). Owner answers 2026-12-21: Kendra, Anchalika and Zilla admins post (Anchalika / Zilla for the Sakhas beneath them) and so do Sakha office bearers for their own Sakha; the poster CHOOSES the audience, inside their own reach; a notice can be pinned and never expires (it is archived); text, links and small files; a new notice raises the bell count.

**Auth:** reading is login-only (`get_current_user`); a member sees a notice when one of their organizations (home Sakha + every OPEN Sakha affiliation) is a target, or lies beneath a target that includes its sub-organizations — a notice that does not reach them is a 404, the same as one that does not exist. Posting needs `NOTICE_MANAGE` (NSS_ERP_ADMIN, KENDRA, ANCHALIKA, ZILLA and SAKHA admins; a Sakha's President / Secretary hold the Sakha admin role by seat, section 63) **and** admin scope: the notice's own organization (of type KENDRA / ANCHALIKA_SANGHA / ZILLA_SANGHA / SAKHA_SANGHA / SAKHA_ASANA) and every target must be inside the poster's scope (`actor_scope_org_pks`).

| Method | Path | Notes |
|---|---|---|
| GET | `/` | My notices, pinned first then newest; `?limit&offset`; each with `unseen`, `links`, `attachments` (details only, never bytes); returns `{items, total, unseen_count}` |
| GET | `/unseen-count` | The bell count: notices that reach me and I have not opened |
| POST | `/seen` | Mark every notice that reaches me as seen |
| GET | `/{pk}` | One notice (a member it reaches, or a poster whose scope holds its organization; a poster also gets `targets`) |
| POST | `/{pk}/seen` | I opened it |
| GET | `/{pk}/attachments/{apk}` | Download a file (`Content-Disposition: attachment`, `nosniff`, `no-store`) |
| GET | `/manage` | Notices of my scope, every status, with `targets`; `?status=PUBLISHED|ARCHIVED&q=` |
| GET | `/manage/reference` | `posting_organizations` (my scope's own Kendra / Anchalika / Zilla / Sakha organizations; the Kendra for the global authority) + `limits` |
| GET | `/manage/organizations` | Audience picker: organizations inside my scope that hold members (`?search=&limit=`) |
| POST | `/` | `{organization_pk, title, body, targets[{organization_pk, include_sub_organizations}], links[{label, url}], is_pinned}`; `NTC<n>`; at least one target; links https only, at most 5 |
| PATCH | `/{pk}` | Edit a PUBLISHED notice: `title`, `body`; `targets` / `links` that are sent REPLACE the old lists (old rows soft-deleted) |
| POST | `/{pk}/pin`, `/{pk}/unpin` | Pin / unpin (PUBLISHED only) |
| POST | `/{pk}/archive` | `{reason?}`; final; hidden from members, kept for the record; clears the pin |
| POST | `/{pk}/attachments` | `{file_name, content_type, data_base64}`; PDF / PNG / JPEG, 1 byte - 2 MB, bytes must match the type, at most 5 per notice; kept in PostgreSQL (`notice_attachment.file_data`, redacted from the audit log) |
| DELETE | `/{pk}/attachments/{apk}` | Take a file off a PUBLISHED notice (soft) |

**Errors:** 401 no JWT; 403 no `NOTICE_MANAGE` / out of scope; 404 unknown or not reaching me; 422 validation (no target, non-https link, bad / oversized / mismatched file, archived notice).

**Elsewhere:** `GET /foundation/festival-calendar/upcoming?limit=` (login only, `foundation.py`) feeds the member Home's Festivals card. Screens: the member dashboard Home card "Notice board" and the tab "Post a notice" (`notices.js`, `member-home.js`). Live feed: `notice`, `notice_target`, `notice_link`, `notice_attachment` (not `notice_seen`).

Automated tests: `tests/api/test_notice_service.py` (DB-free), `tests/security/test_notices_security.py` (DB-free: the route list + 401 on every route), `tests/ui/test_ui_notices.py` and `tests/ui/test_ui_member_home.py` (DB-free + node), `tests/api/test_notices.py` and `tests/db/test_notice_schema.py` (need a database) — written, not run.

---

# 12g. Module #22 — Assets & Property

**Router prefix:** `/api/v1/assets-property` (`api/routers/assets_property.py`, schemas in `api/schemas/assets_property.py`) — 26 endpoints. Backend implemented 2026-11-02 (uncommitted; not yet run against the project DB); admin UI (`admin.html` Properties / Assets tabs, `assets-property.js`) added 2026-11-02, never opened in a browser. Design: `docs/03_Solution/modules/assets_property/` (SOL-AP-001..005); implementation decisions: GDR-010 (`Proposed`).

**Auth (every endpoint):** `Authorization: Bearer` JWT. Reads need `ASSET_VIEW` (or `ASSET_MANAGE`); writes need `ASSET_MANAGE`. In addition, **admin scope on the record's EFFECTIVE custodian organization** (`actor_scope_org_pks` / `require_org_in_scope`): a scope-bounded admin sees and manages only records whose effective custodian is an organization inside their scope subtree. *Effective custodian* (owner decision 2026-11-03, GDR-010 §2F) = the organization of the ACTIVE custodianship, or — for a **DISPOSED property / RETIRED asset only**, whose custody the terminal transition ENDed — the organization of its most recently ENDED custodianship (one SQL definition, `_effective_custodian_join()`, used by detail, list rows, every filter and every scope check; a disposed/retired record therefore stays visible to — and only to — the admins who could see it before, and never becomes custodian-less). A record with **no** effective custodian is visible/manageable only by the global authority (NSS_ERP_ADMIN / NSS-WIDE / KENDRA scope); 403 `This record has no custodian, so only NSS-wide administrators can <action>.` Roles (owner decisions 2026-11-02): ADMIN, KENDRA, SAKHA and PATHA_CHAKRA admins hold VIEW + MANAGE; ANCHALIKA and ZILLA admins, AUDITOR and REPORT_VIEWER hold VIEW only (an Anchalika/Zilla admin sees the physical organizations beneath them through the admin-scope subtree rule but every write is 403); the KENDRA_MAHILA_SANGHA admin, ATTENDANCE_MARKER, ADVISORY_BOARD admin and members hold neither (403). No member/public exposure. Errors: 401 no/invalid JWT; 403 missing permission or out of scope (`You can only <verb> this <property|asset> within your admin scope.`); 404 unknown/archived record; 409 conflict (second active custodian, live record archive, duplicate document link); 422 validation / invalid lifecycle transition / unknown master-data code (`Unknown PROPERTY_TYPE value 'X'.`).

**`{kind}`** in a path is the literal `properties` or `assets` (anything else is 422). **Controlled values travel as master_data `value_code` strings** (`*_code`), resolved server-side; the lists are admin-extendable, read them with `GET /foundation/master-data?category_code=…` (needs `FOUNDATION_VIEW`, which every role holding `ASSET_VIEW` also holds): `PROPERTY_TYPE` (LAND, BUILDING, PREMISES, OTHER_IMMOVABLE), `ASSET_TYPE` (EQUIPMENT, FURNITURE, INSTRUMENT, ARTICLE, OTHER_MOVABLE), `CUSTODIANSHIP_END_REASON` (TRANSFER, DISSOLUTION_VESTING, ORGANIZATIONAL_CHANGE, OTHER, DISPOSED, RETIRED — the last two are reserved for the terminal event, a transfer using them is 422), `STATUTORY_OBLIGATION_TYPE` (LAND_REVENUE, MUNICIPAL_TAX, LAND_RECORD, OTHER), `MAINTENANCE_TYPE` (REPAIR_MINOR, REPAIR_MAJOR, IMPROVEMENT, ADDITION, ALTERATION, UPKEEP, OTHER), `ASSET_PROPERTY_DOCUMENT_RELATIONSHIP` (TITLE_DEED, LAND_RECORD, MAINTENANCE_CERTIFICATE, PHOTOGRAPH, OTHER), `ACQUISITION_METHOD` (PURCHASE, DONATION, GIFT, BEQUEST, TRANSFER_IN, CONSTRUCTION, OTHER; the value lists were accepted as seeded by the owner, 2026-11-03). Lifecycle `status` values are fixed (not master data). All UUIDs are strings. Dates are `YYYY-MM-DD`; `effective_from` / `performed_at` / `custodian_effective_from` may not be in the future (422). No financial fields exist anywhere.

**Lifecycle (SOL-AP-003; also enforced by DB triggers).** Property: `REGISTERED → ACTIVE ⇄ UNDER_MAINTENANCE`, `ACTIVE|UNDER_MAINTENANCE → DISPOSED` (terminal). Asset: `REGISTERED → IN_CUSTODY ⇄ UNDER_MAINTENANCE`, `IN_CUSTODY|UNDER_MAINTENANCE → RETIRED` (terminal). REGISTERED advances to ACTIVE / IN_CUSTODY **automatically when the first custodian is assigned** (at registration or via `custodianships`); it cannot be advanced without a custodian. A custody transfer never changes status. Disposal/retirement is *recorded* here (the Governance approval reference goes in `remarks`, kept in the audit trail), never approved. **Disposal / retirement closes custody (owner decision 2026-11-03, GDR-010 §2F):** moving to DISPOSED / RETIRED ENDs the ACTIVE custodianship in the SAME transaction (`effective_to` = the transition date, end reason `DISPOSED` / `RETIRED`); the record keeps reporting that organization as its last custodian (`custodian_is_last`, below). A DISPOSED/RETIRED record accepts no further custody assignment/transfer (422, AP-046/047; also a DB trigger).

### Properties (`/properties`) and assets (`/assets`) — 6 endpoints each

| Method | Path | Auth | Request → Response |
|---|---|---|---|
| POST | `/properties` | `ASSET_MANAGE` + scope on `custodian_organization_pk` | Body `PropertyCreate`: `property_name` (req, ≤200), `property_type_code` (req), `location_description`, `holding_arrangement` (free text, recorded/legal holder — not the custodian), `notes` (each ≤2000, optional), `acquired_at` (date), `belongs_to_organization_pk` (uuid, optional; any ACTIVE organization — see "Belongs to" below), `acquisition_method_code` (optional ACQUISITION_METHOD code — see "Acquisition method" below), `custodian_organization_pk` (uuid; **required for scope-bounded admins**, optional only for NSS-wide admins → record starts REGISTERED with no custodian), `custodian_effective_from` (default today). → **201** `PropertyResponse` (`property_id` = `PROP<n>`, `status` ACTIVE when a custodian was given else REGISTERED). 403 foreign custodian org; 422 missing custodian (scoped admin) / unknown type / unknown org. |
| GET | `/properties` | `ASSET_VIEW` + scope | Query: `q` (name / id / location, case-insensitive substring), `type_code`, `status`, `custodian_organization_pk` (403 if outside scope), `include_sub_organizations` (bool, default false; with `custodian_organization_pk` matches that organization AND its whole subtree, still limited to the caller's scope; ignored without a custodian filter), `belongs_to_organization_pk` (uuid; only records attributed to that organization — ANDed with the custodian-scope clause, never widens visibility; no scope check on the value itself), `acquisition_method_code` (ACQUISITION_METHOD code; informational filter, ANDed with the scope clause), `page` (≥1, default 1), `page_size` (1–100, default 20). → `{items: PropertyResponse[], total, page, page_size}`; newest first; scope-bounded admins see only records whose effective custodian (active, or last for a DISPOSED/RETIRED record) is in scope. |
| GET | `/properties/{entity_pk}` | `ASSET_VIEW` + scope | → `PropertyResponse`: `property_pk, property_id, property_name, property_type_code, property_type_name, status, location_description, holding_arrangement, notes, acquired_at, current_custodianship_pk, current_custodian_organization_pk, current_custodian_organization_name, current_custodian_since, created_at, updated_at, belongs_to_organization_pk, belongs_to_organization_name` (both null when unset), `acquisition_method_code, acquisition_method_name` (null when unset), `custodian_is_last, custodian_ended_at` (see "Effective custodian fields" below). |
| PATCH | `/properties/{entity_pk}` | `ASSET_MANAGE` + scope | Body `PropertyUpdate` (any of `property_name`, `property_type_code`, `location_description`, `holding_arrangement`, `notes`, `acquired_at`, `belongs_to_organization_pk`, `acquisition_method_code`; only keys present are applied, `null` clears optional fields, name/type cannot be null; `status`/ids are ignored). Empty body → 422. → `PropertyResponse`. |
| POST | `/properties/{entity_pk}/transition` | `ASSET_MANAGE` + scope | Body `{status, remarks?}` (target status; `remarks` ≤2000, e.g. Governing Body decision reference). `DISPOSED` also ENDs the active custodianship in the same transaction (end reason `DISPOSED`). → `PropertyResponse`. 422 on unknown/invalid/terminal/same-status transition or REGISTERED without custodian. |
| DELETE | `/properties/{entity_pk}` | `ASSET_MANAGE` + scope | Soft-delete (archive); only while REGISTERED (registered in error) or DISPOSED; 409 for a live record. → `{message}`. Archived records 404 everywhere. |
| POST | `/assets` | as property | Body `AssetCreate`: `asset_name` (req), `asset_type_code` (req), `location_description`, `condition` (free text), `notes`, `acquired_at`, `belongs_to_organization_pk`, `acquisition_method_code`, `custodian_organization_pk`, `custodian_effective_from`. → **201** `AssetResponse` (`asset_id` = `AST<n>`, status IN_CUSTODY when a custodian was given). |
| GET | `/assets` | as property | Same filters (`type_code` = ASSET_TYPE code). → `{items: AssetResponse[], total, page, page_size}`. |
| GET | `/assets/{entity_pk}` | as property | → `AssetResponse`: `asset_pk, asset_id, asset_name, asset_type_code, asset_type_name, status, location_description, condition, notes, acquired_at, current_custodianship_pk, current_custodian_organization_pk, current_custodian_organization_name, current_custodian_since, created_at, updated_at, belongs_to_organization_pk, belongs_to_organization_name, acquisition_method_code, acquisition_method_name, custodian_is_last, custodian_ended_at`. |
| PATCH | `/assets/{entity_pk}` | as property | Body `AssetUpdate` (`asset_name`, `asset_type_code`, `location_description`, `condition`, `notes`, `acquired_at`, `belongs_to_organization_pk`, `acquisition_method_code`). → `AssetResponse`. |
| POST | `/assets/{entity_pk}/transition` | as property | Body `{status, remarks?}`. → `AssetResponse`. `RETIRED` also ENDs the active custodianship (see Lifecycle). |
| DELETE | `/assets/{entity_pk}` | as property | Archive while REGISTERED or RETIRED. → `{message}`. |

**"Belongs to" (owner-directed 2026-11-02, GDR-010 §2D).** `belongs_to_organization_pk` (nullable) on `POST`/`PATCH` of both kinds names the organization the property/asset belongs to when that differs from its physical custodian, e.g. an asset belonging to the Mahila Sangha but held under the supervision of the Kendra Sangha (custodian = Kendra, belongs to = Mahila Sangha). It is **informational only**: any organization type is allowed (Mahila incl. central, Kumari, Sevak, Paribarik, Zilla, Anchalika …), the only check is that the organization exists and is active (**422** `Belongs-to organization not found.`), there is no scope check on it and it never affects authorization, scope, the custodian rule, custodianship or the lifecycle; a custody transfer leaves it unchanged. `PATCH` with `null` clears it, omitting the key leaves it as is. Responses carry `belongs_to_organization_pk` and `belongs_to_organization_name`. Example: `POST /assets {"asset_name": "Harmonium", "asset_type_code": "INSTRUMENT", "custodian_organization_pk": "<Kendra>", "belongs_to_organization_pk": "<Mahila Sangha>"}`.

**Acquisition method (owner-directed 2026-11-03, GDR-010 §2E).** `acquisition_method_code` (optional) on `POST`/`PATCH` of both kinds records HOW the record was acquired (AP-023), from master-data category `ACQUISITION_METHOD` (PURCHASE and DONATION are grounded in the source documents; GIFT, BEQUEST, TRANSFER_IN, CONSTRUCTION, OTHER are candidates; admin-extendable). Unknown code → **422** `Unknown ACQUISITION_METHOD value '<code>'.`; `null` clears it on PATCH; omitting the key leaves it as is. **Informational only** — no effect on authorization, scope, the custodian rule or the lifecycle. Responses carry `acquisition_method_code` / `acquisition_method_name`; the list endpoints accept the filter `acquisition_method_code`.

**Effective custodian fields (owner decision 2026-11-03, GDR-010 §2F).** `current_custodianship_pk`, `current_custodian_organization_pk`, `current_custodian_organization_name` and `current_custodian_since` keep their names and carry the *effective* custodian (active, or — for a DISPOSED/RETIRED record — the last one). Two fields flag it: `custodian_is_last` (bool; `true` only on a DISPOSED/RETIRED record whose custodianship was ended by the terminal event, else `false`) and `custodian_ended_at` (date the custody ended, null while the custodian is active). A UI shows "Last custodian" plus a Disposed/Retired badge when `custodian_is_last`. The full history (including the ENDED row with end reason `DISPOSED`/`RETIRED`) stays in `GET …/custodianships`. The `custodian_organization_pk` / `include_sub_organizations` list filters match the effective custodian.

### Custodianship (`{kind}` = properties \| assets) — 3 endpoints

**Custodian type rule (owner rule 2026-11-02, GDR-010 §2C).** Property and assets are held only by PHYSICAL organizations: `SAKHA_SANGHA`, `SAKHA_ASANA`, `PATHA_CHAKRA`, `KENDRA`, `NILACHALA_KUTIRA`, `SMRUTI_MANDIRA`. Naming any other organization (Anchalika/Zilla Sangha, Kumari/Sevak/Mahila/Paribarik wings, Advisory Board) as custodian — in `POST /properties`, `POST /assets`, `POST …/custodianships` or `POST …/custodianships/transfer` — returns **422** `<Custodian|New custodian> organization '<name>' is a <type name> (<TYPE_CODE>); property and assets are held by physical organizations (Sakha, Patha Chakra, Kendra, Nilachala Kutira, Smruti Mandira). Assign it to the Sakha or other physical organization instead.` The check precedes the scope check; the DB trigger `trg_custodianship_custodian_guard` is the backstop.


| Method | Path | Auth | Request → Response |
|---|---|---|---|
| GET | `/{kind}/{entity_pk}/custodianships` | `ASSET_VIEW` + scope | Full custody history, newest first. → `{items: CustodianshipResponse[], total}`; `CustodianshipResponse`: `custodianship_pk, property_pk, asset_pk` (one is null), `custodian_organization_pk, custodian_organization_name, status` (ACTIVE\|ENDED), `effective_from, effective_to, end_reason_code, end_reason_name, notes, created_at`. Exactly one ACTIVE row is the current custodian — except on a DISPOSED/RETIRED record, where nothing is ACTIVE and the newest ENDED row (end reason `DISPOSED`/`RETIRED`) is the last custodian. |
| POST | `/{kind}/{entity_pk}/custodianships` | `ASSET_MANAGE` + scope (⇒ NSS-wide only, since it targets a custodian-less record) | Assign the FIRST custodian. Body `{custodian_organization_pk, effective_from?, notes?}`. → **201** `CustodianshipResponse` (status ACTIVE); advances REGISTERED → ACTIVE/IN_CUSTODY. 409 if an ACTIVE custodian exists (use transfer); 422 for a DISPOSED/RETIRED record. |
| POST | `/{kind}/{entity_pk}/custodianships/transfer` | `ASSET_MANAGE` + scope over BOTH the current and the new custodian | Body `{new_custodian_organization_pk, end_reason_code? (default TRANSFER; use DISSOLUTION_VESTING for statutory vesting; DISPOSED/RETIRED are reserved → 422), effective_from? (default today; not future; not before the current custodianship began), notes?, location_description? (optional, updates the record's location in the same transaction)}`. Closes the current custodianship (ENDED, `effective_to`, end reason) and opens a new ACTIVE one; status unchanged. → **201** `{previous: CustodianshipResponse, current: CustodianshipResponse}`. 409 no current custodian; 422 same organization / terminal record / bad reason or date. After the transfer the record leaves the former custodian's scope. |

### Maintenance records — 4 endpoints

| Method | Path | Auth | Request → Response |
|---|---|---|---|
| GET | `/{kind}/{entity_pk}/maintenance-records` | `ASSET_VIEW` + scope | → `{items: MaintenanceResponse[], total}` (newest `performed_at` first). |
| POST | `/{kind}/{entity_pk}/maintenance-records` | `ASSET_MANAGE` + scope | Body `{maintenance_type_code (req), description?, performed_at?, notes?}`. → **201** `MaintenanceResponse`: `maintenance_record_pk, property_pk, asset_pk` (one null), `maintenance_type_code, maintenance_type_name, description, performed_at, notes, created_at`. Records what was done; no cost fields, no status change. |
| PATCH | `/maintenance-records/{record_pk}` | `ASSET_MANAGE` + scope (via the parent) | Body `{maintenance_type_code?, description?, performed_at?, notes?}` → `MaintenanceResponse`; the parent cannot change. |
| DELETE | `/maintenance-records/{record_pk}` | `ASSET_MANAGE` + scope | Soft-delete → `{message}`. |

### Statutory records — property only (AP-040), 4 endpoints (there is **no** asset route; `/assets/{pk}/statutory-records` is 404)

| Method | Path | Auth | Request → Response |
|---|---|---|---|
| GET | `/properties/{entity_pk}/statutory-records` | `ASSET_VIEW` + scope | → `{items: StatutoryRecordResponse[], total}`; `StatutoryRecordResponse`: `property_statutory_record_pk, property_pk, obligation_type_code, obligation_type_name, description, reference_number, notes, created_at`. |
| POST | `/properties/{entity_pk}/statutory-records` | `ASSET_MANAGE` + scope | Body `{obligation_type_code (req), description?, reference_number? (≤100), notes?}` → **201** `StatutoryRecordResponse`. Identifies the obligation only; payment is Finance's. |
| PATCH | `/statutory-records/{record_pk}` | `ASSET_MANAGE` + scope | Body `{obligation_type_code?, description?, reference_number?, notes?}` → `StatutoryRecordResponse`. |
| DELETE | `/statutory-records/{record_pk}` | `ASSET_MANAGE` + scope | Soft-delete → `{message}`. |

### Document links (Foundation `document_master`) — 3 endpoints

| Method | Path | Auth | Request → Response |
|---|---|---|---|
| GET | `/{kind}/{entity_pk}/documents` | `ASSET_VIEW` + scope | → `{items: DocumentLinkResponse[], total}`; `DocumentLinkResponse`: `link_pk, property_pk, asset_pk` (one null), `document_master_pk, document_type_code, document_name, document_number, relationship_type_code, relationship_type_name, notes, created_at`. |
| POST | `/{kind}/{entity_pk}/documents` | `ASSET_MANAGE` + scope | Body `{document_master_pk (req, must be an active document_master row), relationship_type_code?, notes?}` → **201** `DocumentLinkResponse`. 409 if already attached; 422 unknown document / relationship code. Files are not uploaded here — the document must already exist in the Foundation registry. |
| DELETE | `/{kind}/{entity_pk}/documents/{link_pk}` | `ASSET_MANAGE` + scope | Detach (soft-delete the link; the document stays) → `{message}`. The same document can be re-attached later. |

**Audit:** every write is recorded by the DB audit trigger (`system_event_log` + `field_change_log`, AP-071) and by `log_audit()` with `module = 'assets_property'` (actions `CREATE`, `UPDATE`, `DELETE`, `STATUS_CHANGE`, `TRANSFER`). Automated tests: `tests/db/test_assets_property_schema.py` (104 collected), `tests/api/test_assets_property.py` (81), `tests/security/test_assets_property_security.py` (208) — written but never run against the project DB.

---

# 13. Tier 5 — Audit

**Router prefix:** `/api/v1/audit` — 5 endpoints, `require_permission("AUDIT_VIEW")` (seeded to
`NSS_ERP_ADMIN`, `NSS_ERP_KENDRA_ADMIN`, `NSS_ERP_AUDITOR`), read-only pool.

| # | Method | Path | Filters | Description |
|---|---|---|---|---|
| 108 | GET | `/change-log` | `table_name`, `record_pk`, `field_name`, `changed_by_sangha_sevi_pk`, `changed_from`, `changed_to`, `limit`, `offset` | Paginated read of `nss.field_change_log` |
| 108a | GET | `/events` | `table_name`, `action`, `module`, `record_pk`, `actor_sangha_sevi_id`, `is_success`, `event_from`, `event_to`, `q`, `sort` (`asc`/`desc`), `limit`, `offset` | System event log explorer. Returns `{items, total, total_capped, event_from, limit, offset}`; without `event_from` and `record_pk` only the last 24 h are searched; `total` is exact up to 10,000 |
| 108b | GET | `/events/facets` | -- | Distinct `tables`, `actions`, `modules` of the last 30 days (filter dropdowns) |
| 108c | GET | `/events/{system_event_log_pk}` | -- | One event incl. its JSONB `detail`; 404 if unknown. Field-level rows of the same transaction: `/change-log` with `changed_from = changed_to = event_at` |
| 108d | GET | `/live-change-markers` | -- | Every `nss.live_change_marker` row (most recent `change_seq` first) with `on_live_whitelist`, plus `latest_change_seq`, `latest_table_name`, `whitelist_size`, `whitelist_without_marker`, `server_time` |

---

# 14. Frontend Routes

| Path | Description | HTML File |
|---|---|---|
| `/` | 302 redirect to `/login` | -- |
| `/login` | Login page | `login.html` |
| `/register` | Self-registration page | `register.html` |
| `/dashboard` | Member Dashboard (Personal, Membership, Family, Attendance, Governance, Documents tabs + an Org Dashboard for holders of an admin scope — tabs are built from the caller's role scopes) | `dashboard.html` |
| `/admin` | Administration console (Users, User Detail, Create User, Create Sangha-Sevi, Password, Create Organization, Organizations, Assign Sakhas, Registration Approvals, Geo Approvals, Person Directory, Member Directory, Organization Hierarchy, Org Dashboard, Reference Data, Geography, System Settings tabs; for `AUDIT_VIEW` holders the Audit & Diagnostics group: System Event Log `#auditEvents`, Live Change Markers `#liveMarkers`) | `admin.html` |
| `/forgot-password` | **No standalone page by design** — the forgot/reset flow is inline on `/login` (`login.html`) | -- |
| `/docs` | Swagger UI (OpenAPI) | auto-generated |
| `/redoc` | ReDoc | auto-generated |

The six original Tier 0-4 verification-page routes (`/` → `index.html`, `/foundation`,
`/organization`, `/person`, `/family`, `/membership`) were retired along with their HTML/JS
files; each tier's UI now lives in a tab of `admin.html` or `dashboard.html` — Bootstrap RBAC →
System Settings, Foundation → Reference Data + Geography, Organization → Organizations +
Organization Hierarchy, Person → Person Directory, Family → `dashboard.html`'s Family tab,
Membership → `dashboard.html`'s Membership tab plus `admin.html`'s Member Directory tab.

Every served page has its `/assets/js/*.js` and `/assets/css/*.css` references rewritten to
`?v=<content hash>` per request (`api/main.py::_serve_page()`), so the long-cached assets never go
stale; the HTML itself is `Cache-Control: no-store`.

Frontend routes are excluded from OpenAPI schema (`include_in_schema=False`).

`/docs` and `/redoc` can be disabled via `DISABLE_DOCS=true` environment variable.

---

# 12h. Tier 12 — Finance

**Router prefix:** `/api/v1/finance` (`api/routers/finance.py` 31 endpoints, `finance_setup.py` 17 — accounts, finance heads, contributions, events and the gateway checklist, `finance_upi.py` 15 — UPI payment requests, webhook and member payment, `finance_authority.py` 6 — Bye-Law disbursement authority, `finance_approval.py` 13 — the approval chain for entries and transfers, `finance_approval_rules.py` 10 — approval rules as data and their change control, `finance_receipt_pdf.py` 3 — PDF receipts, `finance_budget.py` 10 — the Kendra annual budget; schemas in `api/schemas/finance.py`) — 122 endpoints across the 11 finance routers incl. `finance_sinking.py` 7, `finance_closing.py` 2 and `finance_audit.py` 8 (2026-12-02). On `develop` (unreleased; `develop` = `feature/tier12-finance`); the database suites have run in the owner's DB but the newest additions are unconfirmed. Design: `docs/03_Solution/modules/finance/` (SOL-FIN-001..005).

**Auth (every endpoint):** `Authorization: Bearer` JWT. Reads need any of `FINANCE_VIEW` / `FINANCE_MANAGE` / `FINANCE_APPROVE`; record / edit / submit need `FINANCE_MANAGE`; approve / post / execute / reject / cancel (approved items) / open and close years need `FINANCE_APPROVE`. Plus **admin scope on the Financial Scope's organization**; a scope with no organization and the financial years themselves are global-authority only. Every `/transition` endpoint is gated on MANAGE-or-APPROVE before any lookup, then on the step's own permission.

| Method | Path | Purpose |
|---|---|---|
| GET | `/reference` | Pick-lists (payment methods from `master_data`), status sets and the lifecycle table the UI renders its buttons from; `finance_admin`, `kendra_side` and (owner 2026-12-09) `mahila_organization` {organization_pk, organization_name} when the caller's scope reaches the central Mahila Sangha |
| GET | `/summary` | Posted income/expense, pending work, per-fund balances, per-category totals (`financial_year_pk`, `financial_scope_pk` optional) |
| GET | `/my-pranami` | **Login only** (any member): the caller's OWN posted/settled income under Pranami heads (`finance_head.is_pranami`) linked to them, newest first, each with its ISSUED receipts. No id parameter (identity from the token); returns no descriptions, funds or other members. Backs the member dashboard's "Pranami" tab |
| GET / POST | `/years` | List / create (`start_year` -> 01 Apr..31 Mar). **A new year is created only when the latest year is `CLOSED`, and only the very next one** (422 "…is OPEN; a new financial year can be created only when the last one is CLOSED" / "…one after another"; an existing year is still 409; the first year may be any). Global authority only |
| POST | `/years/{pk}/transition` | PLANNED -> OPEN -> CLOSING -> CLOSED (close blocked by unfinished work). **Opening a year, or closing one while a later year is already open, moves the DRAFT / ACTIVE scopes of closed earlier years - and with them their funds - on to the open year**; the response then carries `carried_over` (`to_year_code`, `scopes`, `funds`, `scope_codes`). Spans-years scopes and CLOSING / CLOSED scopes stay |
| GET / POST | `/scopes` | List (filters `q`, `scope_type`, `status`, `organization_pk`, `financial_year_pk`) / create (DRAFT) `scope_code` is optional on create: left out, it is made from the Sangha's code (short code, else organization code) + the scope type's short code (`EKM-ORG`, `EKM-EVT`, `EKM-SPL`, `EKM-RSTR` - master data, category `SCOPE_TYPE_CODE`, returned by `GET /reference` as `scope_type_codes`), numbered when taken; the name plays no part; `activate: true` creates it `ACTIVE` instead of `DRAFT`. **Creating needs a finance administrator**: the Sakha's seated Treasurer / President / Secretary (their own Sakha), an admin given a Finance role (within its scope), or the NSS ERP Administrator; any other admin gets 403. |
| GET / PATCH | `/scopes/{pk}` | Detail / rename, year, parent (no cycles) |
| POST | `/scopes/{pk}/transition` | DRAFT -> ACTIVE -> CLOSING -> CLOSED |
| GET / POST | `/funds` | List (filters: `q`, `financial_scope_pk`, `organization_pk` — the funds of one Sangha's scopes, `fund_type`, `status`, `is_restricted`; sorted by name) / create (restricted funds need a purpose; a Sinking Fund names its Sakha) `fund_code` is optional on create: left out, it is the Sangha's code + the fund type's short code (`EKM-GEN`; the codes are master data, category `FUND_TYPE_CODE` - `GEN SINK PUB SPEC SUBS PRAN DON GRNT PROP MISC` as seeded - returned by `GET /reference` as `fund_type_codes`), numbered when the scope already has one of that type. `activate: true` on create makes it `ACTIVE`, only when its scope is `ACTIVE` (otherwise it stays `DRAFT`). **Creating needs a finance administrator**: the Sakha's seated Treasurer / President / Secretary (their own Sakha), an admin given a Finance role (within its scope), or the NSS ERP Administrator; any other admin gets 403. |
| GET / PATCH | `/funds/{pk}` | Detail incl. `balance` / edit |
| POST | `/funds/{pk}/transition` | DRAFT -> ACTIVE -> INACTIVE |
| GET / POST | `/transactions` | List (filters `q`, year, scope, fund, type, category, status, person, `date_from`/`date_to`) / record a DRAFT |
| GET / PATCH | `/transactions/{pk}` | Detail (with `receipted_amount` / `paid_amount`) / edit a DRAFT |
| POST | `/transactions/{pk}/transition` | DRAFT -> PENDING_APPROVAL -> APPROVED -> POSTED -> SETTLED; REJECTED / CANCELLED need remarks; the creator may not approve (super administrator excepted) |
| POST | `/transactions/{pk}/receipts` | Draft a receipt (POSTED/SETTLED INCOME; total never above the amount) |
| GET | `/receipts` | List (`financial_transaction_pk`, `status`, `q`) |
| POST | `/receipts/{pk}/transition` | DRAFT -> ISSUED -> CANCELLED (reason required) |
| POST | `/transactions/{pk}/payments` | Draft a payment (APPROVED/POSTED/SETTLED EXPENSE) |
| GET | `/payments` | List |
| POST | `/payments/{pk}/transition` | DRAFT -> APPROVED -> INITIATED -> COMPLETED; CANCELLED needs remarks |
| GET / POST | `/transfers` | List / draft (scope over BOTH ends; two different ACTIVE scopes) |
| GET | `/transfers/{pk}` | Detail |
| POST | `/transfers/{pk}/transition` | DRAFT -> PENDING_APPROVAL -> APPROVED -> EXECUTED -> COMPLETED; a transfer cannot exceed the source fund's balance |

Creating or editing a transaction accepts `sangha_sevi_id` (e.g. `SS12`), which resolves `sangha_sevi_pk` + `person_pk` (422 if unknown, 403 if the member is outside the caller's admin scope; null/blank unlinks on PATCH). Receipts and payments carry `payment_method_code` (`master_data` category `PAYMENT_METHOD`: CASH, CHEQUE, BANK_TRANSFER, UPI, DEMAND_DRAFT, OTHER; unknown -> 422) and `instrument_reference` (UPI transaction id / cheque no.). Money is a decimal string with at most two decimals, strictly positive.

### Accounts, finance heads and UPI (`finance_setup.py`, `finance_upi.py`)

Finance heads are the per-Sangha catalogue of what money is collected or spent for (`finance_head`; `organization` NULL = Kendra template, a Sangha adopts copies). A head's code, direction, restriction and organization are immutable once created; `financial_transaction.transaction_category` is a snapshot of the head code. Receiving accounts hold only the last 4 digits; `gateway_credential_ref` is the NAME of a server-side credential set (`UPI_<REF>_KEY_ID/_KEY_SECRET/_WEBHOOK_SECRET` in the environment) — no secret is stored or returned.

**Auth:** config (accounts, heads, contributions, events, the Treasurer's limit) = `FINANCE_CONFIGURE` (owner 2026-11-17: it approves nothing; held through the finance roles - the NSS ERP Administrator, `NSS_ERP_SAKHA_TREASURER`, `NSS_ERP_SAKHA_FINANCE_ADMIN`, `NSS_ERP_KENDRA_FINANCE_ADMIN`; no Kendra / Sakha / Anchalika / Zilla / Patha Chakra ADMIN role carries any `FINANCE_*` permission since 2026-11-22); posting a held payment = `FINANCE_APPROVE`; creating / refreshing / mock-paying payment requests = `FINANCE_MANAGE`; reads = any FINANCE permission; all with admin scope on the owning organization. `/gateway/webhook/{provider}` is unauthenticated but verifies an HMAC-SHA256 signature (constant time) and is rate-limited (`UPI_WEBHOOK_RATE_LIMIT`). `/my-pranami/*` are login-only and act only on the caller.

| Method | Path | Purpose |
|---|---|---|
| GET / POST | `/accounts` | List / create a receiving account (last-4, IFSC, VPA, credential reference name; one default per organization) |
| GET / PATCH | `/accounts/{pk}` | Detail / edit |
| POST | `/accounts/{pk}/transition` | Activate / deactivate |
| GET / POST | `/heads` | List (filters organization, direction, template, status) / create a head (restricted needs a purpose; Pranami and UPI heads are income-only; UPI needs a collection scope + account) |
| POST | `/events` | Set up an event a Sangha collects for (e.g. Rasa) in ONE call: an ACTIVE `EVENT` financial scope owned by the Sangha + a member-payable UPI head collecting into it (`FINANCE_CONFIGURE` + admin scope; all-or-nothing). Switch the head off (`/heads/{pk}/transition`) to stop collecting. `GET /heads?events_only=true` lists them |
| POST | `/contributions` | The SIMPLE way to add a head (owner 2026-11-15): name, optional fixed amount + `due_period` (`YEARLY`/`MONTHLY`/`ONE_TIME`), `allow_part_payment`. The server sets code, INCOME, member-visible, UPI, the Sangha's scope and its default receiving account. `applies_to=ALL_SAKHAS` (Kendra only) makes the head a SOURCE that collects nothing; every active Sakha gets its own copy collecting into that Sakha's account. `FINANCE_CONFIGURE` + admin scope; every row written is audited |
| POST | `/heads/adopt-templates` | Copy selected Kendra templates into a Sangha (idempotent; existing codes skipped) |
| GET / PATCH | `/heads/{pk}` | Detail / edit the mutable fields (name, description, amount and schedule, Pranami, online collection, scope, fund, account, approval options; a Sakha's copy of a Kendra head only its account; an all-Sakhas head no collection targets). Turning Pranami ON switches online collection on (422 "payable online" without a scope + account) |
| DELETE | `/heads/{pk}` | Delete a head nothing has used — a SOFT delete (`is_active = FALSE`, audited). 409 while a transaction, UPI request or request line names it (switch it off instead); 403 for a Sakha's copy of a Kendra head; an unused all-Sakhas head removes its unused copies too. `FINANCE_CONFIGURE` + scope |
| POST | `/heads/{pk}/transition` | Activate / deactivate |
| POST | `/heads/{pk}/sync-copies` | All-Sakhas source: give every Sakha its copy and refresh the existing ones (idempotent, audited; on a source, status changes also move every copy) |
| POST | `/heads/{pk}/portal` | Open / close an INCOME head's payment portal (`{open: bool}`): open = member-visible (Pranami tab) and payable by UPI into the Sangha's default receiving account (422 when it has none); a head for every Sakha is opened by giving each Sakha its copy and is stopped by switching it off; `POST /contributions` takes `open_portal` (default true; false = created closed). `FINANCE_CONFIGURE` + scope | `PortalToggle` also carries `due_date` (required with a fixed amount; a Sakha's copy follows the Kendra's date); closing only stops new payments and never hides History. `GET /my-pranami/heads` lists only heads whose portal is OPEN and adds `due_date` / `overdue`.
| GET | `/gateway/readiness` | Go-live checklist for a payment gateway: per provider whether it is enabled on this server, the exact webhook URL and events to register in the provider's dashboard, how many receiving accounts in the caller's scope use it / are ready, whether that URL is publicly reachable (https, not localhost), the payment window against the provider's minimum, and the credential set NAMES in use. Names and URLs only - never a key. `FINANCE_CONFIGURE` |
| POST | `/my-pranami/requests/{pk}/demo-pay` | DEMO ONLY (404 unless the MOCK provider is enabled): the signed-in member completes their OWN waiting MOCK payment through the real webhook handler (booking, receipt, audit are real; no money moves). The MOCK gateway needs no credential environment variables - its built-in set is derived from the server secret, and a MOCK-only server auto-creates each Sangha's "Demo UPI account" when its first portal is opened. Login only |
| POST | `/my-pranami/requests/{pk}/cancel` | The member cancels their OWN unpaid payment request (CREATED/PENDING -> CANCELLED, audited; anyone else's is a plain 404, an already-final one is returned unchanged). It stops counting as "waiting for the bank". A real gateway link may stay payable until it expires: a payment that still arrives is recorded as PAID and held for review, never auto-booked. Each card of `GET /my-pranami/heads` carries `pending_request_pk` (the newest waiting request) so the page can resume or cancel it. Login only |
| GET | `/my-pranami/requests` | The signed-in member's OWN unpaid, unexpired payment requests, newest first, each with `asked_by_name` (who asked; null for one the member started) and `note` - so a request an admin typed against the member's name shows in their Pranami tab by itself (live refresh on `upi_payment_request`). No id parameter. Login only |

**Sakha approval chain (owner decision 2026-11-17, generalised to rules as data 2026-11-30; `api/routers/finance_approval.py`, rules in `api/services/finance_approval.py`).** For a Sakha / Sakha Asana only (the Kendra and central Mahila keep the Bye-Law controls; other levels have no rule, FIN-BR-044): income on a head flagged `skips_approval` posts when submitted; any other entry is approved by the **seated Treasurer first, then the seated President** (whoever Governance says sits or acts in the seat; an empty seat waits); the Treasurer alone approves a spend within the head's `treasurer_limit` (else the Sakha's default); every spend needs bills that add up to its amount; the authority is the SEAT, never a permission or the super administrator.

| Method | Path | Purpose |
|---|---|---|
| GET / PUT | `/approval-policy` | The Sakha's default Treasurer limit (`FINANCE_VIEW` + scope / `FINANCE_CONFIGURE` + scope; Sakha only, 422 otherwise; audited with old and new value) |
| GET / POST | `/transactions/{pk}/bills` | List / add a bill (vendor, number, date, amount, optional `https` link; no file upload yet). Add needs `FINANCE_MANAGE` + scope and the entry still a DRAFT spend |
| DELETE | `/transactions/{pk}/bills/{bill_pk}` | Remove a bill (soft delete, DRAFT only, audited) |
| GET | `/transactions/{pk}/approval` | Where the entry stands: what it needs, the steps taken, who must act next, what blocks it, what still stops submission |
| GET | `/my-approvals` | **Login only.** The entries waiting for the caller NOW (their seat is the one the next step needs), with the bills and the steps so far |
| POST | `/transactions/{pk}/approve` · `/reject` | **Login only; the seat is checked.** Approve or reject the next step (a rejection needs remarks). The last approval approves AND posts the entry; the ordinary `/transition` to `APPROVED` is refused (422) for a Sakha entry |
| GET | `/transfers/{pk}/approval` | `FINANCE_VIEW` + scope. Where a Sakha transfer stands in the SENDING Sakha's chain (`applies`, `requires`, `limit`, `steps`, who is next) |
| GET | `/my-transfer-approvals` | **Login only.** The transfers waiting for the caller NOW (their seat in the sending Sakha is the one the next step needs) |
| POST | `/transfers/{pk}/approve` · `/reject` | **Login only; the seat of the SENDING organization is checked** (owner 2026-11-27, rules as data since 2026-11-30). Approved by the steps of that organization's `TRANSFER` rule (a Sakha: Treasurer then President; the Kendra and the central Mahila Sangha: Treasurer then Secretary per the Bye-Law). The approver is whoever Governance says sits in the seat, or has been named to act on its behalf (recorded as acting on behalf); nobody else stands in - an empty seat waits until Governance fills it (owner 2026-12-01). One person holding both seats approves once for both. A rejection needs remarks. The last approval moves the transfer to `APPROVED` (execution stays an ordinary step); the ordinary `/transfers/{pk}/transition` to `APPROVED` is refused (422) for an organization that has a rule. The receiving organization takes no part. `POST /transactions/{pk}/payments` for an organization with a rule follows the expense's approval (no steps of its own): a payment for MORE than the approved amount, or for a DIFFERENT person than the entry names, needs a `deviation_note` (422 without it; stored on the payment and in the audit event); an organization with no rule keeps the hard cap |
| GET | `/approval-rules?organization_pk&record_kind` | `FINANCE_VIEW` + scope. The rule in force for an organization (its own copy, else its type's default): steps with seat, body type, source label (`SOURCE_DERIVED` = Bye-Law, locked), `can_propose`, any open proposal |
| GET | `/approval-rules/defaults?organization_type_code&record_kind` | `FINANCE_VIEW`. The starting rule of an organization type |
| GET | `/approval-rules/types` | `FINANCE_VIEW`. The organization types that have a default rule (for the level picker). `GET /approval-rules` and `/defaults` also return `seat_options` (the seats a step or a cover may name) |
| POST | `/approval-rule-changes` | **Login only; the authority is checked inside.** Propose new steps for an organization's own copy (that organization's President by seat, or its administrator: `FINANCE_CONFIGURE` inside the admin scope) or for a level default (the NSS ERP Administrator). Refused (422): gaps in the step numbers, a first step that is not the Treasurer, the same seat in two steps, a seat that is not a post of the Governing Body (asked of Governance: a Sakha has President, Secretary and Treasurer), any change to a locked Bye-Law row, nothing changed, an unknown seat or body type. 409 when a proposal for the same target and kind is already open. When the proposer IS the approver (the organization's President, or for a default the Kendra President) the change takes effect at once. The replaced rows are superseded, never deleted |
| GET | `/approval-rule-changes` · `/approval-rule-changes/{pk}` | `FINANCE_VIEW` + scope (a level default: the NSS ERP Administrator). `can_decide` / `can_withdraw` say what the caller may do |
| GET | `/my-rule-approvals` | **Login only.** The proposals waiting for the caller's approval (the caller sits in the approver's seat now) |
| POST | `/approval-rule-changes/{pk}/approve` · `/reject` · `/withdraw` | **Login only; the approver's SEAT** (the organization's President, or for a default the Kendra President) decides; a rejection needs remarks; an approval re-checks the proposal against the rule in force now; the proposer withdraws an open proposal |

Submitting a Sakha spend (`/transition` DRAFT -> PENDING_APPROVAL) needs the bills and, for a reimbursement head (`requires_member`), the member named; income on a `skips_approval` head goes straight to POSTED with `approval_not_required` in the audit detail.
| GET / POST | `/payment-requests` | List / create a UPI request for a payer against a UPI-enabled head (creates a gateway order; max 5 open per payer) |
| GET | `/payment-requests/{pk}` | Detail (with UPI deep link / QR payload while open) |
| POST | `/payment-requests/{pk}/transition` | Cancel (reason required) |
| POST | `/payment-requests/{pk}/refresh` | Ask the provider for the current state |
| POST | `/payment-requests/{pk}/post` | Book a PAID_NEEDS_REVIEW request as income of the amount actually received (`FINANCE_APPROVE`) |
| POST | `/payment-requests/{pk}/mock-pay` | MOCK provider only: simulate a signed payment for demos |
| POST | `/gateway/webhook/{provider}` | Provider callback: signature check, idempotent on `(provider, event_id)`, auto-books matching payments (system actor); amount mismatch / closed year / inactive scope / paid-after-cancel -> PAID_NEEDS_REVIEW, never auto-booked |
| GET | `/my-pranami/heads` | Login only: the caller's contribution CARDS — the member-flagged heads (Pranami, Parichaya/Anumati Patra, events) of their OWN Sakha and of the Kendra, own Sakha first, each with the destination Sangha (`organization_name`, `is_kendra`) and `event_name` for an event. A FEMALE member (the derived Mahila-membership rule, owner 2026-12-09) also gets the central Mahila Sangha's heads. No other Sakha is ever offered |
| POST | `/my-pranami/pay-multiple` | **Login only.** Pay SEVERAL of the caller's own contributions in ONE UPI payment: body `{items: [{finance_head_pk, amount}, ...]}` (1-12). Every item passes the single-payment rules; all items must collect into the same receiving account (own Sakha or the Kendra, not both); one gateway order for the total; one line per item. The signed webhook books each item as its own transaction + ISSUED receipt, all or nothing, only for exactly the amount asked. Response is the member payment view with `items` (head, amount, own receipt) |
| GET | `/my-pranami/requests/{request_pk}/summary-pdf` | **Login only.** The caller's OWN paid payment as a one-page summary PDF: every contribution it covered with that contribution's own receipt number, and the total. A printout only — no receipt number of its own. Someone else's, an unpaid / unbooked one or an unknown id: a plain 404. |
| GET | `/my-pranami/receipts/{receipt_pk}/pdf` | **Login only.** The caller's OWN receipt as a PDF (`application/pdf`, `Content-Disposition: attachment; filename="NSS-Receipt-<number>.pdf"`, `no-store`), whenever they want it: NSS logo, Sangha name and registration, receipt number and date, who paid (name, Sangha Sevi ID, member Sakha), what for (finance head, financial year), mode and reference, who received it, the amount in figures and in words (Indian numbering), a PAID stamp. Only an ISSUED receipt of a counted (POSTED/SETTLED) entry linked to the caller; anything else (someone else's, a draft, a cancelled one, an unknown id) is the same plain 404 |
| GET | `/receipts/{receipt_pk}/pdf` | The same PDF for any receipt inside the caller's admin scope (`FINANCE_VIEW` + scope). An ISSUED or CANCELLED receipt (a cancelled one is stamped CANCELLED with its reason); a DRAFT is 422 |
| POST | `/my-pranami/pay` | Login only: start a UPI payment (201) |
| GET | `/my-pranami/requests/{pk}` | Login only: status of the caller's own request |

Providers: `MOCK` (full, demo / tests) and `RAZORPAY` (adapter written, **not verified** against the real or sandbox API). Providers are enabled by `UPI_GATEWAY_ENABLED_PROVIDERS`; see GETTING_STARTED.

### Bye-Law disbursement authority (`finance_authority.py`)

Money of the **Kendra Sangha** and the **central Mahila Sangha** may leave only on the Bye-Law's terms (NSS F[b], F[c], Treasurer duty (7)(b); Mahila 7(ii), 7(iii); FIN-BR-040/043/045/046). The rules are in `api/services/finance_authority.py`; every other level (Anchalika, Zilla, Sakha, events) is **not** bound (FIN-BR-044). `GET /reference` adds `disbursement_purposes`. Auth: reads `FINANCE_VIEW`+, writes `FINANCE_MANAGE`/`APPROVE`, admin scope on the scope's organization; the two signatures additionally need the **live Treasurer / Secretary seat** — a permission, or the super administrator, cannot sign.

| Method | Path | Purpose |
|---|---|---|
| GET | `/payments/{pk}/authority`, `/transfers/{pk}/authority` | Whether the controls apply (`applies`, `bye_law_basis` KENDRA / MAHILA), the requirements, the recorded authority and the `next_step` |
| PUT | `/payments/{pk}/authority`, `/transfers/{pk}/authority` | Record steps 1-2: resolution reference + date, scheme, permitted purpose (`KENDRA_*` / `MAHILA_*` to match the body), `parichalak_consulted` (required for Mahila money and Satsikshya Bistar), and for the Kendra the President's written order (reference + date; the seated President is recorded). 422 for a missing/future/inconsistent value or a vacant President seat; 422 once the Treasurer has signed |
| POST | `/payments/{pk}/countersign`, `/transfers/{pk}/countersign` | The seated Secretary's countersignature after the Treasurer has disbursed (403 for anyone else, 422 if the same person is both) |

The Treasurer's signature is not an endpoint: moving a payment to `INITIATED` (a transfer to `EXECUTED`) through `/transition` needs the authority recorded (422 otherwise) and the caller to be the seated Treasurer (403 otherwise), and stamps the signature. `COMPLETED` needs both signatures (422).

### Kendra annual budget (`finance_budget.py`)

The Kendra Governing Body passes an annual budget; the draft is referred to the Advisory Board for its considered views before the Governing Body's final decision (Bye-Law; FIN-BR-041). The rules are in `api/services/finance_budget.py`. One budget per Sangha per financial year. The Kendra's has the four steps below; a Sakha Sangha / Sakha Asana has its own as a plain plan (`has_steps: false`: no steps, no reason for a change; the refer / advisory-views / pass / reopen / correct endpoints return 422 for it); any other organization gets 422 (FIN-BR-044). Status flow `DRAFT -> REFERRED -> VIEWS_RECEIVED -> PASSED`; each step records a reference and a date, the dates keep that order and are never in the future. The Advisory Board's views must be on file before the budget can pass (they are views, not a veto); a budget goes back to `DRAFT` with a reason until it has passed (the referral facts are cleared, the audit event keeps them); a `PASSED` budget is final. The budget guides, it never blocks: spending above a line (`over_budget`) or on a head with no line (`unbudgeted`) is only flagged; `actual` is read from POSTED / SETTLED transactions of that head in that year. Auth: reads `FINANCE_VIEW`+, writes `FINANCE_MANAGE` (or `FINANCE_APPROVE`), admin scope on the Kendra; every write is audited.

| Method | Path | Purpose |
|---|---|---|
| GET | `/budgets` | List (filters `financial_year_pk`, `organization_pk`, `status`), newest year first, limited to the caller's scope |
| POST | `/budgets` | Start a budget for a year (`organization_pk` optional: the one active Kendra by default, a Sakha Sangha / Sakha Asana, or (owner 2026-12-09) the central Mahila Sangha - a plain PLAN with `has_steps: false`, no referral / resolution / reason; 422 for any other level, FIN-BR-044); 409 when the year already has one, 422 for a CLOSED year (a PLANNED next year is allowed: the Kendra may prepare it in advance, owner 2026-11-24) |
| GET | `/budgets/{pk}` | The budget, its lines with `actual` / `remaining` / `over_budget`, the `unbudgeted` heads, `totals`, `next_step`, `changes_need_reason` |
| PUT | `/budgets/{pk}/lines` | Set the planned amount of an ACTIVE Kendra head (adds the line, or changes the amount) in **any** status; once the budget has left `DRAFT` a `reason` is required (422 otherwise) and is kept in the audit event with the old amount |
| DELETE | `/budgets/{pk}/lines/{line_pk}` | Remove a line (soft delete) in **any** status; `?reason=` required once past `DRAFT`; returns the budget |
| POST | `/budgets/{pk}/refer` | Refer the draft to the Advisory Board (`referred_on`, today when omitted); needs at least one line. **Files a numbered OUTWARD letter** in the Kendra's Correspondence register to the Advisory Board (its own INWARD copy is minted too); the response gives `referral_reference` and `referral_inward_reference` |
| POST | `/budgets/{pk}/advisory-views` | Record the Advisory Board's views (`advisory_views_date`, today when omitted; `advisory_views_summary`, max 2000); only after the referral. **Files the Advisory Board's numbered reply** in its own register, threaded to its copy of the referral (which becomes ACTIONED), with the Kendra's INWARD copy; the reply's number is returned as `advisory_reference` (nobody types it) and the Kendra's number as `views_inward_reference` |
| POST | `/budgets/{pk}/pass` | The Governing Body passed it: `meeting` names the HELD Kendra Governing Body meeting and its decision, or records the meeting now (its Secretary only, SOL-GOV-006 M-17 / M-18); the resolution date is the meeting's; only once the views are on file; the response gives `resolution_meeting_id`, `resolution_decision_id`, `resolution_decision_text` |
| POST | `/budgets/{pk}/reopen` | Send it back to `DRAFT` (`remarks` required); not once passed. The links to the letters are cleared; the letters stay in Correspondence |
| POST | `/budgets/{pk}/correct` | Correct the Advisory Board's summary (owner 2026-11-24) from `VIEWS_RECEIVED` on, with a required `reason`; the status does not move, the audit event keeps the old and new text; 422 when nothing differs. The Correspondence letters are not rewritten; the Governing Body's decision is corrected in its meeting's minutes |

Tables `finance_budget` and `finance_budget_line` (`ddl/14_finance/21`-`22`).

### Closing the year Sakha by Sakha and Kendra (`finance_closing.py`)

The financial year stays one calendar record (`POST /years/{pk}/transition`, NSS-wide authority). On top of it each Sangha - every Sakha, and the Kendra - closes its own books for the year: `OPEN` (no row) -> `CLOSING` (no new entry or transfer for it in that year; what is in progress can still be finished) -> `CLOSED` (nothing unfinished may remain, nothing more can be done to its entries). Rules in `api/services/finance_year_closing.py`.

| Method | Path | Purpose |
|---|---|---|
| GET | `/years/{pk}/closings` | Every Sangha with activity in the year that the caller's admin scope reaches: `status`, `transaction_count`, `transfer_count`, `unfinished_transactions`, `unfinished_transfers`, `closed_on`, and what the caller may do now (`can_act`, `next_status`) |
| POST | `/years/{pk}/closings` | `{organization_pk, status: CLOSING \| CLOSED, remarks?}`: the Sangha starts closing / closes its books. 403 unless the caller is a finance administrator of that Sangha (its seated Treasurer / President / Secretary, an admin with a Finance role) or the NSS ERP Administrator; 422 for a year that is not OPEN / CLOSING, a skipped or repeated step, or `CLOSED` while entries are unfinished (they are named). When the year is `CLOSING` and this was the last Sangha, the year closes by itself (`year_closed: true`) |

`POST /years/{pk}/transition` to `CLOSED` now needs every Sangha with activity to have closed: the Sanghas that are finished are closed with the year, the others are named with the entries in their way (and unfinished entries on a scope that belongs to no Sangha). Table `finance_year_closing` (`ddl/14_finance/26`).

### Kendra annual audit (`finance_audit.py`)

Bye-Law Section G (REF-003-G): the Kendra's accounts are audited every year by a qualified Auditor appointed by the Governing Body; the Audit Report is placed first before the Governing Body, then in the combined meeting of the Governing Body and the Advisory Board for approval, and only after that does the Secretary place it before the General Body. One audit per Kendra per financial year, five recorded facts (date + reference) that cannot be skipped or reordered. Any financial year may be audited whatever its status (owner 2026-11-26). Kendra only (FIN-BR-044). `FINANCE_VIEW` / `FINANCE_MANAGE` + admin scope on the Kendra. Rules: `api/services/finance_audit.py`. No FIN-BR rule id has been assigned yet.

| Method | Path | Purpose |
|---|---|---|
| GET | `/finance/audits` | List (filters `financial_year_pk`, `organization_pk`, `status`), newest year first |
| POST | `/finance/audits` | Record the Governing Body's appointment of the Auditor (name, optional firm, `meeting` = the HELD Governing Body meeting and its decision, or recorded now - SOL-GOV-006 M-17 / M-18; the date is the meeting's): starts the audit (`APPOINTED`); `organization_pk` = the Kendra (default) or the central Mahila Sangha (owner 2026-12-09; `audit_basis` `MAHILA`, four steps); 409 when the year already has one; 422 for any other level |
| GET | `/finance/audits/{pk}` | The audit, its next step, each step's `*_meeting_id` / `*_decision_id`, and `not_subject_to_audit` {count, total, note} (Bye-Law clause 17: the Parichalak's personal expenditure is shown, never counted) |
| POST | `/finance/audits/{pk}/report` | Record the Audit Report (reference, date, optional https link) -> `REPORT_RECEIVED` |
| POST | `/finance/audits/{pk}/governing-body` | Place it before the Governing Body (`meeting` = a HELD Kendra Governing Body meeting + decision) -> `PLACED_BEFORE_GB`; files a numbered OUTWARD letter Kendra -> Advisory Board in Correspondence (the Board gets its INWARD copy); a refused step files no letter and records no meeting. The Kendra's audit only: 422 for the Mahila Sangha's, whose Governing Body approves directly |
| POST | `/finance/audits/{pk}/approval` | Record the approval (`meeting`) -> `APPROVED`: the combined meeting of the Governing Body and the Advisory Board for the Kendra (after the placement); the Mahila Governing Body's own final approval (straight after `REPORT_RECEIVED`) |
| POST | `/finance/audits/{pk}/general-body` | Record the Secretary placing it before the General Body (`meeting` = a HELD General Body meeting, the Kendra's or the Mahila Sangha's) -> `PLACED_BEFORE_GENERAL_BODY` (final) |
| POST | `/finance/audits/{pk}/correct` | Correct recorded TEXT (auditor, firm, report reference, link) with a required reason; status and dates never move; old / new text in the audit event; the meeting steps are corrected in their meetings' minutes |

### Sinking Fund reimbursement (`finance_sinking.py`)

When the Kendra Sangha temporarily takes over the seva and pujas of a Sakha, what it spends out of that Sakha's Sinking Fund "shall be reimbursed by the Sakha Sangha subsequently" (Bye-Law C(i)(2)(xviii); FIN-BR-026). The rules are in `api/services/finance_sinking.py`. The expenditure is an ordinary EXPENSE; registering it creates the obligation. A reimbursement is an ordinary INCOME entry in the same fund, made through the same code as `POST /transactions`, so every rule of an entry applies (the current OPEN year, an ACTIVE scope and fund, the head's rules). What is reimbursed is read from the POSTED / SETTLED linked entries, never stored; what is still DRAFT / PENDING_APPROVAL / APPROVED is reserved against what is owed. Scope is the organization of the financial scope the money was spent in (the Kendra's).

| Method | Path | Purpose |
|---|---|---|
| GET | `/sinking-reimbursements` | List (filters `organization_pk` = the Sakha that owes, `status` = `OPEN` / `PARTLY_REIMBURSED` / `REIMBURSED`); each row has `amount_due`, `reimbursed_amount`, `pending_amount`, `outstanding_amount` |
| GET | `/sinking-reimbursements/expenditures` | POSTED / SETTLED Sinking Fund expenses (spent by someone other than the Sakha) not registered yet - what the page offers |
| POST | `/sinking-reimbursements` | Register an expenditure (`expenditure_transaction_pk`, `takeover_reason` required, `resolution_reference` optional): the Sakha owes the expenditure's amount; 409 when already registered, 422 unless it is a POSTED / SETTLED EXPENSE from a Sinking Fund that names its Sakha |
| GET | `/sinking-reimbursements/summary` | The Kendra's page Sakha by Sakha: per Sakha `registered_count`, `owed_amount`, `reimbursed_amount`, `outstanding_amount` and the spent-but-not-registered `unregistered_count` / `unregistered_amount`  |
| GET | `/sinking-reimbursements/{pk}` | The obligation, its reimbursements (each a transaction with its status) and `next_step` |
| POST | `/sinking-reimbursements/{pk}/reimbursements` | Record the Sakha's payment (`amount`, optional `transaction_date`, `description`): a DRAFT income entry in the same fund (head `SINKING_REIMBURSEMENT`, copied from the Kendra template on first use); 422 when more than is still owed, counting what is already recorded |
| DELETE | `/sinking-reimbursements/{pk}?reason=` | Remove a registration made by mistake (soft delete, audited); 422 once a reimbursement is linked |

Auth: `FINANCE_VIEW` (reads) / `FINANCE_MANAGE` (writes) + admin scope on the Kendra's scope. It is the Kendra's procedure: a Sakha's admin or office bearer, the Sakha that owes included, sees nothing (`GET /reference` returns `kendra_side` so the page hides the tab). Tables `finance_sinking_reimbursement` and `finance_sinking_reimbursement_entry` (`ddl/14_finance/24`-`25`).

### Programmes & Events (`events.py`, `/api/v1/events`, Tier 8) — 40 endpoints

Authority: `docs/03_Solution/modules/programmes_events/06_programmes_events_owner_decisions.md` (SOL-MOD21-006, FROZEN 12-12-2026, §17-§19 addenda). The rules are in `api/services/event_service.py`; every write first catches stored statuses up (`start_due_events`: a PUBLISHED event whose start date has come becomes ACTIVE, a STARTED history row; reads show the status worked out). Statuses `DRAFT -> PUBLISHED -> ACTIVE -> COMPLETED`, plus `CANCELLED` (reason); rescheduling is an action (reason), COMPLETED / CANCELLED are final (Correct fixes text, reason). Auth: login only for the member routes; `EVENT_VIEW` / `EVENT_MANAGE` + admin scope on the ORGANIZER for the admin routes (no President step); `EVENT_CONFIGURE` for programme types.

| Method | Path | Purpose |
|---|---|---|
| GET | `/events/reference` | Statuses, participant types, programme types, festivals and their dates, the limits (60 days, 7 days late marking), what the caller may do (login) |
| GET / POST / PATCH | `/events/programme-types[/{pk}]` | List (login) / add / edit or switch off (`EVENT_CONFIGURE`); the Advisory Board is never an organizer level (422) |
| GET / POST / PATCH / DELETE | `/events/venues[/{pk}]` | The reusable venue list, `VEN<n>` (`EVENT_VIEW` / `EVENT_MANAGE`); DELETE is soft and refused while an unfinished event uses the venue |
| GET | `/events/published` | Every published event of every Sakha (`when` = upcoming / past / all, `q`, `programme_type_code`) (login) |
| GET | `/events/published/{pk}` | One published event with days, sessions, participant types, `my_registration`, `registration_problem`, the fee when paid (login) |
| POST | `/events/published/{pk}/register` | Register; every member is a participant (§20.1). `REGISTERED`, or `PENDING_PAYMENT` for a paid event once its collection is set up; a member of the organizing body registering while the question is open answers Yes (login) |
| PUT | `/events/published/{pk}/answer` | "Will you attend?" `{answer: YES\|NO\|MAYBE}` (§20.2): only a member of the organizing body (home or Darshak affiliation in its subtree; Kendra = every member; central Mahila Sangha = every woman), only while PUBLISHED and before the first day; Yes registers, No / Maybe cancels that registration (login) |
| GET | `/events/sub-scopes?organization_pk=` | The year sub-scopes an event of that organizer may keep its money in (ACTIVE, EVENT type, under a global scope, not naming another event) (`EVENT_MANAGE` + scope) |
| PUT | `/events/{pk}/finance-link` | Name the event's year sub-scope (§20.5): the event admin while none is set; afterwards only the organizer's Treasurer (seat) or a finance administrator (login; decided inside) |
| GET | `/events/{pk}/money` | "See the details": the plan, money in / spent, and the money head by head with its POSTED / SETTLED entries (`EVENT_VIEW` + scope) |
| GET | `/events/my-registrations` | The caller's registrations (login) |
| POST | `/events/my-registrations/{pk}/cancel` | Cancel one's own before the event ends (reason optional) (login) |
| GET | `/events/my-marking` | Events the caller is named to mark (login) |
| GET | `/events/notices` / POST `/events/notices/seen` | In-app notices: published / rescheduled / cancelled events and changes to my registrations, read from history; `unseen_count`; "seen" moves the member's marker (login) |
| POST | `/events/registrations/{pk}/cancel` | An admin cancels a registration (reason required; the member is notified) |
| GET / POST | `/events` | Admin list (scoped, drafts included; filters) / create a DRAFT `EVT<n>` with its days and participant types |
| GET / PATCH | `/events/{pk}` | Detail (`can_manage`, `can_mark`, `marking_problem`, `collection`) / edit (DRAFT anything; published: name, description, venue, festival, participant types, registration settings) |
| POST | `/events/{pk}/publish` · `/reschedule` · `/cancel` · `/complete` · `/correct` · `/copy` | The lifecycle; copy = next year's DRAFT with new dates (sessions by day number; no registrations, attendance, finance, festival link or minutes) |
| GET | `/events/{pk}/history` | The readable history (actor, reason, old / new values) |
| PATCH | `/events/{pk}/days/{day_pk}` | A day's own venue and notes |
| POST / PATCH / DELETE | `/events/{pk}/sessions[/{session_pk}]` | Optional organizer-defined sessions |
| GET | `/events/{pk}/registrations` | Registrations with counts per status |
| GET / POST / DELETE | `/events/{pk}/markers[/{marker_pk}]` | The event's named attendance markers (any active Sangha Sevi) |

A meeting is never an event (owner 2026-12-14, SOL-MOD21-006 §19): the Advisory Board meeting type, its minutes and decisions left this router. Meetings of every governance body are Governance's - see **Governance meetings** below.

**Event attendance** (Attendance owns the records, frozen BR-029) — 4 endpoints in `attendance.py` under `/api/v1/attendance/events/{pk}/`: `GET register` (days, the registered roster, current marks), `GET live` (the weekly register's contract: `since` + ETag / 304, per-user `LIVE_ATTENDANCE_RATE_LIMIT`), `POST marks` (present / remove, per day or the whole event - `event_day_pk` null; anyone may be marked, walk-ins included; `expected_version` turns on the weekly register's conflict rules, 409 `detail.conflicts`, resend with `overwrite_keys`), `GET member-lookup?q=` (find a walk-in by Sangha Sevi ID, Local Sakha Number or name). Who: the event's named markers (login only, being named is the authority) or `EVENT_MANAGE` on the organizer; watching also `EVENT_VIEW`. When: from the first day until 7 days after COMPLETED. The register code is shared with meeting attendance (`api/services/live_register.py`).

**Who is expected and the money (SOL-MOD21-006 §20, approved 16-12-2026):** the admin event detail carries `numbers` {asked, yes, maybe, no, no_reply, registered_outside, expected = yes + maybe + registered_outside, present, present_by_day} and `money` {scope, planned_income, planned_spending, money_in, money_spent} - live; the member view carries `asked`, `my_answer`, `answer_problem`; `GET /events/notices` adds `ATTENDANCE_QUESTION` for each open, unanswered question. `POST /events` takes `planned_income`, `planned_spending` and an optional `financial_scope_pk` (an existing year sub-scope of the organizer); `PATCH` changes the plan. **Finance link:** `POST /finance/events` with `event_pk` now adds the event's Pranami head INTO the event's linked year sub-scope (no new scope; 422 until the event names one) and `fixed_amount` is required (the organizer's fixed Pranami, `ONE_TIME`, due by the event's start); without `event_pk` it still makes an EVENT scope + head in one call. A sub-scope (`POST|PATCH /finance/scopes` with `parent_scope_pk`) has a year and sits under a global scope (no year) of the same Sangha, one per year (FIN-BR-069); year sub-scopes never carry forward. A member who answered Maybe may pay the event's Pranami in advance; a later Yes is CONFIRMED at once. A member with a live registration for a paid event sees and pays that event's card whoever organizes it (owner 13-12-2026); booking the payment confirms the registration. **Foundation:** `POST /foundation/festivals` adds a festival (add-only, `FOUNDATION_CALENDAR_MANAGE` or `EVENT_MANAGE`) and `POST /foundation/festival-calendar-dates` also accepts `EVENT_MANAGE` for a festival that drives no system rule (never Dola Purnima).

### Governance meetings (`governance_meetings.py`, `/api/v1/governance/meetings`) — 20 endpoints

Authority: `docs/03_Solution/modules/governance/06_governance_meetings_owner_decisions.md` (SOL-GOV-006, FROZEN 14-12-2026). The rules are in `api/services/meeting_service.py`. A meeting is of one governance body (`BODY`), of the Kendra Governing Body and the Advisory Board together (`COMBINED`), or of a General Body (`GENERAL_BODY` = the Kendra Sangha's, members = active Sangha Sevis with a Parichaya Patra valid on the date; `MAHILA_GENERAL_BODY` = the Mahila Sangha's, its female members). Numbers `GM<n>` / decisions `GMD<n>` by `next_id()`. Statuses `SCHEDULED -> HELD | CANCELLED` (reason); held only on or after the date; both final. Every route is login only; inside: the convening body's **seated Secretary** (substantive or acting) schedules, edits, reschedules, cancels, holds and records attendance, minutes and decisions - no permission or administrator login stands in (M-1; a body with no Secretary is refused plainly). A **member** of the body (both bodies for a combined meeting) reads the agenda, minutes, attendance and decisions; an **administrator** who is not a member (`GOVERNANCE_VIEW` / `GOVERNANCE_MANAGE` + admin scope over the body) sees only the date, status and attendance count (M-8a); anyone else 403.

| Method | Path | Purpose |
|---|---|---|
| GET | `/reference` | Kinds, statuses, the caller's bodies (`is_secretary`), what they may convene, `sits_on_body`, `is_admin_viewer` |
| GET | `/` | The meetings the caller may see (filters `body_master_pk`, `status`, `meeting_kind`, `date_from`, `date_to`); `full_view` says which; each of `bodies` carries `organization_pk` (null = an NSS-wide body) |
| POST | `/` | Schedule (`meeting_kind`, `body_master_pk` for a BODY meeting, date, times, venue or `place_text`, agenda, `event_pk` = the year's UPBS event for the Kendra's General Body only) |
| GET | `/my-decisions` | The decisions assigned to the caller, with `can_mark_done` |
| GET / POST | `/notices` / `/notices/seen` | In-app notices of scheduled / rescheduled / cancelled meetings of the caller's bodies and General Bodies |
| PATCH | `/decisions/{pk}` | The Secretary changes an OPEN decision (text with a reason, assignee within the body, target date) |
| POST | `/decisions/{pk}/done` | Its person marks it done (M-11); final |
| GET / PATCH | `/{pk}` | The meeting (`presiding`, `quorum` for the Kendra Governing Body, `frequency` against the Bye-Law minimum, `attendees`, `decisions`, `can_hold`) / change agenda, times, venue, place, UPBS link while SCHEDULED |
| POST | `/{pk}/reschedule` · `/cancel` · `/held` | The lifecycle (reschedule and cancel need a reason; held on or after the date) |
| PUT | `/{pk}/minutes` | Write the minutes of a HELD meeting; a correction needs a reason and keeps the old text in the history (M-9) |
| GET | `/{pk}/history` | The meeting's story (members only) |
| POST | `/{pk}/decisions` | Record a decision (assignee = a member of the body, M-10). With `finance_step` (`BUDGET_PASS` + `finance_budget_pk`, or `AUDIT_GOVERNING_BODY` / `AUDIT_APPROVAL` / `AUDIT_GENERAL_BODY` + `finance_year_audit_pk`) the Finance step is recorded in the same save (M-18); its own permission and scope apply |
| GET / GET / POST / GET | `/{pk}/register` · `/{pk}/live` · `/{pk}/marks` · `/{pk}/member-lookup?q=` | The live attendance register, the same contract and code as event attendance (`live_register.py`): roster = the body's seated members (a General Body: search by Sangha Sevi ID, Local Sakha Number or name); only members of the meeting can be marked |

**Finance link (M-17 / M-18):** the Kendra budget's `POST /finance/budgets/{pk}/pass` and the audit's `POST /finance/audits` (appointment), `/governing-body`, `/approval` and `/general-body` take `meeting` = `{governance_meeting_pk, governance_meeting_decision_pk}` (a HELD meeting of the body the Bye-Law places the step in, and a decision OF that meeting; the step's date is the meeting's) or `{record_meeting: {meeting_date, attendee_sangha_sevi_pks, decision_text, minutes_text?, place_text?}}` to record the meeting in the same save (the convening body's seated Secretary only). Which meeting: Kendra budget passed / audit appointed / placed before the GB = the Kendra Governing Body; audit approved = the combined meeting (Mahila: its Governing Body); placed before the General Body = the Kendra's (Mahila: its own) General Body. The typed resolution references are gone (corrections of those steps happen in the meeting's minutes). Tables `governance_meeting`, `_body`, `_attendance`, `_decision`, `_history`, `_notice_seen` (`ddl/08_governance/14`-`20`).


---

# 15. Endpoint Count Summary

| Tier | Module | Endpoints |
|---|---|---|
| 0 | Bootstrap | 4 |
| 1 | Foundation | 34 (21 read + 9 admin write (incl. the add-only `POST /festivals`, Tier 8) + 4 member propose) |
| 2 | Organization | 12 |
| 3 | Person | 9 (5 read + 3 address writes + 1 Aadhaar reveal, GDR-011) |
| 4 | Family | 16 (7 original read + 9 Tier 5) |
| 4 | Membership | 9 (8 + Tier 6 `/directory`) |
| 5 | Authentication | 10 |
| 5 | Registration | 13 |
| 5 | Claim Approval | 5 |
| 5 | Administration | 33 (28 + 4 Tier 6 credential endpoints + 1 later person/member search endpoint) |
| 5 | Geo-Entry Approval | 4 |
| 5 | Audit | 5 |
| 6 | Governance | 56 |
| 6 | Governance meetings (`governance_meetings.py`, SOL-GOV-006) | 20 |
| 6 | Membership Change Requests | 5 |
| 6 | Correspondence Register | 19 |
| 6 | Attendance | 26 (21 + `GET /my-family`, ATT-045, + 4 event attendance endpoints, Tier 8) |
| 6 | Sakha Re-parent Approvals | 4 |
| 6 | Assets & Property (Module #22) | 26 |
| 6 | Live-refresh change feed | 1 |
| — | User Guide (`guide.py`, `GET /api/v1/guide`) | 1 |
| 8 | Programmes & Events (`events.py`) | 40 (43 until the 7 meeting routes moved to Governance, 2026-12-14; +4 on 2026-12-16, §20) |
| 12 | Finance | 122 (`finance` 31, `finance_setup` 17, `finance_upi` 15, `finance_authority` 6, `finance_approval` 13, `finance_approval_rules` 10, `finance_receipt_pdf` 3, `finance_budget` 10, `finance_sinking` 7, `finance_closing` 2, `finance_audit` 8) |
| 12 | Membership Status workflow | 6 |
| **Total** | | **476** (34 router modules; counted from `app.routes` 2026-12-14: 463 - 7 meeting routes of `events.py` + 20 of `governance_meetings.py`) |

(per-router, counted from `app.routes` 2026-12-02, except where the Tier 8 additions changed it (attendance 26, foundation 34, events 43; total recounted 2026-12-14: 451 `@router` decorators + 12 `add_api_route` routes): admin 33, assets_property 26, attendance 22, guide 1, audit 5, auth 10, bootstrap 4, claim_approval 5, correspondence 19, family 16, foundation 33 (34 now), geo_approval 4, governance 56, live 1, membership 9, membership_change_request 5, org_reparent 4, organization 12, person 9, registration 13.)

The endpoint numbers in the tables above are stable identifiers, not path order: #1-#46 are the
original Tier 0-4 set; #47-#137 were appended as Tier 5 endpoints landed. Tier 6 endpoints (sections 8b, 12c and the `T6` admin rows) are not numbered.

---

# End of Document
