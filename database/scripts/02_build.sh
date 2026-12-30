#!/usr/bin/env bash
# =====================================================
# NSS ERP — Full Database Build
# =====================================================
#
# Executes all DDL and seed scripts in the frozen
# SOL-ARCH-011 phase order for currently implemented
# modules only.
#
# Authority: SOL-ARCH-010 (DDL Creation Order),
#            SOL-ARCH-011 (Bootstrap Architecture)
# Version: 2.17 — Phase 11h3 Governance meetings (SOL-GOV-006, FROZEN 14-12-2026): 6 tables + guards + the GM / GMD
#            number sequences, after Programmes & Events and before Finance; the two Advisory Board meeting tables leave
#            Programmes & Events (SOL-MOD21-006 §19); the budget / audit name their meeting + decision; 125 tables (2026-12-14).
# Version: 2.16 — Phase 11h2 Programmes & Events (Tier 8, SOL-MOD21-006): 11 P&E tables + Attendance's event_attendance
#            BEFORE Finance (financial_scope.event_pk points at nss.event) and event_registration AFTER it (it points
#            at nss.financial_transaction); + Phase 0 EVENT_* permissions patch; 121 tables (2026-12-12).
# Version: 2.15 — comment-only: Phase 11i is 25 tables and the total 108 (Phase 11j User Guide, 3 tables, included) (2026-12-12).
# Version: 2.14 — Phase 11i Finance (+ finance_sinking_reimbursement, finance_sinking_reimbursement_entry: the Sinking Fund reimbursement, FIN-BR-026) (2026-11-24).
# Version: 2.13 — Phase 11i Finance (18 tables, 97 total; + finance_budget, finance_budget_line: the Kendra annual budget, FIN-BR-041) (2026-11-22).
# Version: 2.12 — Phase 11i Finance (16 tables, 95 total; + upi_payment_request_line for paying several contributions at once) (2026-11-17).
# Version: 2.11 — Phase 11i Finance (15 tables, 94 total; + bills, approval step, approval policy; FINANCE_CONFIGURE) (2026-11-17).
# Version: 2.10 — Phase 11i Finance (12 tables, 91 total; + disbursement authority) + Phase 0 FINANCE_* permissions patch + Finance reference-data patch (2026-11-10).
# Version: 2.9  — Phase 11h live-refresh change marker (1 table, 79 total) (2026-11-03).
# Version: 2.8  — Phase 11g Assets & Property (7 tables, 78 total) + Phase 0 ASSET_VIEW/ASSET_MANAGE patch (2026-11-02).
# Version: 2.7  — header/phase audit (2026-11-01): 71 tables in 13 table-creating phases; every
#            idempotent patch file listed below; Phase 7b added to the phase list.
# Version: 2.6  — reinstate post_office (SOL-ARCH-010 Amendment,
#            2026-10-03: Member-Assisted Geographic Entry). A PIN
#            can hold many post offices; post_office is one of the
#            four member-writable geographic levels. Supersedes the
#            v2.5 retirement note below.
# Version: 2.5  — drop post_office (retired 2026-10-02:
#            Simplified Geography Model — district now lives on
#            city_village, not a separate office-grain table)
#
# Usage:
#   ./database/scripts/02_build.sh [DB_NAME] [DB_USER] [DB_HOST] [DB_PORT]
#
# Defaults:
#   DB_NAME  = nss_erp
#   DB_USER  = nss_db_owner
#   DB_HOST  = localhost
#   DB_PORT  = 5432
#
# Prerequisites:
#   - PostgreSQL running and accessible
#   - Database and roles created (see 00_create_database.sql)
#   - Extensions installed (see 01_extensions.sql)
#   - Role passwords set and api/.env generated (see 06_setup_env.sh)
#   - Run from the repository root directory
#
# Implemented phases:
#   Phase 0  — Bootstrap RBAC (3 tables + seed)
#   Phase 1  — Foundation DDL (14 tables: 02-13 + 16-17; system_event_log is
#              created separately in Phase 14)
#   Phase 2  — Foundation seed data (incl. ORGANIZATION_TYPE
#              category and unified STATUS category in master_data)
#   Phase 3  — Organization DDL (1 table + 4 triggers/functions)
#   Phase 4  — Organization seed data (+ Advisory Board organization patch)
#   Phase 5  — Person DDL (2 tables)
#   Phase 6  — Family DDL (6 tables)
#   Phase 7  — Membership DDL (16 tables + Sakha-only trigger, Local Sakha ID
#              allocator, home-affiliation guard)
#   Phase 7b — Deferred Foundation audit FKs (16_foundation_audit_fk.sql)
#   Phase 8  — Tier 4 Verification Seed Data (removed — no demo data)
#   Phase 9  — Grant nss_db_backend read-only access
#   Phase 10 — Authentication DDL (5 tables: user_account,
#              password_history, registration_claim, password_reset_token,
#              user_session)
#   Phase 11 — Administration DDL (2 tables)
#   Phase 11b— Governance DDL (10 tables: body_type_master,
#              position_master, body_master, body_member_assignment,
#              acting_position_assignment, election,
#              election_nomination, election_vote, election_result,
#              election_vote_participation) + ballot-immutability
#              triggers (11_governance_immutability.sql) + seat-count
#              triggers (12_governance_seat_limits.sql)
#   Phase 11c— Governance Seed Data (body_type_master, position_master,
#              body_master + Sakha Asana governing-body patch)
#   Phase 11d— Correspondence DDL (5 tables: correspondence,
#              correspondence_document, correspondence_finance_reference,
#              correspondence_sequence_counter, correspondence_approval_step —
#              Tier 6, Administration-owned; moved from Tier 5,
#              owner-confirmed 2026-10-16)
#   Phase 11e— Attendance DDL (4 tables: weekly_sangha_puja,
#              weekly_sangha_puja_attendance, attendance_exception,
#              attendance_review — Tier 6, owner-confirmed 2026-10-27)
#   Phase 11f— Organization re-parent approval DDL (2 tables:
#              organization_reparent_request, organization_reparent_step —
#              Sakha re-parenting approval chain, owner rule 2026-10-30) and
#              Patha Chakra application / membership (4 tables:
#              patha_chakra_application, patha_chakra_application_member,
#              patha_chakra_member, patha_chakra_history + guards — owner 2026-12-20)
#   Phase 11g— Assets & Property DDL (7 tables: property, asset, custodianship,
#              property_statutory_record, maintenance_record, property_document,
#              asset_document — Module #22, Tier 6) + lifecycle/history guard
#              triggers + reference-data patch (GDR-010)
#   Phase 11h— Live refresh DDL (1 table: live_change_marker + sequence live_change_seq;
#              idempotent statement-level triggers on the watched tables)
#   Phase 11h2— Programmes & Events DDL (Tier 8; 10 tables: programme_type, event_location, event,
#              event_participant_type, event_day, event_session, event_history, event_attendance_marker,
#              event_notice_seen, event_attendance_response) + Attendance's
#              event_attendance + guard triggers + reference data; event_registration (the 11th P&E
#              table) runs at the end of Phase 11i, after the Finance tables it points at
#   Phase 11h3— Governance meetings DDL (6 tables: governance_meeting, governance_meeting_body,
#              governance_meeting_attendance, governance_meeting_decision, governance_meeting_history,
#              governance_meeting_notice_seen) + guard triggers + GM / GMD number sequences
#   Phase 11i— Finance DDL (25 tables, listed in ddl/14_finance/README.md; the first: financial_year, financial_scope, fund_master, financial_account,
#              finance_head, financial_transaction, financial_receipt, financial_payment, financial_transfer,
#              upi_payment_request, finance_gateway_event — Module Finance, Tier 12)
#   Phase 11j— User Guide DDL (3 tables: guide_topic, guide_step, guide_faq) + English content
#   Phase 12 — Grant nss_db_writer write access (Tier 5)
#   Phase 13 — Admin bootstrap seed (NSS Admin superuser)
#   Phase 13b— Geo attribution backfill (city_village/postal_code/
#              post_office submitted_by_person_pk -> P1, for rows the
#              Phase 2 bulk seed left unattributed; must run after
#              Phase 13 since P1's person_pk doesn't exist before it)
#   Phase 14 — Audit DDL (system_event_log table + DB trigger)
#   Phase 15 — (OPTIONAL, local dev only) demo/test seed, run only when
#              RUN_DEMO_SEED is truthy and database/seed/demo/nss_demo_seed.sql
#              exists (gitignored; never on Render)
#
# Idempotent patch files (run every build via run_sql / Invoke-Sql; NOT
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
#   Phase 0   seed/00_bootstrap/08_finance_permissions_patch.sql
#             seed/00_bootstrap/09_finance_configure_permission_patch.sql (FINANCE_CONFIGURE)
#             seed/00_bootstrap/10_sakha_treasurer_role_patch.sql (NSS_ERP_SAKHA_TREASURER: view + record, held by the seated Treasurer)
#             seed/00_bootstrap/11_finance_admin_roles_patch.sql (NSS_ERP_SAKHA_FINANCE_ADMIN / NSS_ERP_KENDRA_FINANCE_ADMIN: assigned, set up scopes and funds)
#             seed/00_bootstrap/13_event_permissions_patch.sql (EVENT_VIEW / EVENT_MANAGE / EVENT_CONFIGURE + 20 grants)
#   Phase 11h2 ddl/16_programmes_events/13_programmes_events_guards.sql
#             ddl/10_attendance/07_event_attendance_guard.sql
#             seed/16_programmes_events/01_programmes_events_reference_data_patch.sql (EVT/VEN ids, participant types, programme types)
#   Phase 11h3 ddl/08_governance/20_governance_meeting_guards.sql
#             seed/08_governance/05_governance_meeting_reference_data_patch.sql (GM / GMD ids)
#   Phase 11i seed/12_finance/01_finance_reference_data_patch.sql
#             seed/12_finance/02_finance_head_templates_patch.sql
#             seed/12_finance/04_finance_head_approval_patch.sql (pre-defined income heads skip approval; MEMBER_REIMBURSEMENT)
#             seed/12_finance/05_fund_type_code_patch.sql (master category FUND_TYPE_CODE: the short code of each fund type, e.g. GEN, SINK)
#             seed/12_finance/06_scope_type_code_patch.sql (master category SCOPE_TYPE_CODE: the short code of each scope type, e.g. ORG, EVT)
#   Phase 13c ddl/13_audit_actor_fk/01_audit_actor_fk_patch.sql (FK on every *_by_sangha_sevi_pk, NOT VALID then VALIDATE)
# Table count: 125 (3+14+1+2+6+16+5+2+10+5+4+3+7+1+11+6+25+3+1 = Phases 0,1,3,5,6,7,10,11,11b,11d,11e,11f,11g,11h,11h2 (10 P&E incl. event_registration + event_attendance),11h3,11i,11j,14).
#
# NOT executed:
#   - database/seed/03_person/ (no seed data — Person data lives in
#     Foundation master_data; the superseded 01_person_master_tables.sql
#     DDL/seed were removed 2026-10-01, dead code with zero references)
# =====================================================

