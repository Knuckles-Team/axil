# AXIL-CLIENT implementation tasks

Generated from the active rows of [requirements.md](requirements.md); one line per row, producer rows first.

## Tasks

- [ ] T001 AXIL-CLIENT-R001.1 implement and prove: One backend-adapter import seam
- [ ] T002 AXIL-CLIENT-R001.2 implement and prove: Served dashboard reads
- [ ] T003 AXIL-CLIENT-R001.3 implement and prove: Nonblocking dashboard lifecycle
- [x] T004 AXIL-CLIENT-R002.1 implement and prove: Typed registry-entry model and validator
- [ ] T005 AXIL-CLIENT-R002.2 implement and prove: Operation validated against the installed generated registry at the call site
- [ ] T006 AXIL-CLIENT-R003 implement and prove: Verified credential over TLS, bounded responses
- [ ] T007 AXIL-CLIENT-R004.1 implement and prove: Off-thread, non-blocking dispatch
- [ ] T008 AXIL-CLIENT-R004.2 implement and prove: Queued worker signal lifetime
- [ ] T009 AXIL-CLIENT-R005.3 implement and prove: Retained generic facade failure obligation
- [ ] T010 AXIL-CLIENT-R005.1 implement and prove: Preserve typed failed graph responses
- [ ] T011 AXIL-CLIENT-R005.2 implement and prove: Refuse graph redirects without following
- [ ] T012 AXIL-CLIENT-R006 implement and prove: No local approval authority
- [ ] T013 AXIL-CLIENT-R007 implement and prove: Embedded terminal sandbox
- [ ] T014 AXIL-CLIENT-R008 implement and prove: Lazy, on-demand cockpit panel loading
- [ ] T015 AXIL-CLIENT-R009 implement and prove: Honest voice-dictation states
- [ ] T016 AXIL-CLIENT-R010.1 implement and prove: Background tray residency
- [ ] T017 AXIL-CLIENT-R010.2 implement and prove: Console stream lifetime
- [ ] T018 AXIL-CLIENT-R011 implement and prove: Dynamic specialist discovery and schema-driven execution deck
- [x] T019 AXIL-CLIENT-R012.1 implement and prove: Typed packaging manifest model and validator
- [ ] T020 AXIL-CLIENT-R012.2 implement and prove: Cross-platform packaging and distribution
- [x] T021 AXIL-CLIENT-R013 implement and prove: Generated design-token colors
- [ ] T022 AXIL-CLIENT-R014 implement and prove: Finance cockpit panel contract
- [x] T023 AXIL-CLIENT-R015 implement and prove: Packaged `axil-development` skill
- [ ] T024 AXIL-CLIENT-R016.1 implement and prove: Spec and docs hooks in pre-commit
- [ ] T025 AXIL-CLIENT-R016.2 implement and prove: Canonical shared guardrails
- [x] T026 AXIL-CLIENT-R017 implement and prove: Docs layout parity
- [x] T027 AXIL-CLIENT-R018 implement and prove: AGENTS.md section parity
- [ ] T028 AXIL-CLIENT-R019.1 implement and prove: Run operation wiring
- [ ] T029 AXIL-CLIENT-R019.2 implement and prove: Applied configuration
- [ ] T030 AXIL-CLIENT-R019.3 implement and prove: Context and cost
- [ ] T031 AXIL-CLIENT-R019.4 implement and prove: Read-only current plan
- [ ] T032 AXIL-CLIENT-R019.5 implement and prove: Distinct terminal reasons
- [ ] T033 AXIL-CLIENT-R019.6 implement and prove: Served surface proof
- [ ] T034 AXIL-CLIENT-R020.1 implement and prove: The desktop test adapter dependency must satisfy the supported test matrix.
- [ ] T035 AXIL-CLIENT-R020.2 implement and prove: The desktop UI dependency must satisfy the supported platform matrix.
- [ ] T036 AXIL-CLIENT-R020.3 implement and prove: The desktop dependency contract must use the supported served-client boundary.
- [ ] T037 AXIL-CLIENT-R020.4 implement and prove: The Windows dependency marker must resolve on supported platforms.
- [ ] T038 AXIL-CLIENT-R020.5 implement and prove: The formatter dependency must satisfy the supported source-check configuration.
- [ ] T039 AXIL-CLIENT-R020.6 implement and prove: The main-window initialization must meet the shared function-size checks.
- [ ] T040 AXIL-CLIENT-R020.7 implement and prove: The desktop entry module must meet the shared complexity checks.
- [ ] T041 AXIL-CLIENT-R020.8 implement and prove: Desktop tests must cover positive, negative and failure behavior.
- [ ] T042 AXIL-CLIENT-R020.9 implement and prove: Documentation examples must match the tested desktop behavior.
- [ ] T043 AXIL-CLIENT-R020.10 implement and prove: The README must cover each supported desktop entry point.
- [ ] T044 AXIL-CLIENT-R020.11 implement and prove: The contributor guide must describe the desktop source structure.
- [ ] T045 AXIL-CLIENT-R020.12 implement and prove: Documentation file references must resolve to tracked targets.
- [ ] T046 AXIL-CLIENT-R020.13 implement and prove: Desktop modules must meet the shared module-size checks.
- [ ] T047 AXIL-CLIENT-R020.14 implement and prove: The desktop must separate presentation from its served client adapter.
- [ ] T048 AXIL-CLIENT-R020.15 implement and prove: The desktop must trace each declared concept to its owning implementation.
- [ ] T049 AXIL-CLIENT-R020.16 implement and prove: The desktop must resolve each orphaned concept reference.
- [ ] T050 AXIL-CLIENT-R020.17 implement and prove: Desktop tests must bind their owning contract identifiers.
- [ ] T051 AXIL-CLIENT-R020.18 implement and prove: Significant desktop functions must identify their owning contracts.
- [ ] T052 AXIL-CLIENT-R020.19 implement and prove: The desktop source must retain a clean configured lint result.
- [ ] T053 AXIL-CLIENT-R020.20 implement and prove: The desktop source must pass the configured type checks.
- [ ] T054 AXIL-CLIENT-R020.21 implement and prove: The repository must validate its pinned formatter hook version.
- [ ] T055 AXIL-CLIENT-R020.22 implement and prove: The changelog must follow its declared parseable format.
- [ ] T056 AXIL-CLIENT-R020.23 implement and prove: The changelog must describe each shipped desktop change.
- [ ] T057 AXIL-CLIENT-R020.24 implement and prove: The changelog validation environment must supply its required parser.
- [ ] T058 AXIL-CLIENT-R020.25 implement and prove: Desktop tests must parameterize repeated input cases with observable assertions.
- [ ] T059 AXIL-CLIENT-R020.26 implement and prove: The documentation must cover every supported desktop environment variable.
- [ ] T060 AXIL-CLIENT-R020.27 implement and prove: The documentation must explain terminal and bundled-runtime environment inputs.
- [ ] T061 AXIL-CLIENT-R020.28 implement and prove: The environment example must document desktop platform inputs without credentials. Touches
- [ ] T062 AXIL-CLIENT-R020.29 implement and prove: The desktop analysis command must use supported served interfaces without importing remove
- [ ] T063 AXIL-CLIENT-R020.30 implement and prove: The desktop must score at least 80 in test coverage.
- [ ] T064 AXIL-CLIENT-R020.31 implement and prove: The desktop must score at least 80 in architecture & design patterns.
- [ ] T065 AXIL-CLIENT-R020.32 implement and prove: The desktop must score at least 80 in concept traceability.
- [ ] T066 AXIL-CLIENT-R020.33 implement and prove: The desktop must score at least 80 in test execution.
- [ ] T067 AXIL-CLIENT-R020.34 implement and prove: The desktop must score at least 80 in changelog audit.
- [ ] T068 AXIL-CLIENT-R020.35 implement and prove: The desktop must score at least 80 in environment variables.
- [ ] T069 AXIL-CLIENT-R020.36 implement and prove: The desktop must score at least 80 in analyze_xdg_kg.
- [ ] T070 AXIL-CLIENT-R020.37 implement and prove: The desktop must achieve an overall source-quality grade of at least 3.0.
- [ ] T071 AXIL-CLIENT-R020.38 implement and prove: The desktop must achieve grade B or higher in all 17 source-quality domains.
- [ ] T072 AXIL-CLIENT-R020.39 implement and prove: The desktop must resolve all actionable source findings.
- [ ] T073 AXIL-CLIENT-R020.40 implement and prove: Source-quality repairs must preserve the installed command path through axil/axil.py:715.
- [ ] T074 AXIL-CLIENT-R020.41 implement and prove: A served integration test must launch the installed command and observe client behavior af
- [ ] T075 AXIL-CLIENT-R016.3 implement and prove: Locked headless CI test environment
- [ ] T076 AXIL-CLIENT-R021 implement and prove: The shared state-machine census runs on this repository in staged mode
- [ ] T077 AXIL-CLIENT-R022 implement and prove: The cockpit hosts the Arbora City view (rollup)
- [ ] T078 AXIL-CLIENT-R022.1 implement and prove: The city embed is vendored into the wheel at build time
- [ ] T079 AXIL-CLIENT-R022.2 implement and prove: `CityWidget` loads the embed in a web view
- [ ] T080 AXIL-CLIENT-R022.3 implement and prove: `CityBridge` forwards only listed operations to the gateway
- [ ] T081 AXIL-CLIENT-R022.4 implement and prove: City writes confirm in a native dialog
- [ ] T082 AXIL-CLIENT-R023.1 implement and prove: the gateway world facade over `GatewayRoutes.world_query`
- [ ] T083 AXIL-CLIENT-R023.2 implement and prove: `WorldPanel` renders the envelope and its honest states
- [ ] T085 AXIL-CLIENT-R023.3 implement and prove: an UNKNOWN_OP answer is a named refusal, not an outage
- [ ] T084 AXIL-CLIENT-R023 implement and prove: the world panel rollup
- [x] T086 AXIL-CLIENT-R013.1 implement and prove: the token source is the published design-token package (pin the payload by version and sha512 integrity, download and verify it, derive the role palette, bind the test and the CI drift check)
- [ ] T087 AXIL-CLIENT-R011.1 implement and prove: honest specialist execution failure; the card reports a workflow failure and never a fabricated success
- [x] T088 AXIL-CLIENT-R013.2 implement and prove: the UI layer paints only generated roles (extend the generator with the four package-value roles and the two declared status hovers, strip every raw colour literal from the panel sources, bind the guard test)
- [x] T089 AXIL-CLIENT-R024 implement and prove: the cockpit window responds to its width (the drawer yields below 1024 px, the regions always fit the window, the offscreen test proves 360x640, 1024x768 and 2560x1440)

