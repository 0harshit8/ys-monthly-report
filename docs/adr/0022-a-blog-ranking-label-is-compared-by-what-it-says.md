# 0022. A Blog Ranking label is compared by what it says, not how it is spelt

**Status:** Accepted. Settles the question ADR 0021 left open.

## Context

ADR 0021 gave a Blog Ranking three places and said 37 slides were still flagged for
spelling alone, as a separate decision. This is that decision.

A label on a delivered slide was typed by a person into PowerPoint. Reading all 310
Blog Ranking labels out of the 45 real seed Monthly Reports gives 37 that differ from an
allowed one only in ways that cannot change where the blog was:

| Slides | Difference | Example |
|---|---|---|
| 15 | the possessive dropped | `After School Website` |
| 11 | the curly apostrophe Word inserts for `'` | `After School’s website` |
| 10 | capitals | `AI overview`, `Ai Overview`, `after School website` |

Exact comparison cost two things, and the second is the reason this is an ADR rather
than a tidy-up.

**The flags nobody reads.** A Monthly Report flagged every month over punctuation is a
report whose flags a reviewer learns to skim, and the flag sitting beside them is the
one saying nobody has yet reviewed that Client's field map — the single guard against a
confidently wrong map (ADR 0011).

**The check that quietly did nothing.** `verify._slipped` compares nothing when either
month's label is unrecognised. The seed is last month's deck, so a Client whose slide
read `After school website` in September had **no month-on-month comparison at all** in
October, and nothing said so. A Client who slipped from above the school's own site to
below it was told nothing. That is the same failure ADR 0021 found for `Top`, on 37 more
slides.

## Decision

**A label is matched by meaning.** `crops.canonical(label)` returns which of
`crops.LABELS` a label means, or None. Capitals, apostrophe shape, a dropped possessive
`'s` and stray whitespace are taken out before comparing; nothing else is.

`verify` uses it in both places: whether a deck's label is allowed at all, and both
sides of the slip comparison. A flag still quotes the deck's own spelling back, because
that is what the reviewer is looking at.

**Anything that changes the meaning is still flagged.** `AI` does not say where the blog
was. `AI Overview & Top` names two places where the `crop-ranking-screenshots` brief
says to write the better one. `On Top` is not a wording the vocabulary has. `Top 1` is a
position, and ADR 0021 kept positions banned.

**`crops.check` stays exact.** The cropping agent is told the three strings and must
write one of them, so every label the *run* writes is the vocabulary's spelling. Only a
hand-made slide carries anything else. The asymmetry is deliberate: the agent is a thing
this repo controls, and a deck's history is not.

## Consequences

- Flagged Blog Ranking labels across the Client base go from 74 to 37 a month. With
  ADR 0021 the two together take it from 117 to 37, of 310.
- 37 slides regain a month-on-month slip check they were silently not getting.
- What remains flagged is 25 compound labels, 9 positions and 3 one-offs — every one of
  them a label whose meaning is genuinely unclear or genuinely wrong, which is what a
  flag is for.
- The risk is that a label now looks right while the screenshot beside it says
  something else, because forgiving spelling cannot make the label true. A label is not
  a number and nothing downstream checks it (ADR 0003 covers numbers, not this). The
  guard is unchanged: a person reads the Ranking Screenshot beside the label.
- Decks are not corrected. A slide still says `After School Website` after a run that
  accepted it, because the run only writes a label where it has a usable crop. The
  decks converge on the vocabulary's spelling slide by slide, as each gets a crop.
