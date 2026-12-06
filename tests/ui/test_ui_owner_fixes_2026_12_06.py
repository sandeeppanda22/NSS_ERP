"""
Owner fixes of 2026-12-06 (from the User Guide writers' report). DB-free source tests: nothing is opened in a browser.

  1. Registration Approvals menu shows only to those the /claims endpoints accept.
  2. Create Organization offers a Sakha administrator only Kumari and Sevak Sangha.
  3. Reset ballots wording matches the soft delete.
  4. Correspondence: Close / Reopen row.
  5. Reference Data: Switch off / Switch on.
  6. Governance: Request / Approve / Reject removal.
  7. Plain words instead of PK / UUID / JSON in the labels the guide writers flagged.
  8. A Sakha's budget plan has its own "started" message.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ADMIN_HTML = (ROOT / "frontend" / "admin.html").read_text(encoding="utf-8")
ADMIN_JS = (ROOT / "frontend" / "assets" / "js" / "admin.js").read_text(encoding="utf-8")
BUDGET_JS = (ROOT / "frontend" / "assets" / "js" / "finance-budget.js").read_text(encoding="utf-8")


def test_registration_approvals_menu_matches_the_claims_endpoints():
    assert 'x-show="canOpenClaims"' in ADMIN_HTML
    assert "canManageUsers || canApproveClaims" not in ADMIN_HTML
    body = re.search(r"get canOpenClaims\(\) \{(.*?)\n        \},", ADMIN_JS, re.S).group(1)
    assert "MEMBERSHIP_APPROVE" in body and "ADMIN_USER_MANAGE" in body
    assert "PERSON_MANAGE" not in body


def test_sakha_admin_is_offered_only_the_wing_types():
    body = re.search(r"get creatableOrgTypes\(\) \{(.*?)\n        \},", ADMIN_JS, re.S).group(1)
    assert "const allowed = this.isNssAdmin ? [...standard] : [];" in body
    assert '"KUMARI_SANGHA", "SEVAK_SANGHA"' in body


def test_reset_ballots_wording_is_not_hard_delete():
    assert "Hard-deletes" not in ADMIN_HTML
    assert "Clears the cast ballots" in ADMIN_HTML


def test_correspondence_close_and_reopen_are_wired():
    assert "corrChangeStatus('CLOSED')" in ADMIN_HTML
    assert "corrChangeStatus('PENDING_ACTION', corrStatusForm.remarks)" in ADMIN_HTML
    assert "async corrChangeStatus(newStatus, remarks)" in ADMIN_JS
    assert "/transition`" in ADMIN_JS
    assert "corrStatusForm: {" in ADMIN_JS
    # Reopening must need a reason on the page too (the server also requires it).
    assert "!corrStatusForm.remarks.trim()" in ADMIN_HTML
    # The panel must count as busy while the box is open so live refresh does not wipe it.
    assert "h.corrStatusForm.reopen" in ADMIN_JS


def test_reference_data_values_can_be_switched_off_and_on():
    assert "toggleMasterValue(v)" in ADMIN_HTML
    assert "'Switch off' : 'Switch on'" in ADMIN_HTML
    assert "async toggleMasterValue(v)" in ADMIN_JS
    assert "include_inactive=true" in ADMIN_JS
    assert "is_active: !turnOff" in ADMIN_JS


def test_governance_removal_request_and_decision_are_wired():
    for mode in ("request", "approve", "reject"):
        assert f"govRemovalOpen(a, '{mode}')" in ADMIN_HTML
    for path in ("request-removal", "approve-removal", "reject-removal"):
        assert path in ADMIN_JS
    assert "h.govRemovalForm.show" in ADMIN_JS
    # End is not offered on a row that already waits for a decision.
    assert "a.assignment_status !== 'PENDING_REMOVAL'" in ADMIN_HTML


def test_labels_use_plain_words():
    for words in (
        "Record PK", "Record ID (UUID)", "Document master PK", "Financial Transaction PK",
        "Event payload", "no JSON payload", "Document PK",
    ):
        assert words not in ADMIN_HTML, words
        assert words not in ADMIN_JS, words


def test_a_sakha_budget_plan_does_not_mention_the_advisory_board_on_start():
    assert "has_steps === false" in BUDGET_JS
    assert "Budget plan started. Add the budget lines." in BUDGET_JS
