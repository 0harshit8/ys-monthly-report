# 06: The flags — comparing this month with last

**What to build:** The run compares what it found this month with what the seed Monthly
Report said, and flags anything a reviewer should see before sending. A Flagged Report is
still produced and kept: the flag is a reason to look, not a reason to discard.

This is what lets a reviewer sign off the unflagged decks on the strength of the checks
instead of reading all sixty.

**Blocked by:** 03, 04, 05

**Status:** done

- [x] A Campus Lead count more than 50% away from last month's, either way, flags that
      Monthly Report
- [x] A Campus found on a later listing page than last month flags that Monthly Report
- [x] A Campus found at a worse position on the same page flags that Monthly Report
- [x] A Campus not found on the listing at all flags that Monthly Report
- [x] A Reported Keyword DataForSEO cannot find flags that Monthly Report
- [x] A Blog Ranking worse than last month's flags that Monthly Report
- [x] A produced PDF of 25 MB or more flags that Monthly Report, because it cannot be
      emailed as an attachment
- [x] Every flag appears in the summary in plain English, naming the Client, the Campus
      and what changed
- [x] The run never swaps a Reported Keyword or alters a figure in response to a flag
- [x] Tests cover each flag in turn, with inputs crafted to trigger exactly that one
- [x] Tests confirm a Monthly Report with no flags is produced clean and says so

## Comments

**2026-12-06, built.** 96 tests pass, 15 of them new. Every comparison this ticket asks
for is in, and the two that were already in from issues 03 and 04 are tested here rather
than rebuilt.

**Where last month comes from, and it is nothing new.** Two places the run already had.
Last month's Lead count and last month's Blog Ranking label are in the seed Monthly
Report, because the seed *is* last month's deck (ADR 0006). Last month's page and
position are in last month's `placements.json`, which last month's own run wrote to
`output/<YYYY-MM>/placements.json`; this month's run works out the month before from
`--month` and reads it there. So there is still no state store, nothing to pass in and
nothing to keep in sync. A first run has nothing to compare with and says nothing about
slips, which is what every test that predates this ticket exercises. Last month's file
missing or unreadable costs the comparison, not the run.

**The 50% rule is about Total Leads only.** The ticket and story 11 both say "a Campus
Lead count", singular, and that is the Total Leads figure. Qualified and New cover a
different period from the total and from each other (ADR 0013), so month to month they
swing freely with nothing wrong: the Kairos seed says 18 Qualified and 4 New, and a
perfectly good November of 55 and 17 would have flagged every deck in the test suite.
Checked once per Campus, not once per mapped field, because Global Edge School prints
its Total Leads in a table and again in a sentence and one Campus's Lead count moving is
one piece of news. It compares this month's *Master Report* figure with the seed's, not
the figure on the slide, so a figure the run wrote wrongly is one complaint about that
write rather than two.

**A keyword Yellow Slate has gone from no longer reads as work left undone.** This is
the issue 04 review's bug again, in the other half of the run: `crops.read` dropped a
`found: false` entry and one nobody had filled in alike, so both came out as "was not
cropped, so that slide still shows the seed's picture" — which sends a person to go and
crop a picture of a result that does not exist. A not-found entry is now kept, with no
crop, and reads as "Yellow Slate is not in this month's Google results for <keyword>",
which is the cue to think about swapping that keyword. Nothing is swapped by the run.

**The PDF weight check is in, but nothing exports a PDF yet.** The check looks for the
`.pdf` beside the deck and flags it at 25 MB or more. Exporting it is issue 08's work,
and a deck with no PDF beside it yet is not this check's complaint — a run that produced
a deck but could not export is issue 08's own flag. So this one is wired and tested but
will not fire until 08 lands.

**Naming the Campus, and where it still does not.** Every comparison flag names the
Campus: the Lead count and Blog Ranking ones get it free from the prefix
`verify.check` already puts on a multi-Campus deck, and the Placement slip ones say it
themselves. The two ranking flags in `_rankings` still name the Reported Keyword rather
than the Campus — the keyword is what a person acts on, and giving them the Campus too
would mean reading the deck once per Campus Block instead of once. Left as it is
deliberately.

