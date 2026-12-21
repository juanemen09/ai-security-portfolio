# Agent Action Gate
A local AI security portfolio demo: a simulated agent proposes a state change; a different, authorized person in the same workspace approves it. A fixed executor applies the stored action once, within 60 seconds. No real tools, external systems, accounts, or model calls.

Run with Python 3.10+:
    python gate.py
    python -m unittest -v

Model output is not identity or approval. The gateway only accepts the allowlisted close_case action. The reviewer sees and approves a server-stored request; execution cannot substitute arguments. The case is scoped by team and must still be open. The demonstration logs lifecycle transitions, not identities, secrets, or payloads.

Practice: add a second allowed case with a separate request. Verify that an approval for the first case does not close the second. Then explain where real authentication and case ownership would be enforced.

Scope: intentionally single-threaded and in memory. The example does not implement authentication, reviewer UI, persistent audit, network transport, or transactional concurrency. Before production use, enforce a trusted identity adapter and atomic durable transitions for approval and side effects, including idempotency or a transactional outbox for external calls. No production security claim is made.
