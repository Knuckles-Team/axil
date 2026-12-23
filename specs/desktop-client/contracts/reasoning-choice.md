# Seam: choice of the reasoning setting

Provider: arbora ARBORA-OPS-R878.1
Consumer: axil AXIL-CLIENT-R035
Provider: arbora ARBORA-OPS-R930.1
Consumer: axil AXIL-CLIENT-R035
Provider: arbora ARBORA-OPS-R930.3
Consumer: axil AXIL-CLIENT-R035

## Wire shape

The client reads the values of a model, sends one wish with a message and reads the asked, chosen and used setting of an answer.

## Refusal codes

The view shows the code of the operation unchanged and adds none.

## Authoritative types

The answer models of arbora own the types. The client holds no copy.

## Test vectors

`tests/test_reasoning_picker.py` (planned).
