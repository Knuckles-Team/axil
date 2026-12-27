# AXIL-CLIENT — Implementation plan

Governing spec: [spec.md](spec.md). Rows: [requirements.md](requirements.md).

## Summary

The desktop client reads Arbora only through `GatewayClient` (axil/services/gateway_client.py) and `BackendAdapter` (axil/services/backend_adapter.py). Panels load lazily from `Axil._PANEL_SPECS` (axil/axil.py:126). Network work runs through `AgentBridgeWorker` (axil/utils/agent_bridge.py). The reuse candidates are these three owners. The plan extends them and adds no second transport.

## Technical Context

- **Language/Version**: Python >=3.12 and <3.15 (environment 3.14)
- **Primary Dependencies**: PySide6 (Qt, QtCharts, QtWebEngine, QtMultimedia), httpx, platformdirs, PyInstaller for packaging
- **Storage**: N/A (the client keeps no durable state; logs go to the platform log directory)
- **Testing**: pytest with `pytest.mark.spec` bindings, offscreen Qt (`QT_QPA_PLATFORM=offscreen`)
- **Target Platform**: Windows, macOS and Linux desktops
- **Project Type**: desktop application and library (`axil` and `axil-package` console scripts)
- **Performance Goals**: No blocking network call on the Qt event-loop thread; dashboard shutdown bounded to one second
- **Constraints**: 8 MiB response cap, 256 KiB stream line cap, TLS required for non-loopback hosts, no import of engine or harness packages
- **Scale/Scope**: 17 sidebar views, one gateway client, 75 active rows

## Constitution Check

- I One owner per concept: pass. Each row names one owning module.
- II Extend before you create: pass. Each `Shape:` sentence names the helper to reuse.
- XI Code stays small: pass. Changes stay inside the KISS limits in the Build contract.
- XXIV Complete rows: pass. Every active row holds a caller chain, a shape and a test reference.
- R-I The desktop and chat client presents; arbora decides: pass. Every data access goes through `GatewayClient`; the `coupling` hook enforces it.
- R-II Source merges run the mandatory tests: pass. `scripts/check_source_merge.py` runs on merge.
- R-III Tracked artifacts carry no host data: pass. `scripts/check_tracked_privacy.py` runs on commit.

## Project Structure

Existing paths this spec owns:

```text
axil/axil.py                         existing  main window, panel table, tray, console wrapper
axil/services/gateway_client.py      existing  transport, registry preflight, facade methods
axil/services/backend_adapter.py     existing  presentation adapter
axil/services/operation_registry.py  existing  typed registry
axil/services/packaging_*.py         existing  packaging manifest and CLI
axil/utils/agent_bridge.py           existing  worker dispatch
axil/utils/daemon.py                 existing  tray daemon
axil/qt/*.py                         existing  panels
axil/qt/run_view.py                  new       run panel (rows R019.1 to R019.6)
tests/test_run_view.py               new       run panel served proof
tests/test_finance_cockpit.py        new       finance panel proof (R014)
tests/test_source_quality.py         new       source-quality proofs (R020)
tests/test_source_quality_scored.py new       scorer thresholds and the installed entry proof (R020.30 to R020.41)
tests/support/source_quality.py       new       measurement helpers shared by the source-quality tests
```

## Phase 0: Research

No unknowns. Every dependency named in the rows is declared in pyproject.toml, and the run-read operations are owned by the Arbora spec cited in the design section.

## Phase 1: Design

### Design answers

- **Owner:** axil owns every row here (the desktop client presents; arbora decides), per the ecosystem boundaries table.
- **Cohesion:** panels, their gateway facades and their tests change together and sit beside each other; packaging, gate scripts and the source-quality helpers change for other reasons and stay apart.
- **Dependency direction:** `axil/qt` imports `axil/services` and `axil/utils`; `axil/services` imports no Qt and no engine package; tests import the code, never the reverse.
- **Interface depth:** none new. Each panel calls the existing `GatewayClient` flat API from `axil/services/gateway_client.py`; the source-quality helpers add no abstraction beyond plain functions in `tests/support/source_quality.py`.
- **Special cases:** a denied read, an unregistered operation and a transport failure all resolve through the one typed unavailable result instead of per-panel branches.
- **State:** the run panel, the tray and the lazy panel loader use the existing named views and signals; no new lifecycle flag is added.
- **Environment:** deployment variation is configuration only: the gateway endpoint, the operation registry path and the Qt platform are read from the documented environment variables.

