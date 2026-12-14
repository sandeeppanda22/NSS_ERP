"""
Governance meetings - the rules (api/services/meeting_service.py, SOL-GOV-006 FROZEN 14-12-2026) and the router's shape.
DB-free: the pure rules, parity with the DDL CHECKs, the Bye-Law tables (who presides, quorum, four a year), the Finance
step mapping, and that authority is by seat / membership (no permission dependency stands in).
"""

import inspect
import re
from datetime import date
from pathlib import Path

import pytest
from fastapi import HTTPException

from api.services import live_register as LR
from api.services import meeting_service as MS

ROOT = Path(__file__).resolve().parents[2]
DDL = ROOT / "database" / "ddl" / "08_governance"


def _check(file: str, constraint: str) -> set[str]:
    text = (DDL / file).read_text(encoding="utf-8")
    m = re.search(rf"CONSTRAINT {constraint}\s+CHECK\s*\((.*?)\)(?:,\n\n|\n\);)", text, re.S)
    assert m, constraint
    return set(re.findall(r"'([A-Z_]+)'", m.group(1)))


def _meeting(kind="BODY", status="HELD", body_type="KENDRA_GOVERNING_BODY", org=None, meeting_id="GM1"):
    return {"meeting_kind": kind, "status": status, "meeting_id": meeting_id,
            "convening_body": {"body_type_code": body_type, "organization_pk": org} if body_type else None}


class TestOneDefinition:
    def test_the_vocabularies_equal_the_ddl(self):
        assert set(MS.KINDS) == _check("14_governance_meeting.sql", "chk_governance_meeting_kind")
        assert set(MS.STATUSES) == _check("14_governance_meeting.sql", "chk_governance_meeting_status")
        assert set(MS.DECISION_STATUSES) == _check("17_governance_meeting_decision.sql", "chk_governance_meeting_decision_status")
        assert set(MS.HISTORY_ACTIONS) == _check("18_governance_meeting_history.sql", "chk_governance_meeting_history_action")
        assert set(MS.NOTICE_ACTIONS) <= set(MS.HISTORY_ACTIONS)

    def test_the_numbers_come_from_the_shared_counter(self):
        """Owner 14-12-2026: all numbering automated, in sequence - next_id(), never typed."""
        src = inspect.getsource(MS)
        assert 'next_id(cur, "GOVERNANCE_MEETING")' in src and 'next_id(cur, "GOVERNANCE_MEETING_DECISION")' in src


class TestTheBuyeLawTables:
    def test_who_presides_is_shown_with_its_basis(self):
        assert "President of the Governing Body" in MS.presiding("COMBINED", None)["who"]
        assert MS.presiding("BODY", "ADVISORY_BOARD")["basis"] == "REF-003-D(c)"
        assert MS.presiding("GENERAL_BODY", None)["basis"] == "REF-003-E[b]"
        assert MS.presiding("MAHILA_GENERAL_BODY", None)["basis"] == "REF-MS-6(iii)(a)"
        assert "Owner rule" in MS.presiding("BODY", "SAKHA_GOVERNING_BODY")["basis"]          # the Bye-Law is silent

    def test_only_the_kendra_governing_body_has_a_quorum(self):
        assert MS.quorum("KENDRA_GOVERNING_BODY", "BODY", 5) == {"needed": 5, "present": 5, "met": True}
        assert MS.quorum("KENDRA_GOVERNING_BODY", "BODY", 4)["met"] is False
        assert MS.quorum("SAKHA_GOVERNING_BODY", "BODY", 9) is None and MS.quorum("ADVISORY_BOARD", "BODY", 9) is None
        assert MS.quorum("KENDRA_GOVERNING_BODY", "COMBINED", 9) is None

    def test_the_minimum_a_year(self):
        assert MS.MIN_PER_YEAR == {"KENDRA_GOVERNING_BODY": 4, "ADVISORY_BOARD": 4, "GENERAL_BODY": 1}
        assert MS.frequency_key("GENERAL_BODY", None) == "GENERAL_BODY" and MS.frequency_key("COMBINED", "KENDRA_GOVERNING_BODY") is None

    @pytest.mark.parametrize("d,start", [(date(2026, 4, 1), date(2026, 4, 1)), (date(2027, 3, 31), date(2026, 4, 1)), (date(2027, 1, 5), date(2026, 4, 1))])
    def test_the_financial_year(self, d, start):
        assert MS.financial_year_of(d) == (start, date(start.year + 1, 3, 31))


class TestStatusRules:
    def test_held_only_on_or_after_the_date(self):
        MS.check_held_date(date(2026, 1, 1), date(2026, 1, 1))
        with pytest.raises(HTTPException):
            MS.check_held_date(date(2026, 1, 2), date(2026, 1, 1))

    def test_a_final_meeting_refuses_changes(self):
        for status in ("HELD", "CANCELLED"):
            with pytest.raises(HTTPException) as e:
                MS.require_status({"status": status}, ("SCHEDULED",), "rescheduling it")
            assert e.value.status_code == 422

    def test_times_and_blank_text(self):
        from datetime import time
        with pytest.raises(HTTPException):
            MS.check_times(time(10), time(9))
        with pytest.raises(HTTPException):
            MS.require_text("   ", "The reason")