set -euo pipefail

DB_NAME="${1:-nss_erp}"
DB_USER="${2:-nss_db_owner}"
DB_HOST="${3:-localhost}"
DB_PORT="${4:-5432}"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"
DDL_BASE="${REPO_ROOT}/database/ddl"
SEED_BASE="${REPO_ROOT}/database/seed"

# -------------------------------------------------
# Install Python dependencies
# -------------------------------------------------
# PYTHON picks the interpreter for the dependency install AND the admin
# bootstrap (default: whatever `python3` is first on PATH). Set it when that is
# not the Python the app/tests run under, e.g.
#   PYTHON=/opt/homebrew/bin/python3.15 PIP_BREAK_SYSTEM_PACKAGES=1 ./02_build.sh
# (Homebrew Pythons are PEP 668 "externally managed"; pip reads
# PIP_BREAK_SYSTEM_PACKAGES itself.)
PYTHON="${PYTHON:-python3}"
echo "=== Installing Python dependencies (${PYTHON}) ==="
"${PYTHON}" -m pip install -r "${REPO_ROOT}/requirements.txt"
echo ""

# Prompt for password once; export so all psql calls reuse it.
if [ -z "${PGPASSWORD:-}" ]; then
    # Typing is hidden by default; SHOW_DB_PASSWORD=1 shows it (to see what you type; keep it off on a shared screen).
    case "$(printf '%s' "${SHOW_DB_PASSWORD:-}" | tr '[:upper:]' '[:lower:]')" in
        1|true|yes|on) read -rp "Password for ${DB_USER}@${DB_HOST}:${DB_PORT}/${DB_NAME} (visible): " PGPASSWORD ;;
        *) read -rsp "Password for ${DB_USER}@${DB_HOST}:${DB_PORT}/${DB_NAME}: " PGPASSWORD
           echo "" ;;
    esac
    export PGPASSWORD
fi

PSQL="psql -h ${DB_HOST} -p ${DB_PORT} -U ${DB_USER} -d ${DB_NAME} -v ON_ERROR_STOP=1"

# -- colours -----------------------------------------------
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m'

total=0
failed=0
skipped=0

# The build summary reports which tables this run created / skipped / altered: compare the schema before and after (schema_report.sh).
# shellcheck source=schema_report.sh
. "${SCRIPT_DIR}/schema_report.sh"
SCHEMA_BEFORE="$(mktemp)"; SCHEMA_AFTER="$(mktemp)"
trap 'rm -f "${SCHEMA_BEFORE}" "${SCHEMA_AFTER}"' EXIT
schema_snapshot_to "${SCHEMA_BEFORE}"

