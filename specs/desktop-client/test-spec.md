# AXIL-CLIENT test specification

| Requirement | Layer and fixture | Expected positive result | Required negative proof |
|---|---|---|---|
| AXIL-CLIENT-R001 | Source-tree scan over `axil/` | No file imports `meristem` | Any file importing `meristem` (or `from meristem...`) fails the scan |
| AXIL-CLIENT-R002 | Unit test against the gateway facade's operation-invocation path with a fake installed registry | A known, registered operation with valid input produces one request | An unknown operation id, and a registry/digest mismatch, make zero network requests and return a typed unavailable result |
| AXIL-CLIENT-R003 | `GatewayClient.__init__` and `_bounded_body` with parametrized URLs and `httpx.Response` streams | A valid `https://` or loopback `http://` endpoint constructs the client; a response under the limit is returned | A URL with embedded credentials, a query/fragment, a non-http(s) scheme, or non-opted-in remote plaintext raises `ValueError`; a streamed or declared-oversize response raises `RuntimeError` |
| AXIL-CLIENT-R004 | `AgentBridgeWorker`/`AgentRunnable` signal contract with a fake async callable | `started`, `progress`, and `finished` signals fire in order with the callable's result | An exception raised inside the async callable emits `error` and never raises out of `run()` |
| AXIL-CLIENT-R005 | Gateway facade methods (`stream_copilot_query`, `fetch_specialists`, `run_health_check`, etc.) against a fake/mock transport that times out, disconnects, or raises | Success path returns the typed `{"result": ...}` payload | Timeout, disconnect, and raised-exception paths each return a typed offline/error payload, never an uncaught exception |
| AXIL-CLIENT-R006 | Fleet Supervisor `_grant` against a fake gateway/worker. | A grant issues exactly one `grant_approval(approval_id)` gateway call. The view refreshes from its response. | No code marks approval granted before that round trip completes. No tool passes `ToolGuardDialog` before completion. |
| AXIL-CLIENT-R007 | `TerminalWidget`/`TerminalBridge` instantiation; `Axil.switch_view` | Terminal widget and bridge construct cleanly; navigating to the terminal view starts its shell exactly once | Re-navigating to the terminal view does not start a second shell process |
| AXIL-CLIENT-R008 | `Axil.switch_view` walked over every secondary view index | Each panel attribute is `None` before first visit, is constructed and swapped into the stack on first visit, and is reused (not reconstructed) on a second visit; only the active sidebar button loses its transparent styling | Navigating to an index twice does not re-instantiate or re-import the panel |
| AXIL-CLIENT-R009 | `VoicePanel` fed synthetic recorder/gateway responses | A successful transcription renders the returned text | No-device, each mapped `QMediaRecorder.Error`, a gateway `unavailable` response, and a generic gateway error each render a distinct message |
| AXIL-CLIENT-R010 | `AxilDaemon` signal wiring; `Axil.closeEvent` | Each tray action (show/terminal/health-check/exit) triggers its bound window method | Closing the main window while the tray icon is visible hides the window and leaves the process running; exiting via the tray stops the daemon and allows the close |
| AXIL-CLIENT-R011 | `WidgetSchemaMapper.build_deck` / `AgentControlPanel` with synthetic specialist records | A `skills` list produces one input field per skill; a specialist with no capabilities produces the `task_query` fallback field | A malformed or empty specialist list produces an empty deck rather than a crash |
| AXIL-CLIENT-R012 | PyInstaller onefile build, Inno Setup compile, and a lint of the Linux desktop-entry/control file, each against a tagged revision | Each artifact builds without error and the resulting entry point launches the cockpit window | A build against a revision with a missing/renamed entry point or icon path fails the build step, not the launch |
| AXIL-CLIENT-R013 | Unit test comparing `axil/qt/colors.py` with generator output | Regenerated file is byte-identical | A hand-edited constant fails |
| AXIL-CLIENT-R014 | Offscreen Qt test of `FinanceCockpitPanel` with a fake failing gateway | Panel shows the unavailable state | A gateway exception never escapes |
| AXIL-CLIENT-R015 | Packaging test reading `axil/skills/axil-development/SKILL.md` | Front matter parses and the file ships in the wheel | Missing front matter fails |
| AXIL-CLIENT-R016 | Parse `.pre-commit-config.yaml` and `pyproject.toml` | All required hook ids and tool sections exist | A removed hook id fails |
| AXIL-CLIENT-R017 | Parse `mkdocs.yml` and list `docs/` | Every page is in nav | A page absent from nav fails |
| AXIL-CLIENT-R018 | Read `AGENTS.md` headings | Required headings exist in order | A missing heading fails |

