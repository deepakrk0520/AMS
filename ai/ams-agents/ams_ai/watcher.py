import asyncio
import logging
from collections import Counter
from datetime import UTC, datetime, timedelta
from typing import Any

from ams_ai.analyzer import IncidentAnalyzer
from ams_ai.domain import Incidents, ModelUnavailable

log = logging.getLogger(__name__)

MAX_ATTEMPTS = 3


class Watcher:
    """Looks for new incidents all the time and analyses them, one after the other (Polling Consumer)."""

    def __init__(
        self, incidents: Incidents, analyzer: IncidentAnalyzer, wait_seconds: int, pause_seconds: float = 15
    ) -> None:
        self.incidents = incidents
        self.analyzer = analyzer
        self.wait = timedelta(seconds=wait_seconds)
        self.pause_seconds = pause_seconds
        # An unusable answer costs money, so attempts are limited. A restart forgets them.
        self.failed_attempts: Counter[str] = Counter()

    async def run(self) -> None:
        while True:
            try:
                await self.check()
            except ModelUnavailable as error:
                log.warning("The language model is not available: %s", error)
            except Exception:
                # This loop must survive everything, or no incident would ever be analysed again.
                log.exception("Checking for incidents failed")
            await asyncio.sleep(self.pause_seconds)

    async def check(self) -> None:
        for incident in await self.incidents.waiting():
            if self.is_due(incident):
                await self.analyse(incident["id"])

    def is_due(self, incident: dict[str, Any]) -> bool:
        age = datetime.now(UTC) - datetime.fromisoformat(incident["created_at"])
        return age >= self.wait and self.failed_attempts[incident["id"]] < MAX_ATTEMPTS

    async def analyse(self, id: str) -> None:
        try:
            await self.analyzer.analyse(id)
            log.info("Incident analysed", extra={"incident_id": id})
        except ModelUnavailable:
            # Not the fault of this incident, and the others would fail as well: end this round.
            raise
        except Exception:
            self.failed_attempts[id] += 1
            log.exception(
                "Analysis failed", extra={"incident_id": id, "attempt": self.failed_attempts[id], "of": MAX_ATTEMPTS}
            )
