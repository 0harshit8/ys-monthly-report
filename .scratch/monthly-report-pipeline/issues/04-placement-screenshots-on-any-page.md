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
on page two, a Campus on no page, the walk's page limit, two near-identically named
schools told apart by slug, the crop measured against the card element itself, and a URL
that is not Yellow Slate's.

**2026-12-03, after review.** Reviewed on both axes. Eight fixes, 73 tests pass.

**A Placement nobody looked at read as a Campus that had gone.** A browser that broke,
or a fetch half that never ran, left no entry in the placements file, and the build half
said "was not found on any page" — sending a reviewer to Yellow Slate to look for a
Campus that may be exactly where it was. The two now read differently, and the placements
file carries not-found entries rather than dropping them.

**The printed counts could both be wrong.** One Placement that failed to place lowered
the *Ranking* Screenshot count, and the Placement count was of what was attempted, never
of what landed. Counted apart now.

**"Opens yellowslate.com and nothing else" is now true of the assets too.** The page asks
Facebook, Microsoft Clarity, Google Tag Manager and Google Ads for things; only Yellow
Slate's own hosts are allowed to answer. Checked against the live listing: the card, its
photo and its fonts come out identical, because the photos are on Yellow Slate's own CDN.

**Nothing in the suite can start a real browser.** `fetch` reaches for the real one
whenever none is passed, so one test built with Placement slides and no stub would have
opened the live site. An autouse fixture refuses it.

Also: `read_placements` was reading a link nothing used, which made a slide with a broken
link skip the two checks it needed; the six-value tuple between the halves is a named
one; a local named `placements` no longer shadows the module; the unused `PNG_MAGIC` is
gone; and the field map keeps its own formatting instead of being re-dumped whole.

**Known gaps.** The click itself is not under test: the control is wired up by Yellow
Slate's own code, which a saved page does not carry, so the tests inject the page turn
and what is covered offline is the stop-when-there-is-no-such-page branch. That clicking
the *number* works and clicking the *next arrow* does not was measured by hand against
the live listing on 2026-12-03. The placements file is keyed by Client and placement
name, not by Campus, exactly as the crops file is: two Campuses of one Client sharing a
placement name would collide, which is issue 05's ground. And `playwright` is a new hard
dependency in a repo that declares none of its dependencies anywhere.
