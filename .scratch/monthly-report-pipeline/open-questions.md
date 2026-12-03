# Open questions — monthly report pipeline design

Settled decisions live in `GLOSSARY.md` and `docs/adr/`. This file is only what is still
unknown.

## Closed

- **Keyword sourcing.** An existing Monthly Report is the input; the Keyword Sheet is a
  reference a person consults when swapping a keyword, and feeds nothing. Blog Rankings
  come from DataForSEO. ADR 0006.
- **Which previous report.** Any month's report for that Client will do as the seed, not
  strictly last month's.
- **Visibility 1011.** Comes from the Master Report.
- **Output format.** PowerPoint in, PowerPoint out, no Google at all. ADR 0008.
- **What the Client actually receives.** Confirmed with their team 2026-11-30: the deck
  is built as `.pptx`, exported to PDF, and the PDF is emailed. The run writes both.
  ADR 0012.
- **Review and delivery.** A list with flags; a human sends. Drafts deferred. ADR 0007,
  ADR 0009.
- **Finding the fields.** Claude maps each deck once, the script uses the map. ADR 0011.
- **Google screenshots.** One Ranking Screenshot per Campus Block, on the Blog Ranking
  slide. Placement Screenshots are Yellow Slate pages. ADR 0002.
- **Search location.** Settled 2026-11-30: the Campus's **city**, not the country and not
  the locality. The location follows the school, so a Campus in Hyderabad is searched
  from Hyderabad (DataForSEO city code 1007740) and a Campus elsewhere from its own city.
  Country-level results were measurably the wrong ones. Not yet wired: nothing in the
  inputs states a Campus's city. The Master Report carries `Area`, which is the locality
  ("Financial District"), not the city, so the city has to come from somewhere - a field
  per Client, a locality-to-city lookup, or the field map. That is a build detail, not an
  open design question.

## Blocking a spec

- **Does DataForSEO see the same Google Yellow Slate sees?** Two runs of the same
  keyword, same Hyderabad location code, same language and device, 17 minutes apart on
  2026-11-30, shared only two of eight sites. Six sites in the later run had never
  appeared before. Over three runs yellowslate.com never appeared at all, while the same
  keyword searched in an ordinary incognito browser put Yellow Slate third. ADR 0002 has
  every Blog Ranking coming from DataForSEO, so if its view does not match what a person
  sees, the number printed in a Monthly Report will not match what the Client finds when
  they check. This blocks trusting any Blog Ranking, not just the screenshot. Nothing has
  been ruled in or out yet: candidates are timing on a volatile query, DataForSEO's
  datacenter addresses being treated differently by Google, and a locale difference the
  check_url does not show. The crop method (ADR 0014) is unaffected - it measured the
  same offset a third time.
  **Narrowed 2026-11-30.** A second keyword behaves the same way, so this is not one
  volatile keyword: it is the source. "Kairos International School reviews" run twice,
  4 minutes 45 seconds apart, identical parameters, shared one domain out of five.
  yellowslate.com was 3rd *and* 4th in the first run and absent from the second. So
  Yellow Slate does rank, the "(Top)" labels are not necessarily stale, and the real
  problem is that a single DataForSEO query is not a reliable measurement of a ranking.
  What a Monthly Report would print depends on which minute the run happens to ask.
  Undecided: whether to query each Reported Keyword several times and take the
  consensus (three runs is still well under a dollar a month at this scale), whether
  the Live endpoint behaves differently, or whether to accept one run and flag. This
  has to be settled before ticket 03, because it decides what a Blog Ranking even means.
  **Narrowed again 2026-12-01, and the cheap fixes are exhausted.** Every setting worth
  trying has been tried on "Is kairos international school hyderabad good?", which the
  user sees at position 3 in an ordinary incognito browser. Ten DataForSEO attempts, none
  showing yellowslate.com: three locations queried in the same minute (city, sub-district
  Serilingampalli, neighbourhood Financial District), `se_domain` set to google.co.in,
  the high-priority queue, and the Live endpoint. The raw HTML rules out a parsing bug.
  What remains is that Google serves DataForSEO's infrastructure a different page than it
  serves a home connection, which is not a setting anyone can change. The options left are
  a provider using residential addresses, or taking the ranking number from Google Search
  Console (free, official, real impressions) and keeping DataForSEO only for the picture.
  Search Console would cross the spec's "no Google account, no OAuth" non-goal, gives an
  average position over a period rather than a snapshot, and may omit queries with too few
  impressions. That is a decision for Yellow Slate.
  **The "cheap fixes are exhausted" claim above is wrong, corrected 2026-12-01.** One
  setting had never been changed: every one of those ten attempts was `device: "desktop"`.
  On `device: "mobile"` the same keyword returns five Yellow Slate short videos as the
  fifth item on the page - see the Measured entry below. So Google was not hiding Yellow
  Slate from DataForSEO's addresses on this keyword; the desktop page genuinely has no
  Yellow Slate on it, and the phone page does. No residential provider and no Search
  Console account is needed to see it. What is still open is whether mobile is reliably
  better or was lucky once, since a single query of either device remains a coin toss.
  **Answered 2026-12-01 by a second provider.** serper.dev returns `yellowslate.com` as
  organic **#3** on this keyword, on every one of four runs, which is exactly where the user
  sees it in an incognito browser. The same holds on the other two keywords. So Google was
  never hiding Yellow Slate: DataForSEO's desktop view was simply wrong, and the device was
  a red herring. See the Measured entry below. What is left is not "can a provider see it"
  but which provider the pipeline reads organic positions from, and that Serper cannot
  supply the AI overview or the screenshot.
  **Settled 2026-12-02: Decodo. ADR 0016.** It agrees with the browser on all three
  tracked keywords, and on "Kairos International School admission" it finds Yellow Slate
  at #4 where DataForSEO returned eight results with none. Unlike Serper it also supplies
  the screenshot and a filled-in AI overview, from the same single search, so one provider
  covers everything the report needs. Three runs minutes apart returned identical
  positions. DataForSEO is removed: its credentials, its experiment script and its raw
  responses are deleted, and ADRs 0002, 0010 and 0014 are kept as superseded history.
  **What is still open is the part this never answered: run-to-run stability over a day.**
  Only minutes-apart runs have been compared, and the position moved from #3 to #4
  between two days. That is normal Google movement, but the day-long repeat test is the
  one that disqualified DataForSEO and it has not been run against Decodo. The build was
  allowed to proceed without it, deliberately.

