from typing import Any

import psycopg
from langgraph.checkpoint.base import BaseCheckpointSaver

from ams_ai.domain import AlreadyRunning, MemoryUnavailable
from ams_ai.ledger import INCIDENT
from ams_ai.tracing import start_span
from ams_ai.workflow import Workflow


class Investigator:
    """The use case of this service: investigate an incident, or go on where an earlier attempt stopped."""

    def __init__(self, workflow: Workflow, memory: BaseCheckpointSaver) -> None:
        self.graph = workflow.compile(memory)
        self.memory = memory
        self.running: set[str] = set()

    async def investigate(self, incident_id: str) -> dict[str, Any]:
        """Returns the analysis that AMS has stored."""
        if incident_id in self.running:
            raise AlreadyRunning
        self.running.add(incident_id)
        INCIDENT.set(incident_id)
        try:
            # After each step the state is saved under this name.
            config = {"configurable": {"thread_id": incident_id}}
            unfinished = (await self.graph.aget_state(config)).next
            start = None if unfinished else {"incident_id": incident_id}
            with start_span("invoke_workflow", "investigation", {"gen_ai.workflow.name": "investigation"}):
                state = await self.graph.ainvoke(start, config)
            await self.forget(incident_id)
            return state["result"]
        except psycopg.OperationalError as error:
            raise MemoryUnavailable(type(error).__name__) from error
        finally:
            self.running.discard(incident_id)

    async def forget(self, incident_id: str) -> None:
        """AMS has the result. What the agents have read is no longer needed."""
        await self.memory.adelete_thread(incident_id)
