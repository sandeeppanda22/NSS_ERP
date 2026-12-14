# NSS ERP Programmes & Events Module (Module #21)

Status: the owner's build decisions are **FROZEN** in `06_programmes_events_owner_decisions.md`
(`SOL-MOD21-006`, v1.0.0, 12-12-2026). The five earlier documents (SOL-MOD21-001 .. 005) stay
DRAFT background material. Each now carries a note where SOL-MOD21-006 replaces it, and
**SOL-MOD21-006 wins wherever they differ**. Built in Tier 8 on
`feature/tier8-programmes-events`.

---

## Scope

A two-level **Programme Type → Event** structure:

- A Programme Type (e.g. `KISHOR_PUJA`, `JANMOUTSABA`, `SARADIYA_ALOCHANA_CHAKRA`, `UPBS`,
  `RASOUTSABA`, `SPECIAL_EVENT`) is a reusable definition. (`ADVISORY_BOARD_MEETING` was a type until
  14-12-2026; SOL-MOD21-006 §19 / SOL-GOV-006 moved meetings to Governance.)
- Each occurrence (e.g. "UPBS 2027", `EVT<n>`) is an independent event. It has its own
  lifecycle, organizer, venue, days, optional sessions, registration and attendance.

Two frozen boundaries carry over:

- The **Organizer is always an Organization**, never a venue.
- **Patha Chakra is an Organization Type**, not a programme type.

## Documents

| # | File | ID | Status | Covers |
|--:|------|----|--------|--------|
| 1 | `01_programmes_events_module_overview.md` | SOL-MOD21-001 | DRAFT | Purpose, scope, the Programme Type / Event split |
| 2 | `02_programmes_events_erd.md` | SOL-MOD21-002 | DRAFT | Logical ERD; "Organization ≠ Event Location" |
| 3 | `03_programmes_events_lifecycle.md` | SOL-MOD21-003 | DRAFT | Lifecycle background |
| 4 | `04_programmes_events_business_rules.md` | SOL-MOD21-004 | DRAFT | BR-001 .. BR-120 |
| 5 | `05_programmes_events_table_design.md` | SOL-MOD21-005 | DRAFT | Candidate tables |
| 6 | `06_programmes_events_owner_decisions.md` | SOL-MOD21-006 | **FROZEN** | The owner's 15 decisions and 5 follow-ups. Statuses, authority, registration, event attendance, the Finance link, in-app notices, the festival link, Advisory Board minutes and decisions, and the build's table list. |

## What SOL-MOD21-006 settles (summary)

- **Statuses:** DRAFT → PUBLISHED → ACTIVE (by itself on the start date) → COMPLETED, plus
  CANCELLED. Rescheduling is an action with a reason. There is no reopening. A finished event
  is corrected with a reason.
- **Authority:** `EVENT_VIEW` / `EVENT_MANAGE` + admin scope on the organizer, for every admin
  role. `EVENT_CONFIGURE` (programme types) for the NSS ERP Administrator and the Kendra
  Administrator. There is no President step and no seat check.
- **Organizers** (§18, owner 13-12-2026):
  - The organizer level of a programme type is configurable later; none is fixed now.
  - Every type starts open to the Kendra, Sakha / Sakha Asana, Anchalika / Zilla Sangha, Patha Chakra and the central
    Mahila Sangha. The wings come later.
  - The Advisory Board is never a choice; it gets its own meetings automatically.
  - A new event's organizer defaults to the creating admin's own organization.
  - Rasoutsaba is not seeded.
- **Registration:**
  - Any active member can register for any published event, as one of the participant types
    the organizer allows.
  - An event is either free or paid. A paid registration is confirmed when Finance books the
    member's Pranami payment.
- **Event attendance:** Attendance-owned (`event_attendance`). It records who was present, per
  event or per day, walk-ins included. It is marked by the event's named markers or the
  organizer's admins, until 7 days after completion.
- **Finance:** `financial_scope.event_pk` links the event properly. "Set up collection" reuses
  `POST /finance/events`.
- **Notices:** in-app only, on the member's Events tab. They are read from the event history.
- **Festivals:** an event may take its date from the festival calendar. An event admin may ADD a
  festival or a missing year's date for their own event, but never one flagged
  `is_erp_reference_date` (Dola Purnima).
- **Advisory Board meetings (superseded 14-12-2026, SOL-MOD21-006 §19 and SOL-GOV-006 — a meeting is a Governance record, not an event; the API and screens described here have NOT been adapted yet):** minutes, and decisions (`ABD<n>`, assigned to a member and/or an
  organization, OPEN → DONE). These are seen only by the Advisory Board admins, the NSS ERP
  Administrator and each assignee.

## Related architecture docs (frozen, followed as they are)

- `docs/03_Solution/architecture/PROGRAMME_EVENT_DOMAIN_MODEL.md` (`SOL-EVT-001`) and
  `EVENT_ENTITY_RECONCILIATION.md` (`SOL-EVT-002`): the domain model.
- `PROGRAMMES_EVENTS_CROSS_MODULE_REVIEW.md` (`SOL-EVT-006`, v1.1.0, FROZEN): every module is
  COMPATIBLE.
- `PROGRAMMES_EVENTS_RECONCILIATION_DECISIONS.md` (`SOL-EVT-007`, v1.0.0, FROZEN) closed gates
  A-G:
  - P&E owns the common Event.
  - UPBS, Kishor and Sevak become common-Event extensions, in later tiers.
  - Sessions are optional (`P&E-ARCH-002`).
  - Weekly Sangha Puja stays Attendance-owned.
  - Registration is common P&E infrastructure and money stays in Finance (`P&E-ARCH-001`).
- `IMPLEMENTATION_DEPENDENCY_ORDER.md` (`SOL-ARCH-008`, FROZEN as `IMPLEMENTATION-TIER-001`):
  Programmes & Events is Tier 8.

## Current status

- Decisions frozen (SOL-MOD21-006, with the §17 addendum).
- **Database** written (`database/ddl/16_programmes_events/` + Attendance's `event_attendance`).
- **API** written: `api/routers/events.py` (43 endpoints), `api/services/event_service.py` (the rules) and the event
  attendance endpoints in `api/routers/attendance.py`. See `docs/03_Solution/api/API_CONTRACT.md`.
- Both were verified in a throwaway database with the full build on 13-12-2026 (before the Governance meetings change below). Neither has
  run against the project database yet.
- **Governance meetings (SOL-GOV-006, frozen 14-12-2026): database layer only** (`ddl/08_governance/14`-`20`). It removed `advisory_board_meeting` / `advisory_board_decision` from this module's DDL, so `events.py` (minutes / decisions), `event_service.can_see_minutes`, `api/schemas/events.py`, the event screens and several event tests still point at tables that no longer exist, until the API and UI follow. Committed on `feature/tier8-programmes-events`; `develop` / `main` (`2eaa84f`) hold the earlier P&E layers; no `v0.13.0` release yet.
- **Screens** written (13-12-2026): the admin console's "Programmes & Events" group (Events, Venues, Programme Types)
  in `frontend/assets/js/events-admin.js`, the member dashboard's "Events" tab in `events-member.js`, and one live
  attendance register for both in `event-register.js`. Checked by `tests/ui/test_ui_events.py` (source and node
  checks only). **Never opened in a browser.** No User Guide text yet.
