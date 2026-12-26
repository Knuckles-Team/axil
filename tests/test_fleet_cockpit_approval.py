"""R006: no local approval authority, and nobody approves what is not shown."""

from __future__ import annotations

import pytest

from axil.qt import fleet_cockpit
from axil.qt.approval_dialog import ApprovalDialog, approval_text
from axil.qt.fleet_cockpit import FleetCockpitPanel
from tests.served import Served, SyncWorker, client_for, ok, refused

pytestmark = [pytest.mark.unit, pytest.mark.spec("AXIL-CLIENT-R006")]

_ALLOWED = {"allowed": True}
_ITEM = {
    "approval_id": "ap-1",
    "plan_digest": "digest-1",
    "call": {
        "kind": "fleet",
        "target": "mail-mcp",
        "name": "send",
        "arguments": {"to": "<b>x</b>", "...": 2},
        "note": "Read this first.",
    },
    "decide": {"approve": _ALLOWED, "deny": _ALLOWED},
}


@pytest.mark.concept("GBOT-6.5")
def test_the_item_shows_the_call_its_note_and_the_count(qapp) -> None:
    text = approval_text(_ITEM)
    assert "mail-mcp" in text and "<b>x</b>" in text
    assert "Note: Read this first." in text
    assert "Arguments not shown: 2" in text
    assert '"..."' not in text


@pytest.mark.parametrize(
    ("item", "approve", "deny"),
    [
        (_ITEM, True, True),
        ({**_ITEM, "call": None}, False, True),
        (
            {**_ITEM, "decide": {"approve": {"allowed": False, "reason": "own"}}},
            False,
            False,
        ),
    ],
)
def test_a_button_is_offered_only_when_allowed(qapp, item, approve, deny) -> None:
    dialog = ApprovalDialog(item)
    assert dialog.btn_approve.isHidden() is not approve
    assert dialog.btn_deny.isHidden() is not deny
    assert not dialog.btn_approve.isEnabled(), "a reason is required"
    dialog.reason.setText("seen")
    assert dialog.btn_approve.isEnabled() is approve
    assert dialog.decision is None


@pytest.mark.parametrize("answer", [ok({"item": {}}), refused(403, "SELF_APPROVAL")])
def test_the_decision_carries_the_shown_digest(qapp, monkeypatch, answer) -> None:
    served = Served(
        fleet__status=[ok({"value": {}})] * 2,
        agents__tasks__list=[ok({"value": {}})] * 2,
        approvals__list=[ok({"items": []})] * 2,
        approvals__get=[ok({"item": _ITEM})],
        approvals__decide=[answer],
    )
    panel = FleetCockpitPanel(SyncWorker(), gateway=client_for(served))

    class _Press(ApprovalDialog):
        def exec(self) -> int:
            self.reason.setText("seen")
            self.btn_approve.click()
            return int(ApprovalDialog.DialogCode.Accepted)

    monkeypatch.setattr(fleet_cockpit, "ApprovalDialog", _Press)
    panel._review("ap-1")
    sent = [body for op, body, _ in served.calls if op == "approvals.decide"]
    assert sent == [
        {
            "approval_id": "ap-1",
            "decision": "approved",
            "plan_digest": "digest-1",
            "reason": "seen",
        }
    ]
    if answer[0] != 200:
        assert "SELF_APPROVAL" in panel.status_lbl.text()
    panel.close()
