# Seam: running agents and live sessions

Provider: arbora ARBORA-CAPACITY-R755
Consumer: axil AXIL-CLIENT-R032
Provider: arbora ARBORA-CAPACITY-R756
Consumer: axil AXIL-CLIENT-R032
Provider: arbora ARBORA-FLEET-R140.8
Consumer: axil AXIL-CLIENT-R033
Provider: arbora ARBORA-FLEET-R140.9
Consumer: axil AXIL-CLIENT-R033

## Wire shape

The panel reads a page of agents or sessions and sends a control with the id of one of them and an idempotency key.

## Refusal codes

The view shows the code of the operation unchanged and adds none.

## Authoritative types

The answer models of arbora own the types. The client holds no copy.

## Test vectors

`tests/test_running_agents_panel.py` and `tests/test_live_sessions_panel.py` (planned).
