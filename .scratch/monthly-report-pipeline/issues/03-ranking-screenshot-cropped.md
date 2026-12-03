# 03: Ranking Screenshot, cropped at the Yellow Slate result

**What to build:** The Blog Ranking slide gets a real Google results screenshot for this
month, cropped the way a person crops it by hand. The Blog Ranking text on the same slide
says how Yellow Slate appears for that keyword: `( AI Overview )` or
`( After School's Website )`. It is a label, not a number.

There are two slide kinds and they are cropped differently. Neither is cropped by a rule:
Claude looks at the picture and decides, which is what makes them one step (ADR 0017).

The Reported Keyword comes from the seed deck and is never changed by the run.

**Blocked by:** 01, 02

**Status:** ready-for-human

- [x] The Reported Keyword is read out of the seed Monthly Report
- [x] One Decodo request per Reported Keyword, geo set to the Campus's city (ADR 0016).
      A screenshot only, not parsed: the CLI's `--parse` and `--headless png` are
      separate flags and so two paid requests, and nothing in this ticket reads a
      position or an `ai_overviews` field. No rectangles are requested, because nothing
      crops by coordinates
- [x] The screenshot for that same task is fetched and downloaded during the run, never
      linked to
- [x] Claude looks at the screenshot and returns the crop and the label in one pass
      (ADR 0017). One step, both slide kinds, no branch to choose between them, no OCR
      and no address lines. The label comes from the same look, so nothing reads the
      response's `ai_overviews` field, which ADR 0016 measured as absent from eleven of
      twelve searches even where the picture showed an overview
- [x] That step lives outside `monthly-report/tools/`, because a test there asserts
      nothing in the run's tools imports a network library
- [x] The Monthly Report is flagged, not cropped, when Claude cannot find Yellow Slate
      in the picture at all
- [x] Two runs over one screenshot need not cut at the same pixel, so no test compares
      crop bytes. The hand-made crops were never reproducible either
- [x] The same pass also returns where to put the two arrows, as a fraction of the
      cropped image's height: one at the search box, one at the Yellow Slate mention.
      They come from that one look because the lower arrow is the same fact as the crop
      — where Yellow Slate is in the picture — and recomputing it afterwards puts the
      geometry back that ADR 0017 removed
- [x] The deck gets two `leftArrow` shapes per Blog Ranking slide, over the image at the
      right margin, pointing left. Every slide in the delivered report has exactly two
- [x] The cropped image replaces the Ranking Screenshot in the produced deck
- [x] The Blog Ranking text on the slide reads
      `Blog ranking for keyword: <keyword> ( <label> )`, where the label is
      `AI Overview` or `After School's Website`. It is not a position number and not
      "Top 1"; no delivered slide carries one. See blog-ranking-slide-rules.md
- [x] The run never queries Google directly
- [x] The verify step fails the deck when a Campus Block does not have exactly one
      Ranking Screenshot
- [x] The verify step fails the deck when the Ranking Screenshot is the one from the seed
- [x] The verify step fails the deck when a Blog Ranking slide does not carry exactly two
      arrows. A crop that worked while the arrows were never drawn would otherwise ship
      looking finished
- [x] Tests use a recorded Decodo response and a recorded screenshot image, so the
      suite is offline and free. The crop step itself cannot be in that suite: it is a
      model call, and its output is not reproducible to the pixel
- [x] What is tested instead is everything around the crop — that a crop is requested per
      Reported Keyword, that the returned box is inside the image, that the deck gets the
      new picture and not the seed's, and that a refusal flags the Monthly Report

## Comments

**2026-11-30** — Not ready for an agent any more. Ticket 02 measured ADR 0010 and it is
rejected: DataForSEO's rectangle coordinates and its screenshot come from two separate
renders of the page, so the crop lands in the wrong place. The checkbox below is
therefore wrong as written:

> The image is cropped from the top of the page to the bottom of the rectangle for the
> yellowslate.com result

The replacement method has to be decided and written as an ADR before this is built.
ADR 0010's fallback — finding the yellowslate.com line inside the image — is the
candidate but has never been tried.

One knock-on for whoever picks this up: the Blog Ranking and the screenshot come from
two different renders, so they can disagree on the finished slide.

**2026-11-30, later** — Unblocked. ADR 0014 settles the crop method and it is measured:
seven of eight results agreed on the offset to within half a pixel, and the corrected
crop landed exactly where a person would cut it. The checkbox above is rewritten to
match, and a second one covers the guard.

Still untested, and worth knowing while building this: yellowslate.com was not on page
one from either India or Hyderabad, so its own site label has never been matched. ADR
0014 explains why that costs a vote rather than the crop.

**2026-12-02** — Crop method changed again, and simplified. ADR 0015 supersedes ADR 0014:
the bottom edge is now read out of the picture like the rest, so no rectangles are
fetched and no offset is computed. Three checkboxes above are rewritten to match. The
2026-11-30 warning that yellowslate.com had never been matched is answered — it has now,
on a page where it genuinely ranks, and the crop landed correctly.

