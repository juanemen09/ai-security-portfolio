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
This is a single-process authorization reference implementation. It does not authenticate users, call an LLM, use a learned embedding model, use real MCP, or test deployed infrastructure. No performance, penetration-test, or production security claims are made. For DocAgent integration, derive the principal from verified session state on the server and enforce the same tenant/user constraints in the real retrieval backend. Add end-to-end tests at both retrieval and context assembly. Replace the example in-memory audit list with a bounded, access-controlled logging sink before deploying.

## Where this goes in a DocAgent-style RAG
This section describes a generic document-agent pipeline. It was written without access to
any DocAgent repository, so treat the stage names as an assumed shape, not a description of
existing code.

    1. Session          -> server resolves Principal(tenant, user) from verified session state
    2. Query rewrite    -> model may rephrase the question; it never sees or sets identity
    3. Retrieval        -> BOUNDARY: tenant + ACL filter inside the vector/keyword query itself
    4. Ranking / top-k  -> ranks only rows that already passed step 3
    5. Context assembly -> BOUNDARY (second check): drop any chunk whose document the
                           Principal cannot read, in case a cache or reranker reintroduced it
    6. Generation       -> model sees authorized chunks only; output is not trusted as a permission
    7. Audit            -> decision, reason, count (and Trace Sanitizer records), never text

- **Filter before top-k, not after.** If ranking runs over all tenants and filtering happens
  afterwards, another tenant's near-duplicate can push an authorized chunk out of the top-k.
  The user then gets a worse answer, and the result count leaks that hidden documents exist.
  This is implemented and measured: `search_documents` ranks by cosine similarity over
  embeddings stored in SQLite, and the tenant + ACL filter is in the query that produces the
  candidates. `test_acceptance_vector.py` adds three exact matches in another tenant. With
  the filter before top-k, the weaker authorized document is returned. Filtering a global
  top-k afterwards returns nothing (the test computes both). The embedding is a hashed bag of
  words (no synonyms): it stands in for a real model, and the boundary does not depend on it.
- **Chunks inherit the document ACL.** Store `tenant`, `owner_id` and `visibility` on each
  chunk, or join to the document row; a chunk without them is denied.
- **Same answer for missing and forbidden.** Step 3 must not say "exists but denied".
- **Tests to add in a real pipeline:** step 3 and step 5 each get the five acceptance cases
  in `CLAUDE.md`, and one test asserts the exact chunk list passed to the generator.

## Interview walkthrough
"A model decides what it would like to retrieve; the backend decides what it may retrieve. I designed a deterministic authorization boundary and tested allowed and denied requests, including private documents in the same tenant, cross-tenant access, and fail-closed behavior."

