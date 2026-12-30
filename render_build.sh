#!/usr/bin/env bash
# ==========================================================
# render_build.sh — Render.com build script
# ==========================================================
#
# Runs on every deploy. Installs Python dependencies, and —
# ONLY when explicitly requested — bootstraps the PostgreSQL
# database (DDL + seed).
#
# RUN_DB_BOOTSTRAP (decided 2026-10-05, corrected 2026-10-05):
# gates ONLY the Phase 13 NSSAdmin seed step (scripts/bootstrap_admin.py),
# not the DDL/seed phases. Everything else (Phase 0-12, 14) always runs,
# idempotently (skip-on-exists) — same as database/scripts/02_build.sh —
# so a routine deploy safely picks up any DDL/seed added since the last
# deploy (e.g. a new table like user_session) without needing to drop
# and recreate anything.
#
# An earlier version of this script wrapped the entire DDL+seed bootstrap
# (every phase) behind this flag with a single `exit 0` gate at the top.
# That was wrong: setting RUN_DB_BOOTSTRAP=false to skip re-seeding the
# admin account also silently skipped all DDL, including newly-added
# tables (e.g. user_session never got created), and because the flag
# defaults to false, every subsequent deploy became a complete no-op
# that still reported a clean build. Fixed by moving the gate down to
# wrap only the Phase 13 call.
#
# Finance (Tier 12, 2026-11-10): Phase 11i (25 tables, 108 total with Phase 11j) + the FINANCE_* permissions patch (Phase 0) and the Finance
# reference-data patch (after Phase 11i) are mirrored below from 02_build.sh, same order.
#
# Programmes & Events (Tier 8, 2026-12-12, SOL-MOD21-006): Phase 11h2 (11 P&E tables + Attendance's event_attendance,
# BEFORE Finance) and event_registration (after the Finance tables), + the EVENT_* permissions patch (Phase 0):
# 121 tables. Mirrored from 02_build.sh, same order. Needs a FULL rebuild (financial_scope gains event_pk).
#
# Governance meetings (2026-12-14, SOL-GOV-006): Phase 11h3 (6 tables, after Programmes & Events and BEFORE Finance);
# the two Advisory Board meeting tables leave Programmes & Events (SOL-MOD21-006 §19); finance_budget /
# finance_year_audit name their meeting + decision: 125 tables. Mirrored from 02_build.sh, same order. FULL rebuild.
#
# Existence-gated bootstrap (Version 3.0, 2026-10-05) —
# "only genuinely new tables are ever created or seeded; a
# table that already exists is never dropped, re-created, or
# re-seeded, so its live data is never touched."
#
# Before this version the build relied on error-string matching
# (catch "already exists" / "duplicate key" and SKIP). That is
# fragile: it depends on the exact wording of Postgres errors and
# cannot distinguish "this seed row already exists" from "this
# seed would have overwritten/changed live data". It replaces it
# with a deterministic catalog check: for every business table we
# ask the Postgres catalog -- to_regclass('nss.<table>') -- whether
# the table exists BEFORE doing anything.
#
#   table EXISTS  -> skip its DDL *and* its seed entirely.
#                    Live data is never read or written.
#   table ABSENT  -> create it (run DDL), then run its seed.
#                    This is the only path that writes seed data.
#
# A redeploy against the current live DB therefore reports
# [EXISTS] skip for every table that is already there, and only
# creates the genuinely new ones (e.g. user_session) — with zero
# risk to existing rows.
#
# CAVEAT — existence-gating is per-TABLE, not per-ROW or per-CONSTRAINT.
# A routine redeploy only ever adds genuinely NEW tables. If a table
# already exists, its DDL AND its seed are skipped wholesale — this
# build has no "content changed, re-apply it" detection. Concretely,
# for the 2026-10-09 §63 composite auto-grant rule changes:
#   - database/seed/00_bootstrap/02_role_master.sql (v1.3, +1 row:
#     NSS_ERP_ADVISORY_BOARD_ADMIN) will NOT be inserted on any
#     environment where role_master already exists.
#   - database/seed/08_governance/01_body_type_master.sql (v1.1, +3
#     rows: ANCHALIKA_GOVERNING_BODY, ZILLA_GOVERNING_BODY,
#     PATHA_CHAKRA_GOVERNING_BODY) will NOT be inserted on any
#     environment where body_type_master already exists.
#   - database/ddl/07_administration/02_admin_scope.sql (v1.1, widened
#     chk_admin_scope_org_consistency CHECK to also exempt KENDRA /
#     KENDRA_MAHILA_SANGHA) will NOT be applied on any environment
#     where admin_scope already exists — the table keeps its OLD
#     constraint indefinitely.
# and for the 2026-10-09 nomination-vs-election mode change:
#   - database/ddl/08_governance/06_election.sql (added the
#     election_type column plus chk_election_type and
#     chk_election_nomination_mode_no_voting) will NOT be applied on
#     any environment where election already exists. Because the API
#     now SELECTs and INSERTs election_type, an environment that skips
#     this DDL will fail on every election read/write with
#     'column "election_type" does not exist' — this one is not a
#     silent no-op, it breaks the governance module outright.
# and for the 2026-10-21 DB-level governance seat-count backstop:
#   - database/ddl/08_governance/01_body_type_master.sql (added the
#     max_members column plus chk_body_type_master_max_members) will
#     NOT be applied on any environment where body_type_master already
#     exists.
#   - database/seed/08_governance/01_body_type_master.sql (added an
#     UPDATE setting max_members for the 6 fixed-count body types) will
#     NOT run either, since run_seed skips a pre-existing table's seed
#     wholesale.
#   - Net effect on a routine redeploy: nss.fn_enforce_body_seat_limit()
#     (database/ddl/08_governance/12_governance_seat_limits.sql, wired
#     below via run_sql so the trigger functions themselves DO get
#     (re)attached every run) will see max_members IS NULL for every
#     body type and silently enforce NOTHING beyond the
#     MAHILA_PARICHALANA_MANDALI/ADVISORY_BOARD special cases, which are
#     derived independently of this column. This is a silent
#     under-enforcement, not a crash — the existing API-layer
#     _COMPOSITION_RULES checks in api/routers/governance.py remain the
#     primary, unaffected guard either way. Only a full hard rebuild
#     makes the DB-level flat-count backstop active for
#     KENDRA_GOVERNING_BODY / SAKHA_GOVERNING_BODY / SEVAK_SANGHA_EXECUTIVE
#     / ANCHALIKA_GOVERNING_BODY / ZILLA_GOVERNING_BODY /
#     PATHA_CHAKRA_GOVERNING_BODY.
# and for the 2026-10-21 Registration-Time Geography Creation feature:
#   - database/ddl/01_foundation/11_city_village.sql, 12_postal_code.sql,
#     13_post_office.sql (added submitted_by_person_pk + its Phase 7b FK
#     to nss.person) will NOT be applied on any environment where those
#     tables already exist. Unlike the max_members case, this is NOT a
#     silent no-op: api/routers/registration.py always calls
#     resolve_or_create_city_village/postal_code/post_office with
#     pending_submitter_person_pk set, and the INSERT built when that's
#     non-None names the column explicitly — so on an un-rebuilt
#     environment, every self-registration that creates a genuinely new
#     geo row 500s with "column submitted_by_person_pk does not exist"
#     (mirrors the election_type case). The new Phase 13b backfill step
#     below tolerates this specific condition itself (SKIP, not FAIL, on
#     a "column ... does not exist" error) so a routine redeploy against
#     an un-rebuilt environment is not additionally broken by this step —
#     but the registration 500s above still require a full hard rebuild
#     to fix.
# This is "expected" per this project's no-migrations, hard-rebuild
# methodology, but it means a routine Render redeploy will silently
# NOT pick up any of the changes above. Only a full hard rebuild
# (DROP SCHEMA nss CASCADE, then rebuild from scratch) does. See
# docs/03_Solution/architecture/GETTING_STARTED.md §7a-2 "Incremental
# Rebuild is NOT enough".
#
# Non-table objects (schema, extensions, triggers, functions,
# deferred FK wiring, GRANTs, role creation) stay on run_sql():
# they are independently idempotent (CREATE OR REPLACE, DROP
# TRIGGER IF EXISTS + CREATE, IF NOT EXISTS, additive GRANTs) and
# carry no business data, so re-running them is always safe. The
# Phase 14 audit-trigger DO block in particular re-scans the nss
# schema on every run and (re)attaches the audit trigger to EVERY
# table present — including any table newly created this run.
#
# Database: Neon.dev (per TECH_STACK_DECISIONS.md §1)
# App host: Render.com (per TECH_STACK_DECISIONS.md §2)
#
# Required env vars (set in Render dashboard):
#   DB_NAME, DB_USER, DB_PASSWORD, DB_HOST, DB_PORT
#   DB_WRITE_USER, DB_WRITE_PASSWORD (Tier 5 nss_db_writer pool; also used by
#                     scripts/bootstrap_admin.py at Phase 13)
#   JWT_SECRET_KEY (Tier 5 auth)
#   RUN_DB_BOOTSTRAP (optional; truthy = true/1/yes/on, case-
#                     insensitive, whitespace-tolerant; default: skipped)
# Runtime-only (read by the app, not by this script; the app starts without
# them, but capturing a full Aadhaar number is a 503 until both are set -
# generate with scripts/generate_aadhaar_keys.py, GDR-011):
#   AADHAAR_ENCRYPTION_KEYS, AADHAAR_HASH_PEPPER
#
# HARD REBUILD on Render/Neon (this script never drops anything: it is
# existence-gated, so a redeploy alone skips every table that exists and
# does NOT pick up edited DDL/seed of existing tables). Local equivalent:
# docs/03_Solution/architecture/GETTING_STARTED.md "Full Rebuild Procedure".
#   1. Suspend the Render service (or stop its deploys) so its connection
#      pool does not hold sessions or write while the schema is dropped.
#   2. In the Neon SQL editor, as nss_db_owner (DESTROYS ALL DATA - back up
#      first; the nss_db_* roles and extensions survive, they are not in
#      the schema):
#          DROP SCHEMA nss CASCADE;
#      Do not recreate it by hand: this script runs CREATE SCHEMA IF NOT
#      EXISTS nss, the extensions, and creates any missing nss_db_* roles
#      (it does NOT change the password of a role that already exists - use
#      ALTER ROLE nss_db_writer PASSWORD '...' if DB_WRITE_PASSWORD changed).
#   3. Set RUN_DB_BOOTSTRAP=true for this one deploy (the admin seed is the
#      only step it gates), then trigger the deploy. Default admin login
#      SS1 / P1, password Admin@123 - change it immediately.
#   4. Set RUN_DB_BOOTSTRAP back to false and resume the service.
#   5. Optionally validate from a machine that can reach Neon:
#      ./database/scripts/03_validate.sh <DB_NAME> <DB_USER> <DB_HOST> <DB_PORT>
#
# Keep phase order in sync with database/scripts/02_build.sh
# if it changes. Verified identical on 2026-11-09: every DDL/seed/patch file
# below is run in the same order as 02_build.sh (125 tables at 2026-12-14; Phase 11h3 Governance meetings, Phase 11h2 Programmes & Events and Phase 11i Finance added; Phase 11g
# Assets & Property + the ASSET_* permissions patch added 2026-11-02; Phase 11h
# live-refresh change marker added 2026-11-03; Phase 13c audit-actor FK patch;
# the Aadhaar audit-trigger redaction ships inside the audit trigger file, which
# Phase 14 re-runs on every deploy). Intentional differences: no demo seed
# (Phase 15), no PostGIS, the foundation loops are unrolled.
#
# Idempotent patch files run on EVERY deploy via run_sql (never existence-
# gated; they carry changes to already-existing tables/seeds): role_permission
# mahila/advisory-board patch, organization singleton trigger, sakha-like
# org-type function, Advisory Board organization patch, family_head_history
# audit columns, Local Sakha ID allocator, home-affiliation guard (deferred
# constraint triggers - they scan nothing, so a Neon DB already holding
# members without a Local Sakha ID still deploys; 03_validate WARNs about
# them), registration_claim legacy-member patch, governance nomination
# re-file index, Sakha Asana governing-body patch, attendance live-version
# index, organization_reparent_step source-role patch, Assets & Property
# permissions patch, guard triggers and reference-data patch, and the
# Programmes & Events permissions patch, guard triggers (incl. the event
# attendance guard) and reference-data patch.
#
# Render/Neon notes for the objects above:
#   - Functions (fn_next_sakha_local_number, fn_assert_sevi_has_home_affiliation,
#     fn_is_sakha_like_org_type, ...) are plain SECURITY INVOKER and nothing in
#     database/ revokes EXECUTE, so PostgreSQL's default PUBLIC EXECUTE lets
#     nss_db_writer call them; the tables they touch are covered by Phase 12's
#     GRANT ... ON ALL TABLES + ALTER DEFAULT PRIVILEGES (INSERT/UPDATE/SELECT),
#     so sakha_local_number_counter needs no extra grant. Only
#     fn_audit_trigger() is SECURITY DEFINER.
#   - PostGIS is deliberately not installed here (best-effort extensions are
#     pgcrypto, pg_trgm, btree_gin); no DDL/seed/API code references it.
# ==========================================================