`crop-by-ocr.py` already does the whole thing for a saved image and is the starting point
for this ticket, not a throwaway. Its `check()` re-measures all the saved pages offline.

Two knock-ons for whoever picks this up. The provider is still open, Decodo against
DataForSEO, and the crop no longer cares which one wins — but the Blog Ranking number and
the screenshot still come from two separate renders either way, so they can disagree on
the finished slide. And a result that falls below the bottom of the screenshot has no
address line in the picture at all, so if Yellow Slate ranks low enough the keyword
flags; the screenshot's height is the provider's to set.

**2026-12-02, later** — Not ready for an agent. A real delivered report was read for the
first time, `Aachi Global School monthly report.pptx`, and it changes what this ticket
is. Details in `blog-ranking-slide-rules.md`; the crop consequences are in ADR 0015.

Three things, in order of how much they change the build.

**Five of the seven Blog Ranking slides are the AI Overview kind, and ADR 0015 cannot
crop them.** On those the Yellow Slate mention is a citation chip inside the overview and
a card in the right-hand sources panel. There is no yellowslate.com organic result in the
picture, so the rule has nothing to anchor on. The rule that was accepted this morning
covers the two organic slides. Deciding the AI Overview crop is what this ticket is now
blocked on, and it is the common case, not an edge case.

**There is no position number in the report.** Every slide carries a label. That retires
the `pos` against `pos_overall` question for this ticket, and it means the checkbox that
used to say "shows this month's position" was asking for something no delivered slide has.
It also contradicts `GLOSSARY.md`, which says a Blog Ranking is plain text "such as
Top 1" — no slide in this report says anything like that. Settle the glossary before
anyone generates the text.

**The crop width matters and nothing has decided it.** AI Overview slides are about
1410 to 1441 pixels wide so the sources panel stays in frame; organic slides are about
1180 and drop it. ADR 0015 only ever decided the bottom edge.

One smaller thing, left open on purpose. On the organic slides the delivered crop keeps
the result *after* Yellow Slate with its whole snippet, where ADR 0015 cuts just above
it. The label is "After School's Website" and that third result is the school's own site
again, so the extra result may be the point. One Client's report is not enough to decide,
and ADR 0014's measurement came from a different seed deck that stopped at the target.

**2026-12-02, later still** — Unblocked, by deletion rather than by a rule. ADR 0017
supersedes ADR 0015: Claude looks at each Ranking Screenshot and crops it, and the same
look produces the label. Both crop rules this ticket has carried are gone — the address
line rule and the undecided AI Overview rule — along with the branch that would have
chosen between them, the OCR, and the flag thresholds tuned against page geometry. The
checkboxes above are rewritten to match and there are fewer of them.

Why it went that way, since this ticket twice recorded a rule as settled and was twice
wrong: two independent attempts to reconstruct the crop geometrically both failed against
the seven real pictures in a delivered report. ADR 0015's measurements are kept as the
evidence for that, which is why it is superseded and not deleted.

What is still open, and it is the only thing: `GLOSSARY.md` says a Blog Ranking is plain
text "such as Top 1". No slide in the delivered report says anything of the kind; they
all carry `( AI Overview )` or `( After School's Website )`. An agent building this would
have to pick one and could pick wrong, so the status stays ready-for-human until the
vocabulary is settled. That is a one-line decision, not a piece of work.

Also worth knowing while building: ADR 0017 accepts that the run's cost now grows with
the number of Campuses, about 125 model calls a month, which breaks a stated consequence
of ADR 0003. That was accepted deliberately and is written up in 0017, not glossed.

**2026-12-02, last** — Ready for an agent. The glossary blocker is gone: GLOSSARY.md's
Blog Ranking entry now follows the delivered slides, a label beside the keyword rather
than a position, with "Top 1" and any position number on its Avoid list. Nothing in the
vocabulary now contradicts this ticket.

Two checkboxes added for something both of us missed for most of the evening, because we
were reading the pictures and it is not in them. **Every Blog Ranking slide carries two
arrows**, and they are slide shapes drawn over the image, not part of the screenshot.
GLOSSARY.md's Ranking Screenshot entry has said so all along: "with both marked by
arrows". Verified in the delivered deck by reading the shape geometry rather than the
images:

| | upper arrow, the search box | lower arrow, the Yellow Slate mention |
|---|---|---|
| all seven slides | y 0.95 to 1.53 in | y 2.28 to 4.43 in |

Both are `leftArrow`, both sit at the right margin at x 8.07 to 8.67 inches, and there
are exactly two on every slide, never one or three.

One correction to how this was first described, and it matters for the build: the upper
arrow is **not** at a fixed height. It moves by about half an inch across the seven
slides, so it is not a constant that can be hard-coded any more than the lower one can.
Both track what is in that particular picture, and the shapes vary in size and x too.
These were placed by hand, like the crops, which is the same reason ADR 0017 gives for
not writing a rule. Ask for both positions in the same look that gives the crop and the
label.

