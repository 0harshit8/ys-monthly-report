# 0028. The run adds Interview and Blog Placement ranking slides, and writes Total Visibility

**Status:** Accepted, 2026-12-23. Changes ADR 0026's "nothing on a slide changes" for
interview links, and the rule that the run adds no slide.

## Context

Yellow Slate asked for three things on 2026-12-23, showing a National Centre for
Excellence deck as the look they want:

1. A slide of parent or educator interview links per Campus, one row per link, taken
   from the Client tracking sheet's `Interviews Link/schedule time` column.
2. A Blog Ranking slide, with a live Ranking Screenshot, just above every Blog Placement
   slide, for the keyword that Placement slide already names ("Best Schools in Mokila").
3. Total Visibility = Blog Views + Blog Listing Views + FB Reach + Google Clicks, all
   four from the Master Report.

Before this, the run wrote none of them. 92 of 95 Blog Placements across the field maps
had no ranking slide above them (only NCE's decks did), and most decks have no
Interview slide.

## Decision

**Slides the run adds are marked, and field maps count the seed's slides only.** A new
slide is a copy of one in the same deck (a Blog Ranking slide, or the Campus's Quora
slide for a first Interview slide), appended to the end so it shifts nothing, filled in
there, and moved beside its anchor as the last step before the PDF. Its slide name says
`monthly-report: added before|after <slide id>`. `deck._slide` skips such slides when
it looks up a field-map number, so every field map and every check keeps working on the
longer deck.

**Neither Total Visibility nor the Interview slide is in a field map.** Both are found by
the words on the slide, inside that Campus's own block of slides (from the slide after
the previous Campus's last mapped slide, to its own last mapped slide), the way the
Month cell is (ADR 0011): the figure under the "Total Visibility" label, and the slide
titled "Interview…" or, failing that, "Quora…" to copy.

**A Blog Placement ranking slide is added only when its screenshot came through.** One
added without a crop would show some other keyword's picture. Its keyword is bought by
the fetch half like any other (about 92 more Decodo requests a month, ~$0.14) but gets
no Keyword Check: it is not a Reported Keyword.

**Which sheet rows are which Campus's is read off the row's name.** Every row names
its branch ("Akshara Kukatpally", "NCE Mandur"), so no second hand-kept map is needed.
Spellings differ from the field map ("Nadregul", "NCFE CV"), so a row matches a Campus
when a run of its words is the Campus name, starts it, or is close to it (difflib, 0.75).
A row matching no Campus, or two equally, is left out; a Campus no row matches gets a
note, never another Campus's links.

## Consequences

- The sheet does not say whether a link is a parent or an educator interview. A row's
  name is kept from the seed ("Parent Review"); a slide made from a Quora slide says
  "Interview".
- No check re-reads Total Visibility or the Interview links from their sources. A
  person reviewing the deck is the check.
- A Campus Block with no Interview and no Quora slide cannot get an Interview slide;
  its links are named in a note.
- If a produced deck is ever used as next month's seed, its added slides are still
  marked and a second ranking slide would be added above the first. Seeds today come
  from Drive, where the mark may or may not survive.
