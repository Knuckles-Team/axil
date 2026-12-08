# Seam: the served world envelopes at the desktop door

Provider: arbora ARBORA-WORLD-R001
Provider: arbora ARBORA-WORLD-R002
Provider: arbora ARBORA-WORLD-R003
Provider: arbora ARBORA-WORLD-R004
Provider: arbora ARBORA-WORLD-R005
Provider: arbora ARBORA-WORLD-R006
Provider: arbora ARBORA-WORLD-R007
Provider: arbora ARBORA-WORLD-R008
Consumer: axil AXIL-CLIENT-R023
Consumer: axil AXIL-CLIENT-R023.1
Consumer: axil AXIL-CLIENT-R023.2

## Wire shape

The desktop sends one authenticated `POST /api/v1/ops/<op>` through the new `GatewayRoutes.world_query` route (axil/services/gateway_routes.py) for each of the six served operations `world.nearby`, `world.bbox`, `world.track`, `world.timeline`, `world.layers.rollup` and `world.entity.resolve`. Arbora wraps every served envelope as `{"ok": true, "result": {"value": <envelope>}, "meta": ...}`; the route unwraps the value and `WorldFacade` (axil/services/gateway_world_facade.py) exposes the six reads as `client.world`, rendered text-first by `WorldPanel` (axil/qt/world_panel.py). Each envelope is version 1 with its echo key; an item carries `id`, `class`, optional `name`, `geoLatitude`, `geoLongitude`, `observedAt`, a string `estimateKind` and optional `source`, plus `distance_km` on nearby reads and `fixSequence` on track reads — the same shapes the browser and terminal surfaces validate.

## Refusal codes

A refusal is served as `{"ok": false, "error": {code, source, message, retryable, details}}`; the route raises `WorldQueryRefused(code, reason)` with the served code and reason unchanged, and the facade resolves `{"refused": true, "code": ..., "reason": ...}` so the served reason reaches the panel's status line verbatim. A broken transport never reaches Qt as an exception: it resolves `{"offline": true, "error_type": ...}` under the desktop's graceful-offline contract. The stable refusal codes are defined by the provider rows above.

## Authoritative types

The served envelope builders in `arbora/api/ops/world.py` are the authority. The desktop's types are the `GatewayRoutes.world_query` unwrap and `WorldQueryRefused` of axil/services/gateway_routes.py and the six `WorldFacade` reads of axil/services/gateway_world_facade.py; drift at this seam is caught by the facade contract test and the panel render test.

## Test vectors

The consumer vectors are `tests/test_world_facade.py::test_the_route_unwraps_the_envelope_and_raises_the_served_refusal` (the route answers the served envelope and raises the served refusal unchanged) and `tests/test_world_facade.py::test_the_facade_swallows_transport_and_passes_refusals_through` (the facade keeps the graceful-offline contract, never raising into Qt); and `tests/test_world_panel.py::test_the_panel_renders_the_envelope_and_its_honest_states` (one envelope renders as rows, with honest refusal, offline and empty lines). The provider vectors ship with arbora's world-query tests.
