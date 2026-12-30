"""
The member dashboard's sidebar groups (owner 2026-12-30: "the side bar of member dashboard has too much tabs now, can we group
them"). DB-free: reads dashboard.html / dashboard.js.

  Home, Pending Items                     on top, ungrouped
  My Profile                              Personal, Membership, Family, Documents
  My Sangha                               Find a Sakha, Member Directory, Governance, Advisory Board, Events, Patha Chakra
  Attendance & Pranami                    Attendance, Pranami
  My Work                                 Applications, Finance approvals, Post a notice, Attendance Register
  Help & Settings                         User Guide, Settings
  Administration / Dashboards             as before, now foldable

Each heading folds its group (the shared toggleNavGroup of nss-layout.js); going to a tab opens its group; a folded group's
heading shows the total of the red counts inside it.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HTML = (ROOT / "frontend" / "dashboard.html").read_text(encoding="utf-8")
JS = (ROOT / "frontend" / "assets" / "js" / "dashboard.js").read_text(encoding="utf-8")
NAV = HTML.split('<nav class="sidebar-nav">', 1)[1].split("</nav>", 1)[0]
MEMBER = NAV.split("<!-- Admin sections (role-based) -->", 1)[0]

GROUPS = {
    "member-profile": ("My Profile", ["personal", "membership", "family", "documents"]),
    "member-sangha": ("My Sangha", ["findOrg", "memberDirectory", "governance", "advisoryBoard", "events", "pathaChakra"]),
    "member-att-pranami": ("Attendance &amp; Pranami", ["attendance", "pranami"]),
    "member-work": ("My Work", ["sendApplication", "finApprovals", "noticePost", "attendanceRegister"]),
    "member-help": ("Help &amp; Settings", ["settings"]),
}


def _group_body(key):
    return MEMBER.split(f"<template x-if=\"!isNavGroupCollapsed('{key}')\">", 1)[1].split("</template>\n", 1)[0]


def _tabs(markup):
    """The tab of each link, in order (a link may name its tab twice, e.g. Finance approvals' x-show)."""
    return [re.search(r"tab === '(\w+)'", a).group(1)
            for a in re.findall(r'<a class="nav-item" :class="\{ active: tab === \'\w+\' \}"[^>]*>', markup)]


def test_home_and_pending_items_stay_on_top_ungrouped():
    head = MEMBER.split('<button type="button" class="nav-section-label collapsible"', 1)[0]
    assert _tabs(head) == ["home", "pendingItems"]


def test_each_group_has_its_heading_and_its_tabs_in_order():
    for key, (label, tabs) in GROUPS.items():
        assert f"@click=\"toggleNavGroup('{key}')\">\n" in MEMBER and f"<span>{label}</span>" in MEMBER, key
        assert _tabs(_group_body(key)) == tabs, key
    assert 'href="/guide"' in _group_body("member-help")


def test_every_tab_link_is_in_the_sidebar_exactly_once():
    keys = re.findall(r'<a class="nav-item" :class="\{ active: tab === \'(\w+)\' \}"', MEMBER)
    assert len(keys) == len(set(keys)) == 1 + 1 + sum(len(t) for _l, t in GROUPS.values())


def test_the_page_and_the_script_agree_on_the_groups():
    block = JS.split("const MEMBER_NAV_GROUPS = {", 1)[1].split("};", 1)[0]
    for key, (_label, tabs) in GROUPS.items():
        assert re.search(rf'"{key}": \[{", ".join(f"{chr(34)}{t}{chr(34)}" for t in tabs)}\]', block), key
    # the admin console's group keys never collide with these (shared nss_nav_groups_collapsed store)
    admin = (ROOT / "frontend" / "admin.html").read_text(encoding="utf-8")
    admin_keys = set(re.findall(r"toggleNavGroup\('([\w-]+)'\)", admin))
    assert not admin_keys & set(re.findall(r'"(member-[\w-]+)"', block))


def test_going_to_a_tab_opens_its_group_and_a_folded_group_shows_its_counts():
    switch = JS.split("        switchTab(newTab) {", 1)[1].split("\n        },", 1)[0]
    assert "this._openNavGroupOf(newTab)" in switch
    assert "this._openNavGroupOf(this.tab)" in JS                       # the tab a refresh lands on, too
    for key in ("member-sangha", "member-work"):
        assert (f"x-show=\"isNavGroupCollapsed('{key}') && navGroupCount('{key}') > 0\"") in MEMBER
    count = JS.split("navGroupCount(key) {", 1)[1].split("\n        },", 1)[0]
    for badge in ("myPendingActingApprovalsCount", "gmUnseen", "evmUnseenCount", "pcBadgeCount",
                  "myPendingApplicationApprovalsCount", "finApprovalsCount"):
        assert badge in count, badge      # every red count on a grouped link is summed on its heading


def test_administration_and_dashboards_fold_too():
    admin_part = NAV.split("<!-- Admin sections (role-based) -->", 1)[1]
    assert "toggleNavGroup('member-admin')" in admin_part and "toggleNavGroup('member-dashboards')" in admin_part
    assert admin_part.count("!isNavGroupCollapsed('member-dashboards')") == 2   # the org dashboards and the Advisory Board one
