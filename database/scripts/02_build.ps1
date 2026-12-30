# =====================================================
# NSS ERP — Full Database Build (PowerShell)
# =====================================================
#
# Executes all DDL and seed scripts in the frozen
# SOL-ARCH-011 phase order for currently implemented
# modules only.
#
# Authority: SOL-ARCH-010, SOL-ARCH-011
# Version: 2.17 - Phase 11h3 Governance meetings (SOL-GOV-006, FROZEN 14-12-2026): 6 tables + guards + the GM / GMD
#            number sequences, after Programmes & Events and before Finance; the two Advisory Board meeting tables leave
#            Programmes & Events (SOL-MOD21-006 §19); the budget / audit name their meeting + decision; 125 tables (2026-12-14).
# Version: 2.16 - Phase 11h2 Programmes & Events (Tier 8, SOL-MOD21-006): 11 P&E tables + Attendance's event_attendance
#            BEFORE Finance (financial_scope.event_pk points at nss.event) and event_registration AFTER it (it points
#            at nss.financial_transaction); + Phase 0 EVENT_* permissions patch; 121 tables (2026-12-12).
# Version: 2.15 - comment-only: Phase 11i is 25 tables and the total 108 (Phase 11j User Guide, 3 tables, included) (2026-12-12).
# Version: 2.10 - Phase 11i Finance (12 tables, 91 total; + disbursement authority) + Phase 0 FINANCE_* permissions patch + Finance reference-data patch (2026-11-10);
#          desk-checked by analogy with 02_build.sh only (no PowerShell host available).
# Version: 2.9  - Phase 11h live-refresh change marker (1 table, 79 total) (2026-11-03);
#          desk-checked by analogy with 02_build.sh only (no PowerShell host available).
# Version: 2.8  - Phase 11g Assets & Property (7 tables, 78 total) + Phase 0 ASSET_VIEW/ASSET_MANAGE patch (2026-11-02);
#          desk-checked by analogy with 02_build.sh only (no PowerShell host available).
# Version: 2.7  - header/phase audit (2026-11-01): 71 tables in 13 table-creating phases; all
#          idempotent patch files (Invoke-Sql, run every build) listed below;
#          Invoke-Sql / Phase 13b run psql under ErrorActionPreference=Continue
#          (Windows PowerShell 5.1 threw on psql NOTICE/stderr text under Stop).
#          NOTE: the 2026-10-30..11-01 edits to this .ps1 have never been run by the maintainers (no Windows /
#          PowerShell host) - this week's edits were made by analogy with
#          02_build.sh and desk-checked only.
# Version: 2.6  - reinstate post_office (SOL-ARCH-010 Amendment, 2026-10-03:
#          Member-Assisted Geographic Entry). A PIN can hold many post
#          offices; post_office is one of the four member-writable
#          geographic levels. Supersedes the v2.5 retirement note below.
# Version: 2.5  - drop post_office (retired 2026-10-02: Simplified Geography
#          Model - district now lives on city_village, not a separate
#          office-grain table)
#
# Usage:
#   .\database\scripts\02_build.ps1 [-DbName nss_erp] [-DbUser nss_db_owner] [-DbHost localhost] [-DbPort 5432]
#
# Prerequisites:
#   - PostgreSQL running and accessible
#   - Database and roles created (see 00_create_database.sql)
#   - Extensions installed (see 01_extensions.sql)
#   - Role passwords set and api/.env generated (see 06_setup_env.sh)
#   - Run from the repository root directory
#
# Implemented phases:
#   Phase 0  - Bootstrap RBAC (3 tables + seed)
#   Phase 1  - Foundation DDL (14 tables: 02-13 + 16-17; system_event_log is
#              created separately in Phase 14)
#   Phase 2  - Foundation seed data (incl. ORGANIZATION_TYPE
#              category and unified STATUS category in master_data)
#   Phase 3  - Organization DDL (1 table + 4 triggers/functions)
#   Phase 4  - Organization seed data (+ Advisory Board organization patch)
#   Phase 5  - Person DDL (2 tables)
#   Phase 6  - Family DDL (6 tables)
#   Phase 7  - Membership DDL (16 tables + Sakha-only trigger, Local Sakha ID
#              allocator, home-affiliation guard)
#   Phase 7b - Deferred Foundation audit FKs (16_foundation_audit_fk.sql)
#   Phase 8  - Tier 4 Verification Seed Data (removed - no demo data)
#   Phase 9  - Grant nss_db_backend read-only access
#   Phase 10 - Authentication DDL (5 tables: user_account,
#              password_history, registration_claim, password_reset_token,
#              user_session)
#   Phase 11 - Administration DDL (2 tables)
#   Phase 11b- Governance DDL (10 tables: body_type_master,
#              position_master, body_master, body_member_assignment,
#              acting_position_assignment, election, election_nomination,
#              election_vote, election_result, election_vote_participation)
#              + ballot-immutability triggers (11_governance_immutability.sql)
#              + seat-count triggers (12_governance_seat_limits.sql)
#   Phase 11c- Governance Seed Data (body_type_master, position_master,
#              body_master + Sakha Asana governing-body patch)
#   Phase 11d- Correspondence DDL (5 tables: correspondence,
#              correspondence_document, correspondence_finance_reference,
#              correspondence_sequence_counter, correspondence_approval_step -
#              Tier 6, Administration-owned; moved from Tier 5,
#              owner-confirmed 2026-10-16)
#   Phase 11e- Attendance DDL (4 tables: weekly_sangha_puja,
#              weekly_sangha_puja_attendance, attendance_exception,
#              attendance_review - Tier 6, owner-confirmed 2026-10-27)
#   Phase 11f- Organization re-parent approval DDL (2 tables:
#              organization_reparent_request, organization_reparent_step -
#              Sakha re-parenting approval chain, owner rule 2026-10-30) and
#              Patha Chakra application / membership (4 tables:
#              patha_chakra_application, patha_chakra_application_member,
#              patha_chakra_member, patha_chakra_history + guards - owner 2026-12-20)
#   Phase 11g- Assets & Property DDL (7 tables: property, asset, custodianship,
#              property_statutory_record, maintenance_record, property_document,
#              asset_document - Module #22, Tier 6) + lifecycle/history guard
#              triggers + reference-data patch (GDR-010)
#   Phase 11h- Live refresh DDL (1 table: live_change_marker + sequence live_change_seq;
#              idempotent statement-level triggers on the watched tables)
#   Phase 11h2- Programmes & Events DDL (Tier 8; 10 tables: programme_type, event_location, event,
#              event_participant_type, event_day, event_session, event_history, event_attendance_marker,
#              event_notice_seen, event_attendance_response) + Attendance's
#              event_attendance + guard triggers + reference data; event_registration (the 11th P&E
#              table) runs at the end of Phase 11i, after the Finance tables it points at
#   Phase 11h3- Governance meetings DDL (6 tables: governance_meeting, governance_meeting_body,
#              governance_meeting_attendance, governance_meeting_decision, governance_meeting_history,
#              governance_meeting_notice_seen) + guard triggers + GM / GMD number sequences
#   Phase 11i- Finance DDL (25 tables, listed in ddl/14_finance/README.md; the first: financial_year, financial_scope, fund_master, financial_account,
#              finance_head, financial_transaction, financial_receipt, financial_payment, financial_transfer,
#              upi_payment_request, finance_gateway_event — Module Finance, Tier 12)
#   Phase 11j- User Guide DDL (3 tables: guide_topic, guide_step, guide_faq) + English content
#   Phase 12 - Grant nss_db_writer write access (Tier 5)
#   Phase 13 - Admin bootstrap seed (NSS Admin superuser)
#   Phase 13b- Geo attribution backfill (city_village/postal_code/
#              post_office submitted_by_person_pk -> P1, for rows the
#              Phase 2 bulk seed left unattributed; must run after
#              Phase 13 since P1's person_pk doesn't exist before it)
#   Phase 13c- Audit-actor FKs (ddl\13_audit_actor_fk\01_audit_actor_fk_patch.sql: FK on every *_by_sangha_sevi_pk, NOT VALID then VALIDATE)
#   Phase 14 - Audit DDL (system_event_log table + DB trigger)
#   Phase 15 - (OPTIONAL, local dev only) demo/test seed, run only when
#              $env:RUN_DEMO_SEED is truthy and database\seed\demo\nss_demo_seed.sql
#              exists (gitignored; never on Render)
#
# Idempotent patch files (run every build via Invoke-Sql; NOT
# existence-gated - they carry changes to already-existing tables or seeds to
# databases built before the change; see database/scripts/README.md):
#   Phase 0   seed/00_bootstrap/04_role_permission_mahila_advisory_board_patch.sql
#             seed/00_bootstrap/05_assets_property_permissions_patch.sql
#             seed/00_bootstrap/06_assets_property_permissions_revoke_patch.sql
#             seed/00_bootstrap/07_person_view_sensitive_auditor_revoke_patch.sql
#   Phase 3   ddl/02_organization/08_organization_singleton_trigger.sql
#             ddl/02_organization/10_sakha_like_org_type_function.sql
#   Phase 4   seed/02_organization/07_advisory_board_organization_patch.sql
#   Phase 7   ddl/05_membership/19_sakha_local_number_allocator.sql
#             ddl/05_membership/20_home_affiliation_guard.sql
#   Phase 11b ddl/08_governance/13_governance_nomination_refile_index.sql
#   Phase 11c seed/08_governance/04_sakha_asana_governing_body_patch.sql
#   Phase 11e ddl/10_attendance/05_attendance_live_version_index_patch.sql
#   Phase 11g ddl/11_assets_property/08_assets_property_guards.sql
#             ddl/11_assets_property/09_asset_custodian_org_type_function.sql
#             seed/11_assets_property/01_assets_property_reference_data_patch.sql
#             ddl/11_assets_property/12_assets_property_terminal_custody_patch.sql
#   Phase 0   seed/00_bootstrap/13_event_permissions_patch.sql (EVENT_VIEW / EVENT_MANAGE / EVENT_CONFIGURE + 20 grants)
#   Phase 11h2 ddl/16_programmes_events/13_programmes_events_guards.sql
#             ddl/10_attendance/07_event_attendance_guard.sql
#             seed/16_programmes_events/01_programmes_events_reference_data_patch.sql (EVT/VEN ids, participant types, programme types)
#   Phase 11h3 ddl/08_governance/20_governance_meeting_guards.sql
#             seed/08_governance/05_governance_meeting_reference_data_patch.sql (GM / GMD ids)
# Table count: 125 (3+14+1+2+6+16+5+2+10+5+4+3+7+1+11+6+25+3+1 = Phases 0,1,3,5,6,7,10,11,11b,11d,11e,11f,11g,11h,11h2 (10 P&E incl. event_registration + event_attendance),11h3,11i,11j,14).
#
# NOT executed:
#   - database/seed/03_person/ (no seed data - Person data lives in
#     Foundation master_data; the superseded 01_person_master_tables.sql
#     DDL/seed were removed 2026-10-01, dead code with zero references)
# =====================================================

