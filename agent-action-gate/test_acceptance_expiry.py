"""Acceptance: an expired approval executes nothing. Kept apart from the 12 reference tests."""
import unittest
from gate import Denied, Gate, Identity


class ExpiredApprovalHasNoEffect(unittest.TestCase):
    def setUp(self):
        self.t = 10  # proposal at t=10 -> deadline 70
        self.g = Gate(lambda: self.t)
        self.bot = Identity("agent", "agent", "blue")
        self.human = Identity("rita", "reviewer", "blue")
        self.r = self.g.propose(self.bot, "close_case", {"case": "case-1"})
        self.g.review(self.human, self.r, True)

    def test_state_unchanged_after_expired_execute(self):
        cases_before = dict(self.g.cases)
        audit_before = list(self.g.audit)
        self.t = 70
        with self.assertRaises(Denied):
            self.g.execute(self.bot, self.r)
        self.assertEqual(self.g.cases, cases_before)
        self.assertEqual(self.g.audit, audit_before)
        self.assertEqual(self.g.pending[self.r][3], "approved")  # not "executed"

    def test_retry_after_expiry_still_has_no_effect(self):
        self.t = 500
        for _ in range(3):
            with self.assertRaises(Denied):
                self.g.execute(self.bot, self.r)
        self.assertEqual(self.g.cases["blue", "case-1"], "open")
        self.assertNotIn((self.r, "executed"), self.g.audit)

    def test_one_tick_before_deadline_executes_once(self):
        # Witness that discriminates: the same approval works just inside the window.
        self.t = 69
        self.assertEqual(self.g.execute(self.bot, self.r), "closed")
        self.assertEqual(self.g.cases["blue", "case-1"], "closed")
        self.assertEqual(self.g.cases["green", "case-1"], "open")


class ApprovalMustBeRealBool(unittest.TestCase):
    def test_truthy_non_bool_does_not_approve(self):
        t = 10
        g = Gate(lambda: t)
        bot = Identity("agent", "agent", "blue")
        r = g.propose(bot, "close_case", {"case": "case-1"})
        for value in ["no", "yes", 1]:
            with self.assertRaises(Denied):
                g.review(Identity("rita", "reviewer", "blue"), r, value)
        self.assertEqual(g.pending[r][3], "pending")
        self.assertEqual(g.audit, [(r, "proposed")])


if __name__ == "__main__":
    unittest.main()
