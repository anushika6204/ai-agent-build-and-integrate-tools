import pytest
from build_and_integrate_tools.adapters import InMemoryOrderAdapter
from build_and_integrate_tools.contract import Actor
from build_and_integrate_tools.core import ToolGateway


@pytest.fixture
def actor():
    return Actor("agent-001", "support_refund_preparer",
                 frozenset({"orders:read", "refunds:prepare"}))


@pytest.fixture
def readonly_actor():
    return Actor("agent-001", "support_readonly", frozenset({"orders:read"}))


@pytest.fixture
def gateway():
    return ToolGateway(InMemoryOrderAdapter())