param(
    [string]$DbName = "nss_erp",
    [string]$DbUser = "nss_db_owner",
    [string]$DbHost = "localhost",
    [int]$DbPort = 5432
)

$ErrorActionPreference = "Stop"

# Prompt for password once; export so all psql calls reuse it.
if (-not $env:PGPASSWORD) {
    # Typing is hidden by default; SHOW_DB_PASSWORD=1 shows it (to see what you type; keep it off on a shared screen).
    if (@("1", "true", "yes", "on") -contains "$($env:SHOW_DB_PASSWORD)".ToLower()) {
        $env:PGPASSWORD = Read-Host "Password for ${DbUser}@${DbHost}:${DbPort}/${DbName} (visible)"
    } else {
        $securePass = Read-Host "Password for ${DbUser}@${DbHost}:${DbPort}/${DbName}" -AsSecureString
        $env:PGPASSWORD = [Runtime.InteropServices.Marshal]::PtrToStringAuto(
            [Runtime.InteropServices.Marshal]::SecureStringToBSTR($securePass)
        )
    }
}

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$RepoRoot = (Resolve-Path "$ScriptDir\..\..").Path
$DdlBase = "$RepoRoot\database\ddl"
$SeedBase = "$RepoRoot\database\seed"

# -------------------------------------------------
# Install Python dependencies
# -------------------------------------------------
# $env:PYTHON picks the interpreter for the dependency install AND the admin
# bootstrap (default: whatever `python3` is first on PATH).
$Python = if ($env:PYTHON) { $env:PYTHON } else { "python3" }
Write-Host "=== Installing Python dependencies ($Python) ===" -ForegroundColor Cyan
& $Python -m pip install -r "$RepoRoot\requirements.txt"
Write-Host ""

$total = 0
$failed = 0
$skipped = 0

# -- Table report (twin of database/scripts/schema_report.sh) --
# The build summary says which tables this run created / skipped / altered: compare the schema before and after.
# A snapshot is one line per table of schema nss (columns, constraints, indexes, triggers) from schema_snapshot.sql. Information only: a
# snapshot that cannot be taken is empty and never fails the build.
$SchemaSnapshotSql = Join-Path $PSScriptRoot "schema_snapshot.sql"
function Get-SchemaSnapshot {
    $prevEap = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    $out = & psql -h $DbHost -p $DbPort -U $DbUser -d $DbName -v ON_ERROR_STOP=1 -qAtX -F '|' -f $SchemaSnapshotSql 2>$null
    $ok = ($LASTEXITCODE -eq 0)
    $ErrorActionPreference = $prevEap
    $snap = @{}
    if ($ok) {
        foreach ($line in $out) {
            $p = "$line".Split('|')
            if ($p.Count -ge 5) { $snap[$p[0]] = @([int]$p[1], [int]$p[2], [int]$p[3], [int]$p[4]) }
        }
    }
    return $snap
}

function Write-SchemaReport {
    param($Before, $After, [int]$Limit = 40)
    $created = @($After.Keys | Where-Object { -not $Before.ContainsKey($_) } | Sort-Object)
    $altered = @()
    $words = @(@('column', 'columns'), @('constraint', 'constraints'), @('index', 'indexes'), @('trigger', 'triggers'))
    foreach ($t in ($After.Keys | Sort-Object)) {
        if (-not $Before.ContainsKey($t)) { continue }
        $d = @()
        for ($i = 0; $i -lt 4; $i++) {
            $n = $After[$t][$i] - $Before[$t][$i]
            if ($n -ne 0) {
                $w = if ([math]::Abs($n) -eq 1) { $words[$i][0] } else { $words[$i][1] }
                $sign = if ($n -gt 0) { "+" } else { "" }
                $d += "$sign$n $w"
            }
        }
        if ($d.Count -gt 0) { $altered += "$t  ($($d -join ', '))" }
    }
    Write-Host "  Tables in schema nss: $($After.Count) (before this run: $($Before.Count))"
    Write-Host "  Tables created now:   $($created.Count)"
    $created | Select-Object -First $Limit | ForEach-Object { Write-Host "      + $_" }
    if ($created.Count -gt $Limit) { Write-Host "      ... and $($created.Count - $Limit) more" }
    Write-Host "  Tables already there: $($Before.Count)  (DDL skipped, data preserved)"
    Write-Host "  Tables altered:       $($altered.Count)  (columns / constraints / indexes / triggers added by the patches)"
    $altered | Select-Object -First $Limit | ForEach-Object { Write-Host "      ~ $_" }
    if ($altered.Count -gt $Limit) { Write-Host "      ... and $($altered.Count - $Limit) more" }
}

$SchemaBefore = Get-SchemaSnapshot

function Invoke-Sql {
    param([string]$Label, [string]$File)
    $script:total++
    # Windows PowerShell 5.1 turns ANY native stderr line (psql NOTICEs such as
    # "relation ... already exists, skipping" from the idempotent patches, or
    # an error message) into a terminating error under "Stop" when 2>&1 is
    # used; run psql under "Continue" and judge success by $LASTEXITCODE only.
    $prevEap = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    $output = & psql -h $DbHost -p $DbPort -U $DbUser -d $DbName -v ON_ERROR_STOP=1 -f $File 2>&1
    $psqlExit = $LASTEXITCODE
    $ErrorActionPreference = $prevEap
    if ($psqlExit -eq 0) {
        Write-Host "  [OK]   $Label" -ForegroundColor Green
    } else {
        # Check for idempotent-safe errors (table/index already exists,
        # duplicate seed rows).  These are expected on re-runs and should
        # not abort the build.
        $outputText = ($output | Out-String)
        if ($outputText -match 'already exists|duplicate key value violates unique constraint') {
            Write-Host "  [SKIP] $Label  (already exists)" -ForegroundColor Yellow
            $script:skipped++
        } else {
            Write-Host "  [FAIL] $Label" -ForegroundColor Red
            Write-Host "  Error:" -ForegroundColor Red
            $output | ForEach-Object { Write-Host "         $_" }
            $script:failed++
            Write-Host "  Aborting - fix the above error before continuing." -ForegroundColor Red
            exit 1
        }
    }
}

# -- Existence-gated table creation / seeding ----------------
# Same deterministic model as 02_build.sh and render_build.sh:
# "only genuinely new tables are ever created or seeded; a table
# that already exists is never dropped, re-created, or re-seeded,
# so its local data is never touched."
#
# $PreExisting holds the tables that were already present at the
# START of this run. A pre-existing table has its DDL AND its seed
# skipped. A table absent at start is created, then seeded once.
$PreExisting = @{}

# Deterministic catalog check (no error-string guessing).
# to_regclass returns the OID (non-NULL) iff the relation exists.
function Test-TableExists {
    param([string]$Table)
    $res = & psql -h $DbHost -p $DbPort -U $DbUser -d $DbName -v ON_ERROR_STOP=1 -tA -c "SELECT to_regclass('nss.$Table') IS NOT NULL;" 2>$null
    return ((($res | Out-String).Trim()) -eq "t")
}

# Create a table only if it does not already exist.
#   Invoke-Ddl <label> <table_name> <ddl_file>
function Invoke-Ddl {
    param([string]$Label, [string]$Table, [string]$File)
    Write-Host "  [CHECK] $Label  (nss.$Table) ..." -ForegroundColor Cyan
    if (Test-TableExists $Table) {
        $script:PreExisting[$Table] = $true
        $script:total++
        $script:skipped++
        Write-Host "  [EXISTS] $Label  (nss.$Table already present - DDL + seed skipped, local data preserved)" -ForegroundColor Yellow
        return
    }
    Write-Host "  [NEW]  $Label  (nss.$Table absent - creating)" -ForegroundColor Green
    Invoke-Sql $Label $File
}

# Seed a table ONLY if it was newly created in this run.
#   Invoke-Seed <label> <target_table> <seed_file>
function Invoke-Seed {
    param([string]$Label, [string]$Table, [string]$File)
    if ($script:PreExisting.ContainsKey($Table)) {
        $script:total++
        $script:skipped++
        Write-Host "  [SKIP] $Label  (nss.$Table pre-existed - seed skipped, local data preserved)" -ForegroundColor Yellow
        return
    }
    Invoke-Sql $Label $File
}

