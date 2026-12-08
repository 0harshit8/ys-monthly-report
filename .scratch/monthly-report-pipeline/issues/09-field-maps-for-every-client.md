# 09: A field map for every Client

**What to build:** Every Client gets a field map, so the run can produce their Monthly
Report. Claude reads each Client's existing Monthly Report and writes the map; the run
only ever reads it.

This is deliberately last. Writing sixty maps before the pipeline that consumes them
works would mean rewriting them when the shape changes.

This is the riskiest part of the project. A wrong map repeats silently every month, so
the first Monthly Report produced for each Client is reviewed in full before that
Client's map is trusted.

**Blocked by:** 08

**Status:** ready-for-human

- [x] A field map exists for every Client with a seed Monthly Report
- [x] Each map was written by Claude reading that Client's own deck, not copied from
      another Client — drafted from that deck by a script and checked against it
      (ADR 0020), which is a change to how this box was meant; see the comment
- [x] Each map names, for every value the run replaces, which slide and which shape
      holds it, and the label that sits beside it — a figure in a table cell by the
      label in the next cell, a figure in a sentence by the whole sentence; see the
      comment, because "label" is only half of how this ended up working
- [x] The run checks that each mapped field still sits beside the label it sat beside
      last month, and flags that Monthly Report when it does not — and refuses the
      field outright when a sentence no longer reads as its template
- [ ] The first Monthly Report produced for each Client is reviewed in full by a person,
      and that review is recorded — the place to record it and the flag that demands it
      are in; the reading itself waits on a real month being run
- [x] A Client whose deck does not fit the expected shape is recorded as needing a
      person, rather than being given a guessed map
- [x] Adding a Client later needs only one Claude pass over their existing deck, with no
      change to the run
- [x] Tests confirm the run refuses to produce a Monthly Report for a Client with no
      field map, and names it in the summary

## Comments

**2026-12-06, the seed Monthly Reports are on disk.** 78 real decks, extracted from the
two archives the team exported from Drive, renamed to slugs and sorted by the month each
sat in: `monthly-report/seeds/2026-09/` (39 Clients), `2026-10/` (35) and `2026-11/` (3).
539 MB, gitignored, with a README beside them saying where they came from and how the
slugs were made. CGR Academy's Quarterly Report is parked in
`seeds/not-a-monthly-report/`: out of scope, and its slug would have collided.

This is the input this ticket needs. The slug is the file name and also the field map's
name; the Client's real name still has to come from the map and match the `School Name`
column of that Client's Master Report, because several decks were named short by hand
(`manchester`, `suchitra`, `akshara`, `sagebrook`, `acumen`, `knowledgeum`, `tsus`).

