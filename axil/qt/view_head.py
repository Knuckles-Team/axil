"""The head of a view: the name that the navigation shows and one sentence about it."""

from __future__ import annotations

from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from axil.qt.views import VIEWS, place_of


# spec: AXIL-CLIENT-R008
def view_head(key: str) -> QWidget:
    """Name and purpose of a view, in the same form at the top of each one."""
    view = VIEWS[place_of(key)]
    head = QWidget()
    lines = QVBoxLayout(head)
    lines.setContentsMargins(0, 0, 0, 0)
    lines.setSpacing(4)
    for name, text in (("ViewTitle", view.label), ("ViewAbout", view.about)):
        line = QLabel(text)
        line.setObjectName(name)
        line.setWordWrap(name == "ViewAbout")
        lines.addWidget(line)
    return head
