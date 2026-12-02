import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

READER = Path(__file__).resolve().parents[1] / "skills/post-topics/scripts/history.py"
END = "2026-05-04T12:00:00+00:00"
OLD = "2026-05-01T11:59:59+00:00"


def read(path, *args):
    output = subprocess.check_output(
        [sys.executable, "-B", READER, path, "--timezone", "UTC", "--as-of", END, *args], text=True
    )
    return [json.loads(line) for line in output.splitlines()][1:]


class PostTopicReaderTests(unittest.TestCase):
    def test_mixed_chat_is_dropped_even_when_reopened_by_its_previous_ref(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "conversations.json"
            turns = [{"sender": "human", "created_at": END, "text": "I checked the build times."}]
            chat = {"uuid": "build", "name": "Build times", "chat_messages": turns}
            source.write_text(json.dumps([chat]))
            older_copy = Path(folder) / "older.json"
            older_copy.write_text(json.dumps([chat]))
            ref = read(source)[0]["ref"]
            for text in ("Family plans", "Health appointment", "My mortgage", "Job search", "Personal notes"):
                with self.subTest(text=text):
                    chat["chat_messages"] = turns + [{"sender": "human", "created_at": OLD, "text": text}]
                    source.write_text(json.dumps([chat]))
                    self.assertEqual(read(source), [])
                    self.assertEqual(read(source, "--read", ref), [])
                    self.assertEqual(read(older_copy, source), [])

    def test_only_dated_human_and_assistant_evidence_reaches_the_shortlist(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "session.jsonl"
            records = [
                ("user", OLD, "98 obsolete runs"),
                ("user", END, "I checked 12 builds."),
                ("assistant", END, [{"type": "text", "text": "I estimate 30%."}]),
                ("user", END, [{"type": "tool_result", "content": "900 builds"}]),
            ]
            source.write_text("".join(
                json.dumps({"type": role, "timestamp": at, "sessionId": "build",
                            "message": {"content": body}}) + "\n" for role, at, body in records
            ))
            ref = read(source)[0]["ref"]
            turns = read(source, "--read", ref)[0]["excerpts"]
            self.assertEqual([(t["role"], t["text"]) for t in turns],
                             [("user", "I checked 12 builds."), ("assistant", "I estimate 30%.")])
            self.assertEqual(read(source, "--read", ref, "--find", "estimate")[0]["excerpts"], turns[1:])