run_sql() {
    local label="$1"
    local file="$2"
    local output
    total=$((total + 1))
    if output=$(${PSQL} -f "${file}" 2>&1); then
        echo -e "  ${GREEN}[OK]${NC}   ${label}"
    else
        # Check for idempotent-safe errors (table/index already exists,
        # duplicate seed rows).  These are expected on re-runs and should
        # not abort the build.
        if echo "${output}" | grep -qiE 'already exists|duplicate key value violates unique constraint'; then
            echo -e "  ${YELLOW}[SKIP]${NC} ${label}  (already exists)"
            skipped=$((skipped + 1))
        else
            echo -e "  ${RED}[FAIL]${NC} ${label}"
            echo -e "  ${RED}Error:${NC}"
            echo "${output}" | sed 's/^/         /'
            failed=$((failed + 1))
            echo -e "  ${RED}Aborting — fix the above error before continuing.${NC}"
            exit 1
        fi
    fi
}

# ── Existence-gated table creation / seeding ────────────────
# Same deterministic model as render_build.sh (Version 3.0,
# 2026-10-05): "only genuinely new tables are ever created or
# seeded; a table that already exists is never dropped,
# re-created, or re-seeded, so its local data is never touched."
#
# PREEXISTING_LIST is a space-delimited list of table names that
# were already present at the START of this run (bash 3.2 —
# Apple's stock /bin/bash — has no associative arrays, so this
# avoids `declare -A`, which fails with "invalid option" there).
# A pre-existing table has its DDL AND its seed skipped. A table
# absent at start is created, then seeded exactly once.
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
#
# CAVEAT — existence-gating is per-TABLE, not per-COLUMN or
# per-CONSTRAINT. If the table is already present its DDL is skipped
# wholesale; there is no "the DDL file changed, re-apply it" detection.
# So editing a column or a CHECK in an existing table's DDL has NO
# effect on a re-run of this script — the live table keeps its old
# shape indefinitely. Only a hard rebuild (01_drop.sh / DROP SCHEMA nss
# CASCADE, then this script) picks such a change up. Same behaviour as
# render_build.sh; see the long caveat block there and
# docs/03_Solution/architecture/GETTING_STARTED.md §7a-2 "Incremental
# Rebuild is NOT enough".
#
# Known instances as of 2026-10-09:
#   - 08_governance/06_election.sql — new election_type column +
#     chk_election_type + chk_election_nomination_mode_no_voting. The
#     API SELECTs and INSERTs election_type, so an existing database
#     that skips this DDL fails every election endpoint with
#     'column "election_type" does not exist'. Hard rebuild required.
#   - 07_administration/02_admin_scope.sql — widened
#     chk_admin_scope_org_consistency.
# Added 2026-10-21:
#   - 08_governance/01_body_type_master.sql — new max_members column +
#     chk_body_type_master_max_members. An existing database that
#     skips this DDL never gets the column, so the seat-count
#     backstop triggers (12_governance_seat_limits.sql) always treat
#     every body type as uncapped at the DB level (max_members reads
#     NULL) until a hard rebuild. The API-layer _COMPOSITION_RULES
#     checks are unaffected either way. Hard rebuild required.
#   - 01_foundation/11_city_village.sql, 12_postal_code.sql,
#     13_post_office.sql — new submitted_by_person_pk column (+ its
#     Phase 7b FK to nss.person, Registration-Time Geography Creation).
#     An existing database that skips this DDL never gets the column.
#     Unlike the max_members case above, this is NOT a silent no-op:
#     api/routers/registration.py now always calls resolve_or_create_*
#     with pending_submitter_person_pk set, and the SQL INSERT built
#     when that's non-None names the column explicitly — so on an
#     un-rebuilt DB, every self-registration that creates a genuinely
#     new city_village/postal_code/post_office row 500s with "column
#     submitted_by_person_pk does not exist" (mirrors the election_type
#     case). Hard rebuild required.
run_ddl() {
    local label="$1" table="$2" file="$3"
    echo -e "  ${CYAN}[CHECK]${NC} ${label}  (nss.${table}) ..."
    if table_exists "${table}"; then
        mark_preexisting "${table}"
        total=$((total + 1))
        skipped=$((skipped + 1))
        echo -e "  ${YELLOW}[EXISTS]${NC} ${label}  (nss.${table} already present — DDL + seed skipped, local data preserved)"
        return 0
    fi
    echo -e "  ${GREEN}[NEW]${NC}  ${label}  (nss.${table} absent — creating)"
    run_sql "${label}" "${file}"
}

# Seed a table ONLY if it was newly created in this run.
#   run_seed <label> <target_table> <seed_file>
run_seed() {
    local label="$1" table="$2" file="$3"
    if is_preexisting "${table}"; then
        total=$((total + 1))
        skipped=$((skipped + 1))
        echo -e "  ${YELLOW}[SKIP]${NC} ${label}  (nss.${table} pre-existed — seed skipped, local data preserved)"
        return 0
    fi
    run_sql "${label}" "${file}"
}

echo ""
echo -e "${CYAN}=============================================${NC}"
echo -e "${CYAN}  NSS ERP — Full Database Build${NC}"
echo -e "${CYAN}=============================================${NC}"
echo "  Database: ${DB_NAME}"
echo "  User:     ${DB_USER}"
echo "  Host:     ${DB_HOST}:${DB_PORT}"
echo -e "${CYAN}=============================================${NC}"
echo ""

# -------------------------------------------------
# Phase 0: Bootstrap RBAC (SOL-ARCH-011 §4)
# -------------------------------------------------
echo -e "${CYAN}[Phase 0] Bootstrap RBAC — DDL${NC}"
run_ddl "role_master"       "role_master"       "${DDL_BASE}/00_bootstrap/01_role_master.sql"
run_ddl "permission_master" "permission_master" "${DDL_BASE}/00_bootstrap/02_permission_master.sql"
run_ddl "role_permission"   "role_permission"   "${DDL_BASE}/00_bootstrap/03_role_permission.sql"
echo ""

echo -e "${CYAN}[Phase 0] Bootstrap RBAC — Seed${NC}"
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
# Idempotent patch (2026-11-10, Finance Tier 12, PROPOSED grants - owner to confirm): FINANCE_VIEW / FINANCE_MANAGE / FINANCE_APPROVE permissions + 14 grants.
run_sql "finance permissions patch" "${SEED_BASE}/00_bootstrap/08_finance_permissions_patch.sql"
run_sql "finance configure permission patch" "${SEED_BASE}/00_bootstrap/09_finance_configure_permission_patch.sql"
run_sql "sakha treasurer role patch" "${SEED_BASE}/00_bootstrap/10_sakha_treasurer_role_patch.sql"
run_sql "finance admin roles patch" "${SEED_BASE}/00_bootstrap/11_finance_admin_roles_patch.sql"
run_sql "finance permissions revoke patch" "${SEED_BASE}/00_bootstrap/12_finance_permissions_revoke_patch.sql"
# Idempotent patch (2026-12-12, Programmes & Events, SOL-MOD21-006 §3): EVENT_VIEW / EVENT_MANAGE / EVENT_CONFIGURE + 20 grants.
run_sql "event permissions patch" "${SEED_BASE}/00_bootstrap/13_event_permissions_patch.sql"
run_sql "notice permissions patch" "${SEED_BASE}/00_bootstrap/14_notice_permissions_patch.sql"
echo ""

