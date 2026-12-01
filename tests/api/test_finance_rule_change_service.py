"""
Changing the Finance approval rules (SOL-FIN-006 sections 9 and 10, owner approval 2026-11-30) - the DB-free parts: the pure checks on a
proposal (shape, the Treasurer always first, the Bye-Law locks, "nothing to change"), the existence checks against a stand-in cursor, who
approves, how a new version is written, and the wiring of the endpoints. Runs with ``--noconftest``; nothing here touches a database.
"""

import inspect

import pytest
from fastapi import HTTPException

from api.schemas import finance as S
from api.services import finance_rule_change as C
from api.services import finance_rules as R


def step(no, position, body="SAKHA_GOVERNING_BODY", alone=False, **extra):
    base = {"step_no": no, "position_code": position, "body_type_code": body, "alone_within_limit": alone}
    base.update(extra)
    return base


def current(no, position, body="SAKHA_GOVERNING_BODY", alone=False, locked=False, kind="OWNER_RULE", ref=None):
    return step(no, position, body, alone, finance_approval_rule_pk=f"rule-{no}", is_locked=locked, source_kind=kind,
                source_reference=ref, version_no=1)


SAKHA = [current(1, "TREASURER", alone=True), current(2, "PRESIDENT")]
KENDRA = [current(1, "TREASURER", "KENDRA_GOVERNING_BODY", locked=True, kind="SOURCE_DERIVED", ref="NSS Bye-Law F[b]"),
          current(2, "SECRETARY", "KENDRA_GOVERNING_BODY", locked=True, kind="SOURCE_DERIVED", ref="NSS Bye-Law F[b]")]
ZILLA = [current(1, "TREASURER", "ZILLA_GOVERNING_BODY"), current(2, "PRESIDENT", "ZILLA_GOVERNING_BODY")]


class Cur:
    """Stand-in cursor: queues the rows of each execute() in order; records the SQL."""

    def __init__(self, *results):
        self.results = list(results)
        self.sql = []
        self.params = []
        self._cur = []

    def execute(self, sql, params=None):
        self.sql.append(" ".join(sql.split()))
        self.params.append(params)
        self._cur = self.results.pop(0) if self.results else []

    def fetchone(self):
        return self._cur[0] if self._cur else None

    def fetchall(self):
        return list(self._cur)


class User:
    actor_pk = "11111111-1111-1111-1111-111111111111"
    person_pk = "33333333-3333-3333-3333-333333333333"


class TestShape:
    def test_steps_are_numbered_from_one_without_gaps(self):
        assert C.shape_problem(C.normalise([step(1, "TREASURER"), step(3, "PRESIDENT")]))
        assert C.shape_problem(C.normalise([step(2, "TREASURER")]))
        assert C.shape_problem(C.normalise([step(1, "TREASURER"), step(2, "PRESIDENT")])) is None

    def test_the_steps_are_sorted_before_they_are_checked(self):
        assert [s["step_no"] for s in C.normalise([step(2, "PRESIDENT"), step(1, "TREASURER")])] == [1, 2]

    def test_at_most_five_steps(self):
        assert C.shape_problem(C.normalise([step(n, "TREASURER" if n == 1 else "SECRETARY") for n in range(1, 7)]))

    def test_each_step_needs_a_different_seat(self):
        assert "different seat" in C.shape_problem(C.normalise([step(1, "TREASURER"), step(2, "TREASURER")]))
        assert C.shape_problem(C.normalise([step(1, "TREASURER"), step(2, "SECRETARY"), step(3, "PRESIDENT")])) is None

    def test_a_step_needs_a_seat(self):
        assert "needs a seat" in C.shape_problem(C.normalise([step(1, "TREASURER"), step(2, "")]))

    def test_a_proposal_carries_no_cover_seats_governance_decides_who_acts_for_a_seat(self):
        got = C.normalise([{"step_no": 1, "position_code": "TREASURER", "body_type_code": "X", "cover": ["SECRETARY"]}])
        assert "cover" not in got[0]


