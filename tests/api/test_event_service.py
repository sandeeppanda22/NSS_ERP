"""
NSS ERP — DB-free tests of the Programmes & Events rules (api/services/event_service.py; SOL-MOD21-006, FROZEN
12-12-2026, §17 addendum). Run with --noconftest.

  * the vocabularies in the service equal the DDL CHECKs and the DB guard (one definition, three views);
  * the pure rules: "has it started", the status moves, rescheduling, who may register, the marking window, the
    organizer rule, copying sessions by day number, and who sees Advisory Board minutes;
  * the router's shape: every route has an auth dependency, the static paths come before /{event_pk}.
"""

import re
from datetime import date, timedelta
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi import HTTPException

from api.services import event_service as ES
from api.services.rbac_service import ScopeInfo, UserContext

ROOT = Path(__file__).resolve().parents[2]
DDL = ROOT / "database" / "ddl" / "16_programmes_events"
TODAY = date(2027, 1, 10)


def _check_values(file: str, constraint: str) -> set[str]:
    text = (DDL / file).read_text(encoding="utf-8")
    m = re.search(rf"CONSTRAINT {constraint}\s+CHECK\s*\((.*?)\)(?:,\n\n|\n\);)", text, re.S)
    assert m, constraint
    return set(re.findall(r"'([A-Z_]+)'", m.group(1)))


def _event(**over) -> dict:
    e = {"status": "PUBLISHED", "start_date": TODAY + timedelta(days=5), "end_date": TODAY + timedelta(days=6),
         "registration_open": True, "registration_closes_on": None, "completed_on": None}
    e.update(over)
    return e


def _user(*scopes: tuple[str, str]) -> UserContext:
    return UserContext(user_account_pk=uuid4(), person_pk=uuid4(), sangha_sevi_pk=uuid4(),
                       scopes=[ScopeInfo(role_code=r, scope_level=lvl, organization_pk=None, user_role_pk=None) for r, lvl in scopes])


class TestOneDefinition:
    def test_statuses_equal_the_ddl(self):
        assert set(ES.STATUSES) == _check_values("03_event.sql", "chk_event_status")

    def test_history_actions_equal_the_ddl(self):
        assert set(ES.HISTORY_ACTIONS) == _check_values("07_event_history.sql", "chk_event_history_action")

    def test_registration_statuses_equal_the_ddl(self):
        assert set(ES.REGISTRATION_STATUSES) == _check_values("12_event_registration.sql", "chk_event_registration_status")

    def test_the_moves_equal_the_db_guard(self):
        guard = (DDL / "13_programmes_events_guards.sql").read_text(encoding="utf-8")
        moves = {(src, dst) for src, targets in re.findall(r"OLD\.status = '([A-Z]+)'\s+AND NEW\.status IN \(([^)]*)\)", guard)
                 for dst in re.findall(r"'([A-Z]+)'", targets)}
        assert moves == set(ES.ALLOWED_MOVES)

    def test_the_length_limit_equals_the_ddl(self):
        assert "end_date - start_date <= 59" in (DDL / "03_event.sql").read_text(encoding="utf-8")
        assert ES.MAX_EVENT_DAYS == 60

    def test_the_organizer_types_follow_the_one_sakha_definition(self):
        """Decision #6 organizers, with the Sakha-like types from the ONE definition in Python and in SQL (never hard-coded)."""
        from api.helpers import SAKHA_LIKE_ORG_TYPES

        assert ES.DEFAULT_ORGANIZER_TYPES == ("KENDRA", *SAKHA_LIKE_ORG_TYPES, "ANCHALIKA_SANGHA", "ZILLA_SANGHA", "PATHA_CHAKRA", "MAHILA_SANGHA")
        seed = (ROOT / "database/seed/16_programmes_events/01_programmes_events_reference_data_patch.sql").read_text(encoding="utf-8")
        assert "ARRAY['KENDRA']::VARCHAR(50)[]" in seed and "nss.fn_is_sakha_like_org_type(md.value_code)" in seed
        assert "ARRAY['ANCHALIKA_SANGHA', 'ZILLA_SANGHA', 'PATHA_CHAKRA', 'MAHILA_SANGHA']::VARCHAR(50)[]" in seed

    def test_rasoutsaba_is_not_seeded(self):
        """Owner 13-12-2026: not added now; admins add it as a programme type when needed."""
        seed = (ROOT / "database/seed/16_programmes_events/01_programmes_events_reference_data_patch.sql").read_text(encoding="utf-8")
        assert "('RASOUTSABA'" not in seed


