---
status: superseded by ADR-0015
---

# The Ranking Screenshot is cropped by finding the results in the picture

**Superseded 2026-12-02, not rejected: this works, and it is more machinery than the job
needs.** It reads the picture to fix the rectangles' origin, then still takes each
result's height from the rectangles. ADR 0015 reads the bottom edge out of the picture
too and drops the rectangles entirely, which also drops the tie to one provider. The
decision is kept as written because the consensus-offset method is the right answer if a
provider's coordinates ever do share a pixel space with its screenshot.

DataForSEO's rectangles say the right *height* for each result and the wrong *top*,
because the coordinates and the screenshot are two separate renders of the page
(ADR 0010). So the pipeline reads the picture to recover the one number that is wrong,
and keeps using DataForSEO's rectangles for everything else.

For each organic result, look for its site in the text of the image. Every result-and-line
pair that matches gives a candidate offset: the line's y in the image minus the y
DataForSEO reported. Take the largest group of candidates that agree within five pixels,
counted by how many different sites are in it, and crop at the Yellow Slate result's
rectangle bottom plus the median of that group.

Grouping, rather than one match per result, is what makes it safe. A domain can appear
twice on one page, and OCR can match a line inside the wrong result.

Text is read with the OCR engine built into Windows (`Windows.Media.Ocr`). Nothing is
installed and nothing is sent anywhere: the run already requires Windows for the
PowerPoint export (ADR 0012).

## Considered Options

Finding the yellowslate.com line on its own and cropping below it was the fallback named
in ADR 0010. It was rejected after measuring, for two reasons. OCR missed one result's
site line entirely, so a single anchor can simply fail. And a single anchor gives no way
to tell a good match from a bad one — matching on the first label in the domain picked a
Reddit headline for `kairosglobal.quora.com`. Using every result turns both problems into
a vote.

Taking one match per result and the median of those was tried and rejected in turn. On
the second page measured, facebook.com appeared twice, so the lower of the two results
was paired with the upper one's text and came out 2200 pixels wrong. The median absorbed
it, but only by luck of the count. Pooling every match and grouping the agreements puts
both copies in the right place instead of hoping they are outvoted.

Correcting by the AI overview's height was rejected as guesswork: it assumes the AI
overview is the only thing that ever differs between the two renders.

## Consequences

- `calculate_rectangles` is still needed and still costs the extra $0.0006 per keyword.
  The heights come from it. Only the vertical origin is discarded.
- The crop costs nothing extra: no further API call, and the OCR is local.
- The run gains a Windows dependency it did not have before. It already had one.
- The guard flags for a human rather than producing a wrong picture: fewer than three
  different sites in the agreeing group. That covers both a page where too little could
  be read and a page where the two renders differ somewhere in the middle, which is the
  case where no single offset can be right for everything.
- A keyword whose page holds only one or two organic results cannot form a consensus and
  will always flag. Unknown how often that happens.
- Matching is on the registrable part of the domain, flattened to letters and digits, so
  `yellowslate.com` matches both the site label "Yellow Slate" and the URL line beneath
  it. Google shows a site's own name, not always its domain, so matching only the
  literal domain would miss.

## Measured

Two runs of the same keyword, one from "India" and one from Hyderabad, $0.0052 each.
They produced genuinely different pages: different result order, a different left margin
(x 402.5 against 280) and a different element mix. Both were 1920 x 2471.

| | India | Hyderabad |
|---|---|---|
| organic results | 8 | 8 |
| lines read by OCR | 89 | 96 |
| candidate matches | 17 | 20 |
| offset | -715.8 | -716.3 |
| sites agreeing | 7 of 8 | 6 of 7 |

reddit.com was the only result left out, in both runs and for the same reason: OCR never
read its site line, so every match for it fell inside the block rather than at its top.
That is one site out of eight, which is what the grouping is for.

Cropping topschools.in at its rectangle bottom plus the offset gave 1209 on the first
page and 1186 on the second. Both pictures run from the search box down to just past the
topschools.in snippet and stop before the next element — the shape a Ranking Screenshot
is supposed to have. The second crop is committed as
`.scratch/monthly-report-pipeline/rectangle-check/fallback-crop.png`.

### What this does not show

- **yellowslate.com was not on page one for the test keyword**, so topschools.in stood in
  for it. The offset is a property of the page, not of which result is chosen, so the
  correction is unaffected. What is untested is the matching: whether the Yellow Slate
  result's own site label reads cleanly enough to be found. It is one of the eight that
  has to match for the consensus, not just the target, so a failure there costs one vote
  rather than the crop.
- **yellowslate.com was not on page one from Hyderabad either.** The first run used
  "India", and the obvious explanation for Yellow Slate's absence was the country-level
  location. Searching again from Hyderabad (location code 1007740) disproved that: Yellow
  Slate is simply not ranking for this keyword now, whatever the seed Monthly Report's
  "(Top)" label says. So its own site label has still never been matched. It is one of
  the sites that has to agree for the group, not the only one, so a failure there costs
  one vote rather than the crop.
- **One keyword, two runs.** The offset was constant because the only
  difference between the renders sat above every result, both times. A page where the two
  renders differ in the middle has not been seen, and the guard for it has never fired.
- The seed Monthly Report's keywords mostly carry AI overviews, which is the element that
  differed here. That makes the correction necessary often, not rarely.
