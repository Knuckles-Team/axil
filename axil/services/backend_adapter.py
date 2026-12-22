"""
CONCEPT:MERISTEM-GBOT.cockpit.through-gbot
Single backend adapter seam for Axil.

Axil is a client of arbora. Every qt/* widget and ``axil.py``
routes backend access (graph queries, agent workflow execution, gateway
aggregation/config, centralized log paths) through this facade. Backend calls
go to arbora through :class:`axil.services.gateway_client.GatewayClient`
(served operations, ``axil.services.operations``); nothing here imports ``meristem``, and
no agent harness runs in-process.
"""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path
from typing import Any

from axil.services.assistant import NoAnswer
from axil.services.operations import ArboraError, failure

FIGURE_READS = 4
logger = logging.getLogger("axil.backend")


class BackendAdapter:
    """Facade over the Axil backend (arbora gateway).

    All methods are defensive: if a backend is unavailable they fall back to a
    safe default (empty result / sentinel) rather than letting an
    backend import error escape into UI code.
    """

    def __init__(self, gateway_base_url: str | None = None) -> None:
        self._gateway_base_url = gateway_base_url
        self._gateway_client: Any = None

    def _gateway(self) -> Any:
        """The shared :class:`GatewayClient` for this adapter's base URL.

        Built once, lazily — ``gateway_base_url`` was stored by ``__init__``
        and never used by anything before.
        """
        if self._gateway_client is None:
            from axil.services.gateway_client import GatewayClient

            self._gateway_client = GatewayClient(self._gateway_base_url)
        return self._gateway_client

    # ── Paths / telemetry ────────────────────────────────────────────
    @staticmethod
    def resolve_log_dir() -> Path:
        """Resolve the centralized log directory.

        Uses the platformdirs-derived path shared with the rest of the
        ecosystem, with no meristem import. This replaces the duplicated try/except blocks previously scattered across
        ``logger.py``, ``utils.py`` and ``axil.py``.
        """
        import platformdirs

        return Path(platformdirs.user_log_path("axil", "knuckles-team"))

    # ── Knowledge Graph query ────────────────────────────────────────
    async def run_graph_query(self, query_text: str) -> list[Any]:
        """Run one UQL text through ``query.uql`` and return its rows.

        Raises with the served reason when the query did not run.
        """
        result = await self._gateway().graph_query(query_text)
        if "error" in result:
            raise ArboraError(result["error"])
        return result["rows"]

    # ── Agent workflow execution ─────────────────────────────────────
    async def run_agent_workflow(
        self, query: str, progress_cb: Any = None, *, agent_name: str | None = None
    ) -> Any:
        """Run one agent through ``agents.run`` and return its reply.

        Raises with the served reason when arbora gave no reply; callers report
        that failure and never put a success result in its place.
        """
        result = await self._gateway().stream_copilot_query(
            query, progress_cb, agent_name=agent_name
        )
        if not isinstance(result, dict) or "error" in result:
            reason = result.get("error") if isinstance(result, dict) else None
            raise NoAnswer(reason or "arbora produced no workflow output")
        return result

    # ── Service dashboard ────────────────────────────────────────────
    async def service_dashboard_snapshot(self) -> dict:
        """One card per connector with its served state."""
        return await self._gateway().dashboard.dashboard_snapshot()

    async def service_figures(self, names: list[str]) -> dict:
        """The figures of the named cards, a few reads at a time."""
        slots = asyncio.Semaphore(FIGURE_READS)
        dashboard = self._gateway().dashboard

        async def read(name: str) -> tuple[str, dict]:
            async with slots:
                try:
                    return name, await dashboard.connector_figures(name)
                except ArboraError as error:
                    return name, failure(error)

        return dict(await asyncio.gather(*(read(name) for name in names)))


# Module-level singleton — UI code imports this directly.
backend = BackendAdapter()

__all__ = ["BackendAdapter", "backend"]
