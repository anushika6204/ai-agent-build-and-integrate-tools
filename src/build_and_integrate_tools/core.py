from __future__ import annotations

import hashlib
import json
import time
from typing import Any

from .adapters import AdapterTimeout, InMemoryOrderAdapter
from .contract import Actor, Status, ToolRequest, ToolResult, ToolSpec
from .evidence import EvidenceRecord
from .policy import Policy
from .recovery import safe_next_action
from .state import ExecutionState


TOOL_REGISTRY = {
    "search_orders": ToolSpec(
        "search_orders", "orders:read", "read",
        frozenset({"order_id"}), frozenset({"order_id"}), 1, 1000
    ),
    "prepare_refund": ToolSpec(
        "prepare_refund", "refunds:prepare", "write_preparation",
        frozenset({"order_id", "amount", "reason"}),
        frozenset({"order_id", "amount", "reason"}), 2, 1000
    ),
}


class ToolGateway:
    """Only trusted application entry point for tool execution."""

    def __init__(self, adapter: InMemoryOrderAdapter | None = None,
                 policy: Policy | None = None):
        self.adapter = adapter or InMemoryOrderAdapter()
        self.policy = policy or Policy()
        self.idempotency: dict[str, tuple[str, ToolResult]] = {}
        self.actor_calls: dict[str, int] = {}
        self.evidence: list[EvidenceRecord] = []
        self.states: dict[str, ExecutionState] = {}

    def _record(self, request: ToolRequest, kind: str, source: str,
                verified: bool, detail: dict[str, Any]) -> str:
        record = EvidenceRecord.create(request.correlation_id, kind, source, verified, detail)
        self.evidence.append(record)
        return record.evidence_id

    def _finish(self, request: ToolRequest, status: Status, reason: str | None = None,
                data: dict[str, Any] | None = None, evidence_ids: list[str] | None = None) -> ToolResult:
        state = self.states.setdefault(request.correlation_id, ExecutionState(request.correlation_id))
        if state.status is None:
            state.transition(status)
        result = ToolResult(status, request.correlation_id, request.tool_name, reason,
                            data or {}, evidence_ids or [])
        return result

    def invoke(self, request: ToolRequest) -> ToolResult:
        start = time.monotonic()
        state = self.states.setdefault(request.correlation_id, ExecutionState(request.correlation_id))
        spec = TOOL_REGISTRY.get(request.tool_name)

        # Validate tool, shape and actor before the adapter can be reached.
        if spec is None:
            return self._finish(request, Status.DENIED, "unknown tool")
        if request.actor.actor_id.strip() == "" or request.actor.role.strip() == "":
            return self._finish(request, Status.REJECTED, "invalid actor")
        if set(request.arguments) != set(spec.allowed_arguments):
            return self._finish(request, Status.REJECTED, "arguments missing or unexpected")
        if any(v is None for v in request.arguments.values()):
            return self._finish(request, Status.REJECTED, "null argument")
        if spec.required_scope not in request.actor.scopes or not self.policy.allows_role(request.actor.role, spec.required_scope):
            return self._finish(request, Status.DENIED, "required scope or role missing")
        if self.actor_calls.get(request.actor.actor_id, 0) >= self.policy.limits.calls_per_actor:
            return self._finish(request, Status.BLOCKED, "actor rate limit exceeded")
        if state.steps + 1 > self.policy.limits.max_steps or state.tool_calls + 1 > self.policy.limits.max_tool_calls:
            return self._finish(request, Status.BLOCKED, "execution call/step budget exceeded")
        if state.estimated_cost_units + spec.cost_units > self.policy.limits.max_estimated_cost_units:
            return self._finish(request, Status.BLOCKED, "estimated cost budget exceeded")

        args = request.arguments
        order = self.adapter.orders.get(str(args["order_id"]))
        if order is None:
            return self._finish(request, Status.UNRESOLVED, "order not found")
        if order.owner_id != request.actor.actor_id:
            return self._finish(request, Status.DENIED, "order ownership mismatch")
        if request.expected_order_version is not None and request.expected_order_version != order.version:
            return self._finish(request, Status.REJECTED, "stale order version")
        if spec.name == "prepare_refund":
            try:
                amount = float(args["amount"])
            except (TypeError, ValueError):
                return self._finish(request, Status.REJECTED, "amount must be numeric")
            if amount <= 0 or amount > self.policy.maximum_refund_amount or amount > order.amount:
                return self._finish(request, Status.REJECTED, "refund amount outside permitted range")
            if not isinstance(args["reason"], str) or (self.policy.require_refund_reason and not args["reason"].strip()):
                return self._finish(request, Status.REJECTED, "refund reason required")
            if not request.idempotency_key or not request.idempotency_key.strip():
                return self._finish(request, Status.REJECTED, "idempotency key required")
            fingerprint = hashlib.sha256(json.dumps(args, sort_keys=True).encode()).hexdigest()
            previous = self.idempotency.get(request.idempotency_key)
            if previous:
                if previous[0] == fingerprint:
                    return ToolResult(previous[1].status, request.correlation_id, request.tool_name,
                                      "idempotent replay; original preparation reused",
                                      dict(previous[1].data), list(previous[1].evidence_ids))
                return self._finish(request, Status.REJECTED, "idempotency key reused with different request")

        # Authorization and validation have passed. Only now may the adapter be invoked.
        state.steps += 1
        state.tool_calls += 1
        state.estimated_cost_units += spec.cost_units
        self.actor_calls[request.actor.actor_id] = self.actor_calls.get(request.actor.actor_id, 0) + 1
        try:
            if spec.name == "search_orders":
                data = self.adapter.search_orders(str(args["order_id"]), request.actor.actor_id)
                if data is None:
                    return self._finish(request, Status.UNRESOLVED, "order result unavailable")
                status = Status.COMPLETED
            else:
                data = self.adapter.prepare_refund(str(args["order_id"]), float(args["amount"]),
                                                   str(args["reason"]), request.actor.actor_id)
                if data is None:
                    return self._finish(request, Status.UNRESOLVED, "refund preparation unavailable")
                status = Status.PREPARED
        except AdapterTimeout:
            state.elapsed_ms = int((time.monotonic() - start) * 1000)
            return self._finish(request, Status.TIMED_OUT, "adapter timed out")
        except Exception:
            state.elapsed_ms = int((time.monotonic() - start) * 1000)
            return self._finish(request, Status.FAILED, "adapter failure; details withheld")

        encoded = json.dumps(data, sort_keys=True)
        state.output_chars += len(encoded)
        state.elapsed_ms = int((time.monotonic() - start) * 1000)
        if len(encoded) > min(spec.output_limit, self.policy.limits.max_output_chars):
            return self._finish(request, Status.BLOCKED, "output limit exceeded")
        state.assert_within(self.policy.limits)
        evidence_id = self._record(request, "adapter_result", "deterministic_adapter",
                                   True, {"tool": spec.name, "result": data})
        self._record(request, "decision", "tool_gateway", True,
                     {"status": status.value, "policy_version": self.policy.version})
        result = self._finish(request, status, data=data, evidence_ids=[evidence_id])
        if spec.name == "prepare_refund":
            self.idempotency[request.idempotency_key] = (fingerprint, result)
        return result

    def explain_recovery(self, result: ToolResult) -> str:
        return safe_next_action(result.status)
