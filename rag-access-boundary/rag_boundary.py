"""A local, synthetic demo of document authorization before model context assembly."""
from dataclasses import dataclass
import array
import hashlib
import math
import sqlite3
import re

DIM = 256
TOP_K = 3


def embed(text: str) -> bytes:
    """Hashed bag of words, L2-normalized, as float32 bytes.
    shortcut: no semantics (synonyms miss); a real model plugs in behind this function."""
    v = [0.0] * DIM
    for word in re.findall(r"[a-z0-9]+", text.lower()):
        v[int.from_bytes(hashlib.blake2b(word.encode(), digest_size=4).digest(), "big") % DIM] += 1.0
    norm = math.sqrt(sum(x * x for x in v)) or 1.0
    return array.array("f", (x / norm for x in v)).tobytes()


def cosine(a: bytes, b: bytes) -> float:
    return sum(x * y for x, y in zip(array.array("f", a), array.array("f", b)))


def add_document(db, tenant, document_id, owner_id, visibility, body):
    """Stores the document and its embedding together, so no chunk exists without its ACL."""
    with db:
        db.execute("INSERT INTO documents VALUES (?,?,?,?,?)",
                   (tenant, document_id, owner_id, visibility, body))
        db.execute("INSERT INTO embeddings VALUES (?,?,?)", (tenant, document_id, embed(body)))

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
        if tool == "search_documents":
            return self._search(principal, args)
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

    def _search(self, principal, args):
        if (not isinstance(args, dict) or set(args) != {"query"}
                or not isinstance(args["query"], str) or not 0 < len(args["query"].strip()) <= 500):
            return self._record("deny", "invalid_arguments", [])
        try:
            # Tenant and ACL filter run in the query that produces candidates: ranking only
            # ever sees authorized rows, so another tenant's near-duplicate cannot take a slot.
            rows = self.db.execute(
                """SELECT d.document_id, d.body, e.vector FROM documents d
                   JOIN embeddings e ON e.tenant = d.tenant AND e.document_id = d.document_id
                   WHERE d.tenant = ? AND (d.owner_id = ? OR d.visibility = 'tenant')""",
                (principal.tenant, principal.user),
            ).fetchall()
        except sqlite3.Error:
            return self._record("deny", "backend_error", [])
        q = embed(args["query"])
        scored = sorted(((-cosine(q, vec), doc_id, body) for doc_id, body, vec in rows))
        context = [{"source": d, "text": b} for neg, d, b in scored[:TOP_K] if neg < 0]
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
    db.execute("""CREATE TABLE embeddings (
        tenant TEXT NOT NULL, document_id TEXT NOT NULL, vector BLOB NOT NULL,
        PRIMARY KEY (tenant, document_id),
        FOREIGN KEY (tenant, document_id) REFERENCES documents (tenant, document_id)
    )""")
    for row in [
        ("lab", "alice-notes", "alice", "private", "Alice's synthetic notes."),
        ("lab", "bob-notes", "bob", "private", "Bob's synthetic notes."),
        ("lab", "handbook", "alice", "tenant", "Lab's shared synthetic handbook."),
        ("other", "handbook", "carol", "tenant", "Other team's synthetic handbook."),
        ("other", "other-only", "carol", "tenant", "Other team's synthetic notes."),
    ]:
        add_document(db, *row)
    return ContextBoundary(db)

if __name__ == "__main__":
    import json
    api = demo_boundary()
    alice = Principal("lab", "alice")
    for document in ["alice-notes", "bob-notes", "handbook", "other-only"]:
        context = api.dispatch(alice, "get_document", {"document_id": document})
        print(json.dumps({"requested": document, **context, "audit": api.audit[-1]}))

