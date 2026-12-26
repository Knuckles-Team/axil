#!/usr/bin/env python3
"""CONCEPT:MERISTEM-ECO.mcp.usage-cost-observability-surface — Usage & Cost Cockpit.

Usage totals and cost by model (``usage.read``), the count of indexed sessions
(``sessions.browse``) and the skill ranking (``skills.rank``). The heatmap, the
top sessions and the trace links stay hidden until Arbora serves them.
"""

from __future__ import annotations

from typing import Any

from PySide6.QtWidgets import (
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from axil.qt.colors import (
    ACCENT_PRIMARY,
    BG_PRIMARY,
    BORDER_COLOR,
    TEXT_MAIN,
    TEXT_MUTED,
)
from axil.services.gateway_client import GatewayClient


def _cost(rows: list) -> str:
    """The measured cost per currency; a dash when the engine measured none."""
    totals: dict[str, int] = {}
    for row in rows:
        if row.get("cost_micro") is not None:
            currency = str(row.get("currency") or "")
            totals[currency] = totals.get(currency, 0) + int(row["cost_micro"])
    return (
        " + ".join(
            f"{micro / 1_000_000:.2f} {currency}".strip()
            for currency, micro in sorted(totals.items())
        )
        or "—"
    )


def _fmt_num(n) -> str:
    n = int(n or 0)
    return f"{n / 1000:.1f}k" if n >= 1000 else str(n)


def _metric_card(title: str, value: str, color: str = ACCENT_PRIMARY) -> QWidget:
    """A compact KPI card (mirrors telemetry_dashboard.create_metric_card)."""
    card = QWidget()
    card.setStyleSheet(
        f"background-color: {BG_PRIMARY}; border: 1px solid {BORDER_COLOR}; "
        "border-radius: 8px;"
    )
    lay = QVBoxLayout(card)
    lay.setContentsMargins(14, 10, 14, 10)
    val = QLabel(value)
    val.setObjectName("value")
    val.setStyleSheet(f"font-size: 22px; font-weight: bold; color: {color};")
    cap = QLabel(title)
    cap.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 11px;")
    lay.addWidget(val)
    lay.addWidget(cap)
    return card


class UsageCockpitPanel(QWidget):
    """Operator view of usage, cost, and call metrics across all agents."""

    def __init__(self, worker: Any, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.worker = worker
        self.gateway = GatewayClient()
        self._cards: dict[str, QLabel] = {}
        self.initialize_ui()
        self.refresh()

    def initialize_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(14)

        title = QLabel("💰 Usage & Cost")
        title.setStyleSheet(
            f"font-size: 20px; font-weight: bold; color: {ACCENT_PRIMARY}; margin-bottom: 5px;"
        )
        layout.addWidget(title)

        subtitle = QLabel("Token usage, cost and skill quality across your agents.")
        subtitle.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 12px;")
        subtitle.setWordWrap(True)
        layout.addWidget(subtitle)

        header_row = QHBoxLayout()
        self.status_lbl = QLabel("Loading usage…")
        self.status_lbl.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 12px;")
        header_row.addWidget(self.status_lbl)
        header_row.addStretch()
        self.btn_refresh = QPushButton("🔄 Refresh")
        self.btn_refresh.clicked.connect(self.refresh)
        header_row.addWidget(self.btn_refresh)
        layout.addLayout(header_row)

        # --- KPI cards --------------------------------------------------- #
        kpi_row = QGridLayout()
        for col, (key, label) in enumerate(
            [
                ("cost", "Total cost"),
                ("tokens", "Tokens (in/out)"),
                ("cache", "Cache hit"),
                ("sessions", "Sessions"),
            ]
        ):
            card = _metric_card(label, "—")
            self._cards[key] = card.findChild(QLabel, "value")
            kpi_row.addWidget(card, 0, col)
        layout.addLayout(kpi_row)

        # --- Cost by model ----------------------------------------------- #
        layout.addWidget(self._section("Cost by model"))
        self.model_table = self._make_table(["Model", "Calls", "Tokens", "Cost"])
        layout.addWidget(self.model_table)

        # --- Tool / skill / db calls ------------------------------------- #
        layout.addWidget(self._section("Skills, last 30 days"))
        self.tool_table = self._make_table(
            ["Skill", "Invocations", "Eval runs", "Quality"]
        )
        layout.addWidget(self.tool_table)

        # No operation serves the next three (AXIL-CLIENT-R050).
        heat_title = self._section("Activity (day × hour)")
        layout.addWidget(heat_title)
        self.heatmap = QLabel("")
        layout.addWidget(self.heatmap)
        session_title = self._section("Top sessions by cost")
        layout.addWidget(session_title)
        self.session_table = self._make_table(
            ["Project", "Agent", "Msgs", "Cost", "Grade"]
        )
        layout.addWidget(self.session_table)
        self.traces_lbl = QLabel("")
        layout.addWidget(self.traces_lbl)
        for widget in (
            heat_title,
            self.heatmap,
            session_title,
            self.session_table,
            self.traces_lbl,
        ):
            widget.setVisible(False)

    def _section(self, text: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setStyleSheet(f"font-size: 14px; font-weight: bold; color: {TEXT_MAIN};")
        return lbl

    def _make_table(self, headers: list[str]) -> QTableWidget:
        table = QTableWidget(0, len(headers))
        table.setHorizontalHeaderLabels(headers)
        table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)  # type: ignore[attr-defined]  # PySide6 QHeaderView.Stretch enum (incomplete stubs)
        table.setStyleSheet(
            f"background-color: {BG_PRIMARY}; border: 1px solid {BORDER_COLOR}; "
            "border-radius: 6px;"
        )
        table.verticalHeader().setVisible(False)
        return table

    # --- Data flow ------------------------------------------------------- #

    def refresh(self):
        """Fetch all usage data off the UI thread, then repaint."""
        self.status_lbl.setText("Refreshing…")

        async def fetch():
            return {
                "rollup": await self.gateway.fetch_usage_rollup(),
                "sessions": await self.gateway.fetch_usage_sessions(),
                "skills": await self.gateway.fetch_skill_ranking(),
            }

        self.worker.run_agent_task(
            fetch, on_finished=self._on_loaded, on_error=self._on_error
        )

    def _on_error(self, message: str):
        self.status_lbl.setText(f"❌ {message}")

    def _on_loaded(self, data: dict):
        rollup = data.get("rollup") or {}
        sessions = data.get("sessions") or {}
        skills = data.get("skills") or {}
        groups = rollup.get("groups") or []

        def total(field: str) -> int:
            return sum(int(group.get(field) or 0) for group in groups)

        cost = _cost(groups)
        tokens_in, cached = total("tokens_in"), total("tokens_cached")
        self._cards["cost"].setText(cost)
        self._cards["tokens"].setText(
            f"{_fmt_num(tokens_in)}/{_fmt_num(total('tokens_out'))}"
        )
        self._cards["cache"].setText(
            f"{round(100 * cached / tokens_in)}%" if tokens_in else "—"
        )
        indexed = sessions.get("indexed")
        self._cards["sessions"].setText("—" if indexed is None else _fmt_num(indexed))
        self._fill_models(groups)
        self._fill_skills(skills.get("skills") or [])
        faults = [p["error"] for p in (rollup, sessions, skills) if p.get("error")]
        summary = f"{total('calls')} calls · {cost} total"
        self.status_lbl.setText(" · ".join(faults or [summary]))

    def _fill_models(self, rows: list):
        self.model_table.setRowCount(len(rows[:20]))
        for r, row in enumerate(rows[:20]):
            tokens = (row.get("tokens_in") or 0) + (row.get("tokens_out") or 0)
            for c, val in enumerate(
                [
                    str(row.get("key", "?")),
                    str(row.get("calls", 0)),
                    _fmt_num(tokens),
                    _cost([row]),
                ]
            ):
                self.model_table.setItem(r, c, QTableWidgetItem(val))

    def _fill_skills(self, rows: list):
        self.tool_table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            for c, val in enumerate(
                [
                    str(row.get("skill_ref", "?")),
                    str(row.get("invocations", 0)),
                    str(row.get("eval_runs", 0)),
                    f"{row.get('quality_ppm', 0) / 10_000:.1f}%",
                ]
            ):
                self.tool_table.setItem(r, c, QTableWidgetItem(val))