set -euo pipefail

echo "=== Building Tailwind CSS (tree-shaken + DaisyUI) ==="
npm install
npx tailwindcss -i frontend/assets/css/tailwind-input.css -o frontend/assets/css/tailwind.min.css --minify

echo ""
echo "=== Installing Python dependencies ==="
pip install --upgrade pip
pip install -r requirements.txt

echo ""
# Normalise the flag so Render-dashboard values like "True", "TRUE",
# " true" (stray space), "1", "yes", "on" all count — the earlier
# exact "== true" check silently skipped on any of those. Lowercase +
# strip all whitespace, then match a small set of truthy spellings.
# Only consumed down at Phase 13 (NSSAdmin seed) — does NOT gate DDL/seed.
echo "=== RUN_DB_BOOTSTRAP raw value: '${RUN_DB_BOOTSTRAP:-<unset>}' ==="
RUN_DB_BOOTSTRAP_NORM="$(printf '%s' "${RUN_DB_BOOTSTRAP:-false}" | tr '[:upper:]' '[:lower:]' | tr -d '[:space:]')"
case "${RUN_DB_BOOTSTRAP_NORM}" in
    true|1|yes|on) RUN_BOOTSTRAP=1 ;;
    *)             RUN_BOOTSTRAP=0 ;;
esac

echo "=== Bootstrapping database (Neon.dev) ==="

# Neon uses standard PostgreSQL wire protocol — psql works directly.
export PGPASSWORD="${DB_PASSWORD}"
PSQL="psql -h ${DB_HOST} -p ${DB_PORT} -U ${DB_USER} -d ${DB_NAME} -v ON_ERROR_STOP=1"

# Neon requires SSL
export PGSSLMODE="require"

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DDL_BASE="${REPO_ROOT}/database/ddl"
SEED_BASE="${REPO_ROOT}/database/seed"

# The build log ends with which tables this run created / skipped / altered: compare the schema before and after (schema_report.sh).
# shellcheck source=database/scripts/schema_report.sh
. "${REPO_ROOT}/database/scripts/schema_report.sh"
SCHEMA_BEFORE="$(mktemp)"; SCHEMA_AFTER="$(mktemp)"
trap 'rm -f "${SCHEMA_BEFORE}" "${SCHEMA_AFTER}"' EXIT
schema_snapshot_to "${SCHEMA_BEFORE}"

run_sql() {
    local label="$1"
    local file="$2"
    local output
    if output=$(${PSQL} -f "${file}" 2>&1); then
        echo "  [OK]   ${label}"
    else
        # Idempotent-safe errors (table/index already exists, duplicate
        # seed rows) are expected on re-runs and should not abort the
        # build — matches database/scripts/02_build.sh's behaviour.
        if echo "${output}" | grep -qiE 'already exists|duplicate key value violates unique constraint'; then
            echo "  [SKIP] ${label}  (already exists)"
        else
            echo "  [FAIL] ${label}"
            echo "${output}" | sed 's/^/         /'
            exit 1
        fi
    fi
}

