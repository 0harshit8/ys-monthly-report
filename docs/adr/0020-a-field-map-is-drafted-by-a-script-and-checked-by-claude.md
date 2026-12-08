# 20. A field map is drafted by a script and checked by Claude

Date: 2026-12-08

## Status

Accepted. Sharpens ADR 0011 rather than replacing it.

## Context

ADR 0011 says a script cannot work out which shape on which slide holds which value,
because a Monthly Report is hand-made, so Claude reads each deck and writes the map. That
was decided before anybody had the real decks. Issue 09 put all 78 of them on disk, and
the assumption turned out to be half wrong.

The decks are hand-edited, but they were all made from one Google Slides template, and
the parts a field map points at are marked in the file itself:

- A Lead Generation slide is a table whose header row says `No:of Leads`. All 76 of them
  say exactly that, with no second spelling anywhere.
- A Blog Ranking slide is two left-pointing arrows over one picture. The line beside them
  is worded twelve different ways — "Blog Ranking", "Video Ranking", "Blog and Videos
  Ranking", "videos Ranking top on Youtube" — and every one of them is a picture the run
  has to replace, so the wording is not what identifies the slide.
- A Placement slide is a picture beside exactly one Yellow Slate link. The slides listing
  this month's blogs, or the competitors a Campus was placed among, carry the same kind
  of link and no picture, which is what tells them apart.

Written as `tools/draft_field_map.py`, those three rules reproduced the hand-written
Global Edge School field map **entry for entry** — 26 entries, four Campus Blocks, 47
slides, including the Campus Block that has no Lead slide at all. Read back against the
real decks, every slide, shape id, table cell, template, link cell, picture and arrow
pair in all 45 drafts resolved, with four exceptions it had already named itself.

What the decks do not carry is the Campus name as the Master Report spells it, the
Campus's Yellow Slate slug, and the city to search a keyword from. Nor do they say which
figure in "Out of 5, 1 lead is qualified & 5 Lead is in New lead status" is which, in
every deck: the wording differs per Campus, and that is the one place a script being
confidently wrong writes a wrong number into a real school's report.

## Decision

A script drafts, Claude checks, a person signs off.

`tools/draft_field_map.py --draft` prints a candidate field map and a `to_check` list
naming everything it could not read out of the deck. It never writes into
`context/field-maps/`. The `field-map` agent reads the draft against the deck —
`--show` prints every slide and shape for that — settles each `to_check` item, and saves
the result. The map's `reviewed` stays null until a person has read the first Monthly
Report built from it in full, and the run flags every deck built from a null one.

Where a draft would have to guess, it refuses and says so. A Leads sentence whose figures
the words do not name is handed back rather than templated. A deck that does not fit the
shape a field map has gets `needs_a_person` and the reason, and the run skips that Client.

## Consequences

ADR 0011's claim that a script cannot do this was too strong, and its reasoning survives
anyway: the understanding is still one-off, the run is still a plain script reading a
frozen map, and a person still checks the first report. What changed is that the one-off
pass is now a draft to check rather than a map to write, which is the difference between
reading 45 decks and reading 45 drafts against 45 decks.

Adding Client 46 is one command and one check, so ADR 0011's "the cost of a new Client
stays near zero" is more true than it was.

The risk moves rather than disappearing. A reviewer checking a draft that is right 45
times in a row will stop reading it on the 46th, and the draft is wrong in exactly the
cases that matter least often: an odd Leads sentence, a deck with an extra arrow, a
Campus whose name is not in the file. Three things hold that line, and all three are
code, not diligence: the draft names its own uncertainties rather than filling them in,
the two values it cannot read fail loudly when wrong (a wrong Campus name costs that
block its numbers and flags the deck; a wrong Yellow Slate slug costs it its picture and
flags the deck), and the one value that would fail silently — the search location — is
only ever taken from a link the deck itself carries.

The script is a second place that knows what a Monthly Report looks like, beside
`tools/deck.py` which reads the maps and `context/report-rules.md` which says what a
finished one must be. A change to the template the decks are made from means a change
here too, and nothing tells you: `--draft` would quietly find fewer slides. The 45 maps
on disk are the regression test for that, since re-drafting them should produce what is
already there.