### Existing wiring and architecture

At the current public main revision, `axil/axil.py` owns the `QMainWindow`
shell: a flat sidebar, a central stacked widget of lazily loaded views (`axil/qt/views.py`), a
right-hand activity drawer, and a bottom console. The first view is the conversation
(`axil/qt/talk.py`) over the companion program (`axil/qt/companion.py`). `axil/services/gateway_client.py`
owns HTTP transport to Arbora. It uses GatewayRoutes and bounded direct requests for graph, enhanced and dashboard endpoints.
The presentation adapter is `axil/services/backend_adapter.py`. It handles graph queries, workflows, log paths and service snapshots. Dashboard layout and data must come from the existing served
`/api/dashboard/layout` and `/api/dashboard/data` endpoints through the same
GatewayClient transport implementation, not Arbora server imports. The
`axil/qt/*` panels are presentation consumers built on this facade and worker;
`axil/utils/agent_bridge.py` (`AgentBridgeWorker`/`AgentRunnable`/`QThreadPool`) is the
one dispatch path off the Qt UI thread; `axil/utils/daemon.py` owns the system tray.
This is the path to extend. No panel should open a second gateway client.
No panel should add a second import of the engine package or a second thread-dispatch mechanism.

```text
sidebar click / chat input / tray action
    -> Axil (QMainWindow) / panel
    -> AgentBridgeWorker (QThreadPool, one background event loop per task)
    -> GatewayClient facade (TLS-validated, bounded, graceful-offline)
    -> arbora.client SDK / direct /api/graph|enhanced POST
    -> Arbora gateway: registry, authorization, ActionPolicy approval boundary
    -> typed result/error -> Qt signal -> existing widgets (chat log, tables, status labels)
```

### Contracts and decisions

| Boundary | Contract to implement or verify |
|---|---|
| Import seam | No module imports `meristem`; every `qt/*` panel and `axil.py` route through `services/backend_adapter.py` and `services/gateway_client.py`, which call arbora (`arbora.client`). |
| Operation validation | Before invoking an Arbora operation (specialist run, slash command, graph/data query), resolve it against the installed generated operation registry; an unknown operation or a registry/digest mismatch produces a typed unavailable result before any network call. |
| Transport | `GatewayClient.__init__` rejects a malformed endpoint (credentials in the URL, a query/fragment, a non-http(s) scheme) and plaintext HTTP to a host that is not local (loopback, link-local, private-range or `.local`) without explicit opt-in; it uses the default certificate-verifying TLS context and sends every request to the configured base URL. Every response is read through a bounded reader (`_bounded_body`) capped at a fixed byte limit. |
| Dispatch | Every async Arbora/backend call runs inside `AgentRunnable.run()` on the global `QThreadPool`, reporting `started`/`finished`/`error`/`progress` back to the UI thread via Qt signals; nothing calls a blocking network or heavy-reasoning routine directly from a slot. |
| Errors | Every facade method catches its own transport/SDK exceptions and returns a typed `{"result": ...}` / `{"error": ...}` / safe-default value. No exception from `httpx`, the SDK, or a malformed envelope is allowed to propagate into a Qt slot. |
| Approval | The Fleet Supervisor's approval inbox and any tool-authorization dialog display a pending decision. Granting or rejecting always issues a request to the gateway's server-side approval/`ActionPolicy` endpoint. No code path marks an action authorized by local logic alone. |
| Terminal | The terminal view's PTY-backed shell starts lazily on first navigation to that view (`switch_view(1)`), not at window construction. |
| Panel loading | `_PANEL_SPECS` drives lazy import + instantiate + placeholder-swap for every secondary view index; a panel is constructed at most once per window lifetime and shares the one `AgentBridgeWorker`. |
| Packaging | The same versioned source tree produces the pip-installable package (`pyproject.toml` console script `axil`), a PyInstaller onefile/windowed build, a `setup.iss`-driven Windows installer, and the `packaging/linux/` desktop-entry and control file. |

