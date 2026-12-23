# Yellow Slate Monthly Reporting

Yellow Slate reports to school clients on the marketing work done for them. Each
client receives one report per month. This glossary covers the language of that
reporting cycle.

## The reporting cycle

**Client**:
A school that Yellow Slate reports to.
_Avoid_: school, account, customer

**Campus**:
One branch of a Client, named by its locality. A Client may have several, and
the Monthly Report repeats its whole structure once per Campus.
_Avoid_: branch, location, site, centre

**Master Report**:
The per-client export out of Yellow Slate CRM that every number in a Monthly
Report comes from. One Client, one Master Report, covering a chosen date range.
_Avoid_: data dump, source sheet, export

**Monthly Report**:
The slide deck one Client receives each month.
_Avoid_: deck, presentation, PPT, slides

**Campus Block**:
The run of slides a Monthly Report devotes to one Campus, repeated once per Campus. Two
blocks need not have the same shape, even in one deck: Global Edge School's October
report has four, and one of them carries no Lead slide at all. The number of Blog Ranking
and Placement slides varies too, between Clients and between Campuses.
_Avoid_: section, chapter, campus pages

**Monthly Run**:
One unattended execution that produces every Client's Monthly Report for a given
month.
_Avoid_: batch, job, cycle

**Flagged Report**:
A Monthly Report that the automatic checks marked as suspicious, so a human must
review it in full before it is sent.
_Avoid_: failed report, rejected report

## What a Monthly Report shows

**Lead**:
A prospective parent enquiry passed to a Campus. Each Lead is either Qualified
or New. Note that a Monthly Report's Total Leads figure and its Qualified and New
counts cover different periods, so they are not expected to add up (ADR 0013).
_Avoid_: enquiry, prospect, contact

**Placement**:
Where a Campus appears on a Yellow Slate web page for a given keyword. Always on
Yellow Slate's own site, never on Google.
_Avoid_: ranking, position, listing

**Blog Placement**:
A Placement inside a Yellow Slate blog article, such as being the second school
listed in "Best Schools in Kokapet".

**Search Placement**:
A Placement on a Yellow Slate listing page, such as appearing in the grid on
"Best Schools in Hyderabad 2027-28".

**Placement Screenshot**:
The picture of the Yellow Slate page that evidences a Placement: two bands of the page
joined one above the other, the page's own header above and the Campus below. On a
listing or search page the Campus's part is the two rows of cards it sits in, among the
schools it is listed beside; on a blog article it is the Campus's own write-up, opened
out, and nothing else (ADR 0023). One per Placement slide.

**Reported Keyword**:
The keyword a Campus Block reports on this month. Carried over from the previous Monthly
Report and searched again, rather than chosen fresh. Not fixed: when a Campus stops
ranking for a keyword, a person picks a replacement from the Keyword Sheet, so the set
can change from month to month.
_Avoid_: target keyword, tracked keyword

**Keyword Sheet**:
The hand-kept Google Sheet listing the keywords Yellow Slate watches, and the place a
person looks when a Reported Keyword has to be changed. A reference only: no figure in a
Monthly Report is read from it, and the Monthly Run does not depend on it.
_Avoid_: keyword tracker, rank sheet, master keyword list

**Client tracking sheet**:
The hand-kept Google Sheet recording, per Client per month, the blog that was written —
its status, topic and URL — and the Quora post that went with it. A second sheet, not the
Keyword Sheet above. An input to the Monthly Run since ADR 0026, but a quiet one: it
decides no number and writes no slide, and what it produces is a note for the reviewer
when a month's blog is not live. One tab per year, and its School Name column is joined
to Clients by `monthly-report/context/tracking-names.json`, never by rule.
_Avoid_: client sheet, blog tracker, deliverables sheet

**Listing Blog**:
A Yellow Slate article that lists several schools for one search, e.g. "best CBSE
schools in Kondapur", with the Client inside it. Every Reported Keyword points at one,
and its URL is the keyword made into a URL:
`yellowslate.com/blog/best-cbse-schools-in-kondapur…`
_Avoid_: keyword blog, listing page

**Keyword Check**:
One parsed Google search per keyword, judged by plain rules — is the Listing Blog cited
in the AI Overview, is it in the top 2 ordinary results, so does it need a revision — and
written to the Keyword Check Sheet. Run at the end of the Monthly Run's fetch half, or on
any day by `/keyword-check` (ADR 0027).
_Avoid_: rank check, keyword audit

**Keyword Check Sheet**:
The Google Sheet the Keyword Check writes, one tab per month the check ran (`Dec 2026`),
rows appended and never overwritten. Not the Keyword Sheet, not the Client tracking
sheet. The source of truth for which articles need a revision.
_Avoid_: revision sheet, ranking sheet

**Blog Ranking**:
How a Yellow Slate blog article appears in Google's results for a keyword, written in the
Monthly Report as a label beside the keyword, not as a number. One of three places, best
first: `( AI Overview )` when Yellow Slate is cited in Google's AI Overview,
`( Top )` when the mention sits above the school's own site — as the first organic result,
or as a block high on the page such as a video carousel — and
`( After School's Website )` when the blog is the organic result below the school's own
site. The only part of the report that comes from Google rather than from the Master
Report or Yellow Slate's own site.

`Top` is a place, like the other two, which is why it is a label and not a number. The
ban below is on the position itself: `Top` says the mention was above the school's own
site, `Top 1` claims to know it was first, and the report never claims that.
_Avoid_: SERP position, search rank, "Top 1", any position number

**crops file**:
The file that carries one entry per Ranking Screenshot between the two halves of a
Monthly Run: where to cut it, which label it gets, and where its two arrows point. Written
blank by the fetch half, filled in by the `crop-ranking-screenshots` agent, read by the
build half. Every number in it is a fraction of its picture, never a pixel.
_Avoid_: crop manifest, crop config

**spend record**:
The file that carries what a Monthly Run's fetch half spent at Decodo through to the
build half, which is the half that prints the summary: one line per fetch, a count of
requests, in that month's output folder. A month that needed a second fetch spent what
both of them spent, so the lines add up rather than replace each other.
_Avoid_: spend log, budget file, ledger

**placements file**:
The file that carries one entry per Placement slide between the two halves of a Monthly
Run: the Placement URL, the Campus's slug, whether it was found, the picture taken of
it, and the page and position it was found at. Written by the fetch half, read by the
build half, and the record next month compares against. Nobody fills it in by hand.
_Avoid_: placement manifest, placement log

**Ranking Screenshot**:
The picture of the Google results page that evidences a Blog Ranking: two bands of the
page joined one above the other, the strip holding the search box and the band the
Yellow Slate mention sits in, with the page between them left out and both marked by
arrows (ADR 0024). One per Blog Ranking slide, so one per Reported Keyword.
_Avoid_: SERP screenshot, Google screenshot