class TestTheTreasurerIsAlwaysFirst:
    def test_the_first_step_must_be_the_treasurer(self):
        assert "Treasurer" in C.treasurer_problem(C.normalise([step(1, "SECRETARY")]))

    def test_the_treasurer_first_passes(self):
        assert C.treasurer_problem(C.normalise([step(1, "TREASURER"), step(2, "PRESIDENT")])) is None


class TestTheByeLawLocks:
    def test_a_locked_step_cannot_change_its_seat(self):
        proposal = C.normalise([step(1, "TREASURER", "KENDRA_GOVERNING_BODY"), step(2, "PRESIDENT", "KENDRA_GOVERNING_BODY")])
        problem = C.lock_problem(proposal, KENDRA)
        assert "Step 2" in problem and "Bye-Law" in problem and "F[b]" in problem

    def test_a_locked_step_cannot_be_dropped(self):
        assert C.lock_problem(C.normalise([step(1, "TREASURER", "KENDRA_GOVERNING_BODY")]), KENDRA)

    def test_a_locked_step_cannot_get_the_treasurer_alone_flag(self):
        proposal = C.normalise([step(1, "TREASURER", "KENDRA_GOVERNING_BODY", alone=True), step(2, "SECRETARY", "KENDRA_GOVERNING_BODY")])
        assert C.lock_problem(proposal, KENDRA)

    def test_the_same_locked_rule_passes_and_a_third_step_may_be_added(self):
        same = C.normalise([step(1, "TREASURER", "KENDRA_GOVERNING_BODY"), step(2, "SECRETARY", "KENDRA_GOVERNING_BODY")])
        assert C.lock_problem(same, KENDRA) is None
        assert C.lock_problem(same + [step(3, "PRESIDENT", "KENDRA_GOVERNING_BODY")], KENDRA) is None

    def test_an_unlocked_rule_may_change_freely(self):
        proposal = C.normalise([step(1, "TREASURER", alone=True), step(2, "SECRETARY")])
        assert C.lock_problem(proposal, SAKHA) is None

    def test_nothing_to_change_is_noticed(self):
        assert C.unchanged(C.normalise([step(1, "TREASURER", alone=True), step(2, "PRESIDENT")]), SAKHA)
        assert not C.unchanged(C.normalise([step(1, "TREASURER", alone=True), step(2, "SECRETARY")]), SAKHA)


class TestValidateSteps:
    def ok(self, positions=("TREASURER", "SECRETARY"), bodies=("SAKHA_GOVERNING_BODY",)):
        return Cur([(p,) for p in positions], [(b,) for b in bodies])

    def test_a_good_proposal_is_returned_normalised(self):
        out = C.validate_steps(self.ok(), [step(2, "SECRETARY"), step(1, "TREASURER", alone=True)], SAKHA)
        assert [s["step_no"] for s in out] == [1, 2]

    @pytest.mark.parametrize("proposal", [
        [step(1, "SECRETARY")],                                                           # the Treasurer is not first
        [step(1, "TREASURER", alone=True), step(2, "PRESIDENT")],                        # nothing changed
        [step(1, "TREASURER"), step(3, "PRESIDENT")],                                     # a gap
        [step(1, "TREASURER"), step(2, "TREASURER")],                                     # the same seat twice
    ])
    def test_a_bad_proposal_is_422_before_the_database_is_asked(self, proposal):
        cur = Cur()
        with pytest.raises(HTTPException) as e:
            C.validate_steps(cur, proposal, SAKHA)
        assert e.value.status_code == 422 and not cur.sql

    def test_a_locked_row_is_refused_whatever_else_is_right(self):
        with pytest.raises(HTTPException) as e:
            C.validate_steps(Cur(), [step(1, "TREASURER", "KENDRA_GOVERNING_BODY"), step(2, "PRESIDENT", "KENDRA_GOVERNING_BODY")], KENDRA)
        assert e.value.status_code == 422 and "cannot be changed" in e.value.detail

    def test_an_unknown_seat_is_named(self):
        with pytest.raises(HTTPException) as e:
            C.validate_steps(self.ok(positions=("TREASURER",)), [step(1, "TREASURER", alone=True), step(2, "WIZARD")], SAKHA)
        assert "WIZARD" in e.value.detail

    def test_an_unknown_body_type_is_named(self):
        with pytest.raises(HTTPException) as e:
            C.validate_steps(self.ok(bodies=()), [step(1, "TREASURER", alone=True), step(2, "SECRETARY")], SAKHA)
        assert "SAKHA_GOVERNING_BODY" in e.value.detail


