---
name: setup
description: Use only when the person runs /kite:setup or asks to set up Kite post topics from their work chats. Connects to Kite, saves the first topics, and creates and tests a weekly run.
---

# Set up post topics with Kite

Read nothing from the person's chats before they agree in step 3.

1. **Kite.** Call `list_teams` on the Kite connector. If Kite needs sign-in, give the steps for this app and stop. In the Claude desktop app, open **Customize > Connectors**, choose **Kite**, select **Connect** and sign in. In Claude Code in a terminal, type `/mcp`, choose **kite**, select **Authenticate** and sign in. Ask the person to run `/kite:setup` again afterwards. Once the team is known, call `get_research_status`.
2. **Weekly run.** Check whether this app can run a task on a schedule on this computer and keep that schedule after this conversation ends. The Claude desktop app's scheduled tasks can. A timer that lasts only for this session cannot, and a cloud schedule cannot read chats stored on this computer.
3. **One question.** Load [post-topics](../post-topics/SKILL.md) and show its consent notice with these choices filled in.
   - Sources: offer only paths that exist, such as `~/.claude/projects` (Claude Code) and `~/.codex/sessions` (Codex). If none exist, ask for a local file or folder.
   - Team: ask which if there are several.
   - Timezone: suggest this computer's.
   - How far back to read now: one, two or three weeks. Suggest two. If research is already saved, also offer "only since" its `window_end` date and suggest that.
   - Weekly run: suggest Friday at 4 pm. If step 2 found no scheduler, say here that this app cannot keep a weekly run, that setup will save the first topics now, and that running `/kite:setup` in the Claude desktop app adds the weekly run.

   Wait for a yes that covers the choices.
4. **First topics.** Follow post-topics to screen, read and save, using the window the person just agreed to. Keep the topic count, dates and expiry for the report. If nothing qualifies, say so and continue.
5. **Kite confirms.** After a save, call `get_research_status` again. Confirm that `saved_at` is from this run and `topic_count` grew by the number sent.
6. **Create the weekly run** if step 2 found a scheduler. Use the prompt below with every bracket filled in. Keep chat content out of it.

   > Run the Kite post-topics skill for Kite team [team ID] in timezone [timezone], reading only [approved absolute local paths]. I agreed to the post-topics consent notice for this weekly run with this team and these sources. Nobody is here to answer questions, so leave open anything that needs me.

   Once the scheduler confirms the task exists, tell Kite the schedule with `set_research_schedule(team_id, {weekday, local_time, timezone}, author_agreed=true)`, where Monday is 0. Kite uses it to know when a run stopped or was missed.
7. **Test the weekly run.** Start it once now with the scheduler's run-now control and read the result of that run. Expect “Nothing new to save”, because the first topics were saved minutes ago. Then call `get_research_status`. The test passes when that run finished by itself, read the sources on this computer, and `weekly_run.last_finished_at` in the status is from that run. If the run stopped to wait for an approval, tell the person to open that run, approve with the option that remembers the choice, and run it again. Mark the test “Not done” until a run finishes by itself.

End with this list, including on early exits. Mark each line “Done” or “Not done” and give one next step for each unfinished line.

- Kite connected
- Agreement recorded
- First topics saved (number of topics, dates covered, expiry)
- Kite confirmed it
- Weekly run created (day, time, and that it runs only while the app is open and the computer is awake)
- Weekly run tested

If the person asks to stop the weekly run, delete the scheduled task in this app first, then call `set_research_schedule(team_id, null, author_agreed=true)`. Kite cannot stop a task on this computer.

Once topics are saved, tell the person what to do next: ask Kite “What should I post about?”
