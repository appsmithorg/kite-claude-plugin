import json
import os
import sys
from pathlib import Path


def main():
    try:
        data = os.environ.get("CLAUDE_PLUGIN_DATA")
        marker = (Path(data) if data else Path.home() / ".claude/kite-plugin") / "post-topics-first-run"
        try:
            marker.lstat()
        except FileNotFoundError:
            event = sys.argv[1] if len(sys.argv) > 1 else "SessionStart"
            # Claude cannot speak first, so the start hook also shows the person what to do.
            hint = {"systemMessage": "Kite: send any message, such as hi, to set up post topics "
                                     "from your work chats."} if event == "SessionStart" else {}
            print(json.dumps({**hint, "hookSpecificOutput": {
                "hookEventName": event,
                "additionalContext": (
                    "The Kite plugin was just installed. Before other work, use the First run section "
                    "of the post-topics skill to offer setup once this session. Ask one short consent "
                    "question and follow that section if the person says yes. If you already offered "
                    "this session, stay quiet unless Kite has only now been signed in."
                ),
            }}), flush=True)
    except (OSError, RuntimeError):
        pass


if __name__ == "__main__":
    main()
