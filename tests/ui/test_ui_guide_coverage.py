"""
Guide coverage check (owner decision 2026-12-05: "the guide should record everything").

Every screen of the app must either have a guide topic or be on the explicit "still to write" list
below. A screen added to the app without either makes this test fail, so nothing ships undocumented
and the list can only shrink. DB-free: it reads admin.js, dashboard.js and the guide seed files.

HAS_A_TOPIC means at least one how-to topic exists for the screen. It does NOT mean every button is
covered yet; a full "screen tour" per screen is the next stage of the guide plan (SOL-GUIDE-001 §6).
"""

import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]

# screen key -> the guide topic that documents it
MEMBER_HAS_A_TOPIC = {
    "personal": "MEMBER_PERSONAL",
    "membership": "MEMBER_MEMBERSHIP",
    "family": "MEMBER_FAMILY",
    "documents": "MEMBER_DOCUMENTS",
    "sendApplication": "MEMBER_SEND_APPLICATION",
    "findOrg": "MEMBER_FIND_SAKHA",
    "memberDirectory": "MEMBER_DIRECTORY",
    "pendingItems": "MEMBER_PENDING_ITEMS",
}
ADMIN_HAS_A_TOPIC = {
    "claims": "ADMIN_APPROVE_REGISTRATION",
    "memberDir": "ADMIN_FIND_MEMBER",
    "personDir": "ADMIN_FIND_PERSON",
    "users": "ADMIN_USER_ACCOUNTS",
    "orgHierarchy": "ADMIN_ORGANIZATION_HIERARCHY",
    "organizations": "ADMIN_SET_SAKHA_SHORT_CODE",  # one task so far; the full screen tour is still to write
}

# Screens whose guide topics are still to be written. Remove a key from here when its topic is added.
MEMBER_STILL_TO_WRITE = {
    "attendance", "governance", "pranami", "finApprovals",
    "attendanceRegister",
}
ADMIN_STILL_TO_WRITE = {
    "detail", "create", "createSS", "password", "createOrg", "changeRequests", "assignSakha",
    "refData", "geography", "geoApprovals", "sysSettings", "credentials", "correspondence",
    "govBodies", "govAssignments", "govElections", "govCatalog",
    "attPujas", "attReviews", "attWatchList", "properties", "assets",
    "finOverview", "finStructure", "finFunds", "finBudget", "finAudit", "finRules", "finSinking",
    "finTransactions", "finTransfers", "finCollections", "finSetup",
    "auditEvents", "liveMarkers",
}


def _label_keys(js_file, const_name):
    text = (REPO / "frontend" / "assets" / "js" / js_file).read_text(encoding="utf-8")
    block = re.search(rf"const {const_name} = \{{(.*?)\n\}};", text, re.S)
    assert block, f"{const_name} not found in {js_file}"
    return set(re.findall(r"(\w+):\s*\"", block.group(1)))


def _all_topic_codes():
    codes = set()
    for seed in (REPO / "database" / "seed" / "15_guide").glob("*.sql"):
        codes |= set(re.findall(r"\('([A-Z_]+)',\s*'(?:MEMBER|ADMIN)'", seed.read_text(encoding="utf-8")))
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
