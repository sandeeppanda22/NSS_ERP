# database/seed/16_programmes_events/

Programmes & Events (Module #21, Tier 8; SOL-MOD21-006, frozen 12-12-2026). The module's reference data is one
idempotent patch. It runs with `run_sql` / `Invoke-Sql` on every build, in Phase 11h2 after the P&E tables, using
`INSERT ... ON CONFLICT DO NOTHING`. A re-run never overwrites a value or programme type an admin has renamed or
switched off.

| File | Contents |
|---|---|
| `01_programmes_events_reference_data_patch.sql` | **id sequences:** `EVENT` (`EVT<n>`), `EVENT_LOCATION` (`VEN<n>`) and `ADVISORY_BOARD_DECISION` (`ABD<n>`), all unpadded.<br>**Master category:** `EVENT_PARTICIPANT_TYPE`, with PARTICIPANT, DELEGATE, GUEST and VOLUNTEER (admin-extendable).<br>**Programme types (7):** KISHOR_PUJA, JANMOUTSABA, SARADIYA_ALOCHANA_CHAKRA, UPBS and RASOUTSABA (BR-003), plus SPECIAL_EVENT (BR-099). These six allow KENDRA, SAKHA_SANGHA, SAKHA_ASANA, PATHA_CHAKRA and MAHILA_SANGHA as organizers (decision #6). The seventh, ADVISORY_BOARD_MEETING, is a system type whose only organizer is ADVISORY_BOARD.<br>**No festivals** (answer E): an event admin adds the festival for their own event. |

The RBAC is `seed/00_bootstrap/13_event_permissions_patch.sql`. It adds `EVENT_VIEW`, `EVENT_MANAGE` and
`EVENT_CONFIGURE`, plus 20 grants.