## Negative and boundary cases

- Invalid or hostile transport configuration (credentials embedded in the gateway URL,
  non-loopback plaintext, oversized or truncated responses) is rejected before or during
  the request, never after rendering partial data.
- An Arbora operation or specialist invocation with malformed, missing, or oversized input
  is rejected locally before any network effect (mirrors the extraction-request and
  job-id validation already enforced in `gateway_client.py`).
- An approval or tool-authorization action can be rejected (not only granted); a rejection
  must not execute the underlying action.
- Every panel must remain interactive (no modal deadlock, no unhandled exception dialog)
  after its backing gateway call fails.
- Idempotency: repeated navigation to the same view, and repeated grant/health-check/refresh
  clicks, must not accumulate duplicate panels, duplicate shells, or duplicate in-flight
  requests beyond what the user explicitly triggered.

## Quality and release proof

- Run `pytest` (unit + `pytest-qt` + `pytest-asyncio` markers), `ruff check`, and `mypy`
  against the exact public revision; capture the revision, environment, and pass/fail in
  `status.json`.
- Run the source-tree import-seam scan (`tests/test_backend_adapter_seam.py`) and the
  gateway-client security suite (`tests/security/test_gateway_client_security.py`) as part
  of the same gate; a source test pass alone does not serve acceptance without the packaging
  and live-gateway receipts below.
- Build and run packaged artifacts from a tagged revision: PyInstaller onefile, Windows installer and Linux desktop entry.
  Confirm that the entry point opens the cockpit with a reachable and an unreachable Arbora gateway.
- Record configured CCCC, `jscpd`, and Dupehound ecosystem checks if present in this
  repository's tracked configuration; where absent, record that as an acceptance gap
  rather than an unconfigured pass.

No manual-only proof substitutes for the negative tests above. If a live Arbora gateway
is unavailable, keep the approval and registry-validation requirements' acceptance pending
rather than requiring private infrastructure to run the baseline tests.

## Planned run-surface acceptance

These tests are planned, not execution receipts. Each test must bind its exact requirement ID.
Each case must enter the production UI, existing client, and a served Arbora operation fixture.
A mocked widget value alone must not count as served evidence.

| Requirement | Planned test | Positive served requirement | Negative served requirement |
|---|---|---|---|
| AXIL-CLIENT-R019.1 | `tests/test_run_view.py::test_run_read_uses_arbora_operations` | A selected run must render through the served operation and existing client. | Absent registration, timeout or denial must show unavailable without direct engine calls. |
| AXIL-CLIENT-R019.2 | `tests/test_run_view.py::test_harness_config_shown` | A committed configuration must retain its reference and values through the client. | Missing or inaccessible configuration must not use defaults or the latest configuration. |
| AXIL-CLIENT-R019.3 | `tests/test_run_view.py::test_context_and_cost_shown` | Measured zero must render as zero; aggregate cost must retain its solved-task label. | Null values must show unavailable; zero-solved abstention must not render zero cost. |
| AXIL-CLIENT-R019.4 | `tests/test_run_view.py::test_plan_read_only` | A fresh matching snapshot must preserve item order, revision and AU statuses. | Expired, wrong-run, regressing or unavailable snapshots must reveal no items or edit controls. |
| AXIL-CLIENT-R019.5 | `tests/test_run_view.py::test_termination_reasons_distinct` | Each of final_answer, context_overflow, stuck, step_budget and error must have its own label. | Unknown or missing reasons must show unavailable; overflow and stuck must not collapse to generic failure. |
| AXIL-CLIENT-R019.6 | `tests/test_run_view.py::test_run_surface_end_to_end` | A served fixture must render summary, configuration, context, cost and an available plan. | Denied reads after success must clear prior protected values; the UI must stay responsive without fabricated data. |

## Source quality acceptance

