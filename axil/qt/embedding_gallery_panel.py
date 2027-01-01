#!/usr/bin/env python3
"""CONCEPT:MERISTEM-GBOT.cockpit.through-gbot — the embedding gallery panel.

Shows served memory entries laid out by their embeddings on a tidy grid
(AXIL-CLIENT-R025): similar items sit next to each other, one item per
cell (AXIL-CLIENT-R025.2), with bounded zoom, hover detail and open on
click. The read goes through the client's gateway gallery facade only
(AXIL-CLIENT-R025.1); entries without an embedding are counted unplaced
and never given an invented vector. Offline, refusal, malformed and
empty answers are honest status lines; the panel invents nothing. The
read runs off the UI thread through the AgentBridgeWorker, as every
cockpit panel does.
"""

from __future__ import annotations

from PySide6.QtCore import QEvent, Qt
from PySide6.QtWidgets import (
    QDialog,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from axil.qt.view_head import view_head
from axil.services.gateway_client import GatewayClient
from axil.utils.grid_snap import (
    GridSnapError,
    GridSnapItem,
    GridSnapPlacement,
    assign_grid_snap,
)

#: The cell size at 100% zoom and the bounded zoom range.
CELL_BASE_PX = 96
MIN_ZOOM = 0.5
MAX_ZOOM = 2.0
ZOOM_STEP = 0.25


class _GalleryCell(QPushButton):
    """One placed gallery item: reveals its detail, opens it on click."""

    def __init__(
        self,
        item: dict,
        on_reveal,
        on_open,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        words = QLabel(str(item.get("label") or item.get("id") or "?"), self)
        words.setWordWrap(True)
        words.setAlignment(Qt.AlignmentFlag.AlignCenter)
        words.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAccessibleName(words.text())
        self.setProperty("tile", True)
        QVBoxLayout(self).addWidget(words)
        self._item = item
        self._on_reveal = on_reveal
        self._on_open = on_open
        self.setObjectName(f"btn_gallery_cell_{item.get('id')}")
        self.setMouseTracking(True)
        self.installEventFilter(self)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.clicked.connect(lambda _checked=False: self._on_open(self._item))

    def eventFilter(self, watched, event):
        """Reveal the item detail on hover and keyboard focus."""
        if event.type() in (QEvent.Type.HoverEnter, QEvent.Type.FocusIn):
            self._on_reveal(self._item)
        return super().eventFilter(watched, event)


class EmbeddingGalleryPanel(QWidget):
    """Items laid out by their embeddings (AXIL-CLIENT-R025.3)."""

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
        self.zoom = 1.0
        self._items: dict[str, dict] = {}
        self._cells: dict[str, QPushButton] = {}
        self._dialog: QDialog | None = None
        self._build_ui()
        self._load()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        layout.addWidget(view_head("gallery"))

        controls = QHBoxLayout()
        self.zoom_out_btn = QPushButton("Zoom out")
        self.zoom_out_btn.setObjectName("btn_gallery_zoom_out")
        self.zoom_out_btn.clicked.connect(self._zoom_out)
        controls.addWidget(self.zoom_out_btn)
        self.zoom_lbl = QLabel("100%")
        self.zoom_lbl.setObjectName("btn_gallery_zoom_level")
        controls.addWidget(self.zoom_lbl)
        self.zoom_in_btn = QPushButton("Zoom in")
        self.zoom_in_btn.setObjectName("btn_gallery_zoom_in")
        self.zoom_in_btn.clicked.connect(self._zoom_in)
        controls.addWidget(self.zoom_in_btn)
        self.refresh_btn = QPushButton("Refresh")
        self.refresh_btn.setObjectName("btn_gallery_refresh")
        self.refresh_btn.clicked.connect(self._load)
        controls.addWidget(self.refresh_btn)
        self.count_lbl = QLabel("")
        self.count_lbl.setObjectName("btn_gallery_count")
        controls.addWidget(self.count_lbl)
        controls.addStretch(1)
        layout.addLayout(controls)

        self.status_lbl = QLabel("Reading…")
        self.status_lbl.setObjectName("btn_gallery_status")
        self.status_lbl.setWordWrap(True)
        layout.addWidget(self.status_lbl)

        self.grid_host = QScrollArea()
        self.grid_host.setObjectName("btn_gallery_grid")
        self.grid_host.setWidgetResizable(True)
        self.grid_host.setWidget(QWidget())
        layout.addWidget(self.grid_host, stretch=1)

        self.detail_lbl = QLabel("Point at a tile to read it. Click to open it.")
        self.detail_lbl.setObjectName("btn_gallery_detail")
        self.detail_lbl.setWordWrap(True)
        layout.addWidget(self.detail_lbl)

    def _cell_px(self) -> int:
        return round(CELL_BASE_PX * self.zoom)

    def _zoom_in(self) -> None:
        self.zoom = min(MAX_ZOOM, self.zoom + ZOOM_STEP)
        self._apply_zoom()

    def _zoom_out(self) -> None:
        self.zoom = max(MIN_ZOOM, self.zoom - ZOOM_STEP)
        self._apply_zoom()

    def _apply_zoom(self) -> None:
        self.zoom_lbl.setText(f"{round(self.zoom * 100)}%")
        for cell in self._cells.values():
            cell.setFixedSize(self._cell_px(), self._cell_px())

    def _load(self) -> None:
        self.refresh_btn.setEnabled(False)
        self.status_lbl.setText("Reading…")

        async def runner(progress_cb=None):
            return await self.gateway.gallery.fetch_entries()

        self.worker.run_agent_task(
            runner, on_finished=self._on_answer, on_error=self._on_error
        )

    def _on_error(self, message: str) -> None:
        self.refresh_btn.setEnabled(True)
        self.status_lbl.setText("This could not be read.")
        self._clear_grid()

    def _on_answer(self, data: object) -> None:
        """Fold one worker answer into the panel's visible state."""
        self.refresh_btn.setEnabled(True)
        if not isinstance(data, dict):
            self._unreadable()
            return
        if data.get("offline"):
            self.status_lbl.setText(str(data.get("error")))
            self._clear_grid()
            return
        if data.get("refused") is True:
            self.status_lbl.setText(
                f"Refused ({data.get('code')}): {data.get('reason') or data.get('error')}"
            )
            self._clear_grid()
            return
        self._show_page(data)

    def _unreadable(self) -> None:
        """State one malformed answer: nothing rendered, nothing invented."""
        self.status_lbl.setText("The answer of arbora could not be read.")
        self._clear_grid()

    def _show_page(self, data: dict) -> None:
        """Render one served gallery page, or its honest empty state."""
        items = data.get("items")
        if not isinstance(items, list):
            self._unreadable()
            return
        self._items = {
            str(item.get("id")): item
            for item in items
            if isinstance(item, dict) and item.get("id") is not None
        }
        unplaced = data.get("unplaced_count")
        unplaced = unplaced if isinstance(unplaced, int) else 0
        placed = [
            item
            for item in items
            if isinstance(item, dict) and item.get("embedding") is not None
        ]
        if not items:
            self.status_lbl.setText("No items to show.")
            self._clear_grid()
            self.count_lbl.setText("")
            return
        if not placed:
            self.status_lbl.setText(
                f"None of the {len(items)} items carry an embedding, so there is nothing to place."
            )
            self._clear_grid()
            self.count_lbl.setText(f"{unplaced} without an embedding")
            return
        if not self._render_grid(placed):
            return
        self.status_lbl.setText("")
        suffix = (
            f", {unplaced} without an embedding not on the grid" if unplaced else ""
        )
        self.count_lbl.setText(f"{len(placed)} items placed{suffix}")

    def _clear_grid(self) -> None:
        host = self.grid_host.widget()
        if host is not None:
            layout = host.layout()
            if layout is not None:
                while layout.count():
                    item = layout.takeAt(0)
                    if item is None:
                        continue
                    widget = item.widget()
                    if widget is not None:
                        widget.deleteLater()
        self._cells = {}
        self.detail_lbl.setText("Point at a tile to read it. Click to open it.")

    def _render_grid(self, placed: list[dict]) -> bool:
        """Render the placed items; False when the assignment refused them."""
        try:
            placements = assign_grid_snap(
                [
                    GridSnapItem(
                        id=str(item["id"]),
                        embedding=tuple(item["embedding"] or ()),
                    )
                    for item in placed
                ]
            )
        except GridSnapError as error:
            self.status_lbl.setText(f"{error}")
            self._clear_grid()
            return False
        host = QWidget()
        host.setObjectName("btn_gallery_grid_canvas")
        grid = QGridLayout(host)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(8)
        self._cells = {}
        for placement in placements:
            item = self._items.get(placement.id)
            if item is None:
                continue
            cell = _GalleryCell(item, self._show_detail, self._open)
            cell.setFixedSize(self._cell_px(), self._cell_px())
            grid.addWidget(cell, placement.row, placement.column)
            self._cells[placement.id] = cell
        # QScrollArea::setWidget takes ownership of the previous host and
        # deletes it, so no explicit cleanup of `previous` is needed.
        self.grid_host.setWidget(host)
        return True

    def _show_detail(self, item: dict) -> None:
        embedding = item.get("embedding")
        dimensions = len(embedding) if isinstance(embedding, list) else "none"
        preview = str(item.get("preview") or "")
        text = f"{item.get('label')} — kind {item.get('kind')}, embedding dimensions {dimensions}"
        if preview:
            text = f"{text}. {preview}"
        self.detail_lbl.setText(text)

    def _open(self, item: dict) -> None:
        """Open the item's served values in a detail dialog."""
        self._show_detail(item)
        dialog = QDialog(self)
        dialog.setObjectName("btn_gallery_detail_dialog")
        dialog.setWindowTitle(str(item.get("label") or "Item"))
        layout = QVBoxLayout(dialog)
        for name, value in (
            ("Id", str(item.get("id", ""))),
            ("Kind", str(item.get("kind", ""))),
            ("Preview", str(item.get("preview") or "—")),
        ):
            row = QHBoxLayout()
            row.addWidget(QLabel(f"{name}:"))
            value_lbl = QLabel(value)
            value_lbl.setObjectName(f"btn_gallery_detail_{name.lower()}")
            value_lbl.setWordWrap(True)
            row.addWidget(value_lbl, stretch=1)
            layout.addLayout(row)
        self._dialog = dialog
        dialog.show()
