"""CONCEPT:MERISTEM-GBOT.cockpit.through-gbot
Service dashboard: one card per connector, its figures read per card.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from axil.services.operations import value_of

if TYPE_CHECKING:
    from axil.services.gateway_client import GatewayClient

#: The heading of the cards whose connector states no category.
NO_CATEGORY = "Connectors"
_MAX_FIELDS = 5
_STATUS = {"up": "ok", "failed": "error"}


def _status(child: dict[str, Any]) -> str:
    status = _STATUS.get(str(child.get("state", "")).lower(), "unknown")
    if status == "ok" and str(child.get("breaker", "closed")).lower() != "closed":
        return "warning"
    return status


def fields_of(rows: list[dict[str, Any]]) -> list[dict[str, str]]:
    """The few figures a card shows for the rows of one widget."""
    labelled = [r for r in rows if "value" in r and ("label" in r or "key" in r)]
    if labelled:
        pairs = [(r.get("label", r.get("key")), r["value"]) for r in labelled]
    elif len(rows) == 1:
        pairs = list(rows[0].items())
    else:
        pairs = [("rows", len(rows))]
    return [
        {"label": str(label), "value": str(value)[:80]}
        for label, value in pairs
        if not isinstance(value, (dict, list))
    ][:_MAX_FIELDS]


class DashboardFacade:
    """``fleet.status`` for the cards and ``ecosystem.widgets.read`` for one."""

    def __init__(self, client: GatewayClient) -> None:
        self._client = client

    async def dashboard_snapshot(self) -> dict[str, Any]:
        """Cards grouped by the served category and titled by the served title."""
        result = await self._client.operations.invoke("fleet.status", {}, ask=False)
        children = value_of(result).get("children") or {}
        groups: dict[str, list[dict[str, str]]] = {}
        data: dict[str, dict[str, Any]] = {}
        for name, child in sorted(children.items()):
            category = str(child.get("category") or NO_CATEGORY)
            groups.setdefault(category, []).append(
                {"id": name, "name": str(child.get("title") or name)}
            )
            data[name] = {"status": _status(child), "fields": [], "error": None}
        ordered = sorted(groups, key=lambda name: (name == NO_CATEGORY, name))
        return {
            "layout": {"groups": [{"name": n, "services": groups[n]} for n in ordered]},
            "data": data,
        }

    async def connector_figures(self, name: str) -> dict[str, Any]:
        """One card's figures from the connector's widget."""
        result = await self._client.operations.invoke(
            "ecosystem.widgets.read", {"widget": name.replace("-", "_")}, ask=False
        )
        rows = (result or {}).get("rows") or []
        return {
            "fields": fields_of(rows),
            "degraded": bool((result or {}).get("degraded")),
        }
