# The Ranking Screenshot is cropped using DataForSEO's own coordinates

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

## Consequences

- The crop is exact and survives Google changing its layout, because the coordinates come
  from the same render as the picture.
- `calculate_rectangles` doubles the base price of a SERP task, from $0.0006 to $0.0012
  on the standard queue, and the screenshot is a further $0.004. About half a cent per
  Reported Keyword per month, so a few rupees a month in total. Cost is not a factor.
- **Unverified**: the documentation does not say that rectangle coordinates share a pixel
  space with the screenshot image. The screenshot takes its own width, height and scale
  factor. This has to be checked against one real keyword before the pipeline relies on
  it, holding the scale factor at 1 and matching the widths.
- Screenshot URLs expire after one day, so images are downloaded during the Monthly Run.
- A result DataForSEO reports as not found means the Campus has dropped off the search
  entirely. That is a flag for a human, not a crop problem.
