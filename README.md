# AI Security Portfolio

Small, reproducible, defensive demos of trust boundaries around LLM agents. Synthetic data
only, Python standard library only, no network and no model calls.

| Module | Control it demonstrates | Status |
|---|---|---|
| [rag-access-boundary](rag-access-boundary/) | Only authorized documents can reach model context (tenant isolation + document ACL) | Working, tested |
| [agent-action-gate](agent-action-gate/) | An agent's proposal is not permission: a different, authorized human approves the exact stored action, once, before it expires | Working, tested |
| [trace-sanitizer](trace-sanitizer/) | Observability records keep allow/deny/review signal but never content, identities or error text | Working, tested |
| [identity-policy-lab](identity-policy-lab/) | Who can actually do what, and why: nested groups, directional trust, excess access found and fixed | Working, tested |
| [agent-security-gateway](agent-security-gateway/) | Chains modules 1–3: an injected instruction in a document becomes only a proposal that a human must approve | Working, tested |

## Run

    python run_tests.py

The same command runs in GitHub Actions on Python 3.11 and 3.13 for every push.

Current result: 22 + 16 + 8 + 9 + 15 tests, all passing (13 + 12 reference tests, plus new tests
that were each checked to fail when the control they protect is removed).

These are single-process reference implementations, not production controls. Each module
README states what it does not prove.