Write-Host ""
Write-Host "=============================================" -ForegroundColor Cyan
Write-Host "  NSS ERP - Full Database Build" -ForegroundColor Cyan
Write-Host "=============================================" -ForegroundColor Cyan
Write-Host "  Database: $DbName"
Write-Host "  User:     $DbUser"
Write-Host "  Host:     ${DbHost}:${DbPort}"
Write-Host "=============================================" -ForegroundColor Cyan
Write-Host ""

# Phase 0: Bootstrap RBAC
Write-Host "[Phase 0] Bootstrap RBAC - DDL" -ForegroundColor Cyan
Invoke-Ddl "role_master"       "role_master"       "$DdlBase\00_bootstrap\01_role_master.sql"
Invoke-Ddl "permission_master" "permission_master" "$DdlBase\00_bootstrap\02_permission_master.sql"
Invoke-Ddl "role_permission"   "role_permission"   "$DdlBase\00_bootstrap\03_role_permission.sql"
Write-Host ""

Write-Host "[Phase 0] Bootstrap RBAC - Seed" -ForegroundColor Cyan
Invoke-Seed "permission_master (seed)" "permission_master" "$SeedBase\00_bootstrap\01_permission_master.sql"
Invoke-Seed "role_master (seed)"       "role_master"       "$SeedBase\00_bootstrap\02_role_master.sql"
Invoke-Seed "role_permission (seed)"   "role_permission"   "$SeedBase\00_bootstrap\03_role_permission.sql"
# Idempotent patch: the seed above is existence-gated, so rows added to it later
# (Mahila admin 15->18, Advisory Board admin 0->8, 2026-10-30) reach existing DBs here.
Invoke-Sql "role_permission mahila/advisory-board patch" "$SeedBase\00_bootstrap\04_role_permission_mahila_advisory_board_patch.sql"
# Idempotent patch (2026-11-02, GDR-010): ASSET_VIEW / ASSET_MANAGE permissions + 12 grants (permission_master 28->30, role_permission 166->178); both seeds above are existence-gated.
Invoke-Sql "assets_property permissions patch" "$SeedBase\00_bootstrap\05_assets_property_permissions_patch.sql"
# Idempotent patch (2026-11-02, GDR-010 owner decision): soft-deletes (is_active=FALSE) the 4 grants an earlier version of the patch above created (Mahila VIEW+MANAGE, Anchalika/Zilla MANAGE) on databases that already ran it; no-op on fresh builds.
Invoke-Sql "assets_property permissions revoke patch" "$SeedBase\00_bootstrap\06_assets_property_permissions_revoke_patch.sql"
# Idempotent patch (2026-11-04, GDR-011 Proposed owner decision): soft-deletes (is_active=FALSE) the NSS_ERP_AUDITOR PERSON_VIEW_SENSITIVE grant seeded by the existence-gated 03_role_permission.sql (role_permission stays 178 rows, 177 active).
Invoke-Sql "person_view_sensitive auditor revoke patch" "$SeedBase\00_bootstrap\07_person_view_sensitive_auditor_revoke_patch.sql"
Invoke-Sql "finance permissions patch" "$SeedBase\00_bootstrap\08_finance_permissions_patch.sql"
Invoke-Sql "finance configure permission patch" "$SeedBase\00_bootstrap\09_finance_configure_permission_patch.sql"
Invoke-Sql "sakha treasurer role patch" "$SeedBase\00_bootstrap\10_sakha_treasurer_role_patch.sql"
Invoke-Sql "finance admin roles patch" "$SeedBase\00_bootstrap\11_finance_admin_roles_patch.sql"
Invoke-Sql "finance permissions revoke patch" "$SeedBase\00_bootstrap\12_finance_permissions_revoke_patch.sql"
# Idempotent patch (2026-12-12, Programmes & Events, SOL-MOD21-006 §3): EVENT_VIEW / EVENT_MANAGE / EVENT_CONFIGURE + 20 grants.
Invoke-Sql "event permissions patch" "$SeedBase\00_bootstrap\13_event_permissions_patch.sql"
Invoke-Sql "notice permissions patch" "$SeedBase\00_bootstrap\14_notice_permissions_patch.sql"
Write-Host ""

# Phase 1: Foundation DDL
# Note: festival_master/festival_calendar_date (16/17) are
#       file-numbered after system_event_log/audit_trigger
#       (14/15) but run here in Phase 1 so the Phase 14 audit
#       trigger (which enumerates pg_tables at execution time)
#       still attaches to them.
Write-Host "[Phase 1] Foundation - DDL (14 tables)" -ForegroundColor Cyan
$foundationDdl = @(
    @("master_category",              "02_master_category.sql"),
    @("system_setting",               "03_system_setting.sql"),
    @("id_sequence_master",           "04_id_sequence_master.sql"),
    @("country",                      "05_country.sql"),
    @("document_master",              "06_document_master.sql"),
    @("field_change_log",             "07_field_change_log.sql"),
    @("master_data",                  "08_master_data.sql"),
    @("state",                        "09_state.sql"),
    @("district",                     "10_district.sql"),
    @("postal_code",                  "12_postal_code.sql"),
    @("post_office",                  "13_post_office.sql"),
    @("city_village",                "11_city_village.sql"),
    @("festival_master",              "16_festival_master.sql"),
    @("festival_calendar_date",       "17_festival_calendar_date.sql")
)
foreach ($entry in $foundationDdl) {
    Invoke-Ddl $entry[0] $entry[0] "$DdlBase\01_foundation\$($entry[1])"
}
Write-Host ""

# Phase 2: Foundation Seed (includes ORGANIZATION_TYPE + unified STATUS in master_data)
Write-Host "[Phase 2] Foundation - Seed Data" -ForegroundColor Cyan
$foundationSeed = @(
    @("master_category (seed)",    "master_category",        "01_master_category.sql"),
    @("master_data (seed)",        "master_data",            "02_master_data.sql"),
    @("id_sequence_master (seed)", "id_sequence_master",     "03_id_sequence_master.sql"),
    @("country (seed)",            "country",                "04_country.sql"),
    @("state (seed)",              "state",                  "05_state.sql"),
    @("district (seed)",           "district",               "06_district.sql"),
    @("system_setting (seed)",     "system_setting",         "07_system_setting.sql"),
    @("postal_code (seed)",        "postal_code",            "08_postal_code.sql"),
    @("postal_code bulk (seed)",   "postal_code",            "08b_postal_code_bulk.sql"),
    @("post_office bulk (seed)",   "post_office",            "08c_post_office_bulk.sql"),
    @("festival_calendar (seed)",  "festival_calendar_date", "10_festival_calendar.sql"),
    @("city_village (seed)",       "city_village",           "11_city_village.sql"),
    @("city_village urban recovery (seed)", "city_village",  "11b_city_village_urban_recovery.sql")
)
foreach ($entry in $foundationSeed) {
    Invoke-Seed $entry[0] $entry[1] "$SeedBase\01_foundation\$($entry[2])"
}
Write-Host ""

# Phase 3: Organization DDL (1 table — type/status now in Foundation master_data)
Write-Host "[Phase 3] Organization - DDL (1 table + address-restriction trigger + Kumari/Sevak one-per-Sakha trigger + organization singleton trigger)" -ForegroundColor Cyan
Invoke-Ddl "organization"               "organization" "$DdlBase\02_organization\03_organization.sql"
Invoke-Sql "organization_address_restriction_trigger" "$DdlBase\02_organization\04_organization_address_restriction_trigger.sql"
Invoke-Sql "organization_kumari_sevak_uniqueness_trigger" "$DdlBase\02_organization\05_organization_kumari_sevak_uniqueness_trigger.sql"
Invoke-Sql "organization_singleton_trigger" "$DdlBase\02_organization\08_organization_singleton_trigger.sql"
# Idempotent patch (owner 2026-10-31): the single SQL definition of Sakha-like org types (SAKHA_SANGHA + SAKHA_ASANA); the MBR-038A membership triggers and the Advisory Board one-seat-per-Sakha trigger call it, so it must exist before them.
Invoke-Sql "sakha_like_org_type_function" "$DdlBase\02_organization\10_sakha_like_org_type_function.sql"
Write-Host ""

# Phase 4: Organization Seed
Write-Host "[Phase 4] Organization - Seed Data" -ForegroundColor Cyan
Invoke-Seed "organization (seed)"               "organization"       "$SeedBase\02_organization\03_organization.sql"
Invoke-Seed "sakha postal codes (seed)"         "postal_code"        "$SeedBase\01_foundation\09_sakha_postal_codes.sql"
Invoke-Seed "sakha branches (seed)"             "organization"       "$SeedBase\02_organization\05_sakha_branches.sql"
Invoke-Seed "id_sequence_master (org sync)"     "id_sequence_master" "$SeedBase\02_organization\06_id_sequence_org_sync.sql"
# Idempotent patch: the ORGANIZATION_TYPE value ADVISORY_BOARD + the singleton 'Advisory Board'
# organization (owner decision 2026-10-30). Existence-gated seeds above never reach existing DBs.
Invoke-Sql "advisory_board organization patch"  "$SeedBase\02_organization\07_advisory_board_organization_patch.sql"
Write-Host ""

