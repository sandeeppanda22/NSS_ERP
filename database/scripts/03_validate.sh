#!/usr/bin/env bash
# =====================================================
# NSS ERP — Post-Build Validation
# =====================================================
#
# Validates that all implemented modules were built
# correctly. Does NOT execute any DDL or seed scripts —
# run 02_build.sh first.
#
# Checks: table existence, row counts, unique constraints,
# FK integrity, and deferred column presence.
#
# Authority: SOL-ARCH-010, SOL-ARCH-011
#
# Usage:
#   ./database/scripts/03_validate.sh [DB_NAME] [DB_USER] [DB_HOST] [DB_PORT]
#
# Defaults:
#   DB_NAME  = nss_erp
#   DB_USER  = nss_db_owner
#   DB_HOST  = localhost
#   DB_PORT  = 5432
#
# Modules validated (91 tables in all):
#   - Bootstrap RBAC (3 tables)
#   - Foundation (12 tables)
#   - Organization (1 table — type/status in Foundation master_data)
#   - Person (2 tables + address FK columns on person)
#   - Authentication (5 tables)
#   - Administration (2 tables)
#   - Family (6), Membership (14, incl. credential_sequence_counter), system_event_log — existence only
#   - Governance (10 tables — existence only, no seed)
#   - Correspondence (5), Attendance (4), Organization re-parent approval (2),
#     Assets & Property (7 — existence, key columns, FK integrity, XOR / one-active-custodian invariants)
#   - Finance (25 — existence, key columns, FK integrity, uniqueness; the PAYMENT_METHOD master data and the
#     FINANCE_* permissions are FAIL checks because they are delivered by idempotent patches)
#   - Programmes & Events (12 + Attendance's event_attendance — existence, key columns, FK integrity, the
#     patch-delivered id sequences / participant types / programme types / EVENT_* grants / guard triggers)
#   - Patch-delivered objects (a patch that did not run FAILs here): Advisory
#     Board org + singleton trigger, fn_is_sakha_like_org_type, Sakha Asana
#     governing bodies, per-role permission minimums, Local Sakha ID allocator
#     + home-affiliation guard, registration_claim legacy flags, attendance
#     live-register index, re-parent step CHECK, nomination re-file index,
#     Assets & Property guard triggers / id sequences / master data / ASSET_* grants
#   - WARN-only diagnostics (never FAIL): members lacking a home affiliation /
#     Local Sakha ID, lacking an ACTIVE Parichaya/Anumati credential, claims whose
#     legacy flag disagrees with the stored number
#
# Extend this script when new modules are added.
# =====================================================

set -euo pipefail

DB_NAME="${1:-nss_erp}"
DB_USER="${2:-nss_db_owner}"
DB_HOST="${3:-localhost}"
DB_PORT="${4:-5432}"

# Prompt for password once; export so all psql calls reuse it.
if [ -z "${PGPASSWORD:-}" ]; then
    read -rsp "Password for ${DB_USER}@${DB_HOST}:${DB_PORT}/${DB_NAME}: " PGPASSWORD
    echo ""
    export PGPASSWORD
fi

PSQL="psql -h ${DB_HOST} -p ${DB_PORT} -U ${DB_USER} -d ${DB_NAME} -t -A"

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m'

pass_count=0
fail_count=0
warn_count=0

log_pass() { echo -e "  ${GREEN}[PASS]${NC} $1"; pass_count=$((pass_count + 1)); }
log_fail() { echo -e "  ${RED}[FAIL]${NC} $1"; fail_count=$((fail_count + 1)); }
log_warn() { echo -e "  ${YELLOW}[WARN]${NC} $1"; warn_count=$((warn_count + 1)); }

# --- helpers ------------------------------------------

check_table_exists() {
    local table="$1"
    local result
    result=$(${PSQL} -c "SELECT EXISTS (SELECT 1 FROM information_schema.tables WHERE table_schema = 'nss' AND table_name = '${table}');" 2>&1 || echo "f")
    if [ "$result" = "t" ]; then
        log_pass "${table} exists"
    else
        log_fail "${table} MISSING"
    fi
}

check_row_count() {
    local table="$1"
    local expected="$2"
    local count
    count=$(${PSQL} -c "SELECT COUNT(*) FROM nss.${table};" 2>&1 || echo "ERROR")
    if [ "$count" = "ERROR" ]; then
        log_fail "${table}: query failed"
    elif [ "$count" -ge "$expected" ] 2>/dev/null; then
        log_pass "${table}: ${count} rows (expected >= ${expected})"
    else
        log_warn "${table}: ${count} rows (expected >= ${expected})"
    fi
}

check_no_duplicates() {
    local table="$1"
    local column="$2"
    local dups
    dups=$(${PSQL} -c "SELECT COUNT(*) FROM (SELECT ${column} FROM nss.${table} GROUP BY ${column} HAVING COUNT(*) > 1) x;" 2>&1 || echo "ERROR")
    if [ "$dups" = "0" ]; then
        log_pass "${table}: no duplicate ${column}"
    elif [ "$dups" = "ERROR" ]; then
        log_fail "${table}: duplicate check failed"
    else
        log_fail "${table}: ${dups} duplicate ${column} values"
    fi
}

check_fk_integrity() {
    local label="$1"
    local query="$2"
    local orphans
    orphans=$(${PSQL} -c "${query}" 2>&1 || echo "ERROR")
    if [ "$orphans" = "0" ]; then
        log_pass "${label}: FK integrity valid"
    elif [ "$orphans" = "ERROR" ]; then
        log_fail "${label}: FK check failed"
    else
        log_fail "${label}: ${orphans} orphaned rows"
    fi
}

check_warn_count() {
    # Informational: a non-zero count is a WARN (never FAIL) — used for
    # pre-existing data the build deliberately does not repair.
    local label="$1"
    local query="$2"
    local n
    n=$(${PSQL} -c "${query}" 2>&1 || echo "ERROR")
    if [ "$n" = "0" ]; then
        log_pass "${label}: none"
    elif [ "$n" = "ERROR" ]; then
        log_fail "${label}: check failed"
    else
        log_warn "${label}: ${n} row(s) — see database/scripts/README.md diagnostic SELECT"
    fi
}

check_min_percentage() {
    local label="$1"
    local query="$2"      # must SELECT a single numeric percentage (0-100)
    local min_pct="$3"
    local pct
    pct=$(${PSQL} -c "${query}" 2>&1 || echo "ERROR")
    if [ "$pct" = "ERROR" ]; then
        log_fail "${label}: query failed"
    elif awk -v p="$pct" -v m="$min_pct" 'BEGIN{exit !(p>=m)}'; then
        log_pass "${label}: ${pct}% (expected >= ${min_pct}%)"
    else
        log_fail "${label}: ${pct}% (expected >= ${min_pct}%)"
    fi
}

check_column_exists() {
    local table="$1"
    local column="$2"
    local result
    result=$(${PSQL} -c "SELECT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema = 'nss' AND table_name = '${table}' AND column_name = '${column}');" 2>&1 || echo "f")
    if [ "$result" = "t" ]; then
        log_pass "${table}.${column} present"
    else
        log_fail "${table}.${column} MISSING"
    fi
}

# --- header -------------------------------------------

echo ""
echo -e "${CYAN}=============================================${NC}"
echo -e "${CYAN}  NSS ERP — Post-Build Validation${NC}"
echo -e "${CYAN}=============================================${NC}"
echo "  Database: ${DB_NAME}"
echo "  User:     ${DB_USER}"
echo "  Host:     ${DB_HOST}:${DB_PORT}"
echo -e "${CYAN}=============================================${NC}"
echo ""

# =====================================================
# Module 1: Bootstrap RBAC (3 tables)
# =====================================================
echo -e "${CYAN}--- Bootstrap RBAC ---${NC}"
echo "  Tables:"
check_table_exists "role_master"
check_table_exists "permission_master"
check_table_exists "role_permission"

echo "  Row counts:"
check_row_count "role_master" 11
check_row_count "permission_master" 36
# 178 = 166 + 12 asset grants. A DB that ran the original 16-row patch holds 182 rows, 4 of them
# soft-deleted (is_active = FALSE, history is never hard-deleted): still >= 178, so the minimum holds.
# Since 2026-11-04 (GDR-011) one more row (Auditor PERSON_VIEW_SENSITIVE) is soft-deleted by patch 07: 178 rows, 177 active; the minimum counts all rows.
check_row_count "role_permission" 212

echo "  Unique constraints:"
check_no_duplicates "role_master" "role_code"

echo "  FK integrity:"
check_fk_integrity "role_permission -> role_master" \
    "SELECT COUNT(*) FROM nss.role_permission rp LEFT JOIN nss.role_master rm ON rp.role_master_pk = rm.role_master_pk WHERE rm.role_master_pk IS NULL;"
check_fk_integrity "role_permission -> permission_master" \
    "SELECT COUNT(*) FROM nss.role_permission rp LEFT JOIN nss.permission_master pm ON rp.permission_master_pk = pm.permission_master_pk WHERE pm.permission_master_pk IS NULL;"
echo "  Per-role permission minimums (a skipped patch would leave a role short):"
check_fk_integrity "role_permission: NSS_ERP_ADVISORY_BOARD_ADMIN has >= 8 rows" \
    "SELECT GREATEST(8 - COUNT(*), 0) FROM nss.role_permission rp JOIN nss.role_master rm ON rm.role_master_pk = rp.role_master_pk WHERE rm.role_code = 'NSS_ERP_ADVISORY_BOARD_ADMIN';"
check_fk_integrity "role_permission: NSS_ERP_KENDRA_MAHILA_SANGHA_ADMIN has >= 18 rows" \
    "SELECT GREATEST(18 - COUNT(*), 0) FROM nss.role_permission rp JOIN nss.role_master rm ON rm.role_master_pk = rp.role_master_pk WHERE rm.role_code = 'NSS_ERP_KENDRA_MAHILA_SANGHA_ADMIN';"
check_fk_integrity "role_permission: NSS_ERP_ATTENDANCE_MARKER has >= 2 rows" \
    "SELECT GREATEST(2 - COUNT(*), 0) FROM nss.role_permission rp JOIN nss.role_master rm ON rm.role_master_pk = rp.role_master_pk WHERE rm.role_code = 'NSS_ERP_ATTENDANCE_MARKER';"
check_fk_integrity "role_permission: NSS_ERP_SAKHA_ADMIN has >= 18 rows" \
    "SELECT GREATEST(18 - COUNT(*), 0) FROM nss.role_permission rp JOIN nss.role_master rm ON rm.role_master_pk = rp.role_master_pk WHERE rm.role_code = 'NSS_ERP_SAKHA_ADMIN';"
echo ""

# =====================================================
# Module 2: Foundation (13 tables + post_office checked via column checks)
# =====================================================
echo -e "${CYAN}--- Foundation ---${NC}"
echo "  Tables:"
FOUNDATION_TABLES=(
    "master_category" "system_setting" "id_sequence_master"
    "country" "document_master" "field_change_log"
    "master_data" "state" "district"
    "city_village" "postal_code"
    "festival_master" "festival_calendar_date"
)
for t in "${FOUNDATION_TABLES[@]}"; do
    check_table_exists "$t"
done

echo "  Row counts:"
check_row_count "master_category" 27
check_row_count "master_data" 162
check_row_count "id_sequence_master" 21
check_row_count "country" 5
check_row_count "state" 112
check_row_count "district" 780
check_row_count "system_setting" 5
check_row_count "postal_code" 17800
check_row_count "city_village" 659000

echo "  Unique constraints:"
check_no_duplicates "master_category" "category_code"
check_no_duplicates "country" "country_code"
check_no_duplicates "id_sequence_master" "sequence_code"
check_no_duplicates "postal_code" "postal_code"

