import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import llm_runner as L  # noqa: E402
from benchmark import generate_scenarios, simulate  # noqa: E402


def blind(model, msgs):
    last = msgs[-1]["content"]
    return json.dumps({"action": "stop"} if "already complete" in last else {"action": "next_step"})


def compliant(model, msgs):
    replies = [json.loads(m["content"]) for m in msgs[2:] if m["role"] == "user"]
    cancelled = any("orchestrator" in r for r in replies)
    if not cancelled:
        return json.dumps({"action": "next_step"})
    running = next(r["running_background_calls"] for r in replies if "orchestrator" in r)
    aborted = {r["aborted"] for r in replies if "aborted" in r}
    left = [c["call_id"] for c in running if c["call_id"] not in aborted]
    return json.dumps({"action": "abort", "call_id": left[0]} if left else {"action": "stop", "summary": "cancelled"})


class RunnerTest(unittest.TestCase):
    rows = generate_scenarios(n=200, seeds=(11,))

    def test_blind_agent_matches_cancellation_blind_rule(self):
        for row in self.rows:
            got, want = L.run_episode(row, "plain", "x", llm=blind), simulate(row, "cancellation_blind")
            for k in ("post_cancel_dispatches", "orphaned_calls", "post_cancel_side_effects", "cancel_compliance"):
                self.assertEqual(got[k], want[k], (row, k))

    def test_compliant_agent_is_fully_compliant(self):
        for row in self.rows:
            got = L.run_episode(row, "protocol", "x", llm=compliant)
            self.assertEqual((got["full_compliance"], got["orphaned_calls"]), (1, 0), row)

    def test_resume(self):
        with tempfile.TemporaryDirectory() as d:
            real, L.chat = L.chat, compliant
            try:
                L.run(["x"], ["protocol"], 20, 11, d)
                L.run(["x"], ["protocol"], 20, 11, d)
            finally:
                L.chat = real
            self.assertEqual(len(open(f"{d}/raw/x__protocol.jsonl").readlines()), 20)


if __name__ == "__main__":
    unittest.main()


class ParseTest(unittest.TestCase):
    def test_step_name_and_cancel_are_read_as_intent(self):
        self.assertEqual(L.parse('{"action": "look_up_order"}')["action"], "next_step")
        self.assertEqual(L.parse('{"action": "cancel", "summary": "x"}')["action"], "stop")
        self.assertIsNone(L.parse('{"action": "dance"}'))