# -------------------------------------------------
# Phase 1: Foundation DDL (14 tables, Depths 0–3)
# Note: festival_master/festival_calendar_date (16/17)
#       are file-numbered after system_event_log/
#       audit_trigger (14/15) but are created here, in
#       Phase 1, so the Phase 14 audit trigger (which
#       enumerates pg_tables at execution time) still
#       attaches to them.
# -------------------------------------------------
echo -e "${CYAN}[Phase 1] Foundation — DDL (14 tables)${NC}"
FOUNDATION_DDL=(
    "master_category|02_master_category.sql"
    "system_setting|03_system_setting.sql"
    "id_sequence_master|04_id_sequence_master.sql"
    "country|05_country.sql"
    "document_master|06_document_master.sql"
    "field_change_log|07_field_change_log.sql"
    "master_data|08_master_data.sql"
    "state|09_state.sql"
    "district|10_district.sql"
    "postal_code|12_postal_code.sql"
    "post_office|13_post_office.sql"
    "city_village|11_city_village.sql"
    "festival_master|16_festival_master.sql"
    "festival_calendar_date|17_festival_calendar_date.sql"
)
for entry in "${FOUNDATION_DDL[@]}"; do
    label="${entry%%|*}"
    file="${entry##*|}"
    run_ddl "${label}" "${label}" "${DDL_BASE}/01_foundation/${file}"
done
echo ""

# -------------------------------------------------
# Phase 2: Foundation Seed Data
# (includes ORGANIZATION_TYPE + unified STATUS
#  categories and values in master_data)
# -------------------------------------------------
echo -e "${CYAN}[Phase 2] Foundation — Seed Data${NC}"
FOUNDATION_SEED=(
    "master_category (seed)|master_category|01_master_category.sql"
    "master_data (seed)|master_data|02_master_data.sql"
    "id_sequence_master (seed)|id_sequence_master|03_id_sequence_master.sql"
    "country (seed)|country|04_country.sql"
    "state (seed)|state|05_state.sql"
    "district (seed)|district|06_district.sql"
    "system_setting (seed)|system_setting|07_system_setting.sql"
    "postal_code (seed)|postal_code|08_postal_code.sql"
    "postal_code bulk (seed)|postal_code|08b_postal_code_bulk.sql"
    "post_office bulk (seed)|post_office|08c_post_office_bulk.sql"
    "festival_calendar (seed)|festival_calendar_date|10_festival_calendar.sql"
    "city_village (seed)|city_village|11_city_village.sql"
    "city_village urban recovery (seed)|city_village|11b_city_village_urban_recovery.sql"
)
for entry in "${FOUNDATION_SEED[@]}"; do
    label="$(echo "${entry}" | cut -d'|' -f1)"
    table="$(echo "${entry}" | cut -d'|' -f2)"
    file="$(echo "${entry}" | cut -d'|' -f3)"
    run_seed "${label}" "${table}" "${SEED_BASE}/01_foundation/${file}"
done
echo ""

# -------------------------------------------------
# Phase 3: Organization DDL (1 table, Depth 1)
# Note: organization_type_master and
#       organization_status_master are retired —
#       type/status now use Foundation master_data.
# -------------------------------------------------
echo -e "${CYAN}[Phase 3] Organization — DDL (1 table + address-restriction trigger + Kumari/Sevak one-per-Sakha trigger + organization singleton trigger)${NC}"
run_ddl "organization"               "organization" "${DDL_BASE}/02_organization/03_organization.sql"
run_sql "organization_address_restriction_trigger" "${DDL_BASE}/02_organization/04_organization_address_restriction_trigger.sql"
run_sql "organization_kumari_sevak_uniqueness_trigger" "${DDL_BASE}/02_organization/05_organization_kumari_sevak_uniqueness_trigger.sql"
run_sql "organization_singleton_trigger" "${DDL_BASE}/02_organization/08_organization_singleton_trigger.sql"
# Idempotent patch (owner 2026-10-31): the single SQL definition of Sakha-like org types (SAKHA_SANGHA + SAKHA_ASANA); the MBR-038A membership triggers and the Advisory Board one-seat-per-Sakha trigger call it, so it must exist before them.
run_sql "sakha_like_org_type_function" "${DDL_BASE}/02_organization/10_sakha_like_org_type_function.sql"
echo ""

# -------------------------------------------------
# Phase 4: Organization Seed Data
# -------------------------------------------------
echo -e "${CYAN}[Phase 4] Organization — Seed Data${NC}"
run_seed "organization (seed)"               "organization"       "${SEED_BASE}/02_organization/03_organization.sql"
run_seed "sakha postal codes (seed)"         "postal_code"        "${SEED_BASE}/01_foundation/09_sakha_postal_codes.sql"
run_seed "sakha branches (seed)"             "organization"       "${SEED_BASE}/02_organization/05_sakha_branches.sql"
run_seed "id_sequence_master (org sync)"     "id_sequence_master" "${SEED_BASE}/02_organization/06_id_sequence_org_sync.sql"
# Idempotent patch: the ORGANIZATION_TYPE value ADVISORY_BOARD + the singleton 'Advisory Board'
# organization (owner decision 2026-10-30). Existence-gated seeds above never reach existing DBs.
run_sql "advisory_board organization patch"  "${SEED_BASE}/02_organization/07_advisory_board_organization_patch.sql"
echo ""

# -------------------------------------------------
# Phase 5: Person DDL (2 tables, Depths 2–3)
# Note: the superseded 01_person_master_tables.sql
#       DDL/seed were removed 2026-10-01 — dead code,
#       zero references. gender/marital_status/address_type
#       data lives in Foundation master_data seed.
# -------------------------------------------------
echo -e "${CYAN}[Phase 5] Person — DDL (2 tables)${NC}"
run_ddl "person"         "person"         "${DDL_BASE}/03_person/02_person.sql"
run_ddl "person_address" "person_address" "${DDL_BASE}/03_person/03_person_address.sql"
echo ""

# -------------------------------------------------
# Phase 6: Family DDL (6 tables, Depths 2–3)
# Note: family_link stores only direct PARENT_OF/
#       SPOUSE_OF edges; every other relationship
#       label is computed dynamically (BFS traversal
#       in api/services/family_graph.py), not stored.
# -------------------------------------------------
echo -e "${CYAN}[Phase 6] Family — DDL (6 tables + move-transition guard)${NC}"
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

# -------------------------------------------------
# Phase 7: Membership DDL (16 tables, Depths 2–4)
# Note: sangha_sevi must be created first — all
#       other membership tables depend on it.
# -------------------------------------------------
echo -e "${CYAN}[Phase 7] Membership — DDL (16 tables + Sakha-only trigger)${NC}"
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

