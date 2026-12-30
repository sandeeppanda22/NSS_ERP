"""
NSS ERP - a parent's / guardian's consent for a minor's registration (owner decision 2026-12-29).

  GET  /api/v1/guardian-consents/mine            login: the consent requests waiting for me
  POST /api/v1/guardian-consents/{pk}/give       login: I give consent (only the named guardian)
  POST /api/v1/guardian-consents/{pk}/refuse     login: I refuse, with a reason

Login only: the guardian is whoever the registrant named (a member who can sign in), never a permission. Someone
else's request, a decided one or an unknown id is the same 404. The rules live in api/services/guardian_consent_service.py.
"""
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from api.database import get_connection
from api.dependencies.auth import get_current_user, get_write_connection
from api.helpers import log_audit
from api.services import guardian_consent_service as GC
from api.services.rbac_service import UserContext

router = APIRouter(prefix="/api/v1/guardian-consents", tags=["guardian-consent"])


class ConsentRefusal(BaseModel):
    remarks: str = Field(..., min_length=1, max_length=500)


@router.get("/mine")
def my_consent_requests(user: UserContext = Depends(get_current_user), conn=Depends(get_connection)) -> dict:
    with conn.cursor() as cur:
        return {"items": GC.waiting_for(cur, user.person_pk)}


def _decide(conn, user: UserContext, consent_pk: UUID, give: bool, remarks: str | None) -> dict:
    with conn.cursor() as cur:
        status_ = GC.decide(cur, consent_pk, user.person_pk, give, remarks, actor_sangha_sevi_pk=user.actor_pk)
        log_audit(cur, action="GUARDIAN_CONSENT_" + status_, table_name="registration_guardian_consent",
                  record_pk=str(consent_pk), actor_pk=user.actor_pk, actor_user_account_pk=str(user.user_account_pk),
                  module="registration", summary=f"Guardian consent {status_.lower()}")
    return {"consent_status": status_}


@router.post("/{consent_pk}/give")
def give_consent(consent_pk: UUID, user: UserContext = Depends(get_current_user),
                 conn=Depends(get_write_connection)) -> dict:
    return _decide(conn, user, consent_pk, True, None)


@router.post("/{consent_pk}/refuse")
def refuse_consent(consent_pk: UUID, body: ConsentRefusal, user: UserContext = Depends(get_current_user),
                   conn=Depends(get_write_connection)) -> dict:
    return _decide(conn, user, consent_pk, False, body.remarks)
