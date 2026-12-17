# AXIL-CLIENT — Research

## Grounding

- Entry point: `axil/axil.py:279` (`main`) starts the desktop client and builds the `Axil` window at `axil/axil.py:64`.
- Gateway: `axil/services/gateway_client.py:59` (`GatewayClient`) is the one served backend adapter for `AXIL-CLIENT-R001` and `AXIL-CLIENT-R003`.
- World route: `axil/services/gateway_routes.py:129` (`world_query`) and `axil/services/gateway_routes.py:27` (`WorldQueryRefused`) serve `AXIL-CLIENT-R023`.
- Layout: `axil/qt/layout_setup.py:1` builds the sidebar and central pane that host the lazy panels of `AXIL-CLIENT-R008`.
- Constitution: `.specify/memory/constitution.md:15` (R-I presents, arbora decides), `:23` (R-II mandatory tests), `:31` (R-III no host data).
- Contract: `contracts/world-envelope.md:1`.
- Store: none; the client keeps no durable state, and the registry and packaging models are validated in memory (`AXIL-CLIENT-R002`, `AXIL-CLIENT-R012`).
- Existing rows: `AXIL-CLIENT-R001` to `AXIL-CLIENT-R025`.
- IDE rows: `AXIL-CLIENT-R030` copies the pattern of `AXIL-CLIENT-R022` (`axil/qt/city_widget.py:62`, `axil/qt/city_bridge.py:61`, `scripts/vendor_city.py:1`). The quit path is `Axil.closeEvent` (`axil/axil.py:277`), which calls each panel `cleanup`. Search `git grep -n 'AXIL-CLIENT-R030'` across all local branches found no use before this change; R026 to R029 are also free.
- Cross-repo IDE rows: `IDE-PACKAGE-R001.4`, `IDE-PACKAGE-R001.6`, `IDE-PACKAGE-R002.1`, `IDE-PACKAGE-R002.2`, `IDE-PACKAGE-R002.4`, `IDE-PACKAGE-R003.1` to `IDE-PACKAGE-R003.4`, `IDE-EDITOR-R001.6` and `CONN-WORKSPACE-CONNECTOR-HOST-R001.4`, named in `contracts/ide-embed.md:1`.
- Terminal: `AXIL-CLIENT-R007` is unchanged (`axil/qt/terminal_widget.py:62`).
- Cross-repo rows: `ARBORA-WORLD-R001` to `ARBORA-WORLD-R008`, named in `contracts/world-envelope.md:1`, checked against the spec id index.

## Assumptions

- A-1: A one-word refusal such as UNAVAILABLE is not a gate-valid code. Status: decided D-1. Decision: the Outcome and matrix cells name it and the row says `Refuses: none.`.
- A-2: The client returns typed enums and message strings for most failures. Status: resolved-by-fact `axil/services/gateway_routes.py:27`. Decision: only rows whose code names a declared code cite one.
- A-3: The Arbora world rows are not in the cross-repo index. Status: decided D-2. Decision: the seam contract keeps the provider IDs and no row here depends on them.
- A-4: Row dependencies must form no cycle. Status: decided D-3. Decision: R020.14 and R020.29 are independent import scans, so both carry `Depends: none.`.
- A-5: Several rows still say planned for code that exists. Status: decided D-4. Decision: the clauses follow the code and the status words stay unchanged, because status is computed.
- A-6: The connector for the local location can be installed beside axil and binds loopback. Status: decided D-9. Decision: `AXIL-CLIENT-R030.3` starts it as a child and reports the location unreachable when it is absent.
- A-7: The embed package exposes the digest command and the detach request. Status: decided D-10. Decision: the command is a provider row (`IDE-PACKAGE-R001.6`); the detach request is an open request to that owner, recorded in `plan.md`.
- A-8: The Qt socket class can send an authorization header. Status: decided D-11. Decision: `GatewayClient.channel_request` returns the URL and headers and `AXIL-CLIENT-R030.2` uses them; the plan names the fallback.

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
- cross-repo-index: C-3, C-4
- constitution: none found against R-I to R-III; every row reaches data through the served gateway
- ecosystem-boundaries: none found; axil presents and Arbora owns the served operations; the connector owns the workspace runtime
- C-1: The author's draft made `AXIL-CLIENT-R020.14` and `AXIL-CLIENT-R020.29` depend on each other. The original rows named no dependency, and the two import scans in `tests/test_source_quality.py:313` and `:330` share no input. Resolution: decided D-3.
- C-2: `tls_verify` at `axil/services/gateway_envelope.py:59` tests the literal string `"https"`, which is always true, so it always returns `ssl.create_default_context()`. That context verifies certificates, so the client does verify TLS. The old prose about a verified credential has no code: no module sets an authorization header. Resolution: decided D-5.
- C-3: `AXIL-CLIENT-R023` names `ARBORA-WORLD-R001` to `ARBORA-WORLD-R008` and no row with those IDs exists in any repository. Resolution: decided D-2.
- C-4: `AXIL-CLIENT-R030.3` and `AXIL-CLIENT-R030.2` cite rows of repositories that are not yet in the index. The contract `contracts/ide-embed.md` names both sides. Resolution: decided D-12.