class TestWhoApproves:
    def test_an_organizations_own_change_is_approved_by_its_president(self, monkeypatch):
        monkeypatch.setattr(C, "president_of_organization", lambda cur, org, steps: "p-president")
        assert C.approver_for(None, {"organization_pk": "org-1"}, SAKHA) == "p-president"

    def test_a_level_default_is_approved_by_the_kendra_president(self, monkeypatch):
        monkeypatch.setattr(C, "kendra_president", lambda cur: "p-kendra")
        monkeypatch.setattr(C, "president_of_organization", lambda cur, org, steps: pytest.fail("not the organization's President"))
        assert C.approver_for(None, {"organization_pk": None}, SAKHA) == "p-kendra"

    def test_nobody_when_the_seat_is_empty(self, monkeypatch):
        monkeypatch.setattr(C, "kendra_president", lambda cur: None)
        assert C.approver_for(None, {"organization_pk": None}, SAKHA) is None

    def test_the_president_is_read_from_the_live_seat_of_the_rules_body(self, monkeypatch):
        seen = {}
        monkeypatch.setattr(R, "body_for", lambda cur, body_type, org: seen.setdefault("body_type", body_type) and "body")
        monkeypatch.setattr(C.seat_service, "live_seat_holder", lambda cur, body, position: ("p-1", "pos", False) if position == "PRESIDENT" else None)
        assert C.president_of_organization(None, "org", C.normalise([step(1, "TREASURER", "ZILLA_GOVERNING_BODY")])) == "p-1"
        assert seen["body_type"] == "ZILLA_GOVERNING_BODY"


class TestTakingEffect:
    def test_the_old_rows_are_superseded_never_deleted_and_the_new_version_is_written(self):
        # MAX(version) = 1, then UPDATE (supersede), then one INSERT per step.
        cur = Cur([(1,)], [], [], [])
        version = C.apply_steps(cur, User, organization_pk="org-1", organization_type_pk=None, record_kind="ENTRY",
                                steps=C.normalise([step(1, "TREASURER", alone=True), step(2, "SECRETARY")]), baseline=SAKHA)
        assert version == 2
        sql = " | ".join(cur.sql)
        assert "UPDATE nss.finance_approval_rule SET superseded_at" in sql and "DELETE" not in sql.upper()
        assert sum("INSERT INTO nss.finance_approval_rule " in s for s in cur.sql) == 2
        assert "rule_cover" not in sql

    def test_a_changed_step_becomes_an_owner_rule_and_an_unchanged_one_keeps_its_label(self):
        cur = Cur([(0,)], [], [], [])
        C.apply_steps(cur, User, organization_pk="org-1", organization_type_pk=None, record_kind="ENTRY",
                      steps=C.normalise([step(1, "TREASURER", "KENDRA_GOVERNING_BODY"), step(2, "PRESIDENT", "KENDRA_GOVERNING_BODY")]), baseline=KENDRA)
        inserts = [(s, p) for s, p in zip(cur.sql, cur.params) if "INSERT INTO nss.finance_approval_rule " in s]
        kept, changed = inserts[0][1], inserts[1][1]
        assert "SOURCE_DERIVED" in kept and "NSS Bye-Law F[b]" in kept and True in kept          # step 1: the Bye-Law row, locked
        assert "OWNER_RULE" in changed and False in changed                                         # step 2: a new seat, an owner rule

    def test_a_level_default_is_written_against_the_type_not_an_organization(self):
        cur = Cur([(1,)], [], [])
        C.apply_steps(cur, User, organization_pk=None, organization_type_pk="type-1", record_kind="TRANSFER",
                      steps=C.normalise([step(1, "TREASURER")]), baseline=[current(1, "TREASURER")])
        assert "organization_pk IS NULL AND organization_type_master_data_pk = %s" in cur.sql[0]
        assert cur.params[2][0] == "type-1" and cur.params[2][1] is None