- **What does the report do about AI overviews?** The seed Monthly Report labels most of
  its Reported Keywords "(AI Overview)", which reads as though the thing being reported is
  that Yellow Slate's content is cited in Google's AI overview rather than ranked as a
  blue link. The pipeline currently cannot see that at all. DataForSEO returns the AI
  overview as an empty placeholder - `asynchronous_ai_overview: true`, no text, no
  references - unless `load_async_ai_overview` is set, which costs an extra $0.002 per
  keyword. So today the run cannot say whether Yellow Slate is cited, cannot screenshot
  the citation, and cannot produce the "(AI Overview)" label the existing reports carry.
  Three things need deciding together: whether a Blog Ranking means an organic position
  or an AI overview citation or both; whether to pay for the AI overview content; and
  what the Ranking Screenshot shows when the answer is a citation rather than a result.
  **Narrowed 2026-11-30 by paying for one.** The first two are close to answered and the
  third got worse. `load_async_ai_overview` works and is cheap, and the Yellow Slate blog
  really is cited, so "(AI Overview)" is a real thing the report can measure. But Google
  rendered the AI overview **collapsed** in that run, behind a "Show more" button, and the
  sources panel showed Facebook, AmbitionBox and an "AmbitionBox +8" badge with Yellow
  Slate hidden inside it. It was wrong to read that as a rule: the seed deck's own
  screenshots show Yellow Slate visible in the panel with "Show more" still unexpanded.
  What the run actually caught is the panel being as unstable as the organic results.
  **Answered 2026-11-30 by looking at the seed deck's own screenshots** - see the entry
  below. The slide shows the sources panel: Yellow Slate appears as a card in the
  right-hand panel, and the crop runs down to just past it. No expanding was needed. What
  is left is narrower and is a build question, not a design one: DataForSEO publishes no
  rectangle for that panel, so the crop has to find it in the picture, and the panel only
  lists three sites at a time, so whether Yellow Slate is among them varies run to run.

Nothing else. Everything that blocked a spec is now recorded in `docs/adr/`.

## To verify during the build, not before

- Does exporting at screen intent instead of print bring an oversized PDF under 25 MB?
  `ExportAsFixedFormat` with `ppFixedFormatIntentScreen` is the lever, but it could not be
  called over COM from PowerShell (type mismatch) and needs pywin32 or VBA to try. Worth
  knowing only if a real PDF comes out too big.

## Measured

- **Five browser searches, no CAPTCHA - but the browser is volatile too.** Measured
  2026-12-01, all three keywords plus a repeat, in Claude's browser pane on this machine,
  back to back in about a minute. `blocked` was false on every one: no `/sorry/`
  redirect, no reCAPTCHA, no "unusual traffic". Probe kept at `google-probe.js`.

  | Keyword | Browser | Serper | DataForSEO desktop |
  |---|---|---|---|
  | "Is kairos... good?" run 1 | yellowslate.com ~3, AI overview **yes** | 3 | absent |
  | "Is kairos... good?" run 2 | yellowslate.com ~2, AI overview **no** | 3 | absent |
  | "Kairos... reviews" | yellowslate.com ~3, AI overview yes | 4 | 3 and 4, once |
  | "Kairos... admission" | yellowslate.com ~7, AI overview yes | 3 | absent |

  Two corrections to the entry below, which was written off one run and was too cheerful.
  **A browser is not a stable oracle either.** The same keyword a minute apart moved
  yellowslate.com from ~3 to ~2, and the AI overview was present on the first run and
  **absent from the second**. Mentions of the brand anywhere on the page fell from 21 to 9.
  So "take the number from the page you screenshot" stays right, but nobody should expect
  two browser runs to agree on the number either. What held across every source and every
  run is weaker and more useful: **yellowslate.com was present every time.** Present-or-
  absent is reliable; the exact integer is not, from any source.
  **The rank numbers above are approximate, and the reason matters.** Counting the grey
  display URLs counts **sitelinks** as separate results. On "admission" the school's own
  site contributes six of them, which is why the browser says ~7 where Serper says 3. They
  are describing the same page. Any real implementation has to count result containers,
  not `cite` elements - or read the printed rank off the picture, which is the point of
  using a browser at all.

