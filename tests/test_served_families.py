"""Every repaired family sends its served operation and reads its answer."""

from __future__ import annotations

import asyncio

import pytest

from axil.services.backend_adapter import BackendAdapter
from tests.served import Served, client_for, ok, refused

pytestmark = pytest.mark.spec("AXIL-CLIENT-R035")


def _sent(served: Served) -> list[tuple[str, dict]]:
    return [(op, body) for op, body, _ in served.calls]


def test_fleet_tasks_and_approvals_are_read_and_decided() -> None:
    served = Served(
        fleet__status=[ok({"value": {"children": {"a-mcp": {"state": "UP"}}}})],
        agents__tasks__list=[ok({"value": {"items": [{"task_id": "t-1"}]}})],
        approvals__list=[ok({"items": [{"approval_id": "ap-1"}]})],
        approvals__get=[ok({"item": {"approval_id": "ap-1", "call": None}})],
        approvals__decide=[ok({"item": {"state": "approved"}})],
    )
    client = client_for(served)

    async def run():
        return (
            await client.fetch_fleet_status(),
            await client.fetch_agent_tasks(),
            await client.fetch_fleet_approvals(),
            await client.fetch_approval("ap-1"),
            await client.decide_approval("ap-1", "approved", "d" * 8, "seen"),
        )

    fleet, tasks, pending, item, decided = asyncio.run(run())
    assert fleet == {"children": {"a-mcp": {"state": "UP"}}}
    assert tasks == {"items": [{"task_id": "t-1"}]}
    assert pending == {"items": [{"approval_id": "ap-1"}]}
    assert item["item"]["approval_id"] == "ap-1"
    assert decided == {"item": {"state": "approved"}}
    assert _sent(served)[2:4] == [
        ("approvals.list", {"state": "pending", "limit": 50}),
        ("approvals.get", {"approval_id": "ap-1"}),
    ]
    assert _sent(served)[4][1] == {
        "approval_id": "ap-1",
        "decision": "approved",
        "plan_digest": "d" * 8,
        "reason": "seen",
    }
    assert served.calls[4][2]["idempotency-key"]


def test_usage_reads_project_the_served_values() -> None:
    served = Served(
        usage__read=[ok({"value": {"groups": [{"key": "m", "calls": 2}]}})],
        sessions__browse=[ok({"summary": {"indexed": 7}, "sessions": []})],
        skills__rank=[ok({"skills": [{"skill_ref": "s"}]})],
    )
    client = client_for(served)

    async def run():
        return (
            await client.fetch_usage_rollup(),
            await client.fetch_usage_sessions(),
            await client.fetch_skill_ranking(),
        )

    rollup, sessions, skills = asyncio.run(run())
    assert rollup["groups"][0]["calls"] == 2
    assert sessions == {"indexed": 7}
    assert skills == {"skills": [{"skill_ref": "s"}]}
    assert _sent(served)[:2] == [
        ("usage.read", {"group_by": "model"}),
        ("sessions.browse", {"page_size": 1}),
    ]
    ranked = _sent(served)[2][1]
    assert ranked["end_ms"] - ranked["start_ms"] == 30 * 24 * 3600 * 1000


@pytest.mark.parametrize(
    "answer",
    [[{"n": 1}], {"rows": [{"n": 1}]}, {"value": {"items": [{"n": 1}]}}],
)
def test_queries_send_text_and_find_the_rows(answer) -> None:
    served = Served(query__uql=[ok(answer)])
    adapter = BackendAdapter()
    adapter._gateway_client = client_for(served)
    assert asyncio.run(adapter.run_graph_query("MATCH ()")) == [{"n": 1}]
    assert _sent(served) == [("query.uql", {"text": "MATCH ()"})]