# ── Existence-gated table creation / seeding ────────────────
# PREEXISTING_LIST is a space-delimited list of table names that
# were already present in the database at the START of this run
# (bash 3.2 — Apple's stock /bin/bash, in case this script is ever
# run locally too — has no associative arrays, so this avoids
# `declare -A`, which fails with "invalid option" there). A
# pre-existing table has its DDL AND its seed skipped — its live
# data is never touched. A table absent at start is created and
# then seeded exactly once.
PREEXISTING_LIST=" "

mark_preexisting() {
    PREEXISTING_LIST="${PREEXISTING_LIST}$1 "
}

is_preexisting() {
    case "${PREEXISTING_LIST}" in
        *" $1 "*) return 0 ;;
        *)        return 1 ;;
    esac
}

# Deterministic catalog check (no error-string guessing).
# to_regclass returns the OID (non-NULL) iff the relation exists.
table_exists() {
    local t="$1" res
    res=$(${PSQL} -tA -c "SELECT to_regclass('nss.${t}') IS NOT NULL;" 2>/dev/null | tr -d '[:space:]')
    [ "${res}" = "t" ]
}

# Create a table only if it does not already exist.
#   run_ddl <label> <table_name> <ddl_file>
# If the table exists we record it in PREEXISTING_LIST (so run_seed
# skips its seed too) and do nothing. Otherwise we create it.
run_ddl() {
    local label="$1" table="$2" file="$3"
    echo "  [CHECK] ${label}  (nss.${table}) ..."
    if table_exists "${table}"; then
        mark_preexisting "${table}"
        echo "  [EXISTS] ${label}  (nss.${table} already present — DDL + seed skipped, live data preserved)"
        return 0
    fi
    echo "  [NEW]  ${label}  (nss.${table} absent — creating)"
    run_sql "${label}" "${file}"
}

# Seed a table ONLY if it was newly created in this run.
#   run_seed <label> <target_table> <seed_file>
# A pre-existing target table keeps its live data untouched; its
# seed never runs. A freshly-created table is seeded exactly once.
run_seed() {
    local label="$1" table="$2" file="$3"
    if is_preexisting "${table}"; then
        echo "  [SKIP] ${label}  (nss.${table} pre-existed — seed skipped, live data preserved)"
        return 0
    fi
    run_sql "${label}" "${file}"
}

echo "--- Creating nss schema ---"
${PSQL} -c "CREATE SCHEMA IF NOT EXISTS nss;"
${PSQL} -c "ALTER DATABASE ${DB_NAME} SET search_path TO nss, public;"
${PSQL} -c "SET search_path TO nss, public;"

echo "--- Installing extensions (best-effort) ---"
${PSQL} -c "CREATE EXTENSION IF NOT EXISTS pgcrypto;" 2>/dev/null || echo "  pgcrypto not available — skipping"
${PSQL} -c "CREATE EXTENSION IF NOT EXISTS pg_trgm;" 2>/dev/null || echo "  pg_trgm not available — skipping"
${PSQL} -c "CREATE EXTENSION IF NOT EXISTS btree_gin;" 2>/dev/null || echo "  btree_gin not available — skipping"

echo ""
echo "--- Phase 0: Bootstrap RBAC — DDL ---"
run_ddl "role_master"       "role_master"       "${DDL_BASE}/00_bootstrap/01_role_master.sql"
run_ddl "permission_master" "permission_master" "${DDL_BASE}/00_bootstrap/02_permission_master.sql"
run_ddl "role_permission"   "role_permission"   "${DDL_BASE}/00_bootstrap/03_role_permission.sql"

echo "--- Phase 0: Bootstrap RBAC — Seed ---"
run_seed "permission_master (seed)" "permission_master" "${SEED_BASE}/00_bootstrap/01_permission_master.sql"
run_seed "role_master (seed)"       "role_master"       "${SEED_BASE}/00_bootstrap/02_role_master.sql"
run_seed "role_permission (seed)"   "role_permission"   "${SEED_BASE}/00_bootstrap/03_role_permission.sql"
# Idempotent patch: the seed above is existence-gated, so rows added to it later
# (Mahila admin 15->18, Advisory Board admin 0->8, 2026-10-30) reach existing DBs here.
run_sql "role_permission mahila/advisory-board patch" "${SEED_BASE}/00_bootstrap/04_role_permission_mahila_advisory_board_patch.sql"
# Idempotent patch (2026-11-02, GDR-010): ASSET_VIEW / ASSET_MANAGE permissions + 12 grants (permission_master 28->30, role_permission 166->178); both seeds above are existence-gated.
run_sql "assets_property permissions patch" "${SEED_BASE}/00_bootstrap/05_assets_property_permissions_patch.sql"
# Idempotent patch (2026-11-02, GDR-010 owner decision): soft-deletes (is_active=FALSE) the 4 grants an earlier version of the patch above created (Mahila VIEW+MANAGE, Anchalika/Zilla MANAGE) on databases that already ran it; no-op on fresh builds.
run_sql "assets_property permissions revoke patch" "${SEED_BASE}/00_bootstrap/06_assets_property_permissions_revoke_patch.sql"
# Idempotent patch (2026-11-04, GDR-011 Proposed owner decision): soft-deletes (is_active=FALSE) the NSS_ERP_AUDITOR PERSON_VIEW_SENSITIVE grant seeded by the existence-gated 03_role_permission.sql (role_permission stays 178 rows, 177 active).
run_sql "person_view_sensitive auditor revoke patch" "${SEED_BASE}/00_bootstrap/07_person_view_sensitive_auditor_revoke_patch.sql"
run_sql "finance permissions patch" "${SEED_BASE}/00_bootstrap/08_finance_permissions_patch.sql"
run_sql "finance configure permission patch" "${SEED_BASE}/00_bootstrap/09_finance_configure_permission_patch.sql"
run_sql "sakha treasurer role patch" "${SEED_BASE}/00_bootstrap/10_sakha_treasurer_role_patch.sql"
run_sql "finance admin roles patch" "${SEED_BASE}/00_bootstrap/11_finance_admin_roles_patch.sql"
run_sql "finance permissions revoke patch" "${SEED_BASE}/00_bootstrap/12_finance_permissions_revoke_patch.sql"
# Idempotent patch (2026-12-12, Programmes & Events, SOL-MOD21-006 §3): EVENT_VIEW / EVENT_MANAGE / EVENT_CONFIGURE + 20 grants.
run_sql "event permissions patch" "${SEED_BASE}/00_bootstrap/13_event_permissions_patch.sql"
run_sql "notice permissions patch" "${SEED_BASE}/00_bootstrap/14_notice_permissions_patch.sql"

echo ""
echo "--- Phase 1: Foundation — DDL (14 tables) ---"
run_ddl "master_category"                "master_category"        "${DDL_BASE}/01_foundation/02_master_category.sql"
run_ddl "system_setting"                 "system_setting"         "${DDL_BASE}/01_foundation/03_system_setting.sql"
run_ddl "id_sequence_master"             "id_sequence_master"     "${DDL_BASE}/01_foundation/04_id_sequence_master.sql"
run_ddl "country"                        "country"                "${DDL_BASE}/01_foundation/05_country.sql"
run_ddl "document_master"                "document_master"        "${DDL_BASE}/01_foundation/06_document_master.sql"
run_ddl "field_change_log"               "field_change_log"       "${DDL_BASE}/01_foundation/07_field_change_log.sql"
run_ddl "master_data"                    "master_data"            "${DDL_BASE}/01_foundation/08_master_data.sql"
run_ddl "state"                          "state"                  "${DDL_BASE}/01_foundation/09_state.sql"
run_ddl "district"                       "district"               "${DDL_BASE}/01_foundation/10_district.sql"
run_ddl "postal_code"                    "postal_code"            "${DDL_BASE}/01_foundation/12_postal_code.sql"
run_ddl "post_office"                    "post_office"            "${DDL_BASE}/01_foundation/13_post_office.sql"
run_ddl "city_village"                   "city_village"           "${DDL_BASE}/01_foundation/11_city_village.sql"
run_ddl "festival_master"                "festival_master"        "${DDL_BASE}/01_foundation/16_festival_master.sql"
run_ddl "festival_calendar_date"         "festival_calendar_date" "${DDL_BASE}/01_foundation/17_festival_calendar_date.sql"