- **The CAPTCHA that ADR 0002 feared did not appear, and will not be solved if it does.**
  ADR 0002 rejected Google on two grounds: it breaches Google's terms, and it runs into
  CAPTCHAs. The second ground is now measured and looks weak at this scale - five searches
  in a minute from a home connection, zero challenges. The first ground is untouched and is
  still Yellow Slate's decision.
  The honest reason CAPTCHAs are unlikely here is **volume**. The Monthly Run does roughly
  one search per Campus per Reported Keyword, once a month - tens of searches, not
  thousands. That is indistinguishable from a person. The risk is not the steady state, it
  is a developer re-running the pipeline fifty times in an afternoon while building it.
  What to do about it, in order:
  1. **Stay at human volume.** Cache every page during development and re-run against the
     cached copy, so a build session costs one real search per keyword, not fifty.
  2. **Pace the run.** A few seconds between searches, and never in parallel.
  3. **Detect and stop.** `google-probe.js` returns `blocked: true` on a `/sorry/` redirect
     or an "unusual traffic" page. The run must treat that as a hard stop for that keyword,
     not retry in a loop - retrying is what turns one challenge into a blocked address.
  4. **Fall back, do not fight.** On `blocked`, keep the ranking from Decodo and flag the
     slide for a human to screenshot. The report still goes out; one picture is missing and
     someone knows why.
  **Not an option: solving or bypassing the CAPTCHA.** No solver service, no stealth
  plugin, no fingerprint spoofing. That is circumventing a bot check, which is exactly
  what Google's terms forbid and what ADR 0002 declined to do. If Google starts
  challenging the run regularly, that is Google saying no, and the answer is to go back to
  the paid APIs that are licensed to do this - which is what Decodo is for.
  Not measured: anything at real volume, anything from a datacenter address, and whether a
  headless browser is challenged where this headed one was not. That last is the one that
  would actually decide it, because a server is where the pipeline will run.

- **A real browser sees the whole page, and gives the crop for free.** Measured 2026-12-01
  in Claude's browser pane on this machine, on "Is kairos international school hyderabad
  good?" - the keyword DataForSEO desktop never saw Yellow Slate on. No CAPTCHA, no consent
  wall, no sign-in. One plain `google.com/search?q=` request.

  | | Real browser | Serper | DataForSEO desktop |
  |---|---|---|---|
  | yellowslate.com blue link | **#3** | **#3** | absent, 10 attempts |
  | AI overview | expanded, Yellow Slate cited inline and in the sources panel | not returned at all | placeholder unless paid, then often collapsed |
  | Short videos carousel | 4 Yellow Slate videos | not returned | desktop no, mobile yes |
  | Exact crop pixel | yes, from the DOM | n/a | no - the rejected ADR 0010 |

  The browser agrees with Serper and with what the user sees in incognito. That is three
  independent sources against DataForSEO's desktop view, so DataForSEO desktop is simply
  wrong on this keyword rather than seeing a different-but-real Google.

  The real prize is the last row. ADR 0010 was rejected because DataForSEO's coordinates and
  its screenshot are **two separate renders**, off by about 716 pixels, and ADR 0014 exists
  only to recover that offset by reading site names out of the image. A browser has one
  render. `getBoundingClientRect()` gives the Yellow Slate result's exact y, and the
  screenshot is of that same page, so the offset is zero by construction and no OCR step is
  needed. Measured on this page at 1280 wide: yellowslate.com's blue link at y=2503, lowest
  "Yellow Slate" anywhere on the page at y=3865. Both are the numbers ADR 0014 works to
  estimate.

  Three gotchas found while testing, all of which would have produced wrong output silently:
  - **Do not pass `num`.** With `&num=20` the page came back in a degraded layout with no
    yellowslate.com blue link at all - only videos and AI overview citations. Removing it
    put yellowslate.com back at #3. Google deprecated `num`; passing it changes the page.
  - **A taller viewport grows the page.** Setting the viewport to 4700 high to capture the
    whole page in one shot made Google lazy-load more results: the page went from 4569 to
    6164 pixels and the lowest Yellow Slate from 3865 to 5070. Sizing the window to the page
    chases its own tail. Crop to the target instead, or scroll and stitch.
  - **Pin the colour scheme.** One capture came back in dark mode. The seed deck is light,
    so this has to be forced or months will not match.

  Not measured: whether it survives being run monthly and unattended (this was one search,
  by hand), the other two keywords, the searcher's own location (the "Hyderabad, Telangana"
  text on the page is the school's address, not proof of where the search ran from), and
  whether a headless browser on a server behaves like this one on a home connection - that
  last is the whole question, since DataForSEO's problem was its addresses.
  **Not a technical finding, and it decides this:** ADR 0002 rejected automating Google
  Search because it breaches Google's terms and runs into CAPTCHAs. Nothing measured here
  changes the terms. It is Yellow Slate's call, not a build detail.

