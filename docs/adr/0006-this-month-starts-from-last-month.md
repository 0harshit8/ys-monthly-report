# This month's report starts from the previous report

Yellow Slate does not re-choose what to report on each month. An existing Monthly Report
for that Client is the input — whichever month is to hand, not strictly last month. Its
Reported Keywords are searched again for this month's Blog Ranking, and each Placement
slide reuses the same Yellow Slate URL, re-checked to see where the Campus now appears on
that page. A keyword is only replaced when someone decides it has to be.

## Consequences

- An existing Monthly Report is a pipeline input, not just last month's output. Every
  Client needs one before the first Monthly Run. The October reports serve as that seed.
- Carry-over is per Campus state the pipeline must store and version, so a run can be
  re-done and so a human can see what changed between two months.
- Mistakes are sticky. A wrong keyword or a dead Placement URL repeats every month until
  a person changes it, and nothing in the data will complain.
- Changing a Reported Keyword stays a human decision, so the pipeline never swaps a
  keyword on its own.
- Nothing stops a Placement or a Blog Ranking from getting worse month to month. The
  report shows whatever the page and the search now show, unless a human swaps the
  keyword first.
- A Campus that has slipped to a later page of a Yellow Slate listing is screenshotted
  where it now is, page four and all. The Monthly Report tells the truth, and the run
  still flags the slip so a person sees it before sending and can swap the keyword if
  they want to. Verified on 2026-11-29: Global Edge School was fourth on the Hyderabad
  listing in the October report and is no longer on page one.

## The Keyword Sheet is not an input

<https://docs.google.com/spreadsheets/d/1PQFSorhlTuMJ0HffXLM_5dX1dwgjofHEzOTXtE_odqg/edit>

This hand-kept sheet exists so a person can see which keywords Yellow Slate watches and
pick a replacement when one is dropped. Nothing in it feeds the Monthly Run. Blog
Rankings come from DataForSEO (ADR 0002), not from the sheet, which is why the sheet has
no column for some months in which reports were nevertheless produced.
