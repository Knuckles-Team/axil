#!/usr/bin/env python3
"""CONCEPT:MERISTEM-GBOT.cockpit.concept-6 — Fleet Supervisory Cockpit.

Connector health (``fleet.status``), the person's own agent tasks
(``agents.tasks.list``) and the approval inbox (``approvals.*``). Calls run off
the UI thread through the :class:`AgentBridgeWorker`.
"""

from __future__ import annotations

from typing import Any

from PySide6.QtWidgets import (
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from axil.qt.approval_dialog import ApprovalDialog
from axil.qt.colors import (
    ACCENT_PRIMARY,
    BG_PRIMARY,
    BORDER_COLOR,
    TEXT_MAIN,
    TEXT_MUTED,
)
from axil.qt.view_head import view_head
from axil.qt.words import counted, readable, state_words
from axil.services.gateway_client import GatewayClient


class FleetCockpitPanel(QWidget):
    """Connector health, agent tasks and pending approvals."""

    def __init__(
        self,
        worker: Any,
        parent: QWidget | None = None,
        *,
        gateway: GatewayClient | None = None,
    ) -> None:
        super().__init__(parent)
        self.worker = worker
        self.gateway = gateway if gateway is not None else GatewayClient()
        self.initialize_ui()
        self.refresh()

    def initialize_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)

        layout.addWidget(view_head("fleet"))

        header_row = QHBoxLayout()
        self.status_lbl = QLabel("Loading fleet state…")
        self.status_lbl.setObjectName("ViewStatus")
        header_row.addWidget(self.status_lbl)
        header_row.addStretch()
        self.btn_refresh = QPushButton("Refresh")
        self.btn_refresh.clicked.connect(self.refresh)
        header_row.addWidget(self.btn_refresh)
        layout.addLayout(header_row)

        self.fleet_table = self._section(
            layout, "Connectors", ["Connector", "State", "Wanted"]
        )
        self.task_table = self._section(
            layout, "Your agent tasks", ["Agent", "Task", "State", "Step"]
        )
        self.appr_table = self._section(
            layout, "Pending approvals", ["Number", "What", "Asked by", "Decision"]
        )
        head = self.appr_table.horizontalHeader()
        head.setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)
        self.appr_table.setColumnWidth(3, 120)

    def _section(
        self, layout: QVBoxLayout, title: str, headers: list[str]
    ) -> QTableWidget:
        heading = QLabel(title)
        heading.setObjectName("ViewSection")
        layout.addWidget(heading)
        table = QTableWidget(0, len(headers))
        table.setHorizontalHeaderLabels(headers)
        readable(table, 1)
        layout.addWidget(table)
        return table

    # --- Data flow ------------------------------------------------------- #

    def refresh(self):
        """Fetch health, tasks and approvals off the UI thread, then repaint."""
        self.status_lbl.setText("Refreshing…")

        async def fetch():
            return {
                "fleet": await self.gateway.fetch_fleet_status(),
                "tasks": await self.gateway.fetch_agent_tasks(),
                "approvals": await self.gateway.fetch_fleet_approvals(),
            }

        self.worker.run_agent_task(
            fetch, on_finished=self._on_loaded, on_error=self._on_error
        )

    def _on_error(self, message: str):
        self.status_lbl.setText(f"{message}")

    @staticmethod
    def _fill(table: QTableWidget, rows: list) -> None:
        table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            for c, value in enumerate(row):
                table.setItem(r, c, QTableWidgetItem(str(value)))

    def _on_loaded(self, data: dict):
        fleet, tasks = data.get("fleet") or {}, data.get("tasks") or {}
        approvals = data.get("approvals") or {}
        children = fleet.get("children") or {}
        self._fill(
            self.fleet_table,
            [
                (
                    child.get("title") or name,
                    state_words(child.get("state")),
                    state_words(child.get("desired_status")),
                )
                for name, child in sorted(children.items())
            ],
        )
        self._fill(
            self.task_table,
            [
                (
                    t.get("agent_id"),
                    t.get("task_id"),
                    state_words(t.get("state")),
                    t.get("step") or "",
                )
                for t in tasks.get("items") or []
            ],
        )
        pending = approvals.get("items") or []
        self._render_approvals(pending)
        faults = [p["error"] for p in (fleet, tasks, approvals) if p.get("error")]
        summary = "{}, {}".format(
            counted(len(children), "connector", "connectors"),
            counted(len(pending), "approval waits", "approvals wait"),
        )
        self.status_lbl.setText(" ".join(dict.fromkeys(faults)) or summary)

    def _render_approvals(self, approvals: list):
        self.appr_table.setRowCount(len(approvals))
        for r, appr in enumerate(approvals):
            approval_id = str(appr.get("approval_id"))
            asked = appr.get("asked_by") or {}
            for c, value in enumerate(
                [
                    approval_id,
                    appr.get("action_class") or appr.get("op"),
                    asked.get("id") or appr.get("proposer"),
                ]
            ):
                self.appr_table.setItem(r, c, QTableWidgetItem(str(value)))
            button = QPushButton("Review")
            button.clicked.connect(
                lambda _checked=False, aid=approval_id: self._review(aid)
            )
            self.appr_table.setCellWidget(r, 3, button)

    def _review(self, approval_id: str):
        """Read the whole item before any button to decide exists."""
        self.status_lbl.setText(f"Reading {approval_id}…")

        async def read():
            return await self.gateway.fetch_approval(approval_id)

        self.worker.run_agent_task(
            read, on_finished=self._open_item, on_error=self._on_error
        )

    def _open_item(self, answer: dict):
        if answer.get("error"):
            self._on_error(str(answer["error"]))
            return
        dialog = ApprovalDialog(answer["item"], self)
        if dialog.exec() and dialog.decision:
            self._decide(
                str(answer["item"].get("approval_id")),
                dialog.decision,
                str(answer["item"].get("plan_digest")),
                dialog.reason.text().strip(),
            )
        dialog.deleteLater()

    def _decide(self, approval_id: str, decision: str, digest: str, reason: str):
        self.status_lbl.setText(f"Sending your decision on {approval_id}…")

        async def send():
            return await self.gateway.decide_approval(
                approval_id, decision, digest, reason
            )

        def done(answer: dict):
            if answer.get("error"):
                self._on_error(str(answer["error"]))
            else:
                self.refresh()

        self.worker.run_agent_task(send, on_finished=done, on_error=self._on_error)