# Phase 5: Person DDL
# Note: the superseded 01_person_master_tables.sql DDL/seed
#       were removed 2026-10-01 - dead code, zero references.
#       gender/marital_status/address_type data lives in
#       Foundation master_data seed.
Write-Host "[Phase 5] Person - DDL (2 tables)" -ForegroundColor Cyan
Invoke-Ddl "person"         "person"         "$DdlBase\03_person\02_person.sql"
Invoke-Ddl "person_address" "person_address" "$DdlBase\03_person\03_person_address.sql"
Write-Host ""

# Phase 6: Family DDL (6 tables)
# Note: family_link stores only direct PARENT_OF/
#       SPOUSE_OF edges; all other relationship labels
#       are computed dynamically via BFS traversal.
Write-Host "[Phase 6] Family - DDL (6 tables + move-transition guard)" -ForegroundColor Cyan
Invoke-Ddl "family_group"              "family_group"              "$DdlBase\04_family\01_family_group.sql"
Invoke-Ddl "family_relationship"       "family_relationship"       "$DdlBase\04_family\02_family_relationship.sql"
Invoke-Ddl "family_head_history"       "family_head_history"       "$DdlBase\04_family\03_family_head_history.sql"
Invoke-Ddl "family_transition_history" "family_transition_history" "$DdlBase\04_family\04_family_transition_history.sql"
Invoke-Ddl "family_link"               "family_link"               "$DdlBase\04_family\05_family_link.sql"
Invoke-Ddl "family_admin"              "family_admin"              "$DdlBase\04_family\06_family_admin.sql"
Invoke-Sql "family_move_transition_guard" "$DdlBase\04_family\07_family_move_transition_guard.sql"
# Audit columns the API already writes (updated_at) but the original CREATE
# TABLE lacked; 03_family_head_history.sql is existence-gated, so this
# idempotent patch carries them to existing databases.
Write-Host ""

# Phase 7: Membership DDL (16 tables)
# Note: sangha_sevi must be created first - all
#       other membership tables depend on it.
Write-Host "[Phase 7] Membership - DDL (16 tables + Sakha-only trigger)" -ForegroundColor Cyan
Invoke-Ddl "sangha_sevi"                    "sangha_sevi"                    "$DdlBase\05_membership\01_sangha_sevi.sql"
Invoke-Ddl "membership_status_history"      "membership_status_history"      "$DdlBase\05_membership\02_membership_status_history.sql"
Invoke-Ddl "membership_renewal_request"     "membership_renewal_request"     "$DdlBase\05_membership\03_membership_renewal_request.sql"
Invoke-Ddl "membership_renewal_history"     "membership_renewal_history"     "$DdlBase\05_membership\04_membership_renewal_history.sql"
Invoke-Ddl "membership_transfer_history"    "membership_transfer_history"    "$DdlBase\05_membership\05_membership_transfer_history.sql"
Invoke-Ddl "membership_sakha_affiliation"   "membership_sakha_affiliation"   "$DdlBase\05_membership\06_membership_sakha_affiliation.sql"
Invoke-Ddl "membership_journey_event"       "membership_journey_event"       "$DdlBase\05_membership\07_membership_journey_event.sql"
Invoke-Ddl "probationary_member_review"     "probationary_member_review"     "$DdlBase\05_membership\08_probationary_member_review.sql"
Invoke-Ddl "parichaya_patra"                "parichaya_patra"                "$DdlBase\05_membership\09_parichaya_patra.sql"
Invoke-Ddl "parichaya_patra_history"        "parichaya_patra_history"        "$DdlBase\05_membership\10_parichaya_patra_history.sql"
Invoke-Ddl "anumati_patra"                  "anumati_patra"                  "$DdlBase\05_membership\11_anumati_patra.sql"
Invoke-Ddl "anumati_patra_history"          "anumati_patra_history"          "$DdlBase\05_membership\12_anumati_patra_history.sql"
Invoke-Ddl "darshak_attendance_registration" "darshak_attendance_registration" "$DdlBase\05_membership\13_darshak_attendance_registration.sql"
Invoke-Sql "sakha_only_membership_trigger"  "$DdlBase\05_membership\14_sakha_only_membership_trigger.sql"
Invoke-Ddl "credential_sequence_counter"    "credential_sequence_counter"    "$DdlBase\05_membership\15_credential_sequence_counter.sql"
Invoke-Ddl "sakha_local_number_counter"     "sakha_local_number_counter"     "$DdlBase\05_membership\17_sakha_local_number_counter.sql"
Invoke-Ddl "membership_change_request"      "membership_change_request"      "$DdlBase\05_membership\18_membership_change_request.sql"
# Local Sakha ID allocator + home-affiliation guard (2026-11-01): functions /
# DEFERRED constraint triggers only (CREATE OR REPLACE / DROP..CREATE TRIGGER, idempotent;
# no existing-row scan, so a DB already holding members without a Local Sakha ID builds).
Invoke-Sql "sakha_local_number_allocator"  "$DdlBase\05_membership\19_sakha_local_number_allocator.sql"
Invoke-Sql "home_affiliation_guard"          "$DdlBase\05_membership\20_home_affiliation_guard.sql"
Write-Host ""

# Phase 7b: Deferred Foundation Audit FKs
# Wires the real FK constraints on district/postal_code/
# post_office/city_village's submitted_by/reviewed_by
# columns to sangha_sevi, now that sangha_sevi exists.
Write-Host "[Phase 7b] Deferred Foundation Audit FKs" -ForegroundColor Cyan
Invoke-Sql "foundation_audit_fk" "$DdlBase\05_membership\16_foundation_audit_fk.sql"
Write-Host ""

# Phase 8: Tier 4 Verification Seed Data
# Order: Organization -> Person -> Family -> Membership
# Phase 8: (Tier 4 test seeds removed — no demo data)
Write-Host ""

# Phase 9: Grant nss_db_backend read-only access
Write-Host "[Phase 9] Grant nss_db_backend read-only access" -ForegroundColor Cyan
Invoke-Sql "grant_backend" "$ScriptDir\04_grant_backend.sql"
Write-Host ""

# -------------------------------------------------
# Phase 10: Authentication DDL (5 tables, Depths 3-4)
# user_account FK -> person (Depth 3)
# password_history FK -> user_account (Depth 4)
# registration_claim FK -> user_account, person, organization, master_data (Depth 5)
# password_reset_token FK -> user_account (Depth 4)
# user_session FK -> user_account (Depth 4)
# -------------------------------------------------
Write-Host "[Phase 10] Authentication - DDL (7 tables)" -ForegroundColor Cyan
Invoke-Ddl "user_account"           "user_account"         "$DdlBase\06_authentication\01_user_account.sql"
Invoke-Ddl "password_history"       "password_history"     "$DdlBase\06_authentication\02_password_history.sql"
Invoke-Ddl "registration_claim"     "registration_claim"   "$DdlBase\06_authentication\03_registration_claim.sql"
# Idempotent patch (GDR-009, owner 2026-11-01): the legacy-vs-new Local Sakha Number flags (is_legacy_member / darshak_is_legacy_member + agreement CHECKs) for a registration_claim table that already exists (03_ is existence-gated); existing claims default to legacy iff they already carry a number.
Invoke-Ddl "password_reset_token"   "password_reset_token" "$DdlBase\06_authentication\04_password_reset_token.sql"
Invoke-Ddl "user_session"           "user_session"         "$DdlBase\06_authentication\05_user_session.sql"
Invoke-Ddl "user_google_link"       "user_google_link"     "$DdlBase\06_authentication\06_user_google_link.sql"
Invoke-Ddl "registration_google_identity" "registration_google_identity" "$DdlBase\06_authentication\07_registration_google_identity.sql"
Invoke-Ddl "policy_acceptance"      "policy_acceptance"    "$DdlBase\06_authentication\08_policy_acceptance.sql"
Invoke-Ddl "account_closure_request" "account_closure_request" "$DdlBase\06_authentication\09_account_closure_request.sql"
Invoke-Ddl "registration_guardian_consent" "registration_guardian_consent" "$DdlBase\06_authentication\10_registration_guardian_consent.sql"
Write-Host ""

# -------------------------------------------------
# Phase 11: Administration DDL (2 tables, Depths 4-5)
# user_role FK -> user_account + role_master (Depth 4)
# admin_scope FK -> user_role + organization (Depth 5)
# -------------------------------------------------
Write-Host "[Phase 11] Administration - DDL (2 tables)" -ForegroundColor Cyan
Invoke-Ddl "user_role"    "user_role"   "$DdlBase\07_administration\01_user_role.sql"
Invoke-Ddl "admin_scope"  "admin_scope" "$DdlBase\07_administration\02_admin_scope.sql"
Write-Host ""

