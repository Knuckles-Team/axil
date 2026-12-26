#!/usr/bin/env python3
"""CONCEPT:GB-GBOT.cockpit.ask-data-nl-query
Ask-Data cockpit: one question in plain words, answered by ``query.nl``.

The panel shows the rows and the sources the engine names. The call runs off
the UI thread through the AgentBridgeWorker.
"""

import html

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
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
    ACCENT_DANGER,
    ACCENT_PRIMARY,
    BG_PRIMARY,
    BORDER_COLOR,
    BUTTON_TEXT,
    TEXT_MAIN,
    TEXT_MUTED,
)
from axil.services.gateway_client import GatewayClient


class DataQueryPanel(QWidget):
    """Ask the Knowledge Graph a data question in natural language."""

    def __init__(self, worker, parent=None):
        super().__init__(parent)
        self.worker = worker
        self.gateway = GatewayClient()
        self.initialize_ui()

    def initialize_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(14)

        title = QLabel("🔎 Ask Data")
        title.setStyleSheet(
            f"font-size: 20px; font-weight: bold; color: {ACCENT_PRIMARY}; margin-bottom: 5px;"
        )
        layout.addWidget(title)

        subtitle = QLabel(
            "Ask the Knowledge Graph a question in plain English. The engine "
            "plans a read-only query and returns its rows."
        )
        subtitle.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 12px;")
        subtitle.setWordWrap(True)
        layout.addWidget(subtitle)

        # --- Query input row --------------------------------------------- #
        input_row = QHBoxLayout()
        self.mode = QComboBox()
        self.mode.addItems(["Ask Data (multi-step)", "NL → Query (single-shot)"])
        self.mode.setStyleSheet(
            f"background-color: {BG_PRIMARY}; border: 1px solid {BORDER_COLOR}; border-radius: 6px; padding: 8px;"
        )
        input_row.addWidget(self.mode)
        # Only the single question is served (AXIL-CLIENT-R050).
        self.mode.setVisible(False)

        self.question_input = QLineEdit()
        self.question_input.setPlaceholderText(
            "e.g. Which agents executed the most tasks this week?"
        )
        self.question_input.setStyleSheet(
            f"background-color: {BG_PRIMARY}; border: 1px solid {BORDER_COLOR}; "
            "border-radius: 6px; padding: 10px; font-size: 12px;"
        )
        self.question_input.returnPressed.connect(self.run_query)
        input_row.addWidget(self.question_input, 1)

        self.btn_ask = QPushButton("Ask")
        self.btn_ask.setStyleSheet(
            f"background-color: {ACCENT_PRIMARY}; color: {BUTTON_TEXT}; font-weight: bold; padding: 10px 16px; border-radius: 6px;"
        )
        self.btn_ask.clicked.connect(self.run_query)
        input_row.addWidget(self.btn_ask)
        layout.addLayout(input_row)

        self.status_lbl = QLabel("Ready.")
        self.status_lbl.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 12px;")
        layout.addWidget(self.status_lbl)

        # --- Results splitter (answer/query above, rows below) ----------- #
        splitter = QSplitter(Qt.Vertical)  # type: ignore[attr-defined]
        layout.addWidget(splitter, 1)

        self.answer_view = QTextEdit()
        self.answer_view.setReadOnly(True)
        self.answer_view.setStyleSheet(
            f"background-color: {BG_PRIMARY}; border: 1px solid {BORDER_COLOR}; border-radius: 6px; padding: 12px; font-size: 12px;"
        )
        self.answer_view.setHtml(
            f"<span style='color:{TEXT_MUTED};'>The row count and the sources "
            "will appear here.</span>"
        )
        splitter.addWidget(self.answer_view)

        self.rows_table = QTableWidget(0, 0)
        self.rows_table.setStyleSheet(
            f"background-color: {BG_PRIMARY}; border: 1px solid {BORDER_COLOR}; border-radius: 6px;"
        )
        self.rows_table.verticalHeader().setVisible(False)
        splitter.addWidget(self.rows_table)
        splitter.setSizes([260, 300])

    # --- Data flow ------------------------------------------------------- #

    def run_query(self):
        question = self.question_input.text().strip()
        if not question:
            return
        self.btn_ask.setEnabled(False)
        self.status_lbl.setText("Querying the Knowledge Graph…")

        async def runner(progress_cb=None):
            return await self.gateway.nl_query(question)

        self.worker.run_agent_task(
            runner, on_finished=self._on_answer, on_error=self._on_error
        )

    def _on_error(self, message: str):
        self.btn_ask.setEnabled(True)
        self.status_lbl.setText("❌ Query failed.")
        self.answer_view.setHtml(
            f"<span style='color:{ACCENT_DANGER};'>Query failed:<br>"
            f"{html.escape(message)}</span>"
        )

    @staticmethod
    def _build_answer_html(data: dict) -> str:
        lines = [f"{len(data.get('rows') or [])} row(s)"]
        if data.get("native_count") is not None:
            lines.append(
                f"{data['native_count']} from the graph, "
                f"{data.get('virtual_count') or 0} from connected sources"
            )
        names = [str(s.get("connector")) for s in data.get("sources") or []]
        if names:
            lines.append("Sources: " + ", ".join(names))
        return "<br>".join(
            f"<span style='color:{TEXT_MAIN};'>{html.escape(line)}</span>"
            for line in lines
        )

    def _on_answer(self, data: dict):
        self.btn_ask.setEnabled(True)
        if data.get("error"):
            self._on_error(str(data["error"]))
            return
        self.status_lbl.setText("Done.")
        self.answer_view.setHtml(self._build_answer_html(data))
        self._render_rows(data.get("rows") or [])

    def _render_dict_rows(self, rows: list[dict]) -> None:
        columns = list(rows[0].keys())
        self.rows_table.setColumnCount(len(columns))
        self.rows_table.setHorizontalHeaderLabels([str(c) for c in columns])
        self.rows_table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            for c, col in enumerate(columns):
                self.rows_table.setItem(r, c, QTableWidgetItem(str(row.get(col, ""))))

    def _render_positional_rows(self, rows: list) -> None:
        width = max(len(r) for r in rows)
        self.rows_table.setColumnCount(width)
        self.rows_table.setHorizontalHeaderLabels([f"col{i}" for i in range(width)])
        self.rows_table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            for c, val in enumerate(row):
                self.rows_table.setItem(r, c, QTableWidgetItem(str(val)))

    def _render_rows(self, rows: list):
        self.rows_table.clear()
        if not rows:
            self.rows_table.setRowCount(0)
            self.rows_table.setColumnCount(0)
            return
        # Rows may be list[dict] (column-keyed) or list[list] (positional).
        if isinstance(rows[0], dict):
            self._render_dict_rows(rows)
        else:
            self._render_positional_rows(rows)
        self.rows_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)  # type: ignore[attr-defined]
