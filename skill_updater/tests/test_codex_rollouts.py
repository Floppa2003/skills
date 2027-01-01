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

    def test_instruction_and_environment_parts_are_not_user_text(self):
        for context in ("# AGENTS.md instructions\n<INSTRUCTIONS>private</INSTRUCTIONS>",
                        "<environment_context>private</environment_context>"):
            for parts in ([context, "ask"], ["ask", context]):
                request = message([{"type": "input_text", "text": t} for t in parts])
                row = self.read(request, message("reply", "assistant"), request)
                self.assertEqual(row["question"], "ask")
                self.assertEqual(row["steps"][1]["message"], "ask")
                self.assertNotIn("private", str(row))

        with self.assertRaisesRegex(ValueError, "ambiguous instructions"):
            self.read(message("# AGENTS.md instructions\n<INSTRUCTIONS>x</INSTRUCTIONS>ask"))

    def test_broken_instructions_are_not_exported_or_silently_discarded(self):
        header = "# AGENTS.md instructions\n<INSTRUCTIONS>"
        for parts in ([header + "private"], [header, "private</INSTRUCTIONS>"],
                      ["private</INSTRUCTIONS>"], ["<INSTRUCTIONS>private"],
                      ["# AGENTS.md instructions\nprivate</INSTRUCTIONS>"]):
            with self.assertRaisesRegex(ValueError, "ambiguous instructions at line 2"):
                self.read(message([{"type": "input_text", "text": t} for t in parts]), message("next"))

    def test_malformed_context_cannot_swallow_text(self):
        for tag in ("<codex_internal_context />", "<codex_internal_context broken>"):
            with self.assertRaisesRegex(ValueError, "ambiguous internal context"):
                self.read(message(tag + "ask</codex_internal_context>"), message("next"))

    def test_unsupported_and_aborted_still_fail(self):
        for event in ({"type": "unknown", "payload": {}},
                      {"type": "event_msg", "payload": {"type": "turn_aborted"}},
                      {"type": "event_msg", "payload": {"type": "thread_rolled_back"}},
                      {"type": "response_item", "payload": {"type": "function_call",
                       "name": "test", "call_id": "id", "arguments": "{}"}}):
            with self.assertRaises(ValueError):
                self.read(message("ask"), event)
