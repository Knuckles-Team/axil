"""CONCEPT:MERISTEM-ECO.connector.git-task-resolver
Fact extraction from a URL as a durable ingestion job."""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING, Any

from axil.services.operations import ArboraError, failure, value_of

if TYPE_CHECKING:
    from axil.services.gateway_client import GatewayClient


POLL_SECONDS = 2.0
POLL_LIMIT = 150


class ExtractionFacade:
    """Submit one extraction job and follow its state."""

    def __init__(self, client: GatewayClient) -> None:
        self._client = client

    async def submit_extraction(self, url: str, progress_cb=None) -> dict[str, Any]:
        """Queue ``fact_extract`` for ``url`` and wait for the job to end."""
        operations = self._client.operations
        try:
            queued = value_of(
                await operations.invoke(
                    "ingest.submissions.create",
                    {"kind": "fact_extract", "target": url},
                    write=True,
                )
            )
            job_id = str(queued.get("job_id", ""))
            job: dict[str, Any] = queued
            for _ in range(POLL_LIMIT):
                job = value_of(
                    await operations.invoke("ingest.jobs.status", {"job_id": job_id})
                )
                if job.get("state") not in ("queued", "running"):
                    break
                if progress_cb:
                    progress_cb(f"job {job.get('state')}")
                await asyncio.sleep(POLL_SECONDS)
        except ArboraError as error:
            return failure(error)
        return {
            "job_id": job_id,
            "state": job.get("state"),
            "reason": job.get("reason") or job.get("engine_code"),
        }