### Live integration path

`axil()` constructs `Axil`, which wires the tray daemon, the gateway client, and
a `QTimer.singleShot` specialist-discovery call through `AgentBridgeWorker`. Every sidebar
button routes through `switch_view`, which lazily instantiates the corresponding panel
class from `_PANEL_SPECS` and swaps it into the stacked widget. Panels that need Arbora
data construct their own `GatewayClient` (or receive the shared `AgentBridgeWorker`) and
call the facade's async methods, which always resolve to a typed success/error value. No
obsolete transport path currently exists in this repository to retire; the `ToolGuardDialog`
authorization modal exists and is exercised by its own instantiation test but is not yet
wired into any execution path — closing that gap, or explicitly scoping it out, is a
`AXIL-CLIENT-R006` task.

### Compatibility and migration

Keep `requires-python = ">=3.12, <3.15"` and the single `arbora>=0.1.0` dependency
as the floor; this client does not need an optional-extra split for the generated Arbora
client because `arbora` (which publishes the gateway client) is already a hard
dependency of the desktop package, unlike a thin terminal client that supports a
no-Arbora-client base install. Packaging changes (PyInstaller spec, `setup.iss`, the
Linux desktop entry) must track `pyproject.toml`'s version through
`autoversioner` rather than drifting independently.

### Quality and reuse

Use the existing `GatewayClient` facade, `BackendAdapter` seam, `AgentBridgeWorker`,
`httpx`, and PySide6 widgets. Keep one transport-validation path (`GatewayClient.__init__`)
and one bounded-response path (`_bounded_body`); do not duplicate either in a panel. Run
the repository's configured Ruff, mypy and pytest (`pytest-qt`, `pytest-asyncio`) checks.
Apply KISS through the single `_PANEL_SPECS` dispatch table and the single `_graph_post`
route allow-list; no parallel panel-loading or graph-route-dispatch mechanism. Record any
missing CCCC/`jscpd`/Dupehound threshold for this repository as an explicit gap rather than
an unconfigured pass.

### Risks, alternatives, and decisions

- The desktop client currently validates transport security (R003) and fails closed on
  errors (R005) without a registry-backed operation validation step (R002); this is a
  tracked gap, not a silent pass.
- `ToolGuardDialog` is built and tested in isolation but has no caller; leaving it unwired
  is itself a risk (a reviewer could assume dangerous tool calls are already gated by it).
  Either wire it into the specialist-execution and slash-command paths, or record its scope
  as deferred.
- The Fleet Supervisor's "Grant" action already calls the gateway's `grant_approval`
  endpoint; this plan treats that round trip, not any local state change, as the
  authorization act, consistent with AXIL-CLIENT-R006.

### Structure parity with agent-webui (2026-10-11)

Gap table. Reference: `agent-webui` branch `spec-standard-conform`.

