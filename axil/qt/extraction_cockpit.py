#!/usr/bin/env python3
"""Document to knowledge-graph extraction cockpit.

The person gives a URL; the panel queues a fact extraction job and shows its
state. The graph and fact card widgets stay hidden until Arbora serves the
facts of a job.
"""

from __future__ import annotations

import json
from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QSplitter,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from axil.qt.colors import (
    ACCENT_DANGER,
    ACCENT_INFO,
    ACCENT_PRIMARY,
    ACCENT_SUCCESS,
    TEXT_MAIN,
    TEXT_MUTED,
)
from axil.qt.force_graph import ForceGraphWidget


class ExtractionCockpitPanel(QWidget):
    """Live document→KG extraction with a force-directed graph + edge cards."""

    def __init__(
        self, worker: Any, gateway: Any = None, parent: QWidget | None = None
    ) -> None:
        super().__init__(parent)
        self.worker = worker
        # the gateway facade (injectable for tests); lazy default
        self._gateway = gateway
        self._job_id: str | None = None
        self._kept = 0
        self._dupes = 0
        self.initialize_ui()

    @property
    def gateway(self):
        if self._gateway is None:
            from axil.services.gateway_client import GatewayClient

            self._gateway = GatewayClient()
        return self._gateway

    def initialize_ui(self):
        """Lay out the text field, the actions and the result table."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        title = QLabel("🧬 Knowledge Graph Extraction")
        title.setStyleSheet(
            f"font-size: 20px; font-weight: bold; color: {ACCENT_PRIMARY};"
        )
        layout.addWidget(title)

        # input row
        self.text_input = QPlainTextEdit()
        self.text_input.setPlaceholderText("Paste document text…")
        self.text_input.setMaximumHeight(90)
        layout.addWidget(self.text_input)

        url_row = QHBoxLayout()
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("URL to extract facts from")
        url_row.addWidget(self.url_input)
        self.btn_extract = QPushButton("Extract")
        self.btn_extract.clicked.connect(self.run_extraction)
        url_row.addWidget(self.btn_extract)
        self.btn_export = QPushButton("JSONL")
        self.btn_export.setEnabled(False)
        url_row.addWidget(self.btn_export)
        layout.addLayout(url_row)

        self.status_lbl = QLabel("idle")
        self.status_lbl.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 12px;")
        layout.addWidget(self.status_lbl)

        # graph + edge card
        splitter = QSplitter(Qt.Horizontal)
        self.graph = ForceGraphWidget()
        self.graph.edge_selected.connect(self.show_fact_card)
        splitter.addWidget(self.graph)

        self.card = QTextEdit()
        self.card.setReadOnly(True)
        self.card.setMaximumWidth(320)
        self.card.setHtml(
            f"<p style='color:{TEXT_MUTED};'>Hover or click an edge to see its fact.</p>"
        )
        splitter.addWidget(self.card)
        splitter.setSizes([700, 320])
        layout.addWidget(splitter, 1)
        # Arbora takes a URL and reports the job state. It serves no pasted
        # text, live facts or JSONL (AXIL-CLIENT-R050).
        for widget in (self.text_input, splitter, self.btn_export):
            widget.setVisible(False)

    # ------------------------------------------------------------------ #
    # actions
    # ------------------------------------------------------------------ #

    def run_extraction(self):
        url = self.url_input.text().strip()
        if not url:
            self.status_lbl.setText("enter a URL first")
            return
        self.btn_extract.setEnabled(False)
        self.btn_extract.setText("Extracting…")
        self.status_lbl.setText("submitting…")

        async def runner(progress_cb=None):
            return await self.gateway.submit_extraction(url, progress_cb=progress_cb)

        self.worker.run_agent_task(
            runner,
            on_finished=self._on_done,
            on_error=self._on_error,
            on_progress=self.status_lbl.setText,
        )

    def _on_event(self, raw: str):
        """Render one streamed event live (runs on the UI thread via signal)."""
        try:
            ev = json.loads(raw)
        except (json.JSONDecodeError, TypeError):
            return
        etype = ev.get("type")
        if etype == "fact":
            fact = ev.get("fact", {})
            if ev.get("is_duplicate"):
                self._dupes += 1
            else:
                self._kept += 1
                self.graph.add_fact(fact)
            self.status_lbl.setText(
                f"streaming… {self._kept} facts"
                + (f" (+{self._dupes} dup)" if self._dupes else "")
            )
        elif etype == "round_start":
            self.status_lbl.setText(f"round {ev.get('round')}…")
        elif etype == "job_done":
            self.status_lbl.setText("done")

    def _on_done(self, result: dict):
        self.btn_extract.setEnabled(True)
        self.btn_extract.setText("Extract")
        if result.get("error"):
            self.status_lbl.setText(str(result["error"]))
            return
        self._job_id = result.get("job_id")
        text = f"job {self._job_id}: {result.get('state')}"
        if result.get("reason"):
            text += f" ({result['reason']})"
        self.status_lbl.setText(text)

    def _on_error(self, err: str):
        self.btn_extract.setEnabled(True)
        self.btn_extract.setText("Extract")
        self.status_lbl.setText(f"failed: {err}")

    def show_fact_card(self, fact: dict):
        """Render the clicked edge's fact as a card."""
        tags = " ".join(
            f"<span style='color:{ACCENT_INFO};'>#{t}</span>"
            for t in (fact.get("tags") or [])
        )
        dup = (
            f"<span style='color:{ACCENT_DANGER};'>[duplicate]</span>"
            if fact.get("is_duplicate")
            else ""
        )
        html = (
            f"<h3 style='color:{TEXT_MAIN};'>{_esc(fact.get('title') or '')}</h3>"
            f"<p style='font-family:monospace;'>"
            f"<span style='color:{ACCENT_INFO};'>{_esc(fact.get('subject', ''))}</span> → "
            f"<span style='color:{ACCENT_PRIMARY};'>{_esc(fact.get('predicate', ''))}</span> → "
            f"<span style='color:{ACCENT_SUCCESS};'>{_esc(fact.get('object', ''))}</span></p>"
            f"<p style='color:{TEXT_MUTED};'>{_esc(fact.get('description', ''))}</p>"
            f"<p>conf {fact.get('confidence', '–')}% {dup}</p>"
            f"<p>{tags}</p>"
        )
        if fact.get("evidence_span"):
            html += f"<blockquote style='color:{TEXT_MUTED};'>“{_esc(fact['evidence_span'])}”</blockquote>"
        if fact.get("source_file"):
            html += f"<p style='color:{TEXT_MUTED};'>📄 {_esc(fact['source_file'])}</p>"
        self.card.setHtml(html)


def _esc(s) -> str:
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
