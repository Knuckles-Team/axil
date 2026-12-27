"""What every web view of the window needs from Qt."""

from __future__ import annotations

from PySide6.QtCore import QFile, QIODevice


def qwebchannel_source() -> str:
    """The script that connects a page to an object of the window."""
    handle = QFile(":/qtwebchannel/qwebchannel.js")
    if not handle.open(QIODevice.OpenModeFlag.ReadOnly):
        return ""
    try:
        return bytes(handle.readAll().data()).decode("utf-8")
    finally:
        handle.close()
