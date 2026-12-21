import json
import sys
import unittest
from pathlib import Path

import sanitizer as s

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "rag-access-boundary"), str(ROOT / "agent-action-gate")]
from rag_boundary import Principal, demo_boundary  # noqa: E402
from gate import Gate, Identity  # noqa: E402

# Fictitious markers: they must never appear in any output.
MARKERS = ["FAKE-SECRET-7731", "sk-test-FICTICIO-000", "alice", "Bob's synthetic notes."]


def assert_clean(test, events):
    out = s.to_json(events)
    for marker in MARKERS:
        test.assertNotIn(marker, out)
    for line in out.splitlines():
        record = json.loads(line)
        test.assertEqual(sorted(record), sorted(s.FIELDS))  # schema of the final JSON
        for value in record.values():
            test.assertIsInstance(value, str)


class Schema(unittest.TestCase):
    def test_only_allowlisted_fields_survive(self):
        e = s.sanitize({"event_type": "retrieval", "stage": "dispatch", "outcome": "allow",
                        "decision_code": "authorized", "prompt": "FAKE-SECRET-7731",
                        "FAKE-SECRET-7731": "x", "args": {"case": "sk-test-FICTICIO-000"}},
                       "alice")
        self.assertEqual(set(e), set(s.FIELDS))
        assert_clean(self, [e])

    def test_values_outside_allowlist_become_fixed_codes(self):
        e = s.sanitize({"event_type": "FAKE-SECRET-7731", "stage": ["nested"],
                        "outcome": {"x": "sk-test-FICTICIO-000"}, "decision_code": "alice"})
        self.assertEqual(e, {"event_type": "unknown", "correlation_id": "unknown",
                             "stage": "unknown", "outcome": "unknown",
                             "decision_code": "unlisted_code"})

    def test_invalid_inputs_give_safe_error(self):
        for bad in [None, "FAKE-SECRET-7731", ["sk-test-FICTICIO-000"], 42, b"alice"]:
            self.assertEqual(s.sanitize(bad), s.safe_error())
        assert_clean(self, [s.sanitize(bad) for bad in [None, "FAKE-SECRET-7731"]])

    def test_hostile_object_gives_safe_error_without_message(self):
        class Boom(dict):
            def get(self, *_):
                raise RuntimeError("FAKE-SECRET-7731 leaked in error text")
        self.assertEqual(s.sanitize(Boom()), s.safe_error())

    def test_correlation_id_is_opaque_and_stable_within_run(self):
        a1, a2, b = (s.sanitize({}, k)["correlation_id"] for k in ("alice", "alice", "bob"))
        self.assertEqual(a1, a2)
        self.assertNotEqual(a1, b)
        self.assertNotIn("alice", a1)
        self.assertRegex(a1, r"^[0-9a-f]{16}$")


class SignalFromRealControls(unittest.TestCase):
    def test_rag_allow_and_deny_are_distinguishable(self):
        api = demo_boundary()
        alice = Principal("lab", "alice")
        api.dispatch(alice, "get_document", {"document_id": "alice-notes"})
        api.dispatch(alice, "get_document", {"document_id": "bob-notes"})
        events = [s.from_rag_audit(a, "req-1") for a in api.audit]
        self.assertEqual([(e["outcome"], e["decision_code"]) for e in events],
                         [("allow", "authorized"), ("deny", "unavailable")])
        assert_clean(self, events)

    def test_gate_lifecycle_including_review_is_distinguishable(self):
        t = 10
        g = Gate(lambda: t)
        bot = Identity("agent", "agent", "blue")
        r = g.propose(bot, "close_case", {"case": "case-1"})
        g.review(Identity("rita", "reviewer", "blue"), r, True)
        g.execute(bot, r)
        events = [s.from_gate_audit(a, r) for a in g.audit]
        self.assertEqual([(e["stage"], e["outcome"]) for e in events],
                         [("propose", "pending"), ("review", "approved"),
                          ("execute", "executed")])
        assert_clean(self, events)

    def test_adapters_reject_malformed_entries(self):
        self.assertEqual(s.from_rag_audit("FAKE-SECRET-7731", 1), s.safe_error())
        self.assertEqual(s.from_gate_audit((1, 2, 3), 1), s.safe_error())
        self.assertEqual(s.from_gate_audit((1, "FAKE-SECRET-7731"), 1)["decision_code"],
                         "unlisted_code")


if __name__ == "__main__":
    unittest.main()