class TestStartedByItself:
    def test_a_published_event_is_active_from_its_start_date(self):
        assert ES.effective_status("PUBLISHED", TODAY, TODAY) == "ACTIVE"
        assert ES.effective_status("PUBLISHED", TODAY - timedelta(days=1), TODAY) == "ACTIVE"
        assert ES.effective_status("PUBLISHED", TODAY + timedelta(days=1), TODAY) == "PUBLISHED"

    @pytest.mark.parametrize("stored", ["DRAFT", "ACTIVE", "COMPLETED", "CANCELLED"])
    def test_nothing_else_changes_by_itself(self, stored):
        assert ES.effective_status(stored, TODAY - timedelta(days=3), TODAY) == stored


class TestMoves:
    @pytest.mark.parametrize("move", sorted(ES.ALLOWED_MOVES))
    def test_allowed(self, move):
        ES.check_move(*move)

    @pytest.mark.parametrize("move", [("DRAFT", "COMPLETED"), ("DRAFT", "ACTIVE"), ("PUBLISHED", "DRAFT"), ("ACTIVE", "DRAFT")])
    def test_refused(self, move):
        with pytest.raises(HTTPException) as exc:
            ES.check_move(*move)
        assert exc.value.status_code == 422

    @pytest.mark.parametrize("final", ["COMPLETED", "CANCELLED"])
    def test_no_reopening(self, final):
        with pytest.raises(HTTPException) as exc:
            ES.check_move(final, "PUBLISHED")
        assert "cannot be reopened" in exc.value.detail


class TestDates:
    def test_a_one_day_event_has_one_day(self):
        assert ES.event_dates(TODAY, TODAY) == [TODAY]

    def test_every_date_from_first_to_last(self):
        assert ES.event_dates(TODAY, TODAY + timedelta(days=2)) == [TODAY + timedelta(days=i) for i in range(3)]

    def test_sixty_days_at_most(self):
        assert len(ES.event_dates(TODAY, TODAY + timedelta(days=59))) == 60
        with pytest.raises(HTTPException):
            ES.event_dates(TODAY, TODAY + timedelta(days=60))

    def test_end_before_start(self):
        with pytest.raises(HTTPException):
            ES.check_dates(TODAY, TODAY - timedelta(days=1))


class TestReschedule:
    def test_the_status_follows_the_new_dates(self):
        assert ES.reschedule_status("ACTIVE", TODAY + timedelta(days=7), TODAY + timedelta(days=8), TODAY) == "PUBLISHED"
        assert ES.reschedule_status("PUBLISHED", TODAY, TODAY + timedelta(days=1), TODAY) == "ACTIVE"
        assert ES.reschedule_status("PUBLISHED", TODAY + timedelta(days=1), TODAY + timedelta(days=1), TODAY) == "PUBLISHED"

    @pytest.mark.parametrize("current", ["DRAFT", "COMPLETED", "CANCELLED"])
    def test_only_published_or_active(self, current):
        with pytest.raises(HTTPException):
            ES.reschedule_status(current, TODAY + timedelta(days=1), TODAY + timedelta(days=1), TODAY)

    def test_not_into_the_past(self):
        with pytest.raises(HTTPException) as exc:
            ES.reschedule_status("PUBLISHED", TODAY - timedelta(days=3), TODAY - timedelta(days=2), TODAY)
        assert "past" in exc.value.detail