- **Serper is not used, and its scripts are deleted.** 2026-12-03. `serper-check.py`,
  `serper-blocks.py` and their saved responses are gone, along with the `SERPER_API_KEY`
  that ran them and the `.env` file that held it. ADR 0016 records why Serper was not
  chosen. The two entries below are the measurements those scripts produced, kept as the
  evidence for that decision.

- **serper.dev sees Yellow Slate on all three keywords, where DataForSEO desktop saw none.**
  Measured 2026-12-01 by `serper-check.py`: 12 credits of the free 2500, **$0**. Three
  keywords x desktop and mobile x two back-to-back runs each, `location: "Hyderabad,
  Telangana, India"`, `gl: "in"`, `hl: "en"`, `num: 20`. One credit per query.

  | Keyword | yellowslate.com | also on the page |
  |---|---|---|
  | "Is kairos international school hyderabad good?" | **organic 3**, all 4 runs | `facebook.com/YellowSlateIndia` at 7-10, a YouTube Short at 6 |
  | "Kairos International School reviews" | **organic 4** (5 in one run), all 4 runs | `facebook.com/YellowSlateIndia` at 8 |
  | "Kairos International School admission" | **organic 3**, all 4 runs | directly under `kairosinternationalschool.com` at 1-2 |

  Two findings. First, the first row is the keyword DataForSEO showed zero `yellowslate`
  hits on across ten desktop attempts, raw HTML included, and Serper puts it third - the
  same position the user reported from an ordinary incognito browser. So the earlier reading
  that "Google serves DataForSEO's infrastructure a different page" was right about the
  symptom and wrong about the cause being unfixable: another provider on datacenter
  addresses sees the human's page. Second, the third row restores the seed deck's
  "(After school website)" label: yellowslate.com sits immediately below the school's own
  site, which is what that label describes, and DataForSEO had found only a Facebook image.

  Stability is the other half, and it is much better. Back-to-back runs shared 7/7 and 4/4
  domains on two keywords on both devices; only "reviews" on desktop wobbled, at 3/7.
  `yellowslate.com` was present in **all 12 runs** regardless. Against DataForSEO's one
  domain out of five between two runs, a single Serper query looks like a usable
  measurement.

  What Serper does not give. The response carries only `organic` and `credits` - no AI
  overview, no images carousel, no video carousel, no knowledge graph - and there is no
  screenshot endpoint. `num: 20` still returned at most 10 results. So Serper can answer
  "what position" but nothing about the five "(AI Overview)" slides, and the Ranking
  Screenshot still has to come from DataForSEO or a real browser.
  Not measured: whether `device: "mobile"` is honoured. Serper echoes it back in
  `searchParameters`, but the mobile results were all but identical to desktop and showed
  none of the short-video carousel DataForSEO's mobile run found, so the echo is acceptance,
  not proof. Also not measured: more than two runs, any other keyword, and any other
  Client.
- **Serper's /videos endpoint explains the deck's "videos Ranking on top" label, and
  /images is not a screenshot.** Measured 2026-12-01 by `serper-blocks.py`: 6 credits of
  the free 2500, **$0**. Serper's /search returns organic results only, so the images and
  video carousels were fetched from their own endpoints.

  | Keyword | /images Yellow Slate | /videos Yellow Slate |
  |---|---|---|
  | "Is kairos international school hyderabad good?" | 4 of 10 | **9 of 10** |
  | "Kairos International School reviews" | 5 of 10 | **9 of 10** |
  | "Kairos International School admission" | 3 of 10 | 4 of 10 |

  The /videos column is the finding. Nine of the ten video results on two keywords are
  Yellow Slate's own YouTube Shorts, parent-interview videos and Instagram Reels. Slide 17
  of the seed deck is titled "videos Ranking on top", which was recorded above as an
  oddity because its picture is an AI overview shot. The label was never describing its
  own picture - it was describing this, and it is accurate.
  So the "(Top)" label on "Is kairos international school hyderabad good?" has a second
  reading that costs one credit to check: Yellow Slate is top of the video results while
  being 3rd organic.

  **/images does not answer the screenshot question.** Each result carries `imageUrl`,
  `thumbnailUrl`, `imageWidth`/`imageHeight`, `source`, `domain` and `link` - these are
  images found on the web, four to five of them Yellow Slate's own blog pictures. There is
  no picture of the results page anywhere in the response. The Ranking Screenshot still has
  to come from DataForSEO's screenshot or a real browser; Serper has no screenshot endpoint
  at all.

  **These two endpoints are the cheap answer to the four-identities problem.** /videos
  surfaces the YouTube and Instagram identities and /images the blog pictures, so all four
  identities are now measurable for 3 credits per keyword instead of being invisible to a
  domain match.
  One trap: several /videos results come back as `google.com/goto?url=...` with the real
  URL unresolved - 3 of the top 6 on each keyword - which is the same failure DataForSEO
  shows on `priority: 2`. Titles stay readable, so match on the title there, not the
  domain. Serper documents no `resolve_goto_urls` equivalent.
  Not measured: whether these counts are as stable run to run as the organic ones (one run
  each), and whether a video or image carousel actually appears on the page a human sees -
  a result from the /videos endpoint is not proof Google rendered a video block.

