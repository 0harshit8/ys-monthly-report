# 05: A Client with several Campuses

**What to build:** A Client whose Monthly Report repeats its structure once per Campus
gets every Campus Block filled, each from its own row of the Master Report. Global Edge
School is the worked example: 47 slides across several Campuses.

The seed deck decides how many Campus Blocks there are and how many Placement slides sit
inside each. The run adds and removes nothing.

**Blocked by:** 01

**Status:** ready-for-human

- [x] The run finds every Campus Block in the seed deck and the Campus each one belongs
      to
- [x] Each Campus Block is filled from that Campus's own row of the Master Report, never
      from another Campus's
- [x] The number of Campus Blocks and Placement slides in the produced deck matches the
      seed exactly
- [x] A Campus present in the deck but missing from the Master Report flags that Monthly
      Report rather than being filled with anything
- [x] A Campus present in the Master Report but absent from the deck is reported in the
      summary, and no slide is added for it
- [ ] Tests use a real multi-Campus seed deck from the October reports
- [x] Tests assert that two Campuses in one deck get different numbers, so a mix-up
      would fail

## Comments

**2026-12-06, built on branch `multiple-campuses-per-client`.** Six tests added through
seam one, 79 pass. Every box but one is ticked; the unticked one needs a file this repo
does not have.

**Most of it was already there.** The run walked `field_map["campuses"]` everywhere
before this ticket, and each Campus Block already took its numbers from
`master_report.read_campus(export, client, campus)` — that Campus's own row. The deck is
a copy of the seed and no code adds or removes a slide, so the Campus Block and Placement
slide counts could not drift. What was missing was two cases, one booby trap, and any
test that would notice a mix-up.

**A Campus with no row used to cost the whole Client.** `read_campus` raising skipped the
Monthly Report and deleted the deck, so one branch missing from the export lost the
Campuses that were fine. There is now a `CampusMissing` under `MasterReportProblem`: an
export that cannot be read still skips the Client, while a Campus with no row is written
nothing at all, keeps the seed's numbers, and is flagged by name. Nothing is borrowed
from the Campus above it, which is what "rather than being filled with anything" rules
out.

**A Campus in the export with no Campus Block is now news.** `master_report.campuses`
reads which Campuses the CRM thinks a Client has, and the summary line carries an
`Also:` note per Campus the deck does not report on. A note, not a flag: the deck's shape
is a human decision (ADR 0006), so the run adds no slide and does not send anyone to
read 47 slides over it.

**Flags say which Campus they belong to**, but only when there is more than one.
"total_leads is blank" sends a reviewer nowhere in a 47-slide deck.

**The booby trap issue 04 left.** The crops file, the placements file and the saved
screenshot paths are all keyed by Client plus slide name, so two Campuses sharing a
placement name would have put one Campus's picture on the other's slide, silently. Rather
than re-keying three file formats and the crop agent's brief by Campus, a repeated name
is now refused: the run skips that Client and says which name repeated, in both halves.
The `field-map` agent's brief and the field maps README now state the rule. The cost is
that field maps must name slides per Campus (`blog_placement_gachibowli`); the gain is
that the mistake cannot reach a Client at all.

**The seed deck fixture is derived, not Global Edge's.** The one box left unticked.
Global Edge School's October report is not in this repo and is not on this machine, so
`two_campus_seed` builds the two-Campus deck out of the genuine Kairos October report
with all 21 of its slides duplicated at the `.pptx` zip level: real slides, real shapes,
real pictures, a Campus Block and its Placement slides twice over, 42 slides. The field
map for it is the real one plus a copy pointing 21 slides on. Drop
`global-edge-school.pptx` into `tests/fixtures/seeds/` and the same tests can point at
it. python-pptx cannot copy a slide, which is why the fixture goes through the zip.

**Not covered.** No test runs a Client with three or more Campuses, and none mixes
several Clients of different Campus counts in one run — that is issue 08's ground. The
two Campus Blocks in the fixture carry the same Placement URLs, because they are copies
of one block, so nothing asserts that two Campuses on different city listings are each
fetched from their own URL; the slug is asserted per Campus.

**2026-12-06, after review.** Reviewed on both axes. Seven fixes, one test added, 80
pass.

**The report rules and the code disagreed.** `context/report-rules.md` said "Nothing is
carried over", and a Campus Block whose Campus has no row now keeps the seed's figures.
That is what this ticket asked for, so the rule was amended rather than the code: it
names the one place a number may be carried over, and says the deck is flagged and read
in full.

**The note lied in the case that matters.** It said "this deck has no Campus Block for",
when what the run knows is that the *field map* has none. A map short one Campus Block
would have shipped that block with last month's numbers while the summary said nothing
was reported for it. The note now names the field map, so the same line reads as either
"the deck has no block" or "the map may be short one", which is what a person has to
decide. The run still does not read the deck to enumerate Campus Blocks: the field map is
the authority on that (ADR 0011), and recognising a Campus Block in a `.pptx` is the
thing field maps exist to avoid. Map completeness is issue 09's ground, and the spec
already requires the first Monthly Report per Client to be reviewed in full.

**A skipped Client printed a note about its own numbers.** `result.notes` was set before
the writing, so a Client skipped by a field map problem still said "skipped, … Also: the
Master Report also has …". The notes are now read off a deck that exists.

**A field map entry with no `name` would have aborted a run of sixty.** The clash check
indexed `entry["name"]` outside any guard. It reads with `.get` now, and two nameless
slides count as a clash, which they are: they would be looked up as each other.

**Three new rules recorded where they belong.** The naming rule is ADR 0019, not just
agent prose. `master_report.campuses` was re-parsing the CSV with the column and
empty-rows checks dropped, so a mis-columned export came back as "no Campuses" instead
of raising; both readers now go through one `_rows`. And the three parameters added to
the test helpers that no caller used are gone.

**One more test.** The crops file is keyed by Client and slide name across Campuses,
which is the one place a mix-up could still happen, and only the Placement half was
covered. The second Campus Block's seven Blog Ranking slides are now given the other
label, and each Campus Block has to come out reading its own. Checked by breaking the
lookup on purpose: the test fails.

**Still not covered.** Seam two gained no test: `verify.check` only grew a Campus prefix
and a split-out helper. Both Campus Blocks in the fixture are copies of one block, so
they carry the same Placement URLs and keywords, and nothing proves two Campuses on
different city listings are each fetched from their own URL. No run mixes several Clients
of different Campus counts, which is issue 08's. And the two-Campus fixture has not been
opened in real PowerPoint — python-pptx reads it, and the suite never needs more.
