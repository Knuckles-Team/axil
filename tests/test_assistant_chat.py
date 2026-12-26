"""One chat message through ``agents.run``, commands, agents and the dialog."""

from __future__ import annotations

import asyncio

import pytest
from PySide6.QtCore import QThreadPool, QTimer
from PySide6.QtWidgets import QApplication

from axil.axil import Axil
from axil.qt.confirm_dialog import ConfirmBroker, ConfirmDialog
from axil.services import assistant, operations
from axil.services.gateway_client import GatewayClient
from axil.services.operations import OperationsClient, PlanRequest
from axil.utils.agent_bridge import AgentBridgeWorker
from tests.served import Served, ok, refused, task


def _ask(served: Served) -> str:
    client = OperationsClient(transport=served.transport)
    return asyncio.run(assistant.ask(client, "hello", context_id="axil:test"))


def _facade(served: Served) -> GatewayClient:
    client = GatewayClient("http://localhost:8000")
    client.operations.transport = served.transport
    return client


@pytest.mark.spec("AXIL-CLIENT-R049")
def test_a_message_runs_an_agent_and_returns_its_reply() -> None:
    served = Served(agents__run=[task("completed", "hi there")])
    assert _ask(served) == "hi there"
    op, body, headers = served.calls[0]
    assert op == "agents.run"
    assert headers["idempotency-key"]
    message = body["message"]
    assert message["parts"] == [{"kind": "text", "text": "hello"}]
    assert message["contextId"] == "axil:test"
    assert message["metadata"] == {"execution_profile": "chat"}


@pytest.mark.spec("AXIL-CLIENT-R049")
def test_a_run_still_going_is_followed_then_read_with_the_same_key(
    monkeypatch,
) -> None:
    monkeypatch.setattr(assistant, "POLL_SECONDS", 0)
    served = Served(
        agents__run=[task("working"), task("completed", "done")],
        agents__tasks__get=[
            ok({"value": {"state": "active", "step": 1}}),
            ok({"value": {"state": "done", "step": 2}}),
        ],
    )
    assert _ask(served) == "done"
    runs = [call for call in served.calls if call[0] == "agents.run"]
    assert runs[0][1] == runs[1][1]
    assert runs[0][2]["idempotency-key"] == runs[1][2]["idempotency-key"]


@pytest.mark.spec("AXIL-CLIENT-R049")
@pytest.mark.parametrize(
    ("answer", "expected"),
    [
        (task("failed", errorCode="MODEL_UNAVAILABLE"), "MODEL_UNAVAILABLE"),
        (task("input-required"), "waits for an approval"),
        (task("completed"), "no reply text"),
        (refused(403, "PERMISSION_DENIED", reason="needs agents:run"), "agents:run"),
    ],
)
def test_a_run_without_a_reply_says_why(answer, expected) -> None:
    client = _facade(Served(agents__run=[answer]))
    result = asyncio.run(client.stream_copilot_query("hello"))
    assert expected in result["result"]
    assert expected in result["error"]
    assert "offline" not in result["result"].lower()


@pytest.mark.spec("AXIL-CLIENT-R049")
def test_commands_are_the_served_operations() -> None:
    served = Served(
        commands__autocomplete=[ok({"value": {"commands": ["ops.doctor"]}})],
        ops__doctor=[ok({"value": {"status": "ok"}})],
    )
    client = _facade(served)
    assert asyncio.run(client.fetch_autocomplete_suggestions("/ops")) == ["/ops.doctor"]
    result = asyncio.run(client.execute_slash_command('/ops.doctor {"deep": true}'))
    assert '"status": "ok"' in result["result"]
    assert served.calls[0][1] == {"prefix": "ops"}
    assert served.calls[1][1] == {"deep": True}


@pytest.mark.spec("AXIL-CLIENT-R011")
def test_specialists_are_the_library_and_the_offered_builtins() -> None:
    builtin = [
        {"agent_id": "reviewer", "mission": "Reviews", "offered": True},
        {"agent_id": "hidden", "mission": "No", "offered": False},
    ]
    library = [
        {"agent_id": "writer", "role": "Writes", "skills": [{"component_id": "s"}]},
        {"agent_id": "old", "lifecycle": "retired"},
    ]
    served = Served(
        builtin__agents__list=[ok({"value": {"agents": builtin}})],
        agents__library__list=[ok({"value": {"items": library}})],
    )
    cards = asyncio.run(_facade(served).fetch_specialists())
    assert [(c["name"], c["skills"]) for c in cards] == [
        ("reviewer", []),
        ("writer", ["s"]),
    ]


def _plan() -> PlanRequest:
    return PlanRequest("agents.run", "write", {"message": "hello"}, None)


@pytest.mark.spec("AXIL-CLIENT-R048")
@pytest.mark.parametrize("button", ["btn_confirm", "btn_cancel"])
def test_a_worker_thread_asks_the_person_on_the_screen(qapp, qtbot, button) -> None:
    broker = ConfirmBroker()
    seen: list[str] = []
    answers: list[dict] = []

    def press() -> None:
        dialog = QApplication.activeModalWidget()
        if not isinstance(dialog, ConfirmDialog):
            QTimer.singleShot(20, press)
            return
        seen.append(dialog.params_view.toPlainText())
        getattr(dialog, button).click()

    async def ask(progress_cb=None):
        return await broker.confirm(_plan())

    QTimer.singleShot(20, press)
    worker = AgentBridgeWorker()
    worker.run_agent_task(ask, on_finished=answers.append)
    # The first dialog on a headless worker can wait for the desktop portal.
    qtbot.waitUntil(lambda: bool(answers), timeout=45000)

    assert answers[0]["result"] == str(button == "btn_confirm")
    assert '"message": "hello"' in seen[0]


@pytest.mark.spec("AXIL-CLIENT-R049")
def test_the_chat_pane_shows_the_reply_as_text(qapp, monkeypatch) -> None:
    monkeypatch.setattr(QThreadPool, "start", lambda self, job: job.run())
    monkeypatch.setattr(Axil, "async_load_specialists", lambda self: None)
    monkeypatch.setattr(operations, "_default_confirmer", None)
    served = Served(agents__run=[task("completed", "<b>a reply</b>")])
    window = Axil()
    window.gateway.operations.transport = served.transport

    window.chat_input.setText("hello")
    window.send_chat_message()

    assert "Copilot: <b>a reply</b>" in window.chat_log.toPlainText()
    window.daemon.stop()
    window.deleteLater()
