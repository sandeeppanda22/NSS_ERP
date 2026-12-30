"""
NSS ERP - a parent's / guardian's consent for a minor's registration (owner 2026-12-29): the rules in
api/services/guardian_consent_service.py, the wiring into registration and claim approval, and the pages.
DB-free (run with --noconftest). The database flow is in tests/api/test_guardian_consent.py.
"""
import re
from datetime import date
from pathlib import Path

import pytest
from fastapi import HTTPException

ROOT = Path(__file__).resolve().parents[2]


def _read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


@pytest.fixture(autouse=True)
def eighteen(monkeypatch):
    from api.services import settings_service
    monkeypatch.setattr(settings_service, "value", lambda key, cur=None: 18 if key == "MINOR_AGE_YEARS" else None)


class TestWhoIsAMinor:
    @pytest.mark.parametrize("born,on,age", [
        (date(2008, 12, 30), date(2026, 12, 30), 18),     # the birthday itself
        (date(2008, 12, 31), date(2026, 12, 30), 17),     # one day before
        (date(2000, 2, 29), date(2026, 2, 28), 25),       # leap-day birthday, not yet
        (date(2000, 2, 29), date(2026, 3, 1), 26),
    ])
    def test_age_on(self, born, on, age):
        from api.services import guardian_consent_service as GC
        assert GC.age_on(born, on) == age

    def test_is_minor_uses_the_setting(self):
        from api.services import guardian_consent_service as GC
        assert GC.is_minor(date(2010, 1, 1), on=date(2026, 12, 30)) is True
        assert GC.is_minor("2000-01-15", on=date(2026, 12, 30)) is False
        assert GC.is_minor(None) is False                     # no date of birth: not known to be a minor

    def test_a_minor_without_a_guardian_is_told_why(self):
        from api.services import guardian_consent_service as GC
        with pytest.raises(HTTPException) as e:
            GC.require_guardian_id("  ")
        assert e.value.status_code == 422 and "under 18" in e.value.detail
        assert GC.require_guardian_id(" ss12 ") == "SS12"

    def test_every_refusal_of_a_guardian_is_one_message(self):
        """The register page is public: the answer must not tell whether an ID exists, has a login or is a child."""
        from api.services import guardian_consent_service as GC
        src = _read("api/services/guardian_consent_service.py")
        body = src[src.index("def resolve_guardian"):src.index("def create_pending")]
        assert body.count("raise HTTPException") == 1 and "GUARDIAN_NOT_ACCEPTED" in body
        assert "account_status = 'ACTIVE'" in body and "ss.is_active = TRUE" in body
        assert GC.is_minor.__name__ in body                    # a child cannot be a guardian


class TestApproval:
    def test_no_consent_row_means_nothing_to_wait_for(self, monkeypatch):
        from api.services import guardian_consent_service as GC
        monkeypatch.setattr(GC, "for_claims", lambda cur, pks: {})
        assert GC.approval_problem(None, "c1") is None

    @pytest.mark.parametrize("status,blocked,word", [("PENDING", True, "has not given"), ("REFUSED", True, "refused"),
                                                     ("GIVEN", False, None)])
    def test_only_a_given_consent_lets_the_claim_be_approved(self, monkeypatch, status, blocked, word):
        from api.services import guardian_consent_service as GC
        monkeypatch.setattr(GC, "for_claims", lambda cur, pks: {"c1": {
            "guardian_consent_status": status, "guardian_name": "Parent", "guardian_id": "SS1", "guardian_consent_remarks": None}})
        problem = GC.approval_problem(None, "c1")
        assert (problem is not None) is blocked
        if word:
            assert word in problem

    def test_approval_checks_consent_after_the_scope(self):
        src = _read("api/routers/claim_approval.py")
        approve = src[src.index("def approve_claim"):]
        assert approve.index("org_in_scope(cur, user, org_pk)") < approve.index("GC.require_approvable(cur, claim_pk)")


class TestRegistrationWiring:
    def test_both_forms_take_the_guardian(self):
        from api.routers.registration import ClaimExistingRequest, RegisterRequest
        for model in (RegisterRequest, ClaimExistingRequest):
            assert model.model_fields["guardian_id"].default is None

    def test_the_guardian_is_checked_before_anything_is_saved_and_recorded_with_the_claim(self):
        src = _read("api/routers/registration.py")
        reg = src[src.index("def register("):]
        assert reg.index("GC.resolve_guardian(cur, body.guardian_id)") < reg.index("INSERT INTO nss.person")
        assert "if body.has_membership and GC.is_minor(body.date_of_birth)" in reg
        assert reg.index("INSERT INTO nss.registration_claim") < reg.index("GC.create_pending(cur, claim_pk, person_pk, guardian_person_pk)")
        claim = src[src.index("def claim_existing("):src.index("def register(")]
        assert claim.index("GC.resolve_guardian(cur, body.guardian_id, person_pk)") < claim.index("INSERT INTO nss.registration_claim")
        assert "GC.create_pending(cur, claim_pk, person_pk, guardian_person_pk)" in claim

    def test_the_page_learns_the_age_from_the_server(self):
        from api.routers.registration import RegisterReferenceDataResponse
        assert "minor_age_years" in RegisterReferenceDataResponse.model_fields

    def test_the_table_is_in_every_build_and_validate_script(self):
        for script in ("database/scripts/02_build.sh", "database/scripts/02_build.ps1", "render_build.sh"):
            assert "10_registration_guardian_consent.sql" in _read(script), script
        for script in ("database/scripts/03_validate.sh", "database/scripts/03_validate.ps1"):
            assert "registration_guardian_consent" in _read(script), script

    def test_the_statuses_match_the_table_check(self):
        from api.services import guardian_consent_service as GC
        ddl = _read("database/ddl/06_authentication/10_registration_guardian_consent.sql")
        listed = re.search(r"consent_status IN \(([^)]*)\)", ddl).group(1)
        assert [v.strip().strip("'") for v in listed.split(",")] == [GC.PENDING, GC.GIVEN, GC.REFUSED]
        assert "guardian_person_pk <> minor_person_pk" in ddl


class TestThePages:
    def test_register_asks_for_the_guardian_only_for_a_minor_who_claims_membership(self):
        html = _read("frontend/register.html")
        step2 = html[html.index('x-show="step === 2"'):html.index('x-show="step === 3"')]
        assert 'x-show="needsGuardian()"' in step2 and 'x-model="form.guardian_id"' in step2
        assert "(needsGuardian() && !form.guardian_id.trim())" in step2
        js = _read("frontend/assets/js/register.js")
        assert js.count("if (this.needsGuardian()) payload.guardian_id") == 2      # new registration + existing claim
        assert "this.minorAgeYears = data.minor_age_years" in js

    def test_the_guardian_answers_on_pending_items(self):
        html = _read("frontend/dashboard.html")
        assert 'x-for="item in guardianConsents"' in html and "decideGuardianConsent(item, true)" in html
        js = _read("frontend/assets/js/dashboard.js")
        assert "this._loadGuardianConsents()," in js and "this.myPendingGuardianConsentsCount()" in js
        assert "registration_guardian_consent: [\"pendingItems\"]" in js

    def test_the_administrator_sees_the_consent_and_cannot_approve_before_it(self):
        html = _read("frontend/admin.html")
        assert "claimConsentBlocked(selectedClaim)" in html and "claimConsentText(selectedClaim)" in html
        js = _read("frontend/assets/js/admin.js")
        assert 'c.guardian_consent_status !== "GIVEN"' in js
