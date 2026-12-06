"""
ATT-045 (owner 2026-12-06): the member's Attendance tab shows the family group's attendance after the member's own.
DB-free source tests; nothing is opened in a browser.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HTML = (ROOT / "frontend" / "dashboard.html").read_text(encoding="utf-8")
JS = (ROOT / "frontend" / "assets" / "js" / "dashboard.js").read_text(encoding="utf-8")


def test_the_page_loads_the_family_with_the_member_own_attendance():
    assert "async _loadMyFamilyAtt()" in JS
    assert '"/api/v1/attendance/my-family"' in JS
    # Loaded together with the member's own records and stats, no person id sent.
    assert "this._loadMyFamilyAtt()" in JS.split("async _loadMyAttendance()")[1].split("},")[0]


def test_the_family_card_comes_after_the_puja_history():
    attendance_tab = HTML.split("x-show=\"tab === 'attendance'\"", 1)[1].split("Attendance Register Tab", 1)[0]
    assert attendance_tab.index("My Attendance") < attendance_tab.index("Puja History") < attendance_tab.index("My Family's Attendance")


def test_the_family_card_shows_no_remarks_and_no_marker():
    card = HTML.split("My Family's Attendance", 1)[1].split("Attendance Register Tab", 1)[0]
    for word in ("remarks", "marker", "review", "exception"):
        assert word not in card.lower(), word
    assert "f.attendance_percentage" in card and "r.attendance_status_name" in card