| ID | Acceptance evidence |
|---|---|
| `AXIL-CLIENT-R020` | All child tests must pass through their owning production or tooling entry points. |
| `AXIL-CLIENT-R020.1` | Planned `tests/test_source_quality.py::test_source_quality_1` must enter the owning path and prove the requirement. |
| `AXIL-CLIENT-R020.2` | Planned `tests/test_source_quality.py::test_source_quality_2` must enter the owning path and prove the requirement. |
| `AXIL-CLIENT-R020.3` | Planned `tests/test_source_quality.py::test_source_quality_3` must enter the owning path and prove the requirement. |
| `AXIL-CLIENT-R020.4` | Planned `tests/test_source_quality.py::test_source_quality_4` must enter the owning path and prove the requirement. |
| `AXIL-CLIENT-R020.5` | Planned `tests/test_source_quality.py::test_source_quality_5` must enter the owning path and prove the requirement. |
| `AXIL-CLIENT-R020.6` | Planned `tests/test_source_quality.py::test_source_quality_6` must enter the owning path and prove the requirement. |
| `AXIL-CLIENT-R020.7` | Planned `tests/test_source_quality.py::test_source_quality_7` must enter the owning path and prove the requirement. |
| `AXIL-CLIENT-R020.8` | Planned `tests/test_source_quality.py::test_source_quality_8` must enter the owning path and prove the requirement. |
| `AXIL-CLIENT-R020.9` | Planned `tests/test_source_quality.py::test_source_quality_9` must enter the owning path and prove the requirement. |
| `AXIL-CLIENT-R020.10` | Planned `tests/test_source_quality.py::test_source_quality_10` must enter the owning path and prove the requirement. |
| `AXIL-CLIENT-R020.11` | Planned `tests/test_source_quality.py::test_source_quality_11` must enter the owning path and prove the requirement. |
| `AXIL-CLIENT-R020.12` | Planned `tests/test_source_quality.py::test_source_quality_12` must enter the owning path and prove the requirement. |
| `AXIL-CLIENT-R020.13` | Planned `tests/test_source_quality.py::test_source_quality_13` must enter the owning path and prove the requirement. |
| `AXIL-CLIENT-R020.14` | Planned `tests/test_source_quality.py::test_source_quality_14` must enter the owning path and prove the requirement. |
| `AXIL-CLIENT-R020.15` | Planned `tests/test_source_quality.py::test_source_quality_15` must enter the owning path and prove the requirement. |
| `AXIL-CLIENT-R020.16` | Planned `tests/test_source_quality.py::test_source_quality_16` must enter the owning path and prove the requirement. |
| `AXIL-CLIENT-R020.17` | Planned `tests/test_source_quality.py::test_source_quality_17` must enter the owning path and prove the requirement. |
| `AXIL-CLIENT-R020.18` | Planned `tests/test_source_quality.py::test_source_quality_18` must enter the owning path and prove the requirement. |
| `AXIL-CLIENT-R020.19` | Planned `tests/test_source_quality.py::test_source_quality_19` must enter the owning path and prove the requirement. |
| `AXIL-CLIENT-R020.20` | Planned `tests/test_source_quality.py::test_source_quality_20` must enter the owning path and prove the requirement. |
| `AXIL-CLIENT-R020.21` | Planned `tests/test_source_quality.py::test_source_quality_21` must enter the owning path and prove the requirement. |
| `AXIL-CLIENT-R020.22` | Planned `tests/test_source_quality.py::test_source_quality_22` must enter the owning path and prove the requirement. |
| `AXIL-CLIENT-R020.23` | Planned `tests/test_source_quality.py::test_source_quality_23` must enter the owning path and prove the requirement. |
| `AXIL-CLIENT-R020.24` | Planned `tests/test_source_quality.py::test_source_quality_24` must enter the owning path and prove the requirement. |
| `AXIL-CLIENT-R020.25` | Planned `tests/test_source_quality.py::test_source_quality_25` must enter the owning path and prove the requirement. |
| `AXIL-CLIENT-R020.26` | Planned `tests/test_source_quality.py::test_source_quality_26` must enter the owning path and prove the requirement. |
| `AXIL-CLIENT-R020.27` | Planned `tests/test_source_quality.py::test_source_quality_27` must enter the owning path and prove the requirement. |
| `AXIL-CLIENT-R020.28` | Planned `tests/test_source_quality.py::test_source_quality_28` must enter the owning path and prove the requirement. |
| `AXIL-CLIENT-R020.29` | Planned `tests/test_source_quality.py::test_source_quality_29` must enter the owning path and prove the requirement. |
| `AXIL-CLIENT-R020.30` | Planned `tests/test_source_quality_scored.py::test_source_quality_30` must measure this criterion through the quality-check entry point. |
| `AXIL-CLIENT-R020.31` | Planned `tests/test_source_quality_scored.py::test_source_quality_31` must measure this criterion through the quality-check entry point. |
| `AXIL-CLIENT-R020.32` | Planned `tests/test_source_quality_scored.py::test_source_quality_32` must measure this criterion through the quality-check entry point. |
| `AXIL-CLIENT-R020.33` | Planned `tests/test_source_quality_scored.py::test_source_quality_33` must measure this criterion through the quality-check entry point. |
| `AXIL-CLIENT-R020.34` | Planned `tests/test_source_quality_scored.py::test_source_quality_34` must measure this criterion through the quality-check entry point. |
| `AXIL-CLIENT-R020.35` | Planned `tests/test_source_quality_scored.py::test_source_quality_35` must measure this criterion through the quality-check entry point. |
| `AXIL-CLIENT-R020.36` | Planned `tests/test_source_quality_scored.py::test_source_quality_36` must measure this criterion through the quality-check entry point. |
| `AXIL-CLIENT-R020.37` | Planned `tests/test_source_quality_scored.py::test_source_quality_37` must measure this criterion through the quality-check entry point. |
| `AXIL-CLIENT-R020.38` | Planned `tests/test_source_quality_scored.py::test_source_quality_38` must measure this criterion through the quality-check entry point. |
| `AXIL-CLIENT-R020.39` | Planned `tests/test_source_quality_scored.py::test_source_quality_39` must measure this criterion through the quality-check entry point. |
| `AXIL-CLIENT-R020.40` | Planned `tests/test_source_quality_scored.py::test_source_quality_entry_wiring` must enter the installed command against an authorized served fixture. |
| `AXIL-CLIENT-R020.41` | Planned `tests/test_source_quality_scored.py::test_source_quality_served_entry` must enter the installed command against an authorized served fixture. |

