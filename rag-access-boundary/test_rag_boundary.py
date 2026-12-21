import unittest
from rag_boundary import Principal, demo_boundary

class BoundaryTests(unittest.TestCase):
    def setUp(self):
        self.api = demo_boundary()
        self.alice = Principal("lab", "alice")

    def request(self, doc, principal=None):
        if principal is None:
            principal = self.alice
        return self.api.dispatch(principal, "get_document", {"document_id": doc})

    def test_owner_can_read(self):
        self.assertEqual(self.request("alice-notes")["context"][0]["source"], "alice-notes")

    def test_other_user_cannot_read_private_doc(self):
        self.assertEqual(self.request("bob-notes"), {"context": []})

    def test_owner_bob_can_read(self):
        self.assertTrue(self.request("bob-notes", Principal("lab", "bob"))["context"])

    def test_shared_doc_available_within_tenant(self):
        self.assertEqual(self.request("handbook")["context"][0]["text"], "Lab's shared synthetic handbook.")

    def test_no_cross_tenant_reads(self):
        self.assertEqual(self.request("other-only"), {"context": []})

    def test_colliding_ids_are_scoped(self):
        self.assertEqual(self.request("handbook", Principal("other","carol"))["context"][0]["text"],
                         "Other team's synthetic handbook.")

    def test_missing_and_forbidden_have_same_output(self):
        self.assertEqual(self.request("never-created"), self.request("bob-notes"))

    def test_unknown_tool_denied(self):
        self.assertEqual(self.api.dispatch(self.alice, "write_document", {}), {"context": []})

    def test_model_cannot_supply_identity(self):
        r = self.api.dispatch(self.alice, "get_document",
                              {"document_id":"bob-notes","user":"bob","tenant":"lab"})
        self.assertEqual(r, {"context": []})
        self.assertEqual(self.api.audit[-1]["reason"], "invalid_arguments")

    def test_missing_identity_denied(self):
        self.assertEqual(self.api.dispatch(None, "get_document", {"document_id":"handbook"}), {"context":[]})

    def test_invalid_input_denied(self):
        for bad in [None, [], {"document_id": 1}, {"document_id": ""}, {"document_id":"a"*65}]:
            self.assertEqual(self.api.dispatch(self.alice, "get_document", bad), {"context":[]})

    def test_audit_does_not_include_doc_content_or_identifiers(self):
        self.request("alice-notes")
        self.assertEqual(self.api.audit[-1], {"decision":"allow","reason":"authorized","count":1})

    def test_backend_error_denies_without_document_context(self):
        self.api.db.close()
        self.assertEqual(self.request("handbook"), {"context":[]})
        self.assertEqual(self.api.audit[-1]["reason"], "backend_error")

if __name__ == "__main__":
    unittest.main()