**2026-12-03** — Built, and the suite passes: 47 tests, nothing in them touching Decodo
or Google. The run is two halves now. `--fetch` buys one screenshot per Reported Keyword
and writes a blank crops file; the `crop-ranking-screenshots` agent fills it in; the same
script with `--crops <path>` cuts, places, points the arrows and checks. `ranking/` is the
only thing outside `tools/`, because that is what reaches the network.

**The agent runs on sonnet, and that is measured.** Nine saved screenshots, same brief,
scored against the seven hand-made crops in the delivered report. Label 7/7, search-box
arrow 6/6 and Yellow Slate arrow 5/6 on all three models. What separated them was the left
edge: haiku set `left` to 0.04 and 0.10 on the two full-height pages, cutting the Google
logo off, 7/9. Sonnet and opus were both 9/9 and otherwise identical, and sonnet did the
nine in 72 seconds against opus's 670 — about 17 minutes against 2.6 hours over 125
screenshots. The table is in ADR 0017.

Round one had all three models put the Yellow Slate arrow at the overview's inline
citation chip instead of the sources-panel card, identically. That was the brief being
wrong, not the models. The delivered slides settle it: slides 10 and 14 put the arrow at
0.89 and 0.78 of the picture's height, which is the panel card both times, while the chip
sits around 0.47. Fixing that one paragraph lifted all three from 2/6 to 5/6. Because one
model can drift where every model can, `crops.check` now refuses a crop that starts more
than 0.02 in from the top-left corner, rather than trusting whichever model runs.

Four things found while building, none of which blocks this ticket.

**ADR 0016 is wrong on one point.** It says one Decodo search returns the positions, the
AI overview and the screenshot together. The CLI's `--parse` and `--headless png` are
separate flags, so that would be two paid requests. One request per keyword was already
the decision in `blog-ranking-slide-rules.md` and is what was built, and nothing here
needs the parsed half. Worth a correction in 0016 before anything else relies on it.

**Slide 15 of the Kairos seed reads `(Top)`.** A third label, which neither GLOSSARY.md
nor this ticket allows. Nothing was changed to accommodate it: the run writes one of the
two real labels, so that slide's text gets corrected on the way through. Flagged here
because it is the kind of thing a person should know changed.

**A replaced picture keeps the seed's box.** The delivered crops each match their box's
aspect ratio exactly, because the person sized the box to the picture. The run cannot do
that — it swaps the bytes and leaves the shape alone — so a crop whose shape is far from
the seed's will letterbox or stretch. Visible to whoever reviews the deck, which is where
a bad crop was always caught.

**A label can legitimately change month to month.** On the live `admission` page the right
label is not the one the seed carries, because the page changed. That is the label doing
its job, not drift, and nothing flags it.

What no check covers, stated plainly: whether a crop is good. The checks cover that a
picture was replaced, that it is not the seed's, that there are exactly two arrows and
that the label is one of the two. A crop that cuts in the wrong place passes all of them.
A person opening the deck is the only thing that catches it, which is also true of the
hand-made crops this replaces.

**2026-12-03, after review** — Reviewed on both axes, standards and spec. Four real
faults, all fixed and all now covered by a test. 55 tests pass.

**A crop was tied to a slide, not to a keyword.** The crops file is written in the first
half and read in the second. If a person swapped a Reported Keyword in between, the build
placed the old keyword's picture and said nothing. It now compares the two and flags.

**A build run ignored the crops file the fetch half had just written** unless `--crops`
repeated the path the script had chosen itself. It picks it up.

**One missing arrow cost the Client every slide.** A field map pointing at an arrow that
is not there raised through `place_ranking_screenshots`, which `_one_client` caught by
deleting the deck and skipping the Client. It now flags that slide and keeps the other
six. A field map with no `arrow_shape_ids` at all raised a bare `KeyError` against
deck.py's own promise that every such failure is a `FieldMapProblem`; it does now.

**The field-map drift guard had been loosened too far.** Making templates tolerant of how
the seed spaces its brackets also made every space optional, so `Blogrankingforkeyword:`
matched. A space between two words is required again; only a space beside a bracket is
optional. ADR 0011 calls that guard the only defence against a map drifting, so this
mattered more than it looks.

Also: `ranking/decodo.py` had no test, which the ticket asked for and it is the only thing
here that spends money — six now, with the CLI stubbed. Its JSON-envelope fallback is
deleted; one real paid call settled that `-o` writes the image, and a guess at an
undocumented second shape was carrying a provider behaviour nobody has seen. A crops file
is in GLOSSARY.md. `crops.Crop.box` and a duplicate network-library test are gone.

Two findings answered rather than fixed. The **$2 spend cap** does not exist, which is
ticket 07's whole job and is blocked by this one, so nothing was built for it here — but
until 07 lands, a looping `--fetch` has nothing stopping it from eating the month's
Decodo allowance. And the ranking checks **pass silently for a Campus whose field map
says nothing about Blog Ranking slides**, which is ADR 0011 working as intended: the map
is what says which slides exist, so a map that claims nothing has nothing to check.