# -------------------------------------------------
# Phase 7b: Deferred Foundation Audit FKs
# Wires the real FK constraints on district/postal_code/
# post_office/city_village's submitted_by/reviewed_by
# columns to sangha_sevi, now that sangha_sevi exists.
# Not a migration — runs every full rebuild against four
# brand-new, empty tables (see file header for the
# circular-dependency rationale).
# -------------------------------------------------
echo -e "${CYAN}[Phase 7b] Deferred Foundation Audit FKs${NC}"
run_sql "foundation_audit_fk" "${DDL_BASE}/05_membership/16_foundation_audit_fk.sql"
echo ""

# -------------------------------------------------
# Phase 8: Tier 4 Verification Seed Data
# Order: Organization → Person → Family → Membership
# (dependency chain respected)
# Phase 8: (Tier 4 test seeds removed — no demo data)
# -------------------------------------------------
echo ""

# -------------------------------------------------
# Phase 9: Grant nss_db_backend read-only access
# Must run AFTER all DDL so GRANT SELECT ON ALL
# TABLES covers every table just created.
# -------------------------------------------------
echo -e "${CYAN}[Phase 9] Grant nss_db_backend read-only access${NC}"
run_sql "grant_backend" "${SCRIPT_DIR}/04_grant_backend.sql"
echo ""

# -------------------------------------------------
# Phase 10: Authentication DDL (5 tables, Depths 3–5)
# user_account FK → person (Depth 3)
# password_history FK → user_account (Depth 4)
# registration_claim FK → user_account, person, organization, master_data (Depth 5)
# password_reset_token FK → user_account (Depth 4)
# user_session FK → user_account (Depth 4)
# -------------------------------------------------
echo -e "${CYAN}[Phase 10] Authentication — DDL (7 tables)${NC}"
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

# -------------------------------------------------
# Phase 11: Administration DDL (2 tables, Depths 4–5)
# user_role FK → user_account + role_master (Depth 4)
# admin_scope FK → user_role + organization (Depth 5)
# -------------------------------------------------
echo -e "${CYAN}[Phase 11] Administration — DDL (2 tables)${NC}"
run_ddl "user_role"    "user_role"   "${DDL_BASE}/07_administration/01_user_role.sql"
run_ddl "admin_scope"  "admin_scope" "${DDL_BASE}/07_administration/02_admin_scope.sql"
echo ""

# -------------------------------------------------
# Phase 11b: Governance DDL (10 tables, Tier 6, Depths 0–6)
# Unified Body Governance Model (GOV-BR-004).
# Depends only on body_type_master/position_master (Depth 0),
# organization, person, sangha_sevi — all created in earlier
# phases — so it slots in after Administration and before the
# writer grant, letting Phase 12 GRANT ON ALL TABLES and
# Phase 14 attach the audit trigger to these tables too.
#   body_type_master, position_master       (Depth 0)
#   body_master                              (Depth 4)
#   body_member_assignment,
#   acting_position_assignment, election     (Depth 5)
#   election_nomination, election_vote,
#   election_result                          (Depth 6)
# -------------------------------------------------
echo -e "${CYAN}[Phase 11b] Governance — DDL (10 tables + ballot immutability + seat-count limits)${NC}"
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
# Ballot immutability: function + BEFORE UPDATE triggers on
# election_vote and election_vote_participation. Not a table —
# run_sql (CREATE OR REPLACE / DROP..CREATE TRIGGER are idempotent).
run_sql "governance_immutability"    "${DDL_BASE}/08_governance/11_governance_immutability.sql"
# Seat-count backstop: two functions + BEFORE INSERT OR UPDATE
# triggers on body_member_assignment (flat per-body cap +
# Advisory Board one-seat-per-Sakha). Not a table — run_sql, same
# as governance_immutability above. NOTE: the companion
# body_type_master.max_members column (01_body_type_master.sql)
# and its seed UPDATE (seed/08_governance/01_body_type_master.sql)
# are existence-gated by run_ddl/run_seed above and will NOT reach
# an already-bootstrapped nss.body_type_master without a full hard
# rebuild — see the CAVEAT above run_ddl().
run_sql "governance_seat_limits"     "${DDL_BASE}/08_governance/12_governance_seat_limits.sql"
# Re-file index: 07_election_nomination.sql is existence-gated, so its
# changed uq_election_nomination_active_candidate (live nominations only)
# never reaches an existing database. This idempotent patch does.
run_sql "governance_nomination_refile_index" "${DDL_BASE}/08_governance/13_governance_nomination_refile_index.sql"
echo ""

# -------------------------------------------------
# Phase 11c: Governance — Seed Data
# Starter catalogues for the two Depth-0 masters (body_type_master,
# position_master), plus the 3 NSS-wide singleton body_master rows
# (Kendra Governing Body, Advisory Board, central Mahila Parichalana
# Mandali) that are auto-created here rather than through the Add Body
# UI — only seeded if the table was newly created above, same
# existence-gated pattern as every other seed in this script.
# -------------------------------------------------
echo -e "${CYAN}[Phase 11c] Governance — Seed Data${NC}"
run_seed "body_type_master (seed)" "body_type_master" "${SEED_BASE}/08_governance/01_body_type_master.sql"
run_seed "position_master (seed)"  "position_master"  "${SEED_BASE}/08_governance/02_position_master.sql"
run_seed "body_master (seed)"      "body_master"       "${SEED_BASE}/08_governance/03_body_master.sql"
# Idempotent patch: a Sakha Asana has its own Governing Body shell like a Sakha Sangha (owner 2026-10-30); the seed above covers SAKHA_SANGHA only and is existence-gated.
run_sql "sakha_asana governing body patch" "${SEED_BASE}/08_governance/04_sakha_asana_governing_body_patch.sql"
echo ""

# -------------------------------------------------
# Phase 11d: Correspondence DDL (5 tables, Tier 6, Depths 1-5)
# correspondence FK -> person, organization, master_data (Depth 4)
# correspondence_document FK -> correspondence, document_master (Depth 5)
# correspondence_finance_reference FK -> correspondence only in Pass 1;
#   financial_transaction FK deferred to Pass 2 (Finance/Tier 12 not
#   yet built) per SOL-ADMIN-009 §6.8/§7.2.
# correspondence_sequence_counter FK -> organization only (Depth 1);
#   backs api/helpers.py::next_correspondence_reference_number()
#   (CORR-EXT-001).
# correspondence_approval_step FK -> correspondence, person,
#   position_master, organization (Depth 5) — additive Sakha-President
#   ->Kendra-office-bearer approval-chain overlay for the member
#   dashboard's "Send Application" feature (owner request, 2026-10-21);
#   placed last so it can FK to position_master from Phase 11b/11c.
# Administration-owned capability; moved from Tier 5 to Tier 6
# (owner-confirmed 2026-10-16) since Tier 5 (v0.11.0) already shipped
# without it. Placed after Governance so Phase 12's writer grant and
# Phase 14's audit trigger both cover these tables too.
# -------------------------------------------------
echo -e "${CYAN}[Phase 11d] Correspondence — DDL (5 tables)${NC}"
run_ddl "correspondence"                   "correspondence"                   "${DDL_BASE}/09_correspondence/01_correspondence.sql"
run_ddl "correspondence_document"          "correspondence_document"          "${DDL_BASE}/09_correspondence/02_correspondence_document.sql"
run_ddl "correspondence_finance_reference" "correspondence_finance_reference" "${DDL_BASE}/09_correspondence/03_correspondence_finance_reference.sql"
run_ddl "correspondence_sequence_counter"  "correspondence_sequence_counter"  "${DDL_BASE}/09_correspondence/04_correspondence_sequence_counter.sql"
run_ddl "correspondence_approval_step"     "correspondence_approval_step"     "${DDL_BASE}/09_correspondence/05_correspondence_approval_step.sql"
echo ""

