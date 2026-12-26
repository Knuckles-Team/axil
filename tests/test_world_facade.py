"""The world facade keeps the graceful-offline contract (AXIL-CLIENT-R023.1).

A served refusal arrives with its own code and reason; a broken transport is
a typed offline result; the Qt event loop never sees an exception.
"""

from __future__ import annotations

import json

import httpx
import pytest

from axil.services.gateway_client import GatewayClient
from tests.served import refused


class _Arbora:
    """Answer the operation route with one behaviour, recording the calls."""

    def __init__(self) -> None:
        self.behavior: object = {}
        self.calls: list[tuple[str, dict]] = []

    def handle(self, request: httpx.Request) -> httpx.Response:
        op = request.url.path.removeprefix("/api/v1/ops/")
        self.calls.append((op, json.loads(request.content)))
        behavior = self.behavior
        if isinstance(behavior, BaseException):
            raise behavior
        if isinstance(behavior, tuple):
            return httpx.Response(behavior[0], json=behavior[1])
        return httpx.Response(200, json={"ok": True, "result": {"value": behavior}})


def _client() -> tuple[GatewayClient, _Arbora]:
    client = GatewayClient("http://localhost:8000", allow_insecure_http=True)
    arbora = _Arbora()
    client.operations.transport = httpx.MockTransport(arbora.handle)
    return client, arbora


@pytest.mark.asyncio
@pytest.mark.spec("AXIL-CLIENT-R023.1")
async def test_the_facade_swallows_transport_and_passes_refusals_through() -> None:
    envelope = {
        "version": 1,
        "layers": [],
        "classes_total": 20,
        "generated_at": "2026-12-06T00:00:00+00:00",
    }
    client, arbora = _client()
    arbora.behavior = envelope
    result = await client.world.fetch_rollup()
    assert result == envelope
    assert arbora.calls == [("world.layers.rollup", {})]

    nearby = await client.world.fetch_nearby(52.5, 13.4, 50.0)
    operation, params = arbora.calls[-1]
    assert operation == "world.nearby"
    assert params["radius_km"] == 50.0
    assert nearby == envelope

    track = await client.world.fetch_track("D-ABCD")
    assert arbora.calls[-1] == ("world.track", {"asset": "D-ABCD"})
    assert track == envelope

    timeline = await client.world.fetch_timeline(
        "2024-12-06T00:00:00Z", "2024-12-07T00:00:00Z"
    )
    assert arbora.calls[-1][0] == "world.timeline"
    assert timeline == envelope

    bbox = await client.world.fetch_bbox(13.0, 52.0, 14.0, 53.0)
    assert arbora.calls[-1][0] == "world.bbox"
    assert bbox == envelope

    resolve = await client.world.resolve_entity("node-42")
    assert arbora.calls[-1] == ("world.entity.resolve", {"entity": "node-42"})
    assert resolve == envelope

    # A served refusal arrives with its own code and reason, unchanged.
    arbora.behavior = refused(404, "NOT_FOUND", reason="unknown entity")
    answer = await client.world.resolve_entity("ghost")
    assert answer == {"refused": True, "code": "NOT_FOUND", "reason": "unknown entity"}

    # A broken transport is a typed offline result, never an exception.
    arbora.behavior = httpx.ConnectError("no route to host")
    offline = await client.world.fetch_bbox(13.0, 52.0, 14.0, 53.0)
    assert offline["offline"] is True
    assert offline["error_type"] == "Unreachable"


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
    client, arbora = _client()
    for name, args in calls.items():
        arbora.behavior = refused(404, "NOT_FOUND", reason="unknown entity")
        assert await getattr(client.world, name)(*args) == {
            "refused": True,
            "code": "NOT_FOUND",
            "reason": "unknown entity",
        }
        arbora.behavior = httpx.ConnectError("no route to host")
        assert await getattr(client.world, name)(*args) == {
            "offline": True,
            "error_type": "Unreachable",
        }


@pytest.mark.asyncio
@pytest.mark.spec("AXIL-CLIENT-R023.3")
async def test_an_arbora_without_the_world_family_refuses_unknown_op() -> None:
    client, arbora = _client()
    arbora.behavior = refused(404, "UNKNOWN_OP")
    answer = await client.world.fetch_rollup()
    assert answer["refused"] is True and answer["code"] == "UNKNOWN_OP"