- **A phone profile sees Yellow Slate where desktop cannot.** Measured 2026-12-01,
  $0.0066, by `mobile-check.py`: the three keywords already measured on desktop, posted in
  the same minute, `device: "mobile"`, Hyderabad 1007740, AI overview loaded, one run each,
  no screenshot. The queued path only - `task_post`, `tasks_ready`, `task_get/advanced`,
  priority 1.

  | Keyword | Yellow Slate on mobile |
  |---|---|
  | "Is kairos international school hyderabad good?" | 5 short videos at rank_absolute 5 |
  | "Kairos International School reviews" | AI overview citation, `yellowslate.com` organic at 5, youtube.com organic at 10, 4 videos at 11 |
  | "Kairos International School admission" | nowhere on the page |

  The first row is the finding. That keyword had shown `yellowslate` zero times across ten
  desktop attempts, raw HTML included, and the deck labels it "(Top)". On mobile it is a
  `short_videos` carousel, fifth item on the page: two YouTube Shorts and two Instagram
  Reels under "Yellow Slate Hyderabad", plus one more Short. Desktop was not being served
  that block at all, which is why no desktop setting could reveal it.
  Two consequences for ticket 03. The "(Top)" label and slide 17's "videos Ranking on top"
  both make sense if the deck's screenshots were taken on a phone, so the labels are
  describing a page the pipeline has never looked at. And matching on the domain
  `yellowslate.com` finds **nothing** on that keyword - every hit is youtube.com or
  instagram.com - which makes the four-identities question the main blocker rather than a
  side note.
  Not measured: whether mobile is reliably better or was lucky once (one run each, and the
  source is volatile by the entry below), whether a mobile screenshot can show that video
  carousel well enough to crop, and what the crop offset is on mobile.
- **DataForSEO's rectangles cannot be used to crop its screenshot.** Measured 2026-11-30
  on one real keyword, $0.0052. The scale is fine; the vertical position is not, because
  the result data and the screenshot are two separate renders of the page. ADR 0010 is
  rejected and carries the numbers. **Closed 2026-12-02 by ADR 0017, which ends the
  search for a crop rule rather than finding one:** two attempts were written and both
  failed against a delivered report, so Claude now looks at each screenshot and crops it.
  ADR 0015 holds the measurements that killed the rule-based approach.
- **Reading the picture recovers the offset the coordinates get wrong.** Measured
  2026-11-30 on two runs of one keyword, $0.0104 in all. Each organic result is found in
  the image by its site name, every match is a candidate offset, and the largest group
  that agrees corrects the crop. Both runs landed the crop where a person would cut it,
  on visibly different pages. ADR 0014. Untested: yellowslate.com's own label, and any
  page where the two renders differ mid-way down.
- **Yellow Slate does not rank for the seed deck's "(Top)" keyword.** "Is kairos
  international school hyderabad good?" returned no yellowslate.com result on page one
  from either India or Hyderabad on 2026-11-30. The seed Monthly Report labels it "(Top)",
  so either that label is stale or it means something other than a Blog Ranking. Worth
  settling before the Reported Keywords are trusted: it is the difference between a
  Campus that has slipped and a label nobody maintains.
  Updated after a third run: the same keyword searched by hand in an incognito browser
  on 2026-11-30 put yellowslate.com third. So the label is not necessarily stale, and the
  question moves to why DataForSEO cannot see it - see the blocking question above.
- **The same keyword returns a different page minutes later.** Measured 2026-11-30.
  Three runs of "Is kairos international school hyderabad good?": India 20:32 IST,
  Hyderabad 21:02, Hyderabad 21:19. The two Hyderabad runs used identical parameters and
  shared only `reddit.com` and `facebook.com` out of eight results each; the third run
  returned `kairosinternationalschool.com`, `thestaffroom.in`, `careers360`, `classhud`,
  `ambitionbox` and `tracxn`, none of which had appeared before. All three carried an AI
  overview. The crop correction held across all three: offsets -715.8, -716.3 and -716.5,
  agreed by seven sites each time. So the method is stable and the underlying data is not.
  Raw results and images for each run are under `rectangle-check/`.