## Earlier task notes

Notes from the previous task list, kept as context. The lines above are authoritative.

- Review the existing `GatewayClient` facade, `BackendAdapter` seam, `AgentBridgeWorker`
      dispatch, and panel-loading dispatch table against this spec; preserve unrelated
      concurrent edits and reuse every existing path instead of adding a parallel one.
- Run the repository's configured Ruff, mypy and pytest checks; define and run CCCC,
      `jscpd` and Dupehound commands/thresholds or document their explicit acceptance
      exception.
- Reconcile the `pip install axil[all]` instruction in `README.md` with
      `pyproject.toml`'s actual optional-dependency groups (`dev`, `test`, `types`; no `all`
      group is currently defined), and reconcile the supported Python range stated in
      `AGENTS.md` (`>=3.11, <3.14`) with `pyproject.toml`'s `requires-python`
      (`>=3.12, <3.15`).
- Publish the exact merged revision, checks, and packaging/consumer receipts in
      `status.json`; move a requirement to `LANDED` only after merge, and to `ACCEPTED` only
      after the served end-to-end approval and packaging proof.
- Implement R001.2 served dashboard transport and R001.3 cancellable off-thread refresh.
- Preserve R001.1 and migrate six required checks to canonical owners under R016.
- Complete full declared-environment, live-gateway and packaging qualification; local transport and Qt fixtures do not establish release acceptance.
- Repair bounded signal lifetime under R004.2 and console stream lifetime under R010.2.
- Preserve generic R004.1 and R010.1 acceptance gaps independently of these repairs.
- R016.2 migrates the six required checks to immutable canonical owners. R016.1 retains docs-hook acceptance.
- Define R005.1 and R005.2 for the client behavior already implemented in #42 and bind its regressions.
- Retain generic facade, live-gateway, Qt and release qualification gaps; do not infer those passes from the scoped graph tests.
- [ ] T090 [US1] AXIL-CLIENT-R025.1 Deliver the gallery served read: GalleryFacade and its projection in axil/services/gateway_gallery_facade.py plus the client.gallery attribute, bound to tests/test_gallery_facade.py::test_the_facade_projects_entries_and_folds_refusals_into_its_markers.
- [ ] T091 [US1] AXIL-CLIENT-R025.2 Deliver the grid-snap contract implementation: GridSnapItem, GridSnapPlacement, GridSnapError and assign_grid_snap in axil/utils/grid_snap.py, bound to tests/test_grid_snap.py::test_assignment_is_a_deterministic_bijection_with_consecutive_twins_and_typed_refusals.
- [ ] T092 [US1] AXIL-CLIENT-R025.3 Deliver the gallery panel and its wiring: EmbeddingGalleryPanel in axil/qt/embedding_gallery_panel.py with zoom, hover detail and open on click, and the entry-21 wiring in axil/axil.py and axil/qt/layout_setup.py, bound to tests/test_embedding_gallery_panel.py::test_the_panel_renders_the_grid_and_its_honest_states.
- [ ] T093 [US1] AXIL-CLIENT-R026 The approvals list says when nobody can approve a request, and how to fix it.
  - Files: new: `axil/services/gateway_approvals_facade.py`, `axil/services/gateway_client.py`, `axil/qt/fleet_cockpit.py`, new: `tests/test_approver_gap_panel.py`.
  - Wire: reads `approver_gap: {needed, possible, groups, notice}` of `approvals.list`, and asks with `without_approver` when the caller holds `identity:read`. Wire change: no.
  - Machine: n/a: the row holds no state.
  - Storage: n/a: nothing is stored.
  - Semantics: the notice is plain text and is never read as markup; a request with a gap is sorted before the others.
  - Limits: the notice has at most 500 characters; a longer one is cut and marked as cut.
  - Security: the client decides nothing: the producer filters the list and removes the params.
  - Out of scope: adding a person to a group (the user management page) and the approval itself.
  - Accept: `uv run pytest tests/test_approver_gap_panel.py`.
