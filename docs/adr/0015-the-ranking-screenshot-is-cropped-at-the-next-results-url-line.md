---
status: superseded by ADR-0017
---

# The Ranking Screenshot is cropped at the next result's URL line

**Superseded 2026-12-02, and kept in full because its measurements are the evidence for
what replaced it.** Both rules tried against a delivered report failed: this one cuts a
whole result short on the two organic slides, and it has nothing to anchor on at all for
the five AI Overview ones. ADR 0017 has Claude read each screenshot and crop it, on the
grounds that a crop has no single correct value and never had one. Read the measurements
below; they are why.

**Scope, found 2026-12-02 after this was accepted: this covers the minority of slides.**
A real delivered report has seven Blog Ranking slides and five of them are the AI Overview
kind, where Yellow Slate is cited in Google's AI Overview and never appears in the organic
list at all. This rule needs an organic result to anchor on, so on those five it has
nothing to find. It is correct for the two organic slides and unchanged for them. The AI
Overview crop is an open problem, described at the end of this file and in
`.scratch/monthly-report-pipeline/blog-ranking-slide-rules.md`.

The crop reads the picture and nothing else. No provider's coordinates are involved.

Every organic result on a Google results page carries a line showing its address, sitting
under the site's name and above the blue title. Find the line holding the whole target
domain, take the next address line below it, and cut just above that result's site name.
That is the bottom edge. The top edge is the top of the image, as before.

This replaces ADR 0014, which corrected DataForSEO's rectangle origin by reading the
picture but still took each result's *height* from the rectangles. The rectangles were
the last thing tying the crop to one provider, and that provider cannot reliably see
yellowslate.com at all (open-questions.md). Reading the picture for the bottom edge too
removes the tie, so whichever provider supplies the screenshot, the crop is unchanged.

## How the address lines are told apart

Snippet text, email addresses and the "More results from ..." footer all look like
addresses. The real ones share a left edge, because they sit in one column; the impostors
do not. Keep the lines at the column's x, within three pixels, and drop the rest.

A site whose name *is* its domain, such as `topschools.in`, puts two lines in that
column. Lines closer together than a result is tall are treated as one result.

Matching uses the **whole** domain, not the registrable name ADR 0014 matched on.
`kairosinternationalschool` appears in 26 lines of one page; `kairosinternationalschool.com`
appears in one.

## Why this is safer than what it replaces

The cut always lands immediately above a real result's site name. The worst thing a
missed line can do is include one extra result. ADR 0010's method cut *through* the
middle of the page and showed a different result entirely; that failure cannot happen
here, because the bottom edge is never a computed number — it is a line that was read.

Only the target's own address line has to be read correctly. Everything below it is found
by the column rule, which needs no text at all. On the one page where the next result's
domain was misread (`kalrosinternationalschool.com`, an l for an i), the crop was still
exact.

## Considered Options

Keeping ADR 0014 as it stands was rejected because it cannot survive a provider change.
It is otherwise sound, and its consensus-offset method is still the only way to use
rectangles if a provider's ever do line up.

Cutting a fixed distance below the target was rejected: result heights vary with the
number of snippet lines, measured here between 125 and 202 pixels.

Cutting at the target's own last snippet line was rejected because OCR gives no way to
tell a result's last line from its next-to-last one. The following result's site name is
unambiguous.

## Consequences

- `calculate_rectangles` is no longer needed. That is $0.0006 per keyword saved, and one
  fewer reason to stay with DataForSEO.
- The run keeps the Windows OCR dependency from ADR 0014 (`Windows.Media.Ocr`), which it
  already had for the PowerPoint export (ADR 0012).
- The Monthly Report is flagged, not cropped, when the target's address line is not found
  exactly once, or when no address line is found below it.
- A flag also fires when the gap to the next result is more than 1.6 times the page's
  usual gap. This cannot tell a missed line from an innocent "People also ask" block
  sitting between the two results, so it will flag some pages that were cropped
  correctly. It is a flag for a human, not a failure.
- If the Yellow Slate result is the last one visible in the screenshot, there is nothing
  below it to cut above, and the keyword is flagged. How often that happens depends on
  the screenshot's height, which is the provider's to set.

## Measured

Six saved pages: five DataForSEO screenshots from issue 02, and one Decodo screenshot.
All OCR is local, so re-measuring costs nothing. `crop-by-ocr.py` reproduces it.

| page | organic results | address-like lines | in the column | found in the picture |
|---|---|---|---|---|
| admission-run | 8 | 15 | 8 | 8 |
| hyderabad-run-1 | 8 | 8 | 6 | 6 |
| hyderabad-run-2 | 8 | 7 | 6 | 6 |
| india-run | 8 | 9 | 7 | 7 |
| reviews-ai-run | 9 | 8 | 7 | 7 |
| decodo kairos | 7 | 6 | 5 | 5 |

