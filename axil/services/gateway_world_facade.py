"""CONCEPT:ARBORA-WORLD.cockpit.planet-door
World query facade for the desktop gateway client.

Wraps the six served ``world.*`` operations (ARBORA-WORLD-R001..R007) with
the desktop's graceful-offline contract: every method swallows transport
errors and returns a typed safe default so the Qt event loop never sees an
exception from a missing gateway. A served refusal arrives as
``{"refused": true, "code": ..., "reason": ...}`` — the served reason, never
a rewritten one.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from axil.services.gateway_client import GatewayClient

from axil.services.gateway_routes import WorldQueryRefused

logger = logging.getLogger("axil.gateway")


class WorldFacade:
    """Facade methods over the served world-query family."""

    def __init__(self, client: GatewayClient) -> None:
        self._client = client

    async def _query(self, operation: str, params: dict[str, Any]) -> dict[str, Any]:
        try:
            # The client carries the SDK routes in its private _sdk slot; every
            # facade reaches it the same way until a public accessor lands.
            return await self._client._sdk.world_query(operation, params)
        except WorldQueryRefused as e:
            return {"refused": True, "code": e.code, "reason": e.reason}
        except Exception as e:
            logger.warning(
                "World query failed: operation=%s error_type=%s",
                operation,
                type(e).__name__,
            )
            return {"offline": True, "error_type": type(e).__name__}

    async def fetch_bbox(
        self, west: float, south: float, east: float, north: float, limit: int = 32
    ) -> dict[str, Any]:
        """Facts inside a closed WGS84 box (ARBORA-WORLD-R002)."""
        return await self._query(
            "world.bbox",
            {
                "west": west,
                "south": south,
                "east": east,
                "north": north,
                "limit": limit,
            },
        )

    async def fetch_nearby(
        self, latitude: float, longitude: float, radius_km: float, limit: int = 32
    ) -> dict[str, Any]:
        """The great-circle radius read (ARBORA-WORLD-R003)."""
        return await self._query(
            "world.nearby",
            {
                "latitude": latitude,
                "longitude": longitude,
                "radius_km": radius_km,
                "limit": limit,
            },
        )

    async def fetch_track(self, asset: str) -> dict[str, Any]:
        """One asset's fix record (ARBORA-WORLD-R004)."""
        return await self._query("world.track", {"asset": asset})

    async def fetch_timeline(
        self, start: str, end: str, limit: int = 32
    ) -> dict[str, Any]:
        """Timed facts in a closed window (ARBORA-WORLD-R005)."""
        return await self._query(
            "world.timeline", {"start": start, "end": end, "limit": limit}
        )

    async def fetch_rollup(self) -> dict[str, Any]:
        """The census of the geospatial-v1 classes (ARBORA-WORLD-R006)."""
        return await self._query("world.layers.rollup", {})

    async def resolve_entity(self, entity: str) -> dict[str, Any]:
        """One entity by node id, then by mark (ARBORA-WORLD-R007)."""
        return await self._query("world.entity.resolve", {"entity": entity})
