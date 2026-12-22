"""Bridge from the Arbora City page to the Arbora gateway (AXIL-CLIENT-R022.3)."""

from __future__ import annotations

import asyncio
import concurrent.futures
import json
import threading
import uuid
from collections.abc import Callable
from pathlib import Path
from typing import Any

from PySide6.QtCore import QObject, Slot

from axil.services.gateway_client import GatewayClient
from axil.services.operations import (
    CONFIRMATION_REQUIRED,
    ArboraError,
    PlanRequest,
    Refused,
)

#: Decided only in the Fleet Supervisor, which shows what is being approved.
_DECIDED_ELSEWHERE = frozenset({"approvals.decide"})
TIMEOUT_SECONDS = 5.0
DEFAULT_OPERATIONS_FILE = (
    Path(__file__).resolve().parent.parent
    / "web"
    / "city"
    / "source"
    / "operations.json"
)


def _error(code: str, detail: str | None = None) -> str:
    body: dict[str, Any] = {"code": code}
    if detail is not None:
        body["detail"] = detail
    return json.dumps({"error": body})


def load_listed_operations(path: Path | None = None) -> frozenset[str]:
    """Return the operation names the vendored page may call, or none if absent."""
    source = path if path is not None else DEFAULT_OPERATIONS_FILE
    try:
        raw = json.loads(source.read_text(encoding="utf-8"))
        return frozenset(item["op"] for item in raw)
    except (OSError, ValueError, KeyError, TypeError):
        return frozenset()


class _LoopThread:
    """One background event loop so the gateway's pooled client stays on one loop."""

    def __init__(self) -> None:
        self._loop = asyncio.new_event_loop()
        self._thread = threading.Thread(target=self._loop.run_forever, daemon=True)
        self._thread.start()

    def run(self, coro, timeout: float):
        future = asyncio.run_coroutine_threadsafe(coro, self._loop)
        try:
            return future.result(timeout)
        except concurrent.futures.TimeoutError:
            future.cancel()
            raise TimeoutError from None


class CityBridge(QObject):
    """Forward only listed city operations; never log params or results."""

    def __init__(
        self,
        gateway: GatewayClient,
        operations: frozenset[str] | None = None,
        timeout: float = TIMEOUT_SECONDS,
        parent: QObject | None = None,
        *,
        ask: Callable[[PlanRequest], bool] | None = None,
    ) -> None:
        super().__init__(parent)
        self._gateway = gateway
        self._operations = (
            operations if operations is not None else load_listed_operations()
        )
        self._timeout = timeout
        self._ask = ask
        self._loop: _LoopThread | None = None

    def _run(self, coro):
        if self._loop is None:
            self._loop = _LoopThread()
        return self._loop.run(coro, self._timeout)

    def _call(self, op: str, params: dict[str, Any]) -> Any:
        """One call; a held write is put to the person on this (the UI) thread."""
        client = self._gateway.operations
        key = uuid.uuid4().hex
        try:
            return self._run(client.send(op, params, key=key))
        except Refused as held:
            if held.code != CONFIRMATION_REQUIRED or self._ask is None:
                raise
            plan, body = self._run(client.plan_of(op, params, held, key=key))
        shown = {k: v for k, v in body.items() if k != "require_plan"}
        request = PlanRequest(
            op=op,
            effect=str(plan.details.get("effect") or "write"),
            params=shown,
            expires_at_ms=plan.details.get("expires_at_ms"),
        )
        if not self._ask(request):
            raise Refused("CANCELLED", "not confirmed; nothing was changed")
        return self._run(
            client.send(op, body, key=key, plan_ref=str(plan.details["plan_ref"]))
        )

    @Slot(str, str, result=str)
    def invoke(self, op: str, params_json: str) -> str:
        """Run one listed operation and return a JSON result or a typed error."""
        if op not in self._operations:
            return _error("REFUSED")
        if op in _DECIDED_ELSEWHERE:
            return _error("REFUSED", "DECIDE_IN_FLEET_SUPERVISOR")
        try:
            params = json.loads(params_json) if params_json else {}
        except ValueError:
            params = None
        if not isinstance(params, dict):
            return _error("UNAVAILABLE")
        try:
            return json.dumps(self._call(op, params))
        except TimeoutError:
            return _error("TIMEOUT")
        except Refused as error:
            return _error("REFUSED", error.code)
        except ArboraError:
            return _error("UNAVAILABLE")
