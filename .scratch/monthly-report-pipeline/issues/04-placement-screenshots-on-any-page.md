# 04: Placement Screenshots, on whatever page the Campus is now on

**What to build:** Every Placement slide gets a real screenshot of the Yellow Slate page
for this month, cropped to the part of the page showing that Campus. The Campus is found
by its slug, wherever it is: if it has slipped off the first page the browser clicks
through pages until it finds it, and the run records which page and which position it
was on.

A Campus on page four is screenshotted on page four. The Monthly Report tells the truth.

**Blocked by:** 01

**Status:** ready-for-agent

- [ ] The Placement URL is read out of the seed Monthly Report and never changed by the
      run
- [ ] The run opens the page in its own headless browser, which opens yellowslate.com
      and nothing else
- [ ] The Campus is located by its anchor slug, not by matching text on the page
- [ ] The screenshot is cropped to the Campus's own bounding box on the page
- [ ] When the Campus is not on the first page, the run clicks through pages until it
      finds it, because the page controls carry no link and a page parameter does not
      work
- [ ] The page number and position where the Campus was found are recorded for later
      comparison
- [ ] A Campus that cannot be found on any page is recorded as not found, and that
      Monthly Report is flagged
- [ ] The cropped image replaces the Placement Screenshot on that slide
- [ ] The verify step fails the deck when a Placement slide has no Placement Screenshot,
      or still has the seed's one
- [ ] Tests run against saved copies of real Yellow Slate listing pages, so the suite
      never touches the live site
- [ ] Tests cover a Campus on page one, a Campus on a later page, and a Campus not found
      at all