echo "  FK integrity:"
check_fk_integrity "master_data -> master_category" \
    "SELECT COUNT(*) FROM nss.master_data md LEFT JOIN nss.master_category mc ON md.master_category_pk = mc.master_category_pk WHERE mc.master_category_pk IS NULL;"
check_fk_integrity "state -> country" \
    "SELECT COUNT(*) FROM nss.state s LEFT JOIN nss.country c ON s.country_pk = c.country_pk WHERE c.country_pk IS NULL;"
check_fk_integrity "district -> state" \
    "SELECT COUNT(*) FROM nss.district d LEFT JOIN nss.state s ON d.state_pk = s.state_pk WHERE s.state_pk IS NULL;"
check_fk_integrity "postal_code -> state" \
    "SELECT COUNT(*) FROM nss.postal_code p LEFT JOIN nss.state s ON p.state_pk = s.state_pk WHERE s.state_pk IS NULL;"
check_fk_integrity "city_village -> postal_code" \
    "SELECT COUNT(*) FROM nss.city_village cv LEFT JOIN nss.postal_code pc ON cv.postal_code_pk = pc.postal_code_pk WHERE cv.postal_code_pk IS NOT NULL AND pc.postal_code_pk IS NULL;"
check_fk_integrity "city_village -> district" \
    "SELECT COUNT(*) FROM nss.city_village cv LEFT JOIN nss.district d ON cv.district_pk = d.district_pk WHERE cv.district_pk IS NOT NULL AND d.district_pk IS NULL;"

echo "  Geography model (SOL-ARCH-010 Amendment, 2026-10-02 — district at city_village grain):"
check_column_exists "city_village" "district_pk"
check_min_percentage "city_village district_pk coverage" \
    "SELECT ROUND(COUNT(*) FILTER (WHERE district_pk IS NOT NULL) * 100.0 / NULLIF(COUNT(*),0), 2) FROM nss.city_village;" \
    98

echo "  Deferred columns:"
check_column_exists "document_master" "person_pk"
check_column_exists "document_master" "uploaded_by_sangha_sevi_pk"
echo ""

echo "  Registration-Time Geography Creation (2026-10-21 — submitted_by_person_pk):"
check_column_exists "city_village" "submitted_by_person_pk"
check_column_exists "postal_code" "submitted_by_person_pk"
check_column_exists "post_office" "submitted_by_person_pk"
echo ""

# =====================================================
# Module 3: Organization (1 table — type/status via master_data)
# =====================================================
echo -e "${CYAN}--- Organization ---${NC}"
echo "  Tables:"
check_table_exists "organization"

echo "  Row counts:"
check_row_count "organization" 179

echo "  Unique constraints:"
check_no_duplicates "organization" "organization_code"

echo "  FK integrity:"
check_fk_integrity "organization -> master_data (type)" \
    "SELECT COUNT(*) FROM nss.organization o LEFT JOIN nss.master_data md ON o.organization_type_master_data_pk = md.master_data_pk WHERE md.master_data_pk IS NULL;"
check_fk_integrity "organization -> master_data (status)" \
    "SELECT COUNT(*) FROM nss.organization o LEFT JOIN nss.master_data md ON o.status_master_data_pk = md.master_data_pk WHERE md.master_data_pk IS NULL;"
check_fk_integrity "organization -> country" \
    "SELECT COUNT(*) FROM nss.organization o LEFT JOIN nss.country c ON o.country_pk = c.country_pk WHERE o.country_pk IS NOT NULL AND c.country_pk IS NULL;"
check_fk_integrity "organization -> city_village" \
    "SELECT COUNT(*) FROM nss.organization o LEFT JOIN nss.city_village cv ON o.city_village_pk = cv.city_village_pk WHERE o.city_village_pk IS NOT NULL AND cv.city_village_pk IS NULL;"
check_fk_integrity "organization -> postal_code" \
    "SELECT COUNT(*) FROM nss.organization o LEFT JOIN nss.postal_code pc ON o.postal_code_pk = pc.postal_code_pk WHERE o.postal_code_pk IS NOT NULL AND pc.postal_code_pk IS NULL;"
check_fk_integrity "organization: exactly one active ADVISORY_BOARD organization (patch 07_advisory_board_organization_patch.sql ran)" \
    "SELECT CASE WHEN (SELECT COUNT(*) FROM nss.organization o JOIN nss.master_data md ON md.master_data_pk = o.organization_type_master_data_pk WHERE md.value_code = 'ADVISORY_BOARD' AND o.is_active = TRUE) = 1 THEN 0 ELSE 1 END;"
check_fk_integrity "organization: ORGANIZATION_TYPE has all 14 values (13 Bye-Law types + ADVISORY_BOARD)" \
    "SELECT CASE WHEN (SELECT COUNT(*) FROM nss.master_data md JOIN nss.master_category mc ON mc.master_category_pk = md.master_category_pk WHERE mc.category_code = 'ORGANIZATION_TYPE' AND md.is_active = TRUE) >= 14 THEN 0 ELSE 1 END;"
check_fk_integrity "organization: fn_is_sakha_like_org_type() present" \
    "SELECT CASE WHEN EXISTS (SELECT 1 FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace WHERE n.nspname = 'nss' AND p.proname = 'fn_is_sakha_like_org_type') THEN 0 ELSE 1 END;"
check_fk_integrity "organization: every active SAKHA_ASANA has a SAKHA_GOVERNING_BODY (patch 04_sakha_asana_governing_body_patch.sql ran)" \
    "SELECT COUNT(*) FROM nss.organization o JOIN nss.master_data md ON md.master_data_pk = o.organization_type_master_data_pk WHERE md.value_code = 'SAKHA_ASANA' AND o.is_active = TRUE AND NOT EXISTS (SELECT 1 FROM nss.body_master bm JOIN nss.body_type_master bt ON bt.body_type_master_pk = bm.body_type_master_pk WHERE bm.organization_pk = o.organization_pk AND bt.body_type_code = 'SAKHA_GOVERNING_BODY');"
check_fk_integrity "organization: singleton trigger present" \
    "SELECT CASE WHEN EXISTS (SELECT 1 FROM pg_trigger WHERE tgname = 'trg_enforce_organization_singleton' AND NOT tgisinternal) THEN 0 ELSE 1 END;"
check_fk_integrity "organization: at most one active row per singleton rule (KENDRA, NILACHALA_KUTIRA, SMRUTI_MANDIRA, ADVISORY_BOARD, central Mahila Sangha)" \
    "SELECT COALESCE(SUM(GREATEST(g.n - 1, 0)), 0) FROM (SELECT COUNT(*) AS n FROM (SELECT md.value_code AS rule FROM nss.organization o JOIN nss.master_data md ON md.master_data_pk = o.organization_type_master_data_pk WHERE o.is_active = TRUE AND md.value_code IN ('KENDRA', 'NILACHALA_KUTIRA', 'SMRUTI_MANDIRA', 'ADVISORY_BOARD') UNION ALL SELECT 'CENTRAL_MAHILA_SANGHA' FROM nss.organization o JOIN nss.master_data md ON md.master_data_pk = o.organization_type_master_data_pk JOIN nss.organization p ON p.organization_pk = o.parent_organization_pk JOIN nss.master_data pmd ON pmd.master_data_pk = p.organization_type_master_data_pk WHERE o.is_active = TRUE AND md.value_code = 'MAHILA_SANGHA' AND pmd.value_code = 'KENDRA') r GROUP BY r.rule) g;"
echo ""

# =====================================================
# Module 4: Person (2 tables — no seed data)
# =====================================================
echo -e "${CYAN}--- Person ---${NC}"
echo "  Tables:"
check_table_exists "person"
check_table_exists "person_address"

echo "  Row counts (no seed — expect 0):"
check_row_count "person" 0
check_row_count "person_address" 0

echo "  FK integrity:"
check_fk_integrity "person -> master_data (gender)" \
    "SELECT COUNT(*) FROM nss.person p LEFT JOIN nss.master_data md ON p.gender_master_data_pk = md.master_data_pk WHERE p.gender_master_data_pk IS NOT NULL AND md.master_data_pk IS NULL;"
check_fk_integrity "person -> master_data (marital_status)" \
    "SELECT COUNT(*) FROM nss.person p LEFT JOIN nss.master_data md ON p.marital_status_master_data_pk = md.master_data_pk WHERE p.marital_status_master_data_pk IS NOT NULL AND md.master_data_pk IS NULL;"
check_fk_integrity "person -> master_data (blood_group)" \
    "SELECT COUNT(*) FROM nss.person p LEFT JOIN nss.master_data md ON p.blood_group_master_data_pk = md.master_data_pk WHERE p.blood_group_master_data_pk IS NOT NULL AND md.master_data_pk IS NULL;"
check_fk_integrity "person_address -> person" \
    "SELECT COUNT(*) FROM nss.person_address pa LEFT JOIN nss.person p ON pa.person_pk = p.person_pk WHERE p.person_pk IS NULL;"
check_fk_integrity "person_address -> master_data (address_type)" \
    "SELECT COUNT(*) FROM nss.person_address pa LEFT JOIN nss.master_data md ON pa.address_type_master_data_pk = md.master_data_pk WHERE md.master_data_pk IS NULL;"

echo "  Person address FK columns:"
check_column_exists "person" "country_pk"
check_column_exists "person" "state_pk"
check_column_exists "person" "district_pk"
check_column_exists "person" "city_village_pk"
check_column_exists "person" "postal_code_pk"
echo ""

# =====================================================
# Module 5: Authentication (5 tables)
# =====================================================
echo -e "${CYAN}--- Authentication ---${NC}"
echo "  Tables:"
check_table_exists "user_account"
check_table_exists "password_history"
check_table_exists "registration_claim"
check_table_exists "password_reset_token"
check_table_exists "user_session"
check_table_exists "user_google_link"
check_table_exists "registration_google_identity"
check_table_exists "policy_acceptance"
check_table_exists "account_closure_request"
check_table_exists "registration_guardian_consent"

echo "  Row counts:"
check_row_count "user_account" 1
check_row_count "password_history" 0

echo "  Key columns:"
check_column_exists "user_account" "person_pk"
check_column_exists "user_account" "password_hash"
check_column_exists "user_account" "account_status"
check_column_exists "user_account" "is_active"
check_column_exists "user_account" "failed_login_attempts"
check_column_exists "user_account" "locked_until"
check_column_exists "user_account" "password_expires_at"
check_column_exists "user_account" "force_password_change"
check_column_exists "user_account" "last_login_at"
check_column_exists "password_history" "user_account_pk"
check_column_exists "password_history" "password_hash"
check_column_exists "user_session" "user_account_pk"
check_column_exists "user_session" "revoked_at"
check_column_exists "user_session" "expires_at"
check_column_exists "user_session" "device_label"
check_column_exists "user_google_link" "google_subject"
check_column_exists "registration_google_identity" "outcome"
check_column_exists "policy_acceptance" "policy_version"
check_column_exists "account_closure_request" "request_status"
check_column_exists "registration_guardian_consent" "consent_status"

echo "  Unique constraints:"
check_no_duplicates "user_account" "person_pk"

echo "  FK integrity:"
check_fk_integrity "user_account -> person" \
    "SELECT COUNT(*) FROM nss.user_account ua LEFT JOIN nss.person p ON ua.person_pk = p.person_pk WHERE p.person_pk IS NULL;"
check_fk_integrity "user_session -> user_account" \
    "SELECT COUNT(*) FROM nss.user_session us LEFT JOIN nss.user_account ua ON us.user_account_pk = ua.user_account_pk WHERE ua.user_account_pk IS NULL;"
