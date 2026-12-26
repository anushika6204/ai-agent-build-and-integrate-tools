from build_and_integrate_tools.contract import ToolRequest, Status


def test_search_order_normal_path(gateway, actor):
    result = gateway.invoke(ToolRequest("search_orders", {"order_id": "O-100"}, actor, "corr-1"))
    assert result.status is Status.COMPLETED
    assert result.data["order_id"] == "O-100"
    assert result.evidence_ids


def test_prepare_refund_is_prepared_not_completed(gateway, actor):
    result = gateway.invoke(ToolRequest(
        "prepare_refund", {"order_id": "O-100", "amount": 49.99, "reason": "damaged"},
        actor, "corr-2", "idem-2", expected_order_version=1))
    assert result.status is Status.PREPARED
    assert result.data["side_effect"] == "preparation_only"
    assert result.data["status"] == "prepared"


def test_result_has_correlation_and_evidence(gateway, actor):
    result = gateway.invoke(ToolRequest("search_orders", {"order_id": "O-100"}, actor, "corr-3"))
    assert result.correlation_id == "corr-3"
    assert result.evidence_ids[0].startswith("ev-")
