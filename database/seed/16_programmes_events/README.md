# database/seed/16_programmes_events/

Programmes & Events (Module #21, Tier 8; SOL-MOD21-006, frozen 12-12-2026). The module's reference data is one
idempotent patch. It runs with `run_sql` / `Invoke-Sql` on every build, in Phase 11h2 after the P&E tables, using
`INSERT ... ON CONFLICT DO NOTHING`. A re-run never overwrites a value or programme type an admin has renamed or
switched off.

| File | Contents |
|---|---|
| `01_programmes_events_reference_data_patch.sql` | **id sequences:** `EVENT` (`EVT<n>`) and `EVENT_LOCATION` (`VEN<n>`), unpadded.<br>**Master category:** `EVENT_PARTICIPANT_TYPE`, with PARTICIPANT, DELEGATE, GUEST and VOLUNTEER (admin-extendable).<br>**Programme types (5):** KISHOR_PUJA, JANMOUTSABA, SARADIYA_ALOCHANA_CHAKRA and UPBS (BR-003), plus SPECIAL_EVENT (BR-099). Rasoutsaba is not seeded (owner 13-12-2026). All five start open to the Kendra, every Sakha-like type, the Anchalika / Zilla Sangha, the Patha Chakra and the central Mahila Sangha (§18; restricting a type to certain levels is done later by the programme-type administrators). There is no meeting type (owner 14-12-2026, §19): meetings and their `GM` / `GMD` numbers are Governance's (`seed/08_governance/05_…`).<br>**No festivals** (answer E): an event admin adds the festival for their own event. |

The RBAC is `seed/00_bootstrap/13_event_permissions_patch.sql`. It adds `EVENT_VIEW`, `EVENT_MANAGE` and
`EVENT_CONFIGURE`, plus 20 grants.