- [ ] T094 [US1] AXIL-CLIENT-R027 The only person of a new system is asked once whether they approve every kind themselves.
  - Files: new: `axil/qt/owner_approver_dialog.py`, new: `axil/services/gateway_owner_approvers_facade.py`, `axil/services/gateway_client.py`, `axil/axil.py`, new: `tests/test_owner_approver_dialog.py`.
  - Wire: `identity.owner_approvers.get`, `approvals.reauth` and `identity.owner_approvers.choose` with `{choice, list_digest}`. Wire change: no.
  - Refusal triggers: the four codes come from the producer and are shown with its message; the client adds no code.
  - Machine: the state is the producer's; the client holds only whether the question is open.
  - Storage: n/a: nothing is stored, also not that the question was closed.
  - Semantics: one answer in flight at a time; the digest sent is the one of the list on the screen.
  - Limits: the question shows up to 64 groups and scrolls.
  - Security: the second factor is checked by the producer; the client never claims it; a session of an agent never gets the question.
  - Out of scope: the membership of more people and the text of the question (ARBORA-IDENTITY-R034).
  - Accept: `uv run pytest tests/test_owner_approver_dialog.py`.
- [ ] T095 [US1] AXIL-CLIENT-R028 Sign-in shows what waits after an upgrade or a recovery.
  - Files: new: `axil/qt/sign_in_notices.py`, new: `axil/services/gateway_notices_facade.py`, `axil/services/gateway_client.py`, `axil/axil.py`, new: `tests/test_sign_in_notices.py`.
  - Wire: reads `governed.kinds.pending` and the session field `security_notice`. Wire change: no.
  - Machine: n/a: the client holds only whether the second notice is closed for this session.
  - Storage: n/a: nothing is stored.
  - Limits: each sentence has at most 500 characters; a longer one is cut and marked as cut.
  - Security: plain text, never read as markup; the client decides nothing.
  - Out of scope: the texts and the request (arbora).
  - Accept: `uv run pytest tests/test_sign_in_notices.py`.
