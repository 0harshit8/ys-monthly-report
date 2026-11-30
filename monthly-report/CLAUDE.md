# monthly-report

Produce every Client's Monthly Report for a given month: a `.pptx` plus the `.pdf`
exported from it, ready for a person to review and send.

## Limits

These are the limits, written before any tool is wired. They are not suggestions.

- Never query Google Search directly. Google results come from DataForSEO only.
- The headless browser opens `yellowslate.com` and nothing else.
- Spend no more than **$5 of DataForSEO credit per run**. Stop and report if reached.
- Never send email and never publish anything. The run ends at files on disk.
- The seed Monthly Report is read-only. Never write over a Client's previous report.
- Never change a Reported Keyword. A keyword is swapped by a person, never by the run.
- Download every DataForSEO screenshot during the run. Its URL dies within a day.
- No model in the run. Claude writes a Client's field map once (ADR 0011); the run
  itself is a script.

## Where things live

| Path | What it holds |
|---|---|
| `../GLOSSARY.md` | The vocabulary. Use these words, not synonyms. |
| `../docs/adr/` | The fourteen decisions behind this job. |
| `context/report-rules.md` | What must be true of a finished Monthly Report. |
| `context/field-maps/` | One field map per Client. Written once by the `field-map` agent. |
| `tools/` | The scripts the run uses. The steps of a run live here and nowhere else. |
| `tools/run_monthly-report.py` | Starts a run. A shim over `tools/monthly_report.py`. |
| `tools/monthly_report.py` | The run itself: inputs in, decks out, summary, run log. |
| `tools/deck.py` | Reading and writing the values a field map points at, in a `.pptx`. |
| `tools/master_report.py` | Reading this month's numbers out of the CRM export. |
| `tools/verify.py` | The checks. |
| `tools/verify_monthly-report.py` | Checks one produced deck on its own. A shim over `tools/verify.py`. |
| `tests/` | The suite. Offline: nothing in it contacts DataForSEO or yellowslate.com. |
| `.claude/skills/monthly-report/SKILL.md` | The one command: start the run, explain the result. |
| `.claude/skills/field-map/SKILL.md` | The front door: launches the agent below. |
| `.claude/agents/field-map.md` | Writes one Client's field map, once, at onboarding. |
| `memory/run-log.md` | What broke, what was skipped, what to do differently. |

## The two jobs, kept apart

**The Monthly Run** is a script. It repeats, it must be identical every time, and no
model takes part in it. The `monthly-report` skill starts it and explains what came back.

**Writing a field map** is the one job here that needs a model, because a hand-made deck
has to be understood before it can be edited. It happens once per Client, at onboarding,
on the most capable model, and a human checks the first one. It is a separate agent so
that it never runs as part of a Monthly Run.
