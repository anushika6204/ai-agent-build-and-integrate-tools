from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Limits:
    max_tool_calls: int = 4
    max_steps: int = 6
    max_retries: int = 0
    max_plan_revisions: int = 1
    max_output_chars: int = 2000
    max_estimated_cost_units: int = 4
    max_elapsed_ms: int = 500
    calls_per_actor: int = 5


@dataclass(frozen=True)
class Policy:
    version: str = "1"
    limits: Limits = Limits()
    maximum_refund_amount: float = 500.0
    require_refund_reason: bool = True

    def allows_role(self, role: str, scope: str) -> bool:
        role_scopes = {
            "support_readonly": {"orders:read"},
            "support_refund_preparer": {"orders:read", "refunds:prepare"},
        }
        return scope in role_scopes.get(role, set())
