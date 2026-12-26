"""One message to the assistant through ``agents.run``, and its answer.

``agents.run`` waits for the run and returns the task; the reply is the text of
the task's artifacts. A run that is still going is followed with
``agents.tasks.get``, which states no reply text, so the reply is then read by
sending the same message with the same idempotency key: Arbora answers a
finished task again and runs nothing twice.
"""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import Callable
from typing import Any

from axil.services.operations import ArboraError, OperationsClient

RUN_TIMEOUT = 330.0
POLL_SECONDS = 2.0
POLL_LIMIT = 150
_GOING = frozenset({"submitted", "working"})
_RECORD_GOING = frozenset({"queued", "active"})


class NoAnswer(ArboraError):
    """The run gave no reply; the message says what happened to it."""

    code = "NO_ANSWER"


def _message(text: str, context_id: str, agent_name: str | None) -> dict[str, Any]:
    metadata: dict[str, Any] = {"execution_profile": "chat"}
    if agent_name:
        metadata["agent_name"] = agent_name
    return {
        "role": "user",
        "kind": "message",
        "messageId": uuid.uuid4().hex,
        "contextId": context_id,
        "parts": [{"kind": "text", "text": text}],
        "metadata": metadata,
    }


def _task(result: Any) -> dict[str, Any]:
    value = result.get("value") if isinstance(result, dict) else None
    if not isinstance(value, dict) or not isinstance(value.get("status"), dict):
        raise NoAnswer("arbora answered with no agent task")
    return value


def reply_text(task: dict[str, Any]) -> str:
    """The text parts of the task's reply artifacts."""
    return "\n".join(
        str(part.get("text", ""))
        for artifact in task.get("artifacts") or []
        for part in (artifact or {}).get("parts") or []
        if part.get("kind") == "text"
    ).strip()


def _answer(task: dict[str, Any]) -> str:
    state = str(task["status"].get("state"))
    run = f"task {task.get('id')}"
    if state == "completed":
        text = reply_text(task)
        if text:
            return text
        raise NoAnswer(f"the run completed with no reply text ({run})")
    if state == "input-required":
        raise NoAnswer(f"the run waits for an approval ({run})")
    served = (task.get("metadata") or {}).get("arbora") or {}
    code = served.get("errorCode")
    raise NoAnswer(f"the run ended as {state}: {code or 'no cause given'} ({run})")


async def _follow(client: OperationsClient, task_id: str, progress) -> None:
    for _ in range(POLL_LIMIT):
        record = await client.invoke("agents.tasks.get", {"task_id": task_id})
        value = record.get("value") if isinstance(record, dict) else None
        if not isinstance(value, dict) or value.get("state") not in _RECORD_GOING:
            return
        state = value["state"]
        if progress:
            progress(f"agent run {state}, step {value.get('step', 0)}")
        await asyncio.sleep(POLL_SECONDS)
    raise NoAnswer(f"the run is still going (task {task_id})")


async def ask(
    client: OperationsClient,
    text: str,
    *,
    context_id: str,
    agent_name: str | None = None,
    progress: Callable[[str], None] | None = None,
) -> str:
    """Send one message and return the agent's reply."""
    params = {"message": _message(text, context_id, agent_name)}
    key = uuid.uuid4().hex

    async def run() -> dict[str, Any]:
        return _task(
            await client.invoke(
                "agents.run",
                params,
                write=True,
                idempotency_key=key,
                timeout=RUN_TIMEOUT,
            )
        )

    task = await run()
    if task["status"].get("state") in _GOING:
        await _follow(client, str(task.get("id")), progress)
        task = await run()
    return _answer(task)
