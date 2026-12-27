"""
NSS ERP — Register with Google: turn Google's address and phone into the register
form's fields (feature/sso-signin, owner 2026-12-27).

Google gives plain text (street, city, PIN, region, country code) and an E.164 phone
number. The form needs the app's OWN country / state / district picks, so each part is
matched against the Foundation lists and only a match is filled in; anything that does
not match is left for the member (the address is optional when registering with Google).
Nothing is created here: a new city / PIN is created by POST /register as for any
registrant (PENDING, for the Sakha's Location Approvals).
"""

from __future__ import annotations

from fastapi import HTTPException

from api.helpers import COUNTRY_PHONE_RULES, validate_mobile


def split_phone(e164: str | None) -> tuple[str | None, str | None]:
    """'+919876543210' -> ('+91', '9876543210') using the app's own dial-code list.

    Returns (None, None) unless the dial code is one the app knows AND the number passes
    the same country rule POST /register applies (a landline or a foreign number Google
    holds is simply not filled in).
    """
    if not e164 or not e164.startswith("+"):
        return None, None
    for code in sorted(COUNTRY_PHONE_RULES, key=len, reverse=True):     # longest first: +1 vs +12..
        if e164.startswith(code):
            number = e164[len(code):]
            try:
                validate_mobile(code, number)
            except HTTPException:
                return None, None
            return code, number
    return None, None


def match_address(cur, parts: dict | None) -> dict:
    """Google's address parts -> register form fields that match the app's lists.

    Country by ISO code; state by name (or code) within that country; PIN as typed (the
    form takes the PIN as text); district from an APPROVED city / village on record for
    that PIN (only when it is one district), else a district whose name is the city's
    within the state. Street lines and the city name are copied as text.
    """
    out = {
        "country_pk": None, "state_pk": None, "district_pk": None,
        "city_village_name": None, "postal_code_value": None,
        "address_line_1": None, "address_line_2": None,
    }
    if not parts:
        return out

    out["address_line_1"] = parts.get("line_1")
    out["address_line_2"] = parts.get("line_2")
    out["city_village_name"] = parts.get("city")
    pin = (parts.get("postal_code") or "").replace(" ", "")
    out["postal_code_value"] = pin or None

    if parts.get("country_code"):
        cur.execute(
            "SELECT country_pk FROM nss.country WHERE UPPER(country_code) = %s AND is_active = TRUE",
            (parts["country_code"].upper(),),
        )
        row = cur.fetchone()
        out["country_pk"] = str(row[0]) if row else None

    if out["country_pk"] and parts.get("region"):
        cur.execute(
            """
            SELECT state_pk FROM nss.state
            WHERE country_pk = %s AND is_active = TRUE
              AND (LOWER(state_name) = LOWER(%s) OR UPPER(state_code) = UPPER(%s))
            """,
            (out["country_pk"], parts["region"], parts["region"]),
        )
        rows = cur.fetchall()
        out["state_pk"] = str(rows[0][0]) if len(rows) == 1 else None

    if out["state_pk"]:
        district_pk = None
        if pin:
            cur.execute(
                """
                SELECT DISTINCT cv.district_pk
                FROM nss.city_village cv
                JOIN nss.postal_code pc ON pc.postal_code_pk = cv.postal_code_pk
                JOIN nss.district d ON d.district_pk = cv.district_pk
                WHERE pc.postal_code = %s AND pc.state_pk = %s
                  AND pc.is_active = TRUE AND pc.entry_status = 'APPROVED'
                  AND cv.is_active = TRUE AND cv.entry_status = 'APPROVED'
                  AND d.is_active = TRUE AND d.entry_status = 'APPROVED'
                """,
                (pin, out["state_pk"]),
            )
            rows = cur.fetchall()
            if len(rows) == 1:
                district_pk = rows[0][0]
        if district_pk is None and parts.get("city"):
            cur.execute(
                """
                SELECT district_pk FROM nss.district
                WHERE state_pk = %s AND LOWER(district_name) = LOWER(%s)
                  AND is_active = TRUE AND entry_status = 'APPROVED'
                """,
                (out["state_pk"], parts["city"]),
            )
            rows = cur.fetchall()
            if len(rows) == 1:
                district_pk = rows[0][0]
        out["district_pk"] = str(district_pk) if district_pk else None

    return out
