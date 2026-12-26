"""Voice transcription goes through ``media.transcribe``."""

from __future__ import annotations

import base64

import pytest

from tests.served import Served, client_for, ok, refused

pytestmark = [
    pytest.mark.concept("GBOT-6.0"),
    pytest.mark.spec("AXIL-CLIENT-R047"),
]


@pytest.mark.asyncio
async def test_transcribe_voice_sends_the_clip_and_returns_text() -> None:
    served = Served(media__transcribe=[ok({"text": "hello", "segments": []})])
    result = await client_for(served).transcribe_voice(b"raw-wav")

    assert result == {"text": "hello"}
    op, body, headers = served.calls[0]
    assert op == "media.transcribe"
    assert body == {
        "content_base64": base64.b64encode(b"raw-wav").decode(),
        "media_type": "audio/wav",
    }
    assert headers["idempotency-key"]


@pytest.mark.parametrize(
    ("status", "code", "unavailable"),
    [
        (503, "UNAVAILABLE", True),
        (404, "NOT_FOUND", True),
        (403, "PERMISSION_DENIED", False),
    ],
)
@pytest.mark.asyncio
async def test_transcribe_voice_tells_not_served_from_refused(
    status, code, unavailable
) -> None:
    served = Served(media__transcribe=[refused(status, code)])
    result = await client_for(served).transcribe_voice(b"clip")

    assert code in result["error"]
    assert result.get("unavailable", False) is unavailable


@pytest.mark.asyncio
async def test_an_oversize_clip_is_refused_without_a_call() -> None:
    served = Served()
    result = await client_for(served).transcribe_voice(b"x" * (25 * 1024 * 1024 + 1))

    assert "error" in result
    assert served.calls == []