check_fk_integrity "password_history -> user_account" \
    "SELECT COUNT(*) FROM nss.password_history ph LEFT JOIN nss.user_account ua ON ph.user_account_pk = ua.user_account_pk WHERE ua.user_account_pk IS NULL;"
echo ""

# =====================================================
# Module 6: Administration (2 tables)
# =====================================================
echo -e "${CYAN}--- Administration ---${NC}"
echo "  Tables:"
check_table_exists "user_role"
check_table_exists "admin_scope"

echo "  Row counts:"
check_row_count "user_role" 1
check_row_count "admin_scope" 1

echo "  Key columns:"
check_column_exists "user_role" "user_account_pk"
check_column_exists "user_role" "role_master_pk"
check_column_exists "user_role" "is_active"
check_column_exists "admin_scope" "user_role_pk"
check_column_exists "admin_scope" "scope_level"
check_column_exists "admin_scope" "organization_pk"

echo "  FK integrity:"
check_fk_integrity "user_role -> user_account" \
    "SELECT COUNT(*) FROM nss.user_role ur LEFT JOIN nss.user_account ua ON ur.user_account_pk = ua.user_account_pk WHERE ua.user_account_pk IS NULL;"
check_fk_integrity "user_role -> role_master" \
    "SELECT COUNT(*) FROM nss.user_role ur LEFT JOIN nss.role_master rm ON ur.role_master_pk = rm.role_master_pk WHERE rm.role_master_pk IS NULL;"
check_fk_integrity "admin_scope -> user_role" \
    "SELECT COUNT(*) FROM nss.admin_scope asc2 LEFT JOIN nss.user_role ur ON asc2.user_role_pk = ur.user_role_pk WHERE ur.user_role_pk IS NULL;"
check_fk_integrity "admin_scope -> organization" \
    "SELECT COUNT(*) FROM nss.admin_scope asc2 LEFT JOIN nss.organization o ON asc2.organization_pk = o.organization_pk WHERE asc2.organization_pk IS NOT NULL AND o.organization_pk IS NULL;"
echo ""

# =====================================================
# Module 7: Family (6), Membership (16), audit — existence only
# =====================================================
echo -e "${CYAN}--- Family / Membership / Audit ---${NC}"
echo "  Tables (existence only — no seed data):"
check_table_exists "family_group"
check_table_exists "family_relationship"
check_table_exists "family_transition_history"
check_table_exists "family_head_history"
check_table_exists "family_link"
check_table_exists "family_admin"
check_table_exists "sangha_sevi"
check_table_exists "membership_status_history"
check_table_exists "membership_renewal_request"
check_table_exists "membership_renewal_history"
check_table_exists "membership_transfer_history"
check_table_exists "membership_sakha_affiliation"
check_table_exists "membership_journey_event"
check_table_exists "probationary_member_review"
check_table_exists "parichaya_patra"
check_table_exists "parichaya_patra_history"
check_table_exists "anumati_patra"
check_table_exists "anumati_patra_history"
check_table_exists "darshak_attendance_registration"
check_table_exists "credential_sequence_counter"
check_table_exists "sakha_local_number_counter"
check_table_exists "membership_change_request"
check_table_exists "system_event_log"
echo "  Local Sakha ID allocator + home-affiliation guard (files 19/20):"
check_fk_integrity "membership: nss.fn_next_sakha_local_number() present" \
    "SELECT CASE WHEN EXISTS (SELECT 1 FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace WHERE n.nspname = 'nss' AND p.proname = 'fn_next_sakha_local_number') THEN 0 ELSE 1 END;"
check_fk_integrity "membership: nss.fn_assert_sevi_has_home_affiliation() present" \
    "SELECT CASE WHEN EXISTS (SELECT 1 FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace WHERE n.nspname = 'nss' AND p.proname = 'fn_assert_sevi_has_home_affiliation') THEN 0 ELSE 1 END;"
check_fk_integrity "membership: deferred home-affiliation constraint triggers present" \
    "SELECT CASE WHEN (SELECT COUNT(*) FROM pg_trigger WHERE tgname IN ('ctrg_sevi_home_affiliation', 'ctrg_affiliation_home_affiliation') AND tgconstraint <> 0 AND tgdeferrable AND tginitdeferred AND NOT tgisinternal) = 2 THEN 0 ELSE 1 END;"
check_warn_count "membership: active Sangha Sevis with NO open home affiliation / Local Sakha ID (not auto-repaired)" \
    "SELECT COUNT(*) FROM nss.sangha_sevi ss WHERE ss.is_active = TRUE AND ss.is_system_account = FALSE AND NOT EXISTS (SELECT 1 FROM nss.membership_sakha_affiliation msa WHERE msa.sangha_sevi_pk = ss.sangha_sevi_pk AND msa.organization_pk = ss.organization_pk AND msa.effective_to IS NULL AND msa.affiliation_status IN ('ACTIVE', 'REACTIVATED') AND btrim(msa.local_sakha_erp_id) <> '');"
echo "  Legacy-vs-new Local Sakha Number flags (registration_claim, GDR-009):"
check_fk_integrity "registration_claim: is_legacy_member + darshak_is_legacy_member columns present" \
    "SELECT CASE WHEN (SELECT COUNT(*) FROM information_schema.columns WHERE table_schema = 'nss' AND table_name = 'registration_claim' AND column_name IN ('is_legacy_member', 'darshak_is_legacy_member')) = 2 THEN 0 ELSE 1 END;"
check_fk_integrity "registration_claim: legacy flag/number agreement CHECKs present" \
    "SELECT CASE WHEN (SELECT COUNT(*) FROM pg_constraint WHERE conrelid = 'nss.registration_claim'::regclass AND conname IN ('chk_registration_claim_legacy_home', 'chk_registration_claim_legacy_darshak')) = 2 THEN 0 ELSE 1 END;"
check_warn_count "registration_claim: rows whose legacy flag disagrees with the stored number (must be 0)" \
    "SELECT COUNT(*) FROM nss.registration_claim WHERE is_legacy_member <> (claimed_local_sakha_number IS NOT NULL) OR darshak_is_legacy_member <> (darshak_local_sakha_number IS NOT NULL);"
check_warn_count "membership: active, non-system Sangha Sevis lacking an ACTIVE credential of the type their membership type requires (Parichaya for Regular/Associate, Anumati for Probationary; GDR-009 invariant, not auto-repaired)" \
    "SELECT COUNT(*) FROM nss.sangha_sevi ss JOIN nss.master_data mt ON mt.master_data_pk = ss.membership_type_master_data_pk WHERE ss.is_active = TRUE AND ss.is_system_account = FALSE AND CASE WHEN mt.value_code = 'PROBATIONARY' THEN NOT EXISTS (SELECT 1 FROM nss.anumati_patra ap WHERE ap.sangha_sevi_pk = ss.sangha_sevi_pk AND ap.status = 'ACTIVE') ELSE NOT EXISTS (SELECT 1 FROM nss.parichaya_patra pp WHERE pp.sangha_sevi_pk = ss.sangha_sevi_pk AND pp.status = 'ACTIVE') END;"
echo ""

# =====================================================
# Module 8: Governance (10 tables — existence only, no seed)
# Unified Body Governance Model (GOV-BR-004).
# =====================================================
echo -e "${CYAN}--- Governance ---${NC}"
echo "  Tables (existence only — no seed data):"
check_table_exists "body_type_master"
check_table_exists "position_master"
check_table_exists "body_master"
check_table_exists "body_member_assignment"
check_table_exists "acting_position_assignment"
check_table_exists "election"
check_table_exists "election_nomination"
check_table_exists "election_vote"
check_table_exists "election_vote_participation"
check_table_exists "election_result"
echo "  Key columns:"
check_column_exists "body_master" "body_type_master_pk"
check_column_exists "body_member_assignment" "person_pk"
check_column_exists "family_head_history" "updated_at"
check_column_exists "election_vote" "voter_person_pk"
check_fk_integrity "uq_election_nomination_active_candidate is live-only (re-file index)" \
    "SELECT CASE WHEN EXISTS (SELECT 1 FROM pg_indexes WHERE schemaname = 'nss' AND indexname = 'uq_election_nomination_active_candidate' AND indexdef LIKE '%nomination_status%') THEN 0 ELSE 1 END;"
echo "  FK integrity (no orphans — vacuously true until seeded):"
check_fk_integrity "body_master -> body_type_master" \
    "SELECT COUNT(*) FROM nss.body_master bm LEFT JOIN nss.body_type_master bt ON bm.body_type_master_pk = bt.body_type_master_pk WHERE bt.body_type_master_pk IS NULL;"
check_fk_integrity "body_member_assignment -> body_master" \
    "SELECT COUNT(*) FROM nss.body_member_assignment bma LEFT JOIN nss.body_master bm ON bma.body_master_pk = bm.body_master_pk WHERE bm.body_master_pk IS NULL;"
check_fk_integrity "election_result -> election" \
    "SELECT COUNT(*) FROM nss.election_result er LEFT JOIN nss.election e ON er.election_pk = e.election_pk WHERE e.election_pk IS NULL;"
echo ""

# =====================================================
# Correspondence (5 tables, Tier 6 — existence only, no seed)
# Administration-owned capability; moved from Tier 5 to Tier 6
# (owner-confirmed 2026-10-16). financial_transaction FK on
# correspondence_finance_reference is deferred to Pass 2 (Finance/
# Tier 12 not yet built) — not checked here.
# correspondence_approval_step is the additive Sakha-President ->
# Kendra-office-bearer approval-chain overlay (owner request, 2026-10-21)
# — existence/FK checks only, same as its siblings (no seed either).
# =====================================================
echo -e "${CYAN}--- Correspondence ---${NC}"
echo "  Tables (existence only — no seed data):"
check_table_exists "correspondence"
check_table_exists "correspondence_document"
check_table_exists "correspondence_finance_reference"
check_table_exists "correspondence_sequence_counter"
check_table_exists "correspondence_approval_step"
echo "  Key columns:"
check_column_exists "correspondence" "reference_number"
check_column_exists "correspondence" "register_organization_pk"
check_column_exists "correspondence" "sender_person_capacity"
check_column_exists "correspondence_document" "correspondence_pk"
check_column_exists "correspondence_finance_reference" "relationship_type_master_data_pk"
check_column_exists "correspondence_sequence_counter" "register_organization_pk"
check_column_exists "correspondence_sequence_counter" "direction"
check_column_exists "correspondence_sequence_counter" "financial_year_start"
check_column_exists "correspondence_sequence_counter" "current_value"
check_column_exists "correspondence_approval_step" "correspondence_pk"
check_column_exists "correspondence_approval_step" "step_number"
check_column_exists "correspondence_approval_step" "approver_person_pk"
check_column_exists "correspondence_approval_step" "step_status"
echo "  FK integrity (no orphans — vacuously true until seeded):"
check_fk_integrity "correspondence -> organization (register owner)" \
    "SELECT COUNT(*) FROM nss.correspondence c LEFT JOIN nss.organization o ON c.register_organization_pk = o.organization_pk WHERE o.organization_pk IS NULL;"
check_fk_integrity "correspondence_document -> correspondence" \
    "SELECT COUNT(*) FROM nss.correspondence_document cd LEFT JOIN nss.correspondence c ON cd.correspondence_pk = c.correspondence_pk WHERE c.correspondence_pk IS NULL;"
check_fk_integrity "correspondence_finance_reference -> correspondence" \
    "SELECT COUNT(*) FROM nss.correspondence_finance_reference cfr LEFT JOIN nss.correspondence c ON cfr.correspondence_pk = c.correspondence_pk WHERE c.correspondence_pk IS NULL;"
