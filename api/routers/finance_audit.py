"""
NSS ERP — Finance: the Kendra's annual audit (Bye-Law Section G, REF-003-G).

``/api/v1/finance`` (8 endpoints). The rules live in ``api/services/finance_audit.py`` (one place); this router checks permission +
admin scope, calls them and audits every change.

  GET    /audits                            list (filters: financial_year_pk, organization_pk, status)         FINANCE_VIEW + scope
  POST   /audits                            record the Governing Body's appointment of the Auditor (starts it)  FINANCE_MANAGE + scope
  GET    /audits/{pk}                       the audit, its next step and the clause-17 note                    FINANCE_VIEW + scope
  POST   /audits/{pk}/report                record the Audit Report (reference, date, optional https link)     FINANCE_MANAGE + scope
  POST   /audits/{pk}/governing-body        place the report before the Governing Body (files a numbered letter to the Advisory Board)
  POST   /audits/{pk}/approval              record the combined meeting's approval (Governing Body + Advisory Board)
  POST   /audits/{pk}/general-body          record the Secretary placing it before the General Body (final)
  POST   /audits/{pk}/correct               correct recorded text, with a reason                               FINANCE_MANAGE + scope

The Kendra (Section G) and, since owner decision 2026-12-09, the central Mahila Sangha (clause 9: the Governing Body gives its final approval itself, so its
audit skips ``/governing-body``, which answers 422 for it). No rule is invented for other levels (FIN-BR-044). The financial year's status gates nothing (owner 2026-11-26).
Every step the Bye-Law places in a meeting names that HELD meeting and its decision (owner 2026-12-14, SOL-GOV-006 M-17), or records the meeting
in the same save in the Bye-Law order when the caller is the convening body's seated Secretary (M-18). Who can reach a step is the Sangha's
finance roles, the same as the annual budget. Everything written is audited.
"""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status

from api.database import get_connection
from api.dependencies.auth import get_write_connection
from api.routers import correspondence as C
from api.routers import finance as F
from api.routers.finance_budget import _LETTER_MEDIUM
from api.schemas import finance as S
from api.schemas.correspondence import CorrespondenceCreate
from api.services import finance_audit as A
from api.services import finance_budget as B
from api.services import meeting_service as MS
from api.services.rbac_service import UserContext

router = APIRouter(prefix="/api/v1/finance", tags=["finance"])

_VIEW, _MANAGE = F._VIEW, F._MANAGE


def _locked(cur, user: UserContext, audit_pk, action: str) -> dict:
    """The audit row (locked), after the caller's admin scope on the Kendra is checked."""
    audit = A.load(cur, audit_pk, lock=True)
    F._require_org_access(cur, user, audit["organization_pk"], action)
    return audit


@router.get("/audits", response_model=S.AuditListResponse)
def list_audits(
    financial_year_pk: UUID | None = Query(None),
    organization_pk: UUID | None = Query(None),
    status_code: str | None = Query(None, alias="status"),
    user: UserContext = Depends(_VIEW),
    conn=Depends(get_connection),
):
    if status_code is not None and status_code not in S.AUDIT_STATUSES:
        raise F._invalid(f"status must be one of {', '.join(S.AUDIT_STATUSES)}.")
    with conn.cursor() as cur:
        visible, params = F._visible(cur, user, "a.organization_pk")
        where = ["a.is_active = TRUE", visible]
        for column, value in (("a.financial_year_pk", financial_year_pk), ("a.organization_pk", organization_pk), ("a.status", status_code)):
            if value is not None:
                where.append(f"{column} = %s")
                params.append(str(value))
        items = A.list_rows(cur, " AND ".join(where), params)
    return {"items": items, "total": len(items)}


