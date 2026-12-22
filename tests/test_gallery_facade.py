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
from tests.served import Served, client_for, ok, refused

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


def _served(answer: tuple[int, dict]) -> tuple[Served, GatewayClient]:
    served = Served(memory__list=[answer])
    return served, client_for(served)


async def _fetch(client: GatewayClient) -> dict[str, Any]:
    return await client.gallery.fetch_entries()


@pytest.mark.asyncio
@pytest.mark.spec("AXIL-CLIENT-R025.1")
async def test_the_served_page_projects_to_items_and_counts_unplaced() -> None:
    """Prove the projection: one item per entry, unplaced counted by count."""
    served, client = _served(ok(SUCCESS_BODY["result"]))
    page = await _fetch(client)

    assert [(op, body) for op, body, _ in served.calls] == [
        (
            "memory.list",
            {"namespace": "default", "scope": "principal", "limit": 200},
        )
    ]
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
    entries = [{"key": "odd", "value": {"embedding": [0.1, None]}}]
    page = await _fetch(_served(ok({"value": {"entries": entries}}))[1])
    assert page["unplaced_count"] == 1
    assert page["items"][0]["embedding"] is None


@pytest.mark.asyncio
@pytest.mark.spec("AXIL-CLIENT-R025.1")
async def test_a_transport_error_is_the_unavailable_marker() -> None:
    """Prove a broken connection resolves to the typed marker, not a raise."""
    client = GatewayClient("http://localhost:8000", allow_insecure_http=True)

    def broken(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    client.operations.transport = httpx.MockTransport(broken)
    page = await _fetch(client)
    assert page["offline"] is True


@pytest.mark.asyncio
@pytest.mark.spec("AXIL-CLIENT-R025.1")
async def test_a_typed_served_refusal_passes_through_with_its_code() -> None:
    """Prove the served refusal keeps its code and reason for the panel."""
    page = await _fetch(_served(refused(403, "ACCESS_DENIED", reason="no grant"))[1])
    assert page["refused"] is True
    assert page["code"] == "ACCESS_DENIED"
    assert page["reason"]


@pytest.mark.asyncio
@pytest.mark.spec("AXIL-CLIENT-R025.1")
async def test_a_malformed_2xx_reply_is_unavailable_never_an_empty_success() -> None:
    """Prove a 2xx without the entries array is not read as an empty page."""
    page = await _fetch(_served(ok({}))[1])
    assert page["offline"] is True
    assert "items" not in page
