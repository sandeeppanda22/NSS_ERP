"""
Guide coverage check (owner decision 2026-12-05: "the guide should record everything").

Every screen of the app must have a guide topic (its "tour": every heading, filter, field, column and button) or be on the explicit
"still to write" list below. A screen added to the app without either makes this test fail, so nothing ships undocumented. DB-free:
it reads admin.js, dashboard.js and the guide seed files.

The mapping is: screen key (from ADMIN_TAB_LABELS in admin.js / TAB_LABELS in dashboard.js) -> the code of its tour topic.
Each tour is backed by task topics and FAQs in the same area file (see database/seed/15_guide/README.md).
"""

import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]

# member screen key -> its tour topic
MEMBER_HAS_A_TOPIC = {
    "pendingItems": "MEMBER_PENDING_ITEMS",
    "personal": "MEMBER_PERSONAL",
    "membership": "MEMBER_MEMBERSHIP",
    "family": "MEMBER_FAMILY",
    "findOrg": "MEMBER_FIND_SAKHA",
    "memberDirectory": "MEMBER_DIRECTORY",
    "attendance": "MEMBER_ATT_TOUR",
    "attendanceRegister": "MEMBER_ATT_REGISTER_TOUR",
    "governance": "MEMBER_GOV_TOUR",
    "pranami": "MEMBER_FIN_PRANAMI_TOUR",
    "finApprovals": "MEMBER_FIN_APPROVALS_TOUR",
    "documents": "MEMBER_DOCUMENTS",
    "sendApplication": "MEMBER_SEND_APPLICATION",
}

# admin screen key -> its tour topic
ADMIN_HAS_A_TOPIC = {
    # People
    "users": "ADMIN_USER_ACCOUNTS",
    "detail": "ADMIN_USER_DETAIL",
    "create": "ADMIN_PEOPLE_CREATE_TOUR",
    "createSS": "ADMIN_PEOPLE_CREATESS_TOUR",
    "claims": "ADMIN_PEOPLE_CLAIMS_TOUR",
    "changeRequests": "ADMIN_PEOPLE_CHANGEREQ_TOUR",
    "credentials": "ADMIN_PEOPLE_CREDS_TOUR",
    "personDir": "ADMIN_DIR_PERSON_TOUR",
    "memberDir": "ADMIN_DIR_MEMBER_TOUR",
    "orgHierarchy": "ADMIN_DIR_HIERARCHY_TOUR",
    # Organizations
    "organizations": "ADMIN_ORGS_LIST_TOUR",
    "createOrg": "ADMIN_ORGS_CREATE_TOUR",
    "assignSakha": "ADMIN_ORGS_ASSIGN_TOUR",
    # Reference data and settings
    "refData": "ADMIN_SETTINGS_REFDATA_TOUR",
    "geography": "ADMIN_SETTINGS_GEOGRAPHY_TOUR",
    "geoApprovals": "ADMIN_SETTINGS_GEOAPPROVALS_TOUR",
    # Governance
    "govCatalog": "ADMIN_GOV_CATALOG_TOUR",
    "govBodies": "ADMIN_GOV_BODIES_TOUR",
    "govAssignments": "ADMIN_GOV_ASSIGN_TOUR",
    "govElections": "ADMIN_GOV_ELECTIONS_TOUR",
    # Correspondence
    "correspondence": "ADMIN_CORR_SCREEN",
    # Attendance
    "attPujas": "ADMIN_ATT_PUJAS_TOUR",
    "attReviews": "ADMIN_ATT_REVIEWS_TOUR",
    "attWatchList": "ADMIN_ATT_WATCH_TOUR",
    # Assets and Property
    "properties": "ADMIN_ASSET_PROPERTIES_TOUR",
    "assets": "ADMIN_ASSET_ASSETS_TOUR",
    # Finance
    "finOverview": "ADMIN_FIN_OVERVIEW_TOUR",
    "finStructure": "ADMIN_FIN_YEARS_TOUR",
    "finFunds": "ADMIN_FIN_FUNDS_TOUR",
    "finBudget": "ADMIN_FIN_BUDGET_TOUR",
    "finAudit": "ADMIN_FIN_AUDIT_TOUR",
    "finRules": "ADMIN_FIN_RULES_TOUR",
    "finSinking": "ADMIN_FIN_SINKING_TOUR",
    "finTransactions": "ADMIN_FIN_TXN_TOUR",
    "finTransfers": "ADMIN_FIN_TRANSFER_TOUR",
    "finCollections": "ADMIN_FIN_UPI_TOUR",
    "finSetup": "ADMIN_FIN_HEADS_TOUR",
    # Audit and diagnostics
    "auditEvents": "ADMIN_AUDIT_EVENTS",
    "liveMarkers": "ADMIN_AUDIT_MARKERS",
}