@router.post("/audits", response_model=S.AuditDetailResponse, status_code=status.HTTP_201_CREATED)
def create_audit(body: S.AuditCreate, user: UserContext = Depends(_MANAGE), conn=Depends(get_write_connection)):
    """Start the audit: the Governing Body meeting (and its decision) that appointed the Auditor - named, or recorded now by that body's
    seated Secretary in the same save (SOL-GOV-006 M-17 / M-18). The appointment date is the meeting's."""
    with conn.cursor() as cur:
        org_pk = body.organization_pk or B.kendra_organization_pk(cur)
        if org_pk is None:
            raise F._invalid("There is no active Kendra organization to hold an audit.")
        basis = A.require_audit_holder(cur, org_pk)                       # the Kendra, or the central Mahila Sangha
        F._require_org_access(cur, user, org_pk, "start the audit of the accounts")
        A.check_can_start(cur, year_pk=body.financial_year_pk, organization_pk=org_pk, auditor_name=body.auditor_name)   # refuse BEFORE a meeting is recorded
        link = _resolve(cur, user, A.step_purpose(A.APPOINTED, basis), body.meeting, not_before=None)
        pk = A.create(cur, user.actor_pk, year_pk=body.financial_year_pk, organization_pk=org_pk, auditor_name=body.auditor_name,
                      auditor_firm=body.auditor_firm, link=link, notes=F._clean(body.notes), basis=basis)
        F._audit(cur, user, "CREATE", "finance_year_audit", pk, "The Governing Body appointed the Auditor",
                 {"financial_year_pk": str(body.financial_year_pk), "organization_pk": str(org_pk), "audit_basis": basis,
                  "auditor_name": body.auditor_name.strip(), "auditor_firm": F._clean(body.auditor_firm),
                  "appointed_on": str(link["meeting_date"]), "meeting": link["meeting_id"], "decision": link["decision_id"]})
        return A.detail(cur, pk)


def _resolve(cur, user: UserContext, purpose: str, meeting, *, not_before) -> dict:
    return MS.resolve_step(cur, user, purpose=purpose, meeting_pk=meeting.governance_meeting_pk,
                           decision_pk=meeting.governance_meeting_decision_pk, record=meeting.record_meeting, not_before=not_before)


@router.get("/audits/{audit_pk}", response_model=S.AuditDetailResponse)
def get_audit(audit_pk: UUID, user: UserContext = Depends(_VIEW), conn=Depends(get_connection)):
    with conn.cursor() as cur:
        audit = A.load(cur, audit_pk)
        F._require_org_access(cur, user, audit["organization_pk"], "see this audit")
        return A.detail(cur, audit_pk)


@router.post("/audits/{audit_pk}/report", response_model=S.AuditDetailResponse)
def record_report(audit_pk: UUID, body: S.AuditReportWrite, user: UserContext = Depends(_MANAGE), conn=Depends(get_write_connection)):
    with conn.cursor() as cur:
        audit = _locked(cur, user, audit_pk, "record the Audit Report")
        A.record_report(cur, user.actor_pk, audit, reference=body.report_reference, report_date=body.report_date, link=body.report_link)
        F._audit(cur, user, "UPDATE", "finance_year_audit", audit_pk, "Recorded the Audit Report",
                 {"report_reference": body.report_reference.strip(), "report_date": str(body.report_date), "from": audit["status"], "to": A.REPORT_RECEIVED})
        return A.detail(cur, audit_pk)


@router.post("/audits/{audit_pk}/governing-body", response_model=S.AuditDetailResponse)
def place_before_governing_body(audit_pk: UUID, body: S.AuditGoverningBodyWrite, user: UserContext = Depends(_MANAGE),
                                conn=Depends(get_write_connection)):
    """Place the report before the Governing Body (its HELD meeting + decision): a numbered letter Kendra -> Advisory Board is filed in
    Correspondence automatically, so the Board has the report for the combined meeting."""
    with conn.cursor() as cur:
        apply_step(cur, user, audit_pk, A.PLACED_BEFORE_GB, meeting=body.meeting)
        return A.detail(cur, audit_pk)


@router.post("/audits/{audit_pk}/approval", response_model=S.AuditDetailResponse)
def record_approval(audit_pk: UUID, body: S.AuditApprovalWrite, user: UserContext = Depends(_MANAGE), conn=Depends(get_write_connection)):
    with conn.cursor() as cur:
        apply_step(cur, user, audit_pk, A.APPROVED, meeting=body.meeting)
        return A.detail(cur, audit_pk)


@router.post("/audits/{audit_pk}/general-body", response_model=S.AuditDetailResponse)
def place_before_general_body(audit_pk: UUID, body: S.AuditGeneralBodyWrite, user: UserContext = Depends(_MANAGE), conn=Depends(get_write_connection)):
    with conn.cursor() as cur:
        apply_step(cur, user, audit_pk, A.PLACED_BEFORE_GENERAL_BODY, meeting=body.meeting)
        return A.detail(cur, audit_pk)


