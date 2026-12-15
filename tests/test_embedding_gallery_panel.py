"""Embedding gallery panel tests (AXIL-CLIENT-R025, R025.3).

The panel renders the served page as one cell per placed item, states
the unplaced count by count, zooms within its bounded range, reveals the
item detail on hover and focus, opens the served values on click, and
renders unavailable, refused, malformed and empty answers as honest
status lines. The worker stands in for the AgentBridgeWorker: it runs
the task and reports, as the real one does off the UI thread.
"""

from __future__ import annotations

import asyncio
from typing import cast

import pytest
from PySide6.QtCore import QEvent
from PySide6.QtWidgets import QLabel

from axil.qt.embedding_gallery_panel import EmbeddingGalleryPanel
from axil.services.gateway_client import GatewayClient

PAGE = {
    "items": [
        {
            "id": "a",
            "kind": "memory",
            "label": "Alpha",
            "preview": "alpha preview text",
            "thumbnail": None,
            "embedding": [0.1, 0.2],
        },
        {
            "id": "b",
            "kind": "document",
            "label": "Beta doc",
            "preview": "",
            "thumbnail": None,
            "embedding": [0.3, 0.4],
        },
        {
            "id": "c",
            "kind": "media",
            "label": "Gamma",
            "preview": "",
            "thumbnail": None,
            "embedding": [0.5, 0.6],
        },
        {
            "id": "d",
            "kind": "memory",
            "label": "Delta",
            "preview": "no embedding here",
            "thumbnail": None,
            "embedding": None,
        },
    ],
    "unplaced_count": 1,
}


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


class _FakeGallery:
    """Stands in for the gateway gallery facade."""

    def __init__(self, page: object) -> None:
        self.page = page
        self.calls = 0

    async def fetch_entries(self):
        self.calls += 1
        return self.page


class _FakeGateway:
    """Stands in for the app gateway: the panel reads through .gallery."""

    def __init__(self, gallery: _FakeGallery) -> None:
        self.gallery = gallery


def _render(page: object) -> tuple[EmbeddingGalleryPanel, _FakeGallery]:
    """A panel that loaded `page` through the standing-in worker."""
    gallery = _FakeGallery(page)
    panel = EmbeddingGalleryPanel(
        _RecordingWorker(), gateway=cast(GatewayClient, _FakeGateway(gallery))
    )
    return panel, gallery


def _cells(panel: EmbeddingGalleryPanel) -> list:
    return list(panel._cells.values())


@pytest.mark.unit
@pytest.mark.spec("AXIL-CLIENT-R025.3")
def test_the_grid_renders_one_cell_per_placed_item(qapp) -> None:
    """Prove the served page becomes one cell per placed item, by count."""
    panel, gallery = _render(PAGE)
    assert gallery.calls == 1
    assert len(_cells(panel)) == 3
    assert "1 without an embedding not on the grid" in panel.count_lbl.text()
    assert panel.status_lbl.text() == ""


@pytest.mark.unit
@pytest.mark.spec("AXIL-CLIENT-R025.3")
def test_zoom_scales_the_cells_within_the_bounded_range(qapp) -> None:
    """Prove zoom resizes every cell and reports the level."""
    panel, _ = _render(PAGE)
    assert _cells(panel)[0].width() == 96
    panel.zoom_in_btn.click()
    assert panel.zoom_lbl.text() == "125%"
    assert all(cell.width() == 120 for cell in _cells(panel))
    panel.zoom_out_btn.click()
    assert panel.zoom_lbl.text() == "100%"
    assert all(cell.width() == 96 for cell in _cells(panel))


@pytest.mark.unit
@pytest.mark.spec("AXIL-CLIENT-R025.3")
def test_hover_focus_reveal_and_click_open_the_item(qapp) -> None:
    """Prove detail reveals on hover/focus, click opens, refresh re-reads."""
    panel, gallery = _render(PAGE)
    first = panel._cells["a"]
    qapp.sendEvent(first, QEvent(QEvent.Type.FocusIn))
    assert "Alpha" in panel.detail_lbl.text()
    qapp.sendEvent(first, QEvent(QEvent.Type.HoverEnter))
    assert "alpha preview text" in panel.detail_lbl.text()

    # Activating a cell opens the item's served values.
    first.click()
    assert panel._dialog is not None
    assert panel._dialog.isVisible()
    detail_id = panel._dialog.findChild(QLabel, "btn_gallery_detail_id")
    assert detail_id is not None
    assert detail_id.text() == "a"
    panel._dialog.close()

    # Refresh re-reads through the facade.
    panel.refresh_btn.click()
    assert gallery.calls == 2


@pytest.mark.unit
@pytest.mark.spec("AXIL-CLIENT-R025.3")
def test_unavailable_refused_and_malformed_answers_state_their_state(qapp) -> None:
    """Prove the failure states are labelled, never an empty grid."""
    unavailable, _ = _render(
        {
            "error": "gallery read unavailable (operation not registered)",
            "code": "CLIENT_UNAVAILABLE",
        }
    )
    assert "unavailable" in unavailable.status_lbl.text().lower()
    assert _cells(unavailable) == []

    refused, _ = _render(
        {"error": "no read grant", "code": "ACCESS_DENIED", "refused": True}
    )
    assert refused.status_lbl.text() == "Refused (ACCESS_DENIED): no read grant"
    assert _cells(refused) == []

    malformed, _ = _render("(not an envelope)")
    assert "unreadable envelope" in malformed.status_lbl.text()
    assert _cells(malformed) == []


@pytest.mark.unit
@pytest.mark.spec("AXIL-CLIENT-R025.3")
def test_empty_unembedded_and_mismatched_answers_state_their_state(qapp) -> None:
    """Prove empty, embedding-less and malformed pages never invent a grid."""
    empty, _ = _render({"items": [], "unplaced_count": 0})
    assert empty.status_lbl.text() == "No items to show."
    assert _cells(empty) == []

    unembedded, _ = _render(
        {
            "items": [
                {
                    "id": "x",
                    "kind": "memory",
                    "label": "X",
                    "preview": "",
                    "thumbnail": None,
                    "embedding": None,
                }
            ],
            "unplaced_count": 1,
        }
    )
    assert "None of the 1 items carry an embedding" in unembedded.status_lbl.text()
    assert _cells(unembedded) == []

    # Malformed placements are refused by the assignment, not rendered broken.
    mismatched, _ = _render(
        {
            "items": [
                {
                    "id": "m1",
                    "kind": "memory",
                    "label": "M1",
                    "preview": "",
                    "thumbnail": None,
                    "embedding": [0.1],
                },
                {
                    "id": "m2",
                    "kind": "memory",
                    "label": "M2",
                    "preview": "",
                    "thumbnail": None,
                    "embedding": [0.1, 0.2],
                },
            ],
            "unplaced_count": 0,
        }
    )
    assert "Grid snap refused" in mismatched.status_lbl.text()
    assert _cells(mismatched) == []
