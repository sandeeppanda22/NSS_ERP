"""
The Sakha's local Mahila Sangha (owner decision 2026-12-09; ORG-BR-096 amendment) - DB-free: the creation rules of
api/services/local_mahila_service.py with its database helpers replaced, and the wiring (the one hook, the manual option, the uniqueness
trigger, the screen). The end-to-end behaviour is in tests/api/test_local_mahila.py (needs a database).
"""

import inspect
import re
from pathlib import Path

import psycopg2.errors
import pytest
from fastapi import HTTPException

from api import helpers
from api.routers import admin
from api.services import local_mahila_service as L

ROOT = Path(__file__).resolve().parents[2]


class _Cur:
    def __init__(self):
        self.sql = []

    def execute(self, sql, params=None):
        self.sql.append(" ".join(sql.split()))


@pytest.fixture
def audit(monkeypatch):
    calls = []
    monkeypatch.setattr(L, "log_audit", lambda cur, **kw: calls.append(kw))
    return calls


class TestTheAutomaticWay:
    def test_a_man_gets_nothing(self, monkeypatch, audit):
        monkeypatch.setattr(L, "is_female", lambda cur, pk: False)
        monkeypatch.setattr(L, "_insert", lambda *a, **k: pytest.fail("a man's affiliation must not create a Mahila Sangha"))
        assert L.ensure_for_affiliation(_Cur(), sangha_sevi_pk="m", organization_pk="s") is None and audit == []

    def test_a_woman_in_a_sakha_that_has_one_changes_nothing(self, monkeypatch, audit):
        monkeypatch.setattr(L, "is_female", lambda cur, pk: True)
        monkeypatch.setattr(L, "find_local_mahila_sangha", lambda cur, sakha: "existing")
        monkeypatch.setattr(L, "_insert", lambda *a, **k: pytest.fail("never twice"))
        assert L.ensure_for_affiliation(_Cur(), sangha_sevi_pk="w", organization_pk="s") == "existing" and audit == []

    def test_the_first_woman_creates_it_and_it_is_audited_as_automatic(self, monkeypatch, audit):
        monkeypatch.setattr(L, "is_female", lambda cur, pk: True)
        monkeypatch.setattr(L, "find_local_mahila_sangha", lambda cur, sakha: None)
        made = []
        monkeypatch.setattr(L, "_insert", lambda cur, sakha, name: made.append((sakha, name)) or "new")
        cur = _Cur()
        assert L.ensure_for_affiliation(cur, sangha_sevi_pk="w", organization_pk="sakha-1") == "new"
        assert made == [("sakha-1", None)]                              # the default name: "<Sakha> Mahila Sangha"
        assert audit[0]["detail"]["source"] == "AUTOMATIC" and audit[0]["table_name"] == "organization"
        assert "SAVEPOINT local_mahila_create" in cur.sql and "RELEASE SAVEPOINT local_mahila_create" in cur.sql

    def test_two_women_joining_at_once_do_not_fail_the_second_enrolment(self, monkeypatch, audit):
        monkeypatch.setattr(L, "is_female", lambda cur, pk: True)
        finds = iter([None, "winner"])                                   # nobody yet, then the other transaction's row
        monkeypatch.setattr(L, "find_local_mahila_sangha", lambda cur, sakha: next(finds))

        def lose(cur, sakha, name):
            raise psycopg2.errors.UniqueViolation()
        monkeypatch.setattr(L, "_insert", lose)
        cur = _Cur()
        assert L.ensure_for_affiliation(cur, sangha_sevi_pk="w", organization_pk="s") == "winner"
        assert "ROLLBACK TO SAVEPOINT local_mahila_create" in cur.sql and audit == []