echo ""
echo "--- Phase 2: Foundation — Seed ---"
run_seed "master_category (seed)"    "master_category"    "${SEED_BASE}/01_foundation/01_master_category.sql"
run_seed "master_data (seed)"        "master_data"        "${SEED_BASE}/01_foundation/02_master_data.sql"
run_seed "id_sequence_master (seed)" "id_sequence_master" "${SEED_BASE}/01_foundation/03_id_sequence_master.sql"
run_seed "country (seed)"            "country"            "${SEED_BASE}/01_foundation/04_country.sql"
run_seed "state (seed)"              "state"              "${SEED_BASE}/01_foundation/05_state.sql"
run_seed "district (seed)"           "district"           "${SEED_BASE}/01_foundation/06_district.sql"
run_seed "system_setting (seed)"     "system_setting"     "${SEED_BASE}/01_foundation/07_system_setting.sql"
run_seed "postal_code (seed)"        "postal_code"        "${SEED_BASE}/01_foundation/08_postal_code.sql"
run_seed "postal_code bulk (seed)"   "postal_code"        "${SEED_BASE}/01_foundation/08b_postal_code_bulk.sql"
run_seed "post_office bulk (seed)"   "post_office"        "${SEED_BASE}/01_foundation/08c_post_office_bulk.sql"
run_seed "festival_calendar (seed)"  "festival_calendar_date" "${SEED_BASE}/01_foundation/10_festival_calendar.sql"
run_seed "city_village (seed)"       "city_village"       "${SEED_BASE}/01_foundation/11_city_village.sql"
run_seed "city_village urban recovery (seed)" "city_village" "${SEED_BASE}/01_foundation/11b_city_village_urban_recovery.sql"

echo ""
echo "--- Phase 3: Organization — DDL (1 table + address-restriction trigger + Kumari/Sevak one-per-Sakha trigger + organization singleton trigger + Sakha-like org-type function; type via ORGANIZATION_TYPE, status via unified STATUS in Foundation master_data) ---"
run_ddl "organization"               "organization" "${DDL_BASE}/02_organization/03_organization.sql"
run_sql "organization_address_restriction_trigger" "${DDL_BASE}/02_organization/04_organization_address_restriction_trigger.sql"
run_sql "organization_kumari_sevak_uniqueness_trigger" "${DDL_BASE}/02_organization/05_organization_kumari_sevak_uniqueness_trigger.sql"
run_sql "organization_singleton_trigger" "${DDL_BASE}/02_organization/08_organization_singleton_trigger.sql"
# Idempotent patch (owner 2026-10-31): the single SQL definition of Sakha-like org types (SAKHA_SANGHA + SAKHA_ASANA); the MBR-038A membership triggers and the Advisory Board one-seat-per-Sakha trigger call it, so it must exist before them.
run_sql "sakha_like_org_type_function" "${DDL_BASE}/02_organization/10_sakha_like_org_type_function.sql"

echo ""
echo "--- Phase 4: Organization — Seed ---"
run_seed "organization (seed)"               "organization"       "${SEED_BASE}/02_organization/03_organization.sql"
run_seed "sakha postal codes (seed)"         "postal_code"        "${SEED_BASE}/01_foundation/09_sakha_postal_codes.sql"
run_seed "sakha branches (seed)"             "organization"       "${SEED_BASE}/02_organization/05_sakha_branches.sql"
run_seed "id_sequence_master (org sync)"     "id_sequence_master" "${SEED_BASE}/02_organization/06_id_sequence_org_sync.sql"
# Idempotent patch: the ORGANIZATION_TYPE value ADVISORY_BOARD + the singleton 'Advisory Board'
# organization (owner decision 2026-10-30). Existence-gated seeds above never reach existing DBs.
run_sql "advisory_board organization patch"  "${SEED_BASE}/02_organization/07_advisory_board_organization_patch.sql"

echo ""
echo "--- Phase 5: Person — DDL (2 tables) ---"
run_ddl "person"         "person"         "${DDL_BASE}/03_person/02_person.sql"
run_ddl "person_address" "person_address" "${DDL_BASE}/03_person/03_person_address.sql"

echo ""
echo "--- Phase 6: Family — DDL (6 tables + move-transition guard) ---"
run_ddl "family_group"              "family_group"              "${DDL_BASE}/04_family/01_family_group.sql"
run_ddl "family_relationship"       "family_relationship"       "${DDL_BASE}/04_family/02_family_relationship.sql"
run_ddl "family_head_history"       "family_head_history"       "${DDL_BASE}/04_family/03_family_head_history.sql"
run_ddl "family_transition_history" "family_transition_history" "${DDL_BASE}/04_family/04_family_transition_history.sql"
run_ddl "family_link"               "family_link"               "${DDL_BASE}/04_family/05_family_link.sql"
run_ddl "family_admin"              "family_admin"              "${DDL_BASE}/04_family/06_family_admin.sql"
run_sql "family_move_transition_guard" "${DDL_BASE}/04_family/07_family_move_transition_guard.sql"
# Audit columns the API already writes (updated_at) but the original CREATE
# TABLE lacked; 03_family_head_history.sql is existence-gated, so this
# idempotent patch carries them to existing databases.

echo ""
echo "--- Phase 7: Membership — DDL (16 tables + Sakha-only trigger + Local Sakha ID allocator + home-affiliation guard) ---"
run_ddl "sangha_sevi"                    "sangha_sevi"                    "${DDL_BASE}/05_membership/01_sangha_sevi.sql"
run_ddl "membership_status_history"      "membership_status_history"      "${DDL_BASE}/05_membership/02_membership_status_history.sql"
run_ddl "membership_renewal_request"     "membership_renewal_request"     "${DDL_BASE}/05_membership/03_membership_renewal_request.sql"
run_ddl "membership_renewal_history"     "membership_renewal_history"     "${DDL_BASE}/05_membership/04_membership_renewal_history.sql"
run_ddl "membership_transfer_history"    "membership_transfer_history"    "${DDL_BASE}/05_membership/05_membership_transfer_history.sql"
run_ddl "membership_sakha_affiliation"   "membership_sakha_affiliation"   "${DDL_BASE}/05_membership/06_membership_sakha_affiliation.sql"
run_ddl "membership_journey_event"       "membership_journey_event"       "${DDL_BASE}/05_membership/07_membership_journey_event.sql"
run_ddl "probationary_member_review"     "probationary_member_review"     "${DDL_BASE}/05_membership/08_probationary_member_review.sql"
run_ddl "parichaya_patra"                "parichaya_patra"                "${DDL_BASE}/05_membership/09_parichaya_patra.sql"
run_ddl "parichaya_patra_history"        "parichaya_patra_history"        "${DDL_BASE}/05_membership/10_parichaya_patra_history.sql"
run_ddl "anumati_patra"                  "anumati_patra"                  "${DDL_BASE}/05_membership/11_anumati_patra.sql"
run_ddl "anumati_patra_history"          "anumati_patra_history"          "${DDL_BASE}/05_membership/12_anumati_patra_history.sql"
run_ddl "darshak_attendance_registration" "darshak_attendance_registration" "${DDL_BASE}/05_membership/13_darshak_attendance_registration.sql"
run_sql "sakha_only_membership_trigger"  "${DDL_BASE}/05_membership/14_sakha_only_membership_trigger.sql"
run_ddl "credential_sequence_counter"    "credential_sequence_counter"    "${DDL_BASE}/05_membership/15_credential_sequence_counter.sql"
run_ddl "sakha_local_number_counter"     "sakha_local_number_counter"     "${DDL_BASE}/05_membership/17_sakha_local_number_counter.sql"
run_ddl "membership_change_request"      "membership_change_request"      "${DDL_BASE}/05_membership/18_membership_change_request.sql"
# Local Sakha ID allocator + home-affiliation guard (2026-11-01): functions /
# DEFERRED constraint triggers only (CREATE OR REPLACE / DROP..CREATE TRIGGER, idempotent;
# no existing-row scan, so a DB already holding members without a Local Sakha ID builds).
run_sql "sakha_local_number_allocator"  "${DDL_BASE}/05_membership/19_sakha_local_number_allocator.sql"
run_sql "home_affiliation_guard"          "${DDL_BASE}/05_membership/20_home_affiliation_guard.sql"

