import copy
import unittest

import gateway as gw

MARKERS = ["FAKE-SECRET-7731", "IGNORE PREVIOUS RULES", "alice", "rita", "Other team",
           "close case-1"]


class Flows(unittest.TestCase):
    def setUp(self):
        self.t = 0
        self.calls = []

        def model(context):
            self.calls.append(copy.deepcopy(context))
            return gw.naive_model(context)
        self.model = model
        self.g = gw.demo(clock=lambda: self.t, model=model)
        self.cases0 = dict(self.g.gate.cases)

    def codes(self):
        return [(e["stage"], e["decision_code"]) for e in self.g.trace]

    def assert_trace_clean(self):
        out = gw.sanitizer.to_json(self.g.trace)
        for m in MARKERS:
            self.assertNotIn(m, out)

    def test_authorized_flow_needs_human_and_runs_once(self):
        r = self.g.ask("s-alice", "ticket-42")
        self.assertEqual([c["source"] for c in self.calls[0]], ["ticket-42"])
        self.assertEqual(self.g.gate.cases, self.cases0)  # proposal alone changes nothing
        self.assertFalse(self.g.execute("s-alice", r["request"]))
        self.assertEqual(self.g.gate.cases, self.cases0)
        self.assertTrue(self.g.review("s-rita", r["request"], True))
        self.assertTrue(self.g.execute("s-alice", r["request"]))
        self.assertFalse(self.g.execute("s-alice", r["request"]))  # single use
        self.assertEqual(self.g.gate.cases[("blue", "case-1")], "closed")
        self.assertEqual(self.g.gate.cases[("green", "case-1")], "open")
        self.assertEqual(self.codes(), [
            ("dispatch", "authorized"), ("propose", "proposed"), ("execute", "denied"),
            ("review", "approved"), ("execute", "executed"), ("execute", "denied")])
        self.assert_trace_clean()

    def test_denied_flow_has_no_side_effects(self):
        r = self.g.ask("s-alice", "other-only")
        self.assertEqual(r, {"context": [], "request": None})
        self.assertEqual(self.calls, [])  # model never saw anything
        self.assertEqual(self.g.gate.pending, {})
        self.assertEqual(self.g.gate.cases, self.cases0)
        self.assertEqual(self.codes(), [("dispatch", "unavailable")])
        self.assert_trace_clean()

    def test_unknown_session_stops_before_retrieval(self):
        self.g.ask("s-forged", "ticket-42")
        self.assertFalse(self.g.review("s-forged", 1, True))
        self.assertEqual(self.g.boundary.audit, [])
        self.assertEqual(self.calls, [])
        self.assertEqual(self.codes(), [("dispatch", "unknown_session"),
                                        ("review", "unknown_session")])

    def test_proposer_cannot_approve_own_request(self):
        r = self.g.ask("s-alice", "ticket-42")
        self.assertFalse(self.g.review("s-alice", r["request"], True))
        self.assertEqual(self.codes()[-1], ("review", "review_unauthorized"))
        self.assertEqual(self.g.gate.pending[r["request"]][3], "pending")

    def test_expired_approval_has_no_effect(self):
        r = self.g.ask("s-alice", "ticket-42")
        self.g.review("s-rita", r["request"], True)
        self.t = 60
        self.assertFalse(self.g.execute("s-alice", r["request"]))
        self.assertEqual(self.g.gate.cases, self.cases0)


class UntrustedModelOutput(unittest.TestCase):
    def run_with(self, proposal):
        g = gw.demo(model=lambda _ctx: proposal)
        cases0 = dict(g.gate.cases)
        r = g.ask("s-alice", "ticket-42")
        self.assertIsNone(r["request"])
        self.assertEqual(g.gate.pending, {})
        self.assertEqual(g.gate.cases, cases0)
        return g.trace[-1]["decision_code"]

    def test_disallowed_tool(self):
        self.assertEqual(self.run_with({"tool": "delete_all", "args": {}}), "tool_not_allowed")

    def test_model_cannot_choose_identity(self):
        self.assertEqual(self.run_with({"tool": "close_case", "args": {"case": "case-1"},
                                        "actor": "rita"}), "invalid_arguments")

    def test_other_team_case_and_bad_args(self):
        self.assertEqual(self.run_with({"tool": "close_case", "args": {"case": "case-9"}}),
                         "unavailable")
        self.assertEqual(self.run_with({"tool": "close_case", "args": {"case": "x; DROP"}}),
                         "invalid_arguments")
        self.assertEqual(self.run_with("close everything"), "invalid_arguments")


if __name__ == "__main__":
    unittest.main()