class TestTheManualWay:
    def test_a_sakha_that_has_one_gets_409(self, monkeypatch, audit):
        monkeypatch.setattr(L, "find_local_mahila_sangha", lambda cur, sakha: "existing")
        with pytest.raises(HTTPException) as e:
            L.create_local_mahila_sangha(_Cur(), sakha_pk="s", name="X")
        assert e.value.status_code == 409 and "ORG-BR-102" in e.value.detail

    def test_it_is_created_with_the_given_name_and_audited_as_manual(self, monkeypatch, audit):
        monkeypatch.setattr(L, "find_local_mahila_sangha", lambda cur, sakha: None)
        made = []
        monkeypatch.setattr(L, "_insert", lambda cur, sakha, name: made.append((sakha, name)) or "new")
        assert L.create_local_mahila_sangha(_Cur(), sakha_pk="s", name="Our Mahila Sangha", actor_pk="a", actor_user_account_pk="u") == "new"
        assert made == [("s", "Our Mahila Sangha")]
        assert audit[0]["detail"]["source"] == "MANUAL" and audit[0]["actor_pk"] == "a"

    def test_the_default_name(self):
        assert L.default_name("  Ekamra Sakha ") == "Ekamra Sakha Mahila Sangha"


class TestWhatItIs:
    SOURCE = inspect.getsource(L._insert)

    def test_no_code_and_the_sakhas_detail_is_copied(self):
        assert "organization_code, short_code" in self.SOURCE and "NULL, NULL" in self.SOURCE
        for column in ("address_line_1", "country_pk", "district_pk", "postal_code_pk", "org_email", "mobile_number"):
            assert column in L._COPIED_FROM_SAKHA

    def test_only_a_sakha_can_host_it(self):
        assert "require_sakha_organization" in self.SOURCE

    def test_the_female_rule_is_the_derived_one(self):
        src = inspect.getsource(L.is_female)
        assert "g.value_code = 'FEMALE'" in src and "p.gender_master_data_pk" in src


class _BodyCur:
    """Answers the three queries _ensure_governing_body asks: an existing body, the body type, and the INSERT's RETURNING."""
    def __init__(self, existing=False, body_type=True):
        self.existing, self.body_type, self.sql, self.params, self._row = existing, body_type, [], [], None

    def execute(self, sql, params=None):
        flat = " ".join(sql.split())
        self.sql.append(flat)
        self.params.append(params)
        if "FROM nss.body_master bm" in flat:
            self._row = (1,) if self.existing else None
        elif "FROM nss.body_type_master" in flat:
            self._row = ("type-pk",) if self.body_type else None
        elif "INSERT INTO nss.body_master" in flat:
            self._row = ("body-pk",)

    def fetchone(self):
        return self._row


class TestItsEmptyGoverningBody:
    """Owner 2026-12-09 (option B): created with the Sangha, the way a Sakha gets its Governing Body."""

    def test_the_body_belongs_to_the_sakha_and_is_empty(self, audit):
        cur = _BodyCur()
        assert L._ensure_governing_body(cur, "sakha-1", "Ekamra Sakha", "SKH7") == "body-pk"
        insert = next(p for s, p in zip(cur.sql, cur.params) if "INSERT INTO nss.body_master" in s)
        assert insert == ("type-pk", "SKH7_MAHILA_PM", "Ekamra Sakha Mahila Parichalana Mandali", "sakha-1")      # organization_pk = the SAKHA
        assert not any("body_member_assignment" in s for s in cur.sql)                                          # nobody is seated
        assert audit[0]["table_name"] == "body_master" and audit[0]["module"] == "governance"

    def test_a_sakha_that_already_has_one_gets_no_second(self, audit):
        cur = _BodyCur(existing=True)
        assert L._ensure_governing_body(cur, "sakha-1", "S", "SKH7") is None
        assert not any("INSERT INTO nss.body_master" in s for s in cur.sql) and audit == []

    def test_a_sakha_with_no_code_still_gets_a_unique_body_code(self, audit):
        cur = _BodyCur()
        L._ensure_governing_body(cur, "sakha-9", "Asana", None)
        insert = next(p for s, p in zip(cur.sql, cur.params) if "INSERT INTO nss.body_master" in s)
        assert insert[1] == "MPM_sakha-9"

    def test_a_missing_body_type_does_not_stop_the_organization(self, audit):
        assert L._ensure_governing_body(_BodyCur(body_type=False), "s", "S", "C") is None

    def test_both_ways_go_through_the_one_insert_that_makes_it(self):
        assert "_ensure_governing_body(cur, sakha_pk, sakha_name, sakha_code)" in inspect.getsource(L._insert)
        assert "_insert(" in inspect.getsource(L.create_local_mahila_sangha) and "_insert(" in inspect.getsource(L.ensure_for_affiliation)
        assert L.MAHILA_BODY_TYPE == "MAHILA_PARICHALANA_MANDALI"


