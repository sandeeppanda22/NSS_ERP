"""
The public registration checks that tell whether a person is known are rate-limited per IP (owner 2026-12-29,
settings.REGISTRATION_CHECK_RATE_LIMIT, default "20/minute;200/hour"): check-duplicate (mobile / email),
lookup-existing (Person ID + date of birth -> name) and claim (the same pair). tests/conftest.py resets the
limiter before every test, so each test starts with a full budget.
"""
import pytest

pytestmark = pytest.mark.integration

PER_MINUTE = 20


def test_the_duplicate_check_refuses_the_21st_try_in_a_minute(anon_client):
    body = {"country_phone_code": "+91", "mobile_number": "9000000001", "email": "nobody-rl@example.com"}
    codes = [anon_client.post("/api/v1/register/check-duplicate", json=body).status_code for _ in range(PER_MINUTE + 1)]
    assert codes[:PER_MINUTE] == [200] * PER_MINUTE
    assert codes[PER_MINUTE] == 429


def test_the_person_id_lookup_refuses_the_21st_try_in_a_minute(anon_client):
    codes = [anon_client.post("/api/v1/register/lookup-existing",
                              json={"person_id": f"PX{i}", "date_of_birth": "1990-01-01"}).status_code
             for i in range(PER_MINUTE + 1)]
    assert set(codes[:PER_MINUTE]) == {404}       # no such person: the ordinary answer, counted all the same
    assert codes[PER_MINUTE] == 429


def test_the_limit_of_one_check_does_not_use_up_another(anon_client):
    """Each route keeps its own count, so a member who mistypes their Person ID can still check a mobile number."""
    for i in range(PER_MINUTE):
        anon_client.post("/api/v1/register/lookup-existing", json={"person_id": f"PY{i}", "date_of_birth": "1990-01-01"})
    r = anon_client.post("/api/v1/register/check-duplicate", json={"email": "nobody-rl2@example.com"})
    assert r.status_code == 200
