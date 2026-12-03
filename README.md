# Kite plugin for Claude

Work with your [Kite](https://kite.ai) AI marketing team from Claude.

## What you get

- **Kite connector.** Connects Claude to your Kite account at `https://kite.ai/mcp`. You sign in with your Kite account the first time you use it.
- **`kite` skill.** Teaches Claude how to use the connector: find the right team and website, confirm before a change, and publish safely.
- **`post-topics` skill.** Turns three days of work chats into ranked LinkedIn topics for Kite. It runs on request or on a weekly schedule you set up.

## What you can ask

- "What is my Kite team working on?"
- "Show me what publishing my website would ship."
- "Ask Kite to change the headline on my home page."
- "What is Kite waiting on me to approve?"
- "Start research on my top three competitors."

Claude asks you to confirm before it changes a website, starts work that uses Kite credits, or answers an approval.

## Install in Claude Code

```
/plugin marketplace add appsmithorg/kite-claude-plugin
/plugin install kite@kite
```

- On your first Claude Code session after installation, Kite offers to set up post topics before other work. If Kite needs sign-in, use `/mcp`, pick kite and select Authenticate. Kite offers again on your next message.
- If you agree, Kite saves your first pack in that turn and sets up a local weekly run for Friday at 4 pm in your timezone. If the app has no local scheduler, it gives you a prompt to paste into one.
- If you decline, Kite remembers your choice. You can start later with `/kite:post-topics`.

## Post topics from your chats

Start with `/kite:post-topics`. Choose your Kite team, timezone and local chat sources. The reader supports unpacked Claude and ChatGPT conversation JSON exports, Claude Code project logs and Codex session logs. An export covers only the chats in that snapshot. Choose a work project folder when one is available.

The skill asks for consent before reading. Your AI provider processes the selected evidence, including content from another provider if you choose that source. Kite gets the ranked pack before you see it. It contains short quotes and supporting facts, is readable only by you, and expires after 30 days. Follow-up answers go to the same Kite team under your account. Approving a post is a separate step.

### Weekly runs

During setup, pick a weekday and time. The schedule needs the same local sources, an on-device Python 3.9+ reader, and your signed-in Kite connector. A local session folder can keep accumulating chats. Refresh a static export if you want it to include new chats.

**Verified locally.** Claude Code and Codex each used this skill and a local Kite MCP to save a topic from synthetic history, answer a factual follow-up and leave an unsupported question open. The personal chat was excluded. The recurring schedules below are documented by the providers and have not been tested with this plugin.

- **Claude.** Cowork supports weekly tasks, installed skills and connectors. A scheduled task can reach a connected folder while Claude Desktop is open. Check that its runner can execute the reader on your computer before enabling the schedule. A cloud-only runner cannot process this history locally. [Claude schedules](https://support.claude.com/en/articles/13854387-schedule-recurring-tasks-in-claude-cowork) · [Desktop file access](https://support.claude.com/en/articles/15520349-use-claude-cowork-on-web-desktop-and-mobile)
- **ChatGPT.** Regular Chat can schedule a weekly reminder to run the skill locally. Desktop Work supports local folders and recurring tasks. Running the pack there would also require the reader and Kite tools in that environment. [ChatGPT schedules](https://help.openai.com/en/articles/10291617-scheduled-tasks-in-chatgpt) · [ChatGPT Work and local folders](https://help.openai.com/en/articles/20001275-chatgpt-work-and-codex)

## Develop

Load the plugin for one session:

```
claude --plugin-dir .
```

Check the structure:

```
claude plugin validate . --strict
```

## Support

Contact the Kite team at https://kite.ai.
