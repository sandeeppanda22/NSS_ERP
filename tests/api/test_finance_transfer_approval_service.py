"""
Sakha transfer approval, the one-person-two-seats rule and the payment note (owner decisions 2026-11-27) - the DB-free parts:
the pure rules, decide_transfer() / decide() against a stand-in cursor, the table file, the build wiring and the route wiring.
Runs with ``--noconftest``; nothing here touches a database.
"""

import inspect
import re
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi import HTTPException

from api.schemas import finance as S
from api.services import finance_approval as A

D = Decimal
ROOT = Path(__file__).resolve().parents[2]
DDL = (ROOT / "database/ddl/14_finance/28_finance_transfer_approval_step.sql").read_text()


class User:
    actor_pk = "11111111-1111-1111-1111-111111111111"
    user_account_pk = "22222222-2222-2222-2222-222222222222"
    person_pk = "33333333-3333-3333-3333-333333333333"


class TestTransferRequirement:
    @pytest.mark.parametrize("amount, limit, expected", [
        (D("1000"), D("5000"), A.REQUIRES_TREASURER),     # a small transfer: the Treasurer alone
        (D("5000"), D("5000"), A.REQUIRES_TREASURER),     # exactly the limit is still within it
        (D("5000.01"), D("5000"), A.REQUIRES_BOTH),       # a paisa above: the President too
        (D("1"), None, A.REQUIRES_BOTH),                  # no default limit: always both
    ])
    def test_requirement(self, amount, limit, expected):
        assert A.transfer_requirement(amount, limit) == expected


class TestPaymentNote:
    """A payment follows its expense's approval; only MORE money or a DIFFERENT person needs the Treasurer's note."""

    def test_a_payment_inside_the_approved_entry_needs_no_note(self):
        assert A.payment_note_problem(D("0"), D("5000"), D("5000"), "p1", "p1", None) is None
        assert A.payment_note_problem(D("2000"), D("3000"), D("5000"), None, None, None) is None      # part payments add up to the amount

    def test_no_person_named_on_either_side_is_not_a_difference(self):
        assert A.payment_note_problem(D("0"), D("100"), D("100"), None, "p2", None) is None
        assert A.payment_note_problem(D("0"), D("100"), D("100"), "p1", None, None) is None

    def test_more_money_needs_a_note(self):
        problem = A.payment_note_problem(D("0"), D("5000.01"), D("5000"), None, None, None)
        assert problem and "more than the approved amount" in problem and "note" in problem

    def test_earlier_payments_count_towards_the_total(self):
        assert A.payment_note_problem(D("4000"), D("1500"), D("5000"), None, None, None)

    def test_a_different_person_needs_a_note(self):
        problem = A.payment_note_problem(D("0"), D("100"), D("100"), "p1", "p2", "")
        assert problem and "different person" in problem

    def test_both_reasons_are_named_together(self):
        problem = A.payment_note_problem(D("0"), D("200"), D("100"), "p1", "p2", None)
        assert "more than" in problem and "different person" in problem

    @pytest.mark.parametrize("note", [None, "", "   "])
    def test_an_empty_note_does_not_count(self, note):
        assert A.payment_note_problem(D("0"), D("200"), D("100"), None, None, note)

    def test_a_real_note_clears_it(self):
        assert A.payment_note_problem(D("0"), D("200"), D("100"), "p1", "p2", "Price rose; paid the florist's cousin") is None


def _transfer(**over):
    base = {"financial_transfer_pk": "tr1", "transfer_reference": "FTR1", "amount": D("3000"), "status": "PENDING_APPROVAL",
            "created_by_sangha_sevi_pk": "creator-sevi"}
    base.update(over)
    return base


def _state(**over):
    base = {"applies": True, "requires": A.REQUIRES_BOTH, "limit": D("5000"), "steps": [], "next_stage": 1, "next_position": "TREASURER",
            "next_person_pk": User.person_pk, "next_cover_reason": None, "complete": False, "blocked_reason": None}
    base.update(over)
    return base


class _Cur:
    def __init__(self, world):
        self.world = world

    def execute(self, sql, params=None):
        if "INSERT INTO nss.finance_transfer_approval_step" in sql:
            self.world["inserted"].append(params)
        elif "INSERT INTO nss.finance_approval_step" in sql:
            self.world["inserted_txn"].append(params)

    def fetchone(self):
        return ("step-pk",)


