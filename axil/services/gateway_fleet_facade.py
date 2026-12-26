"""CONCEPT:MERISTEM-GBOT.cockpit.through-gbot
Connector health, the caller's agent tasks and approvals."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from axil.services.operations import ArboraError, failure, value_of

if TYPE_CHECKING:
    from axil.services.gateway_client import GatewayClient


_PAGE = 50


class FleetFacade:
    """Facade methods over the fleet, task and approval operations."""

    def __init__(self, client: GatewayClient) -> None:
        self._client = client

    async def fetch_fleet_status(self) -> dict[str, Any]:
        """Each connector and its state, from ``fleet.status``."""
        try:
            result = await self._client.operations.invoke("fleet.status", {})
        except ArboraError as error:
            return failure(error)
        return {"children": value_of(result).get("children") or {}}

    async def fetch_agent_tasks(self) -> dict[str, Any]:
        """The caller's own agent tasks."""
        try:
            result = await self._client.operations.invoke(
                "agents.tasks.list", {"limit": _PAGE}
            )
        except ArboraError as error:
            return failure(error)
        return {"items": value_of(result).get("items") or []}

    async def fetch_fleet_approvals(self) -> dict[str, Any]:
        """The pending approvals the caller may see."""
        try:
            result = await self._client.operations.invoke(
                "approvals.list", {"state": "pending", "limit": _PAGE}
            )
        except ArboraError as error:
            return failure(error)
        return {"items": (result or {}).get("items") or []}

    async def fetch_approval(self, approval_id: str) -> dict[str, Any]:
        """One approval with its content and what the caller may do."""
        try:
            result = await self._client.operations.invoke(
                "approvals.get", {"approval_id": approval_id}
            )
        except ArboraError as error:
            return failure(error)
        return {"item": (result or {}).get("item") or {}}

    async def decide_approval(
        self, approval_id: str, decision: str, plan_digest: str, reason: str
    ) -> dict[str, Any]:
        """Send the person's decision with the digest they read."""
        try:
            result = await self._client.operations.invoke(
                "approvals.decide",
                {
                    "approval_id": approval_id,
                    "decision": decision,
                    "plan_digest": plan_digest,
                    "reason": reason,
                },
                write=True,
            )
        except ArboraError as error:
            return failure(error)
        return {"item": (result or {}).get("item") or {}}
