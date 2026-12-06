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
