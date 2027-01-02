# Computer-use approval

Seam between the approval gate of the served door and the confirmation dialog of the desktop session.

Provider: arbora ARBORA-FLEET-R140.3
Consumer: axil AXIL-CLIENT-R051.6

## Wire shape

A declared destructive computer-use call is dispatched only when the gate of the door allows it. The desktop dialog for a risk-flagged command does not replace that gate and does not weaken it.

## Refusal codes

- Door: `APPROVAL_REQUIRED`.
- Desktop: `CONFIRMATION_DECLINED`.

## Authoritative types

The gate and its refusal are owned by arbora (`ARBORA-FLEET-R140.3`). The desktop keeps no approval state of its own.

## Test vectors

`tests/test_computer_use_confirm.py::test_a_flagged_command_asks_once_and_a_decline_resolves_it_declined` (planned) holds a flagged command and a declined one.