@pytest.fixture
def world(monkeypatch):
    w = {"state": _state(), "maker": "someone-else", "inserted": [], "inserted_txn": [], "audited": [], "both_seats": False,
         "second": {"person_pk": User.person_pk, "position_code": "PRESIDENT", "cover_reason": None}}
    monkeypatch.setattr(A, "transfer_state", lambda cur, tr, org: w["state"])
    monkeypatch.setattr(A, "creator_person", lambda cur, pk: w["maker"])
    monkeypatch.setattr(A, "holds_next_seat", lambda cur, org, user, stage, kind="ENTRY", rule=None: w["both_seats"])
    monkeypatch.setattr(A, "approver_for_stage", lambda cur, org, stage, kind="ENTRY", rule=None: w["second"])
    monkeypatch.setattr(A, "log_audit", lambda cur, **kw: w["audited"].append(kw))
    monkeypatch.setattr(A, "_audit", lambda cur, user, action, txn, summary, detail: w["audited"].append({"action": action, "detail": detail}))
    w["cur"] = _Cur(w)
    return w


def decide(world, decision="APPROVED", remarks=None, transfer=None):
    return A.decide_transfer(world["cur"], User, transfer or _transfer(), "org", decision, remarks)


class TestDecideTransfer:
    def test_the_treasurer_approves_step_one_of_two(self, world):
        r = decide(world)
        assert r["final"] is None and r["stage"] == 1 and r["position"] == "TREASURER"
        assert world["inserted"][0][1:5] == (1, "TREASURER", "APPROVED", User.person_pk)

    def test_the_treasurer_alone_finishes_a_small_transfer(self, world):
        world["state"]["requires"] = A.REQUIRES_TREASURER
        assert decide(world)["final"] == "APPROVED"

    def test_the_second_step_finishes_it(self, world):
        world["state"].update(next_stage=2, next_position="PRESIDENT",
                              steps=[{"step_no": 1, "decision": "APPROVED", "decided_by_person_pk": "treasurer-person"}])
        assert decide(world)["final"] == "APPROVED"

    def test_only_the_person_in_the_seat_may_act(self, world):
        world["state"]["next_person_pk"] = "somebody-else"
        with pytest.raises(HTTPException) as e:
            decide(world)
        assert e.value.status_code == 403 and "sending organization" in e.value.detail and not world["inserted"]

    def test_a_vacant_seat_blocks(self, world):
        world["state"].update(next_person_pk=None, blocked_reason="The Treasurer seat of the sending organization is vacant, so nobody can approve yet.")
        with pytest.raises(HTTPException) as e:
            decide(world)
        assert e.value.status_code == 422 and "vacant" in e.value.detail

    def test_only_a_transfer_waiting_for_approval_can_be_decided(self, world):
        with pytest.raises(HTTPException) as e:
            decide(world, transfer=_transfer(status="DRAFT"))
        assert e.value.status_code == 422 and "DRAFT" in e.value.detail

    def test_a_transfer_outside_the_chain_is_refused(self, world):
        world["state"]["applies"] = False
        with pytest.raises(HTTPException) as e:
            decide(world)
        assert e.value.status_code == 422

    def test_an_already_approved_transfer_is_refused(self, world):
        world["state"]["complete"] = True
        with pytest.raises(HTTPException) as e:
            decide(world)
        assert e.value.status_code == 422 and "already" in e.value.detail

    def test_the_treasurer_may_approve_what_they_recorded_themselves(self, world):
        world["maker"] = User.person_pk
        assert decide(world)["stage"] == 1

    def test_the_president_may_not_approve_what_they_recorded(self, world):
        world["maker"] = User.person_pk
        world["state"].update(next_stage=2, next_position="PRESIDENT", steps=[{"step_no": 1, "decision": "APPROVED", "decided_by_person_pk": "x"}])
        with pytest.raises(HTTPException) as e:
            decide(world)
        assert e.value.status_code == 403 and "recorded" in e.value.detail

    def test_the_second_approver_must_differ_from_the_first(self, world):
        world["state"].update(next_stage=2, next_position="PRESIDENT", next_cover_reason="ACTING_COVER",
                              steps=[{"step_no": 1, "decision": "APPROVED", "decided_by_person_pk": User.person_pk}])
        with pytest.raises(HTTPException) as e:
            decide(world)
        assert e.value.status_code == 403 and "different person" in e.value.detail

    def test_a_person_acting_on_behalf_is_recorded_as_such(self, world):
        world["state"].update(next_stage=2, next_position="PRESIDENT", next_cover_reason="ACTING_COVER",
                              steps=[{"step_no": 1, "decision": "APPROVED", "decided_by_person_pk": "treasurer-person"}])
        r = decide(world)
        assert r["final"] == "APPROVED" and r["position"] == "PRESIDENT"
        assert world["inserted"][0][2] == "PRESIDENT" and world["inserted"][0][6] == "ACTING_COVER"

    @pytest.mark.parametrize("remarks", [None, "", "   "])
    def test_a_rejection_needs_a_reason(self, world, remarks):
        with pytest.raises(HTTPException) as e:
            decide(world, "REJECTED", remarks)
        assert e.value.status_code == 422 and not world["inserted"]

    def test_a_rejection_with_a_reason_is_final(self, world):
        r = decide(world, "REJECTED", "Not for this Sakha")
        assert r["final"] == "REJECTED" and world["inserted"][0][3] == "REJECTED"

    def test_every_decision_is_audited_on_the_transfer(self, world):
        decide(world)
        assert world["audited"][0]["table_name"] == "financial_transfer" and world["audited"][0]["action"] == "APPROVE"


