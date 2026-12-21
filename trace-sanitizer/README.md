# Trace Sanitizer

Adapter between the two controls (RAG Access Boundary, Agent Action Gate) and an
observability sink. It keeps enough signal to tell allow, deny and review apart, and
nothing else.

## Run
    python -m unittest discover -s trace-sanitizer -p "test_*.py" -v

## Design
- **Allowlisted fields only:** `event_type`, `correlation_id`, `stage`, `outcome`,
  `decision_code`. Unknown fields are dropped, whatever their name.
- **Allowlisted values only:** a value outside its set becomes `unknown` (or
  `unlisted_code`). Nothing from the input is copied unless it is a known constant.
- **Opaque correlation:** the raw key (a request number, a user) is hashed with a
  per-process random salt. Ids are stable within one run and unlinkable across runs.
- **Fail safe:** non-dict input or an exception while reading it yields a fixed
  `sanitizer_error / invalid_event` record. No payload or error message is emitted.
- Tests check the schema and the final JSON, with fictitious secret markers in nested
  values, unexpected field names, invalid inputs and raised errors.

## Tracework
Tracework is shown here only as an example of where these records could be sent: a sink
that receives `to_json()` lines. No Tracework integration exists or is deployed.

## What this does not prove
It does not detect secrets in free text; it avoids the problem by never emitting free
text. The salt lives in memory, so ids cannot be joined across restarts by design. No
log transport, retention or access control is implemented.
