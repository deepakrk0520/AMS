import asyncio
import logging
from collections import Counter
from datetime import UTC, datetime, timedelta
from typing import Any

from ams_ai.domain import AlreadyRunning, Incidents, Unavailable
from ams_ai.investigator import Investigator

log = logging.getLogger(__name__)

MAX_ATTEMPTS = 3


class Watcher:
    """Looks for new incidents all the time and has them investigated, one after the other (Polling Consumer)."""

    def __init__(
        self, incidents: Incidents, investigator: Investigator, wait_seconds: int, pause_seconds: float = 15
    ) -> None:
        self.incidents = incidents
        self.investigator = investigator
        self.wait = timedelta(seconds=wait_seconds)
        self.pause_seconds = pause_seconds
        # An unusable answer costs money, so attempts are limited. A restart forgets them.
        self.failed_attempts: Counter[str] = Counter()

    async def run(self) -> None:
        while True:
            try:
                await self.check()
            except Unavailable as error:
                log.warning("%s: %s. The next round goes on from here.", type(error).__name__, error)
            except Exception:
                # This loop must survive everything, or no incident would ever be investigated again.
                log.exception("Checking for incidents failed")
            await asyncio.sleep(self.pause_seconds)

    async def check(self) -> None:
        for incident in await self.incidents.waiting():
            if self.is_due(incident):
                await self.investigate(incident["id"])

    def is_due(self, incident: dict[str, Any]) -> bool:
        age = datetime.now(UTC) - datetime.fromisoformat(incident["created_at"])
        return age >= self.wait and self.failed_attempts[incident["id"]] < MAX_ATTEMPTS

    async def investigate(self, id: str) -> None:
        try:
            await self.investigator.investigate(id)
            log.info("Incident investigated", extra={"incident_id": id})
        except Unavailable:
            # Not the fault of this incident, and the others would fail as well: end this round.
            raise
        except AlreadyRunning:
            log.info("Somebody has just started this investigation", extra={"incident_id": id})
        except Exception:
            self.failed_attempts[id] += 1
            log.exception(
                "Investigation failed",
                extra={"incident_id": id, "attempt": self.failed_attempts[id], "of": MAX_ATTEMPTS},
            )
            if self.failed_attempts[id] == MAX_ATTEMPTS:
                await self.investigator.forget(id)