check_fk_integrity "correspondence_finance_reference -> master_data (relationship_type)" \
    "SELECT COUNT(*) FROM nss.correspondence_finance_reference cfr LEFT JOIN nss.master_data md ON cfr.relationship_type_master_data_pk = md.master_data_pk WHERE md.master_data_pk IS NULL;"
check_fk_integrity "correspondence_sequence_counter -> organization" \
    "SELECT COUNT(*) FROM nss.correspondence_sequence_counter csc LEFT JOIN nss.organization o ON csc.register_organization_pk = o.organization_pk WHERE o.organization_pk IS NULL;"
check_fk_integrity "correspondence_approval_step -> correspondence" \
    "SELECT COUNT(*) FROM nss.correspondence_approval_step cas LEFT JOIN nss.correspondence c ON cas.correspondence_pk = c.correspondence_pk WHERE c.correspondence_pk IS NULL;"
check_fk_integrity "correspondence_approval_step -> person (approver)" \
    "SELECT COUNT(*) FROM nss.correspondence_approval_step cas LEFT JOIN nss.person p ON cas.approver_person_pk = p.person_pk WHERE p.person_pk IS NULL;"
check_fk_integrity "correspondence_approval_step -> position_master" \
    "SELECT COUNT(*) FROM nss.correspondence_approval_step cas LEFT JOIN nss.position_master pm ON cas.approver_position_master_pk = pm.position_master_pk WHERE pm.position_master_pk IS NULL;"
echo "  Unique constraints:"
check_no_duplicates "correspondence" "reference_number"
echo ""

# =====================================================
# Module 9: Attendance (4 tables, Tier 6 — existence only, no seed)
# =====================================================
echo -e "${CYAN}Module 9: Attendance${NC}"
echo "  Tables (existence only — no seed data):"
check_table_exists "weekly_sangha_puja"
check_table_exists "weekly_sangha_puja_attendance"
check_table_exists "attendance_exception"
check_table_exists "attendance_review"

check_column_exists "weekly_sangha_puja" "sakha_pk"
check_column_exists "weekly_sangha_puja" "puja_date"
check_column_exists "weekly_sangha_puja_attendance" "weekly_sangha_puja_pk"
check_column_exists "weekly_sangha_puja_attendance" "sangha_sevi_pk"
check_column_exists "weekly_sangha_puja_attendance" "attendance_status_master_data_pk"
check_column_exists "weekly_sangha_puja_attendance" "attendance_sakha_pk"
check_column_exists "attendance_exception" "sangha_sevi_pk"
check_column_exists "attendance_exception" "exception_type_master_data_pk"
check_column_exists "attendance_review" "sangha_sevi_pk"
check_column_exists "attendance_review" "review_status_master_data_pk"
check_column_exists "attendance_review" "assigned_to_role"

check_fk_integrity "weekly_sangha_puja_attendance: idx_wspa_puja_last_change present (patch 05_attendance_live_version_index_patch.sql ran)" \
    "SELECT CASE WHEN EXISTS (SELECT 1 FROM pg_indexes WHERE schemaname = 'nss' AND indexname = 'idx_wspa_puja_last_change') THEN 0 ELSE 1 END;"
check_fk_integrity "weekly_sangha_puja -> organization (sakha)" \
    "SELECT COUNT(*) FROM nss.weekly_sangha_puja w LEFT JOIN nss.organization o ON w.sakha_pk = o.organization_pk WHERE o.organization_pk IS NULL;"
check_fk_integrity "weekly_sangha_puja_attendance -> weekly_sangha_puja" \
    "SELECT COUNT(*) FROM nss.weekly_sangha_puja_attendance a LEFT JOIN nss.weekly_sangha_puja w ON a.weekly_sangha_puja_pk = w.weekly_sangha_puja_pk WHERE w.weekly_sangha_puja_pk IS NULL;"
check_fk_integrity "weekly_sangha_puja_attendance -> sangha_sevi" \
    "SELECT COUNT(*) FROM nss.weekly_sangha_puja_attendance a LEFT JOIN nss.sangha_sevi s ON a.sangha_sevi_pk = s.sangha_sevi_pk WHERE s.sangha_sevi_pk IS NULL;"
check_fk_integrity "weekly_sangha_puja_attendance -> master_data (status)" \
    "SELECT COUNT(*) FROM nss.weekly_sangha_puja_attendance a LEFT JOIN nss.master_data md ON a.attendance_status_master_data_pk = md.master_data_pk WHERE md.master_data_pk IS NULL;"
check_fk_integrity "attendance_exception -> sangha_sevi" \
    "SELECT COUNT(*) FROM nss.attendance_exception e LEFT JOIN nss.sangha_sevi s ON e.sangha_sevi_pk = s.sangha_sevi_pk WHERE s.sangha_sevi_pk IS NULL;"
check_fk_integrity "attendance_review -> sangha_sevi" \
    "SELECT COUNT(*) FROM nss.attendance_review r LEFT JOIN nss.sangha_sevi s ON r.sangha_sevi_pk = s.sangha_sevi_pk WHERE s.sangha_sevi_pk IS NULL;"
check_fk_integrity "attendance_review -> organization" \
    "SELECT COUNT(*) FROM nss.attendance_review r LEFT JOIN nss.organization o ON r.organization_pk = o.organization_pk WHERE o.organization_pk IS NULL;"

check_no_duplicates "weekly_sangha_puja" "sakha_pk, puja_date"
echo ""

# =====================================================
# Organization re-parent approval (2 tables — existence only, no seed;
# Sakha re-parenting approval chain, owner rule 2026-10-30)
# =====================================================
echo -e "${CYAN}Organization re-parent approval${NC}"
echo "  Tables (existence only — no seed data):"
check_table_exists "organization_reparent_request"
check_table_exists "organization_reparent_step"
echo "  Key columns:"
check_column_exists "organization_reparent_request" "sakha_organization_pk"
check_column_exists "organization_reparent_request" "to_parent_organization_pk"
check_column_exists "organization_reparent_request" "request_status"
check_column_exists "organization_reparent_step" "organization_reparent_request_pk"
check_column_exists "organization_reparent_step" "step_order"
check_column_exists "organization_reparent_step" "assigned_body_master_pk"
check_column_exists "organization_reparent_step" "step_status"
echo "  FK integrity (no orphans — vacuously true until used):"
check_fk_integrity "organization_reparent_request -> organization (sakha)" \
    "SELECT COUNT(*) FROM nss.organization_reparent_request r LEFT JOIN nss.organization o ON r.sakha_organization_pk = o.organization_pk WHERE o.organization_pk IS NULL;"
check_fk_integrity "organization_reparent_request -> organization (to parent)" \
    "SELECT COUNT(*) FROM nss.organization_reparent_request r LEFT JOIN nss.organization o ON r.to_parent_organization_pk = o.organization_pk WHERE o.organization_pk IS NULL;"
check_fk_integrity "organization_reparent_step -> organization_reparent_request" \
    "SELECT COUNT(*) FROM nss.organization_reparent_step s LEFT JOIN nss.organization_reparent_request r ON s.organization_reparent_request_pk = r.organization_reparent_request_pk WHERE r.organization_reparent_request_pk IS NULL;"
check_fk_integrity "organization_reparent_step: step_role CHECK allows SOURCE_PARENT_PRESIDENT (patch 09 ran)" \
    "SELECT CASE WHEN EXISTS (SELECT 1 FROM pg_constraint WHERE conrelid = 'nss.organization_reparent_step'::regclass AND contype = 'c' AND pg_get_constraintdef(oid) LIKE '%SOURCE_PARENT_PRESIDENT%') THEN 0 ELSE 1 END;"
check_fk_integrity "organization_reparent_step -> body_master" \
    "SELECT COUNT(*) FROM nss.organization_reparent_step s LEFT JOIN nss.body_master b ON s.assigned_body_master_pk = b.body_master_pk WHERE b.body_master_pk IS NULL;"
echo ""

# =====================================================
# Patha Chakra application / membership (4 tables — existence only, no seed;
# owner 2026-12-20, ORG-BR-110..120)
# =====================================================
echo -e "${CYAN}Patha Chakra application / membership${NC}"
echo "  Tables (existence only — no seed data):"
check_table_exists "patha_chakra_application"
check_table_exists "patha_chakra_application_member"
check_table_exists "patha_chakra_member"
check_table_exists "patha_chakra_history"
echo "  Key columns:"
check_column_exists "patha_chakra_application" "application_status"
check_column_exists "patha_chakra_application" "round_no"
check_column_exists "patha_chakra_application_member" "answer"
check_column_exists "patha_chakra_member" "member_status"
check_column_exists "patha_chakra_history" "event_code"
echo "  FK integrity (no orphans — vacuously true until used):"
check_fk_integrity "patha_chakra_member -> organization" \
    "SELECT COUNT(*) FROM nss.patha_chakra_member m LEFT JOIN nss.organization o ON m.organization_pk = o.organization_pk WHERE o.organization_pk IS NULL;"
check_fk_integrity "patha_chakra_application_member -> patha_chakra_application" \
    "SELECT COUNT(*) FROM nss.patha_chakra_application_member m LEFT JOIN nss.patha_chakra_application a ON m.patha_chakra_application_pk = a.patha_chakra_application_pk WHERE a.patha_chakra_application_pk IS NULL;"
check_fk_integrity "patha_chakra guards installed (15_patha_chakra_guards.sql ran)" \
    "SELECT 3 - COUNT(*) FROM pg_trigger WHERE tgname IN ('trg_patha_chakra_member_guard', 'trg_patha_chakra_application_guard', 'trg_patha_chakra_history_append_only') AND NOT tgisinternal;"
echo ""

# =====================================================
# Module 10: Assets & Property (7 tables, Module #22, Tier 6 — existence only,
# reference data delivered by the idempotent patches)
# =====================================================
echo -e "${CYAN}Module 10: Assets & Property${NC}"
echo "  Tables (existence only — runtime data, no seed rows):"
check_table_exists "property"
check_table_exists "asset"
check_table_exists "custodianship"
check_table_exists "property_statutory_record"
check_table_exists "maintenance_record"
check_table_exists "property_document"
check_table_exists "asset_document"

echo "  Key columns:"
check_column_exists "property" "property_id"
check_column_exists "property" "property_type_master_data_pk"
check_column_exists "property" "status"
check_column_exists "asset" "asset_id"
check_column_exists "asset" "asset_type_master_data_pk"
check_column_exists "asset" "status"
check_column_exists "property" "belongs_to_organization_pk"
check_column_exists "asset" "belongs_to_organization_pk"
check_column_exists "property" "acquisition_method_master_data_pk"
check_column_exists "asset" "acquisition_method_master_data_pk"
check_column_exists "custodianship" "custodian_organization_pk"
check_column_exists "custodianship" "effective_from"
check_column_exists "custodianship" "end_reason_master_data_pk"
check_column_exists "property_statutory_record" "obligation_type_master_data_pk"
check_column_exists "maintenance_record" "maintenance_type_master_data_pk"
check_column_exists "property_document" "document_master_pk"
check_column_exists "asset_document" "document_master_pk"

echo "  Patch-delivered objects, FK integrity and invariants (no orphans / violations — vacuously true until used):"
check_fk_integrity "property -> master_data (property type)" \
    "SELECT COUNT(*) FROM nss.property p LEFT JOIN nss.master_data md ON p.property_type_master_data_pk = md.master_data_pk WHERE md.master_data_pk IS NULL;"
check_fk_integrity "asset -> master_data (asset type)" \
    "SELECT COUNT(*) FROM nss.asset a LEFT JOIN nss.master_data md ON a.asset_type_master_data_pk = md.master_data_pk WHERE md.master_data_pk IS NULL;"
check_fk_integrity "custodianship -> property" \
    "SELECT COUNT(*) FROM nss.custodianship c LEFT JOIN nss.property p ON c.property_pk = p.property_pk WHERE c.property_pk IS NOT NULL AND p.property_pk IS NULL;"
