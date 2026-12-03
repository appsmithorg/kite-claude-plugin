---
name: setup
description: Connect to Kite, save your first post topics, and set up a weekly run.
disable-model-invocation: true
---

# Set up post topics with Kite

1. Call `list_teams` on the Kite connector. If Kite needs sign-in, give the steps for this app. In Claude Code, type `/mcp` in the message box, choose **kite**, select **Authenticate**, and sign in to Kite in the browser. In Claude Desktop or Cowork, open **Customize > Connectors**, choose **Kite**, then select **Connect** and sign in. Ask the person to run `/kite:setup` again after signing in, then stop.
2. Load [post-topics](../post-topics/SKILL.md) and use its consent notice in one question. Offer known sources only if their paths exist, including `~/.claude/projects` (Claude Code) and `~/.codex/sessions` (Codex). If none are available, ask for a local file or folder in the same question. Ask which team if there are several. Suggest the computer's timezone, two weeks for the first run (offer one, two, or three), and Friday at 4 pm for the weekly run. Wait for a yes that covers the choices before reading chats.

   Call `get_research_status` as soon as the team is known, before asking if there is only one team. If research is already saved, say so and skip steps 3 and 4. Check for an existing weekly run and its test result, then offer to retry only failed or unfinished steps. For a retry, use the consent notice for any work this conversation or the schedule's prompt does not already cover.

3. Follow post-topics to screen, read and save the agreed first window. Keep the topic count, dates and expiry for the report.
4. After the save, call `get_research_status` again. Confirm that `saved_at` is from this run and `topic_count` is at least the number sent. It counts every saved topic, including earlier ones.
5. Once Kite confirms saved research, use the app's scheduler if it can run on this computer and keep the schedule after the session ends. Create the agreed weekly run with the prompt below. Keep chat content out of it.
6. Use the scheduler's **Run now** control and read the result. Expect “Nothing new to save.” The test passes when the result shows the reader ran successfully on this computer and `get_research_status` answered. If the app lacks a local scheduler that keeps the schedule after the session, mark creation and testing “Not done.” If it lacks a **Run now** control, mark testing “Not done.” In either case, give the filled-in prompt for the agreed run to paste into a local scheduler and say that a cloud-only scheduler cannot read local chats.

> Every [day] at [time] in [timezone], run /kite:post-topics for Kite team [team ID] using only [approved absolute local paths]. I agreed to the post-topics consent notice for this weekly run with this team and these sources.

End with this short list, including on early exits. Mark each line “Done” or “Not done” and give one next step for each unfinished line.

- Kite connected
- Agreement recorded
- First research saved (number of topics, dates covered, and expiry)
- Kite confirmed it
- Weekly run created
- Weekly run tested

Once research is saved, tell the person what to do next. Ask Kite “What should I post about?”