# Screens whose guide topics are still to be written. Remove a key from here when its topic is added.
# Programmes & Events (Tier 8, 13-12-2026): screens built; the guide topics are still to be written.
MEMBER_STILL_TO_WRITE = {"events", "pathaChakra", "home", "noticePost", "settings"}  # pathaChakra: owner 2026-12-20; home / noticePost: owner 2026-12-21; settings: the Settings tab (owner 2026-12-29); no guide text yet
ADMIN_STILL_TO_WRITE = {"evtEvents", "evtVenues", "evtTypes", "govMeetings", "home", "famDir", "settings"}    # famDir: the Family Directory (owner 2026-12-23); govMeetings: Governance > Meetings (SOL-GOV-006); home: the admin Home (owner 2026-12-21); settings: the Settings tab as a whole (owner 2026-12-29; its password and System settings parts have their topics); no guide text yet


def _label_keys(js_file, const_name):
    text = (REPO / "frontend" / "assets" / "js" / js_file).read_text(encoding="utf-8")
    block = re.search(rf"const {const_name} = \{{(.*?)\n\}};", text, re.S)
    assert block, f"{const_name} not found in {js_file}"
    return set(re.findall(r"(\w+):\s*\"", block.group(1)))


def _all_topic_codes():
    codes = set()
    for seed in (REPO / "database" / "seed" / "15_guide").glob("*.sql"):
        codes |= set(re.findall(r"\('([A-Z0-9_]+)',\s*'(?:MEMBER|ADMIN)'", seed.read_text(encoding="utf-8")))
    return codes


def test_every_member_screen_is_documented_or_listed():
    screens = _label_keys("dashboard.js", "TAB_LABELS")
    accounted = set(MEMBER_HAS_A_TOPIC) | MEMBER_STILL_TO_WRITE
    assert screens - accounted == set(), f"member screens with no guide topic and not listed: {sorted(screens - accounted)}"
    assert accounted - screens == set(), f"listed screens that no longer exist: {sorted(accounted - screens)}"
    assert not set(MEMBER_HAS_A_TOPIC) & MEMBER_STILL_TO_WRITE


def test_every_admin_screen_is_documented_or_listed():
    screens = _label_keys("admin.js", "ADMIN_TAB_LABELS")
    accounted = set(ADMIN_HAS_A_TOPIC) | ADMIN_STILL_TO_WRITE
    assert screens - accounted == set(), f"admin screens with no guide topic and not listed: {sorted(screens - accounted)}"
    assert accounted - screens == set(), f"listed screens that no longer exist: {sorted(accounted - screens)}"
    assert not set(ADMIN_HAS_A_TOPIC) & ADMIN_STILL_TO_WRITE


def test_every_mapped_topic_exists_in_the_seed_files():
    codes = _all_topic_codes()
    for mapping in (MEMBER_HAS_A_TOPIC, ADMIN_HAS_A_TOPIC):
        for screen, topic in mapping.items():
            assert topic in codes, f"{screen} points at {topic}, which no guide seed file defines"


def test_a_tour_topic_is_an_admin_topic_for_admin_screens_and_a_member_topic_for_member_screens():
    for screen, topic in ADMIN_HAS_A_TOPIC.items():
        assert topic.startswith("ADMIN_"), f"{screen}: {topic}"
    for screen, topic in MEMBER_HAS_A_TOPIC.items():
        assert topic.startswith("MEMBER_"), f"{screen}: {topic}"


def test_the_screenshot_survey_only_names_screens_that_exist():
    """scripts/capture_guide_screenshots.py photographs every screen of a tier; a renamed or removed screen must not linger there."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("capture_guide_screenshots", REPO / "scripts" / "capture_guide_screenshots.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    member_screens = _label_keys("dashboard.js", "TAB_LABELS")
    admin_screens = _label_keys("admin.js", "ADMIN_TAB_LABELS")
    for tier, sets in module.SCREEN_TIERS.items():
        for key, _label in sets["member"]:
            assert key in member_screens, f"tier {tier}: member screen '{key}' is not in dashboard.js TAB_LABELS"
        for key, _full_page in sets["admin"]:
            assert key in admin_screens, f"tier {tier}: admin screen '{key}' is not in admin.js ADMIN_TAB_LABELS"


def test_every_admin_screen_with_a_survey_picture_is_in_the_capture_script():
    """A tour names admin-screen-<KEY>.png; the capture script must be able to make that file."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("capture_guide_screenshots", REPO / "scripts" / "capture_guide_screenshots.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    surveyed_admin = {key for sets in module.SCREEN_TIERS.values() for key, _ in sets["admin"]}
    surveyed_member = {key for sets in module.SCREEN_TIERS.values() for key, _ in sets["member"]}
    seeds = "".join(p.read_text(encoding="utf-8") for p in (REPO / "database" / "seed" / "15_guide").glob("*.sql"))
    named_admin = set(re.findall(r"'admin-screen-(\w+)\.png'", seeds))
    named_member = set(re.findall(r"'member-screen-(\w+)\.png'", seeds))
    assert sorted(named_admin - surveyed_admin) == [], f"admin pictures the capture script cannot make: {sorted(named_admin - surveyed_admin)}"
    assert sorted(named_member - surveyed_member) == [], f"member pictures the capture script cannot make: {sorted(named_member - surveyed_member)}"
