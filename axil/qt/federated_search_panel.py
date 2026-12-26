#!/usr/bin/env python3
"""CONCEPT:GB-GBOT.cockpit.federated-search-cockpit
Federated search cockpit: one question over the graph and admitted sources.

The rows come from ``query.nl`` and the source list from
``federation.sources.list``; both run off the UI thread.
"""

from PySide6.QtWidgets import (
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from axil.qt.colors import (
    ACCENT_PRIMARY,
    BG_PRIMARY,
    BORDER_COLOR,
    BUTTON_TEXT,
    TEXT_MUTED,
)
from axil.services.gateway_client import GatewayClient


class FederatedSearchPanel(QWidget):
    """Search across every registered external graph in one query."""

    def __init__(self, worker, parent=None):
        super().__init__(parent)
        self.worker = worker
        self.gateway = GatewayClient()
        self.initialize_ui()

    def initialize_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(14)

        title = QLabel("🌐 Federated Search")
        title.setStyleSheet(
            f"font-size: 20px; font-weight: bold; color: {ACCENT_PRIMARY}; margin-bottom: 5px;"
        )
        layout.addWidget(title)

        subtitle = QLabel(
            "Ask one question over the graph and every admitted connected source."
        )
        subtitle.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 12px;")
        subtitle.setWordWrap(True)
        layout.addWidget(subtitle)

        # --- Query row --------------------------------------------------- #
        input_row = QHBoxLayout()
        self.query_input = QLineEdit()
        self.query_input.setPlaceholderText(
            "e.g. payments service reliability incidents"
        )
        self.query_input.setStyleSheet(
            f"background-color: {BG_PRIMARY}; border: 1px solid {BORDER_COLOR}; "
            "border-radius: 6px; padding: 10px; font-size: 12px;"
        )
        self.query_input.returnPressed.connect(self.run_search)
        input_row.addWidget(self.query_input, 1)

        self.top_k = QSpinBox()
        self.top_k.setRange(1, 100)
        self.top_k.setValue(10)
        self.top_k.setToolTip("Max results (top_k)")
        self.top_k.setStyleSheet(
            f"background-color: {BG_PRIMARY}; border: 1px solid {BORDER_COLOR}; border-radius: 6px; padding: 8px;"
        )
        input_row.addWidget(self.top_k)

        self.btn_search = QPushButton("Search")
        self.btn_search.setStyleSheet(
            f"background-color: {ACCENT_PRIMARY}; color: {BUTTON_TEXT}; font-weight: bold; padding: 10px 16px; border-radius: 6px;"
        )
        self.btn_search.clicked.connect(self.run_search)
        input_row.addWidget(self.btn_search)
        layout.addLayout(input_row)

        self.refs_input = QLineEdit()
        self.refs_input.setPlaceholderText(
            "Optional: comma-separated external graph reference ids (empty ⇒ all)"
        )
        self.refs_input.setStyleSheet(
            f"background-color: {BG_PRIMARY}; border: 1px solid {BORDER_COLOR}; "
            "border-radius: 6px; padding: 8px; font-size: 11px;"
        )
        layout.addWidget(self.refs_input)
        # The query takes no source filter and returns no score.
        self.refs_input.setVisible(False)

        self.status_lbl = QLabel("Ready.")
        self.status_lbl.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 12px;")
        layout.addWidget(self.status_lbl)

        # --- Results table ----------------------------------------------- #
        self.results_table = QTableWidget(0, 3)
        self.results_table.setHorizontalHeaderLabels(["Source", "Result", "Score"])
        self.results_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)  # type: ignore[attr-defined]
        self.results_table.verticalHeader().setVisible(False)
        self.results_table.setStyleSheet(
            f"background-color: {BG_PRIMARY}; border: 1px solid {BORDER_COLOR}; border-radius: 6px;"
        )
        self.results_table.setColumnHidden(2, True)
        layout.addWidget(self.results_table, 1)

    # --- Data flow ------------------------------------------------------- #

    def run_search(self):
        query = self.query_input.text().strip()
        if not query:
            return
        self.btn_search.setEnabled(False)
        self.status_lbl.setText("Searching across registered graphs…")
        top_k = self.top_k.value()

        async def runner(progress_cb=None):
            return await self.gateway.federated_search(query, top_k=top_k)

        self.worker.run_agent_task(
            runner, on_finished=self._on_results, on_error=self._on_error
        )

    def _on_error(self, message: str):
        self.btn_search.setEnabled(True)
        self.status_lbl.setText(f"❌ Search failed: {message}")

    def _on_results(self, data: dict):
        self.btn_search.setEnabled(True)
        if data.get("error"):
            self._on_error(str(data["error"]))
            return
        source = ", ".join(str(s.get("connector")) for s in data["sources"])
        rows = data["rows"]
        self.status_lbl.setText(self._status_text(data))
        self.results_table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            self.results_table.setItem(r, 0, QTableWidgetItem(source or "graph"))
            self.results_table.setItem(r, 1, QTableWidgetItem(self._row_text(row)))

    @staticmethod
    def _row_text(row) -> str:
        if isinstance(row, dict):
            return ", ".join(f"{key}={value}" for key, value in row.items())
        if isinstance(row, list):
            return ", ".join(str(value) for value in row)
        return str(row)

    @staticmethod
    def _status_text(data: dict) -> str:
        text = f"{len(data['rows'])} result(s)."
        if data.get("registered_error"):
            return f"{text} Source list: {data['registered_error']}"
        names = [
            str(s.get("name") or s.get("source_id"))
            for s in data.get("registered") or []
        ]
        return f"{text} Registered sources: {', '.join(names) or 'none'}"
