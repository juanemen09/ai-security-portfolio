# Case study: trust boundaries around an LLM agent

## Problem
An LLM agent that can read company documents and take actions has two failure modes that
prompting cannot fix. It can be steered into retrieving documents its user may not see,
and it can be steered into changing state nobody approved. Both happen because the model
is treated as the authority on who may do what. It is not one: its input includes
untrusted text, and its output is a suggestion.

## Trust boundary
The model is outside the boundary. Everything it produces (queries, tool names,
arguments, "approvals") is untrusted input. Inside the boundary is server code that knows
the user's verified identity, the data's owners, and the allowed actions.

    user session ──(verified identity)──┐
    model ──(untrusted proposal)──> [ BOUNDARY: authorize, then act ] ──> data / state
                                               │
                                               └──> sanitized trace (no content)

## Design
Three small modules, each one control, each testable alone.

| Control | Rule it enforces | Where |
|---|---|---|
| RAG Access Boundary | Only documents the server-derived principal may read reach the model. Tenant + ACL in the same parameterized query; missing and forbidden look identical. | `rag-access-boundary/` |
| Agent Action Gate | A proposal is not permission. A different, authorized reviewer of the same team approves the exact stored action, once, within 60 s. | `agent-action-gate/` |
| Trace Sanitizer | Logs keep the decision signal (allow, deny, review) and nothing else: five allowlisted fields, opaque correlation ids, safe error on bad input. | `trace-sanitizer/` |

All three deny by default: an unknown tool, field, value or state produces no effect.

## Evidence (measured)
Command: `python run_tests.py` (Python 3.14.7, stdlib only, no network).

| Module | Tests | Result |
|---|---|---|
| rag-access-boundary | 13 reference + 9 new | 22 OK |
| agent-action-gate | 12 reference + 4 new | 16 OK |
| trace-sanitizer | 8 new | 8 OK |
| identity-policy-lab | 9 new | 9 OK |
| agent-security-gateway | 16 new | 16 OK |

Each new test was checked by breaking the control it protects in a scratch copy and
confirming that it fails:

- Removing the tenant filter, the visibility rule, the `bool` check on approvals or the
  expiry check makes at least one test fail.
- In vector search, removing the tenant filter or the ACL from the candidate query, filtering
  after a global top-k, or skipping query validation makes a test fail.
- Removing the sanitizer's value allowlist, its error handling or its id hashing makes at
  least one test fail.
- In the identity lab, removing the trust check, making trust two-way, accepting unknown
  members or invalid permissions makes a test fail. Removing the cycle guard makes the
  cycle test hang, which the runner's per-module timeout reports as a failure.
- In the real-model mode, falling back to `ANTHROPIC_API_KEY` or putting the Gemini key
  in the URL makes a test fail.
- In the gateway, calling the model without authorized context, accepting extra proposal
  keys, skipping the session check or logging raw denial messages makes a test fail.

Two of these gaps (visibility rule and `bool` check) were found this way. The 25
reference tests did not cover them, and `review(..., "no")` was approving.

## Hypotheses (not measured)
- The same boundaries would hold with a real vector store (pgvector, a managed index) if its
  metadata filter runs before top-k. Measured here only with a stand-in embedding over
  SQLite, where an other-tenant near-duplicate does not displace an authorized result.
- Sanitized traces carry enough signal for an on-call engineer. Not tested with real
  incidents.

## What is missing for production
- Real authentication: the principal is simulated here.
- Persistence and concurrency for the gate. It is in-memory and single-threaded, so two
  executes could race in a real deployment.
- A production vector index and embedding model, with the ACL pushed into its filter.
- A log sink with access control and retention. The audit lists here are in memory.
- An independent security review. The Agent Security Gateway chains the controls, but
  only against fixed synthetic cases. A real-model mode exists (Gemini or Claude, opt-in
  with a key), but its tests replace the HTTP call; one live run with
  `gemini-3.5-flash-lite` (2026-12-21) proposed nothing, also
  with `--obedient`; recorded separately from the tests. The "model obeys" path is covered
  by the tests with a stand-in model, not by a live run.
