"""Gallery facade tests (AXIL-CLIENT-R025.1).

The facade projects served entries to gallery items, counts entries
without a finite embedding unplaced, and folds a missing registry, an
unregistered operation, a transport error, a malformed reply and a
typed refusal into its typed markers — the Qt event loop never sees an
exception.
"""

from __future__ import annotations

from typing import Any

import httpx
import pytest

from axil.services.gateway_client import GatewayClient
from axil.services.operation_registry import build_registry

VALID_DIGEST = "a" * 64

SUCCESS_BODY: dict[str, Any] = {
    "ok": True,
    "result": {
        "value": {
            "entries": [
                {
                    "key": "doc-1",
                    "value": {
                        "title": "Alpha doc",
                        "kind": "document",
                        "text": "The served body text.",
                        "embedding": [0.1, 0.2, 0.3],
                        "thumbnail": "https://images.example.invalid/t.png",
                    },
                },
                {"key": "mem-1", "value": {"text": "A plain memory."}},
                {
                    "key": "media-1",
                    "value": {"kind": "media", "embedding": [0.5, 0.25]},
                },
            ]
        }
    },
}


class _RecordingTransport(httpx.AsyncBaseTransport):
    """Stands in for the HTTP transport: records calls, answers with a behavior."""

    def __init__(self, status: int = 200, body: Any = None) -> None:
        self.status = status
        self.body = body
        self.requests: list[httpx.Request] = []

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if self.body is None:
            raise httpx.ConnectError("connection refused", request=request)
        return httpx.Response(self.status, json=self.body, request=request)


def _client(transport: _RecordingTransport, registry: Any = None) -> GatewayClient:
    """A client on the recording transport with the gallery operation registered."""
    if registry is None:
        registry = build_registry(
            [{"operation": "memory.list", "digest": VALID_DIGEST}]
        )
    client = GatewayClient(
        "http://localhost:8000",
        allow_insecure_http=True,
        operation_registry=registry,
    )
    client._direct_http = httpx.AsyncClient(
        base_url=client.base_url, transport=transport
    )
    return client


async def _fetch(client: GatewayClient) -> dict[str, Any]:
    """One facade fetch with the client closed afterwards."""
    try:
        return await client.gallery.fetch_entries()
    finally:
        await client.aclose()


@pytest.mark.asyncio
@pytest.mark.spec("AXIL-CLIENT-R025.1")
async def test_the_served_page_projects_to_items_and_counts_unplaced() -> None:
    """Prove the projection: one item per entry, unplaced counted by count."""
    transport = _RecordingTransport(body=SUCCESS_BODY)
    page = await _fetch(_client(transport))

    assert len(transport.requests) == 1
    assert transport.requests[0].url.path == "/api/v1/ops/memory.list"
    assert page["unplaced_count"] == 1
    items = page["items"]
    assert items[0] == {
        "id": "doc-1",
        "kind": "document",
        "label": "Alpha doc",
        "preview": "The served body text.",
        "thumbnail": "https://images.example.invalid/t.png",
        "embedding": [0.1, 0.2, 0.3],
    }
    assert items[1]["kind"] == "memory"
    assert items[1]["label"] == "mem-1"  # the key, never invented copy
    assert items[1]["embedding"] is None
    assert items[2]["kind"] == "media"


@pytest.mark.asyncio
@pytest.mark.spec("AXIL-CLIENT-R025.1")
async def test_a_non_finite_embedding_component_counts_unplaced() -> None:
    """Prove a broken embedding never places an item and never errors."""
    odd = _RecordingTransport(
        body={
            "ok": True,
            "result": {
                "value": {
                    "entries": [
                        {"key": "odd", "value": {"embedding": [0.1, None]}},
                    ]
                }
            },
        }
    )
    page = await _fetch(_client(odd))
    assert page["unplaced_count"] == 1
    assert page["items"][0]["embedding"] is None


@pytest.mark.asyncio
@pytest.mark.spec("AXIL-CLIENT-R025.1")
async def test_an_installed_registry_without_the_op_is_unavailable_offline() -> None:
    """Prove the unregistered operation refuses before any network effect."""
    empty = _RecordingTransport(body=SUCCESS_BODY)
    page = await _fetch(_client(empty, registry=build_registry([])))
    assert page["code"] == "CLIENT_UNAVAILABLE"
    assert empty.requests == []


@pytest.mark.asyncio
@pytest.mark.spec("AXIL-CLIENT-R025.1")
async def test_a_transport_error_is_the_unavailable_marker() -> None:
    """Prove a broken connection resolves to the typed marker, not a raise."""
    broken = _RecordingTransport()
    page = await _fetch(_client(broken))
    assert page["code"] == "CLIENT_UNAVAILABLE"
    assert len(broken.requests) == 1


@pytest.mark.asyncio
@pytest.mark.spec("AXIL-CLIENT-R025.1")
async def test_a_typed_served_refusal_passes_through_with_its_code() -> None:
    """Prove the served refusal keeps its code and reason for the panel."""
    refused = _RecordingTransport(
        status=403,
        body={
            "status": "failed",
            "result": {"error": {"code": "ACCESS_DENIED", "message": "no read grant"}},
        },
    )
    page = await _fetch(_client(refused))
    assert page["refused"] is True
    assert page["code"] == "ACCESS_DENIED"
    assert page["error"] == "no read grant"


@pytest.mark.asyncio
@pytest.mark.spec("AXIL-CLIENT-R025.1")
async def test_a_malformed_2xx_reply_is_unavailable_never_an_empty_success() -> None:
    """Prove a 2xx without the entries array is not read as an empty page."""
    malformed = _RecordingTransport(body={"ok": True, "result": {}})
    page = await _fetch(_client(malformed))
    assert page["code"] == "CLIENT_UNAVAILABLE"
    assert "items" not in page