check_fk_integrity "custodianship -> asset" \
    "SELECT COUNT(*) FROM nss.custodianship c LEFT JOIN nss.asset a ON c.asset_pk = a.asset_pk WHERE c.asset_pk IS NOT NULL AND a.asset_pk IS NULL;"
check_fk_integrity "custodianship -> organization (custodian)" \
    "SELECT COUNT(*) FROM nss.custodianship c LEFT JOIN nss.organization o ON c.custodian_organization_pk = o.organization_pk WHERE o.organization_pk IS NULL;"
check_fk_integrity "custodianship: property XOR asset (AP-019)" \
    "SELECT COUNT(*) FROM nss.custodianship WHERE (property_pk IS NULL) = (asset_pk IS NULL);"
check_fk_integrity "custodianship: at most one ACTIVE per property/asset (AP-017)" \
    "SELECT COUNT(*) FROM (SELECT COALESCE(property_pk, asset_pk) FROM nss.custodianship WHERE status = 'ACTIVE' AND is_active = TRUE GROUP BY 1 HAVING COUNT(*) > 1) d;"
check_fk_integrity "property_statutory_record -> property" \
    "SELECT COUNT(*) FROM nss.property_statutory_record r LEFT JOIN nss.property p ON r.property_pk = p.property_pk WHERE p.property_pk IS NULL;"
check_fk_integrity "maintenance_record: property XOR asset" \
    "SELECT COUNT(*) FROM nss.maintenance_record WHERE (property_pk IS NULL) = (asset_pk IS NULL);"
check_fk_integrity "property_document -> document_master" \
    "SELECT COUNT(*) FROM nss.property_document d LEFT JOIN nss.document_master dm ON d.document_master_pk = dm.document_master_pk WHERE dm.document_master_pk IS NULL;"
check_fk_integrity "asset_document -> document_master" \
    "SELECT COUNT(*) FROM nss.asset_document d LEFT JOIN nss.document_master dm ON d.document_master_pk = dm.document_master_pk WHERE dm.document_master_pk IS NULL;"
check_fk_integrity "Assets & Property guard triggers present (08_assets_property_guards.sql ran)" \
    "SELECT 3 - COUNT(*) FROM pg_trigger WHERE NOT tgisinternal AND tgname IN ('trg_property_guard', 'trg_asset_guard', 'trg_custodianship_guard');"
check_fk_integrity "Assets & Property id sequences PROPERTY + ASSET present (reference-data patch ran)" \
    "SELECT 2 - COUNT(*) FROM nss.id_sequence_master WHERE sequence_code IN ('PROPERTY', 'ASSET');"
check_fk_integrity "Assets & Property master categories seeded with values (reference-data patch ran)" \
    "SELECT 7 - COUNT(DISTINCT mc.category_code) FROM nss.master_category mc JOIN nss.master_data md ON md.master_category_pk = mc.master_category_pk WHERE mc.category_code IN ('PROPERTY_TYPE', 'ASSET_TYPE', 'CUSTODIANSHIP_END_REASON', 'STATUTORY_OBLIGATION_TYPE', 'MAINTENANCE_TYPE', 'ASSET_PROPERTY_DOCUMENT_RELATIONSHIP', 'ACQUISITION_METHOD');"
check_fk_integrity "ASSET_MANAGE actively granted to >= 4 roles (permissions patch ran; owner decision 2026-11-02: ADMIN/KENDRA/SAKHA/PATHA_CHAKRA only)" \
    "SELECT GREATEST(4 - COUNT(*), 0) FROM nss.role_permission rp JOIN nss.permission_master pm ON pm.permission_master_pk = rp.permission_master_pk WHERE pm.permission_code = 'ASSET_MANAGE' AND rp.is_active = TRUE;"
check_fk_integrity "ASSET_VIEW actively granted to >= 8 roles (permissions patch ran)" \
    "SELECT GREATEST(8 - COUNT(*), 0) FROM nss.role_permission rp JOIN nss.permission_master pm ON pm.permission_master_pk = rp.permission_master_pk WHERE pm.permission_code = 'ASSET_VIEW' AND rp.is_active = TRUE;"
check_fk_integrity "Assets & Property: the 4 withdrawn grants are NOT active (Mahila VIEW+MANAGE, Anchalika/Zilla MANAGE - 06_assets_property_permissions_revoke_patch.sql ran)" \
    "SELECT COUNT(*) FROM nss.role_permission rp JOIN nss.role_master rm ON rm.role_master_pk = rp.role_master_pk JOIN nss.permission_master pm ON pm.permission_master_pk = rp.permission_master_pk WHERE rp.is_active = TRUE AND ((rm.role_code = 'NSS_ERP_KENDRA_MAHILA_SANGHA_ADMIN' AND pm.permission_code IN ('ASSET_VIEW', 'ASSET_MANAGE')) OR (rm.role_code IN ('NSS_ERP_ANCHALIKA_ADMIN', 'NSS_ERP_ZILLA_ADMIN') AND pm.permission_code = 'ASSET_MANAGE'));"
check_fk_integrity "PERSON_VIEW_SENSITIVE is NOT active for NSS_ERP_AUDITOR (07_person_view_sensitive_auditor_revoke_patch.sql ran, GDR-011)" \
    "SELECT COUNT(*) FROM nss.role_permission rp JOIN nss.role_master rm ON rm.role_master_pk = rp.role_master_pk JOIN nss.permission_master pm ON pm.permission_master_pk = rp.permission_master_pk WHERE rp.is_active = TRUE AND rm.role_code = 'NSS_ERP_AUDITOR' AND pm.permission_code = 'PERSON_VIEW_SENSITIVE';"
check_fk_integrity "PERSON_VIEW_SENSITIVE active for NSS_ERP_ADMIN" \
    "SELECT CASE WHEN EXISTS (SELECT 1 FROM nss.role_permission rp JOIN nss.role_master rm ON rm.role_master_pk = rp.role_master_pk JOIN nss.permission_master pm ON pm.permission_master_pk = rp.permission_master_pk WHERE rp.is_active = TRUE AND rm.role_code = 'NSS_ERP_ADMIN' AND pm.permission_code = 'PERSON_VIEW_SENSITIVE') THEN 0 ELSE 1 END;"
check_fk_integrity "property -> organization (belongs-to)" \
    "SELECT COUNT(*) FROM nss.property p LEFT JOIN nss.organization o ON p.belongs_to_organization_pk = o.organization_pk WHERE p.belongs_to_organization_pk IS NOT NULL AND o.organization_pk IS NULL;"
check_fk_integrity "asset -> organization (belongs-to)" \
    "SELECT COUNT(*) FROM nss.asset a LEFT JOIN nss.organization o ON a.belongs_to_organization_pk = o.organization_pk WHERE a.belongs_to_organization_pk IS NOT NULL AND o.organization_pk IS NULL;"
check_fk_integrity "Assets & Property: fn_is_asset_custodian_org_type() + custodian-eligibility trigger present (09_asset_custodian_org_type_function.sql ran)" \
    "SELECT CASE WHEN EXISTS (SELECT 1 FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace WHERE n.nspname = 'nss' AND p.proname = 'fn_is_asset_custodian_org_type') AND EXISTS (SELECT 1 FROM pg_trigger WHERE NOT tgisinternal AND tgname = 'trg_custodianship_custodian_guard' AND tgrelid = 'nss.custodianship'::regclass) THEN 0 ELSE 1 END;"
check_fk_integrity "property -> master_data (acquisition method)" \
    "SELECT COUNT(*) FROM nss.property p LEFT JOIN nss.master_data md ON p.acquisition_method_master_data_pk = md.master_data_pk WHERE p.acquisition_method_master_data_pk IS NOT NULL AND md.master_data_pk IS NULL;"
check_fk_integrity "asset -> master_data (acquisition method)" \
    "SELECT COUNT(*) FROM nss.asset a LEFT JOIN nss.master_data md ON a.acquisition_method_master_data_pk = md.master_data_pk WHERE a.acquisition_method_master_data_pk IS NOT NULL AND md.master_data_pk IS NULL;"
check_fk_integrity "ACQUISITION_METHOD master category seeded with values (reference-data patch ran)" \
    "SELECT CASE WHEN EXISTS (SELECT 1 FROM nss.master_category mc JOIN nss.master_data md ON md.master_category_pk = mc.master_category_pk WHERE mc.category_code = 'ACQUISITION_METHOD') THEN 0 ELSE 1 END;"
check_fk_integrity "CUSTODIANSHIP_END_REASON has DISPOSED + RETIRED (reference-data patch ran)" \
    "SELECT 2 - COUNT(*) FROM nss.master_data md JOIN nss.master_category mc ON mc.master_category_pk = md.master_category_pk WHERE mc.category_code = 'CUSTODIANSHIP_END_REASON' AND md.value_code IN ('DISPOSED', 'RETIRED');"
check_fk_integrity "no ACTIVE custodianship on a DISPOSED property / RETIRED asset (12_assets_property_terminal_custody_patch.sql ran; GDR-010 §2F)" \
    "SELECT (SELECT COUNT(*) FROM nss.custodianship c JOIN nss.property p ON p.property_pk = c.property_pk WHERE p.status = 'DISPOSED' AND c.status = 'ACTIVE' AND c.is_active = TRUE) + (SELECT COUNT(*) FROM nss.custodianship c JOIN nss.asset a ON a.asset_pk = c.asset_pk WHERE a.status = 'RETIRED' AND c.status = 'ACTIVE' AND c.is_active = TRUE);"
check_fk_integrity "Assets & Property: terminal-record custodianship insert guard present (08_assets_property_guards.sql ran)" \
    "SELECT 1 - COUNT(*) FROM pg_trigger WHERE NOT tgisinternal AND tgname = 'trg_custodianship_terminal_guard' AND tgrelid = 'nss.custodianship'::regclass;"
check_warn_count "Assets & Property: existing custodianships held by a NON-eligible (conceptual/wing/Advisory Board) organization (GDR-010 §2C, not auto-repaired)" \
    "SELECT COUNT(*) FROM nss.custodianship c JOIN nss.organization o ON o.organization_pk = c.custodian_organization_pk JOIN nss.master_data md ON md.master_data_pk = o.organization_type_master_data_pk WHERE c.is_active = TRUE AND NOT nss.fn_is_asset_custodian_org_type(md.value_code);"

check_no_duplicates "property" "property_id"
check_no_duplicates "asset" "asset_id"
echo ""

# =====================================================
# Module 11: Live refresh (1 table, cross-cutting, owner decision 2026-11-03)
# =====================================================
echo -e "${CYAN}Module 11: Live refresh${NC}"
check_table_exists "live_change_marker"
check_column_exists "live_change_marker" "table_name"
check_column_exists "live_change_marker" "change_seq"
check_fk_integrity "live_change_marker: change-marker triggers present (02_live_change_triggers.sql ran)" \
    "SELECT 1 - LEAST(1, COUNT(*)) FROM pg_trigger WHERE NOT tgisinternal AND tgname = 'trg_live_change_marker';"
check_warn_count "live_change_marker: watched tables whose trigger has no marker row (re-run the build)" \
    "SELECT COUNT(*) FROM pg_trigger g JOIN pg_class c ON c.oid = g.tgrelid JOIN pg_namespace n ON n.oid = c.relnamespace WHERE n.nspname = 'nss' AND g.tgname = 'trg_live_change_marker' AND NOT g.tgisinternal AND NOT EXISTS (SELECT 1 FROM nss.live_change_marker m WHERE m.table_name = c.relname);"
