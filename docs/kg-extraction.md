# KG Extraction cockpit (MERISTEM-ECO.connector.git-task-resolver)

The **KG Extraction** sidebar tab (`axil/qt/extraction_cockpit.py`, view 12)
queues a fact extraction for a URL and shows the state of the job.

## What it does

- Enter a URL and click **Extract**.
- The status line shows the job and its state, and the reason when it fails.

## How it works

`GatewayClient.submit_extraction` sends `ingest.submissions.create` with
`kind` `fact_extract`, then reads `ingest.jobs.status` until the job ends.

Pasted text, live facts, the fact card and the JSONL download are offered when
Arbora serves them.
