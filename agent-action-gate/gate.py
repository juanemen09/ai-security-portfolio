"""Local approval-state demo. All identities simulate trusted authentication."""
from dataclasses import dataclass
import re

class Denied(Exception):
    pass

@dataclass(frozen=True)
class Identity:
    name: str
    role: str
    team: str

class Gate:
    def __init__(self, clock):
        self.clock = clock
        self.pending = {}
        self.audit = []
        self.cases = {("blue", "case-1"): "open", ("green", "case-1"): "open"}

    def propose(self, actor, tool, args):
        if actor.role != "agent" or tool != "close_case":
            raise Denied("tool or role not allowed")
        if (not isinstance(args, dict) or set(args) != {"case"}
                or not isinstance(args["case"], str)
                or not re.fullmatch(r"case-[0-9]{1,8}", args["case"])):
            raise Denied("invalid arguments")
        case = args["case"]
        if (actor.team, case) not in self.cases:
            raise Denied("case unavailable")
        number = len(self.pending) + 1
        self.pending[number] = (actor, case, self.clock() + 60, "pending")
        self.audit.append((number, "proposed"))
        return number

    def review(self, human, number, approve):
        entry = self.pending.get(number)
        if entry is None:
            raise Denied("request unavailable")
        actor, case, deadline, status = entry
        if human.role != "reviewer" or human.name == actor.name or human.team != actor.team:
            raise Denied("review unauthorized")
        if type(approve) is not bool or status != "pending" or self.clock() >= deadline:
            raise Denied("invalid or expired review")
        status = "approved" if approve else "rejected"
        self.pending[number] = (actor, case, deadline, status)
        self.audit.append((number, status))

    def execute(self, actor, number):
        """Use the stored action only. No tool name or argument override."""
        entry = self.pending.get(number)
        if entry is None:
            raise Denied("request unavailable")
        owner, case, deadline, status = entry
        if actor != owner or status != "approved" or self.clock() >= deadline:
            raise Denied("execution unauthorized or expired")
        if self.cases.get((owner.team, case)) != "open":
            raise Denied("case no longer open")
        self.cases[(owner.team, case)] = "closed"
        self.pending[number] = (owner, case, deadline, "executed")
        self.audit.append((number, "executed"))
        return "closed"

if __name__ == "__main__":
    from time import monotonic
    gate = Gate(monotonic)
    bot = Identity("agent-1", "agent", "blue")
    human = Identity("person-1", "reviewer", "blue")
    rid = gate.propose(bot, "close_case", {"case":"case-1"})
    try:
        gate.execute(bot, rid)
    except Denied as e:
        print("Before review:", e)
    gate.review(human, rid, True)
    print("After review:", gate.execute(bot, rid))
    print("Audit:", gate.audit)
