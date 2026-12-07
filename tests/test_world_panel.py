"""World panel tests (AXIL-CLIENT-R023, R023.2).

The panel renders the served envelope as rows, the census as class rows, and
offline, refusal and empty answers as honest status lines. The worker stands
in for the AgentBridgeWorker: it runs the task and reports, as the real one
does off the UI thread.
"""

from __future__ import annotations

import asyncio
from typing import cast

import pytest

from axil.qt.world_panel import MODE_FIELDS, WorldPanel
from axil.services.gateway_client import GatewayClient


class _RecordingWorker:
    """Stands in for AgentBridgeWorker: runs the task and reports."""

    def __init__(self) -> None:
        self.finished: object = None
        self.errors: str | None = None

    def run_agent_task(self, async_func, on_finished=None, on_error=None, **kwargs):
        try:
            result = asyncio.run(async_func())
        except Exception as exc:  # the worker reports, never raises
            self.errors = str(exc)
            if on_error is not None:
                on_error(str(exc))
            return
        self.finished = result
        if on_finished is not None:
            on_finished(result)


class _WorldFacade:
    def __init__(self, result: object) -> None:
        self.result = result
        self.calls: list[str] = []

    async def fetch_nearby(self, latitude, longitude, radius_km, limit=32):
        self.calls.append("nearby")
        return self.result

    async def fetch_bbox(self, west, south, east, north, limit=32):
        self.calls.append("bbox")
        return self.result

    async def fetch_track(self, asset):
        self.calls.append("track")
        return self.result

    async def fetch_timeline(self, start, end, limit=32):
        self.calls.append("timeline")
        return self.result

    async def fetch_rollup(self):
        self.calls.append("rollup")
        return self.result

    async def resolve_entity(self, entity):
        self.calls.append("resolve")
        return self.result


class _Gateway:
    def __init__(self, result: object) -> None:
        self.world = _WorldFacade(result)


def _cell_text(panel: WorldPanel, row: int, column: int) -> str:
    """The served cell's text; the test fails loudly if a cell is missing."""
    item = panel.table.item(row, column)
    assert item is not None
    return item.text()


NEARBY_ENVELOPE = {
    "version": 1,
    "center": {"latitude": 52.52, "longitude": 13.405},
    "radius_km": 50,
    "items": [
        {
            "id": "fix:one",
            "class": "Fix",
            "geoLatitude": 52.55,
            "geoLongitude": 13.42,
            "observedAt": "2024-12-06T00:00:00+00:00",
            "estimateKind": "observed",
        }
    ],
    "total": 1,
    "truncated": False,
}


@pytest.mark.spec("AXIL-CLIENT-R023.2")
def test_the_panel_renders_the_envelope_and_its_honest_states(qapp) -> None:
    worker = _RecordingWorker()
    gateway = _Gateway(NEARBY_ENVELOPE)
    panel = WorldPanel(worker, gateway=cast(GatewayClient, gateway))

    # The mode combo names the six queries; switching rebuilds the fields.
    assert list(MODE_FIELDS) == [
        panel.mode.itemText(i) for i in range(panel.mode.count())
    ]
    panel.mode.setCurrentText("nearby")
    panel.run_query()
    assert gateway.world.calls == ["nearby"]
    assert panel.table.rowCount() == 1
    assert _cell_text(panel, 0, 0) == "fix:one"
    assert _cell_text(panel, 0, 4) == "observed"
    assert "1 served facts" in panel.status_lbl.text()

    # The census renders as class rows.
    gateway.world.result = {
        "version": 1,
        "layers": [{"class": "Fix", "count": 2, "estimate_kinds": {"observed": 2}}],
        "classes_total": 20,
        "generated_at": "2026-12-06T00:00:00+00:00",
    }
    panel.mode.setCurrentText("layers")
    panel.run_query()
    assert gateway.world.calls[-1] == "rollup"
    assert panel.table.rowCount() == 1
    assert _cell_text(panel, 0, 0) == "Fix"
    assert _cell_text(panel, 0, 2) == "observed: 2"
    assert "20 classes" in panel.status_lbl.text()

    # A refusal shows the served reason; an empty answer says so; an offline
    # gateway says so. None of them invents a row.
    honest = [
        (
            {"refused": True, "code": "NOT_FOUND", "reason": "unknown entity"},
            "unknown entity",
        ),
        (
            {
                "version": 1,
                "center": {"latitude": 0.0, "longitude": 0.0},
                "radius_km": 50,
                "items": [],
                "total": 0,
                "truncated": False,
            },
            "no facts",
        ),
        ({"offline": True, "error_type": "ConnectError"}, "Gateway offline"),
    ]
    panel.mode.setCurrentText("nearby")
    for result, expected in honest:
        gateway.world.result = result
        panel.run_query()
        assert expected in panel.status_lbl.text()
        assert panel.table.rowCount() == 0
