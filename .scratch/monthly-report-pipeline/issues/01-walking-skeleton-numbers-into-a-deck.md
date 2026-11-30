# 01: Walking skeleton — numbers into a deck

**What to build:** For one Client with one Campus, the run turns a seed Monthly Report
into this month's Monthly Report with the Lead numbers replaced. A person points it at a
folder holding the seed deck, that Client's field map and this month's Master Report
export, and gets back a new `.pptx` they can open in PowerPoint and read. The run prints
one line saying what it did and appends a row to the run log.

No screenshots yet: the images stay as they are in the seed and the run says so.

**Blocked by:** None (can start immediately)

**Status:** done

- [x] The run reads a real seed `.pptx` taken from the October reports and never writes
      to it
- [x] The run reads a Client's field map and uses it to find each value, rather than
      searching the deck for text
- [x] The run reads this month's Master Report export from a local folder
- [x] Total Leads, Qualified Leads and New Leads for the Campus are replaced with this
      month's values in the produced deck
- [x] The produced deck opens in PowerPoint with its layout unchanged from the seed
- [x] The verify step fails the deck when a mapped field still holds the seed's value
- [x] The verify step fails the deck when a number is blank, negative or not a number
- [ ] ~~The verify step fails the deck when Qualified plus New does not equal Total~~
      Dropped: the figures cover different periods and are not meant to add up. ADR 0013.
- [x] A deck that fails a check is kept as a Flagged Report, not deleted
- [x] The run prints one plain-English line naming the Client and any flags
- [x] The run appends one row to the run log: date, clients in, done, flagged, failed,
      note
- [x] Tests drive the whole run against fixed inputs and assert on the produced deck and
      the printed summary
- [x] Tests hand the verify step a deliberately broken deck for each check above and
      assert it complains about the right thing
- [x] No test contacts DataForSEO or the live Yellow Slate site

## Comments

**2026-11-30 — built.** 17 tests, offline, at the two seams the spec confirmed: the whole
run (`monthly-report/tests/test_run.py`) and the checking step
(`monthly-report/tests/test_verify.py`).

The seed fixture is the real Kairos International School Monthly Report, 21 slides. Its
Lead numbers sit in two different kinds of place, which shaped the field map format:

- Total Leads is a table cell (slide 3, shape 67, row 1, column 2), padded with spaces to
  sit centred. The run replaces only the digits and keeps the padding, so the number does
  not jump left.
- Qualified and New are inside a sentence in a text box (slide 3, shape 69, paragraph 2):
  "We have 18 Qualified Lead and 4 New Leads". The field map holds that sentence as a
  template, so the run rewrites the whole line and the checker reads the numbers back out
  of it. A reworded sentence fails to match and is flagged rather than silently skipped.

Checked in real PowerPoint over COM, not only with python-pptx: the produced deck opens
with no repair prompt, 21 slides, same page size, `72` in the right cell.

**Qualified plus New does not equal Total.** The real seed says Total 61, Qualified 18,
New 4. Confirmed with the user that these cover different periods, so that check is
dropped and ADR 0013 records it. `report-rules.md` and spec user story 12 were updated to
match. Which periods they actually cover is now an open question; until it is answered
nothing cross-checks the split, and the 50% movement check (issue 06) becomes the main
guard against a broken export.

**2026-11-30, later — the real Master Report arrived.** The reader was built against an
assumed shape and has been rewritten against the genuine November export for Kairos. It
changed `tools/master_report.py`, `write_master_report` in `tests/conftest.py` and the
field map's campus name; nothing else moved, which was the point of keeping the reader
on its own.

What the real export is: 33 columns, one row per Campus, saved per Client as
`<slug>.csv`. The five the run reads are `School Name` (the Client), `Area` (the Campus
locality, so the field map's campus is now "Financial District" rather than the school's
name), `Total Leads`, `Qualified Leads` and `Total New Leads`. Note `Total New Leads`,
not `FB New Leads`, which is a subset.

**There is no month column, so the folder says the month.** The date range lives only in
the CRM's own filename (`master-report-2026-11-01_2026-11-30.csv`), which is lost the
moment the file is renamed to the Client's slug. Rather than parse a filename the CRM
could change, exports live at:

    master-reports/<YYYY-MM>/<client-slug>.csv

The run builds that path from the month it was asked for, so last month's export sits in
last month's folder and is never read. A Client with no export for that month is skipped
and named, with the full path it looked for, which also goes in the run log. The failure
a person actually makes — forgetting to replace one file among sixty — turns from a deck
full of silently wrong numbers into a loud "skipped".

Demonstrated on the real CLI: with October's and November's exports both present, a
November run produced the deck and a December run produced nothing and said which file
was missing.

The real numbers reached the deck end to end: Total Leads 145, "We have 23 Qualified Lead
and 4 New Leads", checked by rendering slide 3 out of PowerPoint. 145 against 23 + 4 = 27
is the same disagreement ADR 0013 records, now visible in the source data rather than
only in a hand-built deck.

**Beyond the acceptance criteria, deliberately.** Two things the criteria did not ask for
were cheap and are required by the spec elsewhere, so they are in:

- The label beside each mapped field is compared with the field map every run and a
  change is flagged (ADR 0011's guard against a map drifting after someone hand-edits a
  deck).
- A Client whose seed or Master Report is missing is skipped and named rather than
  crashing the run. Issue 08 owns this properly; this is the one-line version so the walking
  skeleton does not die on a missing file.

**Status wording.** The five triage labels have no completion state, so this says `done`.
