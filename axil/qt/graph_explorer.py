#!/usr/bin/env python3

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from axil.qt.colors import (
    ACCENT_PRIMARY,
    BG_PRIMARY,
    BG_SECONDARY,
    BORDER_COLOR,
    BUTTON_TEXT,
    TEXT_MAIN,
    TEXT_MUTED,
)


class GraphExplorerPanel(QWidget):
    """Visual panel for running UQL queries and visualizing the Epistemic Graph."""

    def __init__(self, worker, parent=None):
        super().__init__(parent)
        self.worker = worker

        self.initialize_ui()

    def initialize_ui(self):
        """Build the query panel layout (GBOT-6.0 cockpit views)."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)

        # Header Title
        title_lbl = QLabel("🌌 Epistemic Graph Explorer")
        title_lbl.setStyleSheet(
            f"font-size: 20px; font-weight: bold; color: {ACCENT_PRIMARY}; margin-bottom: 5px;"
        )
        layout.addWidget(title_lbl)

        subtitle_lbl = QLabel("Run read-only UQL queries over the Knowledge Graph.")
        subtitle_lbl.setStyleSheet(
            f"color: {TEXT_MUTED}; font-size: 12px; margin-bottom: 10px;"
        )
        layout.addWidget(subtitle_lbl)

        # Central Splitter (Query Console & Tabular Grid vs Graph Visualizer)
        main_splitter = QSplitter(Qt.Vertical)
        layout.addWidget(main_splitter)

        # ── Top Section: Editor Console and Results Table ──
        top_widget = QWidget()
        top_layout = QVBoxLayout(top_widget)
        top_layout.setContentsMargins(0, 0, 0, 0)
        top_layout.setSpacing(10)

        # Query input row
        input_row = QHBoxLayout()
        self.query_input = QLineEdit()
        self.query_input.setPlaceholderText("MATCH (:Agent) |> LIMIT 10")
        self.query_input.setStyleSheet(
            f"background-color: {BG_PRIMARY}; border: 1px solid {BORDER_COLOR}; border-radius: 6px; padding: 10px; font-family: monospace; font-size: 12px;"
        )
        self.query_input.returnPressed.connect(self.run_query)
        input_row.addWidget(self.query_input)

        self.btn_run = QPushButton("Run Query")
        self.btn_run.setStyleSheet(
            f"background-color: {ACCENT_PRIMARY}; color: {BUTTON_TEXT}; font-weight: bold; padding: 10px 16px; border-radius: 6px;"
        )
        self.btn_run.clicked.connect(self.run_query)
        input_row.addWidget(self.btn_run)
        top_layout.addLayout(input_row)

        # Results table view
        self.results_table = QTableWidget()
        self.results_table.setColumnCount(3)
        self.results_table.setHorizontalHeaderLabels(
            ["Source Entity (Agent)", "Relationship", "Target Entity (Task/State)"]
        )
        self.results_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.results_table.setStyleSheet(
            f"QTableWidget {{ background-color: {BG_PRIMARY}; border: 1px solid {BORDER_COLOR}; border-radius: 6px; color: {TEXT_MAIN}; }}"
            f"QHeaderView::section {{ background-color: {BG_SECONDARY}; color: {TEXT_MUTED}; font-weight: bold; border: none; padding: 8px; }}"
        )
        self.results_table.setRowCount(0)
        top_layout.addWidget(self.results_table)

        main_splitter.addWidget(top_widget)

        # ── Bottom Section: Active Visual Graph Display ──
        bottom_widget = QWidget()
        bottom_layout = QVBoxLayout(bottom_widget)
        bottom_layout.setContentsMargins(0, 0, 0, 0)
        bottom_layout.setSpacing(8)

        bottom_layout.addWidget(QLabel("Result:"))

        self.graph_viewport = QTextEdit()
        self.graph_viewport.setReadOnly(True)
        self.graph_viewport.setStyleSheet(
            f"background-color: {BG_PRIMARY}; font-family: monospace; font-size: 12px; padding: 15px; border-radius: 6px; border: 1px solid {BORDER_COLOR};"
        )
        self.display_default_topology()
        bottom_layout.addWidget(self.graph_viewport)

        main_splitter.addWidget(bottom_widget)

        main_splitter.setSizes([320, 320])

    def display_default_topology(self):
        """Say what the map will show."""
        self.graph_viewport.setPlainText("Run a query to see its rows.")

    def run_query(self):
        """Run the entered UQL text on the worker and render its rows or the refusal (GBOT-6.0)."""
        query_text = self.query_input.text().strip()
        if not query_text:
            return

        self.btn_run.setEnabled(False)
        self.btn_run.setText("Traversing Graph...")

        async def query_runner():
            from axil.services.backend_adapter import backend

            return {"rows": await backend.run_graph_query(query_text)}

        def on_done(answer):
            self.btn_run.setEnabled(True)
            self.btn_run.setText("Run Query")
            self._show_rows(answer.get("rows") or [])

        def on_fail(err):
            self.btn_run.setEnabled(True)
            self.btn_run.setText("Run Query")
            self.results_table.setRowCount(0)
            self.graph_viewport.setPlainText(f"Query failed: {err}")

        self.worker.run_agent_task(query_runner, on_finished=on_done, on_error=on_fail)

    def _show_rows(self, rows: list) -> None:
        """One table row per served row; columns are the served keys."""
        keys: list[str] = []
        for row in rows:
            if isinstance(row, dict):
                keys.extend(key for key in row if key not in keys)
        if keys:
            table = [[row.get(k, "") for k in keys] for row in rows]
        else:
            table = [r if isinstance(r, list) else [r] for r in rows]
            keys = [f"col{i}" for i in range(max(map(len, table), default=1))]
        self.results_table.setColumnCount(len(keys))
        self.results_table.setHorizontalHeaderLabels([str(k) for k in keys])
        self.results_table.setRowCount(len(table))
        for r, row in enumerate(table):
            for c, value in enumerate(row):
                self.results_table.setItem(r, c, QTableWidgetItem(str(value)))
        self.graph_viewport.setPlainText(f"{len(table)} row(s).")
