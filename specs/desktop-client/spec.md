# AXIL-CLIENT — Desktop Arbora operation client

Part: geniusbot — Axil

**Owner:** axil

**Delivery:** specified; implementation and acceptance require separate evidence.

**Requirement:** AXIL-CLIENT-R001 through AXIL-CLIENT-R018 (the desktop cockpit's
share of the Arbora operation-client contract, plus its desktop-specific cockpit, approval
and packaging surfaces). See [`requirements.md`](requirements.md) for the full definition of
every requirement ID this spec owns and [`status.json`](status.json) for their current
delivery and acceptance state.

**Related public owners:** the [Arbora hosted operation service](https://github.com/Knuckles-Team/arbora/tree/main/specs/hosted-api-operations)
supplies the operation registry, generated client and authorization boundary consumed by
every Arbora surface. The [terminal Arbora operation client](https://github.com/Knuckles-Team/tuig/tree/main/specs/terminal-runtime)
states the same shared wire contract for the terminal surface; axil owns its own
consumer implementation and states its own desktop-specific requirements here.

## Purpose and user stories

1. As an operator, I open the cockpit and it discovers the available specialist agents from
   the Knowledge Graph and renders one control card per specialist, so I can run a specialist
   with zero configuration.
2. As an operator, I ask the master copilot a question or run a slash command, and I see the
   typed result or a clear, actionable error; the cockpit never freezes and never reports a
   false success for a failed request.
3. As an operator reviewing the Fleet Supervisor, I see pending autonomous-action approvals
   and can grant or hold each one; my decision is always sent to Arbora's server-side
   approval authority, never decided inside the desktop process.
4. As a person, I work with an agent in a folder of my machine in the first view, and I use
   the assistant, agents, terminal, runs, voice, ask-data, search, graph, extraction,
   embeddings, services, fleet, usage, city and earth views from one flat sidebar, without
   the window loading code for views I never open.
5. As a user on Windows, macOS or Linux, I can install the cockpit from PyPI, run a single
   bundled executable, or use a platform-native installer/desktop entry, and launch the same
   application.

## Functional requirements

| ID | Requirement | Acceptance evidence |
|---|---|---|
| AXIL-CLIENT-R001 | Every panel and the main window reach Arbora only through the shared gateway client facade and the single `BackendAdapter` seam. | Source-tree import-scan test |
| AXIL-CLIENT-R002.1 | Every address the client names is the operation route. | `tests/test_served_addresses.py` |
| AXIL-CLIENT-R002.2 | Every operation and parameter fits the published contract. | `tests/test_served_addresses.py` with `AXIL_ARBORA_CONTRACT` |
| AXIL-CLIENT-R003 | The client sends plaintext only to local hosts unless the caller opts in, and every response is bounded. | Endpoint-validation and bounded-body tests |
| AXIL-CLIENT-R004 | All network/reasoning work dispatches off the Qt UI thread through typed signals. | Worker signal-contract tests |
| AXIL-CLIENT-R005 | Every facade failure mode resolves to a typed error/offline result, never an uncaught exception or false success. | Timeout/disconnect/exception unit tests |
| AXIL-CLIENT-R006 | No code path authorizes a governed action locally; every approval decision is forwarded to Arbora's server-side endpoint. | Approval-forwarding contract test |
| AXIL-CLIENT-R007 | The embedded terminal view hosts an interactive shell over a PTY/conpty bridge, started lazily. | Instantiation + lazy-start tests |
| AXIL-CLIENT-R008 | Every secondary cockpit view loads lazily, exactly once, on first navigation. | Per-index characterization test |
| AXIL-CLIENT-R009 | The voice-dictation panel renders no-device, recorder-failure, backend-unavailable and generic-error states distinctly. | Per-state unit tests |
| AXIL-CLIENT-R010 | A tray daemon keeps the cockpit resident; closing the window minimizes to tray while the tray is active. | Tray action + close-event tests |
| AXIL-CLIENT-R011 | The specialist deck is discovered and rendered dynamically from declared skills/capabilities. | Discovery + control-card field tests |
| AXIL-CLIENT-R011.1 | A failed specialist workflow is reported as a failure; the card never fabricates a success. | Off-thread failure-signal test |
| AXIL-CLIENT-R012.1 | A typed packaging manifest model and validator refuse an incomplete manifest (missing target, missing field, or version mismatch), with no build tool invoked. | `tests/test_packaging_manifest.py` |
| AXIL-CLIENT-R012.2 | The client packages as a pip install, a bundled executable, a Windows installer and a Linux desktop entry. | Packaging build + launch check |

## Scenarios and failure behavior

- Given a reachable Arbora gateway, the cockpit's startup timer fetches specialists and
  populates the deck without blocking the window from opening.
- Given an unreachable gateway, every affected panel (specialist deck, health check,
  copilot chat, fleet supervisor, voice dictation, graph/ask-data/metrics/federated-search
  panels) shows a clear offline/error state and the rest of the cockpit remains usable.
- Given a specialist workflow fails, the control card reports the failure and no panel
  shows a fabricated success for it.
- Given an unknown or mismatched Arbora operation, the client makes no network request and
  surfaces a clear unavailable result.
- Given a pending `ActionPolicy` approval in the Fleet Supervisor, granting it sends the
  decision to the gateway's approval endpoint; the desktop process never marks the action
  authorized on its own.
- Given the terminal view is opened for the first time, its backing shell starts exactly
  once; reopening the view does not restart it.
- Given no capture device, a denied microphone permission, a backend route that answers
  404/501, or a genuine transcription failure, the voice panel renders a distinct message
  for each one.
- Given the main window is closed while the tray icon is visible, the cockpit hides to the
  tray instead of exiting; exiting from the tray menu stops the daemon and closes the
  process.

## Success and scope

Success requires the positive and negative scenarios above, each requirement's listed
acceptance evidence, and a packaged, launchable build on each target platform. A source
commit or a unit-test pass alone is not acceptance; a served end-to-end approval receipt is
required before AXIL-CLIENT-R006 can be marked accepted. This specification does not
own Arbora's operation registry, generated client, or server-side authorization boundary,
the `tuig` client's own requirements, or the Knowledge Graph's persistence or
reasoning behavior.

## Traceability

Current delivery and acceptance state for each requirement ID above is recorded in
[`status.json`](status.json), not here.

| Local ownership | Other owner contract |
|---|---|
| This cockpit's gateway facade, backend-adapter seam, cockpit/dashboard views, tray daemon and packaging (`AXIL-CLIENT-R001`-`R012`) | Arbora's generated operation client, versioned HTTP envelope and server-side authorization/approval boundary (see the links above); `tuig` implements its own consumer |
| Displaying and forwarding an approval decision, never deciding it locally | Arbora's signed approval authority and durable human identity, proven end to end before an approval action can be accepted |

## Run observation

`AXIL-CLIENT-R019` and its six children define the read-only run surface.
The owning requirements, plan and test specification define its producer dependencies and acceptance.
The surface must distinguish unavailable values from measured zero and aggregate values from per-run values.

## User Scenarios & Testing

### User Story 1 - Discover and run specialists (Priority: P1)

An operator opens the cockpit and runs a specialist without configuration.

**Acceptance Scenarios**:

1. **Given** a reachable gateway, **When** the cockpit starts, **Then** the deck shows one card per discovered specialist.
2. **Given** an unreachable gateway, **When** the cockpit starts, **Then** the status shows offline and the window stays usable.

### User Story 2 - Approve governed actions (Priority: P2)

An operator reviews pending approvals and decides each one.

**Acceptance Scenarios**:

1. **Given** a pending approval, **When** the operator grants it, **Then** the decision goes to the gateway approval endpoint and the view refreshes from the response.

### Edge Cases

- Oversized or redirected responses are refused and shown as unavailable.
- An unknown operation makes no network request.
- Closing the window while the tray is active hides the window and keeps the process.

## Requirements

- **FR-001**: Every data access goes through the shared gateway client. Rows: `AXIL-CLIENT-R001.1`, `AXIL-CLIENT-R002.2`.
- **FR-002**: Every governed action is decided by Arbora, never by the desktop. Rows: `AXIL-CLIENT-R006`.
- **FR-003**: Failures resolve to a typed result and never freeze the window. Rows: `AXIL-CLIENT-R004.1`, `AXIL-CLIENT-R005.3`, `AXIL-CLIENT-R011.1`.
- **FR-004**: The world panel reads the planet only through the gateway facade, and every failure is a typed honest state. Rows: `AXIL-CLIENT-R023`, `AXIL-CLIENT-R023.1`, `AXIL-CLIENT-R023.2`.
- **FR-005**: Every colour the UI layer paints is a generated design-token role or a declared derivation of one, and a guard test fails on any raw colour literal. Rows: `AXIL-CLIENT-R013.2`.
- **FR-006**: The cockpit window responds to its width: below 1024 px the activity drawer yields so the rail and the view fill the window; at and above 1024 px it stands beside the views that write to it. Rows: `AXIL-CLIENT-R024`.
- **FR-007**: The first view is the conversation in a folder, over the companion program and with one sign-in for the whole window. Rows: `AXIL-CLIENT-R060`, `AXIL-CLIENT-R060.1`, `AXIL-CLIENT-R060.2`, `AXIL-CLIENT-R060.3`, `AXIL-CLIENT-R060.4`, `AXIL-CLIENT-R061`.
- **FR-008**: No view shows what arbora did not serve. Rows: `AXIL-CLIENT-R062`, `AXIL-CLIENT-R062.1`, `AXIL-CLIENT-R064`.

## Success Criteria

- **SC-001**: Every active row has a bound test or a test-spec entry. Rows: `AXIL-CLIENT-R001.1`.

## Assumptions

- Arbora serves the operations that the installed registry lists.
- The run-read operations of the Arbora spec exist before the run panel rows are built.
- A-1: arbora serves the six `world.*` operations the world panel calls (`ARBORA-WORLD-R001`..`R008`). Status: open. They exist only in arbora pull request #1239, which has not landed; until it lands every world query refuses `UNKNOWN_OP` and the panel says this arbora does not serve the world queries (`AXIL-CLIENT-R023.3`). Feature work on the panel waits for #1239.
