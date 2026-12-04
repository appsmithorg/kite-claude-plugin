import json
import runpy
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

READER = Path(__file__).resolve().parents[1] / "skills/post-topics/scripts/history.py"
END = "2026-05-04T12:00:00+00:00"
OLD = "2026-05-01T11:59:59+00:00"


def run_reader(path, *args):
    return subprocess.run(
        [sys.executable, "-B", READER, path, "--timezone", "UTC", "--as-of", END, *args],
        capture_output=True, text=True
    )


def read(path, *args):
    result = run_reader(path, *args)
    result.check_returncode()
    return [json.loads(line) for line in result.stdout.splitlines()][1:]


class PostTopicReaderTests(unittest.TestCase):
    def window_start(self, *args):
        with tempfile.TemporaryDirectory() as folder:
            result = run_reader(folder, *args)
        result.check_returncode()
        window = json.loads(result.stdout)
        self.assertEqual(window["window_end"], END)
        return window["window_start"]

    def test_default_window_is_three_days(self):
        self.assertEqual(self.window_start(), "2026-05-01T12:00:00+00:00")

    def test_days_accepts_one_through_twenty_one(self):
        self.assertEqual(self.window_start("--days", "1"), "2026-05-03T12:00:00+00:00")
        self.assertEqual(self.window_start("--days", "21"), "2026-04-13T12:00:00+00:00")
        with tempfile.TemporaryDirectory() as folder:
            for days in ("0", "22"):
                with self.subTest(days=days):
                    self.assertEqual(run_reader(folder, "--days", days).returncode, 2)

    def test_since_overrides_days_and_clamps_to_twenty_one_days(self):
        self.assertEqual(self.window_start("--days", "1", "--since", "2026-05-02T08:00:00-04:00"),
                         "2026-05-02T12:00:00+00:00")
        self.assertEqual(self.window_start("--days", "1", "--since", "2026-04-01T12:00:00Z"),
                         "2026-04-13T12:00:00+00:00")

    def test_engineering_chat_with_health_check_and_font_family_is_kept(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "conversations.json"
            text = ("Run the health check with a personal access token. Fix the font-family on the "
                    "household, therapy, retirement and vacation pages.")
            turn = {"sender": "human", "created_at": END, "text": text}
            source.write_text(json.dumps([{"uuid": "work", "name": "Site health", "chat_messages": [turn]}]))
            self.assertEqual([chat["lead"] for chat in read(source)], ["Site health"])

    def test_mixed_chat_is_dropped_even_when_reopened_by_its_previous_ref(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "conversations.json"
            turns = [{"sender": "human", "created_at": END, "text": "I checked the build times."}]
            chat = {"uuid": "build", "name": "Build times", "chat_messages": turns}
            source.write_text(json.dumps([chat]))
            older_copy = Path(folder) / "older.json"
            older_copy.write_text(json.dumps([chat]))
            ref = read(source)[0]["ref"]
            for text in ("My doctor called", "Family plans", "Health appointment", "My mortgage",
                         "Job search", "Personal notes"):
                with self.subTest(text=text):
                    chat["chat_messages"] = turns + [{"sender": "human", "created_at": OLD, "text": text}]
                    source.write_text(json.dumps([chat]))
                    self.assertEqual(read(source), [])
                    self.assertEqual(read(source, "--read", ref), [])
                    self.assertEqual(read(older_copy, source), [])

    def test_excerpts_without_author_evidence_are_empty(self):
        excerpts = runpy.run_path(str(READER))["excerpts"]
        turns = [{"role": "assistant", "text": "I counted 12 runs."}]
        self.assertEqual(excerpts(turns, None), [])
        self.assertEqual(excerpts(turns, "runs"), [])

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
