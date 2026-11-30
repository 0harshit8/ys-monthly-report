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
- [ ] The image is cropped from the top of the page to the bottom of the rectangle for
      the yellowslate.com result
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