| Structural element | agent-webui | axil | Action |
|---|---|---|---|
| Root layout | App, `agent/`, `e2e/`, `docker/`, `CONTRIBUTING.md` | Flat `axil/` package, `packaging/`, `setup.iss` | Differs by product type; no action |
| Specs by area | Six specs | One spec, `desktop-client` | Area decisions below; rows R013, R014 |
| Spec files | Standard file set, `_template/` | Standard file set, `_template/` | Same |
| Docs | `agents`, `apps`, `architecture`, `deployment`, `design-system`, `features`, `start`, `status` and more | `index`, `overview`, `concepts`, `glossary`, `kg-extraction` | Missing pages; row R017 |
| Workflows | `advisory.yml`, `release.yml` | `pages.yml`, `pipeline.yml`, `release.yml` | Differs; no action |
| Reusable `pipelines` calls | `pages_pipeline.yml` | `pages_pipeline.yml`, `python_pipeline.yml`, `desktop_release_pipeline.yml` | Same Pages caller |
| Pre-commit location | `.config/pre-commit.yaml` | `.pre-commit-config.yaml` | Differs; no action |
| Pre-commit spec hooks | `spec-status`, `spec-decomposition`, `spec-trailers`, `public-surface`, `ste-staged`, `ste-staleness-staged`, `check-public-specs` | `spec-status`, `spec-decomposition`, `spec-trailers` | Missing four; row R016 |
| `pyproject.toml` hook sections | `public_surface`, `ste` | None | Missing; row R016 |
| `AGENTS.md` sections | Owns, Commands, Quality gates, Development rules, Documentation, Branching, Specs | Stack, Concept IDs, Structure, Safety, Git worktrees, Specs | Differs; row R018 |
| Packaged development skill | `agent-webui-development` | None | Missing; row R015 |
| Spec-delivery page | `spec_dashboard_enabled: true` | `spec_dashboard_enabled: true` and `.github/spec-dashboard.json` | Same |

Area decisions.

- Design system: the desktop client has `axil/qt/colors.py`, generated from tokens. Extend `desktop-client` with R013. The generator and token files are not in the repository, so R013 adds them.
- Decision evidence: `git grep` finds no decision or calibration surface. Not implemented; no spec.
- Finance asset manager: `axil/qt/finance_cockpit.py` has 606 lines and R008 already owns its lazy loading. It is a panel, not a distinct capability. Extend with R014; no new directory.
- API consumer: `axil/services/operation_registry.py` and R002 already own the generated registry. No change.
- App surfaces: R008 and R011 already own the cockpit shell and panels. No change.
- Identity and access: `git grep` finds no browser identity or elevation surface. Not implemented; no spec.

### Run harness surface (AXIL-CLIENT-R019)

#### Existing source and planned wiring

`Axil.switch_view` (`axil/axil.py:500`) → the lazy run panel → a background gateway worker → `GatewayClient` (`axil/services/gateway_client.py:55`).

No run panel or run facade exists in current source.
`GatewayClient.fetch_usage_traces` at `gateway_client.py:255` serves usage traces, not a run-summary contract.
The implementation must extend the existing facade and lazy panel navigation.
Network reads must use the existing background worker; Qt updates must return through signals.

The client must use the versioned Arbora operation transport and its generated envelope.
It must not add another HTTP stack or call the engine directly.

#### Model and wire-to-view mapping

