"""CONCEPT:MERISTEM-ECO.mcp.usage-cost-observability-surface
Usage, sessions and skill ranking."""

from __future__ import annotations

import time
from typing import TYPE_CHECKING, Any

from axil.services.operations import ArboraError, failure, value_of

if TYPE_CHECKING:
    from axil.services.gateway_client import GatewayClient


_WINDOW_MS = 30 * 24 * 3600 * 1000


class UsageFacade:
    """Facade methods over the usage operations."""

    def __init__(self, client: GatewayClient) -> None:
        self._client = client

    async def fetch_usage_rollup(self) -> dict[str, Any]:
        """The engine's usage rollup, grouped by model."""
        try:
            result = await self._client.operations.invoke(
                "usage.read", {"group_by": "model"}
            )
        except ArboraError as error:
            return failure(error)
        return value_of(result)

    async def fetch_usage_sessions(self) -> dict[str, Any]:
        """The count of the caller's indexed harness sessions."""
        try:
            result = await self._client.operations.invoke(
                "sessions.browse", {"page_size": 1}
            )
        except ArboraError as error:
            return failure(error)
        return dict((result or {}).get("summary") or {})

    async def fetch_skill_ranking(self) -> dict[str, Any]:
        """Skills by the engine's quality score over the last 30 days."""
        end = int(time.time() * 1000)
        try:
            result = await self._client.operations.invoke(
                "skills.rank",
                {"start_ms": end - _WINDOW_MS, "end_ms": end, "limit": 20},
            )
        except ArboraError as error:
            return failure(error)
        return {"skills": (result or {}).get("skills") or []}
