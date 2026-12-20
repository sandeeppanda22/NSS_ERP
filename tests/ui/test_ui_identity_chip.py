"""
Owner 19-12-2026: "if a person has multiple roles, then display only the highest governance positions role" (option B + the
owner's ladder). The top bar shows ONE chip for the highest governance seat or role, plus the highest finance role on its own;
the Sakha Treasurer role is never a chip. DB-free: the pure NSSLayout.identityChips run in node, and the API wiring.
"""
import inspect
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
LAYOUT_JS = ROOT / "frontend" / "assets" / "js" / "nss-layout.js"
CONFIG_JS = ROOT / "frontend" / "assets" / "js" / "nss-config.js"


def chip_objects(user: dict) -> list[dict]:
    """NSSLayout.identityChips with the real nss-config.js loaded first, as on the pages."""
    code = (
        "global.window = global; global.document = { addEventListener() {} }; global.localStorage = { getItem() { return null; } };"
        "const vm = require('vm'); const fs = require('fs');"
        f"vm.runInThisContext(fs.readFileSync({json.dumps(str(CONFIG_JS))}, 'utf8') + '; globalThis.NSS = NSS;');"
        f"vm.runInThisContext(fs.readFileSync({json.dumps(str(LAYOUT_JS))}, 'utf8') + '; globalThis.NSSLayout = NSSLayout;');"
        f"console.log(JSON.stringify(NSSLayout.identityChips({json.dumps(user)})));"
    )
    res = subprocess.run(["node", "-e", code], capture_output=True, text=True, timeout=30)
    assert res.returncode == 0, res.stderr
    return json.loads(res.stdout.strip().splitlines()[-1])


def chips(user: dict) -> list[str]:
    return [c["label"] for c in chip_objects(user)]


def role(code, name=None, org_type=None):
    return {"role_code": code, "role_name": name or code, "scope_level": "X", "organization_type_code": org_type}


def seat(body, position, order, org_name=None, org_pk=None, acting=False):
    return {"body_type_code": body, "position_code": position, "position_name": position.title(), "position_order": order,
            "organization_name": org_name, "organization_pk": org_pk, "body_name": body.replace("_", " ").title(), "is_acting": acting}


pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")


class TestOneChip:
    def test_the_sakha_treasurer_shows_the_seat_only(self):
        """SS2's case: the seat gives Sakha Administrator + Sakha Treasurer; the chip is the seat."""
        user = {"scopes": [role("NSS_ERP_SAKHA_ADMIN", "Sakha Administrator", "SAKHA_SANGHA"), role("NSS_ERP_SAKHA_TREASURER", "Sakha Treasurer")],
                "seats": [seat("SAKHA_GOVERNING_BODY", "TREASURER", 7, "Ekamra Saraswata Sangha", "o1")]}
        assert chips(user) == ["Treasurer · Ekamra Saraswata Sangha"]

    def test_the_higher_body_wins_over_the_higher_position(self):
        user = {"scopes": [], "seats": [seat("SAKHA_GOVERNING_BODY", "PRESIDENT", 1, "Ekamra", "o1"),
                                        seat("KENDRA_GOVERNING_BODY", "MEMBER", 10)]}
        assert chips(user) == ["Member · Kendra Governing Body"]

    def test_within_a_body_president_comes_before_secretary(self):
        user = {"scopes": [], "seats": [seat("SAKHA_GOVERNING_BODY", "SECRETARY", 4, "A", "o1"), seat("SAKHA_GOVERNING_BODY", "PRESIDENT", 1, "B", "o2")]}
        assert chips(user) == ["President · B"]

    def test_an_acting_seat_says_so(self):
        user = {"scopes": [], "seats": [seat("ZILLA_GOVERNING_BODY", "PRESIDENT", 1, "Khordha", "o3", acting=True)]}
        assert chips(user) == ["Acting President · Khordha"]

    def test_a_higher_role_beats_a_lower_seat(self):
        user = {"scopes": [role("NSS_ERP_ADMIN", "NSS ERP Administrator")], "seats": [seat("SAKHA_GOVERNING_BODY", "TREASURER", 7, "Ekamra", "o1")]}
        assert chips(user) == ["NSS ERP Administrator"]

    def test_the_central_mahila_body_ranks_above_a_local_one(self):
        user = {"scopes": [], "seats": [seat("MAHILA_PARICHALANA_MANDALI", "PRESIDENT", 1, "Ekamra", "o1"),
                                        seat("MAHILA_PARICHALANA_MANDALI", "TREASURER", 7)]}
        assert chips(user) == ["Treasurer · Mahila Parichalana Mandali"]


