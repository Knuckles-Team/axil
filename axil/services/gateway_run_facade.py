"""CONCEPT:MERISTEM-GBOT.cockpit.through-gbot
Reads of one run (``runs.get``) and of the run metrics (``runs.metrics``)."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from axil.services.operations import ArboraError, failure, value_of

if TYPE_CHECKING:
    from axil.services.gateway_client import GatewayClient


class RunFacade:
    """Facade methods over the served run read operations."""

    def __init__(self, client: GatewayClient) -> None:
        self._client = client

    async def fetch_run_summary(self, run_id: str) -> dict[str, Any]:
        """One run's state, budget, usage and current plan."""
        return await self._read("runs.get", {"run_id": run_id})

    async def fetch_run_metrics(self) -> dict[str, Any]:
        """The engine's cost per solved run, by agent, over all runs."""
        return await self._read("runs.metrics", {"query": "cost", "group_by": "agent"})

    async def _read(self, operation: str, params: dict[str, Any]) -> dict[str, Any]:
        try:
            result = await self._client.operations.invoke(operation, params)
        except ArboraError as error:
            return failure(error)
        return {"result": value_of(result)}
