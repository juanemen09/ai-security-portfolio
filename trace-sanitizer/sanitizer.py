"""Turn control events into observability records that carry signal but no content.

Only five fields ever leave: event_type, correlation_id, stage, outcome, decision_code.
Every value is checked against an allowlist; anything else becomes a fixed safe code.
Raw text, document content, prompts, arguments, identities and error messages never
reach the output, because nothing from the input is copied except allowlisted values.
"""
import hashlib
import json
import secrets

FIELDS = ("event_type", "correlation_id", "stage", "outcome", "decision_code")
EVENT_TYPES = {"retrieval", "action", "audit", "sanitizer_error"}
STAGES = {"dispatch", "propose", "review", "execute", "audit", "sanitize"}
OUTCOMES = {"allow", "deny", "pending", "approved", "rejected", "executed",
            "deviation", "ok", "error"}
DECISION_CODES = {
    # RAG boundary reasons
    "authorized", "unavailable", "missing_identity", "tool_not_allowed",
    "invalid_arguments", "backend_error",
    # action gate lifecycle and denials
    "proposed", "approved", "rejected", "executed", "denied",
    # gateway and identity lab
    "unknown_session", "review_unauthorized", "excess_permission", "missing_permission",
    "no_deviation",
    # sanitizer itself
    "unlisted_code", "invalid_event",
}
UNKNOWN = "unknown"
GATE_STAGE = {"proposed": "propose", "approved": "review", "rejected": "review",
              "executed": "execute", "denied": "execute"}

# Fresh per process: the same raw key maps to the same opaque id within one run only.
_SALT = secrets.token_bytes(16)


def opaque_id(raw):
    """Stable-within-run, irreversible id; the raw key (often an identity) never leaves."""
    return hashlib.sha256(_SALT + repr(raw).encode("utf-8", "replace")).hexdigest()[:16]


def _pick(value, allowed):
    return value if isinstance(value, str) and value in allowed else UNKNOWN


def safe_error():
    return {"event_type": "sanitizer_error", "correlation_id": UNKNOWN,
            "stage": "sanitize", "outcome": "error", "decision_code": "invalid_event"}


def sanitize(event, correlation_key=None):
    """Never raises. Unknown fields are dropped, unknown values become fixed codes."""
    try:
        if not isinstance(event, dict):
            return safe_error()
        code = event.get("decision_code")
        return {
            "event_type": _pick(event.get("event_type"), EVENT_TYPES),
            "correlation_id": opaque_id(correlation_key) if correlation_key is not None else UNKNOWN,
            "stage": _pick(event.get("stage"), STAGES),
            "outcome": _pick(event.get("outcome"), OUTCOMES),
            "decision_code": code if isinstance(code, str) and code in DECISION_CODES
            else "unlisted_code",
        }
    except Exception:  # hostile objects (e.g. __eq__ that raises) end here, payload unseen
        return safe_error()


def from_rag_audit(entry, correlation_key):
    """Adapter for ContextBoundary.audit entries: {decision, reason, count}."""
    if not isinstance(entry, dict):
        return safe_error()
    return sanitize({"event_type": "retrieval", "stage": "dispatch",
                     "outcome": entry.get("decision"), "decision_code": entry.get("reason")},
                    correlation_key)


def from_gate_audit(entry, correlation_key):
    """Adapter for Gate.audit entries: (request_number, status)."""
    if not (isinstance(entry, tuple) and len(entry) == 2):
        return safe_error()
    status = entry[1]
    stage = GATE_STAGE.get(status) if isinstance(status, str) else None
    return sanitize({"event_type": "action", "stage": stage,
                     "outcome": "pending" if status == "proposed" else status,
                     "decision_code": status}, correlation_key)


def to_json(events):
    """Final output: one JSON line per event, keys sorted, only the five fields."""
    return "\n".join(json.dumps({k: e[k] for k in FIELDS}, sort_keys=True) for e in events)
