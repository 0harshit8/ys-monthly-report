# 04: Placement Screenshots, on whatever page the Campus is now on

**What to build:** Every Placement slide gets a real screenshot of the Yellow Slate page
for this month, cropped to the part of the page showing that Campus. The Campus is found
by its slug, wherever it is: if it has slipped off the first page the browser clicks
through pages until it finds it, and the run records which page and which position it
was on.

A Campus on page four is screenshotted on page four. The Monthly Report tells the truth.

**Blocked by:** 01

**Status:** ready-for-human

- [x] The Placement URL is read out of the seed Monthly Report and never changed by the
      run
- [x] The run opens the page in its own headless browser, which opens yellowslate.com
      and nothing else
- [x] The Campus is located by its anchor slug, not by matching text on the page
- [x] The screenshot is cropped to the Campus's own bounding box on the page
- [x] When the Campus is not on the first page, the run clicks through pages until it
      finds it, because the page controls carry no link and a page parameter does not
      work
- [x] The page number and position where the Campus was found are recorded for later
      comparison
- [x] A Campus that cannot be found on any page is recorded as not found, and that
      Monthly Report is flagged
- [x] The cropped image replaces the Placement Screenshot on that slide
- [x] The verify step fails the deck when a Placement slide has no Placement Screenshot,
      or still has the seed's one
- [x] Tests run against saved copies of real Yellow Slate listing pages, so the suite
      never touches the live site
- [x] Tests cover a Campus on page one, a Campus on a later page, and a Campus not found
      at all

## Comments

**2026-12-03, built.** 70 tests pass. The browser is `placements/yellowslate.py`, outside
`tools/` for the same reason `ranking/decodo.py` is. It opens the Placement URL read out
of the seed deck's own link, finds the Campus by the `/school/<city>/<slug>` anchor, and
cuts the picture to the box that Campus's own anchors span (ADR 0018, written because the
card's class name is a hashed Next.js module name that changes on every build and differs
between a listing page and a blog article).

Pagination is clicked, not fetched: measured on the live listing, the next arrow is an
icon whose click does nothing, while the numbered control beside the page being shown
always works, so the walk clicks the number and waits for the painted page number to
change. It stops after 15 pages, because the Hyderabad listing is 194 pages long and a
Campus that has left it must not cost 194 clicks.

The page and position are written to `output/<month>/placements.json` by the fetch half
and read back by the build half; that file is also the record ADR 0006 wants next month
to compare against. A Campus found on no page is written down as not found, keeps the
seed's picture, and flags the Monthly Report.

The three Kairos Placement slides (19, 20, 21) are now in the field map, with the
Campus's `yellowslate_slug`.

Tests run against two saved copies of the real Hyderabad listing, page one and page two,
with the browser told to refuse every request that is not a file on disk, so the suite
cannot reach yellowslate.com even by accident. They cover a Campus on page one, a Campus
on page two reached by clicking, a Campus on no page, the walk's page limit, two
near-identically named schools told apart by slug, and a URL that is not Yellow Slate's.

**Not done:** the two-axis code review was started but did not come back before the
session ran out, so nothing it found is in here. The crop was eyeballed once against the
live site (the Kairos card, correctly cut) and the fixtures have no CSS, so the box in
the offline tests is the one the browser measures, not the one a reader would see.