class TestSeatOptions:
    """The dropdown of seats names who sits in each seat now - the person acting on behalf included (SOL-FIN-006 seat lookup)."""

    @pytest.fixture
    def router(self, monkeypatch):
        from api.routers import finance_approval_rules as FR

        positions = [("PRESIDENT", "President"), ("SECRETARY", "Secretary"), ("TREASURER", "Treasurer")]
        held = {"PRESIDENT": ("p-acting", "pos", True), "SECRETARY": ("p-sec", "pos", False), "TREASURER": None}
        substantive = {"PRESIDENT": ("p-away", "pos"), "SECRETARY": ("p-sec", "pos"), "TREASURER": None}
        monkeypatch.setattr(FR.R, "body_for", lambda cur, body_type, org: "body")
        monkeypatch.setattr(FR.seat_service, "live_seat_holder", lambda cur, body, code: held[code])
        monkeypatch.setattr(FR.seat_service, "assignment_person_for_position", lambda cur, body, code: substantive[code])
        cur = Cur(positions, [("p-acting", "Asha Acting"), ("p-away", "Ravi Away"), ("p-sec", "Sita Secretary")])
        return FR, cur

    def test_the_acting_delegate_is_shown_with_the_person_they_stand_in_for(self, router):
        FR, cur = router
        by = {o["position_code"]: o for o in FR._seat_options(cur, "org-1", "SAKHA_GOVERNING_BODY")}
        assert by["PRESIDENT"]["holder_name"] == "Asha Acting" and by["PRESIDENT"]["is_acting"] is True
        assert by["PRESIDENT"]["substantive_name"] == "Ravi Away"

    def test_a_filled_seat_names_its_holder_and_an_empty_one_is_vacant(self, router):
        FR, cur = router
        by = {o["position_code"]: o for o in FR._seat_options(cur, "org-1", "SAKHA_GOVERNING_BODY")}
        assert by["SECRETARY"]["holder_name"] == "Sita Secretary" and by["SECRETARY"]["is_acting"] is False and by["SECRETARY"]["is_vacant"] is False
        assert by["TREASURER"]["holder_name"] is None and by["TREASURER"]["is_vacant"] is True

    def test_without_an_organization_only_the_titles_are_listed(self, monkeypatch):
        from api.routers import finance_approval_rules as FR

        cur = Cur([("PRESIDENT", "President")])
        assert FR._seat_options(cur) == [{"position_code": "PRESIDENT", "position_name": "President", "holder_name": None, "is_acting": False,
                                          "substantive_name": None, "is_vacant": False}]

    def test_the_plain_member_seat_is_not_an_office(self):
        from api.routers import finance_approval_rules as FR

        cur = Cur([("PRESIDENT", "President")])
        FR._seat_options(cur)
        assert "position_code <> 'MEMBER'" in cur.sql[0]

    def test_the_response_schema_carries_the_holder_fields(self):
        assert {"holder_name", "is_acting", "substantive_name", "is_vacant"} <= set(S.SeatOption.model_fields)

    ALL_POSITIONS = [("PRESIDENT", "President"), ("VICE_PRESIDENT", "Vice President"), ("PARICHALAK", "Parichalak"), ("SECRETARY", "Secretary"),
                     ("ASSISTANT_SECRETARY", "Assistant Secretary"), ("JOINT_SECRETARY", "Joint Secretary"), ("TREASURER", "Treasurer"),
                     ("MUKHYA_PUJAKA", "Mukhya Pujaka")]

    def codes(self, body_type, org=None):
        from api.routers import finance_approval_rules as FR

        return [o["position_code"] for o in FR._seat_options(Cur(self.ALL_POSITIONS), org, body_type)]

    def test_a_sakha_is_offered_only_the_posts_of_its_own_governing_body(self):
        # governance's composition: a Sakha has a President, Secretary and Treasurer - not the Kendra's Vice-President, Parichalak ...
        assert self.codes("SAKHA_GOVERNING_BODY") == ["PRESIDENT", "SECRETARY", "TREASURER"]

    def test_the_kendra_is_offered_its_own_posts_including_the_assistant_secretary(self):
        got = self.codes("KENDRA_GOVERNING_BODY")
        assert "ASSISTANT_SECRETARY" in got and "VICE_PRESIDENT" in got and "JOINT_SECRETARY" not in got

    def test_the_central_mahila_sangha_has_a_joint_secretary_and_a_local_one_has_not(self):
        assert "JOINT_SECRETARY" in self.codes("MAHILA_PARICHALANA_MANDALI")
        from api.routers import finance_approval_rules as FR

        assert FR._posts_of("MAHILA_PARICHALANA_MANDALI", "some-sakha") == ("PRESIDENT", "SECRETARY", "TREASURER")

    def test_the_other_levels_have_the_three_posts(self):
        for body in ("ANCHALIKA_GOVERNING_BODY", "ZILLA_GOVERNING_BODY", "PATHA_CHAKRA_GOVERNING_BODY", "SEVAK_SANGHA_EXECUTIVE"):
            assert self.codes(body) == ["PRESIDENT", "SECRETARY", "TREASURER"], body

    def test_an_unknown_body_type_offers_every_office(self):
        assert len(self.codes("SOME_NEW_BODY")) == len(self.ALL_POSITIONS)

    def test_every_seat_of_the_starting_matrix_is_a_post_of_its_body(self):
        """The seed rows must pass the very check a proposal passes, asked of Governance (the Kendra's Secretary, the Mahila Treasurer ...)."""
        import re
        from pathlib import Path

        from api.routers import finance_approval_rules as FR

        seed = (Path(__file__).resolve().parents[2] / "database/seed/12_finance/08_finance_approval_rule_seed.sql").read_text()
        bodies = {}
        for m in re.finditer(r"\('([A-Z_]+)',\s*'([A-Z_]+_(?:BODY|MANDALI|EXECUTIVE))',\s*\d,\s*'([A-Z_]+)'", seed):
            bodies.setdefault(m.group(1), (m.group(2), set()))[1].add(m.group(3))
        assert bodies
        for level, (body, seats) in bodies.items():
            posts = set(FR._posts_of(body, None))
            assert seats <= posts, (level, seats - posts)

    def test_the_posts_are_asked_of_governance_not_kept_in_finance(self):
        import inspect

        from api.routers import finance_approval_rules as FR
        from api.routers import governance as G

        assert "G.body_type_posts" in inspect.getsource(FR._posts_of)
        assert G.body_type_posts("SAKHA_GOVERNING_BODY") == ("PRESIDENT", "SECRETARY", "TREASURER")
        assert G.body_type_posts("NO_SUCH_BODY") is None


