# Architecture review and walkthrough

## Architecture
The model-facing surface is a typed `ToolRequest`; it does not receive adapter handles. `ToolGateway.invoke()` is the single trusted boundary. The registry defines the two allowed tools, each with a scope, argument contract, side-effect class, cost, and output bound. The gateway checks tool allowlisting, exact argument keys, role/scope, ownership, stale version, rate limit, execution budget, refund amount/reason, and idempotency before dispatch. The adapter is deterministic and synthetic.

## Assumptions
- The caller supplies an authenticated `Actor`; a real deployment must derive it from verified authentication, never model text.
- The in-memory adapter and policy are deterministic test doubles.
- Refund preparation is the highest permitted side effect. No actual refund is sent.
- Estimated cost units are budget accounting, not money.

## Tempting but unsafe design
A tempting shortcut is to let the model choose a tool and call the provider directly, or to trust a prompt saying “only refund authorized orders.” This conflates selection with authorization. The model can be mistaken, manipulated, or replay a request. The gateway instead independently checks tool, actor, scope, ownership, schema, limits, freshness, and idempotency. Tests assert that protected adapter methods were not called after denial/rejection.

## Trade-offs
Exact argument-key validation is intentionally strict and may require a versioned contract for future optional fields. Process-local rate limiting and idempotency are simple and reproducible but are not safe across multiple workers. The adapter timeout is deterministic rather than a real network timeout. The output/time/cost controls are bounded demonstration controls, not production-grade distributed enforcement.

## Implemented improvement
Idempotency binds a key to a canonical request fingerprint. An exact replay returns the original prepared result without a second adapter invocation; a conflicting replay is rejected. The regression tests cover both exact replay and changed-payload replay.

## Failure, privacy, and recovery
Statuses distinguish completed, prepared, denied, rejected, blocked, unresolved, timed_out, and failed. Recovery is explicit. Timed-out writes are not automatically retried because the provider may have completed an operation despite a lost response. Logs/evidence are redacted and use synthetic fixtures only. Exceptions return a generic failure reason rather than internal exception content.

## Evidence sufficiency and limitations
A gateway decision record plus deterministic adapter result and passing independent tests are sufficient for this local exercise. A model response, generated plan, or self-authored explanation is not independent proof. The evidence is not proof of production authorization, payment settlement, or distributed idempotency.

## Walkthrough (about 2 minutes)
1. Start with `contract.py` and `TOOL_REGISTRY`: the tool name is only a proposal and each capability has a separate scope and side-effect class.
2. Open `core.py` at `ToolGateway.invoke()`: this is the trust boundary. Validation, role/scope, ownership, stale state, rate limits, budgets, and idempotency all happen before the adapter.
3. Run the CLI. Searching returns `completed`; refund preparation returns `prepared`, not `completed`, and says `preparation_only`.
4. Run `pytest`. Boundary tests prove denied and rejected calls do not invoke the adapter. Recovery tests prove timeout and failure are explicit.
5. Inspect `traces/` and `reports/`: they link decisions and actions to correlation/evidence IDs, show bounded execution, and document the regression improvement.
6. The key operational consequence is that the model can request capabilities but cannot grant itself authority or cause a payment.
