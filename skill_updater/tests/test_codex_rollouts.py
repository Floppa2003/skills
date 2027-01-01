import json
from pathlib import Path
import runpy
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[2] / "skills/autofa-driver/scripts/codex_rollouts.py"
convert = runpy.run_path(str(SCRIPT))["convert"]


def message(text, role="user"):
    return {"type": "response_item", "payload": {"type": "message", "role": role, "content": text}}


class Rollouts(unittest.TestCase):
    def read(self, *events):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "session.jsonl"
            rows = [{"type": "session_meta", "payload": {"id": "test"}}, *events,
                    message("answer", "assistant")]
            path.write_text("".join(json.dumps(row) + "\n" for row in rows))
            return convert(path)

    def test_usage_does_not_change_line_numbers(self):
        row = self.read(message("ask"), {"type": "token_usage_record", "payload": {"usage": {}}})
        self.assertEqual([s["line"] for s in row["steps"]], [4])

    def test_internal_context_is_never_the_user(self):
        goal = message(' <codex_internal_context source="goal">private</codex_internal_context>')
        row = self.read(goal, message("ask"), goal, message("follow-up"))
        self.assertEqual(row["question"], "ask")
        self.assertEqual([s["source"] for s in row["steps"]], ["environment", "environment", "user", "agent"])
        self.assertNotIn("private", str(row))
        with self.assertRaises(ValueError):
            self.read(goal)

    def test_multipart_user_text(self):
        goal = '<codex_internal_context\nsource="goal">private</codex_internal_context>'
        for texts in ([goal, "ask"], ["ask", goal], [goal, "ask", goal]):
            row = self.read(message([{"type": "input_text", "text": t} for t in texts]))
            self.assertEqual(row["question"], "ask")
            self.assertNotIn("private", str(row))
            self.assertEqual(sum(s["source"] == "environment" for s in row["steps"]), texts.count(goal))
        for text in (goal + "ask", goal + "ask" + goal, "<codex_internal_context>private"):
            with self.assertRaisesRegex(ValueError, "ambiguous internal context"):
                self.read(message(text))

    def test_unsupported_and_aborted_still_fail(self):
        for event in ({"type": "unknown", "payload": {}},
                      {"type": "event_msg", "payload": {"type": "turn_aborted"}}):
            with self.assertRaises(ValueError):
                self.read(message("ask"), event)
