# Spec: the Keyword Check

Status: ready-for-agent

Agreed with the user in a grill session on 2026-12-23. Every decision below was put to
them and answered; nothing here is assumed unless it is listed under **Open points**.

## Problem

Yellow Slate wants to know, for every keyword it reports on, two things:

1. Is Yellow Slate's article cited in Google's **AI Overview**?
2. Is Yellow Slate's article in the **top 2** ordinary results?

If either answer is No, the article needs a **revision** (reworking by the writers).

Today nobody can see this as a list. The Monthly Run only buys a screenshot per keyword,
and the `crop-ranking-screenshots` agent picks one label for the deck (`AI Overview`,
`Top`, `After School's Website`). It never records "top 2", and it only runs inside the
full monthly run. The team also wants to check any day they like (say 31 Dec), for any
keyword, without building decks.

## Solution, in one paragraph

A script buys one **parsed** Google search per keyword from Decodo (data, not a picture),
decides AI Overview / Top 2 / Needs revision with plain rules, and adds one row per
keyword to a Google Sheet, in a tab named after the month the check ran. It runs two
ways: at the end of the fetch half of every Monthly Run, and on demand through a new
`/keyword-check` skill. No model decides anything. The deck does not change.

## Words (add to `GLOSSARY.md`)

- **Listing Blog**: a Yellow Slate article that lists several schools for one search,
  e.g. "best CBSE schools in Kondapur", with Kairos inside it. Every Reported Keyword
  points at one. Its URL is the keyword, made into a URL:
  `yellowslate.com/blog/best-cbse-schools-in-kondapur…`
- **Keyword Check**: one parsed search per keyword, judged and written to the Keyword
  Check Sheet. Run by the Monthly Run or by `/keyword-check`.
- **Keyword Check Sheet**: the Google Sheet the Keyword Check writes. Not the Keyword
  Sheet, not the Client tracking sheet.

## The rules

### Which URL counts as "Yellow Slate's article"

One rule for every keyword, deck or pasted:

1. Make the keyword into a URL piece: lower case, every run of characters that is not a
   letter or digit becomes one `-`, no `-` at either end.
   `best schools in hauz khas` → `best-schools-in-hauz-khas`.
   (Do **not** reuse `ranking/decodo.py::_slug`: it cuts at 60 characters.)
2. The **expected prefix** is `yellowslate.com/blog/<that piece>`.
3. A result URL **matches** if, after cleaning, it **starts with** the expected prefix. So
   `…/blog/best-schools-in-hauz-khas-delhi` matches `best schools in hauz khas`.
4. Cleaning, applied to both sides: drop `http://` / `https://`, drop a leading `www.`,
   drop everything from `?` or `#`, drop a trailing `/`, lower case.

The Client tracking sheet is **not** used. Its blog URLs are the month's new article,
not the Listing Blog a keyword points at, and nothing in it links a URL to a keyword.

Known risk, accepted: a Listing Blog whose URL is worded differently from the keyword
(`/blog/top-cbse-schools-kondapur` for `best cbse school in kondapur`) reads as **No**.
The "Yellow Slate link" column (below) shows the real URL so a person can spot it. How
often this happens has not been measured.

### The three answers

Read from Decodo's parsed response. A real one is saved next to this spec as
`sample-parsed-response.json` (keyword `best cbse schools in hyderabad`, Hyderabad,
2026-12-23). Paths below are inside `results.results` of the file the CLI writes with
`--parse -o`.

| Column | Value | Rule |
|---|---|---|
| AI Overview | `None shown` | `ai_overviews` is missing or empty |
| | `Yes` | a matching URL is among the overview's sources: any `url` in `ai_overviews[].source_panel.items[]` or `ai_overviews[].answer_text[].fragments[].references[]` |
| | `No` | an overview is there, no matching URL in it |
| Top 2 | `Yes` | a matching URL is in `organic[]` with `pos` 1 or 2 |
| | `No` | otherwise |
| Needs revision | `Yes` | AI Overview is `No`, **or** Top 2 is `No` |
| | `No` | otherwise. `None shown` alone never makes it `Yes` |

`organic[].pos` counts ordinary results only, so ads, the AI Overview, "People also ask",
local pack and carousels are already not counted as positions. That is what "top 2"
means here.

### The "Yellow Slate link" column

- The matching URL that was found (AI Overview source or organic, best first).
- If nothing matched but some other `yellowslate.com` URL is in the overview or organic
  results: that URL followed by ` (other article)`. The answers stay `No`; this only
  tells the writers what ranks instead.
- Otherwise blank.

## The sheet

- One Google Sheet, its ID in `.env`. Written by a **service account** (a Google bot
  login) created in **Yellow Slate's own Google account**, with the sheet shared to the
  bot's email as Editor. Key file path also in `.env`. Suggested names:
  `KEYWORD_CHECK_SHEET_ID`, `GOOGLE_SERVICE_ACCOUNT_FILE`.
