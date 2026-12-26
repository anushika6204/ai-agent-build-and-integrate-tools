# Build and Integrate Tools

A deterministic Python 3.11+ implementation of the **Build and Integrate Tools** assessment. It demonstrates typed tool contracts and a backend capability boundary for a service assistant that can search orders and prepare refund requests.

## Scope

Included only the assessment scenario and its required controls:
- `search_orders`: read-only, requires `orders:read`.
- `prepare_refund`: prepares a refund request (does not issue a refund), requires `refunds:prepare`, and requires an idempotency key.
- Backend authorization and validation before any adapter invocation.
- Actor ownership, policy checks, per-actor rate limits, bounded calls/steps/time/output/cost, provenance, redaction, state transitions, and explicit recovery outcomes.
- Deterministic in-memory adapter; no credentials, live providers, production data, or consequential actions.

## Requirements

- Python 3.11+
- Git (optional)
- pytest (installed by the setup commands below)

## Local setup

From this directory:

```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
source .venv/bin/activate

python -m pip install --upgrade pip
pip install -e ".[dev]"
```

If editable installation is not desired, install test dependencies with `pip install -r requirements.txt` and run commands with `PYTHONPATH=src`.

## Run the deterministic example

```bash
tool-agent
```

Or:

```bash
python -m build_and_integrate_tools.cli
```

Expected behavior: a successful order search followed by a prepared refund request. The refund remains a **proposal/preparation**, not a completed payment action. A second example demonstrates a denied request.

## Run tests

```bash
pytest
```

The checked-in `reports/test-results.txt` records the test run used to prepare this package. Re-run tests locally to reproduce it.

## Project structure

```text
ai_agent_build_and_integrate_tools/
├── README.md
├── pyproject.toml
├── requirements.txt
├── policies/
│   └── default_policy.json
├── examples/
│   └── build_and_integrate_tools.json
├── src/build_and_integrate_tools/
│   ├── __init__.py
│   ├── contract.py
│   ├── policy.py
│   ├── state.py
│   ├── evidence.py
│   ├── recovery.py
│   ├── adapters.py
│   ├── core.py
│   └── cli.py
├── tests/
│   ├── conftest.py
│   ├── test_contract.py
│   ├── test_primary.py
│   ├── test_boundary.py
│   └── test_recovery.py
├── traces/
│   ├── normal_path.json
│   ├── denied_path.json
│   └── bounded_execution.json
└── reports/
    ├── architecture_review.md
    ├── concept_map.md
    ├── test_matrix.md
    ├── measurements.json
    ├── defect_record.md
    └── test-results.txt
```

## Contract and trust boundary

The trust boundary is `ToolGateway.invoke()` in `core.py`. Model/tool selection is an untrusted request only. The gateway validates the registered tool, argument schema, actor identity, ownership, scope, policy, rate limit, execution budget, stale state, and idempotency before calling an adapter. The model cannot invoke adapters directly.

### Invariants

1. **Authorization-before-execution:** no adapter is invoked unless all backend checks pass.
2. **Ownership:** an actor can only read or prepare a request for an order owned by that actor.
3. **No duplicate write preparation:** an idempotency key is bound to one canonical request; exact replay returns the stored result and conflicting replay is rejected.
4. **Proposal is not proof:** generated/prepared content is not a verified refund or independent evidence.
5. **Bounded execution:** tool calls, steps, retries, output size, time, and estimated cost are capped.
6. **Evidence integrity:** every decision/action carries a correlation ID and evidence IDs; generated output cannot validate itself.

## States and outcomes

The gateway returns explicit statuses: `completed`, `prepared`, `denied`, `rejected`, `blocked`, `unresolved`, `timed_out`, and `failed`. State transitions are checked in `state.py`. A prepared refund is deliberately not represented as a completed refund.

## Failure handling and recovery

- Invalid/unknown tool, malformed arguments, missing scope, ownership mismatch, rate limit, stale version, duplicate/conflicting idempotency, and exhausted budget are rejected before execution.
- Adapter timeout becomes `timed_out`; adapter exceptions become `failed`.
- `recovery.py` maps outcomes to safe next actions. It never retries a protected write automatically.
- A denied or rejected operation must have zero adapter invocations.

## Evidence

- `traces/`: redacted structured traces with correlation IDs and evidence IDs.
- `reports/measurements.json`: deterministic run counters and bounded execution values (not production performance claims).
- `reports/test_matrix.md`: mapping from assessment requirements to tests.
- `reports/defect_record.md`: intentionally failing unsafe fixture, observed defect, fix, and regression proof.
- `reports/architecture_review.md`: assumptions, trade-offs, risks, and walkthrough.

## Privacy and secrets

All records are synthetic. Logs store actor IDs, tool names, statuses, correlation IDs, and evidence references; they do not store credentials or raw sensitive payloads. The adapter fixtures contain synthetic order identifiers only. No `.env`, API key, token, or production personal data is required.

## Limitations

This is a deterministic educational implementation, not a production payment system. The in-memory rate limiter and idempotency store are process-local and do not coordinate across multiple workers. The estimated cost is a deterministic budget unit, not a currency charge. A real integration would require durable atomic idempotency, authenticated identity, provider-side authorization, secret management, observability controls, and human/business approval before any actual refund execution. This project intentionally stops at preparing a refund request.

## Recovery commands

If installation fails, confirm Python 3.11+ and recreate the virtual environment. If tests fail, run `pytest -vv` and inspect the failing test plus its corresponding source module. No live service recovery or credentials are required.