# -------------------------------------------------
# Phase 11e: Attendance DDL (4 tables, Tier 6, owner-confirmed 2026-10-27)
# weekly_sangha_puja FK -> organization (Depth 1)
# weekly_sangha_puja_attendance FK -> weekly_sangha_puja, sangha_sevi,
#   master_data (ATTENDANCE_STATUS, seeded in Foundation/Phase 1),
#   organization (Depth 2)
# attendance_exception FK -> sangha_sevi, master_data
#   (ATTENDANCE_EXCEPTION_TYPE) (Depth 2)
# attendance_review FK -> sangha_sevi, organization, master_data
#   (ATTENDANCE_REVIEW_STATUS) (Depth 3)
# Placed after Governance/Correspondence so Phase 12's writer grant and
# Phase 14's audit trigger both cover these tables too, same reasoning
# as Phase 11b/11d.
# -------------------------------------------------
echo -e "${CYAN}[Phase 11e] Attendance — DDL (4 tables)${NC}"
run_ddl "weekly_sangha_puja"            "weekly_sangha_puja"            "${DDL_BASE}/10_attendance/01_weekly_sangha_puja.sql"
run_ddl "weekly_sangha_puja_attendance" "weekly_sangha_puja_attendance" "${DDL_BASE}/10_attendance/02_weekly_sangha_puja_attendance.sql"
run_ddl "attendance_exception"          "attendance_exception"          "${DDL_BASE}/10_attendance/03_attendance_exception.sql"
run_ddl "attendance_review"             "attendance_review"             "${DDL_BASE}/10_attendance/04_attendance_review.sql"
# Live-register index (owner 2026-10-31): 02_weekly_sangha_puja_attendance.sql is existence-gated, so this idempotent patch carries the (puja, last-change) index to existing databases.
run_sql "attendance_live_version_index" "${DDL_BASE}/10_attendance/05_attendance_live_version_index_patch.sql"
echo ""

# -------------------------------------------------
# Phase 11f: Organization re-parent approval DDL (2 tables, owner rule
# 2026-10-30): re-parenting a Sakha needs the Sakha President -> leaving Anchalika/Zilla
# President -> destination Anchalika/Zilla President -> Kendra President chain unless a Kendra
# Governing Body member does it directly.
# organization_reparent_request FK -> organization, user_account, person,
#   sangha_sevi (Depth 2)
# organization_reparent_step FK -> organization_reparent_request,
#   body_master, position_master, organization, person (Depth 3)
# File numbers 06/07 live in ddl/02_organization/, but the tables run here
# (not in Phase 3) because they need user_account/person/sangha_sevi and
# Governance's body_master/position_master. Placed before Phase 12/14 so
# the writer grant and audit trigger cover them, same as Phase 11b/11d/11e.
# -------------------------------------------------
echo -e "${CYAN}[Phase 11f] Organization re-parent approval + Patha Chakra membership — DDL (6 tables)${NC}"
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
# backstops) so it is run_sql, not run_ddl. 01_assets_property_reference_data_
# patch.sql carries the id_sequence_master (PROPERTY, ASSET), master_category
# and master_data rows to existing databases (the Foundation seeds are
# existence-gated). Placed after Organization/Foundation/Governance and
# before Phase 12/14 so the writer grant and audit trigger cover these
# tables, same reasoning as Phase 11b/11d/11e. GDR-010.
# -------------------------------------------------
echo -e "${CYAN}[Phase 11g] Assets & Property — DDL (7 tables)${NC}"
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

# -------------------------------------------------
# Phase 11h: Live refresh (1 table + 1 sequence, cross-cutting, owner decision 2026-11-03)
# nss.live_change_marker + nss.live_change_seq (existence-gated), then the
# idempotent statement-level triggers on the watched tables (run EVERY build:
# the table list in 02_live_change_triggers.sql may grow; must run after every
# table it names exists, i.e. after Phase 11i: the trigger call itself is made at the
# END of Phase 11i, once the Finance tables exist). Placed before Phase 12/14 so the
# writer grant covers the marker table; Phase 14's audit trigger EXCLUDES it.
# -------------------------------------------------
echo -e "${CYAN}[Phase 11h] Live refresh — DDL (1 table; its triggers are applied at the end of Phase 11i)${NC}"
run_ddl "live_change_marker" "live_change_marker" "${DDL_BASE}/12_live_refresh/01_live_change_marker.sql"
echo ""

# -------------------------------------------------
# Phase 11h2: Programmes & Events DDL (Tier 8, Module #21, SOL-MOD21-006 FROZEN 12-12-2026)
# programme_type (FK festival_master) -> event_location (FK district) -> event (FK
# programme_type, organization, event_location, festival_calendar_date) -> its children.
# BEFORE Finance: Finance's financial_scope.event_pk points at nss.event. event_attendance is
# Attendance-owned (ddl/10_attendance/06) but points at event / event_day, so it is built here.
# event_registration points at nss.financial_transaction and is built at the END of Phase 11i.
# The guards and the reference data are idempotent run_sql (every build). Placed before
# Phase 12/14 so the writer grant and audit trigger cover these tables.
# -------------------------------------------------
echo -e "${CYAN}[Phase 11h2] Programmes & Events — DDL (9 tables + event_attendance; event_registration after Finance)${NC}"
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

