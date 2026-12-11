"""The world facade keeps the graceful-offline contract (AXIL-CLIENT-R023.1).

A served refusal arrives with its own code and reason; a broken transport is
a typed offline result; the Qt event loop never sees an exception.
"""

from __future__ import annotations

import json
from typing import cast

import httpx
import pytest

from axil.services.gateway_client import GatewayClient
from axil.services.gateway_routes import GatewayRoutes, WorldQueryRefused


class _RecordingRoutes:
    """Stands in for the SDK routes: records calls, answers with a behavior."""

    def __init__(self, behavior):
        self.behavior = behavior
        self.calls: list[tuple[str, dict]] = []

    async def world_query(self, operation, params):
        self.calls.append((operation, dict(params)))
        if isinstance(self.behavior, BaseException):
            raise self.behavior
        return self.behavior


def _client(behavior) -> GatewayClient:
    client = GatewayClient("http://localhost:8000", allow_insecure_http=True)
    client._sdk = _RecordingRoutes(behavior)  # type: ignore[assignment]
    return client


def _routes(client: GatewayClient) -> _RecordingRoutes:
    """The stand-in behind the client's SDK slot, typed for the assertions."""
    return cast(_RecordingRoutes, client._sdk)


@pytest.mark.asyncio
@pytest.mark.spec("AXIL-CLIENT-R023.1")
async def test_the_facade_swallows_transport_and_passes_refusals_through() -> None:
    envelope = {
        "version": 1,
        "layers": [],
        "classes_total": 20,
        "generated_at": "2026-12-06T00:00:00+00:00",
    }
    client = _client(envelope)
    result = await client.world.fetch_rollup()
    assert result == envelope
    assert _routes(client).calls == [("world.layers.rollup", {})]

    nearby = await client.world.fetch_nearby(52.5, 13.4, 50.0)
    operation, params = _routes(client).calls[-1]
    assert operation == "world.nearby"
    assert params["radius_km"] == 50.0
    assert nearby == envelope

    track = await client.world.fetch_track("D-ABCD")
    assert _routes(client).calls[-1] == ("world.track", {"asset": "D-ABCD"})
    assert track == envelope

    timeline = await client.world.fetch_timeline(
        "2024-12-06T00:00:00Z", "2024-12-07T00:00:00Z"
    )
    assert _routes(client).calls[-1][0] == "world.timeline"
    assert timeline == envelope

    bbox = await client.world.fetch_bbox(13.0, 52.0, 14.0, 53.0)
    assert _routes(client).calls[-1][0] == "world.bbox"
    assert bbox == envelope

    resolve = await client.world.resolve_entity("node-42")
    assert _routes(client).calls[-1] == ("world.entity.resolve", {"entity": "node-42"})
    assert resolve == envelope

    # A served refusal arrives with its own code and reason, unchanged.
    _routes(client).behavior = WorldQueryRefused("NOT_FOUND", "unknown entity")
    refused = await client.world.resolve_entity("ghost")
    assert refused == {"refused": True, "code": "NOT_FOUND", "reason": "unknown entity"}

    # A broken transport is a typed offline result, never an exception.
    _routes(client).behavior = ConnectionError("no route to host")
    offline = await client.world.fetch_bbox(13.0, 52.0, 14.0, 53.0)
    assert offline["offline"] is True
    assert offline["error_type"] == "ConnectionError"


@pytest.mark.asyncio
@pytest.mark.spec("AXIL-CLIENT-R023.1")
async def test_every_facade_method_carries_both_typed_markers() -> None:
    """The outcome holds per method: each of the six resolves a served
    refusal and a transport break as a typed marker, never an exception."""
    calls = {
        "fetch_rollup": (),
        "fetch_nearby": (52.5, 13.4, 50.0),
        "fetch_track": ("D-ABCD",),
        "fetch_timeline": ("2024-12-06T00:00:00Z", "2024-12-07T00:00:00Z"),
        "fetch_bbox": (13.0, 52.0, 14.0, 53.0),
        "resolve_entity": ("node-42",),
    }
    client = _client({"version": 1})
    for name, args in calls.items():
        _routes(client).behavior = WorldQueryRefused("NOT_FOUND", "unknown entity")
        assert await getattr(client.world, name)(*args) == {
            "refused": True,
            "code": "NOT_FOUND",
            "reason": "unknown entity",
        }
        _routes(client).behavior = ConnectionError("no route to host")
        assert await getattr(client.world, name)(*args) == {
            "offline": True,
            "error_type": "ConnectionError",
        }


@pytest.mark.asyncio
@pytest.mark.spec("AXIL-CLIENT-R023.1")
async def test_the_route_unwraps_the_envelope_and_raises_the_served_refusal() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        # The ops endpoint answers the shared envelope; record what arrives.
        assert request.url.path == "/api/v1/ops/world.bbox"
        body = json.loads(request.content)
        assert body == {"west": 13.0, "south": 52.0, "east": 14.0, "north": 53.0}
        return httpx.Response(
            200, json={"ok": True, "result": {"value": {"version": 1, "items": []}}}
        )

    routes = GatewayRoutes(
        "http://localhost:8000", transport=httpx.MockTransport(handler)
    )
    envelope = await routes.world_query(
        "world.bbox", {"west": 13.0, "south": 52.0, "east": 14.0, "north": 53.0}
    )
    assert envelope == {"version": 1, "items": []}

    def refusing(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "ok": False,
                "error": {
                    "code": "INVALID_ARGUMENT",
                    "details": {
                        "reason": "west exceeds east (antimeridian-crossing boxes are not served)"
                    },
                },
            },
        )

    routes = GatewayRoutes(
        "http://localhost:8000", transport=httpx.MockTransport(refusing)
    )
    with pytest.raises(WorldQueryRefused) as refused:
        await routes.world_query(
            "world.bbox", {"west": 14.0, "south": 52.0, "east": 13.0, "north": 53.0}
        )
    assert refused.value.code == "INVALID_ARGUMENT"
    assert "antimeridian" in refused.value.reason


@pytest.mark.asyncio
@pytest.mark.spec("AXIL-CLIENT-R023.3")
async def test_an_arbora_without_the_world_family_refuses_unknown_op() -> None:
    def not_served(request: httpx.Request) -> httpx.Response:
        # Arbora answers an operation it does not serve with 404 and its envelope.
        return httpx.Response(
            404,
            json={
                "ok": False,
                "error": {"code": "UNKNOWN_OP", "message": "unknown operation"},
            },
        )

    routes = GatewayRoutes(
        "http://localhost:8000", transport=httpx.MockTransport(not_served)
    )
    with pytest.raises(WorldQueryRefused) as refused:
        await routes.world_query("world.layers.rollup", {})
    assert refused.value.code == "UNKNOWN_OP"
    assert refused.value.reason == "this arbora does not serve the world queries"

    def bad_gateway(request: httpx.Request) -> httpx.Response:
        # A proxy failure carries no envelope: it stays a transport error.
        return httpx.Response(502, text="bad gateway")

    routes = GatewayRoutes(
        "http://localhost:8000", transport=httpx.MockTransport(bad_gateway)
    )
    with pytest.raises(httpx.HTTPStatusError):
        await routes.world_query("world.layers.rollup", {})