- [ ] T100 [US1] AXIL-CLIENT-R030.1 Deliver IdeWidget in `axil/qt/ide_widget.py` with entry 22 wiring, bound to `tests/test_ide_view.py::test_ide_widget_injects_the_host_without_a_token_and_loads_lazily`.
- [ ] T101 [US1] AXIL-CLIENT-R030.2 Deliver IdeBridge in `axil/qt/ide_bridge.py` and GatewayClient.channel_request, bound to `tests/test_ide_bridge.py::test_bridge_refuses_unlisted_ops_relays_channels_and_never_exposes_a_credential`.
- [ ] T102 [US1] AXIL-CLIENT-R030.3 Deliver LocalWorkspaceHost in `axil/services/ide_local_host.py` with launch, stop and the quit wiring, bound to `tests/test_ide_local_host.py::test_local_host_starts_one_loopback_child_and_stops_it_on_quit`.
- [ ] T096 [US1] AXIL-CLIENT-R030.4 Deliver the folder, recent, shortcut and notification behaviour in `axil/qt/ide_widget.py`, bound to `tests/test_ide_desktop.py::test_open_folder_recent_shortcuts_and_notifications`.
- [ ] T097 [US1] AXIL-CLIENT-R030.5 Deliver DetachedIdeWindow and the detach handler in `axil/qt/ide_widget.py`, bound to `tests/test_ide_windows.py::test_detach_opens_one_window_per_panel_and_returns_on_close`.
- [ ] T098 [US1] AXIL-CLIENT-R030.6 Deliver `scripts/vendor_ide.py`, the hatch hook extension and the load-time verify, bound to `tests/test_ide_vendor.py::test_vendor_unpacks_the_embed_and_refuses_a_bad_digest`.
- [ ] T099 [US1] AXIL-CLIENT-R030.7 Deliver the IDE panel acceptance journey in `tests/test_ide_acceptance.py` with its fixtures, bound to `tests/test_ide_acceptance.py::test_ide_panel_journey_reads_through_the_gateway_and_exposes_no_credential`.
- [ ] T103 [US1] AXIL-CLIENT-R031 Check the stand-ins.
  - Files: new: `tests/test_answer_stand_ins.py`.
  - Outcome: The test must read every stand-in and fail on a planted wrong field.
  - Refusal triggers: n/a: the row states no refusal.
  - Accept: `pytest tests/test_answer_stand_ins.py::test_every_stand_in_fits_its_schema -q`.
