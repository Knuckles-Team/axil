"""Bridge from the Arbora City page to the Arbora gateway (AXIL-CLIENT-R022.3)."""

from __future__ import annotations

import asyncio
import concurrent.futures
import json
import threading
from pathlib import Path
from typing import Any

from PySide6.QtCore import QObject, Signal, Slot

from axil.services.gateway_client import GatewayClient

OPS_PATH_PREFIX = "/api/v1/ops/"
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
    """Forward only listed city operations to the gateway; never log params or results."""

    confirm_requested = Signal(str)

    def __init__(
        self,
        gateway: GatewayClient,
        operations: frozenset[str] | None = None,
        timeout: float = TIMEOUT_SECONDS,
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self._gateway = gateway
        self._operations = (
            operations if operations is not None else load_listed_operations()
        )
        self._timeout = timeout
        self._loop: _LoopThread | None = None

    def _run(self, coro):
        if self._loop is None:
            self._loop = _LoopThread()
        return self._loop.run(coro, self._timeout)

    @Slot(str, str, result=str)
    def invoke(self, op: str, params_json: str) -> str:
        """Run one listed operation and return a JSON result or a typed error."""
        if op not in self._operations:
            return _error("REFUSED")
        registry = self._gateway.operation_registry
        try:
            params = json.loads(params_json) if params_json else {}
            entry = registry.lookup(op) if registry is not None else None
        except Exception:
            return _error("UNAVAILABLE")
        if entry is None or not isinstance(params, dict):
            return _error("UNAVAILABLE")
        try:
            result = self._run(
                self._gateway.invoke_operation(
                    entry.operation,
                    entry.digest,
                    path=OPS_PATH_PREFIX + op,
                    method=entry.method,
                    payload=params,
                )
            )
        except TimeoutError:
            return _error("TIMEOUT")
        except Exception:
            return _error("UNAVAILABLE")
        if isinstance(result, dict) and result.get("code") == "CLIENT_UNAVAILABLE":
            return _error("UNAVAILABLE")
        if isinstance(result, dict) and "error" in result:
            code = result.get("code")
            return _error("REFUSED", str(code) if code is not None else None)
        return json.dumps(result)

    @Slot(str)
    def confirm(self, payload_json: str) -> None:
        """Receive the page's confirm event and hand it to the widget."""
        self.confirm_requested.emit(payload_json)