def test_a_refused_query_raises_with_the_served_code() -> None:
    served = Served(query__uql=[refused(403, "PERMISSION_DENIED")])
    adapter = BackendAdapter()
    adapter._gateway_client = client_for(served)
    with pytest.raises(RuntimeError, match="PERMISSION_DENIED"):
        asyncio.run(adapter.run_graph_query("MATCH ()"))


def test_federated_search_adds_the_registered_sources() -> None:
    served = Served(
        query__nl=[ok({"rows": [1, 2], "sources": [{"connector": "c"}]})],
        federation__sources__list=[ok({"value": {"sources": [{"name": "wiki"}]}})],
    )
    client = client_for(served)
    answer = asyncio.run(client.federated_search("who", top_k=1))
    assert answer["rows"] == [1]
    assert answer["registered"] == [{"name": "wiki"}]
    assert _sent(served)[0] == ("query.nl", {"text": "who"})


def test_an_extraction_is_queued_and_followed_to_its_state(monkeypatch) -> None:
    monkeypatch.setattr(
        "axil.services.gateway_extraction_facade.POLL_SECONDS", 0, raising=True
    )
    served = Served(
        ingest__submissions__create=[ok({"value": {"job_id": "j-1"}})],
        ingest__jobs__status=[
            ok({"value": {"state": "running"}}),
            ok({"value": {"state": "completed"}}),
        ],
    )
    client = client_for(served)
    seen: list[str] = []
    out = asyncio.run(client.submit_extraction("https://a.example", seen.append))
    assert out == {"job_id": "j-1", "state": "completed", "reason": None}
    assert seen == ["job running"]
    assert _sent(served)[0] == (
        "ingest.submissions.create",
        {"kind": "fact_extract", "target": "https://a.example"},
    )


def test_run_reads_name_the_run_and_the_aggregate() -> None:
    served = Served(
        runs__get=[ok({"value": {"status": "completed"}})],
        runs__metrics=[ok({"value": {"groups": []}})],
    )
    client = client_for(served)

    async def run():
        return (
            await client.run.fetch_run_summary("r-1"),
            await client.run.fetch_run_metrics(),
        )

    summary, metrics = asyncio.run(run())
    assert summary == {"result": {"status": "completed"}}
    assert metrics == {"result": {"groups": []}}
    assert _sent(served) == [
        ("runs.get", {"run_id": "r-1"}),
        ("runs.metrics", {"query": "cost", "group_by": "agent"}),
    ]


@pytest.mark.spec("AXIL-CLIENT-R001.2")
def test_dashboard_cards_and_figures_come_from_served_reads() -> None:
    children = {
        "b-mcp": {"state": "FAILED"},
        "a-mcp": {"state": "UP", "category": "Media", "title": "A"},
        "c-mcp": {"state": "UP", "breaker": "open"},
    }
    served = Served(
        fleet__status=[ok({"value": {"children": children}})],
        ecosystem__widgets__read=[
            ok({"rows": [{"label": "jobs", "value": 4}], "degraded": False}),
            refused(404, "NOT_FOUND"),
        ],
    )
    adapter = BackendAdapter()
    adapter._gateway_client = client_for(served)

    async def run():
        snapshot = await adapter.service_dashboard_snapshot()
        return snapshot, await adapter.service_figures(["a-mcp", "b-mcp"])

    snapshot, figures = asyncio.run(run())
    groups = snapshot["layout"]["groups"]
    assert [g["name"] for g in groups] == ["Media", "Connectors"]
    assert groups[0]["services"] == [{"id": "a-mcp", "name": "A"}]
    assert snapshot["data"]["b-mcp"]["status"] == "error"
    assert snapshot["data"]["c-mcp"]["status"] == "warning"
    answers = sorted(figures.values(), key=lambda a: "error" in a)
    assert answers[0]["fields"] == [{"label": "jobs", "value": "4"}]
    assert "NOT_FOUND" in answers[1]["error"]
    assert {body["widget"] for op, body in _sent(served)[1:]} == {"a_mcp", "b_mcp"}