[Arbora run reads](https://github.com/Knuckles-Team/arbora/tree/main/specs/hosted-api-operations) own the served projection.
`ARBORA-OPS-R021.4.5` serves per-run fields; `.3` and `.4` define aggregate models and operations.
`ARBORA-OPS-R021.4.6` supplies registration and generated artifacts.

| Arbora wire field | View label and behavior |
|---|---|
| `termination_reason` | Distinct final answer, context overflow, stuck, step budget and error labels |
| `peak_context_tokens`, `context_budget_tokens` | Peak context tokens against run budget; never current occupancy |
| `cost_usd` | Per-run USD cost |
| `harness_config_ref`, `harness_config` | Applied decision reference and available configuration fields |
| `current_plan` | Available snapshot items, revision and observation time; read-only |
| `runs.metrics` result `cost_per_solved_task_usd` | Aggregate cost per solved task, with query grouping and abstention |

The client must not accept RDF camelCase fields as alternate wire names.
The client must preserve null availability and measured zero as different values.
The engine defines solved tasks and computes aggregates under `MEDULLA-ORCH-VOCAB-R010`.
Zero-solved cost abstention must display unavailable, never zero or per-run cost.
Pair-level rates and configuration-level costs must retain separate group labels.

#### Current-plan prerequisite and refusals

`MERISTEM-RUN-R001.4.1` through `MERISTEM-RUN-R001.5.1` own mutable `PlanState` outside stored message history.
Those rows supply no public snapshot read contract today.
`ARBORA-OPS-R021.4.5` defines the required cross-boundary snapshot and blocks availability until the AU producer exists.
The client must not derive a plan from messages, reconstruct state, or add a plan writer.
An available empty plan must differ from unavailable state.
Run switches, denied refreshes and expired snapshots must clear protected values from the previous display.
A missing plan must not suppress other independently available trace fields.
Unknown terminal reasons must display unavailable; the client must never infer success from a final answer alone.

#### Evidence and implementation order

Implement the Arbora producer before the consumer wiring, then field rendering and served acceptance.
The six existing children remain the only client requirement family for this surface.
The tests in test-spec.md are planned acceptance paths, not proof of implementation.
Each row requires its own positive and negative served case through the production UI path above.

### Amendments

- 2026-10-11, rows R013 to R018: the operator required axil to share the exact structure of agent-webui. Old statement: the spec ended at R012. New statement: R013 to R018 close the structural gaps above. Evidence: the gap table in this file.

### Source quality contract

AXIL-CLIENT-R020 preserves unresolved source-quality obligations in this owning specification.
Each child retains its source mapping in the records outside this repository.
Those records include original unchecked items and historical completion claims.
Those claims supply no current acceptance evidence.
Each repair must name its production or tooling call path before implementation.
Each repair must bind a positive test and a counterexample to its child identifier.
The migration introduces no runtime behavior and closes no child obligation.
The [shared spec standard](https://github.com/Knuckles-Team/pipelines/blob/main/reference/spec-standard.md) governs future changes.

#### Source-quality wiring and served proof

The desktop command enters `main`, then `axil` at `axil/axil.py:678`. That function creates `Axil`, displays its window and starts the application event loop.
Quality repairs attach at the files each child names; they must preserve this production entry path.
The final two child rows require wiring inspection and a served integration proof.
Tooling-only children use their configured check entry points and must reject a failing fixture.

#### Amendment 2026-10-22: shared checker ownership

R016.2 retains all six required checks previously invoked through removed meristem scripts. The immutable pipelines pin owns no-legacy-concepts, stubs, sprawl, coupling and lockfile-version-mirrors; the repository-manager pin owns lane-guard. Coupling scans the actual axil package and forbids engine and sibling UI imports, allowing only arbora.client. No adapter exemption applies. Lockfile version mirrors retains its dependency-file trigger and checks both uv.lock and requirements.txt; uv-lock-check is not a substitute.

#### Amendment 2026-10-22: served dashboard client seam

R001 forbids server-internal imports even inside BackendAdapter. R004 requires dashboard layout and data reads off the UI thread. A dashboard refresh uses a task-scoped GatewayClient through BackendAdapter. Its HTTP pools open and close on the worker event loop. It preserves endpoint validation, TLS, the proxy environment, bounded reads and redirect refusal. No server endpoint, schema or storage changes are needed. A denied, malformed or unavailable response clears old dashboard values rather than presenting an empty successful dashboard. Cleanup cancels the pending async request without stopping a Qt thread or blocking the UI. Late replies do not repopulate a closed panel.

#### Amendment 2026-10-22: Qt resource lifetime

R004.2 retains queued worker signals until the UI receives completion or failure. R010.2 restores standard streams on actual window close and QObject destruction, but not on tray minimization. A later window or stderr write must not access a destroyed Qt object. Tests wait for signals with a timed event-loop wait, not a fixed busy-loop count. Regression tests close their windows and stop their resources; exception capture remains active.

#### Amendment 2026-10-22: bounded dashboard shutdown

R001.3 uses a QRunnable on QThreadPool, with a retained QObject for signals. Normal panel close only requests cancellation. Async cleanup gets 0.5 seconds before repeated cancellation. A 0.1-second loop deadline bounds a stalled coroutine. Application quit waits at most one second for completion. No Qt or operating-system thread is forcibly stopped. A cleanup deadline emits a warning; it is not a successful data response. Separate processes test delayed and stalled cleanup without hiding Qt exceptions.

The shutdown guarantee covers cooperative async cancellation, not synchronous blocking. The stalled fixture accepts the second cancellation; it does not exercise the final loop-stop fallback. Cleanup after the deadline is not guaranteed.

#### Amendment 2026-10-22: graph-client failure ownership

AXIL-CLIENT-R005.1 and R005.2 bind the client behavior implemented by #42. Axil owns preservation of the received typed failure and refusal to follow a redirect. Arbora and the SDK retain served error semantics and shared schema authority; this creates no desktop authorization or backend error policy. The generic R005 obligation and its evidence gaps stay unchanged. No live-gateway, Qt event-loop, packaging or release acceptance follows from these HTTP-transport fixture tests.

R005.3 retains the prior generic R005 obligation and its LANDED state with no test evidence. The generated R005 rollup must not promote that unresolved coverage from the two scoped children.
#### Canonical ledger generator refresh

The spec-status hook uses pipelines revision a2dd609d494364daf26fdb3b18abbffa10095993.
It includes the canonical rollup evidence ordering repair.
The other hooks keep their independently tested revision.
That preserves the guards and configuration schema absent from the newer revision.
The configuration regression checks both pins; no gate is removed or skipped.

#### Locked headless CI setup

R016.3 adds the declared test extra and Qt runtime libraries to CI setup.
Both PR and main jobs run the full test suite from the frozen lock.
The headless run uses offscreen rendering and the supported PulseAudio backend.
This proves no live audio device or native packaged desktop behavior.
This repair retains every test and existing guard.

### Amendment 2026-10-25: display name

Use Axil Desk as the client display name in the primary UI, package description,
and documentation entry points. Keep repository, distribution, import, command,
protocol and storage identifiers unchanged. Arbora remains the backend and
ecosystem name. Existing image assets and capture provenance remain unchanged.

### Amendment 2026-10-25: shortened Axil display name

The approved product display name is Axil, superseding Axil Desk. Update UI,
installer display metadata and documentation only. Keep axil distribution,
imports, executables, Windows install directory/AppId and all protocol/storage
identities and versions unchanged. Existing icon bytes and capture provenance
remain unchanged; this does not claim new desktop functionality.

## Phase 2: Task approach

Order the work producer first. The Arbora run-read operation must exist before the run panel rows (R019.1 to R019.6). Registry and transport rows come before panel rows. Rows that touch different files run in parallel. R020 rows run last because they measure the result of the other rows. Each task line in tasks.md names one row.

## Complexity Tracking

none. The constitution check passed, and `Axil.__init__` size is tracked by AXIL-CLIENT-R020.6 as a finding to fix.

## Build contract

The change must meet these gate thresholds from the organization constitution table.

- Cyclomatic complexity 10 and cognitive complexity 15 per function (`pipelines_hooks/complexity`).
- Words per sentence 20 (`ste`).
- Clone similarity 0.85 blocking at 40 tokens (`dupehound`).
- KISS limits from `.config/kiss.toml`: 35 statements, 15 locals, 20 calls, 3 positional arguments, 4 indentation levels, 300 lines and 10 functions per file.
- Pre-land fast set: `format`, `hygiene`, `secrets`, `types`, `tests-fast`; post-land set: `spec`, `tests`, `supply-chain`.

Repository commands: `pre-commit run --all-files` (ruff, black, mypy, codespell, `spec`, `coupling`, `no-legacy-concepts`, `lockfile-version-mirrors`, `lane-guard`), then `uv run pytest tests`. Ruff line length is 120 with rules E, F, I, UP, B (pyproject.toml).

No scanner gaming, no suppression and no duplicate implementation: a row reuses the helper named in its `Shape:` sentence.

## Production caller chain

Entry point: the `axil` console script (`axil.axil:main`, axil/axil.py:715) calls `axil()` (axil/axil.py:707), which builds `Axil` (axil/axil.py:187). `Axil` creates `GatewayClient` (axil/axil.py:194) and `AgentBridgeWorker`. Panels call facade methods through `run_agent_task` (axil/utils/agent_bridge.py:55). The facade ends at the Arbora HTTP route (axil/services/gateway_client.py:136). Obsolete paths to delete: none; no second transport exists.

## Cross-repo seams

- Approver notices: `ARBORA-OPS-R945.7`, `ARBORA-IDENTITY-R034`, `ARBORA-IDENTITY-R036`, `ARBORA-OPS-R945.10` and `ARBORA-OPS-R918.12` provide the texts and operations for `AXIL-CLIENT-R026` and `AXIL-CLIENT-R027` and `AXIL-CLIENT-R028`. Contract: [contracts/approver-notices.md](contracts/approver-notices.md).
- Arbora run reads: `ARBORA-OPS-R021.4.5` serves the per-run fields for rows `AXIL-CLIENT-R019.1` to `AXIL-CLIENT-R019.6`; the contract is in [contracts/run-reads.md](contracts/run-reads.md).
- Arbora City embed: `CITY-PACKAGE-R001.5`, `CITY-PACKAGE-R003.3`, `CITY-SOURCE-R001.3`, `CITY-SOURCE-R002` and `CITY-SOURCE-R008` provide the page, the kit, the operation list and the transport contract for rows `AXIL-CLIENT-R022.1` to `AXIL-CLIENT-R022.4`; the contract is in [contracts/city-embed.md](contracts/city-embed.md).
- Native IDE embed: `IDE-PACKAGE-R001.4`, `IDE-PACKAGE-R001.6`, `IDE-PACKAGE-R002.1`, `IDE-PACKAGE-R002.2`, `IDE-PACKAGE-R002.4`, `IDE-PACKAGE-R003.1` to `IDE-PACKAGE-R003.4` and `IDE-EDITOR-R001.6` provide the embed page, vendoring command, operation list, channels and host rules. Rows `AXIL-CLIENT-R030.1` to `AXIL-CLIENT-R030.6` consume them. `RM-WORKSPACE-HOST-R001.4` provides the local location record for `AXIL-CLIENT-R030.3`. The contract is in [contracts/ide-embed.md](contracts/ide-embed.md).

### Native IDE panel (AXIL-CLIENT-R030)

Stage S2 of the native IDE program. The panel mirrors the city panel: a vendored embed, a web view, a `QWebChannel` bridge and a lazy load. Four decisions shape it.

`AXIL-CLIENT-R007` stays as it is. It hosts the console terminal UI, not workspace shells. The IDE terminal is a panel of the embed that talks to a workspace host through a `terminal` channel.

Credentials stay in Python. The shared `GatewayClient` signs every call and every channel socket. The page holds no token, header or cookie.

The local location is a child process of axil on loopback. The connector owns workspaces, trust and processes. Axil owns only start, stop and the unreachable state.

The embed is vendored at build time with a digest check, as the city kit is. It is verified again at load.

Open decisions:

Reach of a loopback child is decided. Arbora never dials a client machine. The child registers with the door through a reverse tunnel. The existing tunnel connector opens the tunnel. Or the child registers through the desktop's own door. `RM-WORKSPACE-HOST-R001.4` must state the route.

Embed events are decided. The package relays `arbora-ide:<event>` and sets `window.arboraIde` (`IDE-PACKAGE-R001.4`, `IDE-EDITOR-R001.8`).

Channel client. `QtWebSockets` carries channel frames, so axil adds no network package. If it lacks a needed header option, `GatewayClient.channel_request` must pick another client.
- Seam: running agents and live sessions: `ARBORA-CAPACITY-R755`, `ARBORA-CAPACITY-R756`, `ARBORA-FLEET-R140.8`, `ARBORA-FLEET-R140.9`. Contract: [running-agents-and-sessions.md](contracts/running-agents-and-sessions.md).
- Seam: choice of the reasoning setting: `ARBORA-OPS-R878.1`, `ARBORA-OPS-R930.1`, `ARBORA-OPS-R930.3`. Contract: [reasoning-choice.md](contracts/reasoning-choice.md).