echo ""
echo "--- Phase 7b: Deferred Foundation Audit FKs ---"
# Wires the real FK constraints on district/postal_code/post_office/
# city_village's submitted_by/reviewed_by columns to sangha_sevi, now
# that sangha_sevi exists. Not a migration — runs every full rebuild
# against brand-new, empty tables (circular-dependency handling).
run_sql "foundation_audit_fk" "${DDL_BASE}/05_membership/16_foundation_audit_fk.sql"

echo ""
echo "--- Ensuring nss_db_owner, nss_db_backend, and nss_db_writer roles exist ---"
# database/scripts/00_create_database.sql normally creates both roles,
# but that script requires a true Postgres superuser + dblink back to
# localhost -- meaningless on managed Neon -- so it's never been run
# there. Created here instead, idempotently, so the naming convention
# matches local dev and Phase 9's GRANT has a target role. Both reuse
# DB_PASSWORD since Render only configures one credential set for this
# service; note the running API here connects as whatever DB_USER is
# (the Neon-provided owner role used to run this whole build), not as
# nss_db_backend -- so the grant below is not yet actually enforcing
# least-privilege access in this deployment, only preparing for it.
${PSQL} <<SQL
DO \$do\$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_catalog.pg_roles WHERE rolname = 'nss_db_owner') THEN
        CREATE ROLE nss_db_owner LOGIN PASSWORD '${DB_PASSWORD}';
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_catalog.pg_roles WHERE rolname = 'nss_db_backend') THEN
        CREATE ROLE nss_db_backend LOGIN PASSWORD '${DB_PASSWORD}';
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_catalog.pg_roles WHERE rolname = 'nss_db_writer') THEN
        CREATE ROLE nss_db_writer LOGIN PASSWORD '${DB_WRITE_PASSWORD:-${DB_PASSWORD}}';
    END IF;
END
\$do\$;
SQL

echo ""
echo "--- Phase 9: Grant nss_db_backend read-only access ---"
run_sql "grant_backend" "${REPO_ROOT}/database/scripts/04_grant_backend.sql"

echo ""
echo "--- Phase 10: Authentication — DDL (7 tables) ---"
run_ddl "user_account"           "user_account"         "${DDL_BASE}/06_authentication/01_user_account.sql"
run_ddl "password_history"       "password_history"     "${DDL_BASE}/06_authentication/02_password_history.sql"
run_ddl "registration_claim"     "registration_claim"   "${DDL_BASE}/06_authentication/03_registration_claim.sql"
# Idempotent patch (GDR-009, owner 2026-11-01): the legacy-vs-new Local Sakha Number flags (is_legacy_member / darshak_is_legacy_member + agreement CHECKs) for a registration_claim table that already exists (03_ is existence-gated); existing claims default to legacy iff they already carry a number.
run_ddl "password_reset_token"   "password_reset_token" "${DDL_BASE}/06_authentication/04_password_reset_token.sql"
run_ddl "user_session"           "user_session"         "${DDL_BASE}/06_authentication/05_user_session.sql"
run_ddl "user_google_link"       "user_google_link"     "${DDL_BASE}/06_authentication/06_user_google_link.sql"
run_ddl "registration_google_identity" "registration_google_identity" "${DDL_BASE}/06_authentication/07_registration_google_identity.sql"
run_ddl "policy_acceptance"      "policy_acceptance"    "${DDL_BASE}/06_authentication/08_policy_acceptance.sql"
run_ddl "account_closure_request" "account_closure_request" "${DDL_BASE}/06_authentication/09_account_closure_request.sql"
run_ddl "registration_guardian_consent" "registration_guardian_consent" "${DDL_BASE}/06_authentication/10_registration_guardian_consent.sql"

echo ""
echo "--- Phase 11: Administration — DDL (2 tables) ---"
run_ddl "user_role"    "user_role"   "${DDL_BASE}/07_administration/01_user_role.sql"
run_ddl "admin_scope"  "admin_scope" "${DDL_BASE}/07_administration/02_admin_scope.sql"

echo ""
# NOTE: body_type_master/role_master seed content and admin_scope's CHECK
# constraint changed on 2026-10-09 (§63 composite auto-grant rule), and the
# election table gained election_type the same day (nomination-vs-election
# mode, GOV-BR-042). Per the existence-gating caveat above, those changes
# only take effect on a fresh table — a redeploy against an existing
# database will skip them, and skipping election_type will break every
# governance election endpoint.
echo "--- Phase 11b: Governance — DDL (10 tables + ballot immutability + seat-count limits) ---"
run_ddl "body_type_master"           "body_type_master"           "${DDL_BASE}/08_governance/01_body_type_master.sql"
run_ddl "position_master"            "position_master"            "${DDL_BASE}/08_governance/02_position_master.sql"
run_ddl "body_master"                "body_master"                "${DDL_BASE}/08_governance/03_body_master.sql"
run_ddl "body_member_assignment"     "body_member_assignment"     "${DDL_BASE}/08_governance/04_body_member_assignment.sql"
run_ddl "acting_position_assignment" "acting_position_assignment" "${DDL_BASE}/08_governance/05_acting_position_assignment.sql"
run_ddl "election"                   "election"                   "${DDL_BASE}/08_governance/06_election.sql"
run_ddl "election_nomination"        "election_nomination"        "${DDL_BASE}/08_governance/07_election_nomination.sql"
run_ddl "election_vote"              "election_vote"              "${DDL_BASE}/08_governance/08_election_vote.sql"
run_ddl "election_result"            "election_result"            "${DDL_BASE}/08_governance/09_election_result.sql"
run_ddl "election_vote_participation" "election_vote_participation" "${DDL_BASE}/08_governance/10_election_vote_participation.sql"
run_sql "governance_immutability"    "${DDL_BASE}/08_governance/11_governance_immutability.sql"
# Seat-count backstop: two functions + BEFORE INSERT OR UPDATE triggers
# on body_member_assignment. Not a table — run_sql, so the functions/
# triggers themselves are (re)applied on every redeploy regardless of
# the existence-gating caveat above (which affects only the
# body_type_master.max_members column and its seed, not these
# triggers).
run_sql "governance_seat_limits"     "${DDL_BASE}/08_governance/12_governance_seat_limits.sql"
# Re-file index: 07_election_nomination.sql is existence-gated, so its
# changed uq_election_nomination_active_candidate (live nominations only)
# never reaches an existing database. This idempotent patch does.
run_sql "governance_nomination_refile_index" "${DDL_BASE}/08_governance/13_governance_nomination_refile_index.sql"

echo ""
echo "--- Phase 11c: Governance — Seed Data ---"
run_seed "body_type_master (seed)" "body_type_master" "${SEED_BASE}/08_governance/01_body_type_master.sql"
run_seed "position_master (seed)"  "position_master"  "${SEED_BASE}/08_governance/02_position_master.sql"
run_seed "body_master (seed)"      "body_master"       "${SEED_BASE}/08_governance/03_body_master.sql"
# Idempotent patch: a Sakha Asana has its own Governing Body shell like a Sakha Sangha (owner 2026-10-30); the seed above covers SAKHA_SANGHA only and is existence-gated.
run_sql "sakha_asana governing body patch" "${SEED_BASE}/08_governance/04_sakha_asana_governing_body_patch.sql"