class TestSeatsMustBePostsOfTheBody:
    ALLOWED = {"SAKHA_GOVERNING_BODY": {"PRESIDENT", "SECRETARY", "TREASURER"}}

    def test_a_seat_the_body_does_not_have_is_refused_and_the_real_posts_are_named(self):
        proposal = C.normalise([step(1, "TREASURER"), step(2, "VICE_PRESIDENT")])
        problem = C.seat_problem(proposal, self.ALLOWED)
        assert "Step 2" in problem and "Vice President" in problem and "President, Secretary, Treasurer" in problem

    def test_the_posts_of_the_body_pass(self):
        assert C.seat_problem(C.normalise([step(1, "TREASURER"), step(2, "SECRETARY")]), self.ALLOWED) is None

    def test_no_list_means_no_check(self):
        assert C.seat_problem(C.normalise([step(1, "TREASURER"), step(2, "VICE_PRESIDENT")]), None) is None

    def test_validate_steps_applies_it_before_asking_the_database(self):
        cur = Cur()
        with pytest.raises(HTTPException) as e:
            C.validate_steps(cur, [step(1, "TREASURER", alone=True), step(2, "VICE_PRESIDENT")], SAKHA, self.ALLOWED)
        assert e.value.status_code == 422 and "not a post" in e.value.detail and not cur.sql

    def test_the_routes_pass_the_posts_of_the_organizations_own_body(self):
        import inspect

        from api.routers import finance_approval_rules as FR

        assert "_allowed_posts(proposed, body.organization_pk)" in inspect.getsource(FR.propose_change)
        assert "_allowed_posts(steps, change[\"organization_pk\"])" in inspect.getsource(FR._decide)


