import unittest
from gate import Denied, Gate, Identity

class GateTests(unittest.TestCase):
    def setUp(self):
        self.t = 10
        self.g = Gate(lambda: self.t)
        self.bot = Identity("agent", "agent", "blue")
        self.human = Identity("rita", "reviewer", "blue")
        self.args = {"case": "case-1"}
        self.r = self.g.propose(self.bot, "close_case", self.args)

    def test_no_execution_before_review(self):
        with self.assertRaises(Denied): self.g.execute(self.bot, self.r)
        self.assertEqual(self.g.cases["blue", "case-1"], "open")

    def test_human_approval_executes_only_the_original_action(self):
        self.args["case"] = "changed"
        self.g.review(self.human, self.r, True)
        self.assertEqual(self.g.execute(self.bot, self.r), "closed")
        self.assertEqual(self.g.cases["green", "case-1"], "open")
        self.assertEqual(self.g.audit, [(self.r,"proposed"),(self.r,"approved"),(self.r,"executed")])

    def test_agent_cannot_review(self):
        with self.assertRaises(Denied): self.g.review(self.bot, self.r, True)

    def test_same_identity_cannot_review_even_with_reviewer_role(self):
        reviewer = Identity("agent", "reviewer", "blue")
        with self.assertRaises(Denied): self.g.review(reviewer, self.r, True)

    def test_wrong_team_cannot_review(self):
        reviewer = Identity("rita", "reviewer", "green")
        with self.assertRaises(Denied): self.g.review(reviewer, self.r, True)

    def test_rejection_prevents_execution(self):
        self.g.review(self.human, self.r, False)
        with self.assertRaises(Denied): self.g.execute(self.bot, self.r)

    def test_expired_approval_prevents_execution(self):
        self.g.review(self.human, self.r, True)
        self.t = 70
        with self.assertRaises(Denied): self.g.execute(self.bot, self.r)

    def test_expired_request_cannot_be_approved(self):
        self.t = 70
        with self.assertRaises(Denied): self.g.review(self.human, self.r, True)

    def test_approval_is_not_reusable(self):
        self.g.review(self.human, self.r, True)
        self.g.execute(self.bot, self.r)
        with self.assertRaises(Denied): self.g.execute(self.bot, self.r)

    def test_another_agent_cannot_execute(self):
        self.g.review(self.human, self.r, True)
        with self.assertRaises(Denied): self.g.execute(Identity("other", "agent", "blue"), self.r)

    def test_unlisted_tools_and_unknown_fields_are_denied(self):
        with self.assertRaises(Denied): self.g.propose(self.bot, "send_email", self.args)
        with self.assertRaises(Denied): self.g.propose(self.bot, "close_case", {"case":"case-1","approved":True})

    def test_separate_approved_requests_cannot_close_same_case_twice(self):
        second = self.g.propose(self.bot, "close_case", self.args)
        self.g.review(self.human, self.r, True)
        self.g.review(self.human, second, True)
        self.g.execute(self.bot, self.r)
        with self.assertRaises(Denied): self.g.execute(self.bot, second)
