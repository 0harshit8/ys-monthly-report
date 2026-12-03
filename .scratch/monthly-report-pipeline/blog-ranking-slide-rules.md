# What a Blog Ranking slide actually shows

Read from a real delivered report: `Aachi Global School monthly report.pptx`, 30 slides,
two Campuses. Slides 10 to 16 are the Blog Ranking slides. The pictures below were pulled
out of that file; re-extract them from `ppt/media/` rather than trusting a copy.

## There is no position number, anywhere

Every Blog Ranking slide reads:

> Blog ranking for keyword: `<keyword>` ( `<label>` )

and the label is one of exactly two phrases. Not a number, and not "Top 1" either.

| slide | keyword | label |
|---|---|---|
| 10 | Aachi Global School Reviews | ( AI Overview ) |
| 11 | Aachi Global School Curriculum | ( After School's Website ) |
| 12 | Aachi Global School Infrastructure | ( AI Overview ) |
| 13 | Aachi Global School fee | ( AI Overview ) |
| 14 | Aachi Global School admission | ( After School's website ) |
| 15 | Is Aachi Global School worth the money? | ( AI Overview ) |
| 16 | Is Aachi Global School good? | ( AI Overview ) |

Five of seven are the AI Overview case. **This retires the open question of whether a
Blog Ranking means `pos` or `pos_overall`.** The report prints neither.

Note that `GLOSSARY.md` says a Blog Ranking is written as plain text "such as Top 1".
No slide in this report says that. Either the wording differs per client, or the glossary
was written from a different seed deck. Worth settling before the text is generated.

## What each label means, read off the pictures

**( AI Overview )** — Yellow Slate is cited in Google's AI Overview. On slide 13 the
citation chip "Yellow Slate +1" sits inline in the overview's text next to the fee range,
and the right-hand sources panel carries "Yellow Slate - Blog" as its first card. The
screenshot is cropped wide, about 1440px, so the sources panel is inside the picture.

**( After School's Website )** — the Yellow Slate blog is the organic result directly
below the school's own site. Slide 14 is exactly that: `aachiglobalschool.com` first,
`yellowslate.com/blog/...` second, `aachiglobalschool.com` third. The label is literal.
These are cropped narrower, about 1170px, with no right-hand panel.

So the label is a plain-English statement of *where* the mention is, decided by whether
Yellow Slate appears in the overview's citations. Both facts are visible in the picture.

## Consequences

- **One request per keyword, not two.** The run needs the screenshot. It does not need a
  parsed search for a position, because no position is printed. Decided by the user on
  2026-12-02. This halves the request count and removes the risk of the number and the
  picture disagreeing, since there is only one render.
- **ADR 0015's crop cannot handle the AI Overview case at all** (and is wrong on the
  other one too — see the section below). Its rule is to find the address line
  holding the target domain, take the next address line below it, and cut above that
  result's site name. On an AI Overview slide there is no yellowslate address line in the
  organic list at all — the citation is a chip in the body text and a card in the
  right-hand panel. The crop has no anchor to find. Five of the seven slides here are
  that case, so the unhandled case is the common one.
- **The crop's width is not fixed either.** The AI Overview slides keep the right-hand
  sources panel; the organic slides cut it off. ADR 0015 only decides the bottom edge.
- **Deciding the label needs the overview.** `ai_overviews` was absent from eleven of
  twelve parsed Kairos searches (`dataforseo-leftovers.md` neighbours this file, and
  ADR 0016 records the detail). If the parsed response often lacks the overview but the
  picture shows it, the label cannot be decided from parsed data and must be read from
  the picture. That is another reason the single screenshot is the right source.

## Every Ranking Screenshot carries two arrows, and no ticket mentions them

All seven slides place exactly two `leftArrow` shapes over the picture, pointing left from
the right margin — never one, never three. The upper one points at the search box, the
lower one at the Yellow Slate mention.

**Nothing about them is constant.** They were hand-placed, exactly like the crops:

| slide | upper arrow y | lower arrow y | x | height |
|---|---|---|---|---|
| 10 | 1.10 | 2.48 | 8.50 | 0.20 |
| 11 | 1.12 | 3.06 | 8.67 | 0.26 |
| 12 | 0.95 | 4.17 | 8.13 | 0.26 |
| 13 | 0.96 | 2.28 | 8.07 | 0.26 |
| 14 | 1.07 | 2.81 | 8.07 | 0.26 |
| 15 | 1.06 | 2.31 | 8.12 | 0.25 |
| 16 | 1.22 | 4.02 | 8.54 | 0.31 |

Inches from the slide's top-left, on a 10.00 x 5.62 inch slide. Even the upper arrow moves
by a quarter inch across the seven, the x by six tenths, and the heights differ. Do not
treat the search-box arrow as a fixed position because it looks nearly constant — it is
wrong on five of the seven if you fix it at any one value.

GLOSSARY.md's Ranking Screenshot entry already says "with both marked by arrows", and it
is right. Nothing in ticket 03 asks for them.

The lower arrow's y is the same fact as the crop: it is where Yellow Slate is in the
image. Whatever looks at the screenshot to decide the crop and the label already knows it,
so it should return the arrow position in the same pass rather than something computing it
again afterwards.

## Why there is no crop rule here

Two rule-based crops were written and both were measured against the delivered slides
above. Both failed. ADR 0015's own `crop-by-ocr.py` cuts at 420 where the delivered crop
is 565, and at 399 where it is 549 — about 150px short each time, missing the whole
result that follows Yellow Slate. A second rule written for the AI Overview shape only
held together with an aspect-ratio constant taken from one of the slides it was checked
against, which is circular.

**ADR 0015 is accepted and is wrong on both delivered organic slides. That stands whatever
replaces it, and the numbers above are the evidence.**

The approach changed on 2026-12-02: Claude reads each Ranking Screenshot and crops it,
rather than any rule reconstructing a decision a person makes by looking. One pass gives
the shape, the label text and the cut. The rule work was deleted rather than kept, since
keeping a rule nobody will run only invites someone to trust it.

Settled on 2026-12-02 as ADR 0017, which supersedes ADR 0015. The conflict with ADR 0003
is real and is answered there rather than routed around: a run's cost now grows with the
number of Clients, by one model call per Ranking Screenshot, and the user accepted that
knowing it.
