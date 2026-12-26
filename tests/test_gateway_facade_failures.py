"""Every gateway facade method answers a failed transport with a typed result.

A timeout, a disconnect or an exception from the underlying SDK must never
reach the Qt event loop and must never read as a success.
"""

from __future__ import annotations

import httpx
import pytest

from axil.services.gateway_client import GatewayClient
from tests.served import Served, client_for, ok

_FAILURES = [
    pytest.param(httpx.ReadTimeout("timed out"), id="timeout"),
    pytest.param(httpx.ConnectError("disconnected"), id="disconnect"),
    pytest.param(RuntimeError("sdk failure"), id="sdk-exception"),
]

# (flat method name, positional arguments)
_FACADE_CALLS = [
    ("fetch_specialists", ()),
    ("run_health_check", ()),
    ("fetch_autocomplete_suggestions", ("ag",)),
    ("execute_slash_command", ("/help",)),
    ("stream_copilot_query", ("hi",)),
    ("fetch_fleet_status", ()),
    ("fetch_agent_tasks", ()),
    ("fetch_fleet_approvals", ()),
    ("fetch_approval", ("approval-1",)),
    ("decide_approval", ("approval-1", "denied", "digest", "no")),
    ("fetch_usage_rollup", ()),
    ("fetch_usage_sessions", ()),
    ("fetch_skill_ranking", ()),
    ("graph_query", ("MATCH ()",)),
    ("nl_query", ("who",)),
    ("federated_search", ("who",)),
    ("submit_extraction", ("https://a.example",)),
    ("transcribe_voice", (b"x",)),
]


def _client(error: Exception) -> GatewayClient:
    client = GatewayClient("http://localhost:8000", allow_insecure_http=True)

    def _fail(request: httpx.Request) -> httpx.Response:
        raise error

    client.operations.transport = httpx.MockTransport(_fail)
    return client


def _is_success_payload(value: object) -> bool:
    """A failed call must come back empty, or carry an error/offline marker."""
    if isinstance(value, dict):
        return bool(value) and not any(k in value for k in ("error", "result"))
    if isinstance(value, list):
        return bool(value)
    return value is not None


@pytest.mark.asyncio
@pytest.mark.spec("AXIL-CLIENT-R005.3")
@pytest.mark.parametrize("error", _FAILURES)
@pytest.mark.parametrize(("method", "args"), _FACADE_CALLS)
async def test_facade_method_returns_typed_result_on_failure(
    method, args, error
) -> None:
    client = _client(error)
    result = await getattr(client, method)(*args)
    assert not _is_success_payload(result), f"{method} reported success on {error!r}"


@pytest.mark.asyncio
@pytest.mark.spec("AXIL-CLIENT-R005.3")
async def test_healthy_transport_is_not_mistaken_for_a_failure() -> None:
    served = Served(skills__rank=[ok({"skills": [{"skill_ref": "s"}]})])
    assert _is_success_payload(await client_for(served).fetch_skill_ranking())
