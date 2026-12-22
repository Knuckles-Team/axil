"""The one dialog that asks the person about a write Arbora holds."""

from __future__ import annotations

import asyncio
import hashlib
import json
import threading
from datetime import datetime
from typing import Any

from PySide6.QtCore import QObject, Qt, QThread, Signal, Slot
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from axil.services.operations import PlanRequest

#: A longer text value (an audio clip) is shown as its size and digest.
_LONGEST_SHOWN = 100_000


def _shown(value: Any) -> Any:
    if isinstance(value, str) and len(value) > _LONGEST_SHOWN:
        digest = hashlib.sha256(value.encode()).hexdigest()
        return f"<{len(value)} characters, sha256 {digest}>"
    if isinstance(value, dict):
        return {key: _shown(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_shown(item) for item in value]
    return value


def _expiry(expires_at_ms: int | None) -> str:
    if not expires_at_ms:
        return "Arbora states no expiry for this plan."
    moment = datetime.fromtimestamp(expires_at_ms / 1000).astimezone()
    return f"The plan expires at {moment:%Y-%m-%d %H:%M:%S %Z}."


class ConfirmDialog(QDialog):
    """Operation, effect, every parameter and the expiry, as plain text."""

    def __init__(self, plan: PlanRequest, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("dlg_confirm_write")
        self.setWindowTitle("Confirm change")
        layout = QVBoxLayout(self)
        for text in (
            f"Operation: {plan.op}",
            f"Effect: {plan.effect}",
            _expiry(plan.expires_at_ms),
        ):
            label = QLabel(text)
            label.setTextFormat(Qt.TextFormat.PlainText)
            label.setWordWrap(True)
            layout.addWidget(label)
        self.params_view = QPlainTextEdit()
        self.params_view.setReadOnly(True)
        self.params_view.setPlainText(
            json.dumps(_shown(dict(plan.params)), indent=2, ensure_ascii=False)
        )
        layout.addWidget(self.params_view)
        buttons = QDialogButtonBox()
        self.btn_confirm = QPushButton("Confirm")
        self.btn_confirm.setObjectName("btn_confirm_write")
        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.setObjectName("btn_cancel_write")
        buttons.addButton(self.btn_confirm, QDialogButtonBox.ButtonRole.AcceptRole)
        buttons.addButton(self.btn_cancel, QDialogButtonBox.ButtonRole.RejectRole)
        self.btn_cancel.setDefault(True)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.resize(560, 420)


class _Question:
    def __init__(self, plan: PlanRequest) -> None:
        self.plan = plan
        self.yes = False
        self.answered = threading.Event()


class ConfirmBroker(QObject):
    """Bring a worker thread's question to the person on the UI thread.

    Create it on the UI thread; pass :meth:`confirm` to the operations client.
    """

    asked = Signal(object)

    def __init__(self, window: QWidget | None = None) -> None:
        super().__init__()
        self._window = window
        self.asked.connect(self._ask, Qt.ConnectionType.QueuedConnection)

    def ask_now(self, plan: PlanRequest) -> bool:
        """Ask on the calling thread, which must be the UI thread."""
        dialog = ConfirmDialog(plan, self._window)
        accepted = dialog.exec() == QDialog.DialogCode.Accepted
        dialog.deleteLater()
        return accepted

    @Slot(object)
    def _ask(self, question: _Question) -> None:
        try:
            question.yes = self.ask_now(question.plan)
        finally:
            question.answered.set()

    async def confirm(self, plan: PlanRequest) -> bool:
        if QThread.currentThread() is self.thread():
            return self.ask_now(plan)
        question = _Question(plan)
        self.asked.emit(question)
        while not question.answered.is_set():
            await asyncio.sleep(0.05)
        return question.yes
