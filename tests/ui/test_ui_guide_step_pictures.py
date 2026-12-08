"""
Pictures for EVERY step (owner request 2026-12-06). DB-free tests of the pieces that need no browser and no database:

  * api/routers/guide.py reads the per-step picture list (auto/manifest.json) and falls back to it ONLY when the guide text
    names no picture of its own;
  * scripts/guide_step_pictures.py: which screen a topic belongs to, which words of a step it frames, and which buttons
    it may press (it must never press one that saves, sends, deletes or approves).
"""

import importlib.util
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def _script():
    spec = importlib.util.spec_from_file_location("guide_step_pictures", REPO / "scripts" / "guide_step_pictures.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# ── the manifest reader in the API ───────────────────────────────────────────────

def test_manifest_is_read_when_present_and_ignored_when_missing_or_broken(tmp_path, monkeypatch):
    from api.routers import guide

    monkeypatch.setattr(guide, "AUTO_MANIFEST", tmp_path / "manifest.json")
    monkeypatch.setitem(guide._manifest_cache, "mtime", None)
    assert guide._auto_manifest() == {}                                   # no file: no automatic pictures
    (tmp_path / "manifest.json").write_text(json.dumps({"T": {"1": "auto/T-1.jpg"}}), encoding="utf-8")
    assert guide._auto_manifest() == {"T": {"1": "auto/T-1.jpg"}}
    (tmp_path / "manifest.json").write_text("{not json", encoding="utf-8")
    monkeypatch.setitem(guide._manifest_cache, "mtime", None)
    assert guide._auto_manifest() == {}                                   # broken file: ignored, never an error


# ── the picture script ────────────────────────────────────────────────────────

def test_labels_are_the_quoted_words_then_the_word_after_press():
    s = _script()
    assert s.extract_labels('Press "+ New Election". A box opens.') == ["+ New Election"]
    assert s.extract_labels("Press Organizations in the left menu.") == ["Organizations"]
    assert s.extract_labels('Choose “Whole election” or "One post".') == ["Whole election", "One post"]
    assert s.extract_labels("Nothing to find here.") == []
    assert len(s.extract_labels('"aa" "bb" "cc" "dd" "ee" "ff"')) == 4


def test_plain_names_in_a_step_are_found_with_their_shorter_forms_and_never_the_filler_words():
    s = _script()
    groups = s.extract_phrases("Type the Scope name. You must fill it in. Then press Save.")
    flat = [v for g in groups for v in g]
    assert ["Scope name", "Scope"] in groups
    assert "Type" not in flat and "You" not in flat and "Then" not in flat
    items = s.search_items('Press "+ New fund". Type the Fund name.')
    assert items[0] == {"v": ["+ New fund"], "strict": False}
    assert any(i["strict"] and i["v"][0] == "Fund name" for i in items)
    assert len(items) <= 10


def test_the_public_pages_and_the_sample_record_rows_are_listed():
    s = _script()
    assert s.OVERRIDES["MEMBER_SIGN_IN"] == ("public", "login")
    assert s.OVERRIDES["MEMBER_REGISTER"] == ("public", "register")
    import re
    assert any(re.match(p, "ADMIN_CORR_RECORD") for p, _ in s.PRE_CLICK)
    assert any(re.match(p, "ADMIN_ASSET_LIFECYCLE") for p, _ in s.PRE_CLICK)
    assert not any(re.match(p, "ADMIN_FIN_TXN_TOUR") for p, _ in s.PRE_CLICK)


def test_a_topic_is_retaken_only_when_its_text_or_screen_changes():
    s = _script()
    rows = [(1, "Press Save.", None), (2, "Done.", None)]
    same = s.topic_fingerprint("T", ("admin", "users"), list(reversed(rows)))
    assert s.topic_fingerprint("T", ("admin", "users"), rows) == same            # the order of the list does not matter
    assert s.topic_fingerprint("T", ("admin", "users"), [(1, "Press Save now.", None), (2, "Done.", None)]) != same
    assert s.topic_fingerprint("T", ("admin", "claims"), rows) != same           # another screen
    assert s.topic_fingerprint("T", ("admin", "users"), rows + [(3, "A new step.", None)]) != same


def test_the_two_task_gated_member_screens_are_photographed_as_the_sample_officer():
    s = _script()
    audiences, _ = s.read_seed()
    screens = s.topic_screens(sorted(audiences))
    for code in ("MEMBER_ATT_REGISTER_TOUR", "MEMBER_ATT_REG_MARK", "MEMBER_FIN_APPROVALS_TOUR", "MEMBER_FIN_APPROVE"):
        assert screens[code][0] == "officer", code
    # ordinary member topics stay with the ordinary sample member
    assert screens["MEMBER_FAMILY"][0] == "member"
    assert screens["ADMIN_ACCESS_EXPLAINED"] == ("admin", "users")


def test_the_officer_setup_gives_only_what_the_two_screens_need():
    spec = importlib.util.spec_from_file_location("cap3", REPO / "scripts" / "capture_guide_screenshots.py")
    cap = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cap)
    source = (REPO / "scripts" / "capture_guide_screenshots.py").read_text(encoding="utf-8")
    body = source.split("def ensure_officer_setup", 1)[1].split("\ndef ensure_waiting_expense", 1)[0]
    assert "NSS_ERP_ATTENDANCE_MARKER" in body and '"TREASURER"' in body       # the marker role and the Treasurer seat
    assert "NSS_ERP_ADMIN" not in body                                          # never an administrator role
    assert callable(cap.ensure_waiting_expense) and callable(cap.ensure_sakha_body)


