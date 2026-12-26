from .contract import Status


def safe_next_action(status: Status) -> str:
    actions = {
        Status.COMPLETED: "Return the verified read result; no further action is required.",
        Status.PREPARED: "Present the prepared refund request for authorized human review; do not execute payment.",
        Status.DENIED: "Stop. Request an authorized role or scope change through the approved access process.",
        Status.REJECTED: "Correct the request or obtain fresh state; do not bypass validation.",
        Status.BLOCKED: "Stop execution and ask an operator to review the policy or budget boundary.",
        Status.UNRESOLVED: "Gather independent source evidence before making a claim.",
        Status.TIMED_OUT: "Check adapter/provider state before any retry; never replay a write blindly.",
        Status.FAILED: "Record the failure and use the documented operator recovery path.",
    }
    return actions[status]
