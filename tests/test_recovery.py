from build_and_integrate_tools.adapters import InMemoryOrderAdapter
from build_and_integrate_tools.contract import ToolRequest, Status
from build_and_integrate_tools.core import ToolGateway
from build_and_integrate_tools.recovery import safe_next_action


def test_timeout_is_explicit_and_write_not_retried(actor):
    adapter = InMemoryOrderAdapter(timeout=True)
    gateway = ToolGateway(adapter)
    result = gateway.invoke(ToolRequest("search_orders", {"order_id": "O-100"}, actor, "c-timeout"))
    assert result.status is Status.TIMED_OUT
    assert len(adapter.invocations) == 1
    assert "Check adapter/provider state" in safe_next_action(Status.TIMED_OUT)


def test_unknown_order_unresolved_before_adapter(gateway, actor):
    result = gateway.invoke(ToolRequest("search_orders", {"order_id": "O-missing"}, actor, "c-missing"))
    assert result.status is Status.UNRESOLVED
    assert gateway.adapter.invocations == []


def test_recovery_for_prepared_never_says_execute():
    action = safe_next_action(Status.PREPARED)
    assert "do not execute payment" in action


def test_adapter_exception_does_not_leak_details(actor):
    class BrokenAdapter(InMemoryOrderAdapter):
        def search_orders(self, order_id, actor_id):
            self.invocations.append("search_orders")
            raise RuntimeError("secret token=super-secret")
    adapter = BrokenAdapter()
    gateway = ToolGateway(adapter)
    result = gateway.invoke(ToolRequest("search_orders", {"order_id": "O-100"}, actor, "c-fail"))
    assert result.status is Status.FAILED
    assert "super-secret" not in (result.reason or "")
