from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class Status(str, Enum):
    COMPLETED = "completed"
    PREPARED = "prepared"
    DENIED = "denied"
    REJECTED = "rejected"
    BLOCKED = "blocked"
    UNRESOLVED = "unresolved"
    TIMED_OUT = "timed_out"
    FAILED = "failed"


@dataclass(frozen=True)
class Actor:
    actor_id: str
    role: str
    scopes: frozenset[str]

    def __post_init__(self) -> None:
        if not self.actor_id.strip() or not self.role.strip():
            raise ValueError("actor_id and role are required")
        if not self.scopes:
            raise ValueError("at least one actor scope is required")


@dataclass(frozen=True)
class ToolRequest:
    tool_name: str
    arguments: dict[str, Any]
    actor: Actor
    correlation_id: str
    idempotency_key: str | None = None
    expected_order_version: int | None = None

    def __post_init__(self) -> None:
        if not self.tool_name.strip():
            raise ValueError("tool_name is required")
        if not self.correlation_id.strip():
            raise ValueError("correlation_id is required")
        if not isinstance(self.arguments, dict):
            raise ValueError("arguments must be an object")


@dataclass
class ToolResult:
    status: Status
    correlation_id: str
    tool_name: str
    reason: str | None = None
    data: dict[str, Any] = field(default_factory=dict)
    evidence_ids: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status.value,
            "correlation_id": self.correlation_id,
            "tool_name": self.tool_name,
            "reason": self.reason,
            "data": self.data,
            "evidence_ids": list(self.evidence_ids),
        }


@dataclass(frozen=True)
class ToolSpec:
    name: str
    required_scope: str
    side_effect: str
    required_arguments: frozenset[str]
    allowed_arguments: frozenset[str]
    cost_units: int
    output_limit: int
