"""
Shared test support: a HELD governance meeting with one decision, for the Finance steps that must name the meeting they
happened in (SOL-GOV-006 M-17). Rows are written straight into the test connection (the same one the API uses in tests,
inside the module SAVEPOINT that conftest rolls back), so no Secretary seat is needed to set them up - the seat rules
themselves are tested in tests/api/test_governance_meetings.py.

Use: add the ``meetings`` fixture to a module (``pytestmark = pytest.mark.usefixtures("meetings")``) and call
``meeting_link("KENDRA_GOVERNING_BODY", days_ago=2)`` to get the JSON body part ``{"governance_meeting_pk", ...}``.
"""

from __future__ import annotations

import uuid
from datetime import date, timedelta

import pytest

from api.helpers import get_kendra_organization_pk
from api.services import meeting_service as MS
from api.services.finance_authority import central_mahila_organization

_CONN = None


@pytest.fixture
def meetings(write_conn):
    global _CONN
    _CONN = write_conn
    yield
    _CONN = None


def held_meeting(purpose: str, *, days_ago: int = 0, conn=None, decision_text: str = "Resolved.") -> dict:
    """A HELD meeting of the kind *purpose* needs (meeting_service.STEP_MEETINGS), dated *days_ago*, with one decision.
    Returns {meeting_pk, decision_pk, meeting_id, decision_id, meeting_date}. Skips the test when the body or organization the
    meeting needs is not in the database."""
    conn = conn or _CONN
    assert conn is not None, "add the `meetings` fixture to the test module"
    kind, body_type = MS.STEP_MEETINGS[purpose]
    on = date.today() - timedelta(days=days_ago)
    tag = uuid.uuid4().hex[:10].upper()
    with conn.cursor() as cur:
        org = None
        if kind == "GENERAL_BODY":
            org = get_kendra_organization_pk(cur)
        elif kind == "MAHILA_GENERAL_BODY":
            mahila = central_mahila_organization(cur)
            org = mahila["organization_pk"] if mahila else None
        if kind in MS.GENERAL_KINDS and org is None:
            pytest.skip(f"no organization for a {kind} meeting in this database")
        bodies = []
        if kind == "BODY":
            body = MS.nss_wide_body(cur, body_type)
            if body is None:
                pytest.skip(f"no {body_type} body in this database")
            bodies = [(body["body_master_pk"], True)]
        elif kind == "COMBINED":
            kendra, board = MS.nss_wide_body(cur, MS.KENDRA_GB), MS.nss_wide_body(cur, MS.ADVISORY_BOARD)
            if kendra is None or board is None:
                pytest.skip("no Kendra Governing Body / Advisory Board in this database")
            bodies = [(kendra["body_master_pk"], True), (board["body_master_pk"], False)]
        cur.execute("INSERT INTO nss.governance_meeting (meeting_id, meeting_kind, organization_pk, meeting_date) VALUES (%s, %s, %s, %s) "
                    "RETURNING governance_meeting_pk", (f"GMT{tag}", kind, str(org) if org else None, on))
        meeting_pk = cur.fetchone()[0]
        for body_pk, convening in bodies:
            cur.execute("INSERT INTO nss.governance_meeting_body (governance_meeting_pk, body_master_pk, is_convening) VALUES (%s, %s, %s)",
                        (str(meeting_pk), str(body_pk), convening))
        cur.execute("UPDATE nss.governance_meeting SET status = 'HELD', held_at = NOW() WHERE governance_meeting_pk = %s", (str(meeting_pk),))
        cur.execute("INSERT INTO nss.governance_meeting_decision (decision_id, governance_meeting_pk, decision_text) VALUES (%s, %s, %s) "
                    "RETURNING governance_meeting_decision_pk", (f"GMDT{tag}", str(meeting_pk), decision_text))
        decision_pk = cur.fetchone()[0]
    return {"meeting_pk": str(meeting_pk), "decision_pk": str(decision_pk), "meeting_id": f"GMT{tag}", "decision_id": f"GMDT{tag}",
            "meeting_date": on}


def meeting_link(purpose: str, *, days_ago: int = 0, conn=None) -> dict:
    """The ``meeting`` part of a Finance step's body: a fresh HELD meeting of the right body and its decision."""
    m = held_meeting(purpose, days_ago=days_ago, conn=conn)
    return {"governance_meeting_pk": m["meeting_pk"], "governance_meeting_decision_pk": m["decision_pk"]}
