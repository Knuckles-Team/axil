"""The views of the window: one table for the navigation, the stack and the lazy loading.

The place of a view in the table is its place in the stack. A view with a module is
imported and built when the person opens it first (AXIL-CLIENT-R008); the others are
built with the window.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class View:
    """One view: its key, its name in the navigation and where its panel comes from."""

    key: str
    label: str
    group: str
    module: str = ""
    panel_class: str = ""
    #: Without a served operation behind it a view has no button (AXIL-CLIENT-R050).
    served: bool = True
    #: What the view does goes on in the activity drawer and the console.
    activity: bool = False

    @property
    def button(self) -> str:
        """The attribute of the window that holds its button."""
        return f"btn_{self.key}"

    @property
    def panel(self) -> str:
        """The attribute of the window that holds its panel."""
        return f"{self.key}_panel"


WORK = "Work"
KNOWLEDGE = "Knowledge"
OPERATIONS = "Operations"
WORLD = "World"

VIEWS: tuple[View, ...] = (
    View("talk", "Conversation", WORK, "axil.qt.talk", "TalkPanel"),
    View("chat", "Assistant", WORK, activity=True),
    View("deck", "Agents", WORK, activity=True),
    View("term", "Terminal", WORK),
    View("run", "Runs", WORK, "axil.qt.run_view", "RunViewPanel"),
    View("voice", "Voice dictation", WORK, "axil.qt.voice_panel", "VoicePanel"),
    View(
        "ask_data", "Ask data", KNOWLEDGE, "axil.qt.data_query_panel", "DataQueryPanel"
    ),
    View(
        "federated",
        "Search all sources",
        KNOWLEDGE,
        "axil.qt.federated_search_panel",
        "FederatedSearchPanel",
    ),
    View("graph", "Graph", KNOWLEDGE, "axil.qt.graph_explorer", "GraphExplorerPanel"),
    View(
        "temporal",
        "Graph over time",
        KNOWLEDGE,
        "axil.qt.temporal_graph_panel",
        "TemporalGraphPanel",
    ),
    View(
        "extraction",
        "Extraction",
        KNOWLEDGE,
        "axil.qt.extraction_cockpit",
        "ExtractionCockpitPanel",
    ),
    View(
        "gallery",
        "Embeddings",
        KNOWLEDGE,
        "axil.qt.embedding_gallery_panel",
        "EmbeddingGalleryPanel",
    ),
    View(
        "dashboard",
        "Services",
        OPERATIONS,
        "axil.qt.service_dashboard",
        "ServiceDashboardPanel",
    ),
    View("fleet", "Fleet", OPERATIONS, "axil.qt.fleet_cockpit", "FleetCockpitPanel"),
    View(
        "usage",
        "Usage and cost",
        OPERATIONS,
        "axil.qt.usage_cockpit",
        "UsageCockpitPanel",
    ),
    View(
        "metrics",
        "Engine metrics",
        OPERATIONS,
        "axil.qt.metrics_panel",
        "MetricsPanel",
        served=False,
    ),
    View(
        "finance",
        "Trading",
        OPERATIONS,
        "axil.qt.finance_cockpit",
        "FinanceCockpitPanel",
        served=False,
    ),
    View("city", "Arbora City", WORLD, "axil.qt.city_widget", "CityWidget"),
    View("world", "Earth", WORLD, "axil.qt.world_panel", "WorldPanel"),
)

_PLACES = {view.key: place for place, view in enumerate(VIEWS)}


def place_of(key: str) -> int:
    """The place of a view in the stack."""
    return _PLACES[key]
