# AXIL-CLIENT — Research

## Sources

- The reference behaviour for the computer-use session rows is the MIT-licensed open-source macOS app freefall: https://github.com/walidboulanouar/freefall — its README, docs and timing sources were read in full; this file cites it here only, and no row names it. The rows take from it: push-to-talk voice with partial transcripts, an on-screen view of the frame stream, dry-run / background / drive modes, escape-twice hard stop, pause on user input, app exclusion, and any model vendor or a local model behind a served routing choice.
- The owner requirement (lane task, 2026-12-14): near real time is hard — capture, the plan-act loop and input injection run on the user's machine in the axil host process with systems-manager; no server hop per action. The budgets this family's bench proves (user input to pause p95 100 ms, hard stop p95 250 ms) are the client-side segments of the budgets the reference publishes (A-6).

## Grounding

- Entry point: `axil/axil.py:279` (`main`) starts the desktop client and builds the `Axil` window at `axil/axil.py:64`.
- Gateway: `axil/services/gateway_client.py:59` (`GatewayClient`) is the one served backend adapter for `AXIL-CLIENT-R001` and `AXIL-CLIENT-R003`.
- World route: `axil/services/gateway_routes.py:129` (`world_query`) and `axil/services/gateway_routes.py:27` (`WorldQueryRefused`) serve `AXIL-CLIENT-R023`.
- Layout: `axil/qt/layout_setup.py:1` builds the sidebar and central pane that host the lazy panels of `AXIL-CLIENT-R008`.
- Constitution: `.specify/memory/constitution.md:15` (R-I presents, arbora decides), `:23` (R-II mandatory tests), `:31` (R-III no host data).
- Contract: `contracts/world-envelope.md:1`.
- Store: none; the client keeps no durable state, and the registry and packaging models are validated in memory (`AXIL-CLIENT-R002`, `AXIL-CLIENT-R012`).
- Existing rows: `AXIL-CLIENT-R001` to `AXIL-CLIENT-R023`.
- Cross-repo rows: `ARBORA-WORLD-R001` to `ARBORA-WORLD-R008`, named in `contracts/world-envelope.md:1`, checked against the spec id index.
- New rows: `AXIL-CLIENT-R024` and children `.1` to `.6` (this family) — the desktop voice and screen session experience; the systems-manager local-control connector serves the capture and injection planes and its own research.md names `AXIL-CLIENT-R024.1` and `AXIL-CLIENT-R024.5` as this family's callers, the meristem run loop streams the plan-act events and the arbora door serves admission, confirmation and model routing (those sibling rows are filed on this lane's branches and named on both sides).
- Caller: the companion panel entry (planned `axil/qt/computer_use_panel.py`) over the session facade (planned `axil/services/computer_use_session.py`); the window wiring follows the `Axil` construction at `axil/axil.py:64` and the dictation pattern at `axil/qt/voice_panel.py:85` (`VoicePanel`) and `axil/qt/voice_panel.py:156` (`_start_recording`), which `AXIL-CLIENT-R009` owns.

## Assumptions

- A-1: A one-word refusal such as UNAVAILABLE is not a gate-valid code. Status: decided D-1. Decision: the Outcome and matrix cells name it and the row says `Refuses: none.`.
- A-2: The client returns typed enums and message strings for most failures. Status: resolved-by-fact `axil/services/gateway_routes.py:27`. Decision: only rows whose code names a declared code cite one.
- A-3: The Arbora world rows are not in the cross-repo index. Status: decided D-2. Decision: the seam contract keeps the provider IDs and no row here depends on them.
- A-4: Row dependencies must form no cycle. Status: decided D-3. Decision: R020.14 and R020.29 are independent import scans, so both carry `Depends: none.`.
- A-5: Several rows still say planned for code that exists. Status: decided D-4. Decision: the clauses follow the code and the status words stay unchanged, because status is computed.
- A-6: The client-side budgets in `AXIL-CLIENT-R024.5` (user input to pause p95 100 ms, hard stop p95 250 ms) are proposals derived from the reference's published measurements, not measurements of this ecosystem. Status: decided D-9. Decision: file the proposed numbers as bench thresholds now, marked pending owner review; the owner may adjust them by row edit, and the bench fails the gate above the filed number.
- A-7: The client is OS-neutral: permission names and frame geometry differ per OS, but the panel and the session facade speak the planes' OS-neutral contract with macOS as the first adapter. Status: decided D-10. Decision: one companion panel and one session facade over the plane contract; per-OS client forks are rejected.

## Gap sweep

- crud: AXIL-CLIENT-R001
- consumers: AXIL-CLIENT-R008
- config: AXIL-CLIENT-R012
- docs: AXIL-CLIENT-R017
- observability: n/a: the client emits no metric or trace and shows status only in its panels
- security-privacy: AXIL-CLIENT-R003
- performance: AXIL-CLIENT-R008
- deploy: AXIL-CLIENT-R012
- non-goals: AXIL-CLIENT-R006

## Contradictions

- same-repo: C-1, C-2
- cross-repo-index: C-3
- constitution: none found against R-I to R-III; every row reaches data through the served gateway
- ecosystem-boundaries: none found; axil presents and Arbora owns the served operations
- C-1: The author's draft made `AXIL-CLIENT-R020.14` and `AXIL-CLIENT-R020.29` depend on each other. The original rows named no dependency, and the two import scans in `tests/test_source_quality.py:313` and `:330` share no input. Resolution: decided D-3.
- C-2: `tls_verify` at `axil/services/gateway_envelope.py:59` tests the literal string `"https"`, which is always true, so it always returns `ssl.create_default_context()`. That context verifies certificates, so the client does verify TLS. The old prose about a verified credential has no code: no module sets an authorization header. Resolution: decided D-5.
- C-3: `AXIL-CLIENT-R023` names `ARBORA-WORLD-R001` to `ARBORA-WORLD-R008` and no row with those IDs exists in any repository. Resolution: decided D-2.

