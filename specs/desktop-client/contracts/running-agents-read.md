# Seam: the running agents and their controls at the desktop door

Provider: arbora ARBORA-CAPACITY-R755
Provider: arbora ARBORA-CAPACITY-R756
Consumer: axil AXIL-CLIENT-R025

## Wire shape

The desktop sends one authenticated `POST /api/v1/ops/<op>` per call through the gateway client. The running-agents read (`ARBORA-CAPACITY-R755`) answers every running or queued agent with its run, class, endpoint, state, stage, budget draw and available controls; the controls are the served pause, resume, stop and prioritise operations (`ARBORA-CAPACITY-R756`). `RunningAgentsPanel` renders the read and posts the control for the selected agent; it composes no view from private state and holds no control logic.

## Refusal codes

A refusal is served as `{"ok": false, "error": {code, ...}}` and the facade resolves it to a status line with the served code; the control refusals are `NOT_FOUND`, `FORBIDDEN` and `CONFLICT` of `ARBORA-CAPACITY-R756`. A broken transport resolves the offline line.

## Authoritative types

The answer type and the control operations are arbora's (`ARBORA-CAPACITY-R755`, `ARBORA-CAPACITY-R756`); the desktop's types are the facade of `axil/services/gateway_running_agents_facade.py` and the panel.

## Test vectors

`tests/test_running_agents_panel.py::test_the_panel_lists_every_agent_and_each_control_calls_its_operation` (planned) proves the panel; arbora proves the served read and controls in its fleet and API suites.
