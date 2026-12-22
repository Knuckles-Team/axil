"""A stand-in for Arbora's operation route that records every request."""

from __future__ import annotations

import json

import httpx

from axil.services.gateway_client import GatewayClient
from axil.utils.agent_bridge import AgentRunnable


class Served:
    """Answer each operation from a queue of envelopes, keeping what was sent."""

    def __init__(self, **answers: list) -> None:
        self.answers = {op.replace("__", "."): list(v) for op, v in answers.items()}
        self.calls: list[tuple[str, dict, dict]] = []
        self.transport = httpx.MockTransport(self._handle)

    def _handle(self, request: httpx.Request) -> httpx.Response:
        assert request.method == "POST"
        op = request.url.path.removeprefix("/api/v1/ops/")
        self.calls.append((op, json.loads(request.content), dict(request.headers)))
        status, body = self.answers[op].pop(0)
        return httpx.Response(status, json=body)


def ok(result) -> tuple[int, dict]:
    return 200, {"ok": True, "result": result, "meta": {}}


def refused(status: int, code: str, **details) -> tuple[int, dict]:
    error = {"code": code, "message": code.lower(), "details": details}
    return status, {"ok": False, "error": error, "meta": {}}


def task(state: str, text: str = "", **arbora) -> tuple[int, dict]:
    value: dict = {
        "id": "task-1",
        "status": {"state": state},
        "metadata": {"arbora": arbora},
    }
    if text:
        value["artifacts"] = [
            {"name": "reply", "parts": [{"kind": "text", "text": text}]}
        ]
    return ok({"value": value})


def client_for(served: Served) -> GatewayClient:
    """A gateway client whose every call goes to the stand-in."""
    client = GatewayClient("http://127.0.0.1:8000", allow_insecure_http=True)
    client.operations.transport = served.transport
    return client


class SyncWorker:
    """Run panel tasks at once, through the runnable of the real worker."""

    def run_agent_task(
        self, async_func, on_finished=None, on_error=None, on_progress=None
    ):
        runnable = AgentRunnable(async_func)
        for signal, slot in (
            (runnable.signals.finished, on_finished),
            (runnable.signals.error, on_error),
            (runnable.signals.progress, on_progress),
        ):
            if slot is not None:
                signal.connect(slot)
        runnable.run()