The column rule removed every impostor and no real line, on all six pages. On
admission-run it cut 15 candidates to exactly the 8 results, discarding two email
addresses, a phone-number line and two snippet mentions.

**Every result visible in the picture had a readable address line.** The results not
found were below the bottom of the screenshot: on each page the last address line sits
about 300 pixels above the image's bottom edge, which falls in the middle of a result.
admission-run is the check on that reading — its image is 3503 pixels tall rather than
about 2400, and it found all eight.

The gap between consecutive address lines is 148 pixels on most results, 125 to 202
across all of them. The large gaps are interleaved page elements: 343, 601, 602, 875 and
1266 pixels, each one a "People also ask" or video block.

### The crop itself

On the Decodo page, where yellowslate.com genuinely ranks, the target's address line was
found at y=2345 and the next result's at y=2493, whose site name sits at y=2473. The crop
ran 0 to 2465 of a 4029-pixel image: search box, AI overview, Justdial, People also ask,
Facebook, then the Yellow Slate result, ending after its snippet and before the next
result's icon. `rectangle-check/ocr-only-crop.png` and `ocr-only-crop-boundary.png` are
committed as the evidence.

### What this does not show

- **One page where Yellow Slate actually ranks.** The other five pages did not have it,
  so the target-matching path has been exercised once.
- **The flag has never fired on a real run.** Both guards are reasoned from the measured
  gaps, not observed.
- **Mobile pages were not tested**, and their layout has a different column.
- The Decodo page put yellowslate.com in the organic list twice, at positions 3 and 10,
  with one address line in the picture. Which one a Blog Ranking means is open
  (open-questions.md); the crop matched the one that is visible and did the right thing,
  but it would not notice if the other were the one wanted.

## Measured against a delivered report, 2026-12-02

The six pages above were all the organic shape, which is why the rule looked complete.
A real delivered report, `Aachi Global School monthly report.pptx`, says otherwise. Its
images were re-extracted from `ppt/media/` and read directly.

| slides | kind | Yellow Slate appears as | image width |
|---|---|---|---|
| 11, 14 | ( After School's Website ) | an organic result | 1188, 1171 |
| 10, 12, 13, 15, 16 | ( AI Overview ) | a citation chip and a sources-panel card | 1402 to 1441 |

Three things follow, and only the first was known.

**The AI Overview slides have no organic list in the picture at all.** Slide 10's crop
runs from the search box into the overview's "Campus Overview & Ratings" section and
stops there. Yellow Slate is in the right-hand sources panel, first and third card. There
is no address line to match and no next result to cut above, so this ADR's rule cannot
produce that picture. Whatever rule does will have to anchor on the sources panel.

**The width is part of the crop, and this ADR never decided it.** The AI Overview slides
are cut at about 1410 to 1441 pixels so the sources panel stays in frame; the organic
slides are cut at about 1180, which drops it. This file only ever decided the bottom edge.

**On the organic slides the real crop keeps the result after Yellow Slate, in full.**
Slide 11 shows aachiglobalschool.com, then yellowslate.com, then aachiglobalschool.com
again with its whole snippet, ending at "Read more". This rule cuts just above that third
result's site name, so it produces a shorter picture than the delivered report does. The
label is "( After School's Website )", and the third result is what shows the Yellow
Slate blog sitting between two of the school's own pages, so the extra result may be the
point rather than slack. One report from one Client is not enough to say which, and
ADR 0014's own measurement came from a different seed deck that stopped at the target.

### How short, exactly, and what fixing it would cost

Running `crop-by-ocr.py` on the two delivered organic slides:

| slide | this rule cuts at | the delivered crop is | short by |
|---|---|---|---|
| 11 | 420 | 565 | 145 |
| 14 | 399 | 549 | 150 |

One whole result each time, 2 of 2. So on the organic case this rule reliably produces a
picture shorter than the one the Client is sent.

The fix looks like one word — take the **second** address line below the target, not the
first — and it is not. The guard compares the reach to 1.6 times the page's usual gap,
and the second line is two gaps away, so under that rule the guard fires on **every**
target, all 24 on the saved pages. Retuning it is required, not optional.

Two retunings were measured on the 24 targets: doubling the threshold, and flagging when
either of the two gaps is odd on its own. They agree exactly and both flag **12 of 24**.
The current one-line rule flags 7 of 29 on the same pages. So the fix roughly doubles how
often a keyword goes to a human instead of being cropped.

That may be the wrong way to read it. The flags come from a "People also ask" or video
block sitting between the two results — and if the convention really is "show through the
end of the result after Yellow Slate", a person cropping by hand would have included that
block too, and the taller crop is correct rather than suspect. No delivered slide has
that shape, so this is not settled either way.

Until it is, this rule is right about *where a result ends*, measured wrong about *which
result the picture should end on*, and unchanged, because changing it trades a known
small error for an unmeasured flag rate.
