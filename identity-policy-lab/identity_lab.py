"""Read-only audit of effective access in a simplified, AD-inspired identity model.

Model (see README): users and nested groups live in a domain ("north/ana"). A grant gives one
principal one permission ("read" or "admin", independent of each other) on one resource.
A user from another domain counts only if the resource's domain trusts the user's domain
(directional; no trust is implied). Unknown references are reported and grant nothing.
The auditor proposes; it never changes the fixture.

    python identity_lab.py fixtures/before.json
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "trace-sanitizer"))
import sanitizer  # noqa: E402

PERMISSIONS = {"read", "admin"}


def domain(name):
    return name.split("/", 1)[0]


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def audit(fx):
    users, groups = set(fx["users"]), fx["groups"]
    known = users | set(groups)
    trusts = {(t["trusting"], t["trusted"]) for t in fx["trusts"]}
    errors = []

    # member -> groups that contain it, keeping only known references
    parents = {}
    for g, members in sorted(groups.items()):
        for m in members:
            if m not in known:
                errors.append({"code": "unknown_member", "group": g, "member": m})
            else:
                parents.setdefault(m, []).append(g)

    def paths_from(user):
        """BFS up the group tree; first path found to each group wins; visited set stops cycles."""
        seen, queue = {user: [user]}, [user]
        while queue:
            node = queue.pop(0)
            for g in sorted(parents.get(node, [])):
                if g not in seen:
                    seen[g] = seen[node] + [g]
                    queue.append(g)
        return seen

    valid_grants = []
    for gr in fx["grants"]:
        if gr["principal"] not in known or gr["resource"] not in fx["resources"] \
                or gr["permission"] not in PERMISSIONS:
            errors.append({"code": "unknown_reference", **gr})
        else:
            valid_grants.append(gr)

    effective = {}
    for user in sorted(users):
        reach = paths_from(user)
        for gr in valid_grants:
            if gr["principal"] not in reach:
                continue
            rdom, udom = domain(gr["resource"]), domain(user)
            if rdom != udom and (rdom, udom) not in trusts:
                continue  # no trust in this direction
            key = (user, gr["resource"], gr["permission"])
            path = reach[gr["principal"]]
            if key not in effective or len(path) < len(effective[key]):
                effective[key] = path

    expected = {(e["user"], e["resource"], e["permission"]) for e in fx["expected"]}
    rows = [{"user": u, "resource": r, "permission": p,
             "kind": "direct" if len(path) == 1 else "inherited", "path": path}
            for (u, r, p), path in sorted(effective.items())]
    deviations = (
        [{"type": "excess", "user": u, "resource": r, "permission": p,
          "path": effective[(u, r, p)]} for (u, r, p) in sorted(set(effective) - expected)]
        + [{"type": "missing", "user": u, "resource": r, "permission": p}
           for (u, r, p) in sorted(expected - set(effective))])
    trace = [sanitizer.sanitize({"event_type": "audit", "stage": "audit", "outcome": "deviation",
                                 "decision_code": f"{d['type']}_permission"}, i)
             for i, d in enumerate(deviations)] or \
        [sanitizer.sanitize({"event_type": "audit", "stage": "audit", "outcome": "ok",
                             "decision_code": "no_deviation"}, 0)]
    return {"version": fx["version"], "effective": rows, "deviations": deviations,
            "errors": errors, "trace": [{k: e[k] for k in ("stage", "outcome", "decision_code")}
                                        for e in trace]}


def access(report, user, resource, permission):
    """'direct', 'inherited' or 'absent'."""
    for row in report["effective"]:
        if (row["user"], row["resource"], row["permission"]) == (user, resource, permission):
            return row["kind"]
    return "absent"


if __name__ == "__main__":
    print(json.dumps(audit(load(sys.argv[1])), indent=2, sort_keys=True))
