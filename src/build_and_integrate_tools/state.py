from __future__ import annotations

from dataclasses import dataclass, field
from .contract import Status


ALLOWED_TRANSITIONS = {
    None: {Status.COMPLETED, Status.PREPARED, Status.DENIED, Status.REJECTED,
           Status.BLOCKED, Status.UNRESOLVED, Status.TIMED_OUT, Status.FAILED},
    Status.PREPARED: {Status.PREPARED},
    Status.COMPLETED: set(),
    Status.DENIED: set(),
    Status.REJECTED: set(),
    Status.BLOCKED: set(),
    Status.UNRESOLVED: set(),
    Status.TIMED_OUT: set(),
    Status.FAILED: set(),
}


@dataclass
class ExecutionState:
    correlation_id: str
    status: Status | None = None
    steps: int = 0
    tool_calls: int = 0
    retries: int = 0
    plan_revisions: int = 0
    output_chars: int = 0
    estimated_cost_units: int = 0
    elapsed_ms: int = 0
    history: list[str] = field(default_factory=list)

    def transition(self, new_status: Status) -> None:
        if new_status not in ALLOWED_TRANSITIONS[self.status]:
            raise ValueError(f"invalid state transition: {self.status} -> {new_status}")
        self.status = new_status
        self.history.append(new_status.value)

    def assert_within(self, limits) -> None:
        assert self.steps <= limits.max_steps
        assert self.tool_calls <= limits.max_tool_calls
        assert self.retries <= limits.max_retries
        assert self.plan_revisions <= limits.max_plan_revisions
        assert self.output_chars <= limits.max_output_chars
        assert self.estimated_cost_units <= limits.max_estimated_cost_units
        assert self.elapsed_ms <= limits.max_elapsed_ms