## Served dashboard acceptance

R001.1 retains the original adapter-seam obligation and source scan. R001.2 binds tests/test_service_dashboard_transport.py: exact public routes, headers, widget projection, redirects, status errors, malformed payloads and transport closure on cancellation. R001.3 binds tests/test_service_dashboard_async.py. It checks worker-thread dispatch, single concurrent refresh, refusal clearing, successful retry and cleanup/late-result safety. R016.2 also binds test_canonical_shared_guardrails_preserve_client_boundary. These are controlled fixtures, not a live-server or release receipt. A fetch still queued for a pool thread when the panel closes is taken back and finishes at once; the dashboard tests inject the panel's snapshot source and synchronise on the worker's `finished` signal, never on the shared backend adapter or a wall-clock wait.

## Qt lifetime acceptance

R004.2 binds both test_agent_bridge_worker.py tests. R010.2 binds test_output_wrapper_lifecycle.py. They cover queued signal lifetime and stream ownership, not all dispatch or tray behavior. R004.1 and R010.1 retain their original obligations.

R016.1 binds the existing docs-hook regression. R016.2 binds the shared-guardrail regression and requires actual full pre-commit execution.

R001.3 also launches isolated Qt processes that quit during delayed and stalled fetch cleanup. Both must finish the worker and exit without a running-thread abort. The delayed case must finish its finalizer.

## Scoped graph-client failure evidence

AXIL-CLIENT-R005.1 binds `test_typed_failed_operation_keeps_its_own_error` and `test_non_envelope_gateway_error_still_reads_as_unavailable` in `tests/test_graph_query_wiring.py`. AXIL-CLIENT-R005.2 binds `test_redirect_envelopes_are_rejected_without_following` and its ten cases. These tests use the production client and adapter with a recording HTTP transport, not a live gateway or Qt UI. Other generic R005 failure paths remain separate qualification work.

R005.3 retains the prior generic R005 obligation and its LANDED state with no test evidence. The generated R005 rollup must not promote that unresolved coverage from the two scoped children.

| AXIL-CLIENT-R016.3 | Execute the CI setup command with recording package-manager executables | Frozen test-extra sync, Qt libraries, offscreen rendering and supported audio backend precede full tests | Missing declared test extra, unfrozen sync, absent Qt setup or a disabled test scope fails the regression |

## Row coverage entries

