import uuid

from fastapi import APIRouter
from sqlalchemy import select

from ams.audit.models import AuditLog
from ams.audit.schemas import AuditLogOut
from ams.database import SessionDep
from ams.pagination import Page, Paging, paginate
from ams.security import Admin

router = APIRouter(prefix="/audit-logs", tags=["Audit"])


@router.get("", response_model=Page[AuditLogOut])
def list_audit_logs(
    session: SessionDep,
    admin: Admin,
    paging: Paging,
    actor: str | None = None,
    entity_id: uuid.UUID | None = None,
):
    query = select(AuditLog).order_by(AuditLog.id.desc())
    if actor:
        query = query.where(AuditLog.actor == actor)
    if entity_id:
        query = query.where(AuditLog.entity_id == entity_id)
    return paginate(session, query, paging)
