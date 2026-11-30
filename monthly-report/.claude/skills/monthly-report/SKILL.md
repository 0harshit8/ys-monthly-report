---
name: monthly-report
description: Run this month's Yellow Slate reports and explain the result. Use when asked to run the monthly reports, build this month's decks, or redo one Client's report.
---

# monthly-report

The script does the work. This skill starts it and explains what came back.

Read `../../../CLAUDE.md` first for the limits. Do not restate the run's steps here or
anywhere else: they live in the script, in one place, so they cannot drift.

## Steps

1. **Check the exports are there.** Each Client's Master Report belongs at
   `<master-reports>/<YYYY-MM>/<client-slug>.csv`. The month is the folder, because an
   export says nothing about which month it is. A Client missing one is skipped, not
   guessed at.
2. **Run it.** `python tools/run_monthly-report.py --month <YYYY-MM>`, or with
   `--client <name>` to redo one Client. Let it finish; it is meant to take a while.
3. **Read what it printed**, including the spend and anything it skipped.
4. **Explain it in plain English.** How many Monthly Reports were produced, which are
   Flagged Reports and why, which Clients were skipped and what was missing for them.
   Say the numbers plainly. Do not soften a failure.
5. **Help decide what to do next.** For each flag, say what you would do: review the
   deck, fix an input and redo that Client, or send it as it is. Recommend, do not
   decide.
6. **Say what you did not check.** The run only checks what its checks cover. If
   something looks odd that no check caught, say so.

## If the run fails

Report what failed and what it had already produced. Do not retry a run that hit the
spend cap without saying so first. Do not edit a deck by hand to make a check pass.

## What this skill never does

- Produce or correct a number. That is the script's job.
- Change a Reported Keyword. That is a person's decision.
- Write or alter a field map. That is the `field-map` agent, run once per Client.
- Send anything.