# -------------------------------------------------
# Phase 11b: Governance DDL (10 tables, Tier 6, Depths 0-6)
# Unified Body Governance Model (GOV-BR-004). Depends only on
# body_type_master/position_master (Depth 0), organization,
# person, sangha_sevi - all created in earlier phases - so it
# slots in after Administration and before the writer grant,
# letting Phase 12 GRANT ON ALL TABLES and Phase 14 attach the
# audit trigger to these tables too.
# -------------------------------------------------
Write-Host "[Phase 11b] Governance - DDL (10 tables + ballot immutability + seat-count limits)" -ForegroundColor Cyan
Invoke-Ddl "body_type_master"           "body_type_master"           "$DdlBase\08_governance\01_body_type_master.sql"
Invoke-Ddl "position_master"            "position_master"            "$DdlBase\08_governance\02_position_master.sql"
Invoke-Ddl "body_master"                "body_master"                "$DdlBase\08_governance\03_body_master.sql"
Invoke-Ddl "body_member_assignment"     "body_member_assignment"     "$DdlBase\08_governance\04_body_member_assignment.sql"
Invoke-Ddl "acting_position_assignment" "acting_position_assignment" "$DdlBase\08_governance\05_acting_position_assignment.sql"
Invoke-Ddl "election"                   "election"                   "$DdlBase\08_governance\06_election.sql"
Invoke-Ddl "election_nomination"        "election_nomination"        "$DdlBase\08_governance\07_election_nomination.sql"
Invoke-Ddl "election_vote"              "election_vote"              "$DdlBase\08_governance\08_election_vote.sql"
Invoke-Ddl "election_result"            "election_result"            "$DdlBase\08_governance\09_election_result.sql"
Invoke-Ddl "election_vote_participation" "election_vote_participation" "$DdlBase\08_governance\10_election_vote_participation.sql"
# Ballot immutability: function + BEFORE UPDATE triggers on
# election_vote and election_vote_participation. Not a table —
# Invoke-Sql (CREATE OR REPLACE / DROP..CREATE TRIGGER are idempotent).
Invoke-Sql "governance_immutability"    "$DdlBase\08_governance\11_governance_immutability.sql"
# Seat-count backstop: two functions + BEFORE INSERT OR UPDATE triggers
# on body_member_assignment (flat per-body cap + Advisory Board
# one-seat-per-Sakha). Not a table — Invoke-Sql, same as
# governance_immutability above. NOTE: the companion
# body_type_master.max_members column (01_body_type_master.sql) and
# its seed UPDATE (seed/08_governance/01_body_type_master.sql) are
# existence-gated by Invoke-Ddl/Invoke-Seed above and will NOT reach
# an already-bootstrapped nss.body_type_master without a full hard
# rebuild.
Invoke-Sql "governance_seat_limits"     "$DdlBase\08_governance\12_governance_seat_limits.sql"
# Re-file index: 07_election_nomination.sql is existence-gated, so its
# changed uq_election_nomination_active_candidate (live nominations only)
# never reaches an existing database. This idempotent patch does.
Invoke-Sql "governance_nomination_refile_index" "$DdlBase\08_governance\13_governance_nomination_refile_index.sql"
Write-Host ""

# -------------------------------------------------
# Phase 11c: Governance — Seed Data
# Starter catalogues for the two Depth-0 masters (body_type_master,
# position_master), plus the 3 NSS-wide singleton body_master rows,
# existence-gated.
# -------------------------------------------------
Write-Host "[Phase 11c] Governance - Seed Data" -ForegroundColor Cyan
Invoke-Seed "body_type_master (seed)" "body_type_master" "$SeedBase\08_governance\01_body_type_master.sql"
Invoke-Seed "position_master (seed)"  "position_master"  "$SeedBase\08_governance\02_position_master.sql"
Invoke-Seed "body_master (seed)"      "body_master"       "$SeedBase\08_governance\03_body_master.sql"
# Idempotent patch: a Sakha Asana has its own Governing Body shell like a Sakha Sangha (owner 2026-10-30); the seed above covers SAKHA_SANGHA only and is existence-gated.
Invoke-Sql "sakha_asana governing body patch" "$SeedBase\08_governance\04_sakha_asana_governing_body_patch.sql"
Write-Host ""

# -------------------------------------------------
# Phase 11d: Correspondence DDL (5 tables, Tier 6, Depths 1-5)
# correspondence FK -> person, organization, master_data (Depth 4)
# correspondence_document FK -> correspondence, document_master (Depth 5)
# correspondence_finance_reference FK -> correspondence only in Pass 1;
# financial_transaction FK deferred to Pass 2 (Finance/Tier 12 not yet
# built) per SOL-ADMIN-009 Sec 6.8/7.2.
# correspondence_sequence_counter FK -> organization only (Depth 1);
# backs api/helpers.py::next_correspondence_reference_number() (CORR-EXT-001).
# correspondence_approval_step FK -> correspondence, person,
# position_master, organization (Depth 5) - additive Sakha-President ->
# Kendra-office-bearer approval-chain overlay for the member dashboard's
# "Send Application" feature (owner request, 2026-10-21); placed last so
# it can FK to position_master from Phase 11b/11c.
# Administration-owned capability; moved from Tier 5 to Tier 6
# (owner-confirmed 2026-10-16). Placed after Governance so Phase 12's
# writer grant and Phase 14's audit trigger both cover these tables too.
# -------------------------------------------------
Write-Host "[Phase 11d] Correspondence - DDL (5 tables)" -ForegroundColor Cyan
Invoke-Ddl "correspondence"                   "correspondence"                   "$DdlBase\09_correspondence\01_correspondence.sql"
Invoke-Ddl "correspondence_document"          "correspondence_document"          "$DdlBase\09_correspondence\02_correspondence_document.sql"
Invoke-Ddl "correspondence_finance_reference" "correspondence_finance_reference" "$DdlBase\09_correspondence\03_correspondence_finance_reference.sql"
Invoke-Ddl "correspondence_sequence_counter"  "correspondence_sequence_counter"  "$DdlBase\09_correspondence\04_correspondence_sequence_counter.sql"
Invoke-Ddl "correspondence_approval_step"     "correspondence_approval_step"     "$DdlBase\09_correspondence\05_correspondence_approval_step.sql"
Write-Host ""

# -------------------------------------------------
# Phase 11e: Attendance DDL (4 tables, Tier 6, owner-confirmed 2026-10-27)
# weekly_sangha_puja FK -> organization (Depth 1)
# weekly_sangha_puja_attendance FK -> weekly_sangha_puja, sangha_sevi,
# master_data (ATTENDANCE_STATUS), organization (Depth 2)
# attendance_exception FK -> sangha_sevi, master_data
# (ATTENDANCE_EXCEPTION_TYPE) (Depth 2)
# attendance_review FK -> sangha_sevi, organization, master_data
# (ATTENDANCE_REVIEW_STATUS) (Depth 3)
# Placed after Governance/Correspondence so Phase 12's writer grant and
# Phase 14's audit trigger both cover these tables too.
# -------------------------------------------------
Write-Host "[Phase 11e] Attendance - DDL (4 tables)" -ForegroundColor Cyan
Invoke-Ddl "weekly_sangha_puja"            "weekly_sangha_puja"            "$DdlBase\10_attendance\01_weekly_sangha_puja.sql"
Invoke-Ddl "weekly_sangha_puja_attendance" "weekly_sangha_puja_attendance" "$DdlBase\10_attendance\02_weekly_sangha_puja_attendance.sql"
Invoke-Ddl "attendance_exception"          "attendance_exception"          "$DdlBase\10_attendance\03_attendance_exception.sql"
Invoke-Ddl "attendance_review"             "attendance_review"             "$DdlBase\10_attendance\04_attendance_review.sql"
# Live-register index (owner 2026-10-31): 02_weekly_sangha_puja_attendance.sql is existence-gated, so this idempotent patch carries the (puja, last-change) index to existing databases.
Invoke-Sql "attendance_live_version_index" "$DdlBase\10_attendance\05_attendance_live_version_index_patch.sql"
Write-Host ""

# -------------------------------------------------
# Phase 11f: Organization re-parent approval DDL (2 tables, owner rule
# 2026-10-30): re-parenting a Sakha needs the Sakha President -> leaving Anchalika/Zilla
# President -> destination Anchalika/Zilla President -> Kendra President chain unless a Kendra
# Governing Body member does it directly.
# organization_reparent_request FK -> organization, user_account, person,
# sangha_sevi (Depth 2)
# organization_reparent_step FK -> organization_reparent_request,
# body_master, position_master, organization, person (Depth 3)
# File numbers 06/07 live in ddl/02_organization/, but the tables run here
# (not in Phase 3) because they need user_account/person/sangha_sevi and
# Governance's body_master/position_master. Placed before Phase 12/14 so
# the writer grant and audit trigger cover them, same as Phase 11b/11d/11e.
# -------------------------------------------------
Write-Host "[Phase 11f] Organization re-parent approval + Patha Chakra membership - DDL (6 tables)" -ForegroundColor Cyan
Invoke-Ddl "organization_reparent_request" "organization_reparent_request" "$DdlBase\02_organization\06_organization_reparent_request.sql"
Invoke-Ddl "organization_reparent_step"    "organization_reparent_step"    "$DdlBase\02_organization\07_organization_reparent_step.sql"
# Idempotent patch (owner 2026-10-31): widens the existing organization_reparent_step CHECKs for the new SOURCE_PARENT_PRESIDENT step (step_role + step_order 1..4); the table DDL above is existence-gated.
# membership_status_change_request (Membership module) FKs user_account (Phase 10), so it is built here, after authentication, not in the Phase 7 membership block.
Invoke-Ddl "membership_status_change_request" "membership_status_change_request" "$DdlBase\05_membership\21_membership_status_change_request.sql"
# Patha Chakra application / Parichalak approval / membership (owner 20-12-2026, ORG-BR-110..120): 4 tables + guards.
# They need organization, the foundation geography, sangha_sevi, parichaya_patra (guard), user_account and person.
Invoke-Ddl "patha_chakra_application"        "patha_chakra_application"        "$DdlBase\02_organization\11_patha_chakra_application.sql"
Invoke-Ddl "patha_chakra_application_member" "patha_chakra_application_member" "$DdlBase\02_organization\12_patha_chakra_application_member.sql"
Invoke-Ddl "patha_chakra_member"             "patha_chakra_member"             "$DdlBase\02_organization\13_patha_chakra_member.sql"
Invoke-Ddl "patha_chakra_history"            "patha_chakra_history"            "$DdlBase\02_organization\14_patha_chakra_history.sql"
Invoke-Sql "patha_chakra_guards" "$DdlBase\02_organization\15_patha_chakra_guards.sql"
Write-Host ""

