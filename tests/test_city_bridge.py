"""City bridge tests (AXIL-CLIENT-R022.3)."""

from __future__ import annotations

import json

import httpx
import pytest

from axil.qt.city_bridge import CityBridge
from tests.served import Served, client_for, ok, refused

_HELD = refused(
    428,
    "CONFIRMATION_REQUIRED",
    plan_ref="p-1",
    op="city.write",
    effect="write",
    expires_at_ms=0,
)


def _bridge(served: Served, **kwargs) -> CityBridge:
    return CityBridge(
        client_for(served),
        operations=frozenset({"fleet.status", "city.write", "approvals.decide"}),
        **kwargs,
    )


@pytest.mark.spec("AXIL-CLIENT-R022.3")
def test_bridge_refuses_unlisted_ops_and_maps_answers(qapp):
    served = Served(
        fleet__status=[ok({"n": 1}), refused(403, "PERMISSION_DENIED")],
    )
    bridge = _bridge(served)

    assert json.loads(bridge.invoke("secret.op", "{}")) == {
        "error": {"code": "REFUSED"}
    }
    assert json.loads(bridge.invoke("approvals.decide", "{}"))["error"] == {
        "code": "REFUSED",
        "detail": "DECIDE_IN_FLEET_SUPERVISOR",
    }
    assert served.calls == []
    assert json.loads(bridge.invoke("fleet.status", '{"a": 1}')) == {"n": 1}
    assert served.calls[0][:2] == ("fleet.status", {"a": 1})
    assert json.loads(bridge.invoke("fleet.status", "{}")) == {
        "error": {"code": "REFUSED", "detail": "PERMISSION_DENIED"}
    }


@pytest.mark.spec("AXIL-CLIENT-R022.4")
@pytest.mark.spec("AXIL-CLIENT-R048")
def test_a_held_city_write_is_sent_again_only_after_a_yes(qapp):
    asked = []
    served = Served(city__write=[_HELD, _HELD, ok({"saved": True})])

    def answer(plan):
        asked.append(plan)
        return len(asked) > 1

    bridge = _bridge(served, ask=answer)
    first = json.loads(bridge.invoke("city.write", '{"name": "x"}'))
    assert first["error"] == {"code": "REFUSED", "detail": "CANCELLED"}
    assert len(served.calls) == 1

    assert json.loads(bridge.invoke("city.write", '{"name": "x"}')) == {"saved": True}
    assert asked[-1].params == {"name": "x"}
    held, sent = served.calls[1], served.calls[2]
    assert sent[1] == held[1] == {"name": "x"}
    assert sent[2]["arbora-plan-ref"] == "p-1"
    assert sent[2]["idempotency-key"] == held[2]["idempotency-key"]


@pytest.mark.spec("AXIL-CLIENT-R022.3")
def test_bridge_never_logs_params_or_results(qapp, caplog):
    served = Served(fleet__status=[ok({"token": "result-secret"})])
    with caplog.at_level("DEBUG"):
        _bridge(served).invoke("fleet.status", '{"k": "param-secret"}')
    assert "param-secret" not in caplog.text
    assert "result-secret" not in caplog.text
    assert httpx is not None
