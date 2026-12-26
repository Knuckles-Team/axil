"""CONCEPT:MERISTEM-GBOT.cockpit.through-gbot
Graph queries: ``query.uql`` and ``query.nl``."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from axil.services.operations import ArboraError, failure, value_of

if TYPE_CHECKING:
    from axil.services.gateway_client import GatewayClient


_ROW_KEYS = ("rows", "results", "hits", "items")


def rows_of(result: Any) -> list[Any]:
    """The rows of a query answer, whichever of the served forms it takes."""
    if isinstance(result, list):
        return result
    if isinstance(result, dict):
        for key in _ROW_KEYS:
            if isinstance(result.get(key), list):
                return result[key]
        if isinstance(result.get("value"), (dict, list)):
            return rows_of(result["value"])
    return []


class GraphFacade:
    """Facade methods over the served query operations."""

    def __init__(self, client: GatewayClient) -> None:
        self._client = client

    async def graph_query(self, text: str) -> dict[str, Any]:
        """Run one UQL text."""
        try:
            result = await self._client.operations.invoke("query.uql", {"text": text})
        except ArboraError as error:
            return failure(error)
        return {"rows": rows_of(result)}

    async def nl_query(self, text: str) -> dict[str, Any]:
        """Ask a question in plain words through the engine's planner."""
        try:
            result = await self._client.operations.invoke("query.nl", {"text": text})
        except ArboraError as error:
            return failure(error)
        served = result if isinstance(result, dict) else {}
        return {
            "rows": rows_of(result),
            "sources": served.get("sources") or [],
            "native_count": served.get("native_count"),
            "virtual_count": served.get("virtual_count"),
        }

    async def federated_search(self, text: str, *, top_k: int = 10) -> dict[str, Any]:
        """One question over the graph and every admitted source."""
        answer = await self.nl_query(text)
        if "error" in answer:
            return answer
        answer["rows"] = answer["rows"][:top_k]
        try:
            result = await self._client.operations.invoke("federation.sources.list", {})
        except ArboraError as error:
            answer["registered_error"] = str(error)
        else:
            answer["registered"] = value_of(result).get("sources") or []
        return answer
