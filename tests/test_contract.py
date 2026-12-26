import pytest
from build_and_integrate_tools.contract import Actor, ToolRequest, Status
from build_and_integrate_tools.state import ExecutionState


def test_actor_requires_identity_and_scope():
    with pytest.raises(ValueError):
        Actor("", "support_readonly", frozenset({"orders:read"}))
    with pytest.raises(ValueError):
        Actor("a", "support_readonly", frozenset())


def test_request_requires_tool_and_correlation(actor):
    with pytest.raises(ValueError):
        ToolRequest("", {}, actor, "c")
    with pytest.raises(ValueError):
        ToolRequest("search_orders", {}, actor, "")


def test_state_rejects_invalid_terminal_transition():
    state = ExecutionState("c")
    state.transition(Status.COMPLETED)
    with pytest.raises(ValueError):
        state.transition(Status.PREPARED)
