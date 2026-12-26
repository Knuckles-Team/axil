"""The typed client: envelope, token, idempotency and the person's yes."""

from __future__ import annotations

import asyncio

import httpx
import pytest

from axil.services import operations
from axil.services.operations import (
    Cancelled,
    OperationsClient,
    PlanRequest,
    Refused,
    Unreachable,
)
from tests.served import Served, ok, refused

HELD = refused(
    428,
    "CONFIRMATION_REQUIRED",
    plan_ref="plan-1",
    op="approvals.decide",
    effect="write",
    expires_at_ms=1_800_000_000_000,
)


@pytest.fixture(autouse=True)
def _no_ambient_settings(monkeypatch):
    monkeypatch.delenv("ARBORA_TOKEN", raising=False)
    monkeypatch.delenv("ARBORA_URL", raising=False)
    monkeypatch.setattr(operations, "_default_confirmer", None)


def _client(served: Served, **kwargs) -> OperationsClient:
    return OperationsClient(transport=served.transport, **kwargs)


def _run(client, op, params=None, **kwargs):
    return asyncio.run(client.invoke(op, params, **kwargs))


@pytest.mark.spec("AXIL-CLIENT-R047")
def test_a_read_sends_no_key_and_no_authorization_without_a_token() -> None:
    served = Served(ops__doctor=[ok({"value": 1})])
    assert _run(_client(served), "ops.doctor") == {"value": 1}
    op, body, headers = served.calls[0]
    assert (op, body) == ("ops.doctor", {})
    assert "authorization" not in headers
    assert "idempotency-key" not in headers


@pytest.mark.spec("AXIL-CLIENT-R047")
def test_the_token_and_address_come_from_the_environment(monkeypatch) -> None:
    monkeypatch.setenv("ARBORA_TOKEN", "test-token")
    monkeypatch.setenv("ARBORA_URL", "https://arbora.example.test")
    served = Served(ops__doctor=[ok(None)])
    client = _client(served)
    _run(client, "ops.doctor", write=True)
    assert client.base_url == "https://arbora.example.test"
    headers = served.calls[0][2]
    assert headers["authorization"] == "Bearer test-token"
    assert headers["idempotency-key"]


@pytest.mark.spec("AXIL-CLIENT-R047")
def test_a_refusal_keeps_the_served_code_and_reason() -> None:
    served = Served(
        ops__doctor=[refused(403, "PERMISSION_DENIED", reason="needs ops:read")]
    )
    with pytest.raises(Refused) as caught:
        _run(_client(served), "ops.doctor")
    assert caught.value.code == "PERMISSION_DENIED"
    assert str(caught.value) == "refused (PERMISSION_DENIED): needs ops:read"


@pytest.mark.spec("AXIL-CLIENT-R047")
@pytest.mark.parametrize(
    "answer",
    [
        httpx.Response(302, headers={"location": "/elsewhere"}),
        httpx.Response(502, text="bad gateway"),
        httpx.Response(200, json={"status": "success"}),
    ],
)
def test_no_envelope_is_never_a_success(answer) -> None:
    client = OperationsClient(transport=httpx.MockTransport(lambda request: answer))
    with pytest.raises(Unreachable):
        _run(client, "ops.doctor")


@pytest.mark.spec("AXIL-CLIENT-R048")
def test_a_yes_sends_the_same_parameters_and_key_with_the_plan() -> None:
    served = Served(approvals__decide=[HELD, ok({"changed": True})])
    asked: list[PlanRequest] = []

    async def yes(plan: PlanRequest) -> bool:
        asked.append(plan)
        return True

    params = {"approval_id": "a", "decision": "approved"}
    result = _run(_client(served, confirm=yes), "approvals.decide", params, write=True)

    assert result == {"changed": True}
    assert asked == [
        PlanRequest("approvals.decide", "write", params, 1_800_000_000_000)
    ]
    first, second = served.calls
    assert first[1] == second[1] == params
    assert first[2]["idempotency-key"] == second[2]["idempotency-key"]
    assert "arbora-plan-ref" not in first[2]
    assert second[2]["arbora-plan-ref"] == "plan-1"


@pytest.mark.spec("AXIL-CLIENT-R048")
def test_a_no_sends_nothing_more() -> None:
    served = Served(approvals__decide=[HELD])

    async def no(plan: PlanRequest) -> bool:
        return False

    with pytest.raises(Cancelled):
        _run(_client(served, confirm=no), "approvals.decide", {}, write=True)
    assert len(served.calls) == 1


@pytest.mark.spec("AXIL-CLIENT-R048")
def test_without_anyone_to_ask_the_write_stays_refused() -> None:
    served = Served(approvals__decide=[HELD])
    with pytest.raises(Refused, match="CONFIRMATION_REQUIRED"):
        _run(_client(served), "approvals.decide", {}, write=True)
    assert len(served.calls) == 1


@pytest.mark.spec("AXIL-CLIENT-R048")
def test_a_hold_without_a_plan_asks_for_one_first() -> None:
    served = Served(
        agents__run=[
            refused(428, "CONFIRMATION_REQUIRED", reason="autonomy"),
            HELD,
            ok({"value": {}}),
        ]
    )

    async def yes(plan: PlanRequest) -> bool:
        assert plan.params == {"message": {}}
        return True

    _run(_client(served, confirm=yes), "agents.run", {"message": {}}, write=True)

    bodies = [body for _, body, _ in served.calls]
    assert bodies == [
        {"message": {}},
        {"message": {}, "require_plan": True},
        {"message": {}, "require_plan": True},
    ]
    assert served.calls[2][2]["arbora-plan-ref"] == "plan-1"
    assert len({headers["idempotency-key"] for _, _, headers in served.calls}) == 1
