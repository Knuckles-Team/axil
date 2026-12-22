"""One approval as the person must see it before they decide.

Every served value is shown as plain text. A button is offered only when the
served answer allows the action, and nobody can approve a request whose content
is not shown to them.
"""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

_REASON_LIMIT = 500
#: The key that states how many arguments are not shown; it is a count.
_MORE_ARGUMENTS = "..."


def _moment(milliseconds: Any) -> str:
    if not isinstance(milliseconds, int):
        return "not stated"
    moment = datetime.fromtimestamp(milliseconds / 1000).astimezone()
    return f"{moment:%Y-%m-%d %H:%M:%S %Z}"


def _call_lines(call: dict[str, Any]) -> list[str]:
    lines = [
        f"Kind: {call.get('kind')}",
        f"Where: {call.get('target')}",
        f"What: {call.get('name')}",
    ]
    arguments = dict(call.get("arguments") or {})
    more = arguments.pop(_MORE_ARGUMENTS, None)
    lines.append("Arguments:")
    lines.append(json.dumps(arguments, indent=2, ensure_ascii=False))
    if more is not None:
        lines.append(f"Arguments not shown: {more}")
    if call.get("note"):
        lines.append(f"Note: {call['note']}")
    return lines


def approval_text(item: dict[str, Any]) -> str:
    """The whole item as the lines a person reads."""
    asked = item.get("asked_by") or {}
    lines = [
        f"Approval: {item.get('approval_id')}",
        f"State: {item.get('state')}",
        f"Class: {item.get('action_class') or item.get('op')}",
        f"Asked by: {asked.get('id') or item.get('proposer')} "
        f"({asked.get('kind', 'unknown')}, {asked.get('over', '')})",
        f"Why: {item.get('why_asked', 'not stated')}",
        f"Approvers needed: {item.get('approvers_needed', 1)}",
        f"Expires: {_moment(item.get('expires_at_ms'))}",
        f"Plan digest: {item.get('plan_digest')}",
        "",
    ]
    call = item.get("call")
    if isinstance(call, dict):
        lines += _call_lines(call)
    else:
        lines.append("The content of this request is not shown to you.")
    for action, answer in (item.get("decide") or {}).items():
        if not answer.get("allowed"):
            why = answer.get("reason") or answer.get("code")
            step = answer.get("next_step")
            lines.append(f"You cannot {action}: {why}" + (f". {step}" if step else ""))
    return "\n".join(lines)


class ApprovalDialog(QDialog):
    """Show one item; ``decision`` is set only by a press of an offered button."""

    def __init__(self, item: dict[str, Any], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("dlg_approval")
        self.setWindowTitle("Decide approval")
        self.item = item
        self.decision: str | None = None
        layout = QVBoxLayout(self)
        self.view = QPlainTextEdit()
        self.view.setReadOnly(True)
        self.view.setPlainText(approval_text(item))
        layout.addWidget(self.view)
        self.reason = QLineEdit()
        self.reason.setPlaceholderText("Your reason (required)")
        self.reason.setMaxLength(_REASON_LIMIT)
        self.reason.textChanged.connect(self._refresh)
        layout.addWidget(self.reason)
        row = QHBoxLayout()
        self.btn_approve = self._button("Approve", "approved", row)
        self.btn_deny = self._button("Deny", "denied", row)
        close = QPushButton("Close")
        close.clicked.connect(self.reject)
        row.addWidget(close)
        layout.addLayout(row)
        self._refresh()
        self.resize(620, 480)

    def _button(self, label: str, decision: str, row: QHBoxLayout) -> QPushButton:
        button = QPushButton(label)
        button.setAutoDefault(False)
        button.clicked.connect(lambda: self._decide(decision))
        row.addWidget(button)
        return button

    def _allowed(self, action: str) -> bool:
        answer = (self.item.get("decide") or {}).get(action) or {}
        return bool(answer.get("allowed"))

    def _refresh(self) -> None:
        stated = bool(self.reason.text().strip())
        seen = isinstance(self.item.get("call"), dict)
        for button, offered in (
            (self.btn_approve, self._allowed("approve") and seen),
            (self.btn_deny, self._allowed("deny")),
        ):
            button.setVisible(offered)
            button.setEnabled(offered and stated)

    def _decide(self, decision: str) -> None:
        self.decision = decision
        self.accept()
