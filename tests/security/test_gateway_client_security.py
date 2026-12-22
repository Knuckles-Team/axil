from __future__ import annotations

import asyncio

import httpx
import pytest

from axil.services.operations import OperationsClient, _bounded_body


class _Stream(httpx.AsyncByteStream):
    def __init__(self, chunks: list[bytes]) -> None:
        self._chunks = chunks

    async def __aiter__(self):
        for chunk in self._chunks:
            yield chunk


@pytest.mark.parametrize(
    "url",
    [
        "file:///tmp/gateway",
        "https://user:secret@example.test",
        "https://example.test/path?secret=value",
        "http://example.test",
    ],
)
@pytest.mark.spec("AXIL-CLIENT-R003")
def test_gateway_rejects_unsafe_endpoint_configuration(url: str) -> None:
    with pytest.raises(ValueError):
        OperationsClient(url)


@pytest.mark.spec("AXIL-CLIENT-R003")
def test_gateway_bounded_body_rejects_stream_over_limit() -> None:
    response = httpx.Response(200, stream=_Stream([b"1234", b"5678"]))

    with pytest.raises(RuntimeError, match="size limit"):
        asyncio.run(_bounded_body(response, limit=7))


@pytest.mark.spec("AXIL-CLIENT-R003")
def test_gateway_bounded_body_rejects_declared_oversize() -> None:
    response = httpx.Response(
        200,
        headers={"content-length": "9"},
        stream=_Stream([]),
    )

    with pytest.raises(RuntimeError, match="size limit"):
        asyncio.run(_bounded_body(response, limit=8))
