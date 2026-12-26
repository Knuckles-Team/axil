"""
CONCEPT:MERISTEM-GBOT.cockpit.through-gbot
The one seam between the desktop panels and Arbora.

:class:`GatewayClient` holds one :class:`~axil.services.operations.OperationsClient`
and one facade per family in the ``gateway_*_facade`` modules. Every facade call
is a served operation. A call that did not run comes back as a typed mapping with
the served code and reason, so the Qt event loop never sees an exception.
"""

from __future__ import annotations

from typing import Any

from axil.services.gateway_copilot_facade import CopilotFacade
from axil.services.gateway_dashboard_facade import DashboardFacade
from axil.services.gateway_extraction_facade import ExtractionFacade
from axil.services.gateway_fleet_facade import FleetFacade
from axil.services.gateway_gallery_facade import GalleryFacade
from axil.services.gateway_graph_facade import GraphFacade
from axil.services.gateway_run_facade import RunFacade
from axil.services.gateway_usage_facade import UsageFacade
from axil.services.gateway_voice_facade import VoiceFacade
from axil.services.gateway_world_facade import WorldFacade
from axil.services.operations import OperationsClient


class GatewayClient:
    """Endpoint validation and the namespaced facades, with a flat API."""

    # Flat method name -> facade attribute. Panels keep calling the flat
    # names; new code should use the namespaced facades directly.
    _FLAT_API: dict[str, str] = {
        "fetch_specialists": "copilot",
        "run_health_check": "copilot",
        "fetch_autocomplete_suggestions": "copilot",
        "execute_slash_command": "copilot",
        "stream_copilot_query": "copilot",
        "new_conversation": "copilot",
        "fetch_fleet_status": "fleet",
        "fetch_agent_tasks": "fleet",
        "fetch_fleet_approvals": "fleet",
        "fetch_approval": "fleet",
        "decide_approval": "fleet",
        "fetch_usage_rollup": "usage",
        "fetch_usage_sessions": "usage",
        "fetch_skill_ranking": "usage",
        "submit_extraction": "extraction",
        "nl_query": "graph",
        "graph_query": "graph",
        "federated_search": "graph",
        "transcribe_voice": "voice",
    }

    def __init__(
        self, base_url: str | None = None, *, allow_insecure_http: bool = False
    ) -> None:
        self.operations = OperationsClient(
            base_url, allow_insecure_http=allow_insecure_http
        )
        self.base_url = self.operations.base_url
        self.copilot = CopilotFacade(self)
        self.dashboard = DashboardFacade(self)
        self.fleet = FleetFacade(self)
        self.usage = UsageFacade(self)
        self.extraction = ExtractionFacade(self)
        self.graph = GraphFacade(self)
        self.voice = VoiceFacade(self)
        self.world = WorldFacade(self)
        self.run = RunFacade(self)
        self.gallery = GalleryFacade(self)

    def __getattr__(self, name: str) -> Any:
        """Serve the flat API from the namespaced facades."""
        facade = self._FLAT_API.get(name)
        if facade is None:
            raise AttributeError(name)
        return getattr(getattr(self, facade), name)
