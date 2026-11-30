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

## Blocking a spec

- **How is the Ranking Screenshot cropped, now that the coordinates are out?** ADR 0010
  was measured and rejected on 2026-11-30. Its fallback — finding the yellowslate.com
  line inside the image — has never been tried and needs its own decision and its own
  ADR. Ticket 03 is blocked on this.

## To verify during the build, not before

- Does exporting at screen intent instead of print bring an oversized PDF under 25 MB?
  `ExportAsFixedFormat` with `ppFixedFormatIntentScreen` is the lever, but it could not be
  called over COM from PowerShell (type mismatch) and needs pywin32 or VBA to try. Worth
  knowing only if a real PDF comes out too big.

## Measured

- **DataForSEO's rectangles cannot be used to crop its screenshot.** Measured 2026-11-30
  on one real keyword, $0.0052. The scale is fine; the vertical position is not, because
  the result data and the screenshot are two separate renders of the page. ADR 0010 is
  rejected and carries the numbers. The replacement crop method is now an open question.
- **A still-queued task must not be polled with `task_get`.** DataForSEO answered the
  sixth poll with HTTP 403. Poll the free `tasks_ready` endpoint instead, then fetch
  `task_get` once. Task results stay fetchable for seven days, so a re-run costs only
  the screenshot.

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
