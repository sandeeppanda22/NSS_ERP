# database/ddl/16_programmes_events/

Programmes & Events (Module #21, Tier 8). Built from the frozen owner decisions in
`docs/03_Solution/modules/programmes_events/06_programmes_events_owner_decisions.md`
(SOL-MOD21-006, 12-12-2026). Built as **Phase 11h2** of `02_build.sh` / `.ps1` and `render_build.sh`.

## Build order

1. Files `01`-`10` run **before** Finance (Phase 11i), because Finance's `financial_scope.event_pk`
   points at `nss.event`.
2. `ddl/10_attendance/06_event_attendance.sql` runs next. Attendance owns that table, but it points at
   `event` / `event_day`.
3. The guards and the reference data run after that.
4. `12_event_registration.sql` runs at the **end of Phase 11i**, after the Finance tables. A paid
   registration records the booked `financial_transaction` that confirmed it.
5. All of this runs before the live-refresh triggers, the Phase 12 writer grant and the Phase 14 audit
   trigger, so all three cover these tables.

## Files

| File | Contents |
|---|---|
| `01_programme_type.sql` | `nss.programme_type`: a reusable programme definition. It has a code fixed at creation, a name, the `allowed_organizer_type_codes` (ORGANIZATION_TYPE codes), `is_annual`, an optional `default_festival_master_pk`, and status ACTIVE / INACTIVE. A CHECK keeps `ADVISORY_BOARD` out of every type's organizers (§18 item 3, §19). |
| `02_event_location.sql` | `nss.event_location`: the reusable venue list, `VEN<n>`. It has a name, address text, an optional district, a 6-digit PIN, and an https-only map link. A venue belongs to no organization. |
| `03_event.sql` | `nss.event`: one occurrence, `EVT<n>`. It has a type, organizer, venue (required once published), start / end dates (at most 60 days), an optional festival date, the registration settings (open, closing date, needs payment), and the status (DRAFT / PUBLISHED / ACTIVE / COMPLETED / CANCELLED), with the facts each status needs. A cancellation needs its reason. It also records `copied_from_event_pk`, and (v1.1, §20.5.5) the two planned totals `planned_income` / `planned_spending` - plans only; the money is read from the event's year sub-scope in Finance (`financial_scope.event_pk`). |
| `04_event_participant_type.sql` | `nss.event_participant_type`: the participant types an event takes (master data `EVENT_PARTICIPANT_TYPE`). One live row per type per event. |
| `05_event_day.sql` | `nss.event_day`: one row per date of the event, built by the server, with an optional venue of its own. One live day per date. |
| `06_event_session.sql` | `nss.event_session`: optional, organizer-defined sessions (P&E-ARCH-002). Each has an optional day, times (end after start), an optional venue and an order. |
| `07_event_history.sql` | `nss.event_history`: **append-only**. Each row has an action (CREATED / PUBLISHED / STARTED / RESCHEDULED / CANCELLED / COMPLETED / CORRECTED / COPIED), from / to status, old / new values (JSONB), a reason (required for RESCHEDULED / CANCELLED / CORRECTED) and the actor. The members' in-app notices are read from it. |
| `08_event_attendance_marker.sql` | `nss.event_attendance_marker`: the members named to mark attendance at ONE event. |
| `09_event_notice_seen.sql` | `nss.event_notice_seen`: one row per member, holding the time up to which they have seen their notices. No soft delete. |
| `10_event_attendance_response.sql` | `nss.event_attendance_response` (SOL-MOD21-006 §20.2, 16-12-2026): a member's answer to "Will you attend?" - YES / NO / MAYBE, one row per member per event (changing it is an UPDATE; the audit trail keeps the earlier answers). Who is asked is worked out live, never copied per member. Answers change only while the event is PUBLISHED (`trg_event_attendance_response_guard` in `13`; the API also checks the first day). On the live feed (answers, not marks). |
| `12_event_registration.sql` | `nss.event_registration`: REGISTERED / PENDING_PAYMENT / CONFIRMED / CANCELLED. CONFIRMED needs the booked `financial_transaction_pk`. One live registration per member per event, and re-registering after a cancellation is allowed. One booked payment confirms one registration. |
| `13_programmes_events_guards.sql` | Not a table: idempotent `run_sql` on every build. It holds three guards: `trg_event_guard` (identifiers immutable; status moves DRAFT→PUBLISHED/CANCELLED, PUBLISHED→ACTIVE/CANCELLED, ACTIVE→COMPLETED/CANCELLED/PUBLISHED; COMPLETED / CANCELLED final, with dates, type and organizer frozen), `trg_event_history_append_only` and `trg_event_session_day_guard` (via `fn_event_day_matches_event()`, which Attendance's event-attendance guard also uses). |

There are no files `10` and `11` any more: the Advisory Board meeting tables were removed on 14-12-2026
(SOL-MOD21-006 §19, "a meeting is a meeting, not an event"). Meetings of every governance body, the
combined meeting and the General Body are Governance's: `ddl/08_governance/14`-`20` (SOL-GOV-006).

## Elsewhere in this tier

- `ddl/10_attendance/06_event_attendance.sql` and `07_event_attendance_guard.sql`: Attendance owns event
  attendance (frozen BR-029).
- `ddl/14_finance/02_financial_scope.sql`: the `event_pk` column, an EVENT-only CHECK, and at most one
  live scope per event.
- Reference data and RBAC are idempotent patches:
  - `seed/16_programmes_events/01_programmes_events_reference_data_patch.sql`: the `EVENT` / `EVENT_LOCATION` /
    `ADVISORY_BOARD_DECISION` id sequences, the 4 participant types and the 7 programme types.
  - `seed/00_bootstrap/13_event_permissions_patch.sql`: `EVENT_VIEW` / `EVENT_MANAGE` / `EVENT_CONFIGURE` and
    20 grants.

## Conventions

- Every table is existence-gated, carries the audit columns, and is audited by `fn_audit_trigger()`.
- The `*_by_sangha_sevi_pk` FKs come from the Phase 13c patch and are never hand-written.
  `assigned_to_sangha_sevi_pk` is not an actor column, so its FK is declared in its file.
- **Live-refresh feed:** the ten tables other than `event_notice_seen` (a member's own read marker) and
  `event_attendance_marker` are on it. The marker table and `event_attendance` stay off, like every
  attendance table (high-churn marking).
- The organizer rules (the type's allowed organizer levels, configurable per §18; the CENTRAL Mahila Sangha only), who
  may act, and the 7-day late-attendance window are enforced in the API. The schema stops what is cheap to
  stop.
- **Rebuild:** a database built before 12-12-2026 needs a **full rebuild**, because `financial_scope` changed.

## Tests and validation

- Tests: `tests/db/test_programmes_events_schema.py`.
  - The DB-free half ran.
  - The DB half ran against a throwaway PostgreSQL 18 with stand-in tables for the other modules, not
    against the project database.
- Validation: the "Programmes & Events (Phase 11h2)" section of `database/scripts/03_validate.sh` / `.ps1`.
