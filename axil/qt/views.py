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
    #: One sentence for the person, under the name at the top of the view.
    about: str = ""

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
    View(
        "chat",
        "Assistant",
        WORK,
        activity=True,
        about="Ask your agent. Its steps are shown on the right.",
    ),
    View(
        "deck",
        "Agents",
        WORK,
        activity=True,
        about="Every agent of arbora. Give one a task.",
    ),
    View("term", "Terminal", WORK),
    View(
        "run",
        "Runs",
        WORK,
        "axil.qt.run_view",
        "RunViewPanel",
        about="What one run of an agent did, what it cost and what it plans next.",
    ),
    View(
        "voice",
        "Voice dictation",
        WORK,
        "axil.qt.voice_panel",
        "VoicePanel",
        about="Record a clip and get it as text.",
    ),
    View(
        "ask_data",
        "Ask data",
        KNOWLEDGE,
        "axil.qt.data_query_panel",
        "DataQueryPanel",
        about="Ask a question in your own words. You see the rows and where they come from.",
    ),
    View(
        "federated",
        "Search all sources",
        KNOWLEDGE,
        "axil.qt.federated_search_panel",
        "FederatedSearchPanel",
        about="One question over everything you know and every connected source.",
    ),
    View(
        "graph",
        "Graph",
        KNOWLEDGE,
        "axil.qt.graph_explorer",
        "GraphExplorerPanel",
        about="Read the graph with a query.",
    ),
    View(
        "temporal",
        "Graph over time",
        KNOWLEDGE,
        "axil.qt.temporal_graph_panel",
        "TemporalGraphPanel",
        about="Move through time and see what was known at that moment. Links that had ended are grey and dashed.",
    ),
    View(
        "extraction",
        "Extraction",
        KNOWLEDGE,
        "axil.qt.extraction_cockpit",
        "ExtractionCockpitPanel",
        about="Take the facts out of a web page.",
    ),
    View(
        "gallery",
        "Embeddings",
        KNOWLEDGE,
        "axil.qt.embedding_gallery_panel",
        "EmbeddingGalleryPanel",
        about="What you know, laid out by meaning: near things are alike.",
    ),
    View(
        "dashboard",
        "Services",
        OPERATIONS,
        "axil.qt.service_dashboard",
        "ServiceDashboardPanel",
        about="The services that are connected, and how they are.",
    ),
    View(
        "fleet",
        "Fleet",
        OPERATIONS,
        "axil.qt.fleet_cockpit",
        "FleetCockpitPanel",
        about="Your connectors, the tasks of your agents and what waits for your decision.",
    ),
    View(
        "usage",
        "Usage and cost",
        OPERATIONS,
        "axil.qt.usage_cockpit",
        "UsageCockpitPanel",
        about="What your agents used and what it cost.",
    ),
    View(
        "metrics",
        "Engine metrics",
        OPERATIONS,
        "axil.qt.metrics_panel",
        "MetricsPanel",
        served=False,
        about="How the engine works right now.",
    ),
    View(
        "finance",
        "Trading",
        OPERATIONS,
        "axil.qt.finance_cockpit",
        "FinanceCockpitPanel",
        served=False,
        about="Markets, positions and orders.",
    ),
    View("city", "Arbora City", WORLD, "axil.qt.city_widget", "CityWidget"),
    View(
        "world",
        "Earth",
        WORLD,
        "axil.qt.world_panel",
        "WorldPanel",
        about="Places, tracks and events on the planet.",
    ),
)

_PLACES = {view.key: place for place, view in enumerate(VIEWS)}


def place_of(key: str) -> int:
    """The place of a view in the stack."""
    return _PLACES[key]
