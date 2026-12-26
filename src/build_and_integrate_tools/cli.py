from __future__ import annotations

import json
from .contract import Actor, ToolRequest
from .core import ToolGateway


def main() -> None:
    actor = Actor("agent-001", "support_refund_preparer",
                  frozenset({"orders:read", "refunds:prepare"}))
    gateway = ToolGateway()
    requests = [
        ToolRequest("search_orders", {"order_id": "O-100"}, actor, "corr-demo-search"),
        ToolRequest("prepare_refund",
                    {"order_id": "O-100", "amount": 49.99, "reason": "item_not_received"},
                    actor, "corr-demo-refund", "idem-demo-001", expected_order_version=1),
    ]
    for request in requests:
        result = gateway.invoke(request)
        output = result.to_dict()
        output["safe_next_action"] = gateway.explain_recovery(result)
        print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
