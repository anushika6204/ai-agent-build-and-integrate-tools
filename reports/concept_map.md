# Concept map: Build and Integrate Tools

## Core objects
- **Actor:** authenticated application identity, role, and granted scopes.
- **ToolSpec / registry:** allowlisted capability contract, required scope, side-effect class, argument shape, cost and output bounds.
- **ToolRequest:** untrusted tool proposal plus actor context and correlation/idempotency metadata.
- **ToolGateway:** trust boundary; validates and authorizes before adapter invocation.
- **Adapter:** deterministic provider/test double; it has no authority to broaden the request.
- **ExecutionState:** bounded counters and explicit terminal status.
- **EvidenceRecord:** provenance for decisions and adapter results, linked to correlation ID.

## Invariants
1. A tool proposal is never authorization.
2. No adapter invocation occurs after any rejection/denial/block.
3. Actor ownership and scope are enforced in application code.
4. A refund preparation is not a refund execution or proof of payment.
5. A write preparation needs idempotency; same-key replay cannot create another adapter call.
6. Generated content cannot act as independent evidence.

## Failure modes and owners
| Failure mode | Status | Owner | Safe recovery |
|---|---|---|---|
| Unknown tool / missing scope | denied | Gateway / access owner | Stop; request approved access |
| Malformed arguments / missing key | rejected | Caller | Correct request |
| Wrong order owner | denied | Gateway | Stop; verify identity/ownership |
| Stale order version | rejected | Caller / source owner | Fetch fresh source state |
| Rate or cost cap | blocked | Policy owner | Stop and review budget |
| Adapter timeout | timed_out | Adapter operator | Check provider state before retry |
| Missing order / no authoritative result | unresolved | Source owner | Obtain independent evidence |
| Unexpected adapter exception | failed | Operator | Investigate without exposing internals |

## Proposal vs verified result
A tool request is a proposal. `prepare_refund` returns `prepared`, with `side_effect=preparation_only`. It is not a completed refund. A read result is marked with provenance from the deterministic adapter. Evidence IDs are independent records; model-generated claims or summaries are not proof.