class TestRegistration:
    def test_open_for_a_published_event(self):
        assert ES.registration_problem(_event(), TODAY) is None

    def test_open_while_it_runs(self):
        assert ES.registration_problem(_event(start_date=TODAY, end_date=TODAY), TODAY) is None

    @pytest.mark.parametrize("status", ["DRAFT", "COMPLETED", "CANCELLED"])
    def test_closed_otherwise(self, status):
        assert ES.registration_problem(_event(status=status), TODAY)

    def test_not_open(self):
        assert "not open" in ES.registration_problem(_event(registration_open=False), TODAY)

    def test_closing_date_passed(self):
        assert "closed on" in ES.registration_problem(_event(registration_closes_on=TODAY - timedelta(days=1)), TODAY)

    def test_finished(self):
        assert ES.registration_problem(_event(status="ACTIVE", start_date=TODAY - timedelta(days=3), end_date=TODAY - timedelta(days=1)), TODAY)


class TestMarkingWindow:
    def test_from_the_first_day(self):
        assert ES.marking_problem(_event(start_date=TODAY), TODAY) is None
        assert ES.marking_problem(_event(), TODAY) == "Attendance can be marked from the event's first day."

    def test_up_to_seven_days_after_completion(self):
        done = TODAY - timedelta(days=ES.LATE_MARKING_DAYS)
        assert ES.marking_problem(_event(status="COMPLETED", start_date=done, completed_on=done), TODAY) is None
        late = TODAY - timedelta(days=ES.LATE_MARKING_DAYS + 1)
        assert "7 days" in ES.marking_problem(_event(status="COMPLETED", start_date=late, completed_on=late), TODAY)

    @pytest.mark.parametrize("status,word", [("DRAFT", "draft"), ("CANCELLED", "cancelled")])
    def test_never_for_a_draft_or_a_cancelled_event(self, status, word):
        assert word in ES.marking_problem(_event(status=status, start_date=TODAY), TODAY)


class TestOrganizer:
    @pytest.mark.parametrize("code", ES.DEFAULT_ORGANIZER_TYPES)
    def test_the_default_levels(self, code):
        """Owner 13-12-2026 (§18): every type starts open to these levels, Zilla / Anchalika included."""
        assert ES.organizer_problem(code, "KENDRA", ES.DEFAULT_ORGANIZER_TYPES) is None

    @pytest.mark.parametrize("code", ["KUMARI_SANGHA", "SEVAK_SANGHA", "NILACHALA_KUTIRA", "ADVISORY_BOARD"])
    def test_others_are_refused(self, code):
        assert ES.organizer_problem(code, "KENDRA", ES.DEFAULT_ORGANIZER_TYPES)

    def test_the_advisory_board_is_never_a_default_choice(self):
        assert "ADVISORY_BOARD" not in ES.DEFAULT_ORGANIZER_TYPES

    def test_only_the_central_mahila_sangha(self):
        assert "central Mahila Sangha" in ES.organizer_problem("MAHILA_SANGHA", "SAKHA_SANGHA", ES.DEFAULT_ORGANIZER_TYPES)

    def test_the_advisory_board_for_its_meetings(self):
        assert ES.organizer_problem("ADVISORY_BOARD", "KENDRA", ["ADVISORY_BOARD"]) is None
        assert ES.organizer_problem("KENDRA", None, ["ADVISORY_BOARD"])


class TestCopy:
    def test_a_session_keeps_its_day_number(self):
        assert ES.copied_session_day(2, 3) == 2

    def test_a_day_the_new_dates_lack_leaves_the_session_untied(self):
        assert ES.copied_session_day(3, 2) is None
        assert ES.copied_session_day(None, 2) is None


class TestNoMeetingIsAnEvent:
    """SOL-MOD21-006 §19 (owner 14-12-2026): meetings, their minutes and decisions are Governance's."""

    def test_the_events_service_and_router_know_no_meeting(self):
        import api.routers.events as R
        assert not hasattr(ES, "can_see_minutes") and not hasattr(ES, "ADVISORY_BOARD_MEETING") and not hasattr(ES, "DECISION_STATUSES")
        paths = {r.path for r in R.router.routes}
        assert not any("minutes" in p or "decisions" in p for p in paths), paths


