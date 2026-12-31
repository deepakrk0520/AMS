from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import func, select

from ams.actions.models import ActionKind, ProposedAction
from ams.actions.schemas import ActionOut
from ams.config import settings
from ams.database import SessionDep
from ams.incidents import rca
from ams.pagination import Page, Paging, paginate
from ams.remediation.models import UNFINISHED, Remediation, RemediationStatus
from ams.security import get_current_user

router = APIRouter(prefix="/remediations", tags=["Remediation"], dependencies=[Depends(get_current_user)])


class Result(BaseModel):
    kind: ActionKind
    target: str
    status: RemediationStatus
    count: int
    average_seconds: int


class FrequentPattern(BaseModel):
    service: str
    alert: str
    incidents: int
    last_at: datetime


class Report(BaseModel):
    enabled: bool
    results: list[Result]
    patterns: list[FrequentPattern]


@router.get("", response_model=Page[ActionOut])
def list_remediations(session: SessionDep, paging: Paging):
    """The actions that AMS has carried out, newest first."""
    query = select(ProposedAction).join(ProposedAction.remediation).order_by(Remediation.id.desc())
    return paginate(session, query, paging)


@router.get("/report", response_model=Report)
def get_report(session: SessionDep):
    """The last 30 days: what has AMS done, has it helped, and which problems come back?"""
    seconds = func.avg(func.extract("epoch", Remediation.finished_at - Remediation.created_at))
    query = (
        select(Remediation.kind, Remediation.target, Remediation.status, func.count(), seconds)
        .where(Remediation.status.not_in(UNFINISHED), Remediation.created_at > datetime.now(UTC) - timedelta(days=30))
        .group_by(Remediation.kind, Remediation.target, Remediation.status)
        .order_by(Remediation.kind, Remediation.target, Remediation.status)
    )
    return {
        "enabled": settings.remediation_enabled,
        "results": [
            {"kind": kind, "target": target, "status": status, "count": count, "average_seconds": round(average)}
            for kind, target, status, count, average in session.execute(query)
        ],
        "patterns": rca.frequent_patterns(session),
    }
