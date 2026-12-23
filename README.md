# Yellow Slate Monthly Reporting

Yellow Slate reports to school clients on the marketing work done for them. Each Client
gets one slide deck a month. This repo is the pipeline that builds those decks: one
command produces every Client's **Monthly Report** as a `.pptx` plus the `.pdf` exported
from it, ready for a person to review and send.

Forty-five Clients are onboarded. A run takes last month's deck for each Client, replaces
this month's numbers from the CRM export, buys this month's Google screenshots, takes
this month's screenshots off Yellow Slate's own site, and writes the deck out again.

> **Private repo on purpose.** The test fixtures hold two real Client decks and one real
> CRM export with real spend and lead figures. Do not make this public without replacing
> them first.

## What a Monthly Report shows

Every deck repeats its whole structure once per **Campus** — one branch of a Client,
named by its locality. Within a Campus block:

| Part | Where it comes from |
|---|---|
| **Lead** figures — total, Qualified, New | The Client's **Master Report**, the per-Client CRM export |
| **Placement** slides — where the Campus appears on a Yellow Slate page | A headless browser on `yellowslate.com`, with a screenshot as evidence |
| **Blog Ranking** slides — how a Yellow Slate blog article appears in Google | Decodo, with a screenshot as evidence |

A Blog Ranking is written as a label, never a position number: `( AI Overview )`,
`( Top )`, or `( After School's Website )`. See [GLOSSARY.md](GLOSSARY.md) for the full
vocabulary — use those words, not synonyms.

## Running a month

The run is a script, in two halves, with one model step between them. The
`monthly-report` skill drives all three and explains the result; by hand it is:

**1. Buy this month's screenshots and stop.**

```
python tools/run_monthly-report.py --month 2026-11 --seeds seeds/2026-10 --fetch
```

This spends real Decodo credit, one search per Reported Keyword, so run it once. It also
takes every Placement Screenshot off Yellow Slate — free but slow — and prints where it
put the blank crops file.

**2. Crop them.** Launch the `crop-ranking-screenshots` agent and give it that crops
file. It looks at each screenshot and decides each crop. Do not edit the file by hand:
one place decides crops, and it is that agent (ADR 0017).

**3. Build the decks.**

```
python tools/run_monthly-report.py --month 2026-11 --seeds seeds/2026-10 --master-reports master-reports --crops output/2026-11/crops.json
```

A Client that already has this month's deck is left alone, so a run that stopped half way
is carried on by typing the same command again. `--client <name>` redoes one Client and
is the only thing that writes over a finished deck.

Both commands run from the `monthly-report/` folder.

### Inputs a person puts on disk

Neither of these is in git — they are real Client data, hundreds of megabytes of it.

```
seeds/<YYYY-MM>/<client-slug>.pptx        last month's deck, the starting point
master-reports/<YYYY-MM>/<client-slug>.csv  the CRM export this month's numbers come from
```

The month is the folder name, because an export says nothing about which month it is. A
Client missing its export is skipped, not guessed at. See
[`monthly-report/seeds/README.md`](monthly-report/seeds/README.md) for how the slugs were
decided.

## What you need installed

- **Python** with `python-pptx`, `playwright` (plus `playwright install chromium`),
  `pywin32`, and `pytest`
- **PowerPoint**, on Windows. The PDF a Client is sent is exported through it
  (ADR 0012), so this is the first thing to check when a run fails on a new machine.
- **The `decodo` CLI** on `PATH`, from npm. It reads `DECODO_AUTH_TOKEN` from the
  environment itself, so no credential passes through this code.

- **For the Keyword Check:** `gspread` and `google-auth`, and a Google service account
  in Yellow Slate's own Google account with the Keyword Check Sheet shared to it as
  Editor. Its key file and the sheet's ID go in `monthly-report/.env`
  (`GOOGLE_SERVICE_ACCOUNT_FILE`, `KEYWORD_CHECK_SHEET_ID`); see
  `monthly-report/.claude/skills/keyword-check/SKILL.md` for the steps. Without it the
  Monthly Run still builds every deck and says the sheet was not written.

There is no requirements file yet; install the packages by hand.

## Layout

| Path | What it holds |
|---|---|
| `GLOSSARY.md` | The vocabulary |
| `docs/adr/` | The twenty-seven decisions behind this job |
| `monthly-report/CLAUDE.md` | The limits, and the map of the pipeline itself |
| `monthly-report/tools/` | The run, the deck reader/writer, the checks. Nothing here touches the network, and a test enforces that |
| `monthly-report/ranking/` | Buying one Google search from Decodo: a screenshot for the deck, parsed data for the Keyword Check |
| `monthly-report/sheets/` | Opening the Keyword Check Sheet with Yellow Slate's service account |
| `monthly-report/placements/` | Taking one Placement Screenshot off Yellow Slate |
| `monthly-report/export/` | Exporting a finished deck to PDF through PowerPoint |
| `monthly-report/context/field-maps/` | One file per Client, 45 of them: where each value sits in that Client's deck |
| `monthly-report/tests/` | 149 tests, all offline |

## The limits

Written before any tool was wired, and not suggestions:

- Google results come from Decodo only. Never query Google Search directly (ADR 0016).
- The headless browser opens `yellowslate.com` and nothing else.
- No more than **$2 of Decodo credit per run**. Stop and report if reached.
- Never send email and never publish anything. A run ends at files on disk.
- The seed deck is read-only. Never write over a Client's previous report.
- Never change a Reported Keyword. A person swaps a keyword, never the run.
- **No model decides a number.** Every value in a Monthly Report comes from a
  deterministic script with exactly one correct answer (ADR 0003). Two steps are
  judgement rather than arithmetic, and both are about pictures or files, not figures:
  settling a Client's field map once at onboarding (ADR 0020), and cropping each Ranking
  Screenshot during the run (ADR 0017).

## Tests

```
cd monthly-report
python -m pytest
```

149 tests, none of which contact Decodo or `yellowslate.com`. The browser tests run
against saved copies of real Yellow Slate listing pages in `tests/fixtures/pages/`.

## Reading further

Start with [`monthly-report/CLAUDE.md`](monthly-report/CLAUDE.md) for the limits and the
file-by-file map, then [GLOSSARY.md](GLOSSARY.md) for the words, then
[`docs/adr/`](docs/adr/) for why anything is the way it is. What broke on past runs is in
[`monthly-report/memory/run-log.md`](monthly-report/memory/run-log.md).