class TestRouterShape:
    def test_every_route_needs_a_login(self):
        from api.dependencies.auth import get_current_user
        from api.routers.events import router

        def deps(route):
            out, stack = set(), list(route.dependant.dependencies)
            while stack:
                d = stack.pop()
                out.add(d.call)
                stack.extend(d.dependencies)
            return out

        for route in router.routes:
            assert get_current_user in deps(route), route.path

    def test_static_paths_come_before_the_event_path(self):
        from api.routers.events import router

        paths = [r.path for r in router.routes]
        first_dynamic = paths.index("/api/v1/events/{event_pk}")
        for static in ("/reference", "/programme-types", "/venues", "/published", "/my-registrations", "/my-marking",
                       "/notices", "/sub-scopes"):
            assert paths.index("/api/v1/events" + static) < first_dynamic, static

    def test_every_write_catches_statuses_up_first(self):
        import inspect

        from api.routers import events as R

        for fn in (R.create_event, R.update_event, R.reschedule_event, R.copy_event, R.correct_event, R.register):
            assert "start_due_events(cur)" in inspect.getsource(fn), fn.__name__
        assert "start_due_events(cur)" in inspect.getsource(R._move)            # publish / cancel / complete


class TestWhoIsExpected:
    """§20.2 / §20.3 (owner 15/16-12-2026, approved 16-12-2026)."""

    def test_the_answers_are_the_ddls(self):
        assert set(ES.ANSWERS) == _check_values("10_event_attendance_response.sql", "chk_event_attendance_response_answer")
        assert ES.EXPECTED_ANSWERS == {"YES", "MAYBE"}

    @pytest.mark.parametrize("org_type,parent,kind", [
        ("KENDRA", None, "ALL"), ("MAHILA_SANGHA", "KENDRA", "WOMEN"), ("MAHILA_SANGHA", "SAKHA_SANGHA", "SUBTREE"),
        ("SAKHA_SANGHA", "ZILLA_SANGHA", "SUBTREE"), ("SAKHA_ASANA", "KENDRA", "SUBTREE"), ("ANCHALIKA_SANGHA", "KENDRA", "SUBTREE"),
        ("ZILLA_SANGHA", "ANCHALIKA_SANGHA", "SUBTREE"), ("PATHA_CHAKRA", "KENDRA", "PATHA_CHAKRA"),
    ])
    def test_who_the_organizing_body_asks(self, org_type, parent, kind):
        assert ES.asked_kind(org_type, parent) == kind

    def test_a_patha_chakra_asks_its_own_members(self):
        """Owner 20-12-2026: no Sakha is ever under a Patha Chakra (ORG-BR-088 / 090), so the subtree rule asked nobody. Its members
        are asked (ORG-BR-119): ACTIVE members holding a valid Parichaya Patra today (the one definition in patha_chakra_service)."""
        from api.services import patha_chakra_service as pcs
        sql = ES.asked_members_sql(ES.ASK_PATHA_CHAKRA)
        assert sql == ES.patha_chakra_members_sql()
        assert "nss.patha_chakra_member m" in sql and "m.organization_pk = %(org)s::uuid" in sql and "m.member_status = 'ACTIVE'" in sql
        assert pcs.VALID_PATRA_SQL("m.sangha_sevi_pk") in sql
        assert "ss.is_system_account = FALSE" in sql

    def test_the_subtree_question_reaches_home_and_darshak_affiliations_of_active_members(self):
        sql = ES.asked_members_sql(ES.ASK_SUBTREE)
        assert "nss.membership_sakha_affiliation" in sql and "a.effective_to IS NULL" in sql      # every open affiliation: home or Darshak
        assert "WITH RECURSIVE evt_subtree" in sql and "tree_depth" in sql                         # the shared, guarded subtree walk
        for kind in (ES.ASK_ALL, ES.ASK_WOMEN, ES.ASK_SUBTREE):
            assert "ss.is_system_account = FALSE" in ES.asked_members_sql(kind)
        assert "'FEMALE'" in ES.asked_members_sql(ES.ASK_WOMEN)

    @pytest.mark.parametrize("stored,start,problem", [
        ("DRAFT", TODAY + timedelta(days=5), "This event is not published yet."),
        ("PUBLISHED", TODAY + timedelta(days=5), None),
        ("PUBLISHED", TODAY + timedelta(days=1), None),
        ("PUBLISHED", TODAY, "Answers closed when the event began."),                 # the first day: ACTIVE by itself
        ("ACTIVE", TODAY - timedelta(days=1), "Answers closed when the event began."),
        ("COMPLETED", TODAY - timedelta(days=3), "Answers closed when the event began."),
        ("CANCELLED", TODAY + timedelta(days=5), "This event was cancelled."),
    ])
    def test_answers_change_until_the_first_day(self, stored, start, problem):
        assert ES.answer_problem({"stored_status": stored, "start_date": start}, TODAY) == problem

    def test_expected_is_yes_and_maybe_and_outside_registrations(self):
        assert ES.expected_count(yes=3, maybe=2, registered_outside=4) == 9


