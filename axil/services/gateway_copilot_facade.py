"""CONCEPT:MERISTEM-GBOT.cockpit.through-gbot
The assistant, its commands, the agent catalog and the health check.

Every method is one or more served operations. A call that did not run comes
back with the served code and reason, never as a generic offline text.
"""

from __future__ import annotations

import json
import logging
import uuid
from typing import TYPE_CHECKING, Any

from axil.services import assistant
from axil.services.operations import ArboraError, failure

if TYPE_CHECKING:
    from axil.services.gateway_client import GatewayClient

logger = logging.getLogger("axil.gateway")

_PAGE = 100


def _new_context() -> str:
    return f"axil:{uuid.uuid4().hex}"


def _value(result: Any) -> dict[str, Any]:
    value = result.get("value") if isinstance(result, dict) else None
    return value if isinstance(value, dict) else {}


def parse_command(line: str) -> tuple[str, dict[str, Any]]:
    """``/<operation id> {json parameters}`` as the operation and its parameters."""
    op, _, rest = line.lstrip("/").strip().partition(" ")
    params = json.loads(rest) if rest.strip() else {}
    if not isinstance(params, dict):
        raise ValueError("parameters are a JSON object")
    return op, params


def _library_card(entry: dict[str, Any]) -> dict[str, Any]:
    skills = [
        str(skill.get("component_id"))
        for skill in entry.get("skills") or []
        if isinstance(skill, dict) and skill.get("component_id")
    ]
    return {
        "name": str(entry.get("agent_id", "")),
        "type": "library",
        "description": str(entry.get("role") or ""),
        "skills": skills,
    }


def _builtin_card(entry: dict[str, Any]) -> dict[str, Any]:
    return {
        "name": str(entry.get("agent_id", "")),
        "type": "built-in",
        "description": str(entry.get("mission") or entry.get("role") or ""),
        "skills": [],
    }


class CopilotFacade:
    """Chat, commands, specialists and health over served operations."""

    def __init__(self, client: GatewayClient) -> None:
        self._client = client
        self.context_id = _new_context()

    def new_conversation(self) -> None:
        self.context_id = _new_context()

    async def fetch_specialists(self) -> list[dict[str, Any]]:
        """The agent library and the offered built-in agents, one card each."""
        operations = self._client.operations
        cards: dict[str, dict[str, Any]] = {}
        try:
            builtin = _value(await operations.invoke("builtin.agents.list", {}))
            for entry in builtin.get("agents") or []:
                if entry.get("offered"):
                    card = _builtin_card(entry)
                    cards[card["name"]] = card
        except ArboraError as error:
            logger.warning("Built-in agents unavailable: code=%s", error.code)
        try:
            library = _value(
                await operations.invoke("agents.library.list", {"limit": _PAGE})
            )
            for entry in library.get("items") or []:
                if entry.get("lifecycle", "published") == "published":
                    card = _library_card(entry)
                    cards[card["name"]] = card
        except ArboraError as error:
            logger.warning("Agent library unavailable: code=%s", error.code)
        return [cards[name] for name in sorted(cards)]

    async def run_health_check(self) -> dict[str, str]:
        """The tenant diagnostics and the maintenance schedule."""
        operations = self._client.operations
        try:
            doctor = _value(await operations.invoke("ops.doctor", {}))
        except ArboraError as error:
            return {"status": "error", "result": f"Diagnostics: {error}"}
        lines = [f"Diagnostics: {doctor.get('status', 'no status served')}"]
        for name, check in (doctor.get("checks") or {}).items():
            lines.append(f"  {name}: {check}")
        try:
            schedule = _value(await operations.invoke("ops.maintenance.status", {}))
            lines.append(
                f"Maintenance: {schedule.get('state')}, "
                f"{schedule.get('pending', 0)} pending"
            )
        except ArboraError as error:
            lines.append(f"Maintenance: {error}")
        return {"status": "success", "result": "\n".join(lines)}

    async def fetch_autocomplete_suggestions(self, query: str) -> list[str]:
        """Served operation ids that complete a typed command."""
        try:
            result = await self._client.operations.invoke(
                "commands.autocomplete", {"prefix": query.lstrip("/")}
            )
        except ArboraError as error:
            logger.debug("Autocomplete unavailable: code=%s", error.code)
            return []
        return [f"/{op}" for op in _value(result).get("commands") or []]

    async def execute_slash_command(self, query: str) -> dict[str, Any]:
        """Run the named operation itself, so its own confirmation applies."""
        try:
            op, params = parse_command(query)
        except ValueError as error:
            return {"result": f"A command is /<operation id> {{json}}: {error}"}
        try:
            result = await self._client.operations.invoke(op, params, write=True)
        except ArboraError as error:
            return {"result": f"❌ {error}", **failure(error)}
        return {"result": json.dumps(result, indent=2, ensure_ascii=False)}

    async def stream_copilot_query(
        self, query: str, progress_cb=None, *, agent_name: str | None = None
    ) -> dict[str, Any]:
        """One message to the assistant and its whole reply."""
        try:
            text = await assistant.ask(
                self._client.operations,
                query,
                context_id=self.context_id,
                agent_name=agent_name,
                progress=progress_cb,
            )
        except ArboraError as error:
            return {"result": f"❌ {error}", **failure(error)}
        return {"result": text}
