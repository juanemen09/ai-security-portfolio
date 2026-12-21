"""A local, synthetic demo of document authorization before model context assembly."""
from dataclasses import dataclass
import sqlite3
import re

@dataclass(frozen=True)
class Principal:
    """Created by trusted auth middleware; never deserialize this from model output."""
    tenant: str
    user: str

class ContextBoundary:
    def __init__(self, db: sqlite3.Connection):
        self.db = db
        self.audit = []

    def dispatch(self, principal: Principal | None, tool: str, args: object):
        if (not isinstance(principal, Principal) or not principal.tenant
                or not principal.user):
            return self._record("deny", "missing_identity", [])
        if tool != "get_document":
            return self._record("deny", "tool_not_allowed", [])
        if not isinstance(args, dict) or set(args) != {"document_id"}:
            return self._record("deny", "invalid_arguments", [])
        doc_id = args["document_id"]
        if not isinstance(doc_id, str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", doc_id):
            return self._record("deny", "invalid_arguments", [])
        try:
            rows = self.db.execute(
                """SELECT document_id, body FROM documents
                   WHERE tenant = ? AND document_id = ?
                     AND (owner_id = ? OR visibility = 'tenant') LIMIT 1""",
                (principal.tenant, doc_id, principal.user),
            ).fetchall()
        except sqlite3.Error:
            return self._record("deny", "backend_error", [])
        # Missing and forbidden return the same public result.
        context = [{"source": k, "text": v} for k, v in rows]
        return self._record("allow" if context else "deny",
                            "authorized" if context else "unavailable", context)

    def _record(self, decision, reason, context):
        self.audit.append({"decision": decision, "reason": reason, "count": len(context)})
        return {"context": context}

def demo_boundary():
    db = sqlite3.connect(":memory:")
    db.execute("""CREATE TABLE documents (
        tenant TEXT NOT NULL, document_id TEXT NOT NULL, owner_id TEXT NOT NULL,
        visibility TEXT NOT NULL CHECK (visibility IN ('private', 'tenant')),
        body TEXT NOT NULL, PRIMARY KEY (tenant, document_id)
    )""")
    db.executemany("INSERT INTO documents VALUES (?,?,?,?,?)", [
        ("lab", "alice-notes", "alice", "private", "Alice's synthetic notes."),
        ("lab", "bob-notes", "bob", "private", "Bob's synthetic notes."),
        ("lab", "handbook", "alice", "tenant", "Lab's shared synthetic handbook."),
        ("other", "handbook", "carol", "tenant", "Other team's synthetic handbook."),
        ("other", "other-only", "carol", "tenant", "Other team's synthetic notes."),
    ])
    return ContextBoundary(db)

if __name__ == "__main__":
    import json
    api = demo_boundary()
    alice = Principal("lab", "alice")
    for document in ["alice-notes", "bob-notes", "handbook", "other-only"]:
        context = api.dispatch(alice, "get_document", {"document_id": document})
        print(json.dumps({"requested": document, **context, "audit": api.audit[-1]}))

