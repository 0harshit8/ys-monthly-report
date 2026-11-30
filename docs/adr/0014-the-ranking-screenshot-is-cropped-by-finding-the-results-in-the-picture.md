---
status: accepted
---

# The Ranking Screenshot is cropped by finding the results in the picture

DataForSEO's rectangles say the right *height* for each result and the wrong *top*,
because the coordinates and the screenshot are two separate renders of the page
(ADR 0010). So the pipeline reads the picture to recover the one number that is wrong,
and keeps using DataForSEO's rectangles for everything else.

For each organic result, look for its site in the text of the image. Each match gives an
offset: the result's y in the image minus the y DataForSEO reported. Take the median of
those offsets, and crop at the Yellow Slate result's rectangle bottom plus the median.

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

Correcting by the AI overview's height was rejected as guesswork: it assumes the AI
overview is the only thing that ever differs between the two renders.

## Consequences

- `calculate_rectangles` is still needed and still costs the extra $0.0006 per keyword.
  The heights come from it. Only the vertical origin is discarded.
- The crop costs nothing extra: no further API call, and the OCR is local.
- The run gains a Windows dependency it did not have before. It already had one.
- Two guards, both of which flag for a human rather than producing a wrong picture:
  fewer than three results found in the image, or fewer than three agreeing on the
  offset within five pixels. Disagreement means the two renders differ somewhere in the
  middle of the page, where one offset cannot be right for everything.
- A keyword whose page holds only one or two organic results cannot form a consensus and
  will always flag. Unknown how often that happens.
- Matching is on the registrable part of the domain, flattened to letters and digits, so
  `yellowslate.com` matches both the site label "Yellow Slate" and the URL line beneath
  it. Google shows a site's own name, not always its domain, so matching only the
  literal domain would miss.

## Measured

Same task as ADR 0010, `11301500-3339-0066-0000-032eb7ab8d28`, re-cropped offline for
nothing. The OCR engine read 89 lines from the 1920 x 2471 image.

Seven of the eight organic results agreed on an offset of -715.8 pixels, within half a
pixel of each other. The eighth, reddit.com, came out at -548 because OCR did not read
its site line and the first match was the "More results from www.reddit.com" line at the
bottom of its block. The median was unaffected, which is the point of taking one.

Cropping topschools.in at its rectangle bottom of 1924.3 plus the offset gives 1209. The
picture then runs from the search box down to just past the topschools.in snippet and
stops before the short-videos carousel below it — the shape a Ranking Screenshot is
supposed to have. The crop is committed as
`.scratch/monthly-report-pipeline/rectangle-check/fallback-crop.png`.

### What this does not show

- **yellowslate.com was not on page one for the test keyword**, so topschools.in stood in
  for it. The offset is a property of the page, not of which result is chosen, so the
  correction is unaffected. What is untested is the matching: whether the Yellow Slate
  result's own site label reads cleanly enough to be found. It is one of the eight that
  has to match for the consensus, not just the target, so a failure there costs one vote
  rather than the crop.
- **The search was run from "India", not Hyderabad.** Country-level results, when every
  Campus is in a Hyderabad locality. That is very likely why yellowslate.com was absent
  from the page, and it means the layout tested is not the layout the pipeline will see.
  DataForSEO has `Hyderabad,Telangana,India`, location code 1007740.
- **One keyword, one run, one layout.** The offset was constant because the only
  difference between the renders sat above every result. A page where the two renders
  differ in the middle has not been seen, and the guard for it has never fired.
- The seed Monthly Report's keywords mostly carry AI overviews, which is the element that
  differed here. That makes the correction necessary often, not rarely.
