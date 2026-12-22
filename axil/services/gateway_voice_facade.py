"""CONCEPT:MERISTEM-ECO.mcp.webui-voice-transcription-delegation
Voice dictation through ``media.transcribe``."""

from __future__ import annotations

import base64
from typing import TYPE_CHECKING, Any

from axil.services.operations import ArboraError, Refused, failure

if TYPE_CHECKING:
    from axil.services.gateway_client import GatewayClient


_MAX_CLIP_BYTES = 25 * 1024 * 1024
_NOT_ENABLED = frozenset({"UNAVAILABLE", "NOT_FOUND"})


class VoiceFacade:
    """Transcribe one bounded audio clip."""

    def __init__(self, client: GatewayClient) -> None:
        self._client = client

    async def transcribe_voice(
        self, audio_bytes: bytes, *, content_type: str = "audio/wav"
    ) -> dict[str, Any]:
        """``{"text": ...}``, or an error; ``unavailable`` when not served."""
        if len(audio_bytes) > _MAX_CLIP_BYTES:
            return {"error": "the clip exceeds the transcription size limit"}
        try:
            result = await self._client.operations.invoke(
                "media.transcribe",
                {
                    "content_base64": base64.b64encode(audio_bytes).decode("ascii"),
                    "media_type": content_type,
                },
                write=True,
                timeout=120.0,
            )
        except ArboraError as error:
            value = failure(error)
            if isinstance(error, Refused) and error.code in _NOT_ENABLED:
                value["unavailable"] = True
            return value
        return {"text": str((result or {}).get("text", ""))}