class TestTheWiring:
    def test_one_hook_for_every_affiliation_path(self):
        src = inspect.getsource(helpers.insert_sakha_affiliation)
        assert "local_mahila_service.ensure_for_affiliation(cur, sangha_sevi_pk=sangha_sevi_pk, organization_pk=organization_pk)" in src
        assert src.index("RELEASE SAVEPOINT sakha_affiliation_insert") < src.index("ensure_for_affiliation") < src.index("return str(aff_pk)")

    def test_the_manual_option_is_gated_like_kumari_and_sevak(self):
        assert admin._SAKHA_GATED_TYPES == {"KUMARI_SANGHA", "SEVAK_SANGHA", "MAHILA_SANGHA"}
        src = inspect.getsource(admin.create_organization)
        assert 'if body.organization_type_code == "MAHILA_SANGHA":' in src and "local_mahila_service.create_local_mahila_sangha(" in src
        assert "The central Mahila Sangha is not created here." in src and "SAKHA_LIKE_ORG_TYPES" in src

    def test_the_manual_branch_returns_before_the_generic_insert(self):
        src = inspect.getsource(admin.create_organization)
        assert src.index('if body.organization_type_code == "MAHILA_SANGHA":') < src.index("INSERT INTO nss.organization (")

    def test_the_sakha_options_endpoint_serves_it(self):
        assert "if type_code not in _SAKHA_GATED_TYPES:" in inspect.getsource(admin.get_kumari_sevak_sakha_options)

    def test_the_central_mahila_sangha_is_still_not_creatable_here(self):
        src = inspect.getsource(admin.create_organization)
        assert "_STANDARD_CREATABLE_TYPES = {" in src and '"MAHILA_SANGHA"' not in src.split("_STANDARD_CREATABLE_TYPES = {")[1].split("}")[0]

    def test_the_uniqueness_trigger_covers_it(self):
        sql = (ROOT / "database/ddl/02_organization/05_organization_kumari_sevak_uniqueness_trigger.sql").read_text(encoding="utf-8")
        assert "IN ('KUMARI_SANGHA', 'SEVAK_SANGHA', 'MAHILA_SANGHA')" in sql

    def test_the_create_form_offers_it(self):
        js = (ROOT / "frontend/assets/js/admin.js").read_text(encoding="utf-8")
        html = (ROOT / "frontend/admin.html").read_text(encoding="utf-8")
        assert 'allowed.push("KUMARI_SANGHA", "SEVAK_SANGHA", "MAHILA_SANGHA");' in js
        assert re.search(r'return \["KUMARI_SANGHA", "SEVAK_SANGHA", "MAHILA_SANGHA"\]\.includes\(', js)
        assert "MAHILA_SANGHA: 'Mahila Sangha'" in html

    def test_the_rule_is_recorded(self):
        doc = (ROOT / "docs/03_Solution/modules/organization/04_organization_business_rules.md").read_text(encoding="utf-8")
        assert "Amendment (2026-12-09, owner-directed)" in doc and "local_mahila_service.py" in doc