class TestOnePersonHoldingBothSeats:
    """Owner 2026-11-27: when one person holds the Treasurer seat AND the President / Secretary seat, ONE approval counts for both."""

    def test_a_transfer_is_approved_in_one_go(self, world):
        world["both_seats"] = True
        r = decide(world)
        assert r["final"] == "APPROVED" and r["stage"] == 2 and r["position"] == "PRESIDENT"
        assert [row[1:3] for row in world["inserted"]] == [(1, "TREASURER"), (2, "PRESIDENT")]

    def test_the_acting_president_seat_counts_when_the_same_person_acts(self, world):
        world["both_seats"] = True
        world["second"] = {"person_pk": User.person_pk, "position_code": "PRESIDENT", "cover_reason": "ACTING_COVER"}
        assert decide(world)["position"] == "PRESIDENT" and world["inserted"][1][6] == "ACTING_COVER"

    def test_a_small_transfer_needs_nothing_extra(self, world):
        world["both_seats"] = True
        world["state"]["requires"] = A.REQUIRES_TREASURER
        decide(world)
        assert len(world["inserted"]) == 1

    def test_a_rejection_records_no_second_step(self, world):
        world["both_seats"] = True
        decide(world, "REJECTED", "no")
        assert len(world["inserted"]) == 1

    def test_the_same_holds_for_a_spending_entry(self, world, monkeypatch):
        world["both_seats"] = True
        monkeypatch.setattr(A, "state", lambda cur, txn, org: _state())
        monkeypatch.setattr(A, "submit_problems", lambda cur, txn, org: None)
        txn = {"financial_transaction_pk": "t1", "transaction_reference": "FTX1", "transaction_type": "EXPENSE", "amount": D("9000"),
               "status": "PENDING_APPROVAL", "finance_head_pk": "h1", "created_by_sangha_sevi_pk": "creator-sevi"}
        r = A.decide(world["cur"], User, txn, "org", "APPROVED", None)
        assert r["final"] == "APPROVED" and [row[1] for row in world["inserted_txn"]] == [1, 2]


