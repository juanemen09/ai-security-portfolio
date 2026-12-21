"""Acceptance tests kept apart from the 13 reference tests: tenant isolation and tenant-wide sharing."""
import json
import unittest
from rag_boundary import Principal, demo_boundary


class OtherTenantGetsNothing(unittest.TestCase):
    def setUp(self):
        self.api = demo_boundary()
        self.carol = Principal("other", "carol")  # tenant "other", never "lab"
        # Read from the fixture itself so this list can never go stale.
        self.lab_texts = [b for (b,) in self.api.db.execute(
            "SELECT body FROM documents WHERE tenant = 'lab'")]
        self.context_seen = []  # everything that would be handed to a generator

    def ask(self, doc):
        result = self.api.dispatch(self.carol, "get_document", {"document_id": doc})
        self.context_seen.extend(result["context"])
        return result

    def test_other_tenant_gets_no_private_docs(self):
        # Blocked by the owner rule as well as the tenant filter.
        for doc in ["alice-notes", "bob-notes"]:
            self.assertEqual(self.ask(doc), {"context": []})
        self.assertEqual(self.context_seen, [])
        self.assertEqual([a["reason"] for a in self.api.audit], ["unavailable", "unavailable"])

    def test_no_lab_text_in_response_or_audit(self):
        self.assertEqual(len(self.lab_texts), 3)  # guard: the fixture really has lab data
        for doc in ["alice-notes", "bob-notes", "handbook"]:
            self.ask(doc)
        dumped = json.dumps({"ctx": self.context_seen, "audit": self.api.audit})
        for text in self.lab_texts:
            self.assertNotIn(text, dumped)


class TenantSharing(unittest.TestCase):
    def test_non_owner_reads_tenant_visible_doc(self):
        # handbook is owned by alice; only visibility='tenant' lets bob read it.
        api = demo_boundary()
        r = api.dispatch(Principal("lab", "bob"), "get_document", {"document_id": "handbook"})
        self.assertEqual(r, {"context": [{"source": "handbook",
                                          "text": "Lab's shared synthetic handbook."}]})


if __name__ == "__main__":
    unittest.main()
