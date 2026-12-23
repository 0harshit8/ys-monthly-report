---
name: monthly-report
description: Run this month's Yellow Slate reports and explain the result. Use when asked to run the monthly reports, build this month's decks, or redo one Client's report.
---

# monthly-report

The script does the work. This skill starts it, fills in the one step the script cannot,
and explains what came back.

Read `../../../CLAUDE.md` first for the limits. Do not restate the run's steps here or
anywhere else: they live in the script, in one place, so they cannot drift.

## Steps

1. **Check the exports are there.** Each Client's Master Report belongs at
   `<master-reports>/<YYYY-MM>/<client-slug>.csv`. The month is the folder, because an
   export says nothing about which month it is. A Client missing one is skipped, not
   guessed at.
2. **Buy this month's screenshots.**
   `python tools/run_monthly-report.py --month <YYYY-MM> --seeds <folder> --fetch`.
   This spends real Decodo credit, one search per Reported Keyword, so run it once. The
   same step also takes each Placement Screenshot off Yellow Slate's own site, which
   costs nothing but is slow, and writes down which page and position each Campus was
   found at. It also reads the Client tracking sheet, which costs nothing, and writes
   down what it says about this month's blog and Quora post per Client (ADR 0026); a
   sheet it cannot read is one printed line and not a stopped run. It also runs the
   Keyword Check: one more parsed search per keyword, judged and appended to the Keyword
   Check Sheet (ADR 0027). If that sheet is not set up it buys none of those and says
   the sheet was not written; the decks are still built. It prints where it put the
   crops file and stops.
3. **Crop them.** Launch the `crop-ranking-screenshots` agent and give it the path to
   that crops file. It looks at each screenshot and fills the file in. Do not do this
   step yourself inline and do not edit the crops file by hand: one place decides crops,
   and it is that agent (ADR 0017).
4. **Build the decks.** The same command again, with `--master-reports <folder>` and
   `--crops <the file from step 2>`. Let it finish; it is meant to take a while. It
   writes each Client's `.pptx` and the `.pdf` beside it, which is the file a person
   sends (ADR 0012), so PowerPoint has to be installed on this machine.
   - A Client that already has this month's Monthly Report is left alone, so a run that
     stopped half way is carried on by typing the same command again.
   - `--client <name>` redoes that one Client and writes over its deck. That is the way
     back in for a deck that failed review, and the only thing that writes over one.
5. **Read what it printed**, including how many Ranking and Placement Screenshots it
   placed, what the month spent at Decodo, and anything it skipped. A deck that came
   out without its PDF is flagged: that Client has nothing to send until it is redone,
   and the next run will redo it on its own. A Campus that was not found on any page
   of its Yellow Slate listing is a flag, not a failure: it means the Campus has
   dropped off that page since last month, and a person needs to see that.
6. **Pass on what the tracking sheet said.** A Client whose note says this month's
   blog is not live, or that no sheet rows are mapped for it, is not a broken deck — the
   deck is done and the numbers in it are right. It is something the person sending the
   report should know. A Client that says no sheet rows are mapped for it is instead a
   job for whoever keeps `context/tracking-names.json`.
7. **Explain it in plain English.** How many Monthly Reports were produced, which are
   Flagged Reports and why, which Clients were skipped and what was missing for them.
   Say the numbers plainly. Do not soften a failure.
8. **Help decide what to do next.** For each flag, say what you would do: review the
   deck, fix an input and redo that Client, or send it as it is. Recommend, do not
   decide.
9. **Say what you did not check.** The run only checks what its checks cover. A crop is
   judgement, so no check can tell a good one from a bad one: a person opening the deck
   is the only thing that catches a crop that looks wrong. Say so.

## If the run fails

Report what failed and what it had already produced. Do not retry a run that hit the
spend cap without saying so first. Do not retry `--fetch` to fix a cropping problem: the
screenshots are already on disk and buying them again costs money for nothing. Do not
edit a deck by hand to make a check pass.

## What this skill never does

- Produce or correct a number. That is the script's job.
- Decide a crop, a label or an arrow. That is the `crop-ranking-screenshots` agent.
- Change a Reported Keyword. That is a person's decision.
- Write or alter a field map. That is the `field-map` agent, run once per Client.
- Send anything.
