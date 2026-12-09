# 0021. A Blog Ranking has a third place, called Top

**Status:** Accepted. Widens the vocabulary set by ADR 0017 and the Blog Ranking entry in
`GLOSSARY.md`; reverses a tested decision, named below.

## Context

A Blog Ranking had two allowed labels, `AI Overview` and `After School's Website`, and the
run flagged any deck carrying anything else. Reading every Blog Ranking label out of the
45 real seed Monthly Reports through their own field maps gives 310 labels, of which
**117 are flagged today**. They fall into two groups:

| Slides | What it is | Example |
|---|---|---|
| 37 | the same two labels, spelt differently | `AI overview`, `After School’s website` (curly apostrophe), `After School Website` |
| 80 | something the vocabulary cannot say | `Top` (43), `AI Overview & Top` (17), `AI Overview and Top` (6), `Top 1` (6), `Top 2` (2), `Top 3` (1), `On Top` (1) |

So a quarter of every Blog Ranking slide in the Client base used a word the vocabulary did
not have. A Monthly Report flagged 117 times a month over its own vocabulary is a report
whose flags a reviewer learns to skip — and the flag sitting beside them is the one saying
nobody has reviewed that Client's field map, which is the single guard against a
confidently wrong map (ADR 0011). That is the cost being paid here.

`Top` is not a misspelling of either label. The repo had already worked out what it means,
in `.scratch/monthly-report-pipeline/open-questions.md`: every Ranking Screenshot in the
Kairos seed was pulled out and looked at on 2026-11-30, and slide 15's `(Top)` is Yellow
Slate as **the first organic result**. A second case on the same page is a `(Top)` label
over a short-video carousel high on a phone's results page. Both are the same thing said
once: the mention was **above the school's own website**, which is exactly what
`After School's Website` says it was not.

## Decision

**A Blog Ranking has three places, and `Top` is the middle one.** In order, best first:

1. `AI Overview` — cited in Google's AI Overview
2. `Top` — above the school's own site, as the first organic result or as a block high on
   the page
3. `After School's Website` — the organic result below the school's own site

`crops.LABELS` carries that order, and `verify._slipped` already compares by position in
it, so a slide that went from `AI Overview` to `Top`, or from `Top` to
`After School's Website`, is flagged as a slip without further code.

**A position stays banned.** `Top 1`, `Top 2`, `Top 3`, `4`, `#3` remain flagged. The
distinction is that `Top` is a place and a position is a claim about how high: the run
never looked at a ranked list, so it cannot stand behind `Top 1`, and the Monthly Report
does not say it.

## What this reverses

`test_a_blog_ranking_written_as_a_position_is_flagged` asserted `Top` was a position and
had to be flagged, with the docstring "No delivered slide carries a position. The deck
says where, not how high." That sentence is the right rule and is kept; what was wrong was
putting `Top` on the wrong side of it. `Top` says where. The test keeps `Top 1`, `4` and
`#3`, and a new test covers `Top` being accepted and its place in the slip order.

## Consequences

- 43 of the 117 flagged slides stop being flagged, and the three-way slip comparison now
  means something it could not express before.
- 74 remain flagged, and are not addressed here. 37 are the spelling group above, which
  wants a looser comparison and is a separate decision. 25 are compound labels
  (`AI Overview & Top`, `AI Overview and Top`, `AI overview & Top`): a real
  observation, since Google shows an AI Overview *and* organic results, but not an
  open question. The `crop-ranking-screenshots` brief already says that when more
  than one place is true the label is the best one, so these should read
  `AI Overview`. They are human labels in the seed decks, and being flagged until a
  person corrects them is the right outcome. 9 are positions and are correctly flagged. 3 are one-offs.
- The `crop-ranking-screenshots` agent may now choose `Top`, so its brief gains the case
  and the run's cost does not change: it is the same one model call per screenshot.
- The risk: `Top` is the vaguest of the three, because "a block high on the page" is a
  judgement about a picture rather than a fact about a results list. An agent unsure
  between `Top` and `After School's Website` now has somewhere to put the doubt, and a
  label is not a number, so nothing downstream checks it. The guard is unchanged and is a
  person reading the Ranking Screenshot beside the label.
