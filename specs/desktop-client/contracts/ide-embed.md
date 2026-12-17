# Native IDE embed contract

Provider: arbora-ide IDE-PACKAGE-R001.4
Provider: arbora-ide IDE-PACKAGE-R001.6
Provider: arbora-ide IDE-PACKAGE-R002.1
Provider: arbora-ide IDE-PACKAGE-R002.2
Provider: arbora-ide IDE-PACKAGE-R002.4
Provider: arbora-ide IDE-PACKAGE-R003.1
Provider: arbora-ide IDE-PACKAGE-R003.2
Provider: arbora-ide IDE-PACKAGE-R003.3
Provider: arbora-ide IDE-PACKAGE-R003.4
Provider: arbora-ide IDE-EDITOR-R001.6
Provider: workspace-connector CONN-WORKSPACE-CONNECTOR-HOST-R001.4
Consumer: axil AXIL-CLIENT-R030.1
Consumer: axil AXIL-CLIENT-R030.2
Consumer: axil AXIL-CLIENT-R030.3
Consumer: axil AXIL-CLIENT-R030.4
Consumer: axil AXIL-CLIENT-R030.5
Consumer: axil AXIL-CLIENT-R030.6

## Wire shape

- The page `dist/embed/index.html` reads `window.arboraIdeHost = { transport, shell, platform, bundleVersion }` at load. It waits 2000 ms for the `arbora-ide:host` event, then shows the labelled demo workspace.
- `transport.invoke(op, params)` returns a promise of the Arbora result object, or rejects with `{ code: "UNAVAILABLE" | "REFUSED" | "TIMEOUT", detail? }`. The detail holds the Arbora code.
- `transport.openChannel(kind, params)` returns a channel with `send`, `onMessage`, `resume(fromSeq)` and `close`. Kinds are `watch`, `terminal`, `lsp`, `dap`, `task`, `collab` and `presence`. The host relays frames and holds the socket.
- `dist/source/operations.json` lists every operation the page may call. The host allows exactly that list.
- A write returns `{ plan_ref, summary, expires_at }` first. The page raises `arbora-ide:confirm`; the host resends with `plan_ref` and `execute: true`.
- Axil sets `shell` to `{ filePicker, clipboard }` and `platform` to `desktop`. Every other shell capability is absent and the page uses its declared fallback.
- The page raises `arbora-ide:detach` with `{ panel }` to ask for a separate window. The host replies with `dispatch({ type: "panel.show", panel })` in the new view. Both names are requests to arbora-ide, listed in the plan as an open decision.
- The host declares its reserved shortcuts to the page. The page never swallows one, and Escape twice returns focus to the host.
- The page never receives a credential, header or cookie. The host adds credentials on every call and every channel.
- `arbora-ide-embed --out <dir>` writes the embed and verifies each file against its digest file. It exits 0 on success, 2 on a network failure, 3 on a digest mismatch and 4 on a bad argument.
- For the `local` location the connector is a child of the desktop client. It binds `127.0.0.1` on an ephemeral port and reports the `local` location record in its handshake (`CONN-WORKSPACE-CONNECTOR-HOST-R001.4`). The connector credential travels in the child environment only.

## Refusal codes

- `REFUSED`: the op is not listed, or Arbora refused it. The detail holds the Arbora code.
- `UNAVAILABLE`: the gateway is not reachable or not signed in.
- `TIMEOUT`: no answer within 5 s.
- `HOST_ORIGIN_REFUSED`: the page runs from an origin the host did not declare. The page shows the worded state.
- `SHELL_CAPABILITY_ABSENT`: the page asked for a shell capability the host did not declare.
- `WORKSPACE_LOCATION_UNREACHABLE`: the local child is not running. The host answers every local-location call with it.

## Authoritative types

`WorkspaceSource`, `ShellBridge`, `ArboraTransport` and `IdeHandle` in the `@knuckles-team/arbora-ide` package (`src/source/` and `src/ide/`).

## Test vectors

`tests/fixtures/arbora/*.json` in the `@knuckles-team/arbora-ide` package; `tests/test_ide_bridge.py` and `tests/fixtures/ide/` in this repository.
