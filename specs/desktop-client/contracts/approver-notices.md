# Approver notices

The two texts and the two operations are owned by arbora; this file is the client side.

Provider: arbora ARBORA-OPS-R945.7
Provider: arbora ARBORA-IDENTITY-R034
Provider: arbora ARBORA-OPS-R918.12
Provider: arbora ARBORA-OPS-R945.10
Provider: arbora ARBORA-IDENTITY-R036
Consumer: axil AXIL-CLIENT-R026
Consumer: axil AXIL-CLIENT-R027
Consumer: axil AXIL-CLIENT-R028

## Wire shape

- `governed.kinds.pending` answers `{action_id, kinds, notice}`; the session read may carry `security_notice`.
- `approvals.list`: an item may carry `approver_gap: {needed, possible, groups, notice}`; the filter `without_approver` needs `identity:read`.
- `identity.owner_approvers.get` answers `{state, question, groups: [{group_id, scopes, approves}], list_digest}`.
- `identity.owner_approvers.choose` takes `{choice, list_digest}`.
- `approvals.reauth` runs the second factor of the session.

## Refusal codes

- The list adds no code; a refused read is the refusal of `approvals.list`.
- `IDENTITY_OWNER_CHOICE_ANSWERED`: passes through with the served message.
- `IDENTITY_OWNER_NOT_SOLE`: passes through with the served message.
- `IDENTITY_OWNER_REAUTH_REQUIRED`: passes through with the served message.
- `IDENTITY_OWNER_LIST_CHANGED`: passes through with the served message.

## Authoritative types

`ApproverGap`, `OwnerApproverOffer` and `OwnerApproverChoice` of the arbora operation registry.

## Test vectors

- `tests/test_sign_in_notices.py::test_served_notices_show_after_sign_in_and_link_to_the_request`
- `tests/test_approver_gap_panel.py::test_a_request_nobody_can_approve_shows_the_served_notice`
- `tests/test_owner_approver_dialog.py::test_the_owner_is_asked_once_and_only_the_answer_is_sent`
