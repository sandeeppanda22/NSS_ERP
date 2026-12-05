"""
Shared personal-information display (nss-person-info.js) — source-level + node-run tests.

  1. LOGIC (needs `node`): NSS.formatDob / NSS.formatDate show a calendar date as "28 May 1992" — never a
     time, in any time zone (a plain YYYY-MM-DD used to be read as midnight UTC: "28 May 1992, 05:30" in IST).
     The view-model adapters (fromPerson / fromForm) are run under node with stubs.
  2. WIRING (source): admin.html and dashboard.html load the shared file and use its two directives; the
     hand-written copies of the Profile Details rows are gone; no page prints date_of_birth through the
     date-and-time helper.

DB-free; the page itself has not been opened in a browser.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
JS = ROOT / "frontend" / "assets" / "js"
CONFIG_JS = (JS / "nss-config.js").read_text(encoding="utf-8")
PERSON_JS = (JS / "nss-person-info.js").read_text(encoding="utf-8")
ADMIN_HTML = (ROOT / "frontend" / "admin.html").read_text(encoding="utf-8")
DASH_HTML = (ROOT / "frontend" / "dashboard.html").read_text(encoding="utf-8")
ADMIN_JS = (JS / "admin.js").read_text(encoding="utf-8")

node = shutil.which("node")


def _date_helpers() -> str:
    m = re.search(r"(    formatDate\(dateStr\) \{.*?)\n    /\*\*\n     \* Format ISO datetime", CONFIG_JS, re.S)
    assert m, "formatDate / formatDob block not found in nss-config.js"
    return m.group(1)


def _node(expr: str, data=None, tz="Asia/Kolkata"):
    code = (
        "const NSS = {\n" + _date_helpers() + "\n formatPhone: (c, n) => (c ? c + ' ' : '') + n };\n"
        "global.window = global; global.document = { addEventListener() {} };\n"
        + PERSON_JS + "\n"
        "const DATA = " + json.dumps(data) + ";\n"
        "console.log(JSON.stringify(" + expr + "));"
    )
    out = subprocess.run([node, "-e", code], capture_output=True, text=True, timeout=20, env={"TZ": tz, "PATH": "/usr/bin:/bin"})
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


# ── logic ─────────────────────────────────────────────────────────────

@pytest.mark.skipif(node is None, reason="node not installed")
@pytest.mark.parametrize("tz", ["Asia/Kolkata", "UTC", "America/Los_Angeles", "Pacific/Auckland"])
def test_dob_is_a_date_only_in_every_time_zone(tz):
    got = _node("DATA.map(v => NSS.formatDob(v))", ["1992-05-28", "1992-05-28T00:00:00", "1992-05-28T00:00:00+00:00", "2001-01-01"], tz)
    assert got == ["28 May 1992", "28 May 1992", "28 May 1992", "1 Jan 2001"]
    assert not any(re.search(r"\d{2}:\d{2}", s) for s in got)


@pytest.mark.skipif(node is None, reason="node not installed")
@pytest.mark.parametrize("tz", ["Asia/Kolkata", "America/Los_Angeles"])
def test_formatdate_of_a_plain_date_never_shifts_the_day(tz):
    assert _node("NSS.formatDate(DATA)", "1992-05-28", tz) == "28 May 1992"
    assert _node("[NSS.formatDate(''), NSS.formatDob(null)]", None, tz) == ["", ""]


@pytest.mark.skipif(node is None, reason="node not installed")
def test_from_person_adapter():
    person = {"display_name": "Sandeep Kumar Panda", "date_of_birth": "1992-05-28", "gender_name": "Male",
              "country_phone_code": "+91", "mobile_number": "7008531536", "email": "a@b.c",
              "emergency_contact_name": "X", "emergency_relationship_name": "Brother", "emergency_contact_phone": "999",
              "person_id": "P1"}
    vm = _node("NSSPersonInfo.fromPerson(DATA)", person)
    assert vm["full_name"] == "Sandeep Kumar Panda" and vm["dob"] == "1992-05-28" and vm["person_code"] == "P1"
    assert vm["mobile"] == "+91 7008531536" and vm["emergency"] == {"name": "X", "relation": "Brother", "phone": "999"}
    assert _node("NSSPersonInfo.fromPerson(null, { fullName: 'Fallback' }).full_name", None) == "Fallback"
    assert _node("NSSPersonInfo.fromPerson(null).mobile", None) == ""


@pytest.mark.skipif(node is None, reason="node not installed")
def test_from_form_adapter_resolves_dropdown_names():
    form = {"first_name": "A", "middle_name": "", "last_name": "B", "gender_master_data_pk": "g1",
            "blood_group_master_data_pk": "b9", "country_phone_code": "+91", "mobile_number": "123"}
    lists = {"genders": [{"master_data_pk": "g1", "value_name": "Male"}], "bloodGroups": [], "maritalStatuses": [], "relationships": []}
    vm = _node("NSSPersonInfo.fromForm(DATA.form, DATA.lists)", {"form": form, "lists": lists})
    assert vm["full_name"] == "A B" and vm["gender"] == "Male" and vm["blood"] == "" and vm["mobile"] == "+91 123"


# ── wiring ────────────────────────────────────────────────────────────

@pytest.mark.parametrize("html", [ADMIN_HTML, DASH_HTML], ids=["admin", "dashboard"])
def test_pages_load_the_shared_file_after_the_config(html):
    cfg = html.index('/assets/js/nss-config.js"')
    shared = html.index('/assets/js/nss-person-info.js"')
    assert cfg < shared
    # a plain (not deferred) script runs before the deferred Alpine, so its alpine:init listener is in time
    tag = html[html.rindex("<script", 0, shared):shared]
    assert "defer" not in tag and "async" not in tag


def test_both_directives_exist_and_are_used():
    assert 'Alpine.directive("person-info"' in PERSON_JS and 'Alpine.directive("person-form"' in PERSON_JS
    assert "x-person-info" in ADMIN_HTML and "x-person-form=\"'profileEdit.form'\"" in ADMIN_HTML
    assert "x-person-info" in DASH_HTML and "x-person-form=\"'profileForm'\"" in DASH_HTML
    assert ADMIN_HTML.count("x-person-info") >= 2          # Profile Details card + person directory


def test_the_hand_written_copies_are_gone():
    for html in (ADMIN_HTML, DASH_HTML):
        assert '<span class="data-label">Date of Birth</span>' not in html
        assert '<span class="data-label">Emergency Contact</span>' not in html
        assert '<label class="form-label">Date of Birth</label>' not in html.replace("&amp;", "&")


def test_no_page_prints_a_date_of_birth_with_a_time():
    for html in (ADMIN_HTML, DASH_HTML):
        assert not re.search(r"formatDateTime\([^)]*date_of_birth", html)
        # the admin page's formatDate() is the date-and-time helper: it must not be fed a date of birth
        assert not re.search(r"(?<![.\w])formatDate\([^)]*date_of_birth", html)
    assert "return NSS.formatDateTime(iso);" in ADMIN_JS      # unchanged: real timestamps keep their time


def test_the_edit_fields_cover_what_each_page_saves():
    fields = re.search(r"const FIELDS = \{(.*?)\n    \};", PERSON_JS, re.S).group(1)
    for key in ("first_name", "date_of_birth", "gender_master_data_pk", "marital_status_master_data_pk",
                "blood_group_master_data_pk", "country_phone_code", "mobile_number", "email",
                "emergency_contact_name", "emergency_contact_phone", "emergency_relationship_master_data_pk", "remarks"):
        assert key in fields, key
    assert 'data-fields="mobile,email,date_of_birth"' in DASH_HTML        # a member edits only these three
    # no raw HTML from data: values are written with textContent
    assert "innerHTML" in PERSON_JS and PERSON_JS.count("innerHTML") == 1  # only the constant-built edit form


# ── the edit form must come alive after it is built (found 2026-12-05 by the guide's screenshot run) ───────────

def test_the_built_edit_form_is_wired_to_alpine_and_its_date_picker_is_expanded():
    """
    A custom directive runs after Alpine has walked past its element, so boxes written with innerHTML stay plain:
    empty, deaf to typing, and the date picker never gets its input. The directive must (1) expand any date picker it
    created (nssDatePickerExpand is otherwise page-load only) and (2) initialise its new children, skipping itself
    (_x_ignoreSelf) so it does not run in a loop: the same pattern as Alpine's own x-html.
    """
    directive = PERSON_JS[PERSON_JS.index('Alpine.directive("person-form"'):]
    assert "el.innerHTML = buildForm(" in directive
    after = directive[directive.index("el.innerHTML = buildForm("):]
    assert "nssDatePickerExpand(el)" in after
    assert "el._x_ignoreSelf = true" in after
    assert "Alpine.initTree(el)" in after
    assert "delete el._x_ignoreSelf" in after
    # in that order: expand the picker first, then let Alpine compile what was written
    assert after.index("nssDatePickerExpand(el)") < after.index("Alpine.initTree(el)")
    assert after.index("_x_ignoreSelf = true") < after.index("Alpine.initTree(el)") < after.index("delete el._x_ignoreSelf")


def test_the_members_edit_form_is_built_after_edit_is_pressed_so_the_date_picker_shows_the_date():
    """
    The date picker reads its value once, when it is created. The member's form therefore sits inside an x-if tied to
    editingProfile, so it is created after startEditProfile() has filled profileForm (otherwise the Date of Birth
    box opens empty although the date is on record).
    """
    block = re.search(r'<template x-if="editingProfile">\s*<div x-person-form="\'profileForm\'"', DASH_HTML)
    assert block, "the member's x-person-form must be inside <template x-if=\"editingProfile\">"
    js = (JS / "dashboard.js").read_text(encoding="utf-8")
    start = js[js.index("startEditProfile() {"):]
    assert start.index("this.profileForm = {") < start.index("this.editingProfile = true;")


def test_the_datepicker_file_loads_before_the_person_form_runs():
    """nssDatePickerExpand is a plain global from nss-datepicker.js; it must exist when the directive runs."""
    assert "function nssDatePickerExpand(" in (JS / "nss-datepicker.js").read_text(encoding="utf-8")
    assert '/assets/js/nss-datepicker.js"' in DASH_HTML


def test_saving_personal_details_shows_its_confirmation_outside_the_closing_form():
    """The edit form closes on save, so the green message must not live inside it (it was hidden the moment it was set)."""
    assert 'x-if="profileSuccess && !editingProfile"' in DASH_HTML
    assert 'x-if="profileSuccess"' not in DASH_HTML.replace('x-if="profileSuccess && !editingProfile"', "")


def test_the_attendance_register_heading_does_not_fail_on_an_empty_list():
    """x-text is evaluated even while x-show hides the element, so an empty list needs a safe lookup."""
    assert "attRegSakhaOptions[0]?.organization_name" in DASH_HTML
    assert "attRegSakhaOptions[0].organization_name" not in DASH_HTML
