#!/usr/bin/env python3
"""CONCEPT:ARBORA-WORLD.cockpit.planet-door — the world query panel.

Surfaces the served world-query family (ARBORA-WORLD-R001..R007) in the
desktop cockpit: the planet's door, read through the client's gateway world
facade only. The served envelope renders as a table — items as
Id/Class/Coords/Observed/Kind rows, the census as class rows, a resolution
as one focused row. Offline, refusal and empty answers are honest status
lines; the panel invents nothing. Network runs off the UI thread through
the AgentBridgeWorker, as every cockpit panel does.
"""

from __future__ import annotations

from PySide6.QtWidgets import (
    QComboBox,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from axil.qt.view_head import view_head
from axil.qt.words import readable
from axil.services.gateway_client import GatewayClient

#: The query modes and their input fields (name, default value).
MODE_FIELDS: dict[str, tuple[tuple[str, str], ...]] = {
    "nearby": (("latitude", "52.52"), ("longitude", "13.405"), ("radius_km", "50")),
    "bbox": (("west", "13"), ("south", "52"), ("east", "14"), ("north", "53")),
    "track": (("asset", "D-ABCD"),),
    "timeline": (
        ("start", "2024-12-06T00:00:00Z"),
        ("end", "2024-12-07T00:00:00Z"),
    ),
    "layers": (),
    "resolve": (("entity", ""),),
}

#: The kinds of question and their fields, as the person reads them.
MODE_NAMES = {
    "nearby": "Near a place",
    "bbox": "In an area",
    "track": "Track of one thing",
    "timeline": "Events in a time",
    "layers": "What is known at all",
    "resolve": "Find a name",
}
_FIELD_NAMES = {
    "latitude": "Latitude",
    "longitude": "Longitude",
    "radius_km": "Radius in km",
    "west": "West",
    "south": "South",
    "east": "East",
    "north": "North",
    "asset": "Name or number",
    "start": "From",
    "end": "To",
    "entity": "Name",
}

_ITEM_COLUMNS = ("Name", "Kind", "Place", "Seen", "Basis")
_CENSUS_COLUMNS = ("Kind", "Number", "Basis")


class WorldPanel(QWidget):
    """The planet through the served world queries (AXIL-CLIENT-R023)."""

    def __init__(
        self,
        worker,
        gateway: GatewayClient | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.worker = worker
        # Panels that accept the app gateway share the application's client.
        self.gateway = gateway if gateway is not None else GatewayClient()
        self._inputs: dict[str, QLineEdit] = {}
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        layout.addWidget(view_head("world"))

        controls = QHBoxLayout()
        self.mode = QComboBox()
        for mode in MODE_FIELDS:
            self.mode.addItem(MODE_NAMES[mode], mode)
        self.mode.currentIndexChanged.connect(
            lambda _place: self._rebuild_fields(self.mode.currentData())
        )
        controls.addWidget(QLabel("Look for"))
        controls.addWidget(self.mode)
        self.run_btn = QPushButton("Run")
        self.run_btn.clicked.connect(self.run_query)
        controls.addWidget(self.run_btn)
        controls.addStretch(1)
        layout.addLayout(controls)

        self.fields = QGridLayout()
        layout.addLayout(self.fields)
        self._rebuild_fields(self.mode.currentData())

        self.status_lbl = QLabel("Choose what to look for, then Run.")
        self.status_lbl.setWordWrap(True)
        layout.addWidget(self.status_lbl)

        self.table = QTableWidget(0, len(_ITEM_COLUMNS))
        self.table.setHorizontalHeaderLabels(list(_ITEM_COLUMNS))
        readable(self.table, 0)
        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        layout.addWidget(self.table, stretch=1)

    def _rebuild_fields(self, mode: str) -> None:
        while self.fields.count():
            item = self.fields.takeAt(0)
            if item is None:
                continue
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        self._inputs = {}
        for column, (name, default) in enumerate(MODE_FIELDS.get(mode, ())):
            label = QLabel(_FIELD_NAMES.get(name, name))
            self.fields.addWidget(label, 0, column * 2)
            field = QLineEdit(default)
            field.setObjectName(f"world_input_{name}")
            self.fields.addWidget(field, 0, column * 2 + 1)
            self._inputs[name] = field

    def run_query(self) -> None:
        mode = self.mode.currentData()
        values = {name: field.text().strip() for name, field in self._inputs.items()}
        parsed: dict[str, float] = {}
        try:
            for name, value in values.items():
                if name in ("asset", "entity", "start", "end"):
                    continue
                parsed[name] = float(value)
        except ValueError:
            self.status_lbl.setText("A coordinate or radius does not read as a number.")
            return
        self.run_btn.setEnabled(False)
        self.status_lbl.setText("Querying the planet…")

        async def runner(progress_cb=None):
            facade = self.gateway.world
            if mode == "nearby":
                return await facade.fetch_nearby(
                    parsed["latitude"], parsed["longitude"], parsed["radius_km"]
                )
            if mode == "bbox":
                return await facade.fetch_bbox(
                    parsed["west"], parsed["south"], parsed["east"], parsed["north"]
                )
            if mode == "track":
                return await facade.fetch_track(values["asset"])
            if mode == "timeline":
                return await facade.fetch_timeline(values["start"], values["end"])
            if mode == "resolve":
                return await facade.resolve_entity(values["entity"])
            return await facade.fetch_rollup()

        self.worker.run_agent_task(
            runner, on_finished=self._on_answer, on_error=self._on_error
        )

    def _on_error(self, message: str) -> None:
        self.run_btn.setEnabled(True)
        self.status_lbl.setText("Query failed.")

    def _on_answer(self, data: object) -> None:
        self.run_btn.setEnabled(True)
        if not isinstance(data, dict):
            self.status_lbl.setText("The answer of arbora could not be read.")
            return
        if data.get("offline") is True:
            self.status_lbl.setText("Arbora does not answer.")
            self.table.setRowCount(0)
            return
        if data.get("refused") is True:
            self.status_lbl.setText(
                f"Refused ({data.get('code')}): {data.get('reason')}"
            )
            self.table.setRowCount(0)
            return
        if "layers" in data:
            self._show_census(data)
            return
        if "node" in data:
            self._show_node(data)
            return
        items = data.get("items") or data.get("fixes") or []
        self._show_items(items)
        if not items:
            self.status_lbl.setText("Nothing is known there.")

    def _show_items(self, items: list) -> None:
        self.table.setColumnCount(len(_ITEM_COLUMNS))
        self.table.setHorizontalHeaderLabels(list(_ITEM_COLUMNS))
        self.table.setRowCount(len(items))
        for row, item in enumerate(items):
            if not isinstance(item, dict):
                continue
            lat = item.get("geoLatitude")
            lon = item.get("geoLongitude")
            coords = (
                f"{lat:.4f},{lon:.4f}"
                if isinstance(lat, (int, float)) and isinstance(lon, (int, float))
                else "no place"
            )
            values = (
                str(item.get("id", "?")),
                str(item.get("class", "?")),
                coords,
                str(item.get("observedAt") or "no time"),
                str(item.get("estimateKind") or "not known"),
            )
            for column, value in enumerate(values):
                self.table.setItem(row, column, QTableWidgetItem(value))
        self.status_lbl.setText(f"{len(items)} found.")

    def _show_census(self, data: dict) -> None:
        layers = data.get("layers") or []
        self.table.setColumnCount(len(_CENSUS_COLUMNS))
        self.table.setHorizontalHeaderLabels(list(_CENSUS_COLUMNS))
        self.table.setRowCount(len(layers))
        for row, layer in enumerate(layers):
            if not isinstance(layer, dict):
                continue
            kinds = layer.get("estimate_kinds") or {}
            rendered = ", ".join(
                f"{kind}: {count}"
                for kind, count in kinds.items()
                if isinstance(count, (int, float)) and count > 0
            )
            values = (
                str(layer.get("class", "?")),
                str(layer.get("count", 0)),
                rendered or "—",
            )
            for column, value in enumerate(values):
                self.table.setItem(row, column, QTableWidgetItem(value))
        self.status_lbl.setText(
            f"{data.get('classes_total', len(layers))} kinds of things are known."
        )

    def _show_node(self, data: dict) -> None:
        node = data.get("node") or {}
        self.table.setColumnCount(len(_ITEM_COLUMNS))
        self.table.setHorizontalHeaderLabels(list(_ITEM_COLUMNS))
        self.table.setRowCount(1)
        provenance = node.get("provenance") or {}
        values = (
            str(node.get("id", data.get("entity", "?"))),
            str(node.get("class", "?")),
            f"provenance: {provenance.get('source', '?')}",
            "—",
            "—",
        )
        for column, value in enumerate(values):
            self.table.setItem(0, column, QTableWidgetItem(value))
        self.status_lbl.setText(f"Resolved {data.get('entity', '?')}.")