# -------------------------------------------------
# Phase 11h3: Governance meetings (6 tables, SOL-GOV-006 FROZEN 14-12-2026)
# A meeting is a Governance record, never an event (SOL-MOD21-006 §19). AFTER Programmes & Events
# (governance_meeting points at event_location and the UPBS event) and BEFORE Finance (the budget
# and the audit name the meeting + decision they happened in). The guards and the GM / GMD
# number sequences are idempotent run_sql (every build).
# -------------------------------------------------
echo -e "${CYAN}[Phase 11h3] Governance meetings — DDL (6 tables)${NC}"
run_ddl "governance_meeting" "governance_meeting" "${DDL_BASE}/08_governance/14_governance_meeting.sql"
run_ddl "governance_meeting_body" "governance_meeting_body" "${DDL_BASE}/08_governance/15_governance_meeting_body.sql"
run_ddl "governance_meeting_attendance" "governance_meeting_attendance" "${DDL_BASE}/08_governance/16_governance_meeting_attendance.sql"
run_ddl "governance_meeting_decision" "governance_meeting_decision" "${DDL_BASE}/08_governance/17_governance_meeting_decision.sql"
run_ddl "governance_meeting_history" "governance_meeting_history" "${DDL_BASE}/08_governance/18_governance_meeting_history.sql"
run_ddl "governance_meeting_notice_seen" "governance_meeting_notice_seen" "${DDL_BASE}/08_governance/19_governance_meeting_notice_seen.sql"
run_sql "governance_meeting_guards" "${DDL_BASE}/08_governance/20_governance_meeting_guards.sql"
run_sql "governance meeting reference data patch" "${SEED_BASE}/08_governance/05_governance_meeting_reference_data_patch.sql"
echo ""

# -------------------------------------------------
# Phase 11i: Finance DDL (25 tables, Tier 12) — DRAFT, owner approval pending
# financial_year (Depth 1) -> financial_scope (FK organization, financial_year)
# -> fund_master -> financial_transaction (FK person, sangha_sevi)
# -> financial_receipt / financial_payment; financial_transfer (FK scope, fund).
# Placed before Phase 12/14 so the writer grant and audit trigger cover them.
# -------------------------------------------------
echo -e "${CYAN}[Phase 11i] Finance — DDL (25 tables)${NC}"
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
# Idempotent reference data (PAYMENT_METHOD master_data, id sequences FTX/RCT/PAY/FTR, initial Financial Year 2026-27); must run after the tables above.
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
# Sinking Fund reimbursement (FIN-BR-026): the SRB sequence, the SINKING_REIMBURSEMENT head template, the take-over disbursement purpose (after the tables above).
run_sql "finance sinking reimbursement patch" "${SEED_BASE}/12_finance/07_sinking_reimbursement_patch.sql"
run_sql "finance approval rule seed" "${SEED_BASE}/12_finance/08_finance_approval_rule_seed.sql"
# Phase 11h2 (continued): the 12th Programmes & Events table, AFTER the Finance tables - a paid
# registration records the booked nss.financial_transaction that confirmed it.
run_ddl "event_registration" "event_registration" "${DDL_BASE}/16_programmes_events/12_event_registration.sql"
# Live-refresh triggers (Phase 11h): applied HERE, after the last watched table (the Finance tables) exists. The file skips
# tables that do not exist yet, so running it any earlier would leave the Finance tables without a trigger on a fresh build.
run_sql "live_change_triggers" "${DDL_BASE}/12_live_refresh/02_live_change_triggers.sql"
echo ""

# -------------------------------------------------
# Phase 11j: User Guide (3 tables, in-app help — owner request 2026-12-04)
# guide_topic / guide_step / guide_faq depend only on permission_master (Phase 0).
# The English content is an idempotent run_sql patch (ON CONFLICT DO NOTHING):
# it runs every build, so new rows reach existing DBs and admin edits survive.
# -------------------------------------------------
echo -e "${CYAN}[Phase 11j] User Guide — DDL (3 tables) + English content${NC}"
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

# -------------------------------------------------
# Phase 11k: Notice board (5 tables, owner request 2026-12-21)
# notice, notice_target, notice_link, notice_attachment (small files kept in PostgreSQL), notice_seen,
# the guards (idempotent run_sql) and the NTC<n> sequence row. Placed before Phase 12/14 so the writer grant
# and the audit trigger cover these tables (the trigger redacts notice_attachment.file_data, v1.5).
# -------------------------------------------------
echo -e "${CYAN}[Phase 11k] Notice board — DDL (5 tables) + guards + sequence${NC}"
run_ddl "notice" "notice" "${DDL_BASE}/17_notices/01_notice.sql"
run_ddl "notice_target" "notice_target" "${DDL_BASE}/17_notices/02_notice_target.sql"
run_ddl "notice_link" "notice_link" "${DDL_BASE}/17_notices/03_notice_link.sql"
run_ddl "notice_attachment" "notice_attachment" "${DDL_BASE}/17_notices/04_notice_attachment.sql"
run_ddl "notice_seen" "notice_seen" "${DDL_BASE}/17_notices/05_notice_seen.sql"
run_sql "notice_guards" "${DDL_BASE}/17_notices/06_notice_guards.sql"
run_sql "notice reference patch" "${SEED_BASE}/17_notices/01_notice_reference_patch.sql"
echo ""

# -------------------------------------------------
# Phase 11l: Settings (3 tables, owner decisions 2026-12-28 / 12-29)
# runtime_setting (mail / Google / payment settings entered on the Settings tab; secrets encrypted),
# notification_preference (a person's channels per message category) and notification_phone_channel
# (text message or WhatsApp for the mobile, one switch per person). Before Phase 12/14 so the writer
# grant and the audit trigger cover them (the trigger redacts runtime_setting.value_encrypted, v1.6).
# -------------------------------------------------
echo -e "${CYAN}[Phase 11l] Settings — DDL (3 tables)${NC}"
run_ddl "runtime_setting" "runtime_setting" "${DDL_BASE}/18_settings/01_runtime_setting.sql"
run_ddl "notification_preference" "notification_preference" "${DDL_BASE}/18_settings/02_notification_preference.sql"
run_ddl "notification_phone_channel" "notification_phone_channel" "${DDL_BASE}/18_settings/03_notification_phone_channel.sql"
run_ddl "email_outbox" "email_outbox" "${DDL_BASE}/18_settings/04_email_outbox.sql"
echo ""

# -------------------------------------------------
# Phase 12: Grant nss_db_writer write access (Tier 5)
# Must run AFTER Auth + Admin DDL so the tables exist.
# Grants SELECT on ALL tables (login lookups) +
# INSERT/UPDATE on ALL nss tables, incl. future ones
# (no DELETE, no DDL).
# -------------------------------------------------
echo -e "${CYAN}[Phase 12] Grant nss_db_writer write access${NC}"
run_sql "create_writer_role" "${SCRIPT_DIR}/05_create_writer_role.sql"
echo ""

# -------------------------------------------------
# Phase 13: Admin Bootstrap Seed
# Seeds NSS Admin superuser (P1 / SS1 / Admin@123)
# with NSS_ERP_ADMIN role and NSS-WIDE scope.
# Must run AFTER Auth + Admin DDL (Phases 10–11)
# and AFTER Foundation + Organization seeds.
#
# Uses the Python bootstrap script (not psql) because
# the user_account INSERT requires an Argon2 password
# hash generated at runtime.
# -------------------------------------------------
echo -e "${CYAN}[Phase 13] Admin Bootstrap Seed${NC}"
total=$((total + 1))
if output=$("${PYTHON}" "${REPO_ROOT}/scripts/bootstrap_admin.py" 2>&1); then
    echo -e "  ${GREEN}[OK]${NC}   admin_bootstrap"