class TestTheRoleLadderWithoutASeat:
    @pytest.mark.parametrize("held, shown", [
        (["NSS_ERP_SAKHA_ADMIN", "NSS_ERP_ZILLA_ADMIN"], "NSS_ERP_ZILLA_ADMIN"),
        (["NSS_ERP_AUDITOR", "NSS_ERP_REPORT_VIEWER", "NSS_ERP_ADMIN"], "NSS_ERP_ADMIN"),
        (["NSS_ERP_PATHA_CHAKRA_ADMIN", "NSS_ERP_SAKHA_ADMIN"], "NSS_ERP_SAKHA_ADMIN"),
        (["NSS_ERP_ATTENDANCE_MARKER", "NSS_ERP_PATHA_CHAKRA_ADMIN"], "NSS_ERP_PATHA_CHAKRA_ADMIN"),
        (["NSS_ERP_ANCHALIKA_ADMIN", "NSS_ERP_ADVISORY_BOARD_ADMIN"], "NSS_ERP_ADVISORY_BOARD_ADMIN"),
    ])
    def test_only_the_highest_role(self, held, shown):
        assert chips({"scopes": [role(c) for c in held], "seats": []}) == [shown]

    def test_a_sakha_admin_on_a_wing_ranks_below_a_sakha_admin(self):
        user = {"scopes": [role("NSS_ERP_SAKHA_ADMIN", "Sevak admin", "SEVAK_SANGHA"), role("NSS_ERP_PATHA_CHAKRA_ADMIN", "PC admin")], "seats": []}
        assert chips(user) == ["Sevak admin"]

    def test_the_sakha_treasurer_role_alone_shows_nothing(self):
        assert chips({"scopes": [role("NSS_ERP_SAKHA_TREASURER")], "seats": []}) == []

    def test_nothing_held_shows_nothing(self):
        assert chips({"scopes": [], "seats": []}) == []


class TestFinanceStandsAlone:
    def test_the_highest_finance_role_is_its_own_chip(self):
        user = {"scopes": [role("NSS_ERP_SAKHA_ADMIN", "Sakha Administrator"), role("NSS_ERP_SAKHA_FINANCE_ADMIN", "Sakha Finance"),
                           role("NSS_ERP_KENDRA_FINANCE_ADMIN", "Kendra Finance")], "seats": []}
        assert chips(user) == ["Sakha Administrator", "Kendra Finance"]

    def test_a_finance_role_alone(self):
        assert chips({"scopes": [role("NSS_ERP_MAHILA_FINANCE_VIEWER", "Mahila Finance Viewer")], "seats": []}) == ["Mahila Finance Viewer"]


class TestThePositionBadges:
    """Owner 19-12-2026: "use predefined badges for gb positions" - a seat chip takes badges.css badge-position-*."""

    @pytest.mark.parametrize("position, cls", [
        ("PRESIDENT", "badge-position-president"), ("SECRETARY", "badge-position-secretary"),
        ("TREASURER", "badge-position-treasurer"), ("MEMBER", "badge-position-member"),
    ])
    def test_a_seat_chip_uses_its_positions_badge(self, position, cls):
        got = chip_objects({"scopes": [], "seats": [seat("SAKHA_GOVERNING_BODY", position, 1, "Ekamra", "o1")]})
        assert got[0]["cls"] == cls

    def test_role_and_finance_chips_keep_the_plain_look(self):
        got = chip_objects({"scopes": [role("NSS_ERP_ADMIN", "NSS ERP Administrator"), role("NSS_ERP_KENDRA_FINANCE_ADMIN", "Kendra Finance")], "seats": []})
        assert [c["cls"] for c in got] == ["", ""]

    def test_every_class_used_is_defined_in_badges_css(self):
        css = (ROOT / "frontend" / "assets" / "css" / "badges.css").read_text()
        for position in ("PRESIDENT", "VICE_PRESIDENT", "PARICHALAK", "SECRETARY", "ASSISTANT_SECRETARY", "JOINT_SECRETARY",
                         "TREASURER", "MUKHYA_PUJAKA", "MEMBER"):
            cls = chip_objects({"scopes": [], "seats": [seat("SAKHA_GOVERNING_BODY", position, 1, "E", "o1")]})[0]["cls"]
            assert f".{cls} " in css or f".{cls}{{" in css, cls


def test_the_api_returns_the_seats():
    from api.routers import auth
    from api.schemas.auth import MeResponse, SeatResponse
    from api.services import seat_service

    assert "seats" in MeResponse.model_fields and "position_order" in SeatResponse.model_fields
    assert "seat_service.seats_of_person(cur, user.person_pk)" in inspect.getsource(auth.me)
    src = inspect.getsource(seat_service.seats_of_person)
    assert "_SUBSTANTIVE_SEAT_SQL" in src and "_ACTING_SEAT_SQL" in src and "pm.display_order" in src


def test_the_top_bar_uses_the_ladder():
    js = LAYOUT_JS.read_text()
    assert "for (const chip of NSSLayout.identityChips(u))" in js and "NSS.positionBadgeClass(seat.position_code)" in js
    assert "seenRoles" not in js                     # the old one-chip-per-role loop is gone