- **One rule makes every Ranking Screenshot in the seed deck.** All eight were pulled out
  of the Kairos seed `.pptx` and looked at on 2026-11-30. The rule is: crop from the top
  of the page down to just past the **lowest place the words "Yellow Slate" appear**. The
  bracket in each slide title only says where that was.

  | Slides | Label | Where Yellow Slate is |
  |---|---|---|
  | 10, 11, 14, 16, 17 | "(AI Overview)" | a card in the right-hand sources panel, usually with a "Yellow Slate +N" chip inline in the text |
  | 12, 13 | "(After school website)" | an organic result, below the school's own site |
  | 15 | "(Top)" | the first organic result |

  Three of the five AI overview shots still show "Show more" unexpanded, and Yellow Slate
  is visible anyway because it is in the sources panel. So nobody expanded anything; these
  really are plain screenshots.
  Consequences for ticket 03. The crop target is not always an organic result, and on five
  of the eight it is a panel card DataForSEO gives no rectangle for. ADR 0014 already
  handles this without change, because it finds results by reading the picture and "Yellow
  Slate" is text in that panel too; the rule becomes "crop below the lowest Yellow Slate
  match". What it cannot supply there is a height, since heights come from the organic
  rectangles. And the panel shows only three sources at a time, so whether Yellow Slate is
  one of them changes between runs: the deck's slide 11 shows Justdial, AmbitionBox and
  Yellow Slate, while the paid run of that same keyword showed Facebook, AmbitionBox and a
  "+8" badge with Yellow Slate hidden inside it.
  Two oddities worth knowing. Slide 17 is titled "videos Ranking on top" but its picture is
  the same AI overview shot as slide 11, for the same keyword, so that label does not
  describe its own image. And several shots show the location as "Serilingampalle (M),
  Telangana", a mandal rather than Hyderabad city, so part of any difference between the
  old screenshots and new ones is the search location, not ranking movement. Widths run
  from 1060 to 1567 pixels, so there was never a fixed capture size to match.
- **"(AI Overview)" means the Yellow Slate blog is cited in Google's AI answer.**
  Measured 2026-11-30 by setting `load_async_ai_overview` on "Kairos International School
  reviews" from Hyderabad. The AI overview came back real rather than a placeholder: 5216
  characters of text and 10 distinct references, one of them
  `yellowslate.com/blog/kairos-international-school-hyderabad-review-parent-perceptive`.
  Two of the other references are Yellow Slate's own YouTube parent-interview videos,
  which matches the seed deck's "videos Ranking on top" slide. So the deck's labels
  describe citations, not organic positions, and they are accurate.
  On this same page yellowslate.com was **not** among the nine organic results at all.
  For this keyword Yellow Slate's entire presence is the citation. A pipeline that only
  reads organic results would report the Campus as not ranking.
- **Loading the AI overview nearly removes the crop offset.** Same run. With the AI
  overview fetched it rendered in the picture too, and the offset fell from about -716
  pixels to **-11.5**, agreed by seven sites. That confirms the cause recorded above: the
  gap was the unfetched placeholder's reserved height. It does not make ADR 0010 usable
  again - -11.5 is still not zero, and the correction is what measures it - but it means
  the keywords worth paying for the AI overview on are also the keywords whose crops are
  least distorted.
- **Yellow Slate appears on Google under at least four different identities.** Measured
  2026-12-01 on "Kairos International School admission", Hyderabad, AI overview fetched.
  yellowslate.com was **not** among the eight organic results and **not** among the AI
  overview's 13 references. The only Yellow Slate presence on the page was two pictures
  inside Google's `images` carousel (rank_absolute 9), both linking to
  `facebook.com/YellowSlateIndia`. Earlier runs added two more: the AI overview cited
  `yellowslate.com/blog/...`, and two of its references were Yellow Slate's own YouTube
  parent-interview videos. The seed deck's slide 12 labels this keyword "(After school
  website)", so when the deck was made Yellow Slate was an organic result below
  `kairos.org.in`; today `kairos.org.in` is organic #2 and nothing of Yellow Slate's sits
  under it.
  The consequence for ticket 03 is direct: matching on the domain `yellowslate.com` finds
  one of the four. A run that did so on this keyword would report the Campus as not
  ranking while Yellow Slate was on the page twice. What counts as Yellow Slate - the
  domain only, or its Facebook page and YouTube channel too - has never been decided and
  is not written anywhere.
- **The `asynchronous_ai_overview` flag does not mean the content is missing.** Measured
  2026-12-01. With `load_async_ai_overview` set, the flag still came back `true` while the
  item carried 2870 characters and 13 references. On the run before it the same flag came
  back `false` with content. So the flag cannot be used to tell whether the AI overview was
  fetched; count the references instead.
