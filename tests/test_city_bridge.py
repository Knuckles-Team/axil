"""City bridge tests (AXIL-CLIENT-R022.3)."""

from __future__ import annotations

import asyncio
import json

import pytest

from axil.qt.city_bridge import CityBridge
from axil.services.gateway_client import GatewayClient
from axil.services.operation_registry import build_registry

DIGEST = "b" * 64


class _Gateway:
    def __init__(self, result=None, delay: float = 0.0):
        self.operation_registry = build_registry(
            [{"operation": "fleet.status", "digest": DIGEST}]
        )
        self.result = result
        self.delay = delay
        self.calls: list[dict] = []

    async def invoke_operation(
        self, operation, digest, *, path, method="POST", payload=None
    ):
        self.calls.append(
            {"operation": operation, "digest": digest, "path": path, "payload": payload}
        )
        if self.delay:
            await asyncio.sleep(self.delay)
        return self.result


def _bridge(gateway, timeout=5.0):
    return CityBridge(
        gateway, operations=frozenset({"fleet.status", "fleet.other"}), timeout=timeout
    )


@pytest.mark.spec("AXIL-CLIENT-R022.3")
def test_bridge_refuses_unlisted_ops_and_maps_gateway_results(qapp):
    gateway = _Gateway(result={"status": "ok"})
    bridge = _bridge(gateway)

    assert json.loads(bridge.invoke("secret.op", "{}")) == {
        "error": {"code": "REFUSED"}
    }
    assert gateway.calls == []

    assert json.loads(bridge.invoke("fleet.status", '{"a": 1}')) == {"status": "ok"}
    assert gateway.calls[0]["digest"] == DIGEST
    assert gateway.calls[0]["payload"] == {"a": 1}

    # listed by the page but absent from the registry
    assert (
        json.loads(bridge.invoke("fleet.other", "{}"))["error"]["code"] == "UNAVAILABLE"
    )

    gateway.result = {"error": "x", "code": "CLIENT_UNAVAILABLE"}
    assert (
        json.loads(bridge.invoke("fleet.status", "{}"))["error"]["code"]
        == "UNAVAILABLE"
    )

    gateway.result = {"error": "denied", "code": "PLAN_EXPIRED"}
    assert json.loads(bridge.invoke("fleet.status", "{}")) == {
        "error": {"code": "REFUSED", "detail": "PLAN_EXPIRED"}
    }

    slow = _bridge(_Gateway(result={}, delay=0.5), timeout=0.05)
    assert json.loads(slow.invoke("fleet.status", "{}"))["error"]["code"] == "TIMEOUT"


@pytest.mark.spec("AXIL-CLIENT-R022.3")
def test_bridge_never_logs_params_or_results(qapp, caplog):
    gateway = _Gateway(result={"token": "result-secret"})
    with caplog.at_level("DEBUG"):
        _bridge(gateway).invoke("fleet.status", '{"k": "param-secret"}')
    assert "param-secret" not in caplog.text
    assert "result-secret" not in caplog.text
    assert GatewayClient is not None
