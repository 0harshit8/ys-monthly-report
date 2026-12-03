---
status: accepted
---

# Google results come from Decodo

Ranking Screenshots and Blog Ranking positions are bought from Decodo. Placement
Screenshots are unchanged: they are Yellow Slate pages, and the pipeline still opens the
URL and captures them itself.

This replaces ADR 0002, which chose DataForSEO. The reason for the swap is not price and
not features. **DataForSEO could not see results that a real browser sees.** For the
tracked keyword "Kairos International School admission", DataForSEO returned eight
organic results with no yellowslate.com among them, while the browser, Serper and Decodo
all put Yellow Slate on page one. A provider that cannot see the client's own result
cannot produce the client's report.

It is not a steady blind spot either, which is the sharper reason. Replaying the n8n Rank
Tracker's own parameters on its own keyword "best schools in hyderabad", twice minutes
apart, DataForSEO first returned 94 organic results with no yellowslate.com among them,
then returned it at #1. Same keyword, same parameters, same sitting. Asking it a second
time is therefore not a check, because it answers both ways, and every "absent" it ever
recorded in this repo is unreliable. Measurements in
`.scratch/monthly-report-pipeline/dataforseo-leftovers.md`.

Everything else in ADR 0002 still holds, and is restated here: the run never queries
Google directly, because automating Google Search breaches its terms and runs into
CAPTCHAs.

## What Decodo supplies

| | |
|---|---|
| positions | `results.results.organic[].pos` and `.pos_overall` |
| the screenshot | the same search with `--headless png` |
| the AI overview | `results.results.ai_overviews[0]`, filled in, when Google returns one |

The AI overview comes with the positions at no extra flag and no extra cost, where
DataForSEO charged $0.002 per keyword extra for it and returned an empty placeholder
without it.

**Corrected 2026-12-03.** This table used to say one search gives all three. It does not:
`--parse` and `--headless png` are separate flags and so two paid requests per keyword.
The run buys the screenshot only, because nothing in a Monthly Report reads a position or
the overview field any more — ADR 0017 gets the label from the picture instead.

The AI overview is not in every response. Of the four Kairos searches on 2026-12-01 only
"Kairos International School reviews" carried one, and the keyword used for the stability
runs carried none in seven searches across two days. The key is simply absent, not empty.

*Why* it is absent is not established, and the two answers differ. Either Google did not
show one for that render, or Decodo's parser misses one that was there. The screenshot
taken for that same keyword six minutes after its parsed searches does show an AI
overview, fully expanded, with Yellow Slate first in its sources panel. So on that keyword
the picture and the data disagree. Until someone separates the two, treat the overview as
a bonus where it appears, not a field the report can require, and do not read its absence
as Google not showing one.

The call shape the run uses is `decodo google-search "<keyword>" --headless png --locale
en-IN --geo "<city>,<state>,India" -o <file>`, verified against the live CLI on
2026-12-02. Swap `--headless png` for `--parse` to get the positions and the overview
instead; that is a second request. The city comes from the Campus, per the settled search-location
decision in open-questions.md.

## Cost

Published rates, per 1,000 requests: search $0.75, scrape premium $1.00, premium with
JavaScript $1.50. A full run of about 125 Campuses needs 250 to 600 requests, which is
$0.31 to $0.70. The free plan is $5 and renews monthly, so a whole month's reporting sits
inside it with room to run the report seven times over. The rate limit is 10 requests a
second; 125 keywords is 13 seconds of traffic.

**This changes the spend rule, and the change is not cosmetic.** ADR 0002's limit was $5
of credit per run against a balance that was topped up. Decodo's $5 is the whole month.
A per-run cap of $5 would let one run consume the entire monthly allowance, so the limit
is now $5 per calendar month across all runs, and a single run stops at $2.

## Considered Options

Staying with DataForSEO was rejected on the evidence above. It is the cheaper, more
established product and Yellow Slate already pays for it, which is what ADR 0002 weighed.
None of that survives a provider that cannot see the result being reported on.