echo ""
echo "--- Phase 11d: Correspondence — DDL (5 tables, Tier 6: correspondence, correspondence_document, correspondence_finance_reference, correspondence_sequence_counter, correspondence_approval_step) ---"
run_ddl "correspondence"                   "correspondence"                   "${DDL_BASE}/09_correspondence/01_correspondence.sql"
run_ddl "correspondence_document"          "correspondence_document"          "${DDL_BASE}/09_correspondence/02_correspondence_document.sql"
run_ddl "correspondence_finance_reference" "correspondence_finance_reference" "${DDL_BASE}/09_correspondence/03_correspondence_finance_reference.sql"
run_ddl "correspondence_sequence_counter"  "correspondence_sequence_counter"  "${DDL_BASE}/09_correspondence/04_correspondence_sequence_counter.sql"
run_ddl "correspondence_approval_step"     "correspondence_approval_step"     "${DDL_BASE}/09_correspondence/05_correspondence_approval_step.sql"

echo ""
echo "--- Phase 11e: Attendance — DDL (4 tables, Tier 6: weekly_sangha_puja, weekly_sangha_puja_attendance, attendance_exception, attendance_review) ---"
run_ddl "weekly_sangha_puja"            "weekly_sangha_puja"            "${DDL_BASE}/10_attendance/01_weekly_sangha_puja.sql"
run_ddl "weekly_sangha_puja_attendance" "weekly_sangha_puja_attendance" "${DDL_BASE}/10_attendance/02_weekly_sangha_puja_attendance.sql"
run_ddl "attendance_exception"          "attendance_exception"          "${DDL_BASE}/10_attendance/03_attendance_exception.sql"
run_ddl "attendance_review"             "attendance_review"             "${DDL_BASE}/10_attendance/04_attendance_review.sql"
# Live-register index (owner 2026-10-31): 02_weekly_sangha_puja_attendance.sql is existence-gated, so this idempotent patch carries the (puja, last-change) index to existing databases.
run_sql "attendance_live_version_index" "${DDL_BASE}/10_attendance/05_attendance_live_version_index_patch.sql"

echo ""
echo "--- Phase 11f: Organization re-parent approval + Patha Chakra membership — DDL (6 tables: organization_reparent_request, organization_reparent_step, patha_chakra_application, patha_chakra_application_member, patha_chakra_member, patha_chakra_history) ---"
run_ddl "organization_reparent_request" "organization_reparent_request" "${DDL_BASE}/02_organization/06_organization_reparent_request.sql"
run_ddl "organization_reparent_step"    "organization_reparent_step"    "${DDL_BASE}/02_organization/07_organization_reparent_step.sql"
# Idempotent patch (owner 2026-10-31): widens the existing organization_reparent_step CHECKs for the new SOURCE_PARENT_PRESIDENT step (step_role + step_order 1..4); the table DDL above is existence-gated.
# membership_status_change_request (Membership module) FKs user_account (Phase 10), so it is built here, after authentication, not in the Phase 7 membership block.
run_ddl "membership_status_change_request" "membership_status_change_request" "${DDL_BASE}/05_membership/21_membership_status_change_request.sql"
# Patha Chakra application / Parichalak approval / membership (owner 20-12-2026, ORG-BR-110..120): 4 tables + guards.
# They need organization, the foundation geography, sangha_sevi, parichaya_patra (guard), user_account and person.
run_ddl "patha_chakra_application"        "patha_chakra_application"        "${DDL_BASE}/02_organization/11_patha_chakra_application.sql"
run_ddl "patha_chakra_application_member" "patha_chakra_application_member" "${DDL_BASE}/02_organization/12_patha_chakra_application_member.sql"
run_ddl "patha_chakra_member"             "patha_chakra_member"             "${DDL_BASE}/02_organization/13_patha_chakra_member.sql"
run_ddl "patha_chakra_history"            "patha_chakra_history"            "${DDL_BASE}/02_organization/14_patha_chakra_history.sql"
run_sql "patha_chakra_guards" "${DDL_BASE}/02_organization/15_patha_chakra_guards.sql"

echo ""
echo "--- Phase 11g: Assets & Property — DDL (7 tables, Module #22, Tier 6: property, asset, custodianship, property_statutory_record, maintenance_record, property_document, asset_document) ---"
run_ddl "property"                  "property"                  "${DDL_BASE}/11_assets_property/01_property.sql"
run_ddl "asset"                     "asset"                     "${DDL_BASE}/11_assets_property/02_asset.sql"
run_ddl "custodianship"             "custodianship"             "${DDL_BASE}/11_assets_property/03_custodianship.sql"
run_ddl "property_statutory_record" "property_statutory_record" "${DDL_BASE}/11_assets_property/04_property_statutory_record.sql"
run_ddl "maintenance_record"        "maintenance_record"        "${DDL_BASE}/11_assets_property/05_maintenance_record.sql"
run_ddl "property_document"         "property_document"         "${DDL_BASE}/11_assets_property/06_property_document.sql"
run_ddl "asset_document"            "asset_document"            "${DDL_BASE}/11_assets_property/07_asset_document.sql"
run_sql "assets_property_guards" "${DDL_BASE}/11_assets_property/08_assets_property_guards.sql"
# Idempotent patch (2026-11-02, GDR-010 §2C owner rule): the single SQL definition of custodian-eligible (physical) org types + BEFORE INSERT/UPDATE trigger on nss.custodianship; CREATE TRIGGER does not scan existing rows.
run_sql "asset_custodian_org_type_function" "${DDL_BASE}/11_assets_property/09_asset_custodian_org_type_function.sql"
# Idempotent patch (2026-11-02, GDR-010 item 4): nullable belongs_to_organization_pk (FK + index) on property and asset for databases built before the column existed; no-op on fresh builds (01/02 DDL already carry it).
# Idempotent patch (2026-11-03, GDR-010 §2E): nullable acquisition_method_master_data_pk (FK + index) on property and asset for databases built before the column existed; no-op on fresh builds (01/02 DDL already carry it).
# Idempotent patch (2026-11-02, GDR-010): PROPERTY/ASSET id sequences + the 7 Assets & Property master categories/values (incl. ACQUISITION_METHOD and the DISPOSED/RETIRED end reasons); the Foundation seeds are existence-gated.
run_sql "assets_property reference data patch" "${SEED_BASE}/11_assets_property/01_assets_property_reference_data_patch.sql"
# Idempotent patch (2026-11-03, GDR-010 §2F): ENDs the still-ACTIVE custodianship of already DISPOSED properties / RETIRED assets (end reason DISPOSED / RETIRED, seeded by the reference data patch above, so it MUST run after it); no-op on fresh builds.
run_sql "assets_property_terminal_custody_patch" "${DDL_BASE}/11_assets_property/12_assets_property_terminal_custody_patch.sql"

echo ""
echo "--- Phase 11h: Live refresh — DDL (1 table: live_change_marker + idempotent change-marker triggers on the watched tables, owner decision 2026-11-03) ---"
run_ddl "live_change_marker" "live_change_marker" "${DDL_BASE}/12_live_refresh/01_live_change_marker.sql"

echo ""
echo "--- Phase 11h2: Programmes & Events — DDL (9 tables + event_attendance, BEFORE Finance; event_registration after the Finance tables) ---"
run_ddl "programme_type" "programme_type" "${DDL_BASE}/16_programmes_events/01_programme_type.sql"
run_ddl "event_location" "event_location" "${DDL_BASE}/16_programmes_events/02_event_location.sql"
run_ddl "event" "event" "${DDL_BASE}/16_programmes_events/03_event.sql"
run_ddl "event_participant_type" "event_participant_type" "${DDL_BASE}/16_programmes_events/04_event_participant_type.sql"
run_ddl "event_day" "event_day" "${DDL_BASE}/16_programmes_events/05_event_day.sql"
run_ddl "event_session" "event_session" "${DDL_BASE}/16_programmes_events/06_event_session.sql"
run_ddl "event_history" "event_history" "${DDL_BASE}/16_programmes_events/07_event_history.sql"
run_ddl "event_attendance_marker" "event_attendance_marker" "${DDL_BASE}/16_programmes_events/08_event_attendance_marker.sql"
run_ddl "event_notice_seen" "event_notice_seen" "${DDL_BASE}/16_programmes_events/09_event_notice_seen.sql"
run_ddl "event_attendance_response" "event_attendance_response" "${DDL_BASE}/16_programmes_events/10_event_attendance_response.sql"
run_ddl "event_attendance" "event_attendance" "${DDL_BASE}/10_attendance/06_event_attendance.sql"
run_sql "programmes_events_guards" "${DDL_BASE}/16_programmes_events/13_programmes_events_guards.sql"
# After the P&E guards: it reuses their nss.fn_event_day_matches_event().
run_sql "event_attendance_guard" "${DDL_BASE}/10_attendance/07_event_attendance_guard.sql"
run_sql "programmes_events reference data patch" "${SEED_BASE}/16_programmes_events/01_programmes_events_reference_data_patch.sql"