# -------------------------------------------------
# Phase 11g: Assets & Property DDL (7 tables, Module #22, Tier 6)
# property FK -> master_data (PROPERTY_TYPE); asset FK -> master_data (ASSET_TYPE)  (Depth 1)
# custodianship FK -> property, asset, organization, master_data
#   (CUSTODIANSHIP_END_REASON)  (Depth 2)
# property_statutory_record FK -> property, master_data (STATUTORY_OBLIGATION_TYPE)
# maintenance_record FK -> property, asset, master_data (MAINTENANCE_TYPE)
# property_document / asset_document FK -> property|asset, document_master
#   (Foundation, Phase 1), master_data (ASSET_PROPERTY_DOCUMENT_RELATIONSHIP)
# 08_assets_property_guards.sql is NOT a table (idempotent trigger functions:
# lifecycle-transition / identifier-immutability / custodianship-history
# backstops) so it is Invoke-Sql, not Invoke-Ddl. 01_assets_property_reference_data_
# patch.sql carries the id_sequence_master (PROPERTY, ASSET), master_category
# and master_data rows to existing databases (the Foundation seeds are
# existence-gated). Placed after Organization/Foundation/Governance and
# before Phase 12/14 so the writer grant and audit trigger cover these
# tables, same reasoning as Phase 11b/11d/11e. GDR-010.
# -------------------------------------------------
Write-Host "[Phase 11g] Assets & Property - DDL (7 tables)" -ForegroundColor Cyan
Invoke-Ddl "property"                  "property"                  "$DdlBase\11_assets_property\01_property.sql"
Invoke-Ddl "asset"                     "asset"                     "$DdlBase\11_assets_property\02_asset.sql"
Invoke-Ddl "custodianship"             "custodianship"             "$DdlBase\11_assets_property\03_custodianship.sql"
Invoke-Ddl "property_statutory_record" "property_statutory_record" "$DdlBase\11_assets_property\04_property_statutory_record.sql"
Invoke-Ddl "maintenance_record"        "maintenance_record"        "$DdlBase\11_assets_property\05_maintenance_record.sql"
Invoke-Ddl "property_document"         "property_document"         "$DdlBase\11_assets_property\06_property_document.sql"
Invoke-Ddl "asset_document"            "asset_document"            "$DdlBase\11_assets_property\07_asset_document.sql"
Invoke-Sql "assets_property_guards" "$DdlBase\11_assets_property\08_assets_property_guards.sql"
# Idempotent patch (2026-11-02, GDR-010 §2C owner rule): the single SQL definition of custodian-eligible (physical) org types + BEFORE INSERT/UPDATE trigger on nss.custodianship; CREATE TRIGGER does not scan existing rows.
Invoke-Sql "asset_custodian_org_type_function" "$DdlBase\11_assets_property\09_asset_custodian_org_type_function.sql"
# Idempotent patch (2026-11-02, GDR-010 item 4): nullable belongs_to_organization_pk (FK + index) on property and asset for databases built before the column existed; no-op on fresh builds (01/02 DDL already carry it).
# Idempotent patch (2026-11-03, GDR-010 §2E): nullable acquisition_method_master_data_pk (FK + index) on property and asset for databases built before the column existed; no-op on fresh builds (01/02 DDL already carry it).
# Idempotent patch (2026-11-02, GDR-010): PROPERTY/ASSET id sequences + the 7 Assets & Property master categories/values (incl. ACQUISITION_METHOD and the DISPOSED/RETIRED end reasons); the Foundation seeds are existence-gated.
Invoke-Sql "assets_property reference data patch" "$SeedBase\11_assets_property\01_assets_property_reference_data_patch.sql"
# Idempotent patch (2026-11-03, GDR-010 §2F): ENDs the still-ACTIVE custodianship of already DISPOSED properties / RETIRED assets (end reason DISPOSED / RETIRED, seeded by the reference data patch above, so it MUST run after it); no-op on fresh builds.
Invoke-Sql "assets_property_terminal_custody_patch" "$DdlBase\11_assets_property\12_assets_property_terminal_custody_patch.sql"
Write-Host ""

# -------------------------------------------------
# Phase 11h: Live refresh (1 table + 1 sequence, cross-cutting, owner decision 2026-11-03)
# nss.live_change_marker + nss.live_change_seq (existence-gated), then the
# idempotent statement-level triggers on the watched tables (run EVERY build:
# the table list in 02_live_change_triggers.sql may grow; must run after every
# table it names exists, i.e. after Phase 11i: the trigger call itself is made at the
# END of Phase 11i, once the Finance tables exist). Placed before Phase 12/14 so the
# writer grant covers the marker table; Phase 14's audit trigger EXCLUDES it.
# -------------------------------------------------
Write-Host "[Phase 11h] Live refresh - DDL (1 table; its triggers are applied at the end of Phase 11i)" -ForegroundColor Cyan
Invoke-Ddl "live_change_marker" "live_change_marker" "$DdlBase\12_live_refresh\01_live_change_marker.sql"
Write-Host ""

# -------------------------------------------------
# Phase 11h2: Programmes & Events DDL (Tier 8, Module #21, SOL-MOD21-006 FROZEN 12-12-2026)
# Same order and placement as 02_build.sh Phase 11h2: BEFORE Finance (financial_scope.event_pk
# points at nss.event); event_attendance is Attendance-owned but built here; event_registration
# points at nss.financial_transaction and is built at the END of Phase 11i.
# -------------------------------------------------
Write-Host "[Phase 11h2] Programmes & Events - DDL (9 tables + event_attendance; event_registration after Finance)" -ForegroundColor Cyan
Invoke-Ddl "programme_type" "programme_type" "$DdlBase\16_programmes_events\01_programme_type.sql"
Invoke-Ddl "event_location" "event_location" "$DdlBase\16_programmes_events\02_event_location.sql"
Invoke-Ddl "event" "event" "$DdlBase\16_programmes_events\03_event.sql"
Invoke-Ddl "event_participant_type" "event_participant_type" "$DdlBase\16_programmes_events\04_event_participant_type.sql"
Invoke-Ddl "event_day" "event_day" "$DdlBase\16_programmes_events\05_event_day.sql"
Invoke-Ddl "event_session" "event_session" "$DdlBase\16_programmes_events\06_event_session.sql"
Invoke-Ddl "event_history" "event_history" "$DdlBase\16_programmes_events\07_event_history.sql"
Invoke-Ddl "event_attendance_marker" "event_attendance_marker" "$DdlBase\16_programmes_events\08_event_attendance_marker.sql"
Invoke-Ddl "event_notice_seen" "event_notice_seen" "$DdlBase\16_programmes_events\09_event_notice_seen.sql"
Invoke-Ddl "event_attendance_response" "event_attendance_response" "$DdlBase\16_programmes_events\10_event_attendance_response.sql"
Invoke-Ddl "event_attendance" "event_attendance" "$DdlBase\10_attendance\06_event_attendance.sql"
Invoke-Sql "programmes_events_guards" "$DdlBase\16_programmes_events\13_programmes_events_guards.sql"
# After the P&E guards: it reuses their nss.fn_event_day_matches_event().
Invoke-Sql "event_attendance_guard" "$DdlBase\10_attendance\07_event_attendance_guard.sql"
Invoke-Sql "programmes_events reference data patch" "$SeedBase\16_programmes_events\01_programmes_events_reference_data_patch.sql"
Write-Host ""

# -------------------------------------------------
# Phase 11h3: Governance meetings (6 tables, SOL-GOV-006 FROZEN 14-12-2026)
# Same order and placement as 02_build.sh Phase 11h3: AFTER Programmes & Events (venue, UPBS event)
# and BEFORE Finance (the budget and the audit name their meeting + decision).
# -------------------------------------------------
Write-Host "[Phase 11h3] Governance meetings - DDL (6 tables)" -ForegroundColor Cyan
Invoke-Ddl "governance_meeting" "governance_meeting" "$DdlBase\08_governance\14_governance_meeting.sql"
Invoke-Ddl "governance_meeting_body" "governance_meeting_body" "$DdlBase\08_governance\15_governance_meeting_body.sql"
Invoke-Ddl "governance_meeting_attendance" "governance_meeting_attendance" "$DdlBase\08_governance\16_governance_meeting_attendance.sql"
Invoke-Ddl "governance_meeting_decision" "governance_meeting_decision" "$DdlBase\08_governance\17_governance_meeting_decision.sql"
Invoke-Ddl "governance_meeting_history" "governance_meeting_history" "$DdlBase\08_governance\18_governance_meeting_history.sql"
Invoke-Ddl "governance_meeting_notice_seen" "governance_meeting_notice_seen" "$DdlBase\08_governance\19_governance_meeting_notice_seen.sql"
Invoke-Sql "governance_meeting_guards" "$DdlBase\08_governance\20_governance_meeting_guards.sql"
Invoke-Sql "governance meeting reference data patch" "$SeedBase\08_governance\05_governance_meeting_reference_data_patch.sql"
Write-Host ""