class TestSchemas:
    def test_a_change_names_a_known_record_kind(self):
        ok = {"record_kind": "ENTRY", "steps": [{"step_no": 1, "position_code": "TREASURER", "body_type_code": "X"}], "reason": "r"}
        assert S.RuleChangeCreate(**ok).record_kind == "ENTRY"
        with pytest.raises(Exception):
            S.RuleChangeCreate(**{**ok, "record_kind": "PAYMENT"})

    def test_a_reason_and_at_least_one_step_are_required(self):
        base = {"record_kind": "ENTRY", "steps": [{"step_no": 1, "position_code": "TREASURER", "body_type_code": "X"}]}
        with pytest.raises(Exception):
            S.RuleChangeCreate(**base, reason="")
        with pytest.raises(Exception):
            S.RuleChangeCreate(record_kind="ENTRY", steps=[], reason="r")


class TestRoutes:
    BASE = "/api/v1/finance"

    def routes(self):
        from api.main import app

        return {(m, r.path): r for r in app.routes if getattr(r, "methods", None) for m in r.methods}

    def test_every_route_is_registered(self):
        routes = self.routes()
        for method, path in (("GET", "/approval-rules"), ("GET", "/approval-rules/defaults"), ("GET", "/approval-rules/types"),
                             ("POST", "/approval-rule-changes"),
                             ("GET", "/approval-rule-changes"), ("GET", "/approval-rule-changes/{change_pk}"), ("GET", "/my-rule-approvals"),
                             ("POST", "/approval-rule-changes/{change_pk}/approve"), ("POST", "/approval-rule-changes/{change_pk}/reject"),
                             ("POST", "/approval-rule-changes/{change_pk}/withdraw")):
            assert (method, self.BASE + path) in routes, (method, path)

    def test_proposing_and_deciding_are_login_only_because_the_authority_is_a_seat(self):
        routes = self.routes()
        for method, path in (("POST", "/approval-rule-changes"), ("GET", "/my-rule-approvals"),
                             ("POST", "/approval-rule-changes/{change_pk}/approve"), ("POST", "/approval-rule-changes/{change_pk}/reject"),
                             ("POST", "/approval-rule-changes/{change_pk}/withdraw")):
            names = {getattr(d.call, "__name__", "") for d in routes[(method, self.BASE + path)].dependant.dependencies}
            assert "get_current_user" in names and "_check" not in names, path

    def test_reading_needs_a_finance_permission(self):
        routes = self.routes()
        for method, path in (("GET", "/approval-rules"), ("GET", "/approval-rules/defaults"), ("GET", "/approval-rule-changes"),
                             ("GET", "/approval-rule-changes/{change_pk}")):
            names = {getattr(d.call, "__name__", "") for d in routes[(method, self.BASE + path)].dependant.dependencies}
            assert "_check" in names or "_dep" in names or "get_current_user" not in names, path

    def test_the_authority_is_a_seat_never_a_permission_for_approving(self):
        from api.routers import finance_approval_rules as FR

        src = inspect.getsource(FR._decide)
        assert "_approver" in src and "has_permission" not in src and "is_super_admin" not in src

    def test_a_level_default_can_only_be_proposed_by_the_super_administrator(self):
        from api.routers import finance_approval_rules as FR

        assert "is_super_admin" in inspect.getsource(FR.propose_change)

    def test_the_approver_proposing_is_the_approval(self):
        from api.routers import finance_approval_rules as FR

        src = inspect.getsource(FR.propose_change)
        assert "_take_effect" in src and "str(approver) == str(user.person_pk)" in src

    def test_an_approved_change_is_checked_again_against_what_is_in_force_now(self):
        from api.routers import finance_approval_rules as FR

        assert "validate_steps" in inspect.getsource(FR._decide)
