# database/ddl/18_settings/

Settings DDL — 3 tables (owner decisions 2026-12-28 / 12-29: one Settings tab for members and admins).
Build Phase 11l in `02_build.sh` / `02_build.ps1` / `render_build.sh`, after the Notice board (Phase 11k)
and before the writer grant (Phase 12) and the audit trigger (Phase 14). New tables: a normal re-run of
the build creates them; a change to an existing one's DDL needs a full rebuild.

| # | File | Table | Depends on |
|--:|------|-------|------------|
| 01 | `01_runtime_setting.sql` | `runtime_setting` | — |
| 02 | `02_notification_preference.sql` | `notification_preference` | `person` |
| 03 | `03_notification_phone_channel.sql` | `notification_phone_channel` | `person` |

- **`runtime_setting`** — the settings the app reads while running, entered by the NSS ERP Administrator
  on the Settings tab instead of `api/.env` (mail, Google sign-in, public address, temporary-password days,
  online-payment keys). Named like the environment variable each one replaces; a setting with no active
  row falls back to the environment, so an install that keeps using `.env` / Render works as before.
  Secrets are stored only in `value_encrypted` (AES-256-GCM, key `SETTINGS_ENCRYPTION_KEY` in the
  environment, the setting key as associated data) and are write-only on the page. The audit trigger
  (v1.6) never copies `value_encrypted` into the audit tables. One active row per key; a change
  soft-deletes the old row.
- **`notification_preference`** — a person's choice per message category and channel, `EMAIL` or `PHONE`
  (no row = on). The categories that can never be switched off (security, receipts) are never stored.
- **`notification_phone_channel`** — how `PHONE` messages reach the person's mobile: `SMS` (no row, the
  default for everyone) or `WHATSAPP` (then no text messages). One switch per person (owner 2026-12-29).
  Both choices can be saved before a text-message or WhatsApp provider exists.

Which keys and categories exist, which are secret and who may change them is ONE list in the application
(`api/services/settings_service.py`), so adding one needs no DDL.