class TestTheFinanceLink:
    def test_every_audit_and_budget_purpose_has_its_meeting(self):
        from api.services import finance_audit as A
        purposes = {A.step_purpose(s) for s in (A.APPOINTED, A.PLACED_BEFORE_GB, A.APPROVED, A.PLACED_BEFORE_GENERAL_BODY)}
        purposes |= {A.step_purpose(s, "MAHILA") for s in (A.APPOINTED, A.APPROVED, A.PLACED_BEFORE_GENERAL_BODY)}
        assert purposes | {"KENDRA_GOVERNING_BODY"} == set(MS.STEP_MEETINGS)

    def test_a_meeting_fits_only_its_step(self):
        assert MS.meeting_fits(_meeting(), "KENDRA_GOVERNING_BODY") is None
        assert "another body" in MS.meeting_fits(_meeting(body_type="ADVISORY_BOARD"), "KENDRA_GOVERNING_BODY")
        assert "another body" in MS.meeting_fits(_meeting(org="sakha"), "KENDRA_GOVERNING_BODY")            # a Sakha's GB is not the Kendra's
        assert "is not one" in MS.meeting_fits(_meeting(kind="COMBINED"), "KENDRA_GOVERNING_BODY")
        assert MS.meeting_fits(_meeting(kind="COMBINED"), "COMBINED") is None
        assert "not been held" in MS.meeting_fits(_meeting(status="SCHEDULED"), "KENDRA_GOVERNING_BODY")
        assert MS.meeting_fits(_meeting(kind="GENERAL_BODY", body_type=None), "GENERAL_BODY") is None
        assert MS.meeting_fits(_meeting(body_type="MAHILA_PARICHALANA_MANDALI"), "MAHILA_GOVERNING_BODY") is None

    def test_the_finance_routers_resolve_the_meeting_and_check_first(self):
        from api.routers import finance_audit as FAR
        from api.routers import finance_budget as FBR
        apply_pass = inspect.getsource(FBR.apply_pass)
        assert apply_pass.index("B.validate_pass(budget)") < apply_pass.index("MS.resolve_step(")      # refuse BEFORE a meeting is recorded
        apply_step = inspect.getsource(FAR.apply_step)
        assert "validate_gb" in apply_step and apply_step.index("[step](audit)") < apply_step.index("_resolve(")
        create = inspect.getsource(FAR.create_audit)
        assert create.index("A.check_can_start(") < create.index("_resolve(")


class TestTheSharedRegister:
    def test_event_and_meeting_attendance_are_one_implementation(self):
        """Owner 12-12-2026: "use this for all types of attendance marker"."""
        from api.routers import attendance, governance_meetings
        for fn in (attendance.event_live, attendance.mark_event_attendance):
            assert "live_register." in inspect.getsource(fn)
        for fn in (governance_meetings.meeting_live, governance_meetings.mark_meeting_attendance):
            assert "LR." in inspect.getsource(fn)
        assert LR.EVENT_ATTENDANCE.day == "event_day_pk" and LR.MEETING_ATTENDANCE.day is None
        assert LR.key("p") == "p|WHOLE" and LR.key("p", "d") == "p|d"

    def test_the_valid_parichaya_rule_is_written_once(self):
        assert "pp.valid_from <= %(on)s AND pp.valid_to >= %(on)s" in MS.VALID_PARICHAYA_SQL
        assert MS.VALID_PARICHAYA_SQL in MS.GENERAL_BODY_SQL
        router_src = (ROOT / "api" / "routers" / "governance_meetings.py").read_text(encoding="utf-8")
        assert "parichaya_patra" not in router_src


class TestRouterShape:
    def test_every_route_needs_a_login_and_no_permission_stands_in_for_the_seat(self):
        from api.dependencies.auth import get_current_user
        from api.routers.governance_meetings import router

        def deps(route):
            out, stack = set(), list(route.dependant.dependencies)
            while stack:
                d = stack.pop()
                out.add(d.call)
                stack.extend(d.dependencies)
            return out

        for route in router.routes:
            calls = deps(route)
            assert get_current_user in calls, route.path
            assert not any(getattr(c, "__qualname__", "").startswith("require_") for c in calls), route.path

    def test_static_paths_come_before_the_meeting_path(self):
        from api.routers.governance_meetings import router
        paths = [r.path for r in router.routes]
        first_dynamic = paths.index("/api/v1/governance/meetings/{meeting_pk}")
        for static in ("/reference", "/my-decisions", "/notices", "/notices/seen", "/decisions/{governance_meeting_decision_pk}"):
            assert paths.index("/api/v1/governance/meetings" + static) < first_dynamic, static

    def test_the_register_poll_has_its_own_per_user_limit(self):
        from api.rate_limit import limiter
        assert limiter._route_limits.get("api.routers.governance_meetings.meeting_live")