## Decisions

- D-1: A refusal code needs an underscore. One-word outcomes such as UNAVAILABLE appear in the Outcome and the matrix cells only.
- D-2: A seam to rows no repository defines stays in the contract file, and no row here lists them in `Depends:`.
- D-3: A dependency needs a real shared input. The two import scans R020.14 and R020.29 have none, so neither depends on the other.
- D-4: Clauses follow the code, and a row that says planned for built code keeps its text.
- D-5: R003, spec.md and plan.md now state the code: a local-host rule for plaintext and the default verifying TLS context. They no longer claim a verified credential.
- D-6: `run_specialist` in `axil/qt/widget_mapper.py` returned a fabricated success result when `run_agent_workflow` raised, conflicting with the no-false-success rule of R005.3. Resolution: delivered as `AXIL-CLIENT-R011.1`; the card accepts the worker `progress_cb` keyword, reports the workflow failure through the worker error path, and the bound test proves it.
- D-7: `WorldPanel` builds its own `GatewayClient` only when no gateway is passed (`axil/qt/world_panel.py:60`). The window passes the shared one (`axil/axil.py:205`), so R023.2 holds.
- D-8: `CityBridge.invoke` emits the single-word codes REFUSED, UNAVAILABLE and TIMEOUT (`axil/qt/city_bridge.py:90-110`). They fail the underscore rule, so R022.3 lists CLIENT_UNAVAILABLE, the gateway result the bridge maps, as its Refuses code.
- D-9: Axil starts the local connector as a child and stops it on quit. A separate service outlives the client and needs its own supervision.
- D-10: The embed is vendored and verified like the city kit. A remote origin breaks the offline desktop and the digest rule.
- D-11: Channel sockets live in Python, so the page never holds a credential.
- D-12: A cross-repository row that no index holds yet stays in the contract and the `Depends:` clause. The index check accepts it.
- D-13: Superseded by the package. Events leave the page as `arbora-ide:<event>` and the host sends actions through `window.arboraIde.dispatch`.

## Alternatives

- Add a stub row for the Arbora world operations. Rejected: the owning repository defines its own rows.
- Rewrite the stale line numbers in every row. Rejected: the brief limits row edits to readiness findings.
- Count one-word codes as refusal codes. Rejected: the gate needs an underscore in each code.
- Embed the IDE through a second web page that opens its own socket. Rejected: the page needs a token. That breaks the Python-only credential rule.
- Reuse the console terminal of `AXIL-CLIENT-R007` for workspace shells. Rejected: it runs a local shell with no workspace trust and no audit.
- Run the connector as a long-lived service. Rejected: it outlives the client and needs separate supervision.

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
- Rows R030 to R030.7: Author: spec-ide author agent (axil). Reviewer: reviewer-axil-ide.
- R-12: R030.1 set `platform` to the string `desktop`, but the package type is an object with `kind`, `reservedShortcuts` and `allowedOrigins`. Closed by: AXIL-CLIENT-R030.1
- R-13: R030.2 and the contract made the page raise `arbora-ide:confirm`, but the package contract says the host resolves every plan and approval. Closed by: AXIL-CLIENT-R030.2
- R-14: R030.2 relayed to the channel endpoint without the ticket step and route of the channel decision (`workspace.channel.open`, one-use `channel_id`, `/api/v1/workspaces/{id}/channel/{kind}`). Closed by: AXIL-CLIENT-R030.2
- R-15: R030.3 and the plan left the reach of a loopback child open, but arbora never dials a client machine. Closed by: AXIL-CLIENT-R030.3
- R-16: R030.4 opened a folder through `workspace.open`, which takes repository, branch, location and key, not a path. Closed by: AXIL-CLIENT-R030.4
- R-17: R030.4 and R030.5 consumed the page events `review`, `detach` and `dispatch`, but no row of the package defines how they leave the embed page. Closed by: decided D-13
- R-18: The contract lacked `HOST_CONTRACT_UNSUPPORTED`, which the package handshake emits. Closed by: AXIL-CLIENT-R030.1
- R-19: R030.1, R030.2 and R030.5 used `arbora-ide:event` and `arbora-ide:dispatch`, which the package did not define. Closed by: AXIL-CLIENT-R030.1, decided D-13
- R-20: R030.2 resolved plans in the bridge, but the package returns the `PlanPreview` and raises `confirm`. Closed by: AXIL-CLIENT-R030.2
- R-21: R030.5 did not depend on the detach row of the editor. Closed by: AXIL-CLIENT-R030.5
- R-22: wording pass: long sentences, one banned word, one modal hedge and two term clusters rewritten. Meaning unchanged. Closed by: wording pass of AXIL-CLIENT-R030
