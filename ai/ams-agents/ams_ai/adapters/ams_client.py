from typing import Any

import httpx2

from ams_ai.domain import Action, AmsUnavailable, IncidentNotFound


class AmsClient:
    """Adapter for the port Incidents: the AMS API (P5-T07)."""

    def __init__(self, http: httpx2.AsyncClient) -> None:
        self.http = http

    async def waiting(self) -> list[dict[str, Any]]:
        """Active incidents without an analysis, oldest first."""
        return await self.request("GET", "/ai/incidents")

    async def context(self, incident_id: str) -> dict[str, Any]:
        return await self.request("GET", f"/ai/incidents/{incident_id}/context")

    async def finished(self) -> list[dict[str, Any]]:
        """The latest finished incidents, with what people did and wrote."""
        return await self.request("GET", "/ai/incidents/finished")

    async def add_result(self, incident_id: str, analysis: dict[str, Any], actions: list[Action]) -> dict[str, Any]:
        body = {"analysis": analysis, "actions": [action.model_dump() for action in actions]}
        return await self.request("POST", f"/ai/incidents/{incident_id}/investigation", json=body)

    async def request(self, method: str, path: str, **options: Any) -> Any:
        try:
            response = await self.http.request(method, f"/api/v1{path}", **options)
            if response.status_code == httpx2.codes.NOT_FOUND:
                raise IncidentNotFound
            return response.raise_for_status().json()
        except httpx2.HTTPError as error:
            raise AmsUnavailable(repr(error)) from error