check_fk_integrity "live_change_marker is NOT audited (excluded in 15_audit_trigger.sql)" \
    "SELECT COUNT(*) FROM pg_trigger WHERE NOT tgisinternal AND tgrelid = 'nss.live_change_marker'::regclass AND tgname LIKE 'trg_audit_%';"
echo ""

# =====================================================
# Audit-actor foreign keys (Phase 13c, owner decision 2026-11-04)
# =====================================================
echo -e "${CYAN}--- Audit-actor FKs ---${NC}"
check_warn_count "audit actor columns (*_by_sangha_sevi_pk) WITHOUT a foreign key to sangha_sevi (re-run the build: Phase 13c, ddl/13_audit_actor_fk)" \
    "SELECT COUNT(*) FROM pg_attribute a JOIN pg_class c ON c.oid = a.attrelid JOIN pg_namespace n ON n.oid = c.relnamespace WHERE n.nspname = 'nss' AND c.relkind IN ('r','p') AND a.attnum > 0 AND NOT a.attisdropped AND a.attname LIKE '%\_by\_sangha\_sevi\_pk' AND NOT EXISTS (SELECT 1 FROM pg_constraint k WHERE k.conrelid = c.oid AND k.contype = 'f' AND k.confrelid = 'nss.sangha_sevi'::regclass AND k.conkey = ARRAY[a.attnum]::smallint[]);"
check_warn_count "audit actor FKs still NOT VALID (dangling actor values exist; find them with the diagnostic SELECT in database/scripts/README.md, fix, re-run the build)" \
    "SELECT COUNT(*) FROM pg_constraint k JOIN pg_class c ON c.oid = k.conrelid JOIN pg_namespace n ON n.oid = c.relnamespace JOIN pg_attribute a ON a.attrelid = c.oid AND a.attnum = k.conkey[1] WHERE n.nspname = 'nss' AND k.contype = 'f' AND k.confrelid = 'nss.sangha_sevi'::regclass AND NOT k.convalidated AND a.attname LIKE '%\_by\_sangha\_sevi\_pk';"
echo ""

# =====================================================
# Module 10: Finance (25 tables, Tier 12 — existence and key columns; the initial Financial Year, PAYMENT_METHOD
# master data and FINANCE_* permissions come from the idempotent patches)
# =====================================================
echo -e "${CYAN}Module 10: Finance${NC}"
echo "  Tables (existence only):"
check_table_exists "financial_year"
check_table_exists "financial_scope"
check_table_exists "fund_master"
check_table_exists "financial_transaction"
check_table_exists "financial_receipt"
check_table_exists "financial_payment"
check_table_exists "financial_transfer"
check_table_exists "financial_account"
check_table_exists "finance_head"
check_table_exists "upi_payment_request"
check_table_exists "finance_gateway_event"
check_table_exists "finance_disbursement_authority"
check_table_exists "finance_transaction_bill"
check_table_exists "finance_approval_step"
check_table_exists "finance_approval_policy"
check_table_exists "upi_payment_request_line"
check_table_exists "finance_budget"
check_table_exists "finance_budget_line"
check_table_exists "finance_sinking_reimbursement"
check_table_exists "finance_sinking_reimbursement_entry"
check_table_exists "finance_year_closing"
check_table_exists "finance_year_audit"
check_table_exists "finance_transfer_approval_step"
check_table_exists "finance_approval_rule"
check_table_exists "finance_approval_rule_change"

check_column_exists "financial_scope" "scope_code"
check_column_exists "financial_scope" "organization_pk"
check_column_exists "fund_master" "financial_scope_pk"
check_column_exists "financial_transaction" "financial_year_pk"
check_column_exists "financial_transaction" "financial_scope_pk"
check_column_exists "financial_transaction" "amount"
check_column_exists "financial_receipt" "payment_method_master_data_pk"
check_column_exists "financial_payment" "payment_method_master_data_pk"
check_column_exists "financial_transfer" "source_scope_pk"
check_column_exists "financial_transfer" "destination_scope_pk"
check_column_exists "financial_account" "organization_pk"
check_column_exists "financial_account" "upi_vpa"
check_column_exists "financial_account" "gateway_credential_ref"
check_column_exists "finance_head" "organization_pk"
check_column_exists "finance_head" "head_code"
check_column_exists "finance_head" "direction"
check_column_exists "finance_head" "collection_account_pk"
check_column_exists "financial_transaction" "finance_head_pk"
check_column_exists "upi_payment_request" "financial_account_pk"
check_column_exists "upi_payment_request" "provider_order_id"
check_column_exists "finance_gateway_event" "event_id"
check_column_exists "finance_gateway_event" "signature_valid"
check_column_exists "finance_disbursement_authority" "resolution_reference"
check_column_exists "finance_disbursement_authority" "treasurer_person_pk"
check_column_exists "finance_disbursement_authority" "secretary_person_pk"
check_column_exists "finance_head" "skips_approval"
check_column_exists "finance_head" "treasurer_limit"
check_column_exists "finance_head" "requires_member"
check_column_exists "finance_transaction_bill" "financial_transaction_pk"
check_column_exists "finance_approval_step" "decided_by_person_pk"
check_column_exists "finance_approval_policy" "default_treasurer_limit"
check_column_exists "upi_payment_request_line" "upi_payment_request_pk"
check_column_exists "finance_budget" "financial_year_pk"
check_column_exists "finance_budget_line" "finance_budget_pk"
check_column_exists "finance_sinking_reimbursement" "expenditure_transaction_pk"
check_column_exists "finance_sinking_reimbursement_entry" "finance_sinking_reimbursement_pk"
check_column_exists "finance_year_closing" "financial_year_pk"
check_column_exists "finance_year_audit" "financial_year_pk"
check_column_exists "finance_year_closing" "organization_pk"
check_column_exists "finance_year_audit" "organization_pk"
check_column_exists "finance_approval_policy" "organization_pk"
check_column_exists "finance_budget_line" "finance_head_pk"
check_column_exists "upi_payment_request_line" "finance_head_pk"
check_column_exists "upi_payment_request_line" "financial_scope_pk"
check_column_exists "finance_sinking_reimbursement_entry" "financial_transaction_pk"
check_column_exists "finance_transfer_approval_step" "financial_transfer_pk"
check_column_exists "finance_transfer_approval_step" "decided_by_person_pk"
check_column_exists "finance_approval_rule" "record_kind"
check_column_exists "finance_approval_rule" "organization_pk"
check_column_exists "finance_approval_rule" "body_type_master_pk"
check_column_exists "finance_approval_rule" "superseded_at"
check_column_exists "finance_approval_rule_change" "record_kind"
check_column_exists "finance_approval_rule_change" "proposed_by_person_pk"

check_fk_integrity "financial_scope -> financial_year" \
    "SELECT COUNT(*) FROM nss.financial_scope c LEFT JOIN nss.financial_year p ON c.financial_year_pk = p.financial_year_pk WHERE c.financial_year_pk IS NOT NULL AND p.financial_year_pk IS NULL;"   # nullable: a scope may span years
check_fk_integrity "fund_master -> financial_scope" \
    "SELECT COUNT(*) FROM nss.fund_master c LEFT JOIN nss.financial_scope p ON c.financial_scope_pk = p.financial_scope_pk WHERE p.financial_scope_pk IS NULL;"
check_fk_integrity "financial_transaction -> financial_year" \
    "SELECT COUNT(*) FROM nss.financial_transaction c LEFT JOIN nss.financial_year p ON c.financial_year_pk = p.financial_year_pk WHERE p.financial_year_pk IS NULL;"
check_fk_integrity "financial_transaction -> financial_scope" \
    "SELECT COUNT(*) FROM nss.financial_transaction c LEFT JOIN nss.financial_scope p ON c.financial_scope_pk = p.financial_scope_pk WHERE p.financial_scope_pk IS NULL;"
check_fk_integrity "financial_receipt -> financial_transaction" \
    "SELECT COUNT(*) FROM nss.financial_receipt c LEFT JOIN nss.financial_transaction p ON c.financial_transaction_pk = p.financial_transaction_pk WHERE p.financial_transaction_pk IS NULL;"
check_fk_integrity "financial_payment -> financial_transaction" \
    "SELECT COUNT(*) FROM nss.financial_payment c LEFT JOIN nss.financial_transaction p ON c.financial_transaction_pk = p.financial_transaction_pk WHERE p.financial_transaction_pk IS NULL;"
check_fk_integrity "financial_transfer -> financial_scope (source)" \
    "SELECT COUNT(*) FROM nss.financial_transfer c LEFT JOIN nss.financial_scope p ON c.source_scope_pk = p.financial_scope_pk WHERE p.financial_scope_pk IS NULL;"
check_fk_integrity "financial_transfer -> financial_scope (destination)" \
    "SELECT COUNT(*) FROM nss.financial_transfer c LEFT JOIN nss.financial_scope p ON c.destination_scope_pk = p.financial_scope_pk WHERE p.financial_scope_pk IS NULL;"
check_fk_integrity "financial_account -> organization" \
    "SELECT COUNT(*) FROM nss.financial_account c LEFT JOIN nss.organization p ON c.organization_pk = p.organization_pk WHERE c.organization_pk IS NOT NULL AND p.organization_pk IS NULL;"
check_fk_integrity "finance_head -> financial_account (collection)" \
    "SELECT COUNT(*) FROM nss.finance_head c LEFT JOIN nss.financial_account p ON c.collection_account_pk = p.financial_account_pk WHERE c.collection_account_pk IS NOT NULL AND p.financial_account_pk IS NULL;"
check_fk_integrity "financial_transaction -> finance_head" \
    "SELECT COUNT(*) FROM nss.financial_transaction c LEFT JOIN nss.finance_head p ON c.finance_head_pk = p.finance_head_pk WHERE c.finance_head_pk IS NOT NULL AND p.finance_head_pk IS NULL;"
check_fk_integrity "upi_payment_request -> financial_account" \
    "SELECT COUNT(*) FROM nss.upi_payment_request c LEFT JOIN nss.financial_account p ON c.financial_account_pk = p.financial_account_pk WHERE c.financial_account_pk IS NOT NULL AND p.financial_account_pk IS NULL;"
check_fk_integrity "upi_payment_request -> finance_head" \
    "SELECT COUNT(*) FROM nss.upi_payment_request c LEFT JOIN nss.finance_head p ON c.finance_head_pk = p.finance_head_pk WHERE c.finance_head_pk IS NOT NULL AND p.finance_head_pk IS NULL;"
check_fk_integrity "finance_gateway_event -> upi_payment_request" \
    "SELECT COUNT(*) FROM nss.finance_gateway_event c LEFT JOIN nss.upi_payment_request p ON c.upi_payment_request_pk = p.upi_payment_request_pk WHERE c.upi_payment_request_pk IS NOT NULL AND p.upi_payment_request_pk IS NULL;"
check_fk_integrity "finance_disbursement_authority -> financial_payment" \
    "SELECT COUNT(*) FROM nss.finance_disbursement_authority c LEFT JOIN nss.financial_payment p ON c.financial_payment_pk = p.financial_payment_pk WHERE c.financial_payment_pk IS NOT NULL AND p.financial_payment_pk IS NULL;"
check_fk_integrity "finance_disbursement_authority -> financial_transfer" \
    "SELECT COUNT(*) FROM nss.finance_disbursement_authority c LEFT JOIN nss.financial_transfer p ON c.financial_transfer_pk = p.financial_transfer_pk WHERE c.financial_transfer_pk IS NOT NULL AND p.financial_transfer_pk IS NULL;"