- One tab per month **the check ran**, named like `Dec 2026`. A November Monthly Run done
  on 3 Dec writes to `Dec 2026`. Create the tab with its header row if missing.
- Rows are **appended**, never overwritten. Two checks in one month = two sets of rows.
- Columns, in order:

  `Checked on | Client | Campus | Keyword | City | AI Overview | Top 2 | Needs revision | Yellow Slate link`

  `Checked on` is the date (YYYY-MM-DD). Client and Campus are blank for a pasted keyword
  that named only a city. City is the Decodo search location used.
- Write all rows of one check in one append call, at the end, so a failed check never
  leaves half a month's rows.
- `gspread` and `google-auth` are installed on the user's machine; confirm on Yellow
  Slate's and list them in setup. No new dependency beyond these.

### When setup is missing

Before buying a single search, check: both `.env` values present, the key file exists,
the sheet opens with it. If not, stop with one plain line naming what is missing (e.g.
"the Keyword Check Sheet is not shared with keyword-bot@….iam.gserviceaccount.com").
Never spend money on searches whose results cannot be saved.

The agent must **not** write `.env` (repo rule). Setup steps go in the skill and README.

## Two ways to run

### 1. In the Monthly Run

During the fetch half (`tools/monthly_report.py::fetch`), for every Reported Keyword it
already collects in `_fetch_one_client` (keyword + Campus `search_location`), also buy the
parsed search, judge it, and write the rows once at the end. The screenshot, the crop
agent, the deck label and the PDF are unchanged.

- Extra cost: one more request per keyword, about $0.19 a month at ~125 keywords
  (`PRICE_PER_REQUEST` = $0.0015; a parsed search without JS may bill lower, so this is
  an upper bound). Counted in the same spend record and under the same `SPEND_CAP`.
- Accepted: the deck label (from the picture) and the sheet (from parsed data) may
  disagree now and then (ADR 0010 saw parsed data report an overview the page did not
  show). The **sheet** is the source of truth for revisions.
- A failed Keyword Check for one keyword is a line in the run summary, not a failed
  Monthly Report. If the sheet setup is missing, the Monthly Run still builds decks and
  says plainly that the sheet was not written.

### 2. On demand: `/keyword-check`

A new skill at `monthly-report/.claude/skills/keyword-check/SKILL.md` that runs a
script (e.g. `python -m tools.keyword_check …`). No agent, no screenshots, no decks.

What the person can give it:

| Input | What is checked |
|---|---|
| nothing | every Client's Reported Keywords, from the latest Monthly Report per Campus (same source and same `search_location` as the Monthly Run) |
| one Client name | that Client's Reported Keywords only |
| one keyword | that keyword (needs a Client or city, as below) |
| a pasted list, one per line | each line is `keyword — Client` or `keyword — city` |

- A line with a Client uses that Client's Campus `search_location`.
- A line with neither: the skill asks **once** in chat for the missing ones, before any
  search is bought.
- The skill prints a short summary: how many checked, how many Need revision, spend, and
  the sheet tab written.

## Code shape (suggested, smallest)

- `ranking/decodo.py`: add `parsed(keyword, geo)` beside `screenshot`. Same CLI, with
  `--parse` and no `--headless`; same `DecodoProblem` / `DecodoMissing` errors; returns
  the parsed dict.
- `tools/keyword_check.py`: pure functions `expected_prefix(keyword)`,
  `clean(url)`, `judge(keyword, parsed) -> row values`; the sheet writer; and a `main`
  for the skill. The Monthly Run imports `judge` and the writer.
- Tests (`monthly-report/tests/`): `judge` against `sample-parsed-response.json` and
  small hand-made dicts covering: no overview → `None shown`; match in source panel;
  match only in answer references; match at organic pos 2 (Yes) and pos 3 (No); other
  `yellowslate.com` article → `(other article)` and No; `http://www.…/?utm=x` cleaning;
  `-delhi` suffix still matches. The sheet writer is tested with a fake, not Google.

## Out of scope

- Any change to the deck, the PDF, the crop agent or the Blog Ranking label.
- Positions beyond "top 2", history charts, emails or alerts about revisions.
- The other changes Yellow Slate asked for. Taken up after this ships.

## Open points (small, decide while building)

1. **A Client with several Campuses named on a pasted line.** Suggest: check from each
   Campus's city, one row per Campus.
2. **A bare city on a pasted line** (`Hyderabad`). Campus `search_location` looks like
   `Hyderabad,Telangana,India`. Check whether Decodo accepts `Hyderabad,India`, or look
   the city up in the existing Campus locations first.
3. **Price of a parsed request.** Confirm the billed rate on Decodo's dashboard after the
   first run and set the spend count to it.

## New ADR to write when building

"The Keyword Check reads parsed results, not the picture". It partly reverses the
2026-12-02 decision (no second parsed search, in `ranking/decodo.py`'s docstring) and
says why: the sheet needs yes/no per keyword on demand, which the picture-reading agent
cannot give cheaply or outside a full run. Update that docstring.