- **Loading the AI overview aligns the two renders, confirmed a second time.** Same run:
  offset **+3.9 pixels**, agreed by seven sites, against about -716 on every run where the
  AI overview was left unfetched.
- **Whether the AI overview citation is visible is a coin toss, not a rule.** Corrected
  2026-11-30 after the entry below was written. The paid run showed the AI overview
  collapsed behind "Show more", with the sources panel listing Facebook, AmbitionBox and
  an "AmbitionBox +8" badge; the yellowslate.com citation was inside the hidden +8, so no
  crop of that picture could have shown it. That was first recorded as "a citation cannot
  be screenshotted", which is wrong. The seed deck's own slide for the same keyword shows
  Yellow Slate as the third visible card in the panel, plus a "Yellow Slate +2" chip
  inline in the text, with "Show more" still unexpanded and nothing clicked.
  So the panel shows about three sources out of ten and which three varies between runs,
  exactly like the organic results. A Ranking Screenshot of an AI overview citation is
  possible when Yellow Slate is among them and impossible when it is not, and the run
  cannot choose. That makes it another face of the single-query reliability problem above,
  not a separate blocker. What a run should do when the citation is in the data but not in
  the picture is undecided: re-query, flag, or crop to the chip in the text instead.
- **The crop offset is the AI overview's reserved height.** Measured 2026-11-30 across
  three runs. The `ai_overview` element is a placeholder: no text, no references, and a
  height of exactly **756 pixels** in all three runs, at y 186, 186 and 170. The
  screenshot of the same page rendered a single "Can't generate an AI overview right now"
  line in its place. 756 minus that one line is about the 716 pixel offset measured every
  time. So the offset is not random render noise: it is the gap between the space the
  coordinates reserve for an AI overview and what the picture actually drew. It will
  recur on every keyword that carries an AI overview, which is most of them. This does
  not change ADR 0014 - correcting by the placeholder height was rejected there as
  guesswork, and reading the picture handles this case and others - but it explains why
  the number keeps coming out the same.
- **DataForSEO's miss is not a parsing bug.** Measured 2026-12-01 by pulling the raw HTML
  of the paid tasks, which DataForSEO keeps for 7 days. For "Is kairos international
  school hyderabad good?" the string "yellowslate" appears **zero times** in all three
  runs' HTML, 700k to 930k characters each. For "Kairos International School reviews" it
  appears 42 times in the same kind of fetch. So the parser finds Yellow Slate when it is
  there; Google never sent it. Fetching the HTML is **not free** - it cost $0.0012 per
  task, $0.0048 for four, against documentation that implies results retrieval is free.
- **Finer locations do not bring Yellow Slate back.** Measured 2026-12-01, three tasks
  posted in the same minute to remove timing as a cause: city Hyderabad (1007740),
  sub-district Serilingampalli (9184631) and neighbourhood Financial District (9197843).
  Absent from all three. The seed deck's screenshots show "Serilingampalle (M)" as their
  location, which made this the best theory; it is wrong. Note the three returned largely
  different result sets from each other even at the same moment.
- **`se_domain`, the high-priority queue and the Live endpoint do not help either.**
  Measured 2026-12-01. `se_domain: "google.co.in"` is accepted and echoed back, and still
  no Yellow Slate. `priority: 2` costs double ($0.0012) and shows nothing new. The Live
  endpoint failed once with `40101 Internal SE Server Error` at no charge, then worked for
  $0.002 and also showed nothing.
- **`priority: 2` and the Live endpoint return unresolved Google redirect URLs.** Seen
  2026-12-01: every organic `url` came back as `google.com/goto?url=...` and every
  `domain` as `google.com`, so domain matching silently finds nothing. `resolve_goto_urls`
  defaults to false on priority 2. Any code that matches on domain must stay on priority 1
  or set `resolve_goto_urls` explicitly. Titles were still readable, which is how the runs
  above could be judged at all.
- **A single DataForSEO query is not a reliable ranking measurement.** Measured
  2026-11-30 on a second keyword, to tell a volatile keyword apart from a volatile
  source. "Kairos International School reviews", Hyderabad, identical parameters, run
  twice 4m45s apart:

  | | run A 21:34 IST | run B 21:39 IST |
  |---|---|---|
  | 3 | **yellowslate.com** | www.schoolmykids.com |
  | 4 | **yellowslate.com** | www.facebook.com |
  | others | inforida.com, facebook, thestaffroom.in, skoolz.in | uniapply.com, justdial, careers360, facebook |

  One domain shared out of five. The page furniture differed too: run A carried a video
  block, run B a discussions-and-forums block. Both carried an AI overview and a
  knowledge graph. It is the source, not the keyword.
  Two things follow. Yellow Slate does rank for its Reported Keywords, so the earlier
  reading that the seed deck's labels were stale is wrong. And a ranking read from one
  query is a coin toss, which ADR 0002 assumes it is not.