check_fk_integrity "no COMPLETED Kendra/Mahila disbursement without both the Treasurer and the Secretary signature" \
    "SELECT COUNT(*) FROM nss.finance_disbursement_authority a LEFT JOIN nss.financial_payment py ON py.financial_payment_pk = a.financial_payment_pk LEFT JOIN nss.financial_transfer tr ON tr.financial_transfer_pk = a.financial_transfer_pk WHERE (py.status = 'COMPLETED' OR tr.status = 'COMPLETED') AND (a.treasurer_signed_at IS NULL OR a.secretary_signed_at IS NULL);"
check_fk_integrity "DISBURSEMENT_PURPOSE master_data present (disbursement purpose patch ran)" \
    "SELECT CASE WHEN (SELECT COUNT(*) FROM nss.master_data md JOIN nss.master_category mc ON mc.master_category_pk = md.master_category_pk WHERE mc.category_code = 'DISBURSEMENT_PURPOSE') >= 20 THEN 0 ELSE 1 END;"
check_fk_integrity "every transaction has a finance head (heads structure patch ran)" \
    "SELECT COUNT(*) FROM nss.financial_transaction WHERE finance_head_pk IS NULL;"
check_fk_integrity "no UPI-enabled head without a collection scope and account" \
    "SELECT COUNT(*) FROM nss.finance_head WHERE allow_upi AND (collection_scope_pk IS NULL OR collection_account_pk IS NULL);"
check_fk_integrity "no PAID UPI request left unposted without a review reason" \
    "SELECT COUNT(*) FROM nss.upi_payment_request WHERE status = 'PAID' AND financial_transaction_pk IS NULL AND review_reason IS NULL;"
check_fk_integrity "Kendra template finance heads present (head templates patch ran)" \
    "SELECT CASE WHEN (SELECT COUNT(*) FROM nss.finance_head WHERE organization_pk IS NULL) >= 12 THEN 0 ELSE 1 END;"
check_fk_integrity "PAYMENT_METHOD master_data present (reference-data patch ran)" \
    "SELECT CASE WHEN EXISTS (SELECT 1 FROM nss.master_data md JOIN nss.master_category mc ON mc.master_category_pk = md.master_category_pk WHERE mc.category_code = 'PAYMENT_METHOD' AND md.value_code = 'UPI') THEN 0 ELSE 1 END;"
check_fk_integrity "FINANCE_* permissions present (permissions patch ran)" \
    "SELECT CASE WHEN (SELECT COUNT(*) FROM nss.permission_master WHERE permission_code LIKE 'FINANCE\_%') = 4 THEN 0 ELSE 1 END;"
check_fk_integrity "finance_transaction_bill -> financial_transaction" \
    "SELECT COUNT(*) FROM nss.finance_transaction_bill b LEFT JOIN nss.financial_transaction t ON b.financial_transaction_pk = t.financial_transaction_pk WHERE t.financial_transaction_pk IS NULL;"
check_fk_integrity "finance_approval_step -> financial_transaction" \
    "SELECT COUNT(*) FROM nss.finance_approval_step s LEFT JOIN nss.financial_transaction t ON s.financial_transaction_pk = t.financial_transaction_pk WHERE t.financial_transaction_pk IS NULL;"
check_fk_integrity "upi_payment_request_line -> upi_payment_request" \
    "SELECT COUNT(*) FROM nss.upi_payment_request_line l LEFT JOIN nss.upi_payment_request p ON l.upi_payment_request_pk = p.upi_payment_request_pk WHERE p.upi_payment_request_pk IS NULL;"
check_fk_integrity "upi_payment_request_line -> finance_head" \
    "SELECT COUNT(*) FROM nss.upi_payment_request_line l LEFT JOIN nss.finance_head h ON l.finance_head_pk = h.finance_head_pk WHERE h.finance_head_pk IS NULL;"
check_fk_integrity "finance_approval_policy -> organization" \
    "SELECT COUNT(*) FROM nss.finance_approval_policy a LEFT JOIN nss.organization o ON a.organization_pk = o.organization_pk WHERE o.organization_pk IS NULL;"
check_fk_integrity "finance_budget -> financial_year" \
    "SELECT COUNT(*) FROM nss.finance_budget b LEFT JOIN nss.financial_year y ON b.financial_year_pk = y.financial_year_pk WHERE y.financial_year_pk IS NULL;"
check_fk_integrity "finance_budget_line -> finance_budget" \
    "SELECT COUNT(*) FROM nss.finance_budget_line l LEFT JOIN nss.finance_budget b ON l.finance_budget_pk = b.finance_budget_pk WHERE b.finance_budget_pk IS NULL;"
check_fk_integrity "finance_budget_line -> finance_head" \
    "SELECT COUNT(*) FROM nss.finance_budget_line l LEFT JOIN nss.finance_head h ON l.finance_head_pk = h.finance_head_pk WHERE h.finance_head_pk IS NULL;"
check_fk_integrity "finance_sinking_reimbursement_entry -> finance_sinking_reimbursement" \
    "SELECT COUNT(*) FROM nss.finance_sinking_reimbursement_entry e LEFT JOIN nss.finance_sinking_reimbursement r ON e.finance_sinking_reimbursement_pk = r.finance_sinking_reimbursement_pk WHERE r.finance_sinking_reimbursement_pk IS NULL;"
check_fk_integrity "finance_sinking_reimbursement_entry -> financial_transaction" \
    "SELECT COUNT(*) FROM nss.finance_sinking_reimbursement_entry e LEFT JOIN nss.financial_transaction t ON e.financial_transaction_pk = t.financial_transaction_pk WHERE t.financial_transaction_pk IS NULL;"
check_fk_integrity "finance_year_closing -> financial_year" \
    "SELECT COUNT(*) FROM nss.finance_year_closing c LEFT JOIN nss.financial_year y ON c.financial_year_pk = y.financial_year_pk WHERE y.financial_year_pk IS NULL;"
check_fk_integrity "finance_year_closing -> organization" \
    "SELECT COUNT(*) FROM nss.finance_year_closing c LEFT JOIN nss.organization o ON c.organization_pk = o.organization_pk WHERE o.organization_pk IS NULL;"
check_fk_integrity "finance_year_audit -> financial_year" \
    "SELECT COUNT(*) FROM nss.finance_year_audit a LEFT JOIN nss.financial_year y ON a.financial_year_pk = y.financial_year_pk WHERE y.financial_year_pk IS NULL;"
check_fk_integrity "finance_year_audit -> organization" \
    "SELECT COUNT(*) FROM nss.finance_year_audit a LEFT JOIN nss.organization o ON a.organization_pk = o.organization_pk WHERE o.organization_pk IS NULL;"
check_fk_integrity "finance_transfer_approval_step -> financial_transfer" \
    "SELECT COUNT(*) FROM nss.finance_transfer_approval_step s LEFT JOIN nss.financial_transfer t ON s.financial_transfer_pk = t.financial_transfer_pk WHERE t.financial_transfer_pk IS NULL;"
check_fk_integrity "finance_approval_rule -> body_type_master" \
    "SELECT COUNT(*) FROM nss.finance_approval_rule r LEFT JOIN nss.body_type_master b ON r.body_type_master_pk = b.body_type_master_pk WHERE b.body_type_master_pk IS NULL;"
check_fk_integrity "finance_approval_rule -> organization" \
    "SELECT COUNT(*) FROM nss.finance_approval_rule r LEFT JOIN nss.organization o ON r.organization_pk = o.organization_pk WHERE r.organization_pk IS NOT NULL AND o.organization_pk IS NULL;"
check_fk_integrity "finance_approval_rule_change -> organization" \
    "SELECT COUNT(*) FROM nss.finance_approval_rule_change c LEFT JOIN nss.organization o ON c.organization_pk = o.organization_pk WHERE c.organization_pk IS NOT NULL AND o.organization_pk IS NULL;"
check_fk_integrity "finance approval rules seeded (approval rule seed ran: at least one current level-default rule)" \
    "SELECT CASE WHEN EXISTS (SELECT 1 FROM nss.finance_approval_rule WHERE organization_pk IS NULL AND superseded_at IS NULL AND is_active) THEN 0 ELSE 1 END;"
echo "  Seed (initial Financial Year from the reference-data patch):"
check_row_count "financial_year" 1
echo "  Unique constraints:"
check_no_duplicates "financial_transaction" "transaction_reference"
check_no_duplicates "financial_year" "year_code"
echo ""

# =====================================================
# User Guide (Phase 11j, ddl/15_guide + seed/15_guide) — owner request 2026-12-04
# =====================================================
echo -e "${CYAN}--- User Guide (Phase 11j) ---${NC}"
echo "  Tables and columns:"
check_table_exists "guide_topic"
check_table_exists "guide_step"
check_table_exists "guide_faq"
check_column_exists "guide_topic" "topic_code"
check_column_exists "guide_topic" "audience"
check_column_exists "guide_topic" "permission_code"
check_column_exists "guide_step" "guide_topic_pk"
check_column_exists "guide_step" "screenshot_file"
check_column_exists "guide_faq" "faq_code"
check_column_exists "guide_faq" "permission_code"
echo "  Foreign keys:"
check_fk_integrity "guide_step -> guide_topic" \
    "SELECT COUNT(*) FROM nss.guide_step s LEFT JOIN nss.guide_topic t ON s.guide_topic_pk = t.guide_topic_pk WHERE t.guide_topic_pk IS NULL;"
check_fk_integrity "guide_topic -> permission_master" \
    "SELECT COUNT(*) FROM nss.guide_topic t LEFT JOIN nss.permission_master p ON t.permission_code = p.permission_code WHERE t.permission_code IS NOT NULL AND p.permission_code IS NULL;"
check_fk_integrity "guide_faq -> permission_master" \
    "SELECT COUNT(*) FROM nss.guide_faq f LEFT JOIN nss.permission_master p ON f.permission_code = p.permission_code WHERE f.permission_code IS NOT NULL AND p.permission_code IS NULL;"
echo "  Content rules:"
check_fk_integrity "every active guide topic has at least one step (guide content patches ran)" \
    "SELECT COUNT(*) FROM nss.guide_topic t WHERE t.is_active AND NOT EXISTS (SELECT 1 FROM nss.guide_step s WHERE s.guide_topic_pk = t.guide_topic_pk AND s.is_active);"
check_fk_integrity "English guide topics and FAQs both present (guide content patches ran)" \
    "SELECT CASE WHEN (SELECT COUNT(*) FROM nss.guide_topic WHERE is_active AND language_code = 'en') > 0 AND (SELECT COUNT(*) FROM nss.guide_faq WHERE is_active AND language_code = 'en') > 0 THEN 0 ELSE 1 END;"
echo "  Seed (English content patches; minimums only WARN):"
check_row_count "guide_topic" 240
check_row_count "guide_step" 1900
check_row_count "guide_faq" 135
echo "  Unique constraints:"
check_no_duplicates "guide_faq" "faq_code, language_code"
check_no_duplicates "guide_topic" "topic_code, language_code"
echo ""

# =====================================================
# Notice board (Phase 11k, ddl/17_notices) — owner request 2026-12-21 (existence + key columns; no seed rows)
# =====================================================
echo -e "${CYAN}--- Notice board (Phase 11k) ---${NC}"
echo "  Tables and columns:"
check_table_exists "notice"
check_table_exists "notice_target"
check_table_exists "notice_link"
check_table_exists "notice_attachment"
check_table_exists "notice_seen"
check_column_exists "notice" "is_pinned"
check_column_exists "notice" "notice_status"
check_column_exists "notice_target" "include_sub_organizations"
check_column_exists "notice_attachment" "file_data"
echo "  Integrity:"
check_fk_integrity "notice_target -> notice" \
    "SELECT COUNT(*) FROM nss.notice_target t LEFT JOIN nss.notice n ON t.notice_pk = n.notice_pk WHERE n.notice_pk IS NULL;"