- [ ] T104 [US1] AXIL-CLIENT-R032 Show the running agents.
  - Files: new: `axil/qt/running_agents_panel.py`, new: `axil/services/gateway_running_agents_facade.py`, new: `tests/test_running_agents_panel.py`.
  - Outcome: The test must show three agents, use each control once, and show an empty fleet, a refusal and a gateway that does not answer.
  - Refusal triggers: n/a: the row states no refusal.
  - Accept: `pytest tests/test_running_agents_panel.py::test_every_agent_is_shown_once_and_controlled_by_one_call -q`.
- [ ] T105 [US1] AXIL-CLIENT-R033 Show the live sessions.
  - Files: new: `axil/qt/live_sessions_panel.py`, new: `tests/test_live_sessions_panel.py`.
  - Outcome: The test must show two sessions, end one, end all, and show a provider that does not answer.
  - Refusal triggers: n/a: the row states no refusal.
  - Accept: `pytest tests/test_live_sessions_panel.py::test_every_live_session_is_shown_and_can_be_ended -q`.
- [ ] T106 [US1] AXIL-CLIENT-R033.1 Mark the next action.
  - Files: new: `axil/qt/action_mark.py`, new: `tests/test_action_mark.py`.
  - Outcome: The test must show the mark before each of two actions and end the session by the key.
  - Refusal triggers: n/a: the row states no refusal.
  - Accept: `pytest tests/test_action_mark.py::test_the_mark_comes_before_the_action -q`.
- [ ] T107 [US1] AXIL-CLIENT-R034 Speak an instruction.
  - Files: new: `axil/qt/push_to_talk.py`, new: `tests/test_push_to_talk.py`.
  - Outcome: The test must hold long, hold short, hold without a microphone and without the right to it, and lose the connection at the release.
  - Refusal triggers: SPEECH_TOO_SHORT, CAPTURE_DEVICE_MISSING, PERMISSION_MISSING.
  - Accept: `pytest tests/test_push_to_talk.py::test_one_hold_sends_one_message -q`.
- [ ] T108 [US1] AXIL-CLIENT-R035 Call served operations.
  - Files: new: `axil/services/operations.py`, new: `tests/test_served_operations.py`.
  - Outcome: The test must pass against a stand-in for the operation route.
  - Refusal triggers: UNAVAILABLE.
  - Accept: `pytest tests/test_served_operations.py::test_a_refusal_keeps_the_served_code_and_reason -q`.
- [ ] T109 [US1] AXIL-CLIENT-R036 Ask before a held write.
  - Files: new: `axil/qt/confirm_dialog.py`, `tests/test_served_operations.py`.
  - Outcome: The test must pass against a stand-in for the operation route.
  - Refusal triggers: CANCELLED.
  - Accept: `pytest tests/test_served_operations.py::test_a_no_sends_nothing_more -q`.
- [ ] T110 [US1] AXIL-CLIENT-R037 Answer a chat message.
  - Files: new: `axil/services/assistant.py`, new: `tests/test_assistant_chat.py`.
  - Outcome: The test must pass against a stand-in for the operation route.
  - Refusal triggers: NO_ANSWER.
  - Accept: `pytest tests/test_assistant_chat.py::test_a_message_runs_an_agent_and_returns_its_reply -q`.