# -------------------------------------------------
# Phase 11i: Finance DDL (25 tables, Tier 12) - DRAFT, owner approval pending
# Same order and placement as 02_build.sh Phase 11i.
# -------------------------------------------------
Write-Host "[Phase 11i] Finance - DDL (25 tables)" -ForegroundColor Cyan
Invoke-Ddl "financial_year" "financial_year" "$DdlBase\14_finance\01_financial_year.sql"
Invoke-Ddl "financial_scope" "financial_scope" "$DdlBase\14_finance\02_financial_scope.sql"
Invoke-Ddl "fund_master" "fund_master" "$DdlBase\14_finance\03_fund_master.sql"
Invoke-Ddl "financial_account" "financial_account" "$DdlBase\14_finance\04_financial_account.sql"
Invoke-Ddl "finance_head" "finance_head" "$DdlBase\14_finance\05_finance_head.sql"
Invoke-Ddl "financial_transaction" "financial_transaction" "$DdlBase\14_finance\06_financial_transaction.sql"
Invoke-Ddl "financial_receipt" "financial_receipt" "$DdlBase\14_finance\07_financial_receipt.sql"
Invoke-Ddl "financial_payment" "financial_payment" "$DdlBase\14_finance\08_financial_payment.sql"
Invoke-Ddl "financial_transfer" "financial_transfer" "$DdlBase\14_finance\09_financial_transfer.sql"
Invoke-Ddl "upi_payment_request" "upi_payment_request" "$DdlBase\14_finance\10_upi_payment_request.sql"
Invoke-Ddl "finance_gateway_event" "finance_gateway_event" "$DdlBase\14_finance\11_finance_gateway_event.sql"
Invoke-Ddl "finance_disbursement_authority" "finance_disbursement_authority" "$DdlBase\14_finance\13_finance_disbursement_authority.sql"
Invoke-Ddl "finance_transaction_bill" "finance_transaction_bill" "$DdlBase\14_finance\16_finance_transaction_bill.sql"
Invoke-Ddl "finance_approval_step" "finance_approval_step" "$DdlBase\14_finance\17_finance_approval_step.sql"
Invoke-Ddl "finance_approval_policy" "finance_approval_policy" "$DdlBase\14_finance\18_finance_approval_policy.sql"
Invoke-Ddl "upi_payment_request_line" "upi_payment_request_line" "$DdlBase\14_finance\19_upi_payment_request_line.sql"
Invoke-Ddl "finance_budget" "finance_budget" "$DdlBase\14_finance\21_finance_budget.sql"
Invoke-Ddl "finance_budget_line" "finance_budget_line" "$DdlBase\14_finance\22_finance_budget_line.sql"
Invoke-Ddl "finance_sinking_reimbursement" "finance_sinking_reimbursement" "$DdlBase\14_finance\24_finance_sinking_reimbursement.sql"
Invoke-Ddl "finance_sinking_reimbursement_entry" "finance_sinking_reimbursement_entry" "$DdlBase\14_finance\25_finance_sinking_reimbursement_entry.sql"
Invoke-Ddl "finance_year_closing" "finance_year_closing" "$DdlBase\14_finance\26_finance_year_closing.sql"
Invoke-Ddl "finance_year_audit" "finance_year_audit" "$DdlBase\14_finance\27_finance_year_audit.sql"
Invoke-Ddl "finance_transfer_approval_step" "finance_transfer_approval_step" "$DdlBase\14_finance\28_finance_transfer_approval_step.sql"
Invoke-Ddl "finance_approval_rule" "finance_approval_rule" "$DdlBase\14_finance\29_finance_approval_rule.sql"
Invoke-Ddl "finance_approval_rule_change" "finance_approval_rule_change" "$DdlBase\14_finance\30_finance_approval_rule_change.sql"
Invoke-Sql "finance reference data patch" "$SeedBase\12_finance\01_finance_reference_data_patch.sql"
# Kendra template finance heads (the 12 former fixed categories), THEN the structure patch that maps existing transactions onto them.
Invoke-Sql "finance head templates patch" "$SeedBase\12_finance\02_finance_head_templates_patch.sql"
# Fixed amount / due period / part payment / applies-to-all-Sakhas columns on finance_head (owner decision 2026-11-15).
# Head flags AFTER the columns: pre-defined income heads skip approval; the member-reimbursement template.
Invoke-Sql "finance head approval flags patch" "$SeedBase\12_finance\04_finance_head_approval_patch.sql"
# Bye-Law-permitted disbursement purposes (DISBURSEMENT_PURPOSE master_data) for the Kendra / Mahila disbursement authority.
Invoke-Sql "finance disbursement purpose patch" "$SeedBase\12_finance\03_finance_disbursement_purpose_patch.sql"
Invoke-Sql "finance fund type code patch" "$SeedBase\12_finance\05_fund_type_code_patch.sql"
Invoke-Sql "finance scope type code patch" "$SeedBase\12_finance\06_scope_type_code_patch.sql"
Invoke-Sql "finance sinking reimbursement patch" "$SeedBase\12_finance\07_sinking_reimbursement_patch.sql"
Invoke-Sql "finance approval rule seed" "$SeedBase\12_finance\08_finance_approval_rule_seed.sql"
# Phase 11h2 (continued): the 12th Programmes & Events table, AFTER the Finance tables - a paid
# registration records the booked nss.financial_transaction that confirmed it.
Invoke-Ddl "event_registration" "event_registration" "$DdlBase\16_programmes_events\12_event_registration.sql"
# Live-refresh triggers (Phase 11h): applied HERE, after the last watched table (the Finance tables) exists. The file skips
# tables that do not exist yet, so running it any earlier would leave the Finance tables without a trigger on a fresh build.
Invoke-Sql "live_change_triggers" "$DdlBase\12_live_refresh\02_live_change_triggers.sql"
Write-Host ""

# -------------------------------------------------
# Phase 11j: User Guide (3 tables, in-app help - owner request 2026-12-04)
# guide_topic / guide_step / guide_faq depend only on permission_master (Phase 0).
# The English content is an idempotent Invoke-Sql patch (ON CONFLICT DO NOTHING):
# it runs every build, so new rows reach existing DBs and admin edits survive.
# -------------------------------------------------
Write-Host "[Phase 11j] User Guide - DDL (3 tables) + English content" -ForegroundColor Cyan
Invoke-Ddl "guide_topic" "guide_topic" "$DdlBase\15_guide\01_guide_topic.sql"
Invoke-Ddl "guide_step" "guide_step" "$DdlBase\15_guide\02_guide_step.sql"
Invoke-Ddl "guide_faq" "guide_faq" "$DdlBase\15_guide\03_guide_faq.sql"
Invoke-Sql "guide content (en)" "$SeedBase\15_guide\01_guide_content_en.sql"
Invoke-Sql "guide content (en) organizations" "$SeedBase\15_guide\02_guide_content_en_organizations.sql"
Invoke-Sql "guide content (en) member profile" "$SeedBase\15_guide\03_guide_content_en_member_profile.sql"
Invoke-Sql "guide content (en) member lookup" "$SeedBase\15_guide\04_guide_content_en_member_lookup.sql"
Invoke-Sql "guide content (en) member family and applications" "$SeedBase\15_guide\05_guide_content_en_member_family_apps.sql"
Invoke-Sql "guide content (en) admin accounts" "$SeedBase\15_guide\06_guide_content_en_admin_accounts.sql"
Invoke-Sql "guide content (en) admin people a" "$SeedBase\15_guide\07_guide_content_en_admin_people_a.sql"
Invoke-Sql "guide content (en) admin people b" "$SeedBase\15_guide\08_guide_content_en_admin_people_b.sql"
Invoke-Sql "guide content (en) admin settings" "$SeedBase\15_guide\09_guide_content_en_admin_settings.sql"
Invoke-Sql "guide content (en) governance" "$SeedBase\15_guide\10_guide_content_en_governance.sql"
Invoke-Sql "guide content (en) correspondence" "$SeedBase\15_guide\11_guide_content_en_correspondence.sql"
Invoke-Sql "guide content (en) attendance" "$SeedBase\15_guide\12_guide_content_en_attendance.sql"
Invoke-Sql "guide content (en) assets" "$SeedBase\15_guide\13_guide_content_en_assets.sql"
Invoke-Sql "guide content (en) finance a" "$SeedBase\15_guide\14_guide_content_en_finance_a.sql"
Invoke-Sql "guide content (en) finance b" "$SeedBase\15_guide\15_guide_content_en_finance_b.sql"
Invoke-Sql "guide content (en) audit" "$SeedBase\15_guide\16_guide_content_en_audit.sql"
Invoke-Sql "guide content (en) dashboards" "$SeedBase\15_guide\17_guide_content_en_dashboards.sql"
Write-Host ""

# -------------------------------------------------
# Phase 11k: Notice board (5 tables, owner request 2026-12-21)
# notice, notice_target, notice_link, notice_attachment (small files kept in PostgreSQL), notice_seen,
# the guards (idempotent) and the NTC<n> sequence row. Before Phase 12/14 so the writer grant and the audit
# trigger cover these tables (the trigger redacts notice_attachment.file_data, v1.5).
# -------------------------------------------------
Write-Host "[Phase 11k] Notice board - DDL (5 tables) + guards + sequence" -ForegroundColor Cyan
Invoke-Ddl "notice" "notice" "$DdlBase\17_notices\01_notice.sql"
Invoke-Ddl "notice_target" "notice_target" "$DdlBase\17_notices\02_notice_target.sql"
Invoke-Ddl "notice_link" "notice_link" "$DdlBase\17_notices\03_notice_link.sql"
Invoke-Ddl "notice_attachment" "notice_attachment" "$DdlBase\17_notices\04_notice_attachment.sql"
Invoke-Ddl "notice_seen" "notice_seen" "$DdlBase\17_notices\05_notice_seen.sql"
Invoke-Sql "notice_guards" "$DdlBase\17_notices\06_notice_guards.sql"
Invoke-Sql "notice reference patch" "$SeedBase\17_notices\01_notice_reference_patch.sql"
Write-Host ""