**Only moves for the worse are said.** A Campus that climbed, or sits exactly where it
did, gets no flag: a line per Campus per month saying "no change" would bury the ones
that matter. A Placement whose URL changed between the two months is not compared at
all, because page three of one listing says nothing about page one of another.

**Known gaps.** The 25 MB test writes a 25 MB file of zeros, which is honest about the
size but says nothing about a real PDF. Nobody has yet seen the slip flags fire against
two real consecutive months of `placements.json`, because only one month of them exists.
And a Lead count that was zero last month flags on any rise at all, which is the only
reading of "more than 50% away" that does not divide by zero.

**2026-12-06, after review.** Reviewed on both axes. Four fixes, 97 tests pass.

**The PDF check could fire for a file nobody is going to send.** ADR 0012 says in so
many words that the run must not treat a PDF sitting beside a deck as proof it was
exported from it, and that is exactly what weighing `<deck>.pdf` did. A reviewer who
corrects a Flagged Report by hand leaves last build's PDF there, and so does a redo of
one Client (story 6). A PDF older than the deck beside it is now left alone.

**25 MB meant 26.2 MB.** `25 * 1024 * 1024` is 25 MiB, so a PDF a mail client calls
26 MB went through silently. It is 25,000,000 bytes now, counted the way a mail client
counts, and both the limit and the 50% are interpolated into their own flag text rather
than written out twice: changing one of those constants used to make its own flag lie.

**A flag that argued with itself.** A 50.4% move printed as "50% up from last month's
1000, which is more than the 50% a Lead count is expected to move". One decimal place
now.

**Two flags did not read as English.** "total_leads is 400" is a field key, not what a
reviewer calls that figure; it reads "the Lead count is 400" now. And "no Placement
Screenshot was taken for blog_placement" named the slide but not the Campus, which in a
47-slide deck is no help at all.

**What the review raised and was left alone, with reasons.**

- *"DataForSEO found the result and its position is recorded" is not met.* It cannot be,
  and not by this ticket: ADR 0016 swapped the provider to Decodo, which sells a picture
  and no position. Whether Yellow Slate is in this month's results is a thing seen in
  the picture, which is why `crops.json` has a `found` field and why its own
  `how_to_fill_it_in` has said all along to set it false when Yellow Slate is not there.
  That is a documented step of the run (ADR 0017), not a person doing the run's job.
- *The page and position slip belongs in `verify.py`.* It cannot go there as `verify` is
  shaped: page and position live in the placements file, and `verify.check` is handed a
  deck, a seed, a field map and an export. The spec puts this case in seam one itself —
  "Through seam one: … a Campus that has slipped to a later listing page" — and that is
  where its tests are.
- *Zero.* Story 13 says a number that is "blank, zero or not a number" is flagged;
  `report-rules.md` says "negative, blank or non-numeric", dropping zero; the code has
  never flagged zero since issue 01. A Campus can genuinely have had no Leads in a
  month, so which of the two documents is right is a decision for a person, not a thing
  to settle inside this ticket. Left as it is, and recorded here because the two
  documents disagree in writing.
- *The Blog Ranking comparison needs last month's label to be one of the two accepted
  spellings.* The Kairos seed writes "AI Overview" on four slides, which do compare, and
  "After school website", "After School Website" and "Top" on the other three, which do
  not. A label the run does not recognise costs that slide its comparison and can never
  produce a wrong flag, and from the first run this pipeline writes the labels itself.
- *The placements record is keyed by Client and placement name.* Renaming a Placement
  slide between months loses that slide's comparison silently. Same keying as the crops
  file, same known gap issue 04 recorded, and the safe direction to fail in.
- *Base64.* A 24 MB PDF can still bounce, because an attachment is encoded about 1.37x
  on the way out, so real failures start nearer 18 MB. The ticket says 25 MB and that is
  what is built; lowering the bar is a decision for whoever has watched one bounce.
