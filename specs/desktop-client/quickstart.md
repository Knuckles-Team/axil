# AXIL-CLIENT quickstart

Run the served proofs of the client from the repository root.

## Dashboard reads and lifecycle (R001.2, R001.3)

```bash
QT_QPA_PLATFORM=offscreen uv run pytest tests/test_served_families.py tests/test_service_dashboard_async.py
```

Expected: served cards and figures and cancellation cleanup pass.

## Served operations and the contract (R002, R005.1, R005.2, R047)

```bash
AXIL_ARBORA_CONTRACT=openapi.json uv run pytest tests/test_served_addresses.py tests/test_served_operations.py
```

`openapi.json` is the document an Arbora serves at `/openapi.json`. Expected: every address and operation is published; a refusal and a redirect keep their own result.

## Run view (R019.1 to R019.6, planned)

```bash
QT_QPA_PLATFORM=offscreen uv run pytest tests/test_run_view.py
```

Expected once built: a served fixture renders summary, configuration, context, cost and an available plan.

## Native IDE panel (R030.1 to R030.7, planned)

```bash
QT_QPA_PLATFORM=offscreen uv run pytest tests/test_ide_view.py tests/test_ide_bridge.py tests/test_ide_local_host.py tests/test_ide_desktop.py tests/test_ide_windows.py tests/test_ide_vendor.py tests/test_ide_acceptance.py
```

Expected once built: the panel loads the verified embed lazily and refuses unlisted operations. The page sees no credential. Quit stops the loopback child.
