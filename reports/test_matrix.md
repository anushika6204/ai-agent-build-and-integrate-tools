# Test matrix

| Assessment requirement | Evidence / test |
|---|---|
| Required fields and invalid contract boundaries | `test_contract.py` |
| Normal order search | `test_search_order_normal_path` |
| Refund preparation distinct from completed refund | `test_prepare_refund_is_prepared_not_completed` |
| Correlation ID and evidence | `test_result_has_correlation_and_evidence` |
| Unknown tool rejected before execution | `test_unknown_tool_denied_before_execution` |
| Missing scope / role | `test_missing_scope_denied_before_execution` |
| Malformed arguments | `test_malformed_arguments_rejected_before_execution` |
| Missing idempotency key | `test_missing_idempotency_rejected` |
| Stale state | `test_stale_order_version_rejected` |
| Exact duplicate replay | `test_duplicate_refund_replay_is_idempotent` |
| Conflicting duplicate replay | `test_conflicting_idempotency_replay_rejected` |
| Ownership | `test_ownership_denied_before_execution` |
| Over-budget / rate limit | `test_over_budget_blocked_before_execution`, `test_actor_rate_limit_blocks_before_execution` |
| No self-confirmation | `test_no_self_confirmation_of_generated_content` |
| Timeout / no automatic retry | `test_timeout_is_explicit_and_write_not_retried` |
| Unresolved result | `test_unknown_order_unresolved_before_adapter` |
| Recovery | `test_recovery_for_prepared_never_says_execute` |
| Privacy / exception redaction | `test_adapter_exception_does_not_leak_details` |
| State integrity | `test_state_rejects_invalid_terminal_transition` |
