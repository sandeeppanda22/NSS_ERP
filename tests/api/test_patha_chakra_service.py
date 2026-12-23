"""
NSS ERP — Patha Chakra rules (owner 20-12-2026; ORG-BR-110..120): the pure parts of api/services/patha_chakra_service.py and the
router's wiring. DB-free: runs with --noconftest. The database behaviour is tests/api/test_patha_chakra.py.
"""
import inspect

from api.routers import admin, patha_chakra as R
from api.services import event_service as ES
from api.services import patha_chakra_service as svc


class TestWhoMayBeAMember:
    def test_a_valid_active_sangha_sevi_in_no_patha_chakra(self):
        assert svc.member_problem({"active": True, "valid_patra": True, "member_of": None}) is None

    def test_not_active(self):
        assert svc.member_problem({"active": False, "valid_patra": True}) == "is not an active Sangha Sevi"
        assert svc.member_problem(None) == "is not an active Sangha Sevi"

    def test_no_valid_parichaya_patra(self):
        assert svc.member_problem({"active": True, "valid_patra": False}) == "has no valid Parichaya Patra"

    def test_one_patha_chakra_at_a_time(self):
        assert svc.member_problem({"active": True, "valid_patra": True, "member_of": "pc1"}) == "already belongs to a Patha Chakra"
        assert svc.member_problem({"active": True, "valid_patra": True, "member_of": "pc1"},
                                  for_organization_pk="pc1") == "is already a member of this Patha Chakra"

    def test_valid_means_active_and_within_its_dates(self):
        sql = svc.VALID_PATRA_SQL("x.sangha_sevi_pk")
        assert "pp.status = 'ACTIVE'" in sql and "pp.valid_from <=" in sql and "pp.valid_to >=" in sql and "Asia/Kolkata" in sql


class TestNamingAMemberByName:
    """owner 2026-12-23: a member is found by NAME (3+ letters), the list is capped, and each entry says why he cannot be named."""

    def test_a_short_text_finds_nobody_and_asks_the_database_nothing(self):
        class NoCursor:
            def execute(self, *a, **k):
                raise AssertionError("a short text must not reach the database")
        assert svc.search_by_name(NoCursor(), "Sa") == []
        assert svc.search_by_name(NoCursor(), "  ") == []

    def test_the_limits_and_the_endpoint(self):
        assert svc.SEARCH_MIN_LETTERS == 3 and svc.SEARCH_LIMIT == 10
        src = inspect.getsource(R.member_search)
        assert "min_length=3" in src and "svc.search_by_name" in src
        assert any(r.path.endswith("/member-search") for r in R.router.routes)

    def test_the_search_route_is_registered_before_the_catch_all_org_route(self):
        paths = [r.path for r in R.router.routes]
        assert paths.index("/api/v1/patha-chakra/member-search") < paths.index("/api/v1/patha-chakra/{organization_pk}")

    def test_the_text_is_matched_safely_and_the_problem_comes_from_the_one_rule(self):
        src = inspect.getsource(svc.search_by_name)
        assert "ILIKE %s" in src and "replace(\"%\", \"\\\\%\")" in src and "member_problem(" in src and "is_system_account = FALSE" in src


class TestTheApplication:
    def test_three_accepted_before_sending(self):
        assert svc.MIN_MEMBERS == 3
        assert "(2 accepted so far)" in svc.send_problem({"a": "ACCEPTED", "b": "ACCEPTED", "c": "INVITED", "d": "DECLINED"})
        assert svc.send_problem({"a": "ACCEPTED", "b": "ACCEPTED", "c": "ACCEPTED"}) is None

    def test_the_area_is_required(self):
        assert svc.area_problem(1, 2, None) is not None and svc.area_problem(1, 2, 3) is None

    def test_a_rejected_one_is_still_open_and_changeable(self):
        assert "REJECTED" in svc.OPEN_APPLICATION and "REJECTED" in svc.EDITABLE_APPLICATION and "SENT" not in svc.EDITABLE_APPLICATION


class TestWiring:
    def test_every_route_records_the_automatic_steps_first(self):
        for name, fn in inspect.getmembers(R, inspect.isfunction):
            if any(getattr(r, "endpoint", None) is fn for r in R.router.routes):
                assert "svc.catch_up(cur)" in inspect.getsource(fn), name

    def test_only_the_parichalak_decides(self):
        src = inspect.getsource(R.decide_application)
        assert "svc.is_parichalak(cur, user)" in src and "is_super_admin" not in src

    def test_the_parichalak_is_the_live_seat(self):
        assert "seat_service.sits_on_sql()" in inspect.getsource(svc.parichalak_sangha_sevi_pks)

    def test_members_are_checked_again_at_approval(self):
        assert "svc.require_members_ok(cur, accepted)" in inspect.getsource(R.decide_application)

    def test_catch_up_drops_the_lapsed_and_marks_under_three_inactive(self):
        src = inspect.getsource(svc.catch_up)
        assert "PARICHAYA_PATRA_NOT_VALID" in src and "BECAME_INACTIVE" in src and "< %s" in src and "MIN_MEMBERS" in src

    def test_create_organization_refuses_a_patha_chakra(self):
        src = inspect.getsource(admin.create_organization)
        assert 'body.organization_type_code == "PATHA_CHAKRA"' in src and "Apply for a Patha Chakra" in src

    def test_an_event_asks_the_real_members(self):
        sql = ES.patha_chakra_members_sql()
        assert "nss.patha_chakra_member m" in sql and svc.VALID_PATRA_SQL("m.sangha_sevi_pk") in sql
