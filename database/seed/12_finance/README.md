# database/seed/12_finance/

Finance (Tier 12) reference data and starting rules. Only idempotent patches: each file is run by `run_sql` / `Invoke-Sql` on every build (`02_build.sh`/`.ps1`, `render_build.sh`, Phase 11i), re-runnable without duplicating or overwriting an admin's edits. Table design: `database/ddl/14_finance/README.md`; module doc: `docs/03_Solution/modules/finance/`.

| File | Loads |
|---|---|
| `01_finance_reference_data_patch.sql` | `PAYMENT_METHOD` master data (incl. UPI), id sequences (`FTX`/`RCT`/`PAY`/`FTR`/`PRQ`), the initial financial year 2026-27 |
| `02_finance_head_templates_patch.sql` | The Kendra finance-head templates (a Sangha adopts them as copies) |
| `03_finance_disbursement_purpose_patch.sql` | `DISBURSEMENT_PURPOSE` master data (`KENDRA_*` / `MAHILA_*`, Bye-Law F / Mahila 7) |
| `04_finance_head_approval_patch.sql` | Flags the pre-defined income heads `skips_approval`; adds the `MEMBER_REIMBURSEMENT` template |
| `05_fund_type_code_patch.sql` / `06_scope_type_code_patch.sql` | `FUND_TYPE_CODE` / `SCOPE_TYPE_CODE` master data (short codes used to make fund and scope codes) |
| `07_sinking_reimbursement_patch.sql` | Sinking Fund reimbursement head, purpose and id sequence |
| `08_finance_approval_rule_seed.sql` | Starting approval-rule matrix of SOL-FIN-006 section 3 into `finance_approval_rule` (all-or-nothing per organization type + record kind, so a rebuild never undoes a default changed in the application) and the `FRC` id sequence |

Order matters: the files are wired in `02_build.sh` after the `ddl/14_finance/` table files (`08_` after DDL `30_`; the former DDL patch scripts were folded into the table DDL on 2026-12-02). Finance permissions and roles are NOT here: they live in `database/seed/00_bootstrap/08`-`12`.
