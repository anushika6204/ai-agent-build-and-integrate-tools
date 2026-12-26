# Reproducible defect record

## Defect: duplicate refund preparation through request replay

**Unsafe fixture (before fix):** a naive handler calls `prepare_refund()` each time it receives a request and does not persist or compare an idempotency key. Replaying the same request therefore invokes the protected adapter twice. The behavior can be reproduced by removing the idempotency lookup/write in `ToolGateway.invoke()` and running `test_duplicate_refund_replay_is_idempotent`.

**Expected:** an exact replay with the same key and canonical arguments returns the original prepared result without another adapter invocation. Reusing the key with different arguments is rejected.

**Fix:** `ToolGateway` stores `(request_fingerprint, result)` under the idempotency key. Exact matches replay the prior result; mismatches are rejected before adapter invocation.

**Regression evidence:** `test_duplicate_refund_replay_is_idempotent` and `test_conflicting_idempotency_replay_rejected`.

**Residual risk:** this in-memory map is process-local. Production use requires durable, atomic, shared idempotency storage and provider-side reconciliation.