class TestTheEventsSubScope:
    """§20.5 / FIN-BR-069: what an event may name as its money."""

    ORG, EV = str(uuid4()), str(uuid4())

    def _scope(self, **over):
        s = {"scope_code": "EKM-EVT-2", "status": "ACTIVE", "scope_type": "EVENT", "parent_scope_pk": uuid4(), "financial_year_pk": uuid4(),
             "organization_pk": self.ORG, "event_pk": None}
        s.update(over)
        return s

    def _event(self):
        return {"event_pk": self.EV, "organizer_organization_pk": self.ORG}

    def test_a_year_sub_scope_of_the_organizer_is_accepted(self):
        assert ES.link_problem(self._scope(), self._event()) is None
        assert ES.link_problem(self._scope(event_pk=self.EV), self._event()) is None          # already this event's

    @pytest.mark.parametrize("over,words", [
        ({"status": "CLOSED"}, "closed"), ({"scope_type": "ORGANIZATION"}, "not an Event scope"),
        ({"parent_scope_pk": None}, "not a year sub-scope"), ({"financial_year_pk": None}, "not a year sub-scope"),
        ({"organization_pk": str(uuid4())}, "another Sangha"), ({"event_pk": str(uuid4())}, "another event"),
    ])
    def test_anything_else_is_refused_plainly(self, over, words):
        assert words in ES.link_problem(self._scope(**over), self._event())
        assert ES.link_problem(None, self._event()) == "That financial scope was not found."

    def test_the_finance_rule_of_a_sub_scope(self):
        from api.services.finance_contribution import sub_scope_problem
        org = str(uuid4())
        glob = {"scope_code": "EKM-EVT", "financial_year_pk": None, "organization_pk": org}
        assert sub_scope_problem(glob, uuid4(), org) is None
        assert "global scope" in sub_scope_problem({**glob, "financial_year_pk": uuid4()}, uuid4(), org)
        assert "choose its year" in sub_scope_problem(glob, None, org)
        assert "same Sangha" in sub_scope_problem(glob, uuid4(), str(uuid4()))

    def test_a_sub_scope_never_carries_forward(self):
        import inspect

        from api.routers.finance import carry_scopes_forward
        assert "fs.parent_scope_pk IS NULL" in inspect.getsource(carry_scopes_forward)