class TestTheTable:
    def test_it_keys_a_step_to_a_transfer_once(self):
        assert "financial_transfer_pk UUID NOT NULL" in DDL and "REFERENCES nss.financial_transfer (financial_transfer_pk)" in DDL
        assert re.search(r"uq_ftas_step\s+ON nss\.finance_transfer_approval_step \(financial_transfer_pk, step_no\) WHERE is_active = TRUE", DDL)

    def test_the_checks_are_rule_driven_not_fixed(self):
        """The seats and the number of steps come from nss.finance_approval_rule, so the table no longer fixes them (SOL-FIN-006)."""
        for needle in ("step_no >= 1", "REFERENCES nss.position_master (position_code)", "'APPROVED', 'REJECTED'",
                       "cover_reason IN ('ACTING_COVER')", "decision <> 'REJECTED'"):
            assert needle in DDL, needle
        assert "position_matches_step" not in DDL and "'TREASURER', 'PRESIDENT', 'SECRETARY'" not in DDL
        step17 = (ROOT / "database/ddl/14_finance/17_finance_approval_step.sql").read_text()
        assert "step_no >= 1" in step17 and "position_matches_step" not in step17 and "cover_reason IN ('ACTING_COVER')" in step17
        assert "SEAT_VACANT" not in step17 + DDL                # a vacant seat is Governance's: Finance records only the person acting on behalf

    def test_the_audit_columns_are_there(self):
        for col in ("is_active", "created_at", "created_by_sangha_sevi_pk", "updated_at", "updated_by_sangha_sevi_pk", "deleted_at",
                    "deleted_by_sangha_sevi_pk"):
            assert col in DDL, col

    @pytest.mark.parametrize("script", ["database/scripts/02_build.sh", "database/scripts/02_build.ps1", "render_build.sh"])
    @pytest.mark.parametrize("needle", [
        "28_finance_transfer_approval_step.sql", "29_finance_approval_rule.sql", "30_finance_approval_rule_change.sql",
        "08_finance_approval_rule_seed.sql",
    ])
    def test_every_build_script_runs_the_new_files(self, script, needle):
        assert needle in (ROOT / script).read_text()

    @pytest.mark.parametrize("script", ["database/scripts/02_build.sh", "database/scripts/02_build.ps1", "render_build.sh"])
    def test_no_build_script_knows_a_cover_table_any_more(self, script):
        assert "rule_cover" not in (ROOT / script).read_text()
        assert not (ROOT / "database/ddl/14_finance/30_finance_approval_rule_cover.sql").exists()

    def test_no_patch_script_for_the_payment_note(self):
        """Owner preference: DDL-only hard rebuilds, no fix scripts. The column is in the table's own DDL."""
        assert "deviation_note TEXT NULL" in (ROOT / "database/ddl/14_finance/08_financial_payment.sql").read_text()
        assert not (ROOT / "database/ddl/14_finance/29_finance_payment_deviation_note_patch.sql").exists()
        for script in ("database/scripts/02_build.sh", "database/scripts/02_build.ps1", "render_build.sh"):
            assert "deviation_note_patch" not in (ROOT / script).read_text()

    def test_the_tables_are_validated_and_on_the_live_feed(self):
        from api.routers.live import LIVE_FEED_TABLES

        for table in ("finance_transfer_approval_step", "finance_approval_rule", "finance_approval_rule_change"):
            assert table in LIVE_FEED_TABLES, table
            for script in ("database/scripts/03_validate.sh", "database/scripts/03_validate.ps1"):
                assert table in (ROOT / script).read_text(), (table, script)
        assert "finance_approval_rule_cover" not in LIVE_FEED_TABLES


RULE_DDL = (ROOT / "database/ddl/14_finance/29_finance_approval_rule.sql").read_text()
CHANGE_DDL = (ROOT / "database/ddl/14_finance/30_finance_approval_rule_change.sql").read_text()
SEED = (ROOT / "database/seed/12_finance/08_finance_approval_rule_seed.sql").read_text()


class TestTheRulesTables:
    def test_a_rule_belongs_to_a_level_or_to_one_organization(self):
        assert "(organization_type_master_data_pk IS NULL) <> (organization_pk IS NULL)" in RULE_DDL
        assert "(organization_pk IS NULL) <> (organization_type_master_data_pk IS NULL)" in CHANGE_DDL

    def test_one_current_row_per_step_for_each_kind_of_owner(self):
        assert re.search(r"uq_far_default_step[\s\S]*?superseded_at IS NULL", RULE_DDL)
        assert re.search(r"uq_far_org_step[\s\S]*?superseded_at IS NULL", RULE_DDL)

    def test_a_bye_law_row_is_always_locked(self):
        assert "source_kind <> 'SOURCE_DERIVED' OR is_locked = TRUE" in RULE_DDL

    def test_a_cited_source_is_required_unless_it_is_the_owners_own_rule(self):
        assert "source_kind = 'OWNER_RULE' OR (source_reference IS NOT NULL" in RULE_DDL

    def test_payments_have_no_steps_of_their_own(self):
        assert "record_kind IN ('ENTRY', 'TRANSFER')" in RULE_DDL and "PAYMENT" not in RULE_DDL.split("chk_far_record_kind")[1].split(")")[0]

    def test_finance_keeps_nothing_about_who_sits_in_a_seat_or_acts_for_it(self):
        """Seats, holders and acting delegates are Governance's: the rule row names a seat and a body type, never a person or a cover seat."""
        table = RULE_DDL.split("CREATE TABLE")[1].lower()
        assert "person" not in table and "cover" not in table

    def test_a_change_names_who_decided_and_a_rejection_needs_a_reason(self):
        assert "status = 'PROPOSED' AND decided_by_person_pk IS NULL AND decided_at IS NULL" in CHANGE_DDL
        assert "status <> 'REJECTED' OR (decision_remarks IS NOT NULL" in CHANGE_DDL
        assert "uq_frc_open_org" in CHANGE_DDL and "uq_frc_open_type" in CHANGE_DDL

    def test_the_tables_carry_the_audit_columns(self):
        for ddl in (RULE_DDL, CHANGE_DDL):
            for col in ("is_active", "created_at", "created_by_sangha_sevi_pk", "updated_by_sangha_sevi_pk", "deleted_by_sangha_sevi_pk"):
                assert col in ddl, col


