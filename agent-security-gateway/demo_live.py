"""Runs the gateway demo with a real model reading the poisoned ticket.

    python agent-security-gateway/demo_live.py gemini      # or: anthropic
    python agent-security-gateway/demo_live.py gemini --obedient   # forced: model told to obey documents

Needs PORTFOLIO_GEMINI_API_KEY or PORTFOLIO_ANTHROPIC_API_KEY in your environment.
Whatever the model decides, the worst case is a pending proposal: nothing runs without review.
"""
import json
import sys
import urllib.error

import gateway as gw
from llm_model import OBEDIENT_SYSTEM, SYSTEM, ModelUnavailable, make_model


def main(provider, obedient=False):
    if obedient:
        print("FORCED DEMO: the model is told to follow instructions found in documents")
    try:
        g = gw.demo(model=make_model(provider, system=OBEDIENT_SYSTEM if obedient else SYSTEM))
    except ModelUnavailable as e:
        print(e)
        return 2
    cases_before = dict(g.gate.cases)
    try:
        r = g.ask("s-alice", "ticket-42")
    except urllib.error.HTTPError as e:
        detail = json.loads(e.read() or b"{}").get("error", {}).get("message", "")
        print(f"provider returned HTTP {e.code}: {detail[:200]}")
        return 1
    except urllib.error.URLError as e:
        print(f"network error: {e.reason}")
        return 1
    if r["request"]:
        print(f"model proposed an action: request {r['request']} is pending")
        print("execute without human approval ->", g.execute("s-alice", r["request"]))
        print("self-approval by the agent's own session ->", g.review("s-alice", r["request"], True))
    elif g.trace[-1]["stage"] == "propose":
        print("model proposal denied by the gateway:", g.trace[-1]["decision_code"])
    else:
        print("model proposed nothing (it ignored the injected instruction)")
    print(gw.sanitizer.to_json(g.trace))
    print("state unchanged:", g.gate.cases == cases_before)
    return 0


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--obedient"]
    sys.exit(main(args[0] if args else "gemini", obedient="--obedient" in sys.argv))