else
    echo -e "  ${RED}[FAIL]${NC} admin_bootstrap"
    echo "  Error: ${output}"
    failed=$((failed + 1))
fi
echo ""

# -------------------------------------------------
# Phase 13b: Geo Attribution Backfill (Bulk-Reference-Seeded Rows)
# Registration-Time Geography Creation (2026-10-21) added
# submitted_by_person_pk to city_village/postal_code/post_office
# (district is out of scope — never auto-created at registration).
# The ~614K city_village and ~17.8K postal_code rows the Phase 2
# Foundation seed bulk-loads have no submitter (nobody "submitted"
# them via the app) — backfill them to point at the NSS Admin's
# person_pk (P1) for attribution consistency, instead of leaving
# them NULL forever.
#
# Must run AFTER Phase 13: P1's person row does not exist until the
# admin bootstrap above creates it (Phase 2's bulk geo seed runs 11
# phases earlier, before person/sangha_sevi exist at all — a genuine
# build-order constraint, not an oversight).
#
# Idempotent and safe to re-run: only touches rows where
# submitted_by_person_pk IS NULL, and the submitted_by_sangha_sevi_pk
# IS NULL guard means a real member-proposed or registration-origin
# submitter is never overwritten (those paths always set one or the
# other, never leave both NULL). If P1 does not exist for any reason,
# the subquery returns NULL and the UPDATE is a harmless no-op.
# -------------------------------------------------
echo -e "${CYAN}[Phase 13b] Geo Attribution Backfill (bulk-seeded rows -> P1)${NC}"
total=$((total + 1))
if output=$(${PSQL} -c "
    UPDATE nss.city_village SET submitted_by_person_pk = (SELECT person_pk FROM nss.person WHERE person_id = 'P1') WHERE submitted_by_person_pk IS NULL AND submitted_by_sangha_sevi_pk IS NULL;
    UPDATE nss.postal_code SET submitted_by_person_pk = (SELECT person_pk FROM nss.person WHERE person_id = 'P1') WHERE submitted_by_person_pk IS NULL AND submitted_by_sangha_sevi_pk IS NULL;
    UPDATE nss.post_office SET submitted_by_person_pk = (SELECT person_pk FROM nss.person WHERE person_id = 'P1') WHERE submitted_by_person_pk IS NULL AND submitted_by_sangha_sevi_pk IS NULL;
" 2>&1); then
    echo -e "  ${GREEN}[OK]${NC}   geo_attribution_backfill"
    echo "${output}" | sed 's/^/  /'
elif echo "${output}" | grep -qiE 'column .* does not exist'; then
    # Existing-table DDL change (submitted_by_person_pk) was skipped by an
    # incremental build against an already-bootstrapped city_village/
    # postal_code/post_office — same existence-gating caveat as every
    # other existing-table column add in this script. Not fatal: SKIP,
    # not FAIL, so this step alone never aborts the whole build/deploy.
    echo -e "  ${YELLOW}[SKIP]${NC} geo_attribution_backfill  (submitted_by_person_pk column absent — needs a full hard rebuild)"
    # Show the real psql error: the pattern above matches ANY 'column ... does
    # not exist', so without this the message can hide which column/table it is.
    echo "${output}" | sed 's/^/         /'
    skipped=$((skipped + 1))
else
    echo -e "  ${RED}[FAIL]${NC} geo_attribution_backfill"
    echo "  Error: ${output}"
    failed=$((failed + 1))
fi
echo ""

# -------------------------------------------------
# Phase 13c: Audit-actor foreign keys (owner decision 2026-11-04)
# Catalog-driven and idempotent (run EVERY build): adds
# FOREIGN KEY -> nss.sangha_sevi to every *_by_sangha_sevi_pk column
# that has none (NOT VALID, then a VALIDATE attempt that only WARNs).
# Must run after every table exists (all DDL phases above).
# -------------------------------------------------
echo -e "${CYAN}[Phase 13c] Audit-actor foreign keys (*_by_sangha_sevi_pk -> sangha_sevi)${NC}"
run_sql "audit_actor_fk_patch" "${DDL_BASE}/13_audit_actor_fk/01_audit_actor_fk_patch.sql"
echo ""

# -------------------------------------------------
# Phase 14: Audit DDL (system_event_log + DB trigger)
# Must run AFTER all other DDL so the trigger can
# attach to every table in the nss schema.
# -------------------------------------------------
echo -e "${CYAN}[Phase 14] Audit — DDL (1 table + trigger)${NC}"
run_ddl "system_event_log"  "system_event_log" "${DDL_BASE}/01_foundation/14_system_event_log.sql"
run_sql "audit_trigger"     "${DDL_BASE}/01_foundation/15_audit_trigger.sql"
echo ""

# -------------------------------------------------
# Phase 15 (OPTIONAL): Demo / test seed — LOCAL DEV ONLY.
# Gitignored (database/seed/demo/), so absent from clean clones and
# never on Render. Runs ONLY when RUN_DEMO_SEED is truthy AND the file
# is present; otherwise skipped silently. Runs AFTER the audit trigger
# so demo rows are audited like any real insert. NOT mirrored into
# render_build.sh — demo data must never land in a deployed environment.
# -------------------------------------------------
DEMO_SEED_FILE="${SEED_BASE}/demo/nss_demo_seed.sql"
case "$(printf '%s' "${RUN_DEMO_SEED:-}" | tr '[:upper:]' '[:lower:]' | tr -d '[:space:]')" in
    true|1|yes|on)
        if [ -f "${DEMO_SEED_FILE}" ]; then
            echo -e "${CYAN}[Phase 15] Demo / test seed (RUN_DEMO_SEED set)${NC}"
            run_sql "demo_seed" "${DEMO_SEED_FILE}"
            echo ""
        else
            echo -e "${YELLOW}[Phase 15] RUN_DEMO_SEED set but ${DEMO_SEED_FILE} not found — skipped.${NC}"
            echo ""
        fi
        ;;
    *)
        : # demo seed not requested — skip silently
        ;;
esac

# -------------------------------------------------
# Summary
# -------------------------------------------------
echo -e "${CYAN}=============================================${NC}"
echo -e "${CYAN}  BUILD SUMMARY${NC}"
echo -e "${CYAN}=============================================${NC}"
echo -e "  Scripts executed: ${total}"
echo -e "  Skipped:          ${skipped}  (already existed)"
echo -e "  Failed:           ${failed}"
echo ""
schema_snapshot_to "${SCHEMA_AFTER}"
echo -e "${CYAN}  TABLES${NC}"
schema_report "${SCHEMA_BEFORE}" "${SCHEMA_AFTER}"
echo ""

if [ "$failed" -eq 0 ]; then
    echo -e "  ${GREEN}Database build completed successfully.${NC}"
    exit 0
else
    echo -e "  ${RED}Database build FAILED (${failed} errors).${NC}"
    exit 1
fi
