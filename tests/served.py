"""A stand-in for Arbora's operation route that records every request."""

from __future__ import annotations

import json

import httpx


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
