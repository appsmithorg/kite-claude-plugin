import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HOOK = Path(__file__).resolve().parents[1] / "hooks/first_run.py"


class FirstRunHookTests(unittest.TestCase):
    def run_hook(self, marker_exists, event="SessionStart"):
        for use_plugin_data in (True, False):
            with self.subTest(use_plugin_data=use_plugin_data), tempfile.TemporaryDirectory() as folder:
                env = dict(os.environ, HOME=folder)
                data = Path(folder) / ".claude/kite-plugin"
                env.pop("CLAUDE_PLUGIN_DATA", None)
                if use_plugin_data:
                    data = Path(folder) / "plugin data"
                    env["CLAUDE_PLUGIN_DATA"] = str(data)
                marker = data / "post-topics-first-run"
                if marker_exists:
                    marker.parent.mkdir(parents=True)
                    marker.touch()
                result = subprocess.run([sys.executable, "-B", HOOK, event], env=env,
                                        check=True, capture_output=True, text=True)
                self.assertEqual(result.stderr, "")
                self.assertEqual(marker.exists(), marker_exists)
                if marker_exists:
                    self.assertEqual(result.stdout, "")
                else:
                    printed = json.loads(result.stdout)
                    self.assertEqual("systemMessage" in printed, event == "SessionStart")
                    output = printed["hookSpecificOutput"]
                    self.assertEqual(output["hookEventName"], event)
                    self.assertIn("post-topics", output["additionalContext"])
                    self.assertIn("First run", output["additionalContext"])

    def test_prints_setup_note_when_marker_is_missing(self):
        self.run_hook(marker_exists=False)

    def test_repeats_the_note_on_a_prompt(self):
        self.run_hook(marker_exists=False, event="UserPromptSubmit")

    def test_prints_nothing_when_marker_exists(self):
        self.run_hook(marker_exists=True)