**The one field map that exists does not fit either real Kairos deck.** The committed
`kairos-international-school.json` was written against
`tests/fixtures/seeds/kairos-international-school.pptx`, which is 21 slides. It is
byte-identical to a copy in `D:/Agentic Workflows/N8N Automations/Yellow Slate Deck
Automation/`, and it is **not** the September or the October Kairos report: both of those
are 20 slides, with no `Interview: 1` slide, and different figures (Qualified 29, 28
blogs in October against the fixture's 18 and 26). Checked field by field against both:
`total_leads` reads (96 in September, 116 in October) and the other eleven mapped fields
fail — the ranking slides sit one slide earlier, shape ids differ throughout, and there is
no slide 21 at all. So a real run would skip Kairos and name it, which is the designed
behaviour, but issue 01's box "the run reads a real seed `.pptx` taken from the October
reports" is not true of the fixture that shipped.

**Campus Blocks are not uniform, even inside one Client.** Global Edge School's October
report is 47 slides across four Campuses — Kokapet, KPHB/Kukatpally, Vasanthnagar,
Madhapur — and Vasanthnagar has **no Lead Generation slide at all**: it goes straight from
its title slide to Visibility. `GLOSSARY.md` says a Campus Block's "shape is fixed; only
the number of Placement slides inside it varies". That is wrong against the real deck, and
a map writer that assumes a Lead slide per Campus will either guess or fail. Each of these
four blocks carries one Blog Ranking slide and three Placement slides, where Kairos
carries seven and three.

**2026-12-08, forty-five field maps, and the decks were not what ADR 0011 assumed.**
45 Clients, not 78: the three month folders hold 78 decks but only 45 distinct Clients,
31 of them in both September and October. Each map was read from that Client's **newest**
deck — 35 from October, 3 from November, 7 from September only — and each file's
`read_from` says which.

**The decks are far more regular than ADR 0011 thought, and that changed how this was
done.** ADR 0011 says a script cannot work out which shape holds which value, and it was
written before anybody had the real decks. They were all made from one Google Slides
template, and the three things a field map points at are marked in the file itself: a
Lead slide is a table whose header says `No:of Leads` (all 76 of them, no second
spelling); a Blog Ranking slide is two left arrows over one picture (the line beside them
is worded twelve different ways and none of them identifies it); a Placement slide is a
picture beside exactly one Yellow Slate link, which is what tells it from the blog-list
and competitor-list slides that carry the same links and no picture.

So `tools/draft_field_map.py` drafts and Claude checks, which is ADR 0020. The evidence
that this is sound, rather than convenient: the drafter reproduces the hand-written
Global Edge School field map **entry for entry** — 26 entries, four Campus Blocks, 47
slides, including the Campus Block with no Lead slide at all — and
`tests/test_draft_field_map.py` is that comparison, run against the committed fixture
deck, which is byte-identical to the real October one. Every slide, shape id, table cell,
template, link cell, picture and arrow pair in all 45 drafts was then read back out of
its own real deck with `tools/deck.py`, and all of it resolved but four slides the
drafter had already named itself.

**Three decks are recorded as needing a person rather than given a guessed map.** All
three for the same reason: their Campus Blocks name different schools, and one field map
carries one Client name, which is what the Master Report is looked up by.

- `aachi-global-school` — "Aachi Global School" twice and "Aachi Universal School" once.
- `gitanjali-school` — five schools (Vedika, Devakul, Devashray, Devshala, Senior &
  Primary), so the name they share is the letter G.
- `sanskriti-pre-schools` — 249 slides, two school names, and its seventeen Campuses
  each appear twice, once for Leads and rankings and again later for Placements, spelt
  differently in the two places (Moula ali / Moula Ali, Mathrusreenagar /
  Marthusreenagar, Chanda Nagar / Chandanagar, Vanastalipuram / Vanasthalipuram). A
  draft of it is 32 Campus Blocks, which is not what this deck is.

A map may now say `needs_a_person` with the reason instead of describing a deck. The run
skips that Client and prints the reason, which is tested.

**The seeds are the roster now, not the field maps.** Issue 08 left this honestly open:
"the field maps in `context/field-maps/` *are* the list of Clients: nothing else in the
repo says who they are… until issue 09 lands a Client without a field map is not skipped,
it is unseen." It is seen now. `_field_maps_to_run` takes the seeds as well and lists the
union, so a Client whose deck is on disk with no map is skipped by slug with the file to
write, and a map with no seed beside it still says so — that is how a run pointed at the
wrong month's folder complains rather than falling quiet.

**`reviewed` is how the first-report review gets recorded.** Null in all 45. The run
flags every deck built from a map nobody has checked, saying the report must be read in
full and the field map's `reviewed` filled in once it has. That is the only guard there
is: the run trusts the map, so nothing downstream can catch a confidently wrong one.
The reading itself has not happened, because no real month has been run — that box is
left unticked on purpose.

**The label cross-check the ticket asks for was already there.** `verify._check_label`
compares the label beside every mapped field against the map each month and flags the
deck when it has moved; every one of the 42 maps carries `label` and `label_cell` for its
Total Leads cell. The Leads sentence has no label beside it — its template is the guard,
and a reworded sentence stops parsing and flags.

**Three values are in no deck, and the two that matter fail loudly.** `campus` has to
match the export's `Area` column, `yellowslate_slug` is the slug in a Campus's
`/school/<city>/<slug>` link, and `search_location` is the city Decodo searches from. A
wrong `campus` costs that block its numbers and flags the deck by that Campus's name; a
wrong `yellowslate_slug` costs it its picture and flags the deck. Neither can write a
wrong number, so both are taken from the deck as best it says: the Campus title slide
where there is one, and that Campus's own `/search?q=<locality>` Placement URL where
there is not. 16 of the 45 have neither and carry `campus: null`. A wrong
`search_location` would buy a screenshot of the wrong city's results and say nothing, so
it is only ever read from a `/schools/<city>` link the deck itself carries.

**The one Client there is real data for came out right.** Kairos is the only Client with
a genuine CRM export on disk and the only Campus whose live Yellow Slate slug anybody has
confirmed. Its drafted map reads `campus: "Financial District"`, which is exactly the
`Area` in `tests/fixtures/master-reports/kairos-international-school.csv`, and
`yellowslate_slug: "kairos-international-school-financial-district"`, which is exactly
the `KAIROS_SLUG` the browser work confirmed off the live listing. Both were read from
the same `/search?q=financial-district` link. One Client is one Client, and it is the only
check of those two rules that exists.

**Six Blog Ranking slides carry no label in brackets** — the line reads "Blog ranking for
keyword: X" and stops — across five Clients. Their maps hold the keyword and no label,
so the picture is still replaced and the keyword still read, and `verify` now says so
plainly rather than complaining that the label reads `None`. **Four slides carry three
arrows**, one added by hand on top of the template's pair; the two mapped are the pair
drawn before the picture, where every other ranking slide in that deck puts them, and the
deck is flagged every month until a person removes the third. Both of those stand until
somebody edits the deck, which is the point: the flag is the record.

**The Kairos field map moved.** It was written against the 21-slide
`tests/fixtures/seeds/kairos-international-school.pptx` and fits neither real Kairos deck,
as the note above found. It now lives in `tests/fixtures/field-maps/` beside the deck it
describes, which is where the Global Edge fixture map already was, and
`context/field-maps/kairos-international-school.json` is the real one read from the real
October deck — 20 slides, eight Blog Ranking slides including the videos one, three
Placement slides. Issue 01's box about the fixture being a real October deck is still not
true of the Kairos fixture; it is true of the Global Edge one.

**All 45 driven through a real build, on the real decks.** A synthesised Master Report
per Client — the real export's own 33 columns, a different figure for every Campus Block
so a block filled from the wrong row shows up as the wrong number — and no network, so
the Ranking and Placement Screenshots were not fetched and every one of those slides was
flagged for it. The summary read:

```
45 Clients in, 0 done, 42 flagged, 3 skipped, 0 already done.
```

Then each produced deck was read back. Of the 39 Campus Blocks whose map names a Campus,
**every one carried this month's figure, and none carried another Campus's**. The 13
whose `campus` is null kept the seed's figures and were flagged by name, which is the
designed behaviour and the reason a wrong Campus name cannot put a wrong number in a
report. The three skipped Clients were the three `needs_a_person` ones, each printing its
own reason.

Nothing in that run is evidence about the pictures: no screenshot was bought or taken, so
the Blog Ranking and Placement halves of all 42 maps are proven only by reading them back
out of the deck, not by a slide being replaced.

**Not covered, and the honest bits.**

- Nobody has checked a single one of these 45 maps against a real Master Report or
  against yellowslate.com, because this repo has neither: there is one CRM export on
  disk, the Kairos test fixture. Every Client name, Campus name and Yellow Slate slug in
  all 45 files is the deck's own word or a reading of its links.
- 13 Client names are the deck's own abbreviation — AIV, CGR, NCFE, TWS, TSUS, Epistemo,
  Aachi, Sanskriti Global, Horizon experiential and others. The deck's Lead table column
  is headed `School Name`, the same as the export's, which is the reason to believe them,
  and it is not proof.
- `search_location` is `null` for two of the 42: `the-peepal-grove-school`, whose links
  name five cities because it is a boarding school, and one Campus Block of
  `national-centre-for-excellence`. Those Campuses get no Ranking Screenshots until a
  person fills it in, and the run says so by name.
- Four Clients have no Lead Generation section at all — `lexicon-school`,
  `sunbeam-school`, `the-infinity-school`, `the-peepal-grove-school` — so the run
  replaces no numbers for them, only pictures. They still need a Master Report export on
  disk or the run skips them, which is issue 08's rule and reads oddly here.
- Half the decks changed shape between September and October while people were editing
  them by hand: 15 of the 31 that appear in both months gained or lost slides, so a map
  read from October need not fit that Client's September deck. `--seeds` has to point at
  the month a map was read from, and the three month folders as they stand mean three
  runs or one assembled folder. Once the run produces a Client's deck the shape stops
  moving, because next month's seed is this month's output.
- The drafter is a second place that knows what a Monthly Report looks like, beside
  `tools/deck.py` and `context/report-rules.md`. If the template the decks are made from
  moves, `--draft` finds fewer slides and says nothing. The 45 maps on disk and the
  Global Edge comparison test are what would notice.
- `gitanjali-school` would have needed a field map template that prints one value twice
  ("Out of the 16 leads, 11 have been qualified… for all 16 leads"), which `deck.py`
  refuses by design. It is a `needs_a_person` deck for a different reason anyway, so
  nothing was changed to allow it, and no map on disk needs it.

**2026-12-08, what the spec review changed.** A second pass over the diff against this
ticket found four things. Three were real and are fixed; the fourth was a misreading
worth writing down, because the ticket's own wording invited it.

- **Box 4 is not 54% done, but "label" was the wrong word for it.** The review counted
  52 of 96 mapped Lead fields carrying a `label` and read the other 44 as unchecked.
  They are checked, by a stronger thing: a figure in a sentence is held as a template,
  and `deck._read_template` refuses the field if any word around the figure has moved,
  which `verify._check_field` turns into a flag. Every table-cell field on disk carries
  a label (52 of 52) and every other field is a template (44 of 44), so the coverage is
  whole. What a label genuinely cannot do is tell one Campus's table from another: all
  52 of them read `No:of Leads`. The boxes and `context/field-maps/README.md` now say
  which anchor holds which field instead of implying one mechanism.

- **A Campus Block with nothing to write: I wrote the flag, the suite rejected it, and
  the suite was right.** The review's reasoning was sound — every field a map names is
  checked against the row the map names, so a block pointed at another Campus's slides
  agrees with itself, and the giveaway would be the block left holding nothing. So I
  added a flag for a block that maps no figure while its Master Report row carries
  them, and two tests. The full suite then failed
  `test_a_campus_block_with_no_lead_slide_costs_nothing`, whose docstring already
  settled this case: Global Edge's Vasanthnagar block has no Lead Generation slide, the
  real export has a row for it, and "the deck decides what a Campus Block holds and the
  run adds nothing, so a block with no Lead slide is not a gap to fill or a thing to
  complain about". Nine of the 45 maps have such a block. The flag would have fired on
  correct Clients every month, which is the kind of flag nobody reads. Reverted, both
  tests deleted.

  What makes the two cases indistinguishable at checking time is that the block holds
  nothing either way. They are distinguishable at drafting time, and already are: if
  `draft_field_map` finds a Leads table in a block and cannot template it, it hands that
  back as `to_check`; if it finds no table, the block has none. So the missed-table half
  of the review's worry is covered where the information exists, and the
  wrong-Campus half is not covered anywhere — see the addition to the not-covered list
  below.

- **`--client X` naming a Client with a seed and no field map exited 0.** My own
  regression, from making the seeds the roster: before that it raised `UnknownClient`
  and exited 2. A run of forty-five that skips three still did its job, but `--client`
  names one Client and has nothing else to do, so the skip is the whole result.
  `main` now returns 2 when the named Client was skipped. Tested.

- **A `~$...pptx` lock file in `seeds/` became a Client.** PowerPoint leaves one beside
  any deck somebody has open, and `seeds/` holds real Monthly Reports that people do
  open, so every run during a review would have invented a slug in its summary. One
  line in `_field_maps_to_run`, and a test.

- **Every map's `covers` line overstated the work.** It ended "the run replaces only the
  three Lead figures a Master Report carries", which reads as all three every time. Of
  the 52 Campus Blocks with Lead fields, 18 hold three, 26 hold two and 8 hold only
  `total_leads`. The drafter and all 42 files now say the run replaces only the figures
  that deck prints.

Add to the not-covered list above: a Campus Block pointed at the wrong Campus's slides
is still a silent wrong number, whether or not it carries a Leads table. Nothing in a map
references the Campus title slide, so there is no second opinion about which block is
whose. No map on disk looks like that — no duplicate Campus names and no two blocks
sharing a shape — but the only thing that would catch it is the first-report review,
which is the box still open. The review also did not open a single `.pptx`, so its
agreement that the 45 maps match their decks rests on the read-back recorded above, not
on an independent reading.
