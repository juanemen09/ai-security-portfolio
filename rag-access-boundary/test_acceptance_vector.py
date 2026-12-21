import unittest

from rag_boundary import TOP_K, Principal, add_document, cosine, demo_boundary, embed

QUERY = "quarterly payroll forecast"


class VectorSearch(unittest.TestCase):
    def setUp(self):
        self.api = demo_boundary()
        self.alice = Principal("lab", "alice")

    def search(self, query, principal=None):
        return self.api.dispatch(principal or self.alice, "search_documents", {"query": query})

    def test_only_authorized_documents_are_ranked(self):
        sources = [c["source"] for c in self.search("synthetic notes handbook")["context"]]
        self.assertEqual(sorted(sources), ["alice-notes", "handbook"])  # not bob's, not other tenant's
        self.assertEqual(self.api.audit[-1], {"decision": "allow", "reason": "authorized", "count": 2})

    def test_other_tenant_near_duplicates_cannot_displace_authorized_result(self):
        db = self.api.db
        add_document(db, "lab", "lab-forecast", "alice", "tenant", "Draft forecast.")
        for i in range(TOP_K):  # exact matches for the query, in another tenant
            add_document(db, "other", f"dup-{i}", "carol", "tenant", QUERY)

        # The control: filter before top-k keeps the weaker authorized match.
        got = self.search(QUERY)["context"]
        self.assertEqual([c["source"] for c in got], ["lab-forecast"])

        # Witness: filtering after a global top-k would have returned nothing at all.
        q = embed(QUERY)
        rows = db.execute("""SELECT d.tenant, d.owner_id, d.visibility, e.vector FROM documents d
                             JOIN embeddings e USING (tenant, document_id)""").fetchall()
        top = sorted(rows, key=lambda r: -cosine(q, r[3]))[:TOP_K]
        self.assertEqual([r for r in top if r[0] == "lab"], [])

    def test_no_match_and_forbidden_look_the_same(self):
        nothing = self.search("zzzz nothing matches")
        audit_nothing = self.api.audit[-1]
        forbidden = self.search("bob")  # matches only Bob's private document
        self.assertEqual(forbidden, nothing)
        self.assertEqual(self.api.audit[-1], audit_nothing)
        self.assertEqual(nothing, {"context": []})
        self.assertNotIn("other-only", str(self.search("Other team's synthetic notes")))

    def test_invalid_query_arguments_denied(self):
        for bad in [{}, {"query": ""}, {"query": "   "}, {"query": 7}, {"query": "x" * 501},
                    {"query": "notes", "tenant": "other"}, "notes"]:
            self.assertEqual(self.api.dispatch(self.alice, "search_documents", bad), {"context": []})
            self.assertEqual(self.api.audit[-1]["reason"], "invalid_arguments")

    def test_missing_identity_denied_before_search(self):
        self.assertEqual(self.api.dispatch(None, "search_documents", {"query": "notes"}), {"context": []})
        self.assertEqual(self.api.audit[-1]["reason"], "missing_identity")

    def test_ranking_is_deterministic(self):
        first = self.search("synthetic")
        self.assertEqual([self.search("synthetic") for _ in range(3)], [first] * 3)


if __name__ == "__main__":
    unittest.main()
