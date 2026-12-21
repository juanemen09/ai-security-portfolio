import copy
import json
import unittest
from pathlib import Path

import identity_lab as lab

FX = Path(__file__).resolve().parent / "fixtures"
BEFORE, AFTER = lab.load(FX / "before.json"), lab.load(FX / "after.json")
FIN = "north/share-finance"


def variant(**changes):
    fx = copy.deepcopy(BEFORE)
    fx.update(changes)
    return fx


class Acceptance(unittest.TestCase):
    def test_direct_access(self):
        r = lab.audit(BEFORE)
        self.assertEqual(lab.access(r, "north/dev-07", "north/share-public", "read"), "direct")

    def test_nested_group_inheritance_with_provenance(self):
        row = next(x for x in lab.audit(BEFORE)["effective"]
                   if (x["user"], x["permission"]) == ("north/carla", "read"))
        self.assertEqual(row["kind"], "inherited")
        self.assertEqual(row["path"], ["north/carla", "north/g-finance-admins",
                                       "north/g-finance-readers"])

    def test_unexpected_admin_is_flagged(self):
        excess = [(d["user"], d["resource"], d["permission"])
                  for d in lab.audit(BEFORE)["deviations"] if d["type"] == "excess"]
        self.assertIn(("north/dev-07", FIN, "admin"), excess)

    def test_no_access_without_trust(self):
        r = lab.audit(variant(trusts=[]))
        self.assertEqual(lab.access(r, "south/bob", FIN, "read"), "absent")
        self.assertEqual(lab.access(lab.audit(BEFORE), "south/bob", FIN, "read"), "inherited")

    def test_reverse_trust_direction_not_allowed(self):
        # north trusts south; south does not trust north, so carla's grant on south is inert
        self.assertEqual(lab.access(lab.audit(BEFORE), "north/carla", "south/share-audit",
                                    "read"), "absent")

    def test_group_cycle_terminates(self):
        groups = copy.deepcopy(BEFORE["groups"])
        groups["north/g-helpdesk"].append("north/g-finance-readers")  # readers ⊃ admins ⊃ helpdesk ⊃ readers
        r = lab.audit(variant(groups=groups))
        self.assertEqual(lab.access(r, "north/ana", FIN, "read"), "inherited")

    def test_unknown_references_rejected_without_access(self):
        groups = copy.deepcopy(BEFORE["groups"])
        groups["north/g-finance-admins"].append("north/ghost")
        grants = BEFORE["grants"] + [
            {"principal": "north/ghost", "resource": FIN, "permission": "admin"},
            {"principal": "north/ana", "resource": "north/share-missing", "permission": "read"},
            {"principal": "north/ana", "resource": FIN, "permission": "owner"}]
        r = lab.audit(variant(groups=groups, grants=grants))
        self.assertEqual(sorted(e["code"] for e in r["errors"]),
                         ["unknown_member", "unknown_reference", "unknown_reference",
                          "unknown_reference"])
        self.assertEqual(lab.access(r, "north/ana", FIN, "admin"), "absent")
        self.assertNotIn("north/ghost", json.dumps(r["effective"]))

    def test_fix_removes_excess_and_keeps_legitimate_access(self):
        before, after = lab.audit(BEFORE), lab.audit(AFTER)
        self.assertTrue(before["deviations"])
        self.assertEqual(after["deviations"], [])
        self.assertEqual(after["trace"], [{"stage": "audit", "outcome": "ok",
                                           "decision_code": "no_deviation"}])
        for e in AFTER["expected"]:
            self.assertNotEqual(lab.access(after, e["user"], e["resource"], e["permission"]),
                                "absent")
        self.assertEqual(lab.access(after, "north/dev-07", FIN, "admin"), "absent")

    def test_report_is_deterministic(self):
        self.assertEqual(json.dumps(lab.audit(BEFORE), sort_keys=True),
                         json.dumps(lab.audit(BEFORE), sort_keys=True))


if __name__ == "__main__":
    unittest.main()
