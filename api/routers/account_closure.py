"""
NSS ERP - a member's request to close their own login (owner decision 2026-12-29, point 1: A).

  GET  /api/v1/account-closure/mine            login: my latest request (or null)
  POST /api/v1/account-closure                 login: ask for my login to be closed (optional reason)
  POST /api/v1/account-closure/mine/withdraw   login: take my waiting request back
  GET  /api/v1/account-closure                 ADMIN_USER_MANAGE | PERSON_MANAGE: waiting requests in my admin scope
  POST /api/v1/account-closure/{pk}/approve    the same + scope: close the login (nothing is erased)
  POST /api/v1/account-closure/{pk}/refuse     the same + scope: refuse, with a reason

The rules live in api/services/account_closure_service.py (close_account is shared with "Delete account").
"""
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from api.database import get_connection
from api.dependencies.auth import get_current_user, get_write_connection
from api.dependencies.rbac import require_any_permission
from api.helpers import log_audit
from api.services import account_closure_service as AC
from api.services.rbac_service import UserContext, actor_scope_org_pks

router = APIRouter(prefix="/api/v1/account-closure", tags=["account-closure"])

_DECIDE = require_any_permission(*AC.DECIDE_PERMISSIONS)


class ClosureAsk(BaseModel):
    reason: str | None = Field(None, max_length=1000)


class ClosureDecision(BaseModel):
    remarks: str | None = Field(None, max_length=500)


@router.get("/mine")
def my_request(user: UserContext = Depends(get_current_user), conn=Depends(get_connection)) -> dict:
    with conn.cursor() as cur:
        blocked = AC.is_system_account(cur, user.person_pk) if user.person_pk else False
        return {"request": AC.latest_for(cur, user.user_account_pk),
                "can_ask": not blocked, "cannot_ask_reason": AC.SYSTEM_ACCOUNT_MESSAGE if blocked else None}


@router.post("", status_code=201)
def ask_to_close(body: ClosureAsk, user: UserContext = Depends(get_current_user),
                 conn=Depends(get_write_connection)) -> dict:
    with conn.cursor() as cur:
        req = AC.ask(cur, user.user_account_pk, user.person_pk, body.reason, actor_sangha_sevi_pk=user.actor_pk)
        log_audit(cur, action="CREATE", table_name="account_closure_request", record_pk=req["account_closure_request_pk"],
                  actor_pk=user.actor_pk, actor_user_account_pk=str(user.user_account_pk), module="auth",
                  summary="Asked for my login to be closed")
    return {"request": req}


@router.post("/mine/withdraw")
def withdraw_my_request(user: UserContext = Depends(get_current_user), conn=Depends(get_write_connection)) -> dict:
    with conn.cursor() as cur:
        req = AC.withdraw(cur, user.user_account_pk, actor_sangha_sevi_pk=user.actor_pk)
        log_audit(cur, action="WITHDRAW", table_name="account_closure_request", record_pk=req["account_closure_request_pk"],
                  actor_pk=user.actor_pk, actor_user_account_pk=str(user.user_account_pk), module="auth",
                  summary="Took back my request to close my login")
    return {"request": req}


@router.get("")
def waiting_requests(user: UserContext = Depends(_DECIDE), conn=Depends(get_connection)) -> dict:
    with conn.cursor() as cur:
        items = AC.pending_in_scope(cur, actor_scope_org_pks(cur, user))
    return {"items": items, "total": len(items)}


def _decide(conn, user: UserContext, request_pk: UUID, approve: bool, remarks: str | None) -> dict:
    with conn.cursor() as cur:
        req = AC.decide(cur, request_pk, approve, remarks, user=user)
        log_audit(cur, action="APPROVE" if approve else "REJECT", table_name="account_closure_request",
                  record_pk=str(request_pk), actor_pk=user.actor_pk, actor_user_account_pk=str(user.user_account_pk),
                  module="admin",
                  summary=("Approved" if approve else "Refused") + f" the request to close the login of {req['person_name']}")
    return {"request": req}


@router.post("/{request_pk}/approve")
def approve_request(request_pk: UUID, body: ClosureDecision | None = None, user: UserContext = Depends(_DECIDE),
                    conn=Depends(get_write_connection)) -> dict:
    return _decide(conn, user, request_pk, True, body.remarks if body else None)


@router.post("/{request_pk}/refuse")
def refuse_request(request_pk: UUID, body: ClosureDecision, user: UserContext = Depends(_DECIDE),
                   conn=Depends(get_write_connection)) -> dict:
    return _decide(conn, user, request_pk, False, body.remarks)
