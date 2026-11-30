# 03: Ranking Screenshot, cropped at the Yellow Slate result

**What to build:** The Blog Ranking slide gets a real Google results screenshot for this
month, cropped the way a person crops it by hand: from the top of the results down to
just past the Yellow Slate result. The Blog Ranking text on the same slide shows this
month's position.

The Reported Keyword comes from the seed deck and is never changed by the run.

**Blocked by:** 01, 02

**Status:** ready-for-agent

- [ ] The Reported Keyword is read out of the seed Monthly Report
- [ ] One DataForSEO task per Reported Keyword, standard queue, advanced result type,
      rectangle calculation on
- [ ] The screenshot for that same task is fetched and downloaded during the run, never
      linked to
- [ ] The image is cropped per ADR 0014: read the results out of the picture, group the
      matches that agree on one offset against DataForSEO's coordinates, and cut at the
      yellowslate.com rectangle's bottom plus that offset
- [ ] The Monthly Report is flagged, not cropped, when fewer than three different sites
      agree on the offset
- [ ] The cropped image replaces the Ranking Screenshot in the produced deck
- [ ] The Blog Ranking text on the slide shows this month's position
- [ ] The run never queries Google directly
- [ ] The verify step fails the deck when a Campus Block does not have exactly one
      Ranking Screenshot
- [ ] The verify step fails the deck when the Ranking Screenshot is the one from the seed
- [ ] Tests use a recorded DataForSEO response and a recorded screenshot image, so the
      suite is offline and free
- [ ] Tests cover a result at position 1 and a result further down the page, and assert
      the crop height differs

## Comments

**2026-11-30** — Not ready for an agent any more. Ticket 02 measured ADR 0010 and it is
rejected: DataForSEO's rectangle coordinates and its screenshot come from two separate
renders of the page, so the crop lands in the wrong place. The checkbox below is
therefore wrong as written:

> The image is cropped from the top of the page to the bottom of the rectangle for the
> yellowslate.com result

The replacement method has to be decided and written as an ADR before this is built.
ADR 0010's fallback — finding the yellowslate.com line inside the image — is the
candidate but has never been tried.

One knock-on for whoever picks this up: the Blog Ranking and the screenshot come from
two different renders, so they can disagree on the finished slide.

**2026-11-30, later** — Unblocked. ADR 0014 settles the crop method and it is measured:
seven of eight results agreed on the offset to within half a pixel, and the corrected
crop landed exactly where a person would cut it. The checkbox above is rewritten to
match, and a second one covers the guard.

Still untested, and worth knowing while building this: yellowslate.com was not on page
one from either India or Hyderabad, so its own site label has never been matched. ADR
0014 explains why that costs a vote rather than the crop.
