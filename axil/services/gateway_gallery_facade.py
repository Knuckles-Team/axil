"""CONCEPT:MERISTEM-GBOT.cockpit.through-gbot
Gallery read facade for the desktop gateway client.

Wraps the registered ``memory.list`` Arbora read operation with the
desktop's graceful-offline contract. The served projection turns every
entry into one gallery item; an entry whose value carries no finite
numeric embedding is counted unplaced and never given an invented
vector. A missing registry, an unregistered operation, a transport
error, a malformed 2xx reply and a typed served refusal resolve to
typed markers so the Qt event loop never sees an exception from a
missing or refused gallery read.
"""

from __future__ import annotations

import logging
import math
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from axil.services.gateway_client import GatewayClient

logger = logging.getLogger("axil.gateway")

#: The served gallery read operation and its route.
GALLERY_OPERATION = "memory.list"
GALLERY_PATH = "/api/v1/ops/memory.list"

#: One bounded page: the panel shows this page only and claims no rest.
GALLERY_PAGE_LIMIT = 200


def _finite_embedding(raw: Any) -> list[float] | None:
    """The served embedding when every component is a finite number."""
    if not isinstance(raw, list) or len(raw) == 0:
        return None
    values: list[float] = []
    for component in raw:
        if isinstance(component, bool) or not isinstance(component, (int, float)):
            return None
        if not math.isfinite(component):
            return None
        values.append(float(component))
    return values


def _text_of(value: dict[str, Any], fields: tuple[str, ...]) -> str:
    """The first served string field that reads as non-empty copy."""
    for field in fields:
        candidate = value.get(field)
        if isinstance(candidate, str) and candidate.strip():
            return candidate.strip()
    return ""


def project_gallery_entries(entries: Any) -> dict[str, Any]:
    """Project served ``memory.list`` entries into the gallery page.

    Every entry becomes one gallery item; the label falls back to the
    entry key, never to invented copy, and an entry without a finite
    embedding is counted unplaced. Raises ``ValueError`` when the reply
    does not carry the entries array.
    """
    if not isinstance(entries, list):
        raise ValueError("the served reply did not carry the gallery entries")
    items: list[dict[str, Any]] = []
    unplaced_count = 0
    for entry in entries:
        if not isinstance(entry, dict):
            raise ValueError("the served reply carried a malformed entry")
        key = entry.get("key")
        if not isinstance(key, str) or key == "":
            raise ValueError("the served reply carried an entry without a key")
        raw_value = entry.get("value")
        value = raw_value if isinstance(raw_value, dict) else {}
        kind = value.get("kind")
        thumbnail = value.get("thumbnail")
        embedding = _finite_embedding(value.get("embedding"))
        if embedding is None:
            unplaced_count += 1
        items.append(
            {
                "id": key,
                "kind": kind if kind in ("document", "media") else "memory",
                "label": (_text_of(value, ("title", "label", "name")) or key)[:120],
                "preview": _text_of(value, ("text", "preview", "content"))[:280],
                "thumbnail": (
                    thumbnail if isinstance(thumbnail, str) and thumbnail else None
                ),
                "embedding": embedding,
            }
        )
    return {"items": items, "unplaced_count": unplaced_count}


class GalleryFacade:
    """Facade methods over the gateway's served gallery read operation."""

    def __init__(self, client: GatewayClient) -> None:
        self._client = client

    async def fetch_entries(self, namespace: str = "default") -> dict[str, Any]:
        """Fetch the gallery page, or the typed unavailable/refused marker."""
        registry = self._client.operation_registry
        if registry is None:
            return self._unavailable("operation registry is unavailable")
        try:
            entry = registry.lookup(GALLERY_OPERATION)
        except Exception as e:
            logger.warning(
                "Gallery op unregistered: operation=%s error_type=%s",
                GALLERY_OPERATION,
                type(e).__name__,
            )
            return self._unavailable("operation not registered")
        try:
            reply = await self._client.invoke_operation(
                entry.operation,
                entry.digest,
                path=GALLERY_PATH,
                method=entry.method,
                payload={
                    "namespace": namespace,
                    "scope": "principal",
                    "limit": GALLERY_PAGE_LIMIT,
                },
            )
        except Exception as e:
            logger.warning(
                "Gallery fetch failed: operation=%s error_type=%s",
                GALLERY_OPERATION,
                type(e).__name__,
            )
            return self._unavailable(type(e).__name__)
        return self._classify(reply)

    @staticmethod
    def _classify(reply: Any) -> dict[str, Any]:
        """Fold one served reply into the page or a typed marker."""
        if not isinstance(reply, dict):
            return GalleryFacade._unavailable("the served reply was not an envelope")
        if reply.get("code") == "CLIENT_UNAVAILABLE":
            return {
                "error": str(reply.get("error") or "gallery read unavailable"),
                "code": "CLIENT_UNAVAILABLE",
            }
        if reply.get("status") == "failed":
            result = reply.get("result")
            error = result.get("error") if isinstance(result, dict) else None
            details = error.get("details") if isinstance(error, dict) else None
            code = (
                str(error.get("code") or "REFUSED")
                if isinstance(error, dict)
                else "REFUSED"
            )
            reason = (
                (details.get("reason") if isinstance(details, dict) else None)
                or (error.get("message") if isinstance(error, dict) else None)
                or "the served gallery read refused this page"
            )
            return {"error": str(reason), "code": code, "refused": True}
        result = reply.get("result")
        value = result.get("value") if isinstance(result, dict) else None
        entries = value.get("entries") if isinstance(value, dict) else None
        try:
            return project_gallery_entries(entries)
        except ValueError:
            return GalleryFacade._unavailable(
                "the served reply did not carry gallery entries"
            )

    @staticmethod
    def _unavailable(reason: str) -> dict[str, Any]:
        return {
            "error": f"gallery read unavailable ({reason})",
            "code": "CLIENT_UNAVAILABLE",
        }
