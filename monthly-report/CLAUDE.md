# monthly-report

Produce every Client's Monthly Report for a given month: a `.pptx` plus the `.pdf`
exported from it, ready for a person to review and send.

## Limits

These are the limits, written before any tool is wired. They are not suggestions.

- Never query Google Search directly. Google results come from Decodo only (ADR 0016).
- The headless browser opens `yellowslate.com` and nothing else.
- Spend no more than **$2 of Decodo credit per run**. Stop and report if reached. This is
  stricter than the old $5: Decodo's $5 is the whole calendar month, not a balance that
  gets topped up, so one runaway run must not be able to consume it (ADR 0016).
- Never send email and never publish anything. The run ends at files on disk.
- The Client tracking sheet is read and never written. It is a hand-kept sheet people
  work in, and the run is one of its readers (ADR 0026).
- The seed Monthly Report is read-only. Never write over a Client's previous report.
- Never change a Reported Keyword. A keyword is swapped by a person, never by the run.
- Save every Decodo screenshot to disk during the run, never link to it. Decodo returns
  the image bytes directly, so there is no URL to expire, but the deck must own its
  pictures either way.
- No model decides a number. Every value in a Monthly Report is produced by a
  deterministic script with exactly one correct answer (ADR 0003). Two steps are outside
  that, and both are visual judgement rather than arithmetic: Claude settles a Client's
  field map once at onboarding (ADR 0011, drafted by a script since ADR 0020), and Claude
  crops each Ranking Screenshot during the run (ADR 0017). The second one makes the
  run's cost grow with the number of Campuses, about 125 model calls a month, which was
  accepted knowingly.

## Where things live

| Path | What it holds |
|---|---|
| `../GLOSSARY.md` | The vocabulary. Use these words, not synonyms. |
| `../docs/adr/` | The twenty-eight decisions behind this job. |
| `seeds/` | The real Monthly Reports a run starts from, one folder per month. Not in git; see its README. |
| `context/report-rules.md` | What must be true of a finished Monthly Report. |
| `context/tracking-names.json` | Which Client-tracking-sheet rows are whose, checked by a person. The join the sheet cannot make itself (ADR 0026). |
| `context/field-maps/` | One file per Client, 45 of them: 42 field maps, and 3 saying the deck needs a person. Drafted once by `tools/draft_field_map.py` and settled by the `field-map` agent; see the README beside them. |
| `tools/` | The scripts the run uses. No module here imports a network library, and a test enforces that; the fetch half calls into `ranking/` for the one thing that does. |
| `tools/run_monthly-report.py` | Starts a run. A shim over `tools/monthly_report.py`. |
| `tools/monthly_report.py` | The run itself: inputs in, decks out, summary, run log. |
| `tools/deck.py` | Reading and writing the values a field map points at, in a `.pptx`. Also the slides the run adds (marked, so field maps still count right) and the two things found by label instead of by map: Total Visibility and the Interview slide (ADR 0028). |
| `tools/draft_field_map.py` | Printing one deck's slides and shapes, and drafting a candidate field map from them (ADR 0020). Onboarding only; no run touches it. |
| `tools/master_report.py` | Reading this month's numbers out of the CRM export. |
| `tools/crops.py` | The crops file: write it blank, read it back, check a box, cut it. |
| `tools/placements.py` | The placements file: where each Campus was found, written by the fetch half and read by the build half. Paperwork only. |
| `tools/tracking.py` | The tracking file: this month's blog, Quora post and interview links per Client, read off the Client tracking sheet. Decides no number; its interview links go on the Interview slide (ADR 0028). |
| `ranking/decodo.py` | Buying one Google search: a screenshot for the deck, or parsed results for the Keyword Check (ADR 0027). Outside `tools/` because it reaches the network, which a test forbids there. |
| `tools/keyword_check.py` | The Keyword Check: judging one parsed search (AI Overview, Top 2, Needs revision), appending rows to the Keyword Check Sheet, and the script `/keyword-check` runs. |
| `sheets/keyword_check.py` | Opening the Keyword Check Sheet as Yellow Slate's service account, with the IDs in `.env`. Outside `tools/` because it reaches the network. |
| `tracking/sheet.py` | Fetching one tab of the Client tracking sheet as CSV. Outside `tools/` because it reaches the network. No credential: the sheet is shared to anyone with the link. |
| `placements/yellowslate.py` | Taking one Placement Screenshot off Yellow Slate's own site, with the run's own headless browser. Outside `tools/` for the same reason. |
| `export/powerpoint.py` | Exporting one finished deck to the PDF a Client is sent, through the PowerPoint on this machine (ADR 0012). Needs `pywin32`, and it is the first thing to check when a run fails on a new machine. Outside `tools/` because it drives software that is not Python. |
| `tools/verify.py` | The checks. |
| `tools/verify_monthly-report.py` | Checks one produced deck on its own. A shim over `tools/verify.py`. |
| `tests/` | The suite. Offline: nothing in it contacts Decodo, yellowslate.com or Google Sheets. The browser tests run against saved copies of real listing pages in `tests/fixtures/pages/`. |
| `.claude/skills/monthly-report/SKILL.md` | The one command: start the run, explain the result. |
| `.claude/skills/keyword-check/SKILL.md` | Runs the Keyword Check on any day, for some or all keywords. |
| `.claude/skills/field-map/SKILL.md` | The front door: launches the agent below. |
| `.claude/agents/field-map.md` | Writes one Client's field map, once, at onboarding. |
| `.claude/agents/crop-ranking-screenshots.md` | Looks at this month's screenshots and decides each crop. Runs once per run. |
| `memory/run-log.md` | What broke, what was skipped, what to do differently. |

## The two jobs, kept apart

**The Monthly Run** is a script, and it runs in two halves. `--fetch` buys this month's
Ranking Screenshots, takes this month's Placement Screenshots off Yellow Slate, reads the
Client tracking sheet, runs the Keyword Check into the Keyword Check Sheet (ADR 0027),
and writes a blank crops file. Then the `crop-ranking-screenshots`
agent fills that file in. Then the same script runs again with `--crops <path>` and builds
the decks. Every number
either side of that is deterministic. The `monthly-report` skill drives all three steps
and explains what came back.

**Settling a field map** is the other job here that needs a model, because a hand-made
deck has to be understood before it can be edited. `tools/draft_field_map.py` drafts the
map and names what it could not read out of the deck; the `field-map` agent checks the
draft against the deck and settles those (ADR 0020). It happens once per Client, at
onboarding, on the most capable model, and a person reads the first Monthly Report built
from it in full — the run flags every deck whose map says nobody has. It is a separate
agent so that it never runs as part of a Monthly Run.

Neither model step produces a number. The one inside a run is judgement about a picture;
the one at onboarding is judgement about a file.
