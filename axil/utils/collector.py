"""Collect garbage in the thread of the window only, and end the windows in order.

Python collects in whichever thread allocates. When that is a thread of the pool, a widget
in a cycle is queued for its end there, and Qt may have ended it with its parent before
the queue runs. The program then crashes. Here the automatic collection is off, and a timer
of the interface thread does the same work by the same thresholds.
"""

from __future__ import annotations

import gc

import shiboken6
from PySide6.QtCore import QCoreApplication, QEvent, QObject, QThreadPool, QTimer
from PySide6.QtWidgets import QApplication

INTERVAL_MS = 5000


class Collector(QObject):
    """Takes the automatic collection over until it stops."""

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        gc.disable()
        self._timer = QTimer(self)
        self._timer.timeout.connect(self.look)
        self._timer.start(INTERVAL_MS)

    def look(self) -> int:
        """Collect the oldest generation that is due; the answer names it, or -1."""
        due = [
            age
            for age, (count, limit) in enumerate(
                zip(gc.get_count(), gc.get_threshold(), strict=True)
            )
            if limit and count > limit
        ]
        if not due:
            return -1
        gc.collect(due[-1])
        return due[-1]

    def stop(self) -> None:
        self._timer.stop()
        gc.enable()


def end_windows(wait_ms: int) -> None:
    """End every window before the application ends.

    A call that still runs comes to its end first. The end of the application walks over
    everything that is left, and a widget that is half gone by then crashes the program.
    """
    QThreadPool.globalInstance().waitForDone(wait_ms)
    for window in QApplication.topLevelWidgets():
        # The end of one window can take another with it.
        if shiboken6.isValid(window):
            shiboken6.delete(window)
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    gc.collect()