def test_the_main_capture_script_takes_only_missing_pictures(tmp_path):
    spec = importlib.util.spec_from_file_location("cap", REPO / "scripts" / "capture_guide_screenshots.py")
    cap = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cap)
    (tmp_path / "there.png").write_bytes(b"x")
    assert cap.missing(tmp_path, ["there.png", "new.png"]) == ["new.png"]
    cap.FORCE = True
    try:
        assert cap.missing(tmp_path, ["there.png", "new.png"]) == ["there.png", "new.png"]
    finally:
        cap.FORCE = False


def test_the_picture_lists_of_each_part_name_pictures_the_guide_uses():
    """A list that names a picture no guide step uses would make a part run again and again for nothing."""
    import re

    cap_spec = importlib.util.spec_from_file_location("cap2", REPO / "scripts" / "capture_guide_screenshots.py")
    cap = importlib.util.module_from_spec(cap_spec)
    cap_spec.loader.exec_module(cap)
    named = set()
    for seed in (REPO / "database" / "seed" / "15_guide").glob("*.sql"):
        named |= set(re.findall(r"'([A-Za-z0-9-]+\.png)'", seed.read_text(encoding="utf-8")))
    for names in (cap.CORE_PICTURES, cap.MEMBER_EXTRAS_PICTURES, cap.FAMILY_ROLES_PICTURES, cap.ASSET_PICTURES,
                  cap.CORRESPONDENCE_PICTURES, cap.FINANCE_PICTURES, cap.ELECTION_PICTURES, cap.AADHAAR_PICTURES):
        assert set(names) <= named, sorted(set(names) - named)


def test_only_buttons_that_merely_open_something_may_be_pressed():
    s = _script()
    for ok in ("+ New Election", "+ Add Value", "Edit", "Reopen…", "Request removal", "Apply for Darshak", "Reset…"):
        assert s.is_opener(ok), ok
    for never in ("Save", "Save changes", "Submit Request", "Delete", "Approve removal", "Reject removal", "Send request",
                  "Issue receipt", "Record disposal", "Switch off", "Create Family", "Create Election", "Confirm", "Cancel",
                  "Close this letter", "Reveal", "Declare", "Nominate", "Post", "Activate"):
        assert not s.is_opener(never), never


def test_every_guide_topic_has_a_screen_or_is_listed_as_having_none():
    s = _script()
    audiences, steps = s.read_seed()
    screens = s.topic_screens(sorted(audiences))
    unmapped = sorted(code for code, screen in screens.items() if screen == "UNMAPPED")
    assert unmapped == [], f"add these topics to OVERRIDES in scripts/guide_step_pictures.py: {unmapped}"
    for code, screen in screens.items():
        if screen is None:
            continue
        kind, key = screen
        assert kind in ("admin", "member", "public", "officer"), (code, screen)
        if kind in ("admin", "member"):
            assert code.startswith(kind.upper() + "_"), (code, screen)
        if kind == "officer":
            assert code.startswith("MEMBER_") and key in s.OFFICER_SCREENS, (code, screen)


def test_the_screens_named_exist_in_the_app():
    """A renamed or removed screen must not linger in the topic -> screen mapping."""
    import re

    s = _script()
    admin_js = (REPO / "frontend" / "assets" / "js" / "admin.js").read_text(encoding="utf-8")
    dash_js = (REPO / "frontend" / "assets" / "js" / "dashboard.js").read_text(encoding="utf-8")
    admin_keys = set(re.findall(r"(\w+):\s*\"", re.search(r"const ADMIN_TAB_LABELS = \{(.*?)\n\};", admin_js, re.S).group(1)))
    member_keys = set(re.findall(r"(\w+):\s*\"", re.search(r"const TAB_LABELS = \{(.*?)\n\};", dash_js, re.S).group(1)))
    audiences, _ = s.read_seed()
    for code, screen in s.topic_screens(sorted(audiences)).items():
        if not screen or screen == "UNMAPPED":
            continue
        kind, key = screen
        if key.startswith("nav:") or kind == "public":
            continue
        assert key in (admin_keys if kind == "admin" else member_keys), (code, screen)