class TestTheEventFormOwnerRules:
    """Owner 17-12-2026 (SOL-MOD21-006 §21) - the pure parts."""

    def test_a_typed_name_makes_the_code(self):
        assert ES.programme_type_code_from_name("Gita Jayanti", set()) == "GITA_JAYANTI"
        assert ES.programme_type_code_from_name("Gita Jayanti", {"GITA_JAYANTI"}) == "GITA_JAYANTI_2"
        assert ES.programme_type_code_from_name("Gita Jayanti", {"GITA_JAYANTI", "GITA_JAYANTI_2"}) == "GITA_JAYANTI_3"
        assert ES.programme_type_code_from_name("2026 Rasa!", set()) == "T_2026_RASA"
        assert ES.programme_type_code_from_name("!!!", set()) == "TYPE"
        long = ES.programme_type_code_from_name("x" * 200, {"X" * 44})
        assert len(long) <= 50 and long.endswith("_2")

    def test_only_an_active_organization_with_premises_is_a_venue(self):
        assert ES.premises_problem(active=True, has_address=True) is None
        assert "not active" in ES.premises_problem(active=False, has_address=True)
        assert "no premises address" in ES.premises_problem(active=True, has_address=False)

    def test_the_standing_venues_are_singleton_organizations(self):
        from api.helpers import SINGLETON_ORG_TYPES
        assert set(ES.FIXED_VENUE_ORG_TYPES) <= set(SINGLETON_ORG_TYPES)

    def test_a_premises_address_is_read_never_copied(self):
        expr, joins = ES.org_address_sql("vo")
        assert "vo.address_line_1" in expr and "vo_pc.postal_code" in expr and "nss.city_village vo_cv" in joins
        assert ES.VENUE_ADDRESS_SQL.startswith("COALESCE(l.address_text, ")
        assert "AS location_address" in ES.EVENT_SELECT and "l.organization_pk AS location_organization_pk" in ES.EVENT_SELECT

    def test_the_organizer_is_the_creators_own(self):
        import inspect

        from api.routers import events as R
        create = inspect.getsource(R.create_event)
        assert "ES.require_own_organizer(cur, user, organizer, pt)" in create
        assert "ES.require_own_organizer(cur, user, org, pt)" in inspect.getsource(R.update_event)
        assert "if user.is_super_admin():" in inspect.getsource(ES.require_own_organizer)


class TestTheMoneySetUpWithTheEvent:
    """Owner 17-12-2026 (SOL-MOD21-006 §22) - the pure checks of the event form's Money section."""

    def _problem(self, **over):
        args = dict(financial_scope_pk=None, create_sub_scope=False, global_scope_pk=None, pranami_amount=None, pranami_account_pk=None,
                    registration_open=True)
        args.update(over)
        return ES.money_setup_problem(**args)

    def test_nothing_or_one_way_is_fine(self):
        assert self._problem() is None
        assert self._problem(financial_scope_pk=uuid4()) is None
        assert self._problem(create_sub_scope=True, global_scope_pk=uuid4(), pranami_amount=250, pranami_account_pk=uuid4()) is None

    def test_the_refusals(self):
        assert "not both" in self._problem(financial_scope_pk=uuid4(), create_sub_scope=True)
        assert "only when making" in self._problem(global_scope_pk=uuid4())
        assert "both its fixed amount and the account" in self._problem(financial_scope_pk=uuid4(), pranami_amount=250)
        assert "choose one or make one" in self._problem(pranami_amount=250, pranami_account_pk=uuid4())
        assert "let members register" in self._problem(financial_scope_pk=uuid4(), pranami_amount=250, pranami_account_pk=uuid4(),
                                                       registration_open=False)

    def test_a_year_sub_scope_is_reused_only_while_free(self):
        sub = {"scope_code": "EKM-EVT-2", "scope_name": "Rasa 2026-27", "parent_scope_name": "Rasa", "year_code": "2026-27",
               "status": "ACTIVE", "event_pk": None}
        assert ES.reusable_sub_scope_problem(sub) is None
        assert "keeps another event" in ES.reusable_sub_scope_problem({**sub, "event_pk": uuid4()})
        assert "closed" in ES.reusable_sub_scope_problem({**sub, "status": "CLOSED"})

    def test_it_reuses_finances_own_handlers(self):
        import inspect

        from api.routers import events as R
        make = inspect.getsource(R._make_year_sub_scope)
        assert make.count("FIN.create_scope(") == 2 and "FINANCE_MANAGE" in make and "ES.reusable_sub_scope_problem(sub)" in make
        pranami = inspect.getsource(R._make_event_pranami)
        assert "FIN_SETUP.create_event(" in pranami and "FINANCE_CONFIGURE" in pranami
        create = inspect.getsource(R.create_event)
        assert create.index("ES.money_setup_problem(") < create.index("SAVEPOINT event_create")      # refused before anything is written
        assert "ROLLBACK TO SAVEPOINT event_create" in create                                         # and all or nothing after