## Decisions

- D-1: A refusal code needs an underscore. One-word outcomes such as UNAVAILABLE appear in the Outcome and the matrix cells only.
- D-2: A seam to rows no repository defines stays in the contract file, and no row here lists them in `Depends:`.
- D-3: A dependency needs a real shared input. The two import scans R020.14 and R020.29 have none, so neither depends on the other.
- D-4: Clauses follow the code, and a row that says planned for built code keeps its text.
- D-5: R003, spec.md and plan.md now state the code: a local-host rule for plaintext and the default verifying TLS context. They no longer claim a verified credential.
- D-6: `run_specialist` in `axil/qt/widget_mapper.py` returned a fabricated success result when `run_agent_workflow` raised, conflicting with the no-false-success rule of R005.3. Resolution: delivered as `AXIL-CLIENT-R011.1`; the card accepts the worker `progress_cb` keyword, reports the workflow failure through the worker error path, and the bound test proves it.
- D-7: `WorldPanel` builds its own `GatewayClient` only when no gateway is passed (`axil/qt/world_panel.py:60`). The window passes the shared one (`axil/axil.py:205`), so R023.2 holds.
- D-8: `CityBridge.invoke` emits the single-word codes REFUSED, UNAVAILABLE and TIMEOUT (`axil/qt/city_bridge.py:90-110`). They fail the underscore rule, so R022.3 lists CLIENT_UNAVAILABLE, the gateway result the bridge maps, as its Refuses code.
- D-9: The client-side budgets are proposals filed as bench thresholds. Decision: file p95 100 ms (user input to pause) and p95 250 ms (hard stop) now in `AXIL-CLIENT-R024.5`, marked pending owner review; the rejected alternative (waiting for measurements) leaves the gate unprovable and the requirement best-effort, which the owner forbade.
- D-10: The session runs the bundled planes in the host process. Decision: library import and in-process calls with no server hop per action, proven by the socket-guard test of `AXIL-CLIENT-R024.1`; the rejected alternative (a local plane server) adds the hop the near-real-time requirement forbids.
- D-11: One companion panel module and one session facade. Decision: planned `axil/qt/computer_use_panel.py` plus `axil/services/computer_use_session.py`, both behind the existing seams; the rejected alternative (extending the dictation voice panel in place) would mix a capture-device session with a computer-use session and blur the honest states `AXIL-CLIENT-R009` owns.

## Alternatives

- Add a stub row for the Arbora world operations. Rejected: the owning repository defines its own rows.
- Rewrite the stale line numbers in every row. Rejected: the brief limits row edits to readiness findings.
- Count one-word codes as refusal codes. Rejected: the gate needs an underscore in each code.
- A second desktop control loop with its own capture and injection. Rejected: the planes are the systems-manager connector's and run in the host process; the client owns the experience only, and a second loop would be a second control plane.
- Confirmation dialogs for every command. Rejected: admission is per session, not per action; only the commands the risk decision flags need the confirmation round trip.

## Review

- Author: spec-readiness author agent TA-A
- Reviewer: spec-readiness reviewer agent REV-AXIL
- Hand-checked rows: R001.1, R001.2, R001.3, R002.1, R002.2, R003, R004.1, R004.2, R005.1, R005.2, R005.3, R006, R007, R008, R009, R010.1, R010.2, R011, R012.1, R012.2, R014, R016.1, R019.1, R019.4, R020.6, R020.8, R020.13, R020.14, R020.18, R020.29, R020.37, R020.38, R020.39, R021, R022.1, R022.2, R022.3, R022.4, R023.1, R023.2, R023.3
- R-1: R003 claimed a verified credential and a TLS profile per credential, but no code sets any credential, and `is_local_host` accepts private and `.local` hosts, not only loopback. Closed by: AXIL-CLIENT-R003
- R-2: Matrix cells for R023.1 and R023.3 said the transport carries a verified credential. Closed by: AXIL-CLIENT-R023.1
- R-3: R023.3 omitted that a 2xx body that is not an envelope raises WorldQueryRefused with code REFUSED, and its matrix cell said it raises the transport error. Closed by: AXIL-CLIENT-R023.3
- R-4: R022.1 said a failed check names the failing file, but the kit failure message names no file (`scripts/vendor_city.py:98`). Closed by: AXIL-CLIENT-R022.1
- R-5: The cycle between R020.14 and R020.29 was an artifact of the draft, because the originals named no dependency. Both are independent scans, so removing the edge loses nothing. Closed by: AXIL-CLIENT-R020.14
- R-6: R011 hides a fabricated success in `run_specialist` and the matrix gave no partial-failure note. Closed by: decided D-6
- R-7: C-2 called the TLS check always-true as if verification were absent, but the default context verifies certificates. Closed by: decided D-5
- R-8: R022.3 lists CLIENT_UNAVAILABLE while the bridge emits only single-word codes. Closed by: decided D-8
- R-9: R023.2 builds its own client only without a passed gateway, so the author's disagreement does not hold. Closed by: decided D-7
- R-10: R022.2 matrix cell said signed-in session, but the flag is true when the operation registry has entries (`axil/qt/city_widget.py:78`). Closed by: AXIL-CLIENT-R022.2
- R-11: R016.1 text names hooks absent from `.pre-commit-config.yaml`, and its Outcome and test cover only spec and secrets. The Outcome follows the code. Closed by: AXIL-CLIENT-R016.1