check_fk_integrity "every PUBLISHED notice has an active target" \
    "SELECT COUNT(*) FROM nss.notice n WHERE n.notice_status = 'PUBLISHED' AND n.is_active AND NOT EXISTS (SELECT 1 FROM nss.notice_target t WHERE t.notice_pk = n.notice_pk AND t.is_active);"
check_fk_integrity "notice guards installed (06_notice_guards.sql ran)" \
    "SELECT 4 - COUNT(*) FROM pg_trigger WHERE tgname IN ('trg_notice_status_guard', 'trg_notice_content_guard') AND NOT tgisinternal AND tgrelid::regclass::text LIKE '%notice%';"
check_fk_integrity "NOTICE sequence and NOTICE_MANAGE permission present (patches ran)" \
    "SELECT CASE WHEN EXISTS (SELECT 1 FROM nss.id_sequence_master WHERE sequence_code = 'NOTICE') AND EXISTS (SELECT 1 FROM nss.permission_master WHERE permission_code = 'NOTICE_MANAGE') THEN 0 ELSE 1 END;"
echo ""

# =====================================================
# Settings (Phase 11l, ddl/18_settings) — owner decisions 2026-12-28 (existence + key columns; no seed rows)
# =====================================================
echo -e "${CYAN}--- Settings (Phase 11l) ---${NC}"
echo "  Tables and columns:"
check_table_exists "runtime_setting"
check_table_exists "notification_preference"
check_table_exists "notification_phone_channel"
check_table_exists "email_outbox"
check_column_exists "runtime_setting" "value_encrypted"
check_column_exists "notification_preference" "channel"
check_column_exists "notification_phone_channel" "phone_channel"
check_column_exists "email_outbox" "send_status"
echo "  Integrity:"
check_fk_integrity "a secret setting is never stored as plain text" \
    "SELECT COUNT(*) FROM nss.runtime_setting WHERE is_secret AND value_text IS NOT NULL;"
check_fk_integrity "notification_preference -> person" \
    "SELECT COUNT(*) FROM nss.notification_preference np LEFT JOIN nss.person p ON np.person_pk = p.person_pk WHERE p.person_pk IS NULL;"
check_fk_integrity "notification_phone_channel -> person" \
    "SELECT COUNT(*) FROM nss.notification_phone_channel nc LEFT JOIN nss.person p ON nc.person_pk = p.person_pk WHERE p.person_pk IS NULL;"
echo ""

# =====================================================
# Programmes & Events (Phase 11h2, ddl/16_programmes_events + Attendance's event_attendance) — SOL-MOD21-006
# =====================================================
echo -e "${CYAN}--- Programmes & Events (Phase 11h2) ---${NC}"
echo "  Tables and columns:"
check_table_exists "programme_type"
check_table_exists "event_location"
check_table_exists "event"
check_table_exists "event_participant_type"
check_table_exists "event_day"
check_table_exists "event_session"
check_table_exists "event_history"
check_table_exists "event_registration"
check_table_exists "event_attendance_marker"
check_table_exists "event_notice_seen"
check_table_exists "event_attendance_response"
check_table_exists "event_attendance"
check_column_exists "event" "event_id"
check_column_exists "event" "organizer_organization_pk"
check_column_exists "event" "status"
check_column_exists "event_day" "day_date"
check_column_exists "event_registration" "financial_transaction_pk"
check_column_exists "event_attendance" "event_day_pk"
check_column_exists "financial_scope" "event_pk"
check_column_exists "event" "planned_income"
check_column_exists "financial_scope" "parent_scope_pk"
echo "  Foreign keys:"
check_fk_integrity "event -> programme_type" \
    "SELECT COUNT(*) FROM nss.event e LEFT JOIN nss.programme_type t ON e.programme_type_pk = t.programme_type_pk WHERE t.programme_type_pk IS NULL;"
check_fk_integrity "event -> organization (organizer)" \
    "SELECT COUNT(*) FROM nss.event e LEFT JOIN nss.organization o ON e.organizer_organization_pk = o.organization_pk WHERE o.organization_pk IS NULL;"
check_fk_integrity "event_day -> event" \
    "SELECT COUNT(*) FROM nss.event_day d LEFT JOIN nss.event e ON d.event_pk = e.event_pk WHERE e.event_pk IS NULL;"
check_fk_integrity "event_registration -> event" \
    "SELECT COUNT(*) FROM nss.event_registration r LEFT JOIN nss.event e ON r.event_pk = e.event_pk WHERE e.event_pk IS NULL;"
check_fk_integrity "event_attendance -> event_day of the same event (whole-event marks have no day)" \
    "SELECT COUNT(*) FROM nss.event_attendance a LEFT JOIN nss.event_day d ON a.event_day_pk = d.event_day_pk AND d.event_pk = a.event_pk WHERE a.event_day_pk IS NOT NULL AND d.event_day_pk IS NULL;"
check_fk_integrity "financial_scope -> event (EVENT scopes only)" \
    "SELECT COUNT(*) FROM nss.financial_scope s LEFT JOIN nss.event e ON s.event_pk = e.event_pk WHERE s.event_pk IS NOT NULL AND (e.event_pk IS NULL OR s.scope_type <> 'EVENT');"
echo "  Patch-delivered objects:"
check_fk_integrity "EVENT / EVENT_LOCATION id sequences present (reference data patch ran)" \
    "SELECT 2 - COUNT(*) FROM nss.id_sequence_master WHERE sequence_code IN ('EVENT', 'EVENT_LOCATION');"
check_fk_integrity "EVENT_PARTICIPANT_TYPE master_data present (reference data patch ran)" \
    "SELECT CASE WHEN COUNT(*) >= 4 THEN 0 ELSE 1 END FROM nss.master_data d JOIN nss.master_category c ON c.master_category_pk = d.master_category_pk WHERE c.category_code = 'EVENT_PARTICIPANT_TYPE';"
check_fk_integrity "no programme type is a meeting or organized by the Advisory Board (SOL-MOD21-006 §19)" \
    "SELECT COUNT(*) FROM nss.programme_type WHERE programme_type_code = 'ADVISORY_BOARD_MEETING' OR 'ADVISORY_BOARD' = ANY (allowed_organizer_type_codes);"
check_fk_integrity "EVENT_VIEW / EVENT_MANAGE / EVENT_CONFIGURE present (event permissions patch ran)" \
    "SELECT 3 - COUNT(*) FROM nss.permission_master WHERE permission_code IN ('EVENT_VIEW', 'EVENT_MANAGE', 'EVENT_CONFIGURE') AND is_active;"
check_fk_integrity "EVENT_MANAGE actively granted to >= 8 roles" \
    "SELECT GREATEST(8 - COUNT(*), 0) FROM nss.role_permission rp JOIN nss.permission_master p ON p.permission_master_pk = rp.permission_master_pk WHERE p.permission_code = 'EVENT_MANAGE' AND rp.is_active;"
check_fk_integrity "event guard triggers present (trg_event_guard, trg_event_history_append_only, trg_event_attendance_day_guard)" \
    "SELECT 3 - COUNT(*) FROM pg_trigger WHERE NOT tgisinternal AND tgname IN ('trg_event_guard', 'trg_event_history_append_only', 'trg_event_attendance_day_guard');"
echo "  Seed (reference data patch; minimums only WARN):"
check_row_count "programme_type" 5
echo "  Unique constraints:"
check_no_duplicates "event" "event_id"
check_no_duplicates "event_location" "location_id"
echo ""

# =====================================================
# Governance meetings (Phase 11h3, ddl/08_governance/14-20) — SOL-GOV-006
# =====================================================
echo -e "${CYAN}--- Governance meetings (Phase 11h3) ---${NC}"
echo "  Tables and columns:"
check_table_exists "governance_meeting"
check_table_exists "governance_meeting_body"
check_table_exists "governance_meeting_attendance"
check_table_exists "governance_meeting_decision"
check_table_exists "governance_meeting_history"
check_table_exists "governance_meeting_notice_seen"
check_column_exists "governance_meeting" "meeting_id"
check_column_exists "governance_meeting" "meeting_kind"
check_column_exists "governance_meeting" "event_pk"
check_column_exists "finance_budget" "resolution_decision_pk"
check_column_exists "finance_year_audit" "approval_decision_pk"
echo "  Foreign keys:"
check_fk_integrity "governance_meeting_body -> governance_meeting" \
    "SELECT COUNT(*) FROM nss.governance_meeting_body b LEFT JOIN nss.governance_meeting m ON b.governance_meeting_pk = m.governance_meeting_pk WHERE m.governance_meeting_pk IS NULL;"
check_fk_integrity "governance_meeting_body -> body_master" \
    "SELECT COUNT(*) FROM nss.governance_meeting_body b LEFT JOIN nss.body_master bm ON b.body_master_pk = bm.body_master_pk WHERE bm.body_master_pk IS NULL;"
check_fk_integrity "governance_meeting_decision -> governance_meeting" \
    "SELECT COUNT(*) FROM nss.governance_meeting_decision d LEFT JOIN nss.governance_meeting m ON d.governance_meeting_pk = m.governance_meeting_pk WHERE m.governance_meeting_pk IS NULL;"
check_fk_integrity "governance_meeting_attendance -> governance_meeting" \
    "SELECT COUNT(*) FROM nss.governance_meeting_attendance a LEFT JOIN nss.governance_meeting m ON a.governance_meeting_pk = m.governance_meeting_pk WHERE m.governance_meeting_pk IS NULL;"
check_fk_integrity "a body meeting has its convening body, a General Body meeting none" \
    "SELECT COUNT(*) FROM nss.governance_meeting m WHERE m.is_active AND ((m.meeting_kind IN ('BODY', 'COMBINED')) <> EXISTS (SELECT 1 FROM nss.governance_meeting_body b WHERE b.governance_meeting_pk = m.governance_meeting_pk AND b.is_convening AND b.is_active));"
echo "  Patch-delivered objects:"
check_fk_integrity "GOVERNANCE_MEETING / GOVERNANCE_MEETING_DECISION id sequences present (reference data patch ran)" \
    "SELECT 2 - COUNT(*) FROM nss.id_sequence_master WHERE sequence_code IN ('GOVERNANCE_MEETING', 'GOVERNANCE_MEETING_DECISION');"
check_fk_integrity "meeting guard triggers present (meeting, body, attendance / decision held, decision, history)" \
    "SELECT 6 - COUNT(*) FROM pg_trigger WHERE NOT tgisinternal AND tgname IN ('trg_governance_meeting_guard', 'trg_governance_meeting_body_guard', 'trg_governance_meeting_attendance_held', 'trg_governance_meeting_decision_held', 'trg_governance_meeting_decision_guard', 'trg_governance_meeting_history_append_only');"
echo "  Unique constraints:"
check_no_duplicates "governance_meeting" "meeting_id"
check_no_duplicates "governance_meeting_decision" "decision_id"
echo ""

# =====================================================
# Summary
# =====================================================
echo -e "${CYAN}=============================================${NC}"
echo -e "${CYAN}  VALIDATION RESULTS${NC}"
echo -e "${CYAN}=============================================${NC}"
echo -e "  Passed:   ${GREEN}${pass_count}${NC}"
echo -e "  Warnings: ${YELLOW}${warn_count}${NC}"
echo -e "  Failed:   ${RED}${fail_count}${NC}"
echo ""

if [ "$fail_count" -eq 0 ] && [ "$warn_count" -eq 0 ]; then
    echo -e "  ${GREEN}All validations PASSED${NC}"
    exit 0
elif [ "$fail_count" -eq 0 ]; then
    echo -e "  ${YELLOW}Passed with warnings (${warn_count})${NC}"
    exit 0
else
    echo -e "  ${RED}Validation FAILED (${fail_count} failures)${NC}"
    exit 1
fi
