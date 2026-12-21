# NSS ERP — Programmes & Events: Owner Decisions for the Build (Tier 8)

Document ID: SOL-MOD21-006
Version: 1.0.0
Status: FROZEN — owner decision, 12-12-2026 ("freeze")
Date: 12-12-2026
Branch: `feature/tier8-programmes-events`

---

# 1. What this document is

The five Programmes & Events documents (SOL-MOD21-001 .. 005) are drafts. They leave about
40 points PENDING, and in places they disagree with each other. The owner answered those
points on 12-12-2026, in 15 decisions plus 5 follow-up answers (A-E). This document records the
answers and the design that follows from them, so the build has ONE source.

Where this document and SOL-MOD21-001 .. 005 differ, **this document wins**. Section 12 lists
the rules it replaces. Those five documents carry a matching note at each replaced section.

It does not change any frozen record. SOL-EVT-006 and SOL-EVT-007 (P&E-ARCH-001 registration,
P&E-ARCH-002 sessions, Gates A-G) and IMPLEMENTATION-TIER-001 are followed as they are. Nothing
here touches the Bye-Law transcripts.

---

# 2. The owner's decisions (12-12-2026)

| # | Question | Owner's answer | What it means |
|--:|----------|----------------|---------------|
| 1 | What this tier builds | Common core only | Programme types, events, days, sessions, venues, history, registration and event attendance. The UPBS, Kishor and Sevak extensions come in their own tiers (Gates B-D stay as frozen). |
| 2 | Programme type | Its own table | `programme_type`, managed through the admin console. |
| 3 | Statuses | DRAFT → PUBLISHED → ACTIVE → COMPLETED, plus CANCELLED | Five statuses, nothing more. |
| 4 | Reschedule, start, finish | Reschedule allowed | Rescheduling is an ACTION, not a status. ACTIVE begins by itself on the start date. No reopening. A finished or cancelled event can be corrected, with a reason. |
| 5 | Who manages | No President step; any admin of the organizer's level | The admin whose scope covers the organizer creates, publishes, reschedules, cancels and completes. No approval chain, no seat check. |
| 6 | Organizers | Kendra, Sakha / Sakha Asana, Patha Chakra, central Mahila Sangha | The wings (Kumari, Sevak, local Mahila Sangha, Paribarik) come later. See also #12. |
| 7 | Venues | Reusable venue list | One venue per event; a day may have its own. |
| 8 | Event ID | `EVT1`, `EVT2` … | From `next_id()`, unpadded (the draft's padded `EVT-0001` form is dropped). |
| 9 | Finance link | Link properly | Finance's EVENT scope points at the event by key, not by name. The event screen offers "Set up collection" using Finance's existing step. |
| 10 | Registration | Now, free and paid | Paid registration goes through the existing online Pranami payment. |
| 11 | Event attendance | Now | Recorded per event or per day. Attendance owns the records (BR-029). |
| 12 | Advisory Board meetings | A programme type | "Advisory Board meeting", organized by the Advisory Board organization, with minutes and decisions (answer D). |
| 13 | Festival link | Optional | An event may take its date from the festival calendar. |
| 14 | Next year's event | Copy | "Copy this event" makes next year's, with the dates changeable. |
| 15 | Visibility | Every member | Every NSS member sees every published event from every Sakha, and is notified. |
| A | Notifications | In-app | Shown on the member's dashboard. No email, SMS or push (no provider exists). |
| B | Who may register | Anyone in NSS | Any active member may register for any published event. The organizer chooses which participant types the event takes when creating it. |
| C | Who marks attendance | The attendance marker | The marker records ANYONE who attends, registered or not. |
| D | Advisory Board minutes and decisions | Yes, all | Minutes, plus decisions with a number, text and who they are assigned to. |
| E | Festivals to add | None now | No festivals are seeded. The option to link an event to a festival date is there; admins add festival dates when they need them. |

---

# 3. Who can do what

| Action | Who |
|--------|-----|
| See published, active, completed and cancelled events; register; see own registrations and notices | Any logged-in member with an active Sangha Sevi ID (login only, no permission) |
| See DRAFT events | Admins whose scope covers the organizer (`EVENT_VIEW`) |
| Create, edit, publish, reschedule, cancel, complete, correct, copy an event; set up collection; manage its days, sessions, participant types, registrations and attendance markers | `EVENT_MANAGE` + admin scope on the ORGANIZER (`require_org_in_scope`) |
| Manage the venue list | `EVENT_MANAGE` (anyone who organizes events may add a venue; venues belong to no organization) |
| Manage programme types | `EVENT_CONFIGURE` (NSS ERP Administrator and Kendra Administrator) |
| Mark event attendance | The event's own attendance markers (section 7), and anyone with `EVENT_MANAGE` on the organizer |
| Record Advisory Board minutes and decisions | `EVENT_MANAGE` on the Advisory Board organization |

**New permissions** (three): `EVENT_VIEW`, `EVENT_MANAGE`, `EVENT_CONFIGURE`.

**Grants** (decision #5, "any type of admin"):

| Role | EVENT_VIEW | EVENT_MANAGE | EVENT_CONFIGURE |
|------|:-:|:-:|:-:|
| NSS_ERP_ADMIN | ✓ | ✓ | ✓ |
| NSS_ERP_KENDRA_ADMIN | ✓ | ✓ | ✓ |
| NSS_ERP_ANCHALIKA_ADMIN, NSS_ERP_ZILLA_ADMIN | ✓ | ✓ | |
| NSS_ERP_SAKHA_ADMIN, NSS_ERP_PATHA_CHAKRA_ADMIN | ✓ | ✓ | |
| NSS_ERP_KENDRA_MAHILA_SANGHA_ADMIN | ✓ | ✓ | |
| NSS_ERP_ADVISORY_BOARD_ADMIN | ✓ | ✓ | |
| NSS_ERP_AUDITOR, NSS_ERP_REPORT_VIEWER | ✓ | | |
| NSS_ERP_ATTENDANCE_MARKER | | | |

Admin scope keeps everyone in their own area. An Anchalika or Zilla admin manages the events of
the Sakhas beneath them, a Sakha admin only their own Sakha's, a Mahila admin only the central
Mahila Sangha's, and the Advisory Board admin only Advisory Board meetings. Anchalika and Zilla
Sanghas are not organizers themselves (decision #6). Governance seats confer nothing here
(BR-067 stays).

---

# 4. Programme types

Table `programme_type` (P&E-owned).

- Fields: code (unique, fixed once created), name, description, default organizer type
  (optional), allowed organizer types, annual yes/no, optional default festival, ACTIVE /
  INACTIVE.
- Seeded (BR-003 plus decision #12): `KISHOR_PUJA`, `JANMOUTSABA`, `SARADIYA_ALOCHANA_CHAKRA`,
  `UPBS`, `RASOUTSABA`, `ADVISORY_BOARD_MEETING`, `SPECIAL_EVENT` (BR-099 special events).
- **Allowed organizer types** limit who may organize an event of the type. The default for
  every type is the four in decision #6. `ADVISORY_BOARD_MEETING` allows ONLY the
  `ADVISORY_BOARD` organization, and no other type allows it.
- A type can be switched off. Its events stay as they are (BR-094/095). A type with events is
  never deleted.

---

# 5. Events

## 5.1 Statuses and moves

```text
DRAFT ──publish──► PUBLISHED ──(start date reached)──► ACTIVE ──complete──► COMPLETED
  │                    │                                  │
  └──cancel──► CANCELLED ◄──cancel──────────────────────┘
```

- **DRAFT.** Being prepared. Only admins in scope see it. Everything can be edited freely.
- **PUBLISHED.** Every member sees it and can register (if registration is open). It needs a
  name, a type, an organizer, a venue and dates.
- **ACTIVE.** Starts by itself on the start date. There is no scheduler in the app, so the
  server moves every PUBLISHED event whose start date has come to ACTIVE whenever events are
  read or written. This is audited as a system action and works the same as "has started".
- **COMPLETED.** The admin completes the event on or after its last day. It is final.
- **CANCELLED.** Allowed from DRAFT, PUBLISHED or ACTIVE, with a required reason. It is final.
  Members still see a cancelled published event, with the reason.
- **No reopening** of COMPLETED or CANCELLED (decision #4).

## 5.2 Rescheduling (an action)

- Allowed while PUBLISHED or ACTIVE, with a required reason. A DRAFT event is simply edited.
- The new dates replace the old ones. The old dates, new dates and reason are kept in the
  event's history (BR-035/083).
- The status follows the new dates. An ACTIVE event moved to a future start date goes back to
  PUBLISHED.
- Days are rebuilt to match the new dates. A day that already has attendance cannot be dropped:
  the reschedule is refused and the page names the day.
- Registrations stay. Registered members are notified (section 9).

## 5.3 Corrections after the end

A COMPLETED or CANCELLED event can have its description, venue name text, minutes and decision
text corrected. The status and dates cannot change. A reason is required, and the old and new
text go into the history.

## 5.4 Event fields

`event` table: `event_id` (`EVT<n>`), type, name, description, organizer (organization), venue,
start date, end date (the same date for a one-day event), optional festival date (section 10),
participant types (section 6), registration open yes/no, optional registration closing date,
registration needs payment yes/no, status, cancellation reason, `copied_from_event_pk`, and the
audit columns.

## 5.5 Days and sessions

- **Days** (`event_day`): one row per date from start to end, created by the server whenever
  the dates are set or changed. A day may have its own venue. When it has none, it uses the
  event's.
- **Sessions** (`event_session`): optional and defined by the organizer (P&E-ARCH-002). Name,
  day, start and end time, optional venue, order. Sessions never become events of their own
  (BR-111).

## 5.6 Copy for next year (decision #14)

"Copy this event" makes a new DRAFT event. It copies the type, organizer, name, description,
venue, participant types, registration settings and sessions, with session times kept and days
shifted. It takes a NEW start date (and end date). It does not copy registrations, attendance,
history, finance or Advisory Board minutes. The copy records which event it came from.

## 5.7 History

`event_history` (P&E-owned) is the readable record of what happened. Each row has an action
(CREATED, PUBLISHED, STARTED, RESCHEDULED, CANCELLED, COMPLETED, CORRECTED, COPIED), old and
new values, a reason, who did it, and when. The database audit trigger still writes its own logs
as for every table. The history adds the reason and the plain story.

---

# 6. Registration (decisions #10 and B)

- **Participant types** are master data, category `EVENT_PARTICIPANT_TYPE`: PARTICIPANT,
  DELEGATE, GUEST, VOLUNTEER, which admins can extend. When creating the event, the organizer
  chooses which types it takes (at least one if registration is open).
- **Who:** any member with an active Sangha Sevi ID, from any Sakha, for any PUBLISHED or ACTIVE
  event with registration open and its closing date not past. The member chooses one of the
  event's participant types.
- **One registration per member per event.** A member can cancel their own registration before
  the event ends. An admin can cancel anyone's, with a reason.
- **Statuses** (`event_registration`): REGISTERED (free event), PENDING_PAYMENT (paid event, not
  yet paid), CONFIRMED (paid), CANCELLED.
- **Paid registration.** Money stays in Finance (P&E-ARCH-001):
  - The event must first have its collection set up (section 8). The event's member-payable head
    carries the amount.
  - The member registers, then pays that head on their Pranami tab as for any contribution.
  - When Finance books the member's payment on the event's head, the registration becomes
    CONFIRMED and records the booked transaction. This is the one place Finance's booking calls
    into P&E.
  - P&E stores no amount and no money.
- Registering does not change anyone's Sakha or membership (BR-030/031).

---

# 7. Event attendance (decisions #11 and C)

- **Owner:** Attendance (frozen BR-029). The table `event_attendance` sits in the Attendance
  database folder and refers to the event, and optionally the day. The weekly Sangha Puja is not
  touched (Gate F).
- **What is recorded:** who was PRESENT, per event or per day. One row per member per day (or
  per event when the event is marked as a whole). A row marked by mistake is removed by soft
  delete. There is no ABSENT row: "registered but not present" is worked out when the list is
  shown.
- **Anyone who attends** is recorded, registered or not (walk-ins). The marker picks any active
  Sangha Sevi.
- **Who marks:**
  - The event's own **attendance markers**: members the organizer's admin names for that event
    (`event_attendance_marker`, P&E-owned, any active Sangha Sevi from any Sakha).
  - Anyone with `EVENT_MANAGE` on the organizer.

  A named marker needs only to be logged in: being named for the event is the authority,
  like a seat, and needs no permission. The existing Sakha-level `NSS_ERP_ATTENDANCE_MARKER` role
  is for the weekly Puja and does not by itself mark events. It is per Sakha and cannot reach a
  Kendra event.
- **When:** from the event's first day, while it is ACTIVE, and until 7 days after it is
  COMPLETED (late entries; owner 12-12-2026). Never for a DRAFT, PUBLISHED-not-started or CANCELLED event.

---

# 8. Finance link (decision #9)

- `financial_scope` gains a nullable `event_pk` (FK to `event`), in its CREATE TABLE.
  - A scope with an `event_pk` must be of scope type EVENT.
  - An event has at most one ACTIVE event scope.
  - **Full rebuild needed.** The P&E tables must be built before Finance, so P&E becomes a
    build phase ahead of Phase 11i.
- `POST /finance/events` takes an optional `event_pk`. When it is given, the scope's name comes
  from the event, and the organizer must be the event's organizer.
- The event screen has **"Set up collection"** for an admin with `EVENT_MANAGE` and the Finance
  rights Finance already demands (`FINANCE_CONFIGURE` in scope). Without the Finance rights, the
  button says who can do it.
- Finance's own hidden event form in the admin console stays hidden (events have their own
  module). The member's Pranami card shows the event's name as today.
- Finance rules are not changed by this tier. That includes the active year, approvals and
  receipts. Tier 12 stays paused.

---

# 9. In-app notices (decisions #15 and A)

There is no notification system in the app, and P&E does not build a general one (BR-045/046:
notification is integration, not event ownership). For events:

- The member's dashboard gets an **Events** tab and a count badge of **new notices**:
  - events published since the member last looked;
  - events rescheduled or cancelled since then (for everyone);
  - changes to the member's own registration (cancelled by an admin, confirmed after payment).
- The notices are read from `event_history`. There are no copies per member, so publishing an
  event does not write one row per member.
- One small table, `event_notice_seen` (one row per Sangha Sevi: last-seen time), clears the
  badge when the member opens the tab.
- No email, SMS or push. These need a provider decision first (owner open item).

---

# 10. Festival link (decisions #13 and E)

- `event.festival_calendar_date_pk` is optional and points at the existing festival calendar
  (`festival_calendar_date`, Foundation-owned).
- When it is chosen, the start date defaults to the festival's observed date. It can still be
  changed, and the link is then kept as a label.
- No festivals are seeded by this tier.
- **An event admin adds the festival for their own event** (owner 12-12-2026). From the event
  form, anyone with `EVENT_MANAGE` may add to the master festival calendar:
  - a new festival (name, optional Odia name);
  - that festival's date for a year that has no date yet.

  The added entry is shared by everyone, and other admins pick it from the list.
- **Limits on what an event admin can do in the calendar:**
  - An event admin can only ADD. Changing or removing an existing festival or date stays with
    `FOUNDATION_CALENDAR_MANAGE`, as today.
  - A festival that drives system rules (`is_erp_reference_date`, e.g. Dola Purnima, which sets
    the Parichaya Patra dates) is never added to or dated this way.
  - Every addition is audited.
- This is a small Foundation change: one add-only endpoint path for `EVENT_MANAGE`. The existing
  Festival Calendar screen and rules stay as they are.
- A programme type may name a default festival (e.g. Rasoutsaba → Rasa Purnima, once added). A
  new event of that type then suggests that year's festival date.

---

# 11. Advisory Board meetings (decisions #12 and D)

- A meeting is an event of type `ADVISORY_BOARD_MEETING`, organized by the Advisory Board
  organization. It follows the normal statuses, venue, days and attendance.
- **Minutes:** `advisory_board_meeting` (P&E-owned extension, one row per meeting event).
  Minutes text, date recorded, and who recorded it.
- **Decisions:** `advisory_board_decision` (P&E-owned). Each has:
  - a decision number `ABD<n>`;
  - the meeting event;
  - the decision text;
  - who it is assigned to: a member (Sangha Sevi) and/or an organization;
  - an optional target date;
  - a status, OPEN → DONE, with a closing note.
- **Who:** `EVENT_MANAGE` on the Advisory Board organization (the Advisory Board admin, i.e. its
  President or Secretary by seat, or the appointed admin, and the NSS ERP Administrator).
- **Visibility:** minutes and decisions are seen only by those admins and by the members a
  decision is assigned to, who see their own decisions. The Kendra Governing Body does NOT see
  them by virtue of its seats (owner 12-12-2026). Every member sees only the meeting
  itself (date, venue), like any published event.
- After the meeting is COMPLETED, minutes and decision text are changed only by correction with
  a reason (section 5.3). A decision's OPEN → DONE stays possible.

---

# 12. Draft rules this document replaces

| Draft rule | Replaced by |
|-----------|-------------|
| BR-033 / BR-069 Publication authority (pending) | Section 3: `EVENT_MANAGE` + scope on the organizer |
| BR-034 / BR-070 Cancellation (pending authority) | Section 5.1: reason required, final |
| BR-035 / BR-071 Rescheduling (status or action) | Section 5.2: an action, not a status |
| BR-039 Post-completion editing (pending) | Section 5.3: correction with a reason |
| BR-045 / BR-046 Notification (pending) | Section 9: in-app notices only |
| BR-050 Annual event generation (pending) | Section 5.6: copy by hand, no automatic generation |
| BR-068 Event creation authority (pending) | Section 3 |
| BR-081 Event status values (candidate) | Section 5.1: the five statuses |
| BR-093 Event location snapshot, and the 1-or-many location question | Section 5.5: one venue per event, optional per day |
| SOL-MOD21-005 §40 padded event code | `EVT<n>` |
| SOL-MOD21-005 §44 notification ownership (pending) | Section 9 |
| SOL-MOD21-005 the history table name (`event_history` vs `event_status_history`) | `event_history` |
| The outdated organization-type lists in SOL-MOD21-001/004 | Decision #6, plus the Advisory Board for its meetings |
| "API / UI deferred" (BR-118 / BR-119) | Built in this tier |
| "Registration owner" (contradictory in the drafts) | P&E-owned, per frozen P&E-ARCH-001 (section 6) |

Rules not listed here stay as drafted (for example Organizer ≠ Location, Patha Chakra is an
organization, an event creates no person, organization or login identity, and soft delete and
history are never deleted).

---

# 13. Tables

| Table | Owner | Folder |
|-------|-------|--------|
| `programme_type` | P&E | `ddl/16_programmes_events/` |
| `event_location` (venues, `VEN<n>`) | P&E | same |
| `event` | P&E | same |
| `event_participant_type` (the types an event takes) | P&E | same |
| `event_day` | P&E | same |
| `event_session` | P&E | same |
| `event_history` | P&E | same |
| `event_registration` | P&E | same |
| `event_attendance_marker` | P&E | same |
| `event_notice_seen` | P&E | same |
| `advisory_board_meeting` | P&E (extension) | same |
| `advisory_board_decision` | P&E (extension) | same |
| `event_attendance` | **Attendance** | `ddl/10_attendance/` (built after the P&E tables, since it points at them) |
| `financial_scope.event_pk` (new column) | Finance | `ddl/14_finance/02_financial_scope.sql` |

Every table follows the usual rules:

- `_pk` UUIDs and unpadded business IDs;
- audit columns and soft delete;
- the audit-actor FK patch (no hand-written actor FKs);
- the live-refresh feed (`LIVE_FEED_TABLES` plus the trigger list);
- the existence-gated build in `02_build.sh`, `.ps1` and `render_build.sh`, all three kept the
  same.

---

# 14. What gets built (after the freeze)

1. **Docs:** bring SOL-MOD21-001 .. 005 into line with this record.
2. **Database:** the tables in section 13, plus seeds for:
   - the programme types;
   - the participant types;
   - the three permissions and their grants;
   - the `EVT`, `VEN` and `ABD` id counters.
3. **API:** a new router `api/routers/events.py` under `/api/v1/events`, with the rules in
   `api/services/event_service.py`. It covers types, venues, events, days, sessions, lifecycle,
   copy, registration, markers, notices and Advisory Board minutes and decisions. Event
   attendance endpoints go in `attendance.py`, which owns them. There is a small Finance change
   (`event_pk` on `POST /finance/events`, and confirming a paid registration on booking).
4. **UI:**
   - an admin console group "Programmes & Events" with tabs Events, Venues and Programme Types,
     and an event detail with days, sessions, registrations, attendance, collection, and minutes
     and decisions;
   - a member dashboard "Events" tab with the list, register, my registrations and notices.
5. **Tests:** db, api, security and ui for every rule above. Tests clean up their own data.

---

# 15. Follow-up answers (owner 12-12-2026)

1. **Late attendance window:** 7 days after COMPLETED. Yes.
2. **Advisory Board minutes:** the Advisory Board admins and the NSS ERP Administrator only. The
   Kendra Governing Body does not see them.
3. **Festival dates:** an event admin adds the festival and its date for their own event to
   the master calendar, add-only (section 10).

# 16. Confirmed defaults (owner 12-12-2026)

1. **Advisory Board decision statuses:** OPEN / DONE only.
2. **Email / SMS notices:** not built in this tier. They need a provider first.
3. **Kumari / Sevak / local Mahila wing events:** a later tier (decision #6).

No point in this record is left open.

# 17. Addendum — owner decisions after the freeze (12-12-2026, while building the database)

Recorded on the owner's instruction. These add to the record and override any earlier sentence they conflict
with.

1. **Whole-event mark as well as per-day marks** ("add event wide mark too including per-day marking").
   `event_attendance.event_day_pk` is optional:
   - NULL means present for the whole event; set means present on that day.
   - Both kinds may be used at the same event.
   - Each member has at most one whole-event mark per event and one mark per day.
2. **Event attendance is marked live, like the weekly Puja register** ("use this for all types of attendance
   marker"). Several markers at once see each other's marks within seconds:
   - The event register has its own poll, `GET /attendance/events/{pk}/live`, with `since` and an ETag, and
     each row is conflict-checked by its version. It is the same mechanism as
     `GET /attendance/pujas/{pk}/live`, and the same shared screen code (`attendance-register.js`) is reused,
     not copied.
   - Attendance tables stay off the general live-refresh feed, as every attendance table does.
   - The database side is the index `idx_event_attendance_last_change`.
3. **An event lasts at most 60 days** (`chk_event_length`), so its list of days stays short.

**Sentences these change:**
- §7 "One row per member per day (or per event when the event is marked as a whole)" reads with item 1.
- §13 "the live-refresh feed" applies to every P&E table except `event_notice_seen`, `event_attendance` and
  `event_attendance_marker`.

# 18. Addendum — who organizes (owner 13-12-2026, while building the API)

Recorded on the owner's instruction. Overrides decision #6 and §4 where they differ.

1. **The organizer level of a programme type is configurable, none is fixed now.** The programme-type administrators
   (`EVENT_CONFIGURE`: the NSS ERP Administrator and the Kendra Administrator) can later restrict a type to certain
   levels. For example, "Janmoutsaba: Kendra only" means a Sakha cannot organize it. This uses the type's existing
   `allowed_organizer_type_codes`; there is no new column.
2. **Every type starts open to these levels:**
   - the Kendra;
   - a Sakha (Sangha or Asana);
   - an **Anchalika / Zilla Sangha** (new: decision #6 had excluded them);
   - a Patha Chakra;
   - the central Mahila Sangha.

   The local Mahila Sangha and the other wings stay a later tier.
3. **The Advisory Board is never an organizer option** (answer (a)). It organizes only the "Advisory Board Meeting"
   type and gets those automatically. Its minutes and decisions are unchanged (§11).
4. **Rasoutsaba is not seeded.** Admins add it as a programme type when needed. The seeded types are Kishor Puja,
   Janmoutsaba, Saradiya Alochana Chakra, UPBS, Special Event and Advisory Board Meeting.
5. **The creator's own organization is the organizer by default.** A new event's organizer is filled in from the
   creating admin's scope:
   - a Sakha / Zilla / Anchalika / Patha Chakra admin → that organization;
   - a Kendra admin or the NSS ERP Administrator → the Kendra;
   - the Mahila admin → the central Mahila Sangha;
   - an Advisory Board meeting → the Advisory Board.

   It may be changed, within the admin's scope, while the event is a draft. When the scope names no single organization
   that the type allows, the admin chooses.

# 19. Addendum — meetings leave Programmes & Events (owner 14-12-2026)

Recorded on the owner's instruction ("an Advisory Board meeting is a meeting, not an event"). Overrides decision #11,
§11 and §18 items 3-5 where they mention the meeting. The meeting rules themselves are in Governance:
`docs/03_Solution/modules/governance/06_governance_meetings_owner_decisions.md` (SOL-GOV-006, FROZEN 14-12-2026).

1. **An event is never a meeting.** The `ADVISORY_BOARD_MEETING` programme type is removed from the seed. The seeded
   types are Kishor Puja, Janmoutsaba, Saradiya Alochana Chakra, UPBS and Special Event.
2. **The meeting tables leave this module.** `advisory_board_meeting` and `advisory_board_decision` are removed from
   `ddl/16_programmes_events/`; Governance's meeting tables take their place, for every body, the combined meeting and
   the General Body. Full rebuild.
3. **Removed from the events API and screens:** the minutes and decisions endpoints, `can_see_minutes`, the admin
   "Minutes & decisions" section and the member "Decisions assigned to me" view (it moves to the member's Governance /
   Advisory Board tab, for body members only).
4. **The Advisory Board is never an organizer** (§18 item 3 stands); with its meeting type gone it organizes no event.
5. **UPBS and the General Body.** The Bye-Law holds the General Body "at the time of Utkal Pradeshik Bhakta Sammilani"
   (REF-003-E[b]), so a General Body meeting is linked to that year's UPBS event (SOL-GOV-006 rule M-15). The event
   itself is unchanged.


# 20. Addendum — who is expected, and the event's money (owner 15-12-2026 and 16-12-2026) — APPROVED 16-12-2026

**Status: APPROVED by the owner on 16-12-2026.** Recorded from the owner's answers of 15-12-2026 and 16-12-2026. It overrides §6 (participant types, paid registration),
§8 (finance link) and §9 where they differ. It carries the idea of the Sevak participation rules over to every event:
the three separate numbers of `docs/03_Solution/modules/sevak/04_sevak_participation_rules.md` §32-40 (eligible,
probable, actual).

## 20.1 Every event, every member

1. These rules apply to **every event**, not only Sevak events.
2. **Every member is a participant.** Any active Sangha Sevi, of any membership type, may take part. Participant
   types no longer limit who may register. A registration is simply "participant"; the participant-type master data
   stays for the record but is no longer asked.

## 20.2 The question: "Will you attend?"

1. When an event is PUBLISHED, every member of the **organizing body** is asked "Will you attend?" with three answers:
   **Yes / No / Maybe**. The question arrives as an in-app notice and on the member's Events tab.
2. **The organizing body's members** (owner 16-12-2026, 20.9 Q1):
   - an event of a Sakha (Sangha or Asana): the members whose home Sakha is that Sakha;
   - of an Anchalika / Zilla Sangha or a Patha Chakra: the members whose home Sakha lies under it;
   - of the Kendra: every member;
   - of the central Mahila Sangha: every female member (the derived Mahila rule Finance already uses);
   - and, for a Sakha and everything above it, the **Darshak attendees** of those Sakhas too (owner: "yes, everyone").
   A member is asked once per event, however many of these reasons apply.
3. **Members from outside the organizing body** are not asked; they may register for the event (§6), and a
   registration counts as their Yes.
4. **Yes registers the member** (the same `event_registration` row as §6). A No or Maybe does not register. Changing
   Yes to No or Maybe cancels the registration.
   A **Maybe** member may still pay the event's Pranami in advance (owner 16-12-2026, Q4); the payment stays theirs
   whatever they answer later, and paying does not by itself turn the answer into Yes.
5. **Answers can change until the first day.** From the first day they are locked; attendance is still marked for
   anyone who comes (§7 unchanged, walk-ins included).

## 20.3 The numbers (always live)

The event page shows, and keeps current:

| Number | What it counts |
|---|---|
| Asked | Members of the organizing body who were asked |
| Yes / Maybe / No / No reply | Their answers, each shown separately |
| Registered from outside | Members from outside the organizing body who registered |
| **Expected (probable)** | **Yes + Maybe + registered from outside**. "No reply" is NOT counted |
| Present | Who was marked present (§7), per day and for the whole event |

These are separate numbers and are never treated as interchangeable (Sevak rules §35). Present is not limited to the
expected list (Sevak rules §39).

## 20.4 Pranami for the event

1. **Everyone who registers pays the event's Pranami, including the organizing Sakha's own members.** The member
   pays it on the Pranami tab (§6, unchanged path); the registration is confirmed when Finance books it.
2. **A fixed amount, decided by the organizer** (owner 16-12-2026, Q2): the organizer sets it on the event's fee head;
   a member pays exactly that amount.

## 20.5 The event's money: global scope, year sub-scope, heads

1. **Shape** (owner 16-12-2026):
   `Ekamra Sakha` → `Rasa` (the event's **global scope**: no financial year, spans years) → `Rasa 2026` (the
   **sub-scope** for the current financial year, its parent = the global scope) → all the heads that collect into
   the sub-scope.
2. **Choosing it:** when an admin creates an event, they pick an **existing** global scope and year sub-scope of the
   organizer. The scope and sub-scope are made by a finance administrator, as every scope is (Finance rule: only a
   finance administrator creates scopes and funds). An event may be created before they exist and linked later.
3. **Changing it:** once set, only the organizer's **Treasurer (by seat) or a Finance administrator** may change the
   link. An ordinary admin, the event admin included, may not.
4. **Money in** = every POSTED / SETTLED income entry on the heads of the event's sub-scope.
   **Money spent** = every POSTED / SETTLED expense entry recorded in the event's sub-scope.
   Both are read from Finance, never stored on the event (P&E-ARCH-001: money stays in Finance).
5. **Planned figures** (owner 16-12-2026, Q3): the event carries **two totals**, a planned income and a planned spending,
   shown beside the actual money in and spent. A **"See the details"** view breaks the actual figures down head by
   head, and lists the entries behind each, read from Finance (no planned figure per head).
6. The money summary is live, before, during and after the event.

## 20.6 What this changes elsewhere

- **§6 Registration:** no participant-type choice; Yes is a registration; the organizing Sakha's members pay too.
- **§8 Finance link:** `POST /finance/events`, which made a new EVENT scope and head in one call, gives way to
  picking an existing global scope + year sub-scope. Its fee head becomes one of the sub-scope's heads.
- **§9 Notices:** a new notice kind, the attendance question.
- **Finance module:** sub-scopes are already in the database (`financial_scope.parent_scope_pk`) and accepted by
  `POST /finance/scopes`. New Finance rules, to be recorded in the Finance docs on approval: a year sub-scope has a
  financial year and a parent global scope of the same Sangha with no year; the Finance screens let a finance
  administrator make and see them. Every other Finance rule is unchanged (active year, approvals, receipts, closing).

## 20.7 Data (sketch, final at DDL)

- New table `event_attendance_response`: event, Sangha Sevi, answer (YES / NO / MAYBE), answered at, version; one live
  row per member per event; history kept by the audit trail.
- `event` gains the two planned amounts (`planned_income`, `planned_spending`). The link to the year sub-scope is kept
  on the Finance side, `financial_scope.event_pk` (already there, one live scope per event): Finance's tables are
  built after the events tables, so the event cannot point at the scope. An event's scope must be a year sub-scope
  (CHECK `chk_financial_scope_event_sub_scope`), and a global scope has at most one live sub-scope per financial
  year (`uq_financial_scope_sub_scope_year`); the Finance rule is FIN-BR-069.
- Changes an existing table: **full rebuild**.

## 20.8 Authority (unchanged except 20.5.3)

Creating, publishing and running the event: `EVENT_MANAGE` + scope on the organizer (§3). Answering the question and
registering: the member, login only. Changing the event's Finance link: the Treasurer seat or a Finance administrator.

## 20.9 Answered (owner 16-12-2026)

1. **Q1 Who is asked:** the list in 20.2.2 is right, and Darshak attendees are asked too ("yes, everyone").
2. **Q2 Pranami amount:** fixed, decided by the organizer (20.4.2).
3. **Q3 Planned figures:** two totals, with an option to see the details (20.5.5).
4. **Q4 Maybe:** a Maybe member may pay the Pranami in advance (20.2.4).

Nothing in §20 is left open. Approved by the owner on 16-12-2026.


# 21. Addendum — the event form: programme types, name, organizer, venue (owner 17-12-2026) — APPROVED 17-12-2026

**Status: APPROVED by the owner on 17-12-2026.** It amends decision #7 (venues) and §18 (the organizer) where they differ.

## 21.1 Programme types are not fixed

1. The event form's programme-type dropdown has a **"+ Add a new type"** choice. It opens a popup in the middle of the
   screen asking for the name only; the new type is stored in the database and the list is **NSS-wide**, so everyone
   sees it the next time they open the dropdown.
2. **Anyone who can create events** (`EVENT_MANAGE`) may add one. The code is made from the name (nobody types it); the
   organizer levels start as the defaults (§18). The same name twice (capitals ignored) is refused.
3. Restricting a type's levels, the annual flag, the default festival and switching a type off stay on the Programme
   Types screen (`EVENT_CONFIGURE`).

## 21.2 The event name

Choosing a programme type copies its name into the event name, which stays editable. Changing the type again replaces
the name only while the user has not typed their own.

## 21.3 The organizer is fixed

The organizer is the logged-in user's **own organization**, shown and not editable. A user who is admin of more than one
organization picks among **their own** only; the NSS ERP Administrator and NSS-wide admins get the Kendra (§18). The API
refuses another organizer; the NSS ERP Administrator (super administrator, by role) may still name one for support work.

## 21.4 The venue

Decision #7 said an organization is not an event location. **Amended:** a venue may be an organization's **premises**.
The venue choice is:

1. **Satsikhya Mandira, Bhubaneswar** (the Kendra's premises) and **Smruti Mandira, Puri** - always offered;
2. **Own premises** - the organizer's own, when it has a premises address (not offered when it is one of the two above,
   nor for an Anchalika / Zilla Sangha or Patha Chakra, which have no premises address by ORG-BR-099);
3. **Another Sakha** - a searchable list of every Sakha with a premises address (NSS-wide: a venue is a place, not an
   authority);
4. **Another place** - the existing venue list, with **"+ New venue"**.

The address shown for premises is always the organization's, read live and never copied. One venue row per organization
(`event_location.organization_pk`); a premises venue is not edited or removed on the Venues screen.

## 21.5 Popups

"+ New venue", "+ Add a festival date" and "+ Add a new type" open a popup in the middle of the screen, sized to it.

## 21.6 Data

`event_location.organization_pk` (nullable FK, one active row per organization; a premises row carries no address of its
own); the two standing venues are seeded. Changes an existing table: **full rebuild**.


# 22. Addendum — the event's money set up on the event form (owner 17-12-2026, option B) — APPROVED 17-12-2026

**Status: APPROVED by the owner on 17-12-2026** ("b"). It amends §20.5.2 (pick an EXISTING sub-scope) and §20.6 (the Pranami
set up only after the event exists) for a creator who is a finance administrator.

1. The New event form has a **Money** section: where the money is kept, and the fixed Pranami.
2. **Where it is kept:** pick an existing year sub-scope (as before), or - for a **finance administrator of the organizer**
   (Treasurer / President / Secretary by seat, a Finance role, or the NSS ERP Administrator) - **"Make <programme> <year>
   now"**: this financial year's sub-scope under a chosen global scope of the organizer, or under the one named after the
   programme type, which is made when missing. A free sub-scope already there for that year is reused; one keeping another
   event's money is refused with the reason (one sub-scope per global scope per year, FIN-BR-069).
3. **Pranami:** with "Members may register" and "Registration needs a fixed Pranami", a finance administrator (who also
   holds `FINANCE_CONFIGURE`) enters the **fixed amount** and the **receiving account**; it becomes the event's ONE_TIME
   Pranami head in the sub-scope (§20.4). Everyone else sees where it is set later (event Overview → Pranami collection).
4. **One save, all or nothing:** the event, the scope(s) and the head are made together by Finance's own handlers (the
   same rules as Finance → Years & Scopes and the event's Pranami collection); a refused step leaves nothing behind.
5. Only finance administrators make scopes (unchanged). No data change; no rebuild.

---

# 23. A Patha Chakra event asks its own members (owner 20-12-2026)

§20.2.2 asked "the members of the Sakhas under" an Anchalika / Zilla / Patha Chakra. No Sakha is ever under a Patha Chakra
(ORG-BR-088: its parent is the Kendra; ORG-BR-090: a Sakha's parent is an Anchalika or a Zilla), so a Patha Chakra event asked
nobody and its Expected count stayed 0.

1. **A Patha Chakra event asks the members of that Patha Chakra** (owner 20-12-2026).
2. **Who its members are:** a Patha Chakra is founded by three Sangha Sevis (of one Sakha or several) and other Sangha Sevis may
   join it; each member's membership still belongs to his Sakha (membership of NSS is always through a Sakha Sangha). Patha
   Chakra membership itself is not built yet; until it is, the members are the people seated on its Governing Body (President,
   Secretary, Treasurer - substantive or acting, the shared seat lookup).
3. ONE definition, `event_service.patha_chakra_members_sql()`; when Patha Chakra membership is built, only that function widens.
   Anchalika / Zilla events still ask the members of the Sakhas under them. No data change; no rebuild.
