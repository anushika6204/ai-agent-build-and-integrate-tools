from build_and_integrate_tools.adapters import InMemoryOrderAdapter
from build_and_integrate_tools.contract import Actor, ToolRequest, Status
from build_and_integrate_tools.core import ToolGateway


def test_unknown_tool_denied_before_execution(gateway, actor):
    result = gateway.invoke(ToolRequest("delete_order", {"order_id": "O-100"}, actor, "c-unknown"))
    assert result.status is Status.DENIED
    assert gateway.adapter.invocations == []


def test_missing_scope_denied_before_execution(gateway, readonly_actor):
    result = gateway.invoke(ToolRequest(
        "prepare_refund", {"order_id": "O-100", "amount": 10, "reason": "x"},
        readonly_actor, "c-scope", "idem-scope"))
    assert result.status is Status.DENIED
    assert gateway.adapter.invocations == []


def test_malformed_arguments_rejected_before_execution(gateway, actor):
    result = gateway.invoke(ToolRequest("search_orders", {"order_id": "O-100", "extra": 1}, actor, "c-bad"))
    assert result.status is Status.REJECTED
    assert gateway.adapter.invocations == []


def test_missing_idempotency_rejected(gateway, actor):
    result = gateway.invoke(ToolRequest(
        "prepare_refund", {"order_id": "O-100", "amount": 10, "reason": "x"},
        actor, "c-no-idem"))
    assert result.status is Status.REJECTED
    assert gateway.adapter.invocations == []


def test_stale_order_version_rejected(gateway, actor):
    result = gateway.invoke(ToolRequest("search_orders", {"order_id": "O-100"}, actor,
                                        "c-stale", expected_order_version=99))
    assert result.status is Status.REJECTED
    assert gateway.adapter.invocations == []


def test_duplicate_refund_replay_is_idempotent(gateway, actor):
    args = {"order_id": "O-100", "amount": 10.0, "reason": "approved_reason"}
    first = gateway.invoke(ToolRequest("prepare_refund", args, actor, "c-first", "idem-shared"))
    calls = len(gateway.adapter.invocations)
    second = gateway.invoke(ToolRequest("prepare_refund", args, actor, "c-second", "idem-shared"))
    assert first.status is Status.PREPARED and second.status is Status.PREPARED
    assert len(gateway.adapter.invocations) == calls


def test_conflicting_idempotency_replay_rejected(gateway, actor):
    gateway.invoke(ToolRequest("prepare_refund",
        {"order_id": "O-100", "amount": 10.0, "reason": "first"},
        actor, "c-first-conflict", "idem-conflict"))
    calls = len(gateway.adapter.invocations)
    result = gateway.invoke(ToolRequest("prepare_refund",
        {"order_id": "O-100", "amount": 11.0, "reason": "different"},
        actor, "c-second-conflict", "idem-conflict"))
    assert result.status is Status.REJECTED
    assert len(gateway.adapter.invocations) == calls


def test_ownership_denied_before_execution(gateway):
    other = Actor("agent-999", "support_refund_preparer",
                  frozenset({"orders:read", "refunds:prepare"}))
    result = gateway.invoke(ToolRequest("search_orders", {"order_id": "O-100"}, other, "c-owner"))
    assert result.status is Status.DENIED
    assert gateway.adapter.invocations == []


def test_over_budget_blocked_before_execution(actor):
    from build_and_integrate_tools.policy import Policy, Limits
    adapter = InMemoryOrderAdapter()
    gateway = ToolGateway(adapter, Policy(limits=Limits(max_estimated_cost_units=0)))
    result = gateway.invoke(ToolRequest("search_orders", {"order_id": "O-100"}, actor, "c-budget"))
    assert result.status is Status.BLOCKED
    assert adapter.invocations == []


def test_actor_rate_limit_blocks_before_execution(actor):
    from build_and_integrate_tools.policy import Policy, Limits
    adapter = InMemoryOrderAdapter()
    gateway = ToolGateway(adapter, Policy(limits=Limits(calls_per_actor=0)))
    result = gateway.invoke(ToolRequest("search_orders", {"order_id": "O-100"}, actor, "c-rate"))
    assert result.status is Status.BLOCKED
    assert adapter.invocations == []


def test_no_self_confirmation_of_generated_content(gateway, actor):
    result = gateway.invoke(ToolRequest("prepare_refund",
        {"order_id": "O-100", "amount": 10.0, "reason": "test"},
        actor, "c-proof", "idem-proof"))
    assert result.status is Status.PREPARED
    evidence = [e for e in gateway.evidence if e.kind == "adapter_result"]
    assert evidence and evidence[0].source == "deterministic_adapter"
    assert evidence[0].verified is True
    assert result.data["status"] != "completed"