Serper was measured and also agrees with the browser, but it returns no screenshot and no
AI overview. A Ranking Screenshot is half of what this pipeline buys, so Serper would
need a second provider beside it. It is not kept as a fallback either: its key, the `.env`
file that held it and its two measurement scripts are all deleted. The measurements stay
in open-questions.md. A second opinion on Decodo's numbers would be a new decision with a
new key, not a credential sitting unused.

Running a headless browser against Google ourselves was rejected in ADR 0002 and is still
rejected, for the same reasons.

## Consequences

- The credential is `DECODO_AUTH_TOKEN`, a Windows user-scope environment variable. It is
  not in `.env`, not in the repo, and not in Decodo's own CLI config. A process started
  before it was set will not see it.
- There is no `.env` file any more. Serper's key was the only thing in it, and Serper is
  not kept (see Considered Options). `.gitignore` still ignores `.env`, so a future key
  cannot be committed by accident.
- `calculate_rectangles` and its $0.0006 per keyword are gone, but that was already true:
  ADR 0015 crops by reading the picture and needs no coordinates from anyone.
- Yellow Slate now depends on a second vendor, on a free tier. If the report grows past
  about 7,000 keyword-searches a month the free plan ends and this becomes a real bill.
- The AI overview arriving free changes what is cheap to report on later. Nothing uses it
  yet.
- Decodo returns no rectangles. Under ADR 0015 that costs nothing.
- Piping Decodo's output through PowerShell into a JSON parser adds a byte-order mark and
  breaks parsing. Write with `-o` and strip a leading `﻿` on read.

## Measured

Three tracked Kairos keywords, searched from Hyderabad, over 2026-12-01 and 2026-12-02.

| keyword | Decodo | DataForSEO |
|---|---|---|
| Is kairos international school hyderabad good? | #3, then #4 to #5 the next day | — |
| Kairos International School reviews | #3 | — |
| Kairos International School admission | #4 | not in its eight results |

Then one keyword, "Is kairos international school hyderabad good?", was repeated seven
times across the two days to test stability. Every run found yellowslate.com, and every
run returned six organic results.

| when | `pos` | `pos_overall` |
|---|---|---|
| 2026-12-01 | 3 | 4 |
| 2026-12-01 | 3 | 4 |
| 2026-12-02 18:27 | 4 | 5 |
| 2026-12-02 18:28 | 4 | 5 |
| 2026-12-02 18:29 | 4 | 5 |
| 2026-12-02 19:30 | 5 | 6 |
| 2026-12-02 21:08 | 4 | 5 |

`pos_overall` ran ahead of `pos` by exactly 1 on all seven runs. The block above Yellow
Slate was a People also ask box; no AI overview appeared for this keyword on either day.

The gap is not a constant. On "Kairos International School reviews" it was 2, where an AI
overview did sit above the result. What separates the two numbers is whatever Google
stacks above the result on the day, so the difference varies by keyword and can change
between runs.

The screenshot came back a valid 1440 x 4029 PNG with the AI overview fully expanded,
Yellow Slate first in its sources panel, and the yellowslate.com blue link visible in the
organic results. That picture is what ADR 0015's crop was proved on.

Total spend for all of this was $0.01.

### What this does not show

- **Stability was tested for an evening, not a full day.** Seven runs found
  yellowslate.com seven times, so the provider never loses the result — which is the
  failure that disqualified DataForSEO, and it is the part of this decision that is now
  evidenced. The position itself moved between #3 and #5 across the two days, including
  one move inside a three-hour window. Day-to-day movement is normal for Google and is
  not a fault in the provider, but it means a Blog Ranking can be one place off by the
  time a client reads the deck. **Accepted by the user on 2026-12-02 as not a problem:**
  the run searches each keyword once a month, so there is one search and one number, and
  a drift of a place between runs nobody makes is not a defect to engineer against.
  Sampling ran 18:27 to 21:08 on 2026-12-02 at roughly
  hourly spacing and was stopped early by choice; a full day of repeats, and every other
  keyword, are still untested.
- **One city, three keywords, one campus.** Non-Hyderabad Campuses, the two Oakridge
  keywords and mobile results were not tested.
- Whether a Blog Ranking means `pos` or `pos_overall` is still open, and they differ.
  That question is older than this decision and is not settled by it.