- **Yellow Slate's own domain can appear twice on one page.** Seen 2026-11-30:
  yellowslate.com took ranks 3 and 4 of the same result set. This is exactly the
  duplicate-domain case ADR 0014's grouping rule exists for, and it turns out to happen
  to the target domain, not only to facebook.com. Ticket 03 must not assume one
  yellowslate.com result per page, and has to decide which of the two the Ranking
  Screenshot should be cropped to.
- **A still-queued task must not be polled with `task_get`.** DataForSEO answered the
  sixth poll with HTTP 403. Poll the free `tasks_ready` endpoint instead, then fetch
  `task_get` once. Task results stay fetchable for seven days, so a re-run costs only
  the screenshot.
- **DataForSEO can pause the account on its own, and unpause on its own.** Seen
  2026-12-01: `task_post` was refused with `40201 We noticed some unusual activity in your
  DataForSEO account, so we've temporarily paused access as a precaution`, pointing at
  support@dataforseo.com. Read endpoints kept working throughout - `appendix/user_data`
  answered 20000 with the balance - so the account was reachable and only posting was
  blocked. Roughly an hour later the same `task_post` went through with nothing done to the
  account and no email sent. The account is new with $1 deposited, and the day's traffic
  had been ten search tasks across three locations, four raw-HTML fetches, a priority-2
  task and a Live call, which is probably what tripped it. Worth knowing before anyone
  designs a consensus-of-several-runs scheme: that is more of the pattern that triggered
  this. A paused account looks like a rejected task, not an auth error.

- **A stale export cannot be used by mistake.** Settled 2026-11-30. Master Reports live
  at `master-reports/<YYYY-MM>/<client-slug>.csv`, so the month a file belongs to is said
  by the folder it sits in rather than by anything inside it. A Client whose export for
  that month is absent is skipped and named, with the path it looked for. Last month's
  file in last month's folder is simply never read. This guards against forgetting to
  replace an export, not against saving the wrong month's data into the right folder:
  nothing inside the file says which month it is, so that case is still invisible.
- **The real Master Report export, seen 2026-11-30.** 33 columns, one row per Campus. The
  five the run reads are `School Name` (the Client), `Area` (the Campus locality),
  `Total Leads`, `Qualified Leads` and `Total New Leads`. There is no month column: the
  date range lives only in the CRM's filename
  (`master-report-2026-11-01_2026-11-30.csv`), which is lost when the file is renamed to
  the Client's slug. Kairos November: 145 / 23 / 4.

- **PowerPoint is on the pipeline machine.** Office 16, `PowerPoint.Application`
  registered for COM, no LibreOffice. Checked 2026-11-30, so ADR 0012's export path works
  as written and the LibreOffice fallback is not needed.
- **PDF export roughly halves an image-heavy deck.** A real 21-slide report, 93% images
  by bytes, went 3.41 MB -> 1.93 MB, 57%. The 50.4 MB October deck is not on this machine
  so it could not be exported directly; extrapolating that ratio puts it near 28 MB,
  still over Gmail's 25 MB. The size flag stays.

## Useful but not blocking

- Which period does Total Leads cover, and which do the Qualified and New counts cover?
  Confirmed 2026-11-30 that they differ, which is why no check compares them (ADR 0013).
  Knowing the actual windows would let a real cross-check replace the one that was
  dropped.
- Which export column is Total Visibility? The Visibility slide shows "Total Visibility"
  and two blog counts; the export carries `Blogs`, `Blog Listing Views` and `Blog Views`.
  None matches the seed's 5678 outright, but the seed is a different month. Needed before
  the Visibility fields can be mapped.
- Does a Client with several Campuses get one export with a row per Campus, or one export
  per Campus? Kairos has one row, so this is untested. Issue 05 answers it.

- When is a Reported Keyword swapped: is there a bar (top 3, top 5, first page), or is it
  a judgement call? How often does it happen?
- What makes a report 15 slides for one Client and 91 for another? Campuses is the
  working theory. Global Edge School is 47 slides across at least two Campuses.
- Where do the 20-30 minutes per deck actually go? Screenshots is the guess.
- Checked 2026-11-29 on https://yellowslate.com/schools/hyderabad : the listing is
  server-rendered, 12 schools per page out of 2320, and each card is an anchor with a
  stable slug such as `/school/hyderabad/meluha-international-school-kokapet`, so a
  Campus can be located exactly and its on-page box used as the crop. Pagination links
  carry no href and `?page=N` does not work, so paging needs a real browser clicking,
  not a plain HTTP fetch.
- Campuses do move between pages: Global Edge School was 4th on this listing in the
  October report and is not on page 1 today. Settled: the report screenshots the
  Campus where it now is, and the run flags the slip. ADR 0006.
- Is the Quarterly Report in scope? ("might be")