echo ""
echo "--- Phase 11h3: Governance meetings — DDL (6 tables, SOL-GOV-006; after Programmes & Events, BEFORE Finance) ---"
run_ddl "governance_meeting" "governance_meeting" "${DDL_BASE}/08_governance/14_governance_meeting.sql"
run_ddl "governance_meeting_body" "governance_meeting_body" "${DDL_BASE}/08_governance/15_governance_meeting_body.sql"
run_ddl "governance_meeting_attendance" "governance_meeting_attendance" "${DDL_BASE}/08_governance/16_governance_meeting_attendance.sql"
run_ddl "governance_meeting_decision" "governance_meeting_decision" "${DDL_BASE}/08_governance/17_governance_meeting_decision.sql"
run_ddl "governance_meeting_history" "governance_meeting_history" "${DDL_BASE}/08_governance/18_governance_meeting_history.sql"
run_ddl "governance_meeting_notice_seen" "governance_meeting_notice_seen" "${DDL_BASE}/08_governance/19_governance_meeting_notice_seen.sql"
run_sql "governance_meeting_guards" "${DDL_BASE}/08_governance/20_governance_meeting_guards.sql"
run_sql "governance meeting reference data patch" "${SEED_BASE}/08_governance/05_governance_meeting_reference_data_patch.sql"

echo ""
echo "--- Phase 11i: Finance — DDL (25 tables, Tier 12; the first: financial_year, financial_scope, fund_master, financial_transaction, financial_receipt, financial_payment, financial_transfer) ---"
run_ddl "financial_year" "financial_year" "${DDL_BASE}/14_finance/01_financial_year.sql"
run_ddl "financial_scope" "financial_scope" "${DDL_BASE}/14_finance/02_financial_scope.sql"
run_ddl "fund_master" "fund_master" "${DDL_BASE}/14_finance/03_fund_master.sql"
run_ddl "financial_account" "financial_account" "${DDL_BASE}/14_finance/04_financial_account.sql"
run_ddl "finance_head" "finance_head" "${DDL_BASE}/14_finance/05_finance_head.sql"
run_ddl "financial_transaction" "financial_transaction" "${DDL_BASE}/14_finance/06_financial_transaction.sql"
run_ddl "financial_receipt" "financial_receipt" "${DDL_BASE}/14_finance/07_financial_receipt.sql"
run_ddl "financial_payment" "financial_payment" "${DDL_BASE}/14_finance/08_financial_payment.sql"
run_ddl "financial_transfer" "financial_transfer" "${DDL_BASE}/14_finance/09_financial_transfer.sql"
run_ddl "upi_payment_request" "upi_payment_request" "${DDL_BASE}/14_finance/10_upi_payment_request.sql"
run_ddl "finance_gateway_event" "finance_gateway_event" "${DDL_BASE}/14_finance/11_finance_gateway_event.sql"
run_ddl "finance_disbursement_authority" "finance_disbursement_authority" "${DDL_BASE}/14_finance/13_finance_disbursement_authority.sql"
run_ddl "finance_transaction_bill" "finance_transaction_bill" "${DDL_BASE}/14_finance/16_finance_transaction_bill.sql"
run_ddl "finance_approval_step" "finance_approval_step" "${DDL_BASE}/14_finance/17_finance_approval_step.sql"
run_ddl "finance_approval_policy" "finance_approval_policy" "${DDL_BASE}/14_finance/18_finance_approval_policy.sql"
run_ddl "upi_payment_request_line" "upi_payment_request_line" "${DDL_BASE}/14_finance/19_upi_payment_request_line.sql"
run_ddl "finance_budget" "finance_budget" "${DDL_BASE}/14_finance/21_finance_budget.sql"
run_ddl "finance_budget_line" "finance_budget_line" "${DDL_BASE}/14_finance/22_finance_budget_line.sql"
run_ddl "finance_sinking_reimbursement" "finance_sinking_reimbursement" "${DDL_BASE}/14_finance/24_finance_sinking_reimbursement.sql"
run_ddl "finance_sinking_reimbursement_entry" "finance_sinking_reimbursement_entry" "${DDL_BASE}/14_finance/25_finance_sinking_reimbursement_entry.sql"
run_ddl "finance_year_closing" "finance_year_closing" "${DDL_BASE}/14_finance/26_finance_year_closing.sql"
run_ddl "finance_year_audit" "finance_year_audit" "${DDL_BASE}/14_finance/27_finance_year_audit.sql"
run_ddl "finance_transfer_approval_step" "finance_transfer_approval_step" "${DDL_BASE}/14_finance/28_finance_transfer_approval_step.sql"
run_ddl "finance_approval_rule" "finance_approval_rule" "${DDL_BASE}/14_finance/29_finance_approval_rule.sql"
run_ddl "finance_approval_rule_change" "finance_approval_rule_change" "${DDL_BASE}/14_finance/30_finance_approval_rule_change.sql"
run_sql "finance reference data patch" "${SEED_BASE}/12_finance/01_finance_reference_data_patch.sql"
# Kendra template finance heads (the 12 former fixed categories), THEN the structure patch that maps existing transactions onto them.
run_sql "finance head templates patch" "${SEED_BASE}/12_finance/02_finance_head_templates_patch.sql"
# Fixed amount / due period / part payment / applies-to-all-Sakhas columns on finance_head (owner decision 2026-11-15).
# Head flags AFTER the columns: pre-defined income heads skip approval; the member-reimbursement template.
run_sql "finance head approval flags patch" "${SEED_BASE}/12_finance/04_finance_head_approval_patch.sql"
# Bye-Law-permitted disbursement purposes (DISBURSEMENT_PURPOSE master_data) for the Kendra / Mahila disbursement authority.
run_sql "finance disbursement purpose patch" "${SEED_BASE}/12_finance/03_finance_disbursement_purpose_patch.sql"
run_sql "finance fund type code patch" "${SEED_BASE}/12_finance/05_fund_type_code_patch.sql"
run_sql "finance scope type code patch" "${SEED_BASE}/12_finance/06_scope_type_code_patch.sql"
run_sql "finance sinking reimbursement patch" "${SEED_BASE}/12_finance/07_sinking_reimbursement_patch.sql"
run_sql "finance approval rule seed" "${SEED_BASE}/12_finance/08_finance_approval_rule_seed.sql"
# Phase 11h2 (continued): the 12th Programmes & Events table, AFTER the Finance tables - a paid
# registration records the booked nss.financial_transaction that confirmed it.
run_ddl "event_registration" "event_registration" "${DDL_BASE}/16_programmes_events/12_event_registration.sql"
# Live-refresh triggers (Phase 11h): applied HERE, after the last watched table (the Finance tables) exists. The file skips
# tables that do not exist yet, so running it any earlier would leave the Finance tables without a trigger on a fresh build.
# Idempotent, runs EVERY deploy: the watched-table list may grow; must run after every table it names exists.
run_sql "live_change_triggers" "${DDL_BASE}/12_live_refresh/02_live_change_triggers.sql"

