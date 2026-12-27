"""Run harness surface tests (AXIL-CLIENT-R019.1 to R019.6)."""

from __future__ import annotations

import importlib
from datetime import UTC, datetime, timedelta, timezone
from typing import Any

import httpx
import pytest
from PySide6.QtWidgets import QLabel, QLineEdit, QPushButton

# The package's __init__ re-exports a function named `axil`, which shadows
# the submodule in `import ... as` bindings; resolve the module object directly.
axil_module = importlib.import_module("axil.axil")
from axil.axil import Axil
from axil.qt.run_view import RunViewPanel
from axil.qt.views import place_of
from tests.served import Served, SyncWorker, client_for, ok, refused


class _StubRunFacade:
    """A run facade whose served outcomes are fixed by the test."""

    def __init__(self, summary: Any, metrics: Any) -> None:
        self.summary = summary
        self.metrics = metrics
        self.summary_calls: list[str] = []
        self.metrics_calls: list[str] = []

    async def fetch_run_summary(self, run_id: str) -> dict:
        self.summary_calls.append(run_id)
        return self.summary

    async def fetch_run_metrics(self) -> dict:
        self.metrics_calls.append("")
        return self.metrics


class _StubGateway:
    def __init__(self, run: _StubRunFacade) -> None:
        self.run = run


def _plan_snapshot(
    run_id: str,
    revision: int = 2,
    *,
    expires_in_seconds: int = 300,
    items: list | None = None,
) -> dict:
    now = datetime.now(UTC)
    return {
        "run_id": run_id,
        "revision": revision,
        "observed_at": now.isoformat(),
        "expires_at": (now + timedelta(seconds=expires_in_seconds)).isoformat(),
        "items": (
            items
            if items is not None
            else [
                {"text": "step one", "status": "done"},
                {"text": "step two", "status": "in_progress"},
                {"text": "step three", "status": "pending"},
            ]
        ),
    }


def _run(**overrides) -> dict:
    base = {
        "run_id": "run-a",
        "availability": "available",
        "status": "completed",
        "usage": {"cost_used": "1.25"},
        "current_plan": {"snapshot": _plan_snapshot("run-a")},
    }
    base.update(overrides)
    return base


def _metrics() -> dict:
    group = {"key": "writer", "value": 0.4, "trace_count": 3}
    return {"availability": "available", "groups": [group]}


def _panel(summary: Any, metrics: Any = None) -> RunViewPanel:
    stub = _StubRunFacade(
        {"result": summary}, {"result": _metrics() if metrics is None else metrics}
    )
    return RunViewPanel(SyncWorker(), gateway=_StubGateway(stub))


@pytest.mark.spec("AXIL-CLIENT-R019.1")
def test_run_read_uses_arbora_operations(qapp) -> None:
    """The selected run renders through the served operations and client."""
    served = Served(
        runs__get=[ok({"value": _run()})], runs__metrics=[ok({"value": _metrics()})]
    )
    panel = RunViewPanel(SyncWorker(), gateway=client_for(served))
    panel.load_run("run-a")

    assert [(op, body) for op, body, _ in served.calls] == [
        ("runs.get", {"run_id": "run-a"}),
        ("runs.metrics", {"query": "cost", "group_by": "agent"}),
    ]
    assert panel._value_labels["termination"].text() == "completed"
    assert panel._value_labels["cost"].text() == "1.25"
    assert panel._value_labels["cost_solved"].text() == "writer: 0.4000 (3 runs)"
    assert panel.lbl_status.text() == "Loaded run run-a"


@pytest.mark.spec("AXIL-CLIENT-R019.2")
@pytest.mark.spec("AXIL-CLIENT-R044")
def test_unserved_rows_are_not_shown(qapp) -> None:
    """A row without a served value is not visible."""
    panel = _panel(_run())
    panel.show()
    labels = panel._value_labels
    for key in ("peak", "budget", "config_ref", "config_policy", "config_action"):
        assert not labels[key].isVisible()
    assert labels["cost"].isVisible()


@pytest.mark.spec("AXIL-CLIENT-R019.3")
def test_cost_and_abstention_shown(qapp) -> None:
    """A measured zero is shown; an abstaining aggregate reads unavailable."""
    panel = _panel(_run(usage={"cost_used": "0"}), {"abstained": True, "groups": []})
    panel.load_run("run-a")
    assert panel._value_labels["cost"].text() == "0"
    assert panel._value_labels["cost_solved"].text() == "unavailable"


@pytest.mark.spec("AXIL-CLIENT-R019.4")
def test_plan_read_only(qapp) -> None:
    """A fresh matching snapshot keeps order, revision, and served statuses."""
    panel = _panel(_run())
    panel.load_run("run-a")
    assert panel._value_labels["plan_revision"].text() == "revision 2"
    rows = [w.text() for w in panel._plan_items.findChildren(QLabel)]
    assert rows == [
        "step one  [done]",
        "step two  [in_progress]",
        "step three  [pending]",
    ]
    assert not panel._plan_items.findChildren(QLineEdit)
    assert not panel._plan_items.findChildren(QPushButton)

    for snapshot in (
        _plan_snapshot("run-a", expires_in_seconds=-1),
        _plan_snapshot("run-other"),
    ):
        stale = _panel(_run(current_plan={"snapshot": snapshot}))
        stale.load_run("run-a")
        assert stale._value_labels["plan_revision"].text() == "unavailable"
        assert not stale._plan_items.findChildren(QLabel)


@pytest.mark.spec("AXIL-CLIENT-R019.6")
def test_run_surface_end_to_end(qapp, qtbot) -> None:
    """Enter the production UI; served fields render, denial clears them."""
    served = Served(
        runs__get=[ok({"value": _run()}), refused(403, "PERMISSION_DENIED")],
        runs__metrics=[ok({"value": _metrics()}), refused(403, "PERMISSION_DENIED")],
    )
    bot = Axil()
    bot.gateway.operations.transport = served.transport
    try:
        bot.switch_view(place_of("run"))
        # set dynamically by switch_view (setattr), invisible to mypy
        panel = bot.run_panel  # type: ignore[attr-defined]
        assert isinstance(panel, RunViewPanel)
        assert panel._gateway is bot.gateway

        panel.inp_run_id.setText("run-a")
        panel.btn_load.click()
        qtbot.waitUntil(lambda: "Loaded run" in panel.lbl_status.text(), timeout=5000)
        assert panel._value_labels["cost"].text() == "1.25"

        panel.load_run("run-a")
        qtbot.waitUntil(
            lambda: "Run unavailable" in panel.lbl_status.text(), timeout=5000
        )
        for key in ("termination", "cost", "plan_revision", "cost_solved"):
            assert panel._value_labels[key].text() == "unavailable"
        assert not panel._plan_items.findChildren(QLabel)
    finally:
        bot.leave()
