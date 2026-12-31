import uuid

from fastapi import APIRouter, Depends
from sqlalchemy import select

from ams.database import SessionDep
from ams.errors import Conflict, get_or_fail
from ams.pagination import Page, Paging, paginate
from ams.security import Admin, Operator, get_current_user
from ams.services import service
from ams.services.models import HealthCheck, Service, ServiceStatus
from ams.services.schemas import HealthCheckOut, ServiceIn, ServiceOut

router = APIRouter(prefix="/services", tags=["Services"], dependencies=[Depends(get_current_user)])


@router.get("", response_model=Page[ServiceOut])
def list_services(session: SessionDep, paging: Paging, status: ServiceStatus | None = None):
    query = select(Service).order_by(Service.name)
    if status:
        query = query.where(Service.status == status)
    return paginate(session, query, paging)


@router.post("", response_model=ServiceOut, status_code=201)
def create_service(session: SessionDep, admin: Admin, data: ServiceIn):
    return service.save_service(session, admin.email, data)


@router.get("/{id}", response_model=ServiceOut)
def get_service(session: SessionDep, id: uuid.UUID):
    return get_or_fail(session, Service, id)


@router.put("/{id}", response_model=ServiceOut)
def update_service(session: SessionDep, admin: Admin, id: uuid.UUID, data: ServiceIn):
    return service.save_service(session, admin.email, data, id)


@router.delete("/{id}", status_code=204)
def delete_service(session: SessionDep, admin: Admin, id: uuid.UUID) -> None:
    service.delete_service(session, admin.email, id)


@router.get("/{id}/health-checks", response_model=Page[HealthCheckOut])
def list_health_checks(session: SessionDep, id: uuid.UUID, paging: Paging):
    query = select(HealthCheck).where(HealthCheck.service_id == id).order_by(HealthCheck.id.desc())
    return paginate(session, query, paging)


@router.post("/{id}/health-checks", response_model=HealthCheckOut, status_code=201)
def check_now(session: SessionDep, operator: Operator, id: uuid.UUID):
    """Checks at once instead of waiting for the next minute."""
    target = get_or_fail(session, Service, id)
    if target.health_url is None:
        raise Conflict("The service has no health URL")
    return service.check_health(session, target)