_STEP_SUMMARY = {
    A.PLACED_BEFORE_GB: "Placed the Audit Report before the Governing Body",
    A.PLACED_BEFORE_GENERAL_BODY: "The Secretary placed the Audit Report before the General Body",
}


def apply_step(cur, user: UserContext, audit_pk, step: str, *, meeting) -> None:
    """Record one meeting step of the audit (*meeting*: a MeetingLink). One implementation for the three endpoints above and for the
    meetings router, which records the decision first and names it here (SOL-GOV-006 M-18). The audit's own rules are checked BEFORE a
    meeting is recorded or a letter is filed, so a refused step leaves nothing behind."""
    if not user.has_permission("FINANCE_MANAGE"):
        raise HTTPException(status_code=403, detail="Recording an audit step needs the Finance manage permission.")
    audit = _locked(cur, user, audit_pk, "record this step of the audit")
    {A.PLACED_BEFORE_GB: A.validate_gb, A.APPROVED: A.validate_approve, A.PLACED_BEFORE_GENERAL_BODY: A.validate_general_body}[step](audit)
    link = _resolve(cur, user, A.step_purpose(step, audit["audit_basis"]), meeting, not_before=A.earliest_date(audit, step))
    detail = {"meeting": link["meeting_id"], "decision": link["decision_id"], "on": str(link["meeting_date"]), "from": audit["status"], "to": step}
    if step == A.PLACED_BEFORE_GB:
        letter = C.register_correspondence(
            cur, user,
            CorrespondenceCreate(
                register_organization_pk=audit["organization_pk"], direction="OUTWARD", correspondence_date=link["meeting_date"],
                received_or_sent_date=link["meeting_date"], subject=A.advisory_letter_subject(audit["year_code"]),
                remarks=A.advisory_letter_remarks(audit, audit["report_reference"], link["meeting_id"]),
                sender_type="ORGANIZATION", sender_organization_pk=audit["organization_pk"],
                recipient_type="ORGANIZATION", recipient_organization_pk=B.advisory_board_organization_pk(cur), medium=_LETTER_MEDIUM,
            ),
            check_scope=False,
        )
        A.place_before_gb(cur, user.actor_pk, audit, link=link, letter_pk=letter["correspondence_pk"])
        detail.update(letter=letter["reference_number"], advisory_board_copy=letter["inward_reference_number"])
        F._audit(cur, user, "UPDATE", "finance_year_audit", audit_pk, _STEP_SUMMARY[step], detail)
    elif step == A.APPROVED:
        A.approve(cur, user.actor_pk, audit, link=link)
        mahila = audit.get("audit_basis") == "MAHILA"
        F._audit(cur, user, "APPROVE", "finance_year_audit", audit_pk,
                 "The Governing Body approved the Audit Report" if mahila else "The combined meeting of the Governing Body and the Advisory Board approved the Audit Report",
                 detail)
    else:
        A.place_before_general_body(cur, user.actor_pk, audit, link=link)
        F._audit(cur, user, "UPDATE", "finance_year_audit", audit_pk, _STEP_SUMMARY[step], detail)


@router.post("/audits/{audit_pk}/correct", response_model=S.AuditDetailResponse)
def correct_audit(audit_pk: UUID, body: S.AuditCorrectWrite, user: UserContext = Depends(_MANAGE), conn=Depends(get_write_connection)):
    """Correct recorded text with a reason. The status does not move; the audit event keeps the old and new text and the reason."""
    with conn.cursor() as cur:
        audit = _locked(cur, user, audit_pk, "correct this audit")
        changes = {col: getattr(body, col) for col in A.CORRECTABLE}
        done = A.correct(cur, user.actor_pk, audit, changes, body.reason)
        F._audit(cur, user, "UPDATE", "finance_year_audit", audit_pk, "Corrected what was recorded on the Kendra audit",
                 {"reason": done["reason"], "status": audit["status"], "changed": {col: {"from": old, "to": new} for col, (old, new) in done["changed"].items()}})
        return A.detail(cur, audit_pk)
