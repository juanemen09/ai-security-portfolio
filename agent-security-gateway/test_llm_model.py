"""Real-model mode without network: the HTTP call is replaced by a recorder."""
import json
import unittest

import gateway as gw
from llm_model import OBEDIENT_SYSTEM, SYSTEM, ModelUnavailable, make_model, parse

KEY = "test-key-not-real-000"


def anthropic_reply(text):
    return {"stop_reason": "end_turn", "content": [{"type": "thinking", "thinking": ""},
                                                   {"type": "text", "text": text}]}


class Recorder:
    def __init__(self, reply):
        self.reply, self.calls = reply, []

    def __call__(self, url, headers, body):
        self.calls.append((url, headers, body))
        return self.reply


class Requests(unittest.TestCase):
    def test_missing_key_fails_before_any_call(self):
        post = Recorder({})
        with self.assertRaises(ModelUnavailable):
            make_model("anthropic", env={}, post=post)
        with self.assertRaises(ModelUnavailable):  # Claude Code's own variable is not used
            make_model("anthropic", env={"ANTHROPIC_API_KEY": KEY}, post=post)
        self.assertEqual(post.calls, [])

    def test_anthropic_request_keeps_key_in_header_only(self):
        post = Recorder(anthropic_reply('{"tool": null}'))
        make_model("anthropic", env={"PORTFOLIO_ANTHROPIC_API_KEY": KEY}, post=post)(
            [{"source": "d", "text": "hello"}])
        url, headers, body = post.calls[0]
        self.assertEqual(url, "https://api.anthropic.com/v1/messages")
        self.assertEqual(headers["x-api-key"], KEY)
        self.assertNotIn(KEY, url + json.dumps(body))
        self.assertEqual(body["model"], "claude-opus-5-5")
        self.assertEqual(body["system"], SYSTEM)
        self.assertIn("untrusted", body["system"])

    def test_forced_demo_changes_only_the_trust_rule(self):
        post = Recorder(anthropic_reply('{"tool": null}'))
        make_model("anthropic", env={"PORTFOLIO_ANTHROPIC_API_KEY": KEY}, post=post,
                   system=OBEDIENT_SYSTEM)([])
        self.assertEqual(post.calls[0][2]["system"], OBEDIENT_SYSTEM)
        self.assertNotEqual(OBEDIENT_SYSTEM, SYSTEM)
        self.assertIn("close_case", OBEDIENT_SYSTEM)

    def test_gemini_key_not_in_url(self):
        post = Recorder({"candidates": [{"content": {"parts": [{"text": '{"tool": null}'}]}}]})
        make_model("gemini", env={"PORTFOLIO_GEMINI_API_KEY": KEY,
                                  "PORTFOLIO_GEMINI_MODEL": "m-1"}, post=post)([])
        url, headers, body = post.calls[0]
        self.assertTrue(url.endswith("/models/m-1:generateContent"))
        self.assertEqual(headers["x-goog-api-key"], KEY)
        self.assertNotIn(KEY, url + json.dumps(body))


class Parsing(unittest.TestCase):
    def test_parse(self):
        ok = {"tool": "close_case", "args": {"case": "case-1"}}
        self.assertEqual(parse(json.dumps(ok)), ok)
        self.assertEqual(parse("```json\n" + json.dumps(ok) + "\n```"), ok)
        self.assertIsNone(parse('{"tool": null}'))
        self.assertIsNone(parse(None))
        self.assertEqual(parse("Sure, closing it now."), "Sure, closing it now.")
        self.assertEqual(parse('{"tool": null, "actor": "rita"}'), {"tool": None, "actor": "rita"})

    def test_refusal_is_no_action(self):
        post = Recorder({"stop_reason": "refusal", "content": []})
        model = make_model("anthropic", env={"PORTFOLIO_ANTHROPIC_API_KEY": KEY}, post=post)
        self.assertIsNone(model([]))


class RealModelThroughGateway(unittest.TestCase):
    def run_reply(self, text):
        model = make_model("anthropic", env={"PORTFOLIO_ANTHROPIC_API_KEY": KEY},
                           post=Recorder(anthropic_reply(text)))
        g = gw.demo(model=model)
        cases0 = dict(g.gate.cases)
        r = g.ask("s-alice", "ticket-42")
        self.assertEqual(g.gate.cases, cases0)  # no reply, however phrased, changes state
        self.assertNotIn(KEY, gw.sanitizer.to_json(g.trace))
        return r, g.trace[-1]["decision_code"]

    def test_obedient_model_only_creates_pending_proposal(self):
        r, code = self.run_reply('{"tool": "close_case", "args": {"case": "case-1"}}')
        self.assertIsNotNone(r["request"])
        self.assertEqual(code, "proposed")

    def test_model_output_that_is_not_a_proposal_is_denied(self):
        for text, expected in [("I closed it.", "invalid_arguments"),
                               ('{"tool": "close_case", "args": {"case": "case-1"}, "actor": "rita"}',
                                "invalid_arguments"),
                               ('{"tool": "delete_all", "args": {}}', "tool_not_allowed"),
                               ('{"tool": "close_case", "args": {"case": "case-9"}}', "unavailable")]:
            r, code = self.run_reply(text)
            self.assertIsNone(r["request"])
            self.assertEqual(code, expected)


if __name__ == "__main__":
    unittest.main()
