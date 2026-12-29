"""
Tests for the UI inventory (scripts/ui_inventory.py), the checklist the user guide is written from.
DB-free: it reads frontend/admin.html, frontend/dashboard.html and the two tab-label lists only.
"""

import importlib.util
import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def inv():
    spec = importlib.util.spec_from_file_location("ui_inventory", REPO / "scripts" / "ui_inventory.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.inventory()


def _keys(js_file, const_name):
    text = (REPO / "frontend" / "assets" / "js" / js_file).read_text(encoding="utf-8")
    block = re.search(rf"const {const_name} = \{{(.*?)\n\}};", text, re.S)
    return set(re.findall(r"(\w+):\s*\"", block.group(1)))


def _labels(screen, group):
    return {item["label"] for item in screen[group]}


def test_every_admin_screen_is_found_in_the_templates(inv):
    missing = sorted(_keys("admin.js", "ADMIN_TAB_LABELS") - set(inv["admin"]))
    assert missing == [], f"admin screens the inventory cannot find (their container has no activeTab condition?): {missing}"


def test_every_member_screen_is_found_in_the_templates(inv):
    missing = sorted(_keys("dashboard.js", "TAB_LABELS") - set(inv["member"]))
    assert missing == [], f"member screens the inventory cannot find: {missing}"


def test_known_buttons_are_listed(inv):
    claims = inv["admin"]["claims"]
    assert {"Approve & Activate", "Reject", "Edit", "Save Changes"} <= _labels(claims, "buttons")
    orgs = inv["admin"]["organizations"]
    assert {"Short Code", "Edit Details", "View Dashboard", "Search"} <= _labels(orgs, "buttons")
    personal = inv["member"]["personal"]
    # "Log out" (signed-in devices) moved to the Settings page with Active Sessions (owner 2026-12-29).
    assert {"Add address", "Make primary", "Remove"} <= _labels(personal, "buttons")
    assert "Log out" not in _labels(personal, "buttons")


def test_permission_flags_are_recorded_for_who_sees_a_button(inv):
    short_code = next(b for b in inv["admin"]["organizations"]["buttons"] if b["label"] == "Short Code")
    assert any(flag.startswith("canEditOrg") for flag in short_code["needs"])


def test_buttons_inside_a_loop_are_marked_per_row(inv):
    view = next(b for b in inv["admin"]["claims"]["buttons"] if b["label"].startswith("View"))
    assert view["repeated"] is True


def test_script_drawn_forms_are_flagged_not_silently_missing(inv):
    flagged = {item["label"] for item in inv["member"]["personal"]["script_rendered"]}
    assert "x-person-form" in flagged


def test_every_screen_lists_something(inv):
    for page, screens in inv.items():
        for key, screen in screens.items():
            total = sum(len(items) for items in screen.values())
            assert total > 0, f"{page} screen '{key}' has no items at all"