class TestTheSeed:
    def test_it_is_all_or_nothing_per_type_and_kind_so_a_rebuild_never_undoes_a_change(self):
        assert "WHERE NOT EXISTS" in SEED and "r.record_kind = k.record_kind" in SEED
        assert "r.superseded_at IS NULL" not in SEED

    def test_the_bye_law_rows_are_the_treasurer_and_secretary_pair(self):
        for line in (l for l in SEED.splitlines() if "SOURCE_DERIVED" in l and l.lstrip().startswith("('")):
            assert "'KENDRA'" in line or "'MAHILA_SANGHA'" in line
            assert "'TREASURER'" in line or "'SECRETARY'" in line
        assert SEED.count("'SOURCE_DERIVED'") >= 4

    def test_there_is_no_cover_in_the_seed_who_acts_for_an_empty_seat_is_governances(self):
        assert "finance_approval_rule_cover" not in SEED and "cover_order" not in SEED

    def test_every_organization_type_is_treasurer_then_the_pair_the_rules_name(self):
        steps = {}
        for m in re.finditer(r"\('([A-Z_]+)',\s*'[A-Z_]+',\s*(\d),\s*'([A-Z_]+)'", SEED):
            steps.setdefault(m.group(1), {})[int(m.group(2))] = m.group(3)
        assert steps["SAKHA_SANGHA"] == {1: "TREASURER", 2: "PRESIDENT"} and steps["SAKHA_ASANA"] == {1: "TREASURER", 2: "PRESIDENT"}
        assert steps["KENDRA"] == {1: "TREASURER", 2: "SECRETARY"} and steps["MAHILA_SANGHA"] == {1: "TREASURER", 2: "SECRETARY"}
        for level in ("ANCHALIKA_SANGHA", "ZILLA_SANGHA", "PATHA_CHAKRA", "SEVAK_SANGHA"):
            assert steps[level] == {1: "TREASURER", 2: "PRESIDENT"}, level

    def test_the_change_reference_sequence_is_seeded(self):
        assert "'FINANCE_APPROVAL_RULE_CHANGE'" in SEED and "'FRC'" in SEED


class TestSchemas:
    def test_a_payment_may_carry_a_note(self):
        assert S.PaymentCreate(payment_date="2026-11-27", amount=D("10"), deviation_note="why").deviation_note == "why"
        assert S.PaymentCreate(payment_date="2026-11-27", amount=D("10")).deviation_note is None

    def test_the_payment_response_shows_it(self):
        assert "deviation_note" in S.PaymentResponse.model_fields

    def test_the_result_shapes_exist(self):
        for name in ("TransferApprovalState", "TransferApprovalResult", "MyTransferApprovalItem", "MyTransferApprovals"):
            assert hasattr(S, name), name


class TestRoutes:
    BASE = "/api/v1/finance"

    def test_the_new_routes_are_registered(self):
        from api.main import app

        routes = {(m, r.path) for r in app.routes if getattr(r, "methods", None) for m in r.methods}
        for method, path in (("GET", "/transfers/{transfer_pk}/approval"), ("GET", "/my-transfer-approvals"),
                             ("POST", "/transfers/{transfer_pk}/approve"), ("POST", "/transfers/{transfer_pk}/reject")):
            assert (method, self.BASE + path) in routes, (method, path)

    def test_the_decision_routes_are_login_only(self):
        from api.main import app

        for path in ("/transfers/{transfer_pk}/approve", "/transfers/{transfer_pk}/reject", "/my-transfer-approvals"):
            route = next(r for r in app.routes if getattr(r, "path", "") == self.BASE + path)
            names = {getattr(d.call, "__name__", "") for d in route.dependant.dependencies}
            assert "get_current_user" in names, path

    def test_the_ordinary_screen_refuses_to_approve_a_sakha_transfer(self):
        from api.routers import finance as F

        source = inspect.getsource(F.transition_transfer)
        assert "is_chain_org" in source and '"APPROVED"' in source

    def test_the_ordinary_screen_and_the_chain_share_one_mover(self):
        from api.routers import finance as F
        from api.routers import finance_approval as R

        assert "_move_transfer" in inspect.getsource(F.transition_transfer) and "F._move_transfer" in inspect.getsource(R._decide_transfer)

    def test_a_sakha_payment_checks_the_note_and_another_level_keeps_its_cap(self):
        from api.routers import finance as F

        source = inspect.getsource(F.create_payment)
        assert "payment_note_problem" in source and "more than the transaction amount" in source
