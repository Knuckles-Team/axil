"""Words and numbers as a person reads them, and tables that show them whole."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHeaderView, QTableWidget

_STATES = {
    "up": "works",
    "down": "stopped",
    "failed": "failed",
    "enabled": "on",
    "disabled": "off",
    "submitted": "begins",
    "working": "works",
    "input-required": "waits for you",
    "pending_approval": "waits for a yes",
    "completed": "done",
    "succeeded": "done",
    "canceled": "stopped",
}
_ROW = 34


def state_words(state: object) -> str:
    """A state of arbora in plain words; one without words stays as it is."""
    return _STATES.get(str(state), str(state)) if state else "not known"


def counted(count: int, one: str, more: str) -> str:
    return f"{count} {one if count == 1 else more}"


def short_number(number: object) -> str:
    """A count of any size in at most five signs."""
    count = int(number or 0)  # type: ignore[call-overload]  # the count as served
    for size, sign in ((1_000_000, "M"), (1_000, "k")):
        if count >= size:
            return f"{count / size:.1f}{sign}"
    return str(count)


def readable(table: QTableWidget, wide: int) -> QTableWidget:
    """Every column shows its whole text, and ``wide`` takes the space that is left."""
    head = table.horizontalHeader()
    head.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
    head.setSectionResizeMode(wide, QHeaderView.ResizeMode.Stretch)
    head.setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
    table.verticalHeader().setVisible(False)
    table.verticalHeader().setDefaultSectionSize(_ROW)
    table.setShowGrid(False)
    return table