| Test ID | Requirement | Level | Setup and input | Expected observation | Evidence |
|---|---|---|---|---|---|
| T-101 | AXIL-CLIENT-R002.1 | Unit | `build_registry` over valid and malformed entries | Valid entries build; malformed or duplicate entries raise `OperationRegistryError` | tests/test_operation_registry.py |
| T-102 | AXIL-CLIENT-R004.1 | Qt unit | `AgentBridgeWorker.run_agent_task` with a fake async callable | Started, progress and finished signals fire in order; an exception emits only the error signal | tests/test_agent_bridge_worker.py |
| T-103 | AXIL-CLIENT-R005.3 | Async unit | Facade methods against a transport that times out, disconnects or raises | A typed offline result returns and no exception reaches the event loop; planned for the facade methods without a test today | tests/test_gateway_client_copilot.py |
| T-104 | AXIL-CLIENT-R010.1 | Qt unit | `AxilDaemon` signals and `Axil.closeEvent` | Each tray action calls its bound window method; closing hides the window while the tray is active | tests/test_axil_window.py |
| T-105 | AXIL-CLIENT-R012.1 | Unit | `build_manifest` with complete and incomplete targets | Complete manifest builds; each refusal case raises `PackagingManifestError` | tests/test_packaging_manifest.py |
| T-106 | AXIL-CLIENT-R012.2 | Build | PyInstaller onefile, Inno Setup compile and Linux desktop-entry lint at a tagged revision; planned | Each artifact builds and the entry point launches the cockpit | planned |
| T-107 | AXIL-CLIENT-R014 | Offscreen Qt | `FinanceCockpitPanel` with a failing fake gateway; planned in tests/test_finance_cockpit.py | The panel shows the unavailable state and no gateway error escapes | planned |
| AXIL-CLIENT-R021 | Unit test over `pyproject.toml` | The table declares existing paths, a supported language and mode `staged` | A table without paths, or a path that is not a directory, fails the test |
| AXIL-CLIENT-R022 | tests/test_city_view.py::test_city_view_loads_the_vendored_embed_and_reads_through_the_gateway | planned; the owning change adds the test file | The cockpit hosts the Arbora City view (rollup). |
| AXIL-CLIENT-R022.1 | tests/test_city_vendor.py::test_vendor_unpacks_the_embed_and_refuses_a_bad_digest | planned; the owning change adds the test file | The city embed is vendored into the wheel at build time. |
| AXIL-CLIENT-R022.2 | tests/test_city_view.py::test_city_widget_injects_the_host_and_loads_lazily | planned; the owning change adds the test file | `CityWidget` loads the embed in a web view. |
| AXIL-CLIENT-R022.3 | tests/test_city_bridge.py::test_bridge_refuses_unlisted_ops_and_maps_gateway_results | planned; the owning change adds the test file | `CityBridge` forwards only listed operations to the gateway. |
| AXIL-CLIENT-R022.4 | tests/test_city_view.py::test_confirm_sends_execute_and_cancel_sends_nothing | planned; the owning change adds the test file | City writes confirm in a native dialog. |
| AXIL-CLIENT-R023.1 | tests/test_world_facade.py::test_the_facade_swallows_transport_and_passes_refusals_through | The facade reaches its operation id, passes a served refusal through with its own code and reason, and swallows a transport error into a typed offline result. |
| AXIL-CLIENT-R023.2 | tests/test_world_panel.py::test_the_panel_renders_the_envelope_and_its_honest_states | The panel renders the served envelope as rows; offline, refusal and empty answers are honest status lines. |
| AXIL-CLIENT-R023.3 | tests/test_world_facade.py::test_an_arbora_without_the_world_family_refuses_unknown_op | A 404 `UNKNOWN_OP` envelope raises the named refusal; a non-envelope 502 raises the transport error. |
| AXIL-CLIENT-R023 | tests/test_world_panel.py (rollup) | The rollup holds when both children hold. |

## Failure modes

The matrix covers the rows a change adds or edits. A cell names the covering row or gives the reason it does not apply.

| Row | Invalid input | Missing dependency | Concurrency or race | Partial failure | Retry and idempotency | Timeout or limit | Authz boundary | Upgrade, migration, rollback |
|---|---|---|---|---|---|---|---|---|
| `AXIL-CLIENT-R001.3` | `AXIL-CLIENT-R001.3` (a refusal clears the cards) | `AXIL-CLIENT-R001.2` (an unreachable gateway is a fetch error) | `AXIL-CLIENT-R001.3` (refresh while busy, close while queued or running, a late reply) | `AXIL-CLIENT-R001.3` (a refusal clears stale cards) | `AXIL-CLIENT-R001.3` (a retry after a refusal recovers) | `AXIL-CLIENT-R001.3` (cleanup at quit is bounded) | n/a: the panel reads through the client boundary only | n/a: no stored state |
