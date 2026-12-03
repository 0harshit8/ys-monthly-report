---
status: accepted
---

# Claude crops the Ranking Screenshot by looking at it

Claude reads each Ranking Screenshot and crops it. One pass over the picture gives all
three things the slide needs: which shape the page is, the label text that goes beside it,
and where to cut. No rule, no OCR, no provider coordinates.

This replaces ADR 0015. It is not a correction of that rule, because the second attempt
at a rule failed too. It is the conclusion that the thing being reproduced is a person's
judgement about a picture, and that no rule should be reconstructing it.

## Why both rules failed

ADR 0015 cuts at the next organic result's URL line. Measured against the two organic
Ranking Screenshots in a delivered report, it cuts at 420 where the Client was sent 565,
and at 399 where the Client was sent 549. One whole result short, 2 of 2.

The fix looks like one word — take the second address line below the target rather than
the first — and is not. The guard then fires on all 24 saved targets, so retuning is
required; retuned, it flags 12 of 24 against the current rule's 7 of 29, roughly doubling
how often a keyword goes to a human. And it is still not settled whether the taller crop
is right, because no delivered slide has the shape that would say.

The AI Overview case is worse: there the rule has nothing to anchor on at all. Yellow
Slate is cited as a chip in the overview's text and a card in the sources panel, and never
appears in the organic list. Five of the seven Ranking Screenshots in that report are this
shape, so the case ADR 0015 cannot address is the common one. A second rule written for it
held together only with an aspect-ratio constant taken from one of the slides it was
checked against, which is circular, and was deleted rather than kept.

## Why a rule was always going to fail

ADR 0003 chose a deterministic script because "every number has exactly one correct
value". A crop has no single correct value. The seven delivered crops vary; each one's
aspect ratio equals its box on the slide exactly, in all seven, which means the box was
sized to the picture rather than the picture cropped to a template. They were made by
hand, one at a time, by someone looking.

So crops were never in the class of thing ADR 0003 was written about. That is why the
principle does not reach them — not an exception carved out of it.

## What this costs, stated plainly

**ADR 0003's consequence "cost per Monthly Run is the external services only, and does not
grow with the number of Clients" no longer holds.** There is now one model call per
Ranking Screenshot, about 125 a month at the scale in spec.md, on top of the Decodo search
that already scales per keyword. Accepted by the user on 2026-12-02 knowing this.

**ADR 0003's "anything genuinely irregular is flagged for a human instead of being
improvised" is also weakened here, and deliberately.** The crop is chosen per page. The
defence is not that this is not improvisation; it is that the crop was always improvised,
by a person, every month, and that a wrong crop is visible in the deck to the reviewer who
opens it. Nothing about numbers changes: those stay deterministic, with exactly one
correct value each, and Flagged Report keeps its meaning for them.

Everything else in ADR 0003 stands. This is one step of visual judgement, not a reversal.

## Which model does the looking

The `crop-ranking-screenshots` agent runs on **sonnet**. Measured, not assumed: all three
models were given the same nine saved screenshots and the same brief, and their answers
were scored against the seven hand-made crops in the delivered report.

| | label | search box arrow | Yellow Slate arrow | crop starts at the left edge | time for nine |
|---|---|---|---|---|---|
| haiku | 7/7 | 6/6 | 5/6 | **7/9** | 83s |
| sonnet | 7/7 | 6/6 | 5/6 | 9/9 | 72s |
| opus | 7/7 | 6/6 | 5/6 | 9/9 | 670s |

Haiku is rejected for one specific defect: on both of the full-height pages it set `left`
to 0.04 and 0.10, cutting the Google logo out of frame. Checked by looking at the crops it
produced. Sonnet and opus are identical on every criterion, and sonnet is nine times
faster — about 17 minutes against 2.6 hours over 125 screenshots — so sonnet is pinned.

Two things the measurement also settled. The first round had all three models put the
Yellow Slate arrow at the overview's inline citation chip rather than the sources panel
card, identically; that was a defect in the brief, not in the models, and fixing the brief
lifted all three from 2/6 to 5/6. And because one model can drift where every model can,
`crops.check` refuses a crop that starts more than 0.02 in from the top-left corner rather
than trusting whichever model runs.

## Considered Options

Keeping ADR 0015 and retuning its guard was rejected on the numbers above: it doubles
human escalation, is unsettled on the delivered evidence, and still answers nothing for
the five AI Overview slides.

Writing a second rule for the AI Overview shape was tried and rejected. It landed within
90px of every hand crop and never below one, which sounds like success, but an aspect
constant drawn from the sample decided three of the five cuts.

Having a person crop every screenshot is the status quo and the thing this pipeline
exists to remove, at roughly 125 crops a month.

## Consequences

- `crop-by-ocr.py`, `ocr-lines.ps1` and the OCR caches beside them become dead. They are
  named here rather than quietly deleted, because the measurements in ADR 0015 are the
  evidence for this decision and must stay readable.
- The crop step cannot live in `monthly-report/tools/`, where a test asserts that nothing
  imports a network library.
- Two runs over the same screenshot may not cut at the same pixel. The delivered crops
  were never reproducible either, so this costs nothing real, but it does mean a crop
  cannot be regression-tested by comparing bytes.
- The same pass produces the label, `( AI Overview )` or `( After School's Website )`.
  That removes the dependency on the parsed response's `ai_overviews` field, which was
  absent from eleven of twelve searches measured in ADR 0016 even where the picture showed
  an overview.
- A mis-crop is caught by the human who reviews the deck, which is the same place a
  hand-made crop was caught before. Nothing else catches it.
