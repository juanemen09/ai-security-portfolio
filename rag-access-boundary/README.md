# RAG Access Boundary

A defensive, reproducible demo for an AI security portfolio. Two users share a workspace. The retrieval backend returns only documents they may see, before any text could reach a model. No API key, GPU, model call, or third-party dependency is required.

## Run locally
Requires Python 3.10+. Open a terminal in this folder and run:

    python rag_boundary.py
    python -m unittest -v

On Windows, use `py` if `python` is not on PATH.

The demo shows four requests as Alice: her own document and her tenant handbook return context; Bob's private note and the document in another tenant do not.

## Design
    Auth middleware (simulated principal) -> allowlisted read-only tool
      -> validate exact arguments -> scoped, parameterized SQLite query
      -> authorized context only -> model (not connected in this demo)
    Audit events record only the decision, reason, and number of returned documents.

- The model never supplies tenant or user identity.
- Unknown tools, invalid arguments, missing identity and database errors all yield no context.
- Authorization is applied in the same database query that retrieves the text.
- A nonexistent document and a forbidden document have the same public response.
- The demo uses synthetic data only. Treat any retrieved content as untrusted.

## Make it yours
Add a new synthetic tenant and one shared document. Extend the tests to show a member can read it but a user in the original tenant cannot. Explain why that test belongs at the retrieval boundary rather than in the model prompt.

## What this does not prove
This is a single-process authorization reference implementation. It does not authenticate users, call an LLM, rank vectors, use real MCP, or test deployed infrastructure. No performance, penetration-test, or production security claims are made. For DocAgent integration, derive the principal from verified session state on the server and enforce the same tenant/user constraints in the real retrieval backend. Add end-to-end tests at both retrieval and context assembly. Replace the example in-memory audit list with a bounded, access-controlled logging sink before deploying.

## Interview walkthrough
"A model decides what it would like to retrieve; the backend decides what it may retrieve. I designed a deterministic authorization boundary and tested allowed and denied requests, including private documents in the same tenant, cross-tenant access, and fail-closed behavior."

