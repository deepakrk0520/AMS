from sqlalchemy import select
from sqlalchemy.orm import Session

from ams.services.models import Service


def upstream(session: Session, service: Service) -> set[str]:
    """Everything the service needs, directly or through others. A problem there can be the cause of a problem here."""
    needs = {name: names for name, names in session.execute(select(Service.name, Service.depends_on))}
    found, waiting = set(), list(service.depends_on)
    while waiting:
        name = waiting.pop()
        if name not in found:
            found.add(name)
            waiting += needs.get(name, [])
    return found - {service.name}
