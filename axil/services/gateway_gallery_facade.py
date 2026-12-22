"""CONCEPT:MERISTEM-GBOT.cockpit.through-gbot
Gallery read facade for the desktop gateway client.

Wraps the served ``memory.list`` read operation with the
desktop's graceful-offline contract. The served projection turns every
entry into one gallery item; an entry whose value carries no finite
numeric embedding is counted unplaced and never given an invented
vector. A transport error, a malformed reply and a served refusal resolve
to typed markers so the Qt event loop never sees an exception from a
missing or refused gallery read.
"""

from __future__ import annotations

import math
from typing import TYPE_CHECKING, Any

from axil.services.operations import ArboraError, failure, value_of

if TYPE_CHECKING:
    from axil.services.gateway_client import GatewayClient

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
    """Facade methods over the served gallery read operation."""

    def __init__(self, client: GatewayClient) -> None:
        self._client = client

    async def fetch_entries(self, namespace: str = "default") -> dict[str, Any]:
        """Fetch the gallery page, or the typed unavailable or refused marker."""
        try:
            result = await self._client.operations.invoke(
                "memory.list",
                {
                    "namespace": namespace,
                    "scope": "principal",
                    "limit": GALLERY_PAGE_LIMIT,
                },
            )
            return project_gallery_entries(value_of(result).get("entries"))
        except ArboraError as error:
            return failure(error)
        except ValueError as error:
            return {"error": str(error), "offline": True}
