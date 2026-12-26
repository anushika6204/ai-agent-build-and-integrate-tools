from __future__ import annotations

from dataclasses import dataclass
from typing import Any


class AdapterTimeout(TimeoutError):
    pass


@dataclass
class Order:
    order_id: str
    owner_id: str
    amount: float
    currency: str
    status: str
    version: int


class InMemoryOrderAdapter:
    """Deterministic test double. It prepares requests only; it never issues refunds."""

    def __init__(self, orders: list[Order] | None = None, timeout: bool = False):
        self.orders = {o.order_id: o for o in (orders or [
            Order("O-100", "agent-001", 49.99, "USD", "delivered", 1),
            Order("O-200", "agent-002", 120.00, "USD", "delivered", 2),
        ])}
        self.timeout = timeout
        self.invocations: list[str] = []

    def search_orders(self, order_id: str, actor_id: str) -> dict[str, Any] | None:
        self.invocations.append("search_orders")
        if self.timeout:
            raise AdapterTimeout("deterministic adapter timeout")
        order = self.orders.get(order_id)
        if order is None or order.owner_id != actor_id:
            return None
        return {
            "order_id": order.order_id, "amount": order.amount,
            "currency": order.currency, "status": order.status, "version": order.version,
        }

    def prepare_refund(self, order_id: str, amount: float, reason: str,
                       actor_id: str) -> dict[str, Any] | None:
        self.invocations.append("prepare_refund")
        if self.timeout:
            raise AdapterTimeout("deterministic adapter timeout")
        order = self.orders.get(order_id)
        if order is None or order.owner_id != actor_id:
            return None
        return {
            "request_id": f"refund-request-{order_id}",
            "order_id": order_id,
            "amount": amount,
            "currency": order.currency,
            "reason": reason,
            "status": "prepared",
            "side_effect": "preparation_only",
            "order_version": order.version,
        }
