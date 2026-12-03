---
status: superseded by ADR-0014
---

# The Ranking Screenshot is cropped using DataForSEO's own coordinates

**Measured on 2026-11-30 and rejected: it does not work.** The numbers are under
"Measured" below. Nothing in the pipeline should crop by these coordinates.
ADR 0014 replaces it and reuses the part that does work, the rectangle heights. The decision is kept as written because the reasoning
still explains what was tried.

A Ranking Screenshot runs from the search box down to just past the Yellow Slate result,
so the crop depends on where that result lands and cannot be a fixed height. DataForSEO
can say exactly where it is: the Advanced result type returns a `rectangle` of x, y,
width and height in pixels for each organic result when `calculate_rectangles` is set.
The pipeline posts one task per Reported Keyword, reads the rectangle for the
yellowslate.com result, fetches the screenshot from that same task, and crops from the
top of the image to the bottom of that rectangle.

## Considered Options

Reading the text inside the picture to find the yellowslate.com line was the fallback.
It needs no extra spend but is approximate and fails on a redesign. A fixed crop
covering the first three results was rejected: it is only right while the Campus happens
to rank near the top, and nothing guarantees that.

## Measured

One real Reported Keyword, "Is kairos international school hyderabad good?", posted on
the standard queue with `calculate_rectangles` on, width 1920, height 1080 and
`browser_screen_resolution_ratio` 1. The screenshot for that same task was then fetched
with the same width and height and `browser_screen_scale_factor` 1. Task
`11301500-3339-0066-0000-032eb7ab8d28`, results captured 2026-11-30 20:32 IST.

**The scale is right. The vertical position is not.**

- The image came back 1920 x 2471, so the width is exactly what was asked for. There is
  no 2x or scale-factor surprise, and no conversion is needed.
- The x coordinates line up. The first organic result reported `x` 402.5 and `width`
  652.02, and the result block in the image does start and end at those edges.
- The y coordinates do not. The first organic result (reddit.com) reported `y` 978 and
  `height` 189.33, so a crop at 1167. In the image, that same result ends around y 445.
  Cropping at 1167 lands most of the way down the *fifth* element, cutting through
  topschools.in.
- The page heights disagree. The last organic result's rectangle ends at y 2969.8, so
  the coordinates describe a page at least that tall. The image is 2471.

The x edges and the y 445 above were read off the image by eye, not measured; the
committed crop `rectangle-check/proof-at-claimed-rect.png` is that evidence. It is the
slice of the screenshot at the exact rectangle reported for the reddit.com result, and
it shows glassdoor.ie and topschools.in instead.

**Why.** The two calls are two separate renders of the page, and Google did not serve the
same page twice. The result data lists an `ai_overview` element at `y` 186 occupying 756
pixels. The screenshot has no AI overview at all; in its place is the single line "Can't
generate an AI overview right now. Try again later." Everything below is therefore about
720 pixels higher in the image than the coordinates claim.

This is not a width or scale factor that can be corrected for. No setting makes two
different renders agree, and holding the width and ratio at 1 on both calls — which was
the suggested fix — is exactly what was done here.

It is also not a rare edge case for this pipeline. An AI overview is the element most
likely to differ between renders, it is tall, it sits above everything, and the seed
Monthly Report labels most of its Reported Keywords "(AI Overview)".

**So the fallback is necessary.** Reading the picture is the only approach left that is
measured against the image actually being cropped. ADR 0014 is that decision; it reads
every result rather than only the yellowslate.com line.

### What this one run does not show

- **yellowslate.com was not on page one for this keyword**, so the crop was tested
  against the topmost organic result instead. That answers the pixel question, because
  alignment does not depend on which domain is picked, but it does not exercise the
  yellowslate-specific path end to end.
- **One keyword, one run.** One counterexample is enough to say the coordinates cannot be
  relied on. It does not measure how often the two renders disagree.

## Consequences

- `calculate_rectangles` doubles the base price of a SERP task, from $0.0006 to $0.0012
  on the standard queue, and the screenshot is a further $0.004. DataForSEO reported
  $0.0012 for the task and $0.0040 for the screenshot on this run, $0.0052 in all. That
  is the `cost` field in its responses, not an invoice. If rectangles are no longer used,
  that $0.0006 cannot be dropped after all: ADR 0014 still needs the rectangle heights.
- Screenshot URLs expire after one day, so images are downloaded during the Monthly Run.
  Task results stay fetchable for seven days, so a screenshot can be re-fetched for an
  already-paid task without paying for the search again.
- Because the two calls are separate renders, the Blog Ranking read from the result data
  can disagree with the screenshot beside it on the slide. The Blog Ranking is stated as
  text and the picture is evidence for it, so this is a real risk for a reviewer to
  catch, whatever crop method replaces this one.
- A result DataForSEO reports as not found means the Campus has dropped off the search
  entirely. That is a flag for a human, not a crop problem.
- Do not poll `task_get` while a task is still queued. DataForSEO answered the sixth poll
  with HTTP 403. Wait on `tasks_ready`, which is free, then fetch `task_get` once.

The experiment is at `.scratch/monthly-report-pipeline/check-dataforseo-rectangles.py`.
Run it with the saved `task_get.json` and `serp-full.png` in place and it redoes the
crops for free; delete those to call the API again.
