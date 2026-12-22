# Run reads contract

Provider: arbora ARBORA-OPS-R021.4.5
Consumer: axil AXIL-CLIENT-R019.1

## Wire shape

The client calls `runs.get` with one `run_id` and reads `result.value`: `run_id`, `availability`, `status`, `usage.cost_used` and `current_plan.snapshot`. A missing field means unavailable. A measured zero is a value.

It calls `runs.metrics` with `query: "cost"` and `group_by: "agent"` and shows each group as its key, its cost per solved run and its count. An abstaining answer shows unavailable.

## Refusal codes

- A denied or timed-out read: the client clears all protected values of the previous run and shows unavailable with the served reason.
- Expired, wrong-run or regressing `current_plan` snapshot: the client shows no items and no edit controls.

## Owner rows

- Provider rows: arbora ARBORA-OPS-R021.4.5 (per-run fields), arbora ARBORA-OPS-R021.4.6 (registration and generated client).
- Consumer rows: axil AXIL-CLIENT-R019.1 to AXIL-CLIENT-R019.6.