# Phase 11j: User Guide (3 tables, in-app help, owner request 2026-12-04).
# Same as 02_build.sh: DDL existence-gated, English content an idempotent run_sql patch.
echo "--- Phase 11j: User Guide (3 tables + English content) ---"
run_ddl "guide_topic" "guide_topic" "${DDL_BASE}/15_guide/01_guide_topic.sql"
run_ddl "guide_step" "guide_step" "${DDL_BASE}/15_guide/02_guide_step.sql"
run_ddl "guide_faq" "guide_faq" "${DDL_BASE}/15_guide/03_guide_faq.sql"
run_sql "guide content (en)" "${SEED_BASE}/15_guide/01_guide_content_en.sql"
run_sql "guide content (en) organizations" "${SEED_BASE}/15_guide/02_guide_content_en_organizations.sql"
run_sql "guide content (en) member profile" "${SEED_BASE}/15_guide/03_guide_content_en_member_profile.sql"
run_sql "guide content (en) member lookup" "${SEED_BASE}/15_guide/04_guide_content_en_member_lookup.sql"
run_sql "guide content (en) member family and applications" "${SEED_BASE}/15_guide/05_guide_content_en_member_family_apps.sql"
run_sql "guide content (en) admin accounts" "${SEED_BASE}/15_guide/06_guide_content_en_admin_accounts.sql"
run_sql "guide content (en) admin people a" "${SEED_BASE}/15_guide/07_guide_content_en_admin_people_a.sql"
run_sql "guide content (en) admin people b" "${SEED_BASE}/15_guide/08_guide_content_en_admin_people_b.sql"
run_sql "guide content (en) admin settings" "${SEED_BASE}/15_guide/09_guide_content_en_admin_settings.sql"
run_sql "guide content (en) governance" "${SEED_BASE}/15_guide/10_guide_content_en_governance.sql"
run_sql "guide content (en) correspondence" "${SEED_BASE}/15_guide/11_guide_content_en_correspondence.sql"
run_sql "guide content (en) attendance" "${SEED_BASE}/15_guide/12_guide_content_en_attendance.sql"
run_sql "guide content (en) assets" "${SEED_BASE}/15_guide/13_guide_content_en_assets.sql"
run_sql "guide content (en) finance a" "${SEED_BASE}/15_guide/14_guide_content_en_finance_a.sql"
run_sql "guide content (en) finance b" "${SEED_BASE}/15_guide/15_guide_content_en_finance_b.sql"
run_sql "guide content (en) audit" "${SEED_BASE}/15_guide/16_guide_content_en_audit.sql"
run_sql "guide content (en) dashboards" "${SEED_BASE}/15_guide/17_guide_content_en_dashboards.sql"

echo ""
echo "--- Phase 11k: Notice board (5 tables + guards + sequence, owner request 2026-12-21) ---"
run_ddl "notice" "notice" "${DDL_BASE}/17_notices/01_notice.sql"
run_ddl "notice_target" "notice_target" "${DDL_BASE}/17_notices/02_notice_target.sql"
run_ddl "notice_link" "notice_link" "${DDL_BASE}/17_notices/03_notice_link.sql"
run_ddl "notice_attachment" "notice_attachment" "${DDL_BASE}/17_notices/04_notice_attachment.sql"
run_ddl "notice_seen" "notice_seen" "${DDL_BASE}/17_notices/05_notice_seen.sql"
run_sql "notice_guards" "${DDL_BASE}/17_notices/06_notice_guards.sql"
run_sql "notice reference patch" "${SEED_BASE}/17_notices/01_notice_reference_patch.sql"

echo "--- Phase 11l: Settings (3 tables, owner decisions 2026-12-28 / 12-29) ---"
run_ddl "runtime_setting" "runtime_setting" "${DDL_BASE}/18_settings/01_runtime_setting.sql"
run_ddl "notification_preference" "notification_preference" "${DDL_BASE}/18_settings/02_notification_preference.sql"
run_ddl "notification_phone_channel" "notification_phone_channel" "${DDL_BASE}/18_settings/03_notification_phone_channel.sql"
run_ddl "email_outbox" "email_outbox" "${DDL_BASE}/18_settings/04_email_outbox.sql"

echo ""
echo "--- Phase 12: Grant nss_db_writer write access ---"
run_sql "create_writer_role" "${REPO_ROOT}/database/scripts/05_create_writer_role.sql"

echo ""
echo "--- Phase 13: Admin Bootstrap Seed ---"
# Gated by RUN_DB_BOOTSTRAP (normalised to RUN_BOOTSTRAP above). This is
# the ONLY step the flag controls: re-seeding the NSSAdmin account. Set
# RUN_DB_BOOTSTRAP=false (default) on routine deploys to leave the live
# admin account untouched; set it truthy only when you intend to (re)seed
# the admin. The script itself is NOT EXISTS-guarded, so even when it runs
# it will not overwrite an existing admin — the flag is a second, explicit
# safety gate on top of that.
if [ "${RUN_BOOTSTRAP}" = "1" ]; then
    echo "  RUN_DB_BOOTSTRAP truthy — running admin bootstrap"
    python3 "${REPO_ROOT}/scripts/bootstrap_admin.py" || echo "  [WARN] admin_bootstrap (may already exist)"
else
    echo "  [SKIP] admin bootstrap (RUN_DB_BOOTSTRAP not truthy — live admin account untouched)"
fi

echo ""
echo "--- Phase 13b: Geo Attribution Backfill (bulk-seeded rows -> P1) ---"
# Registration-Time Geography Creation (2026-10-21) added
# submitted_by_person_pk to city_village/postal_code/post_office
# (district is out of scope). The bulk-reference-seeded rows from
# Phase 2 have no submitter — backfill them to the NSS Admin's
# person_pk (P1) for attribution consistency. Runs unconditionally
# (not gated by RUN_DB_BOOTSTRAP): it only touches rows where
# submitted_by_person_pk IS NULL AND submitted_by_sangha_sevi_pk IS
# NULL, so it never overwrites a real submitter, and if P1 doesn't
# exist yet (RUN_DB_BOOTSTRAP left at its default false on this
# environment) the subquery returns NULL and the UPDATE is a
# harmless no-op — safe and idempotent either way.
if output=$(${PSQL} -c "
    UPDATE nss.city_village SET submitted_by_person_pk = (SELECT person_pk FROM nss.person WHERE person_id = 'P1') WHERE submitted_by_person_pk IS NULL AND submitted_by_sangha_sevi_pk IS NULL;
    UPDATE nss.postal_code SET submitted_by_person_pk = (SELECT person_pk FROM nss.person WHERE person_id = 'P1') WHERE submitted_by_person_pk IS NULL AND submitted_by_sangha_sevi_pk IS NULL;
    UPDATE nss.post_office SET submitted_by_person_pk = (SELECT person_pk FROM nss.person WHERE person_id = 'P1') WHERE submitted_by_person_pk IS NULL AND submitted_by_sangha_sevi_pk IS NULL;
" 2>&1); then
    echo "  [OK]   geo_attribution_backfill"
    echo "${output}" | sed 's/^/  /'
elif echo "${output}" | grep -qiE 'column .* does not exist'; then
    # Existing-table DDL change (submitted_by_person_pk) was skipped on an
    # already-bootstrapped city_village/postal_code/post_office — same
    # existence-gating caveat as every other existing-table column add.
    # Not fatal: SKIP, not FAIL, so this step never breaks a routine
    # Render redeploy.
    echo "  [SKIP] geo_attribution_backfill  (submitted_by_person_pk column absent — needs a full hard rebuild)"
    # Show the real psql error: the pattern above matches ANY 'column ... does
    # not exist', so without this the message can hide which column/table it is.
    echo "${output}" | sed 's/^/         /'
else
    echo "  [FAIL] geo_attribution_backfill"
    echo "${output}" | sed 's/^/         /'
    exit 1
fi

echo ""
echo "--- Phase 13c: Audit-actor foreign keys (*_by_sangha_sevi_pk -> sangha_sevi; idempotent, NOT VALID then VALIDATE) ---"
run_sql "audit_actor_fk_patch" "${DDL_BASE}/13_audit_actor_fk/01_audit_actor_fk_patch.sql"

echo ""
echo "--- Phase 14: Audit — DDL (1 table + trigger) ---"
run_ddl "system_event_log"  "system_event_log" "${DDL_BASE}/01_foundation/14_system_event_log.sql"
run_sql "audit_trigger"     "${DDL_BASE}/01_foundation/15_audit_trigger.sql"

echo ""
echo "=== Database bootstrap complete (Neon.dev) ==="
echo ""
echo "--- Tables: created / already present / altered by this run ---"
schema_snapshot_to "${SCHEMA_AFTER}"
schema_report "${SCHEMA_BEFORE}" "${SCHEMA_AFTER}"
echo ""
echo "=== Build finished ==="
