---
name: keyword-check
description: Check whether Yellow Slate's Listing Blog is in Google's AI Overview and top 2 for some or all Reported Keywords, and write the answers to the Keyword Check Sheet. Use when asked to check keywords, see which articles need a revision, or run the keyword check on any day.
---

# keyword-check

A script does the work: `python -m tools.keyword_check`, run from `monthly-report/`. It
buys one parsed Google search per keyword from Decodo, decides AI Overview / Top 2 /
Needs revision by plain rules, and appends the rows to the Keyword Check Sheet. No
agent, no screenshots, no decks. Read `../../../CLAUDE.md` for the limits.

## Steps

1. **Work out what to check** from what the person gave:

   | They gave | Run |
   |---|---|
   | nothing | `python -m tools.keyword_check` (every Client's Reported Keywords, from its latest Monthly Report) |
   | one Client | `python -m tools.keyword_check --client "<name or slug>"` |
   | one keyword, or a list | write the lines to a scratch file, one `keyword — Client` or `keyword — city` per line, then `python -m tools.keyword_check --lines <file>` |

2. **A line with no Client or city:** ask the person **once**, in chat, for all the
   missing ones together, before running anything. The script refuses such a list and
   buys nothing, so never guess one.
3. **Run it once.** It spends real Decodo credit, one request per keyword (about
   $0.0015 each), under the same $2 cap as a Monthly Run.
4. **Pass on what it printed**, plainly: how many were checked, how many need a revision,
   what it spent, and the sheet tab written. Name any keyword it could not check.

## If it says setup is missing

It checks the sheet before buying anything and stops with one line naming what is
missing. Tell the person that line and point them at the setup below. **Never write
`.env` yourself**; a person does.

## Setup (once, by a person at Yellow Slate)

1. In Yellow Slate's own Google account, create a Google Cloud project, enable the
   Google Sheets API, and create a **service account** (a bot login). Download its JSON
   key and keep it **outside this repo** (it is a password for the sheet).
2. Create the Keyword Check Sheet and share it with the bot's email
   (`…@….iam.gserviceaccount.com`) as **Editor**.
3. In `monthly-report/.env`:

   ```
   KEYWORD_CHECK_SHEET_ID=<the id in the sheet's URL, between /d/ and /edit>
   GOOGLE_SERVICE_ACCOUNT_FILE=<path to the JSON key, absolute or relative to .env>
   ```

4. `pip install gspread google-auth`.

## What this skill never does

- Change a Reported Keyword, a deck or the crops file.
- Overwrite rows in the sheet. Every check appends.
- Retry a whole check that hit the cap without saying so first.