# -------------------------------------------------
# Phase 11l: Settings (3 tables, owner decisions 2026-12-28 / 12-29)
# runtime_setting (mail / Google / payment settings entered on the Settings tab; secrets encrypted),
# notification_preference (a person's channels per message category) and notification_phone_channel
# (text message or WhatsApp for the mobile, one switch per person). Before Phase 12/14 so the writer
# grant and the audit trigger cover them (the trigger redacts runtime_setting.value_encrypted, v1.6).
# -------------------------------------------------
Write-Host "[Phase 11l] Settings - DDL (3 tables)" -ForegroundColor Cyan
Invoke-Ddl "runtime_setting" "runtime_setting" "$DdlBase\18_settings\01_runtime_setting.sql"
Invoke-Ddl "notification_preference" "notification_preference" "$DdlBase\18_settings\02_notification_preference.sql"
Invoke-Ddl "notification_phone_channel" "notification_phone_channel" "$DdlBase\18_settings\03_notification_phone_channel.sql"
Invoke-Ddl "email_outbox" "email_outbox" "$DdlBase\18_settings\04_email_outbox.sql"
Write-Host ""

# -------------------------------------------------
# Phase 12: Grant nss_db_writer write access (Tier 5)
# Must run AFTER Auth + Admin DDL so the tables exist.
# Grants SELECT on ALL tables (login lookups) +
# INSERT/UPDATE on ALL nss tables, incl. future ones
# (no DELETE, no DDL).
# -------------------------------------------------
Write-Host "[Phase 12] Grant nss_db_writer write access" -ForegroundColor Cyan
Invoke-Sql "create_writer_role" "$ScriptDir\05_create_writer_role.sql"
Write-Host ""

# -------------------------------------------------
# Phase 13: Admin Bootstrap Seed
# Seeds NSS Admin superuser (P1 / SS1 / Admin@123)
# with NSS_ERP_ADMIN role and NSS-WIDE scope.
# Must run AFTER Auth + Admin DDL (Phases 10-11)
# and AFTER Foundation + Organization seeds.
#
# Uses the Python bootstrap script (not psql) because
# the user_account INSERT requires an Argon2 password
# hash generated at runtime.
# -------------------------------------------------
Write-Host "[Phase 13] Admin Bootstrap Seed" -ForegroundColor Cyan
$script:total++
try {
    $output = & $Python "$RepoRoot\scripts\bootstrap_admin.py" 2>&1
    if ($LASTEXITCODE -eq 0) {
        Write-Host "  [OK]   admin_bootstrap" -ForegroundColor Green
    } else {
        Write-Host "  [FAIL] admin_bootstrap" -ForegroundColor Red
        Write-Host "  Error: $output"
        $script:failed++
    }
} catch {
    Write-Host "  [FAIL] admin_bootstrap" -ForegroundColor Red
    Write-Host "  Error: $_"
    $script:failed++
}
Write-Host ""

# -------------------------------------------------
# Phase 13b: Geo Attribution Backfill (Bulk-Reference-Seeded Rows)
# Registration-Time Geography Creation (2026-10-21) added
# submitted_by_person_pk to city_village/postal_code/post_office
# (district is out of scope - never auto-created at registration).
# The ~614K city_village and ~17.8K postal_code rows the Phase 2
# Foundation seed bulk-loads have no submitter (nobody "submitted"
# them via the app) - backfill them to point at the NSS Admin's
# person_pk (P1) for attribution consistency, instead of leaving
# them NULL forever.
#
# Must run AFTER Phase 13: P1's person row does not exist until the
# admin bootstrap above creates it.
#
# Idempotent and safe to re-run: only touches rows where
# submitted_by_person_pk IS NULL, and the submitted_by_sangha_sevi_pk
# IS NULL guard means a real member-proposed or registration-origin
# submitter is never overwritten. If P1 does not exist for any
# reason, the subquery returns NULL and the UPDATE is a harmless
# no-op.
# -------------------------------------------------
Write-Host "[Phase 13b] Geo Attribution Backfill (bulk-seeded rows -> P1)" -ForegroundColor Cyan
$script:total++
$backfillSql = @"
UPDATE nss.city_village SET submitted_by_person_pk = (SELECT person_pk FROM nss.person WHERE person_id = 'P1') WHERE submitted_by_person_pk IS NULL AND submitted_by_sangha_sevi_pk IS NULL;
UPDATE nss.postal_code SET submitted_by_person_pk = (SELECT person_pk FROM nss.person WHERE person_id = 'P1') WHERE submitted_by_person_pk IS NULL AND submitted_by_sangha_sevi_pk IS NULL;
UPDATE nss.post_office SET submitted_by_person_pk = (SELECT person_pk FROM nss.person WHERE person_id = 'P1') WHERE submitted_by_person_pk IS NULL AND submitted_by_sangha_sevi_pk IS NULL;
"@
$prevEap = $ErrorActionPreference
$ErrorActionPreference = "Continue"   # see Invoke-Sql: native stderr must not throw under "Stop" (5.1)
$output = & psql -h $DbHost -p $DbPort -U $DbUser -d $DbName -v ON_ERROR_STOP=1 -c $backfillSql 2>&1
$psqlExit = $LASTEXITCODE
$ErrorActionPreference = $prevEap
if ($psqlExit -eq 0) {
    Write-Host "  [OK]   geo_attribution_backfill" -ForegroundColor Green
    $output | ForEach-Object { Write-Host "  $_" }
} else {
    $outputText = ($output | Out-String)
    if ($outputText -match 'column .* does not exist') {
        # Existing-table DDL change (submitted_by_person_pk) was skipped by
        # an incremental build against an already-bootstrapped
        # city_village/postal_code/post_office. Not fatal: SKIP, not FAIL.
        Write-Host "  [SKIP] geo_attribution_backfill  (submitted_by_person_pk column absent - needs a full hard rebuild)" -ForegroundColor Yellow
        # Show the real psql error: the pattern above matches ANY 'column ... does
        # not exist', so without this the message can hide which column/table it is.
        $outputText -split "`r?`n" | Where-Object { $_.Trim() } | ForEach-Object { Write-Host "         $_" }
        $script:skipped++
    } else {
        Write-Host "  [FAIL] geo_attribution_backfill" -ForegroundColor Red
        Write-Host "  Error: $output"
        $script:failed++
    }
}
Write-Host ""

# -------------------------------------------------
# Phase 13c: Audit-actor foreign keys (owner decision 2026-11-04)
# Catalog-driven and idempotent (run EVERY build): adds
# FOREIGN KEY -> nss.sangha_sevi to every *_by_sangha_sevi_pk column
# that has none (NOT VALID, then a VALIDATE attempt that only WARNs).
# Must run after every table exists (all DDL phases above).
# -------------------------------------------------
Write-Host "[Phase 13c] Audit-actor foreign keys (*_by_sangha_sevi_pk -> sangha_sevi)" -ForegroundColor Cyan
Invoke-Sql "audit_actor_fk_patch" "$DdlBase\13_audit_actor_fk\01_audit_actor_fk_patch.sql"
Write-Host ""

# -------------------------------------------------
# Phase 14: Audit DDL (system_event_log + DB trigger)
# Must run AFTER all other DDL so the trigger can
# attach to every table in the nss schema.
# -------------------------------------------------
Write-Host "[Phase 14] Audit - DDL (1 table + trigger)" -ForegroundColor Cyan
Invoke-Ddl "system_event_log"  "system_event_log" "$DdlBase\01_foundation\14_system_event_log.sql"
Invoke-Sql "audit_trigger"     "$DdlBase\01_foundation\15_audit_trigger.sql"
Write-Host ""

# -------------------------------------------------
# Phase 15 (OPTIONAL): Demo / test seed - LOCAL DEV ONLY.
# Gitignored (database\seed\demo\), so absent from clean clones and
# never on Render. Runs ONLY when $env:RUN_DEMO_SEED is truthy AND the
# file is present; otherwise skipped silently. Runs AFTER the audit
# trigger so demo rows are audited like any real insert. NOT mirrored
# into render_build.sh - demo data must never land in a deployed env.
# -------------------------------------------------
$DemoSeedFile = "$SeedBase\demo\nss_demo_seed.sql"
$runDemo = ("$($env:RUN_DEMO_SEED)").Trim().ToLower()
if ($runDemo -in @('true','1','yes','on')) {
    if (Test-Path $DemoSeedFile) {
        Write-Host "[Phase 15] Demo / test seed (RUN_DEMO_SEED set)" -ForegroundColor Cyan
        Invoke-Sql "demo_seed" $DemoSeedFile
        Write-Host ""
    } else {
        Write-Host "[Phase 15] RUN_DEMO_SEED set but $DemoSeedFile not found - skipped." -ForegroundColor Yellow
        Write-Host ""
    }
}

# -------------------------------------------------
# Summary
# -------------------------------------------------
Write-Host "=============================================" -ForegroundColor Cyan
Write-Host "  BUILD SUMMARY" -ForegroundColor Cyan
Write-Host "=============================================" -ForegroundColor Cyan
Write-Host "  Scripts executed: $total"
Write-Host "  Skipped:          $skipped  (already existed)"
Write-Host "  Failed:           $failed"
Write-Host ""
Write-Host "  TABLES" -ForegroundColor Cyan
Write-SchemaReport $SchemaBefore (Get-SchemaSnapshot)
Write-Host ""

if ($failed -eq 0) {
    Write-Host "  Database build completed successfully." -ForegroundColor Green
    exit 0
} else {
    Write-Host "  Database build FAILED ($failed errors)." -ForegroundColor Red
    exit 1
}
