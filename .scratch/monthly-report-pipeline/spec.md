# Spec: the Monthly Run

Status: ready-for-agent

## Problem Statement

Yellow Slate reports to 60 school Clients. Each Client receives one Monthly Report, and
each one is built by hand: export the Master Report from the CRM, read the numbers out of
it, type them into last month's deck, then search Google and browse Yellow Slate's own
site taking screenshots and cropping each one by eye.

That is 20 to 30 minutes per Monthly Report, so 20 to 30 hours a month. The work is
identical in shape every time and none of it needs judgement, yet all of it needs a
person. Worse, the cost grows with every Client: a 61st school adds another half hour
every month, forever. Most of the time goes on the screenshots.

## Solution

One Monthly Run produces every Client's Monthly Report without a person present. A team
member types one sentence into the Claude Code desktop app. The run reads each Client's
previous Monthly Report to learn what to report on, pulls this month's numbers from the
Master Report export, fetches the Blog Rankings and Ranking Screenshots from DataForSEO,
captures the Placement Screenshots from Yellow Slate's own site, writes a new `.pptx` per
Client and exports it to PDF, checks every deck against deterministic rules, and prints a plain-English summary
naming each Client and anything suspicious about it.

A person then reviews the Flagged Reports in full, samples a few of the rest, and sends
them. Human time for the whole month drops to under an hour, and a new Client costs one
one-off setup pass instead of half an hour every month.

## User Stories

1. As a Yellow Slate team member, I want to start the whole month's reporting by typing
   one sentence, so that I do not have to remember a procedure.
2. As a Yellow Slate team member, I want to type the same sentence every month, so that
   there is nothing to learn or look up.
3. As a Yellow Slate team member, I want the run to work unattended however long it
   takes, so that I can do other work while it runs.
4. As a Yellow Slate team member, I want a plain-English summary at the end, so that I
   can see what happened without reading logs.
5. As a Yellow Slate team member, I want the summary to name every Client and its flags,
   so that I know exactly which Monthly Reports need my attention.
6. As a Yellow Slate team member, I want to re-run a single Client after fixing a
   problem, so that one bad deck does not mean redoing all 60.
7. As a Yellow Slate team member, I want a Client with a missing input to be skipped and
   named, so that the run finishes instead of stopping at the first gap.
8. As a Yellow Slate team member, I want the run to tell me what it spent at DataForSEO,
   so that cost never surprises me.
9. As a Yellow Slate team member, I want the run to stop itself at five dollars, so that
   a bug cannot run up a bill.
10. As a reviewer, I want every number in a Monthly Report to come from this month's
    Master Report, so that I can trust a deck I did not build.
11. As a reviewer, I want a Monthly Report flagged when a Campus lead count moved more
    than 50% either way from last month, so that a broken export cannot reach a Client.
12. ~~As a reviewer, I want a Monthly Report flagged when Qualified Leads plus New
    Leads does not equal Total Leads, so that arithmetic errors are caught before
    sending.~~ Withdrawn 2026-11-30: the two figures cover different periods and are not
    meant to add up. ADR 0013.
13. As a reviewer, I want a Monthly Report flagged when any number is blank, zero or not
    a number, so that an empty cell never ships as a real figure.
14. As a reviewer, I want a Monthly Report flagged when a Campus has slipped to a later
    page of a Yellow Slate listing, so that I can decide whether to swap the keyword.
15. As a reviewer, I want a Monthly Report flagged when DataForSEO cannot find the Yellow
    Slate result at all, so that I know the Campus has dropped off Google.
16. As a reviewer, I want a Monthly Report flagged when a field still holds the value it
    had in the seed deck, so that a field the run failed to replace cannot slip through.
17. As a reviewer, I want a Monthly Report flagged when any image in it is left over from
    the seed deck, so that last month's screenshot cannot be presented as this month's.
18. As a reviewer, I want unflagged Monthly Reports to be trustworthy enough to sign off
    on the strength of the checks, so that I only read the ones that need reading.
19. As a reviewer, I want to open a deck in PowerPoint and correct it by hand, so that an
    odd case does not need a developer.
20. As a reviewer, I want every finished PDF to be under 25 MB, so that it can be
    emailed as an attachment without being silently turned into a link.
21. As a Client, I want the Monthly Report to look exactly like last month's, so that I
    can read it the way I always have.
22. As a Client, I want my report to show my real position even when it has got worse, so
    that I am not being flattered by the reporting.
23. As a Client, I want each Campus reported separately, so that I can see how each
    branch is doing.
24. As a Client, I want a Ranking Screenshot that shows the search and my result, so that
    I can see the evidence rather than take a number on trust.
25. As a Client, I want a Placement Screenshot cropped to where my Campus appears, so
    that I can find myself on the page without hunting.
26. As Yellow Slate, I want a new Client to cost one setup pass rather than ongoing work,
    so that growth does not add monthly hours.
27. As Yellow Slate, I want the keywords reported on to stay the same unless a person
    changes them, so that the run never quietly changes what is being measured.
28. As Yellow Slate, I want the previous Monthly Report to be the source of what to
    report on, so that nothing new has to be maintained to keep the run going.
29. As Yellow Slate, I want a seed Monthly Report never to be overwritten, so that a bad
    run cannot destroy the input the next run needs.
30. As Yellow Slate, I want the output to be a PowerPoint file, so that it can be sent to
    a Client exactly as produced.
31. As Yellow Slate, I want no Google account involved, so that no report depends on one
    person's personal login or storage.
32. As Yellow Slate, I want Google results fetched through DataForSEO, so that nothing we
    do breaches Google's terms or trips a CAPTCHA.
33. As Yellow Slate, I want the run to record what broke and what was skipped, so that
    the next run can be better than the last.
34. As Yellow Slate, I want the run to be a script rather than a model deciding things,
    so that a wrong number is a bug that can be fixed once.
35. As a developer, I want the whole run testable against fixed, recorded inputs, so that
    I can change the code without calling DataForSEO or browsing the live site.
36. As a developer, I want the checking step testable on its own with deliberately broken
    decks, so that I can prove each check actually catches what it claims to.
37. As a developer, I want the carry-over to live in the produced deck itself, so that
    there is no separate state store to keep in sync.

## Implementation Decisions

Every decision below is already recorded as an ADR. This section restates them as build
instructions; the ADRs hold the reasoning.

### Shape of the run

- The Monthly Run is a deterministic script for every number (ADR 0003). Claude Code
  starts it and reports on it. No model participates in producing a number. Choosing a
  crop is the exception, and the only one inside a run: Claude looks at each Ranking
  Screenshot and crops it, because a crop has no single correct value and two attempts
  to write it as a rule failed against a delivered report (ADR 0017).
- One run covers every Client. A single-Client run exists only as the redo path for a
  Monthly Report that failed review.
- The run never sends anything. It ends at files on disk plus a printed summary.

### Format

- Monthly Reports are `.pptx`, read and written directly (ADR 0008). No Google Slides, no
  Google Drive, no Google account, nothing converted on the way in.
- Each finished deck is also exported to a `.pdf` beside it, using the local PowerPoint.
  The PDF is what the Client is sent; the `.pptx` is the working file and next month's
  seed (ADR 0012).
- The seed Monthly Report is opened read-only and copied. The run adds and removes no
  slides: the seed decides how many Campus Blocks there are and how many Placement slides
  sit inside each.

### Inputs

- An existing Monthly Report for that Client is the primary input (ADR 0006). Any month's
  report will do as the seed; the October reports serve for the first run.
- The Master Report is exported from Yellow Slate CRM by a person and saved to a local
  folder, which the run reads from disk (ADR 0005). The CRM API, when it exists, replaces
  the file reader and is the single biggest remaining saving.
- A field map per Client says which shape on which slide holds which value. Claude writes
  each map once by reading that Client's existing Monthly Report; a human checks the first
  one; the run only ever reads them (ADR 0011).
- The Keyword Sheet is not an input. It is a reference a person consults when swapping a
  Reported Keyword.

### Carry-over

- The deck the run produces is the carry-over. Next month's run reads Campuses, Reported
  Keywords and Placement URLs back out of it. There is no separate state store.
- The run never changes a Reported Keyword. Swapping one is a human decision made outside
  the run.

### Blog Rankings and Ranking Screenshots

- Both come from DataForSEO (ADR 0002), which Yellow Slate already pays for.
- One task per Reported Keyword on the standard queue, advanced result type, with
  rectangle calculation switched on. The rectangle for the yellowslate.com result gives
  the exact pixel box of that result.
- The screenshot is fetched for the same task. The Ranking Screenshot is that image
  cropped from the top of the page down to the bottom of that rectangle, which is what
  "stops just after the Yellow Slate result" means in pixels (ADR 0010).
- Screenshot URLs expire within a day, so every image is downloaded during the run.
- Spend is capped at five dollars per run. The run stops and reports when it is reached.

### Placements and Placement Screenshots

- Captured by the run itself from Yellow Slate's own site. No third party and no terms
  problem, because the site is Yellow Slate's.
- Listing pages are server-rendered and each school card is an anchor carrying a stable
  slug, so a Campus is located exactly by its slug and the card's own bounding box is the
  crop. No text matching and no guessing.
- Pagination has no usable URL: the page controls carry no link and a page parameter does
  not work. Paging therefore requires a real browser that clicks, not an HTTP fetch. The
  run uses its own headless browser, which opens yellowslate.com and nothing else.
- A Campus that has slipped to a later page is screenshotted where it now is, page four
  and all. The run records the page number and position found and flags a slip against
  last month (ADR 0006).

### Checking

- A deterministic check runs over every produced deck. It is code, never a model reading
  its own work.
- Checks: every mapped field was written and none still holds the seed's value; every
  number is numeric and non-negative; Qualified plus New equals Total per Campus; each
  Campus Block has exactly one Ranking Screenshot and each Placement slide has its
  Placement Screenshot; every image is new this run; the deck is under 25 MB; DataForSEO
  found the result and its position is recorded; the listing page and position are no
  worse than last month; no Campus lead count moved more than 50% either way.
  Qualified plus New is **not** compared with Total: ADR 0013.
- A deck that fails a check becomes a Flagged Report. It is kept, not discarded, so a
  person can look at it.

### Review and delivery

- The run prints one line per Client with its flags. There is no approval button, no
  status field and no queue: approval is the act of sending (ADR 0007).
- A person attaches each Client's PDF to an email and sends it. Creating Gmail drafts is
  deliberately deferred (ADR 0009) and is the obvious next saving.

### Memory

- A run log records date, Clients in, done, flagged, failed and a note. It holds what
  broke, what was skipped and why, and what the next run should do differently.
- Which Clients are finished is answered by the month's output folder, not by the log.

### Automation

- Nothing schedules the run. A person triggers it. This stays off until the run has been
  done by hand three times.

## Testing Decisions

### What makes a good test here

A test describes what a Yellow Slate team member would observe, never how the code is
arranged. It asserts on the deck that comes out and the summary that is printed, not on
which function was called with what. Nothing outside the process is contacted: DataForSEO
and the Yellow Slate site are both replaced by recorded, fixed responses, so the suite is
offline, free, and the same every time it runs.

Fixtures are real artefacts, not invented ones: a genuine seed `.pptx` taken from the
October reports, a genuine Master Report export, a genuine DataForSEO response, and
genuine saved Yellow Slate listing pages.

### Seams

Two seams, confirmed with the user.

**Seam one, the whole run.** Point it at a folder of inputs with a stubbed DataForSEO and
a stubbed page capturer, and assert on the `.pptx` files and the summary produced. This is
where most tests live. It covers reading the seed, reading the Master Report, reading the
field map, replacing fields, cropping both kinds of screenshot, flagging, skipping, the
spend cap, and writing the run log.

**Seam two, the checking step.** Hand it a deliberately broken deck and assert it
complains about the right thing. This exists because the checker is what stands between a
wrong number and a school, and reaching a specific fault through a whole run would mean
constructing a fake month that produces that fault on purpose.

Deliberately not a seam: the PowerPoint reading and writing. Testing it directly would pin
down the internal design before anything is built, and those tests would then break on
refactors that broke nothing real.

### What gets tested

Through seam one: a happy run over several Clients including one with multiple Campuses;
a Client missing its Master Report; a Client missing its field map; a Campus that has
slipped to a later listing page; a Campus not found on the listing at all; a keyword
DataForSEO cannot find; the spend cap being reached part way through; a re-run of a single
Client; the summary's wording; the run log row.

Through seam two: each check in turn, with a deck crafted to fail exactly that check and
pass the rest.

### Prior art

None. The repository contains documentation and a harness scaffold only, so these are the
first tests and they set the pattern.

## Out of Scope

- **Creating or sending email.** Gmail drafts are deferred (ADR 0009) and sending stays
  manual.
- **The CRM API.** The Master Report stays a manual export until Yellow Slate's tech team
  provides an API.
- **Choosing or swapping a Reported Keyword.** Always a human decision.
- **Rebuilding Monthly Reports from a standard template.** Clients would see their report
  change shape.
- **Anything Google-hosted.** No Slides, no Drive, no account, no OAuth.
- **The Quarterly Report.** Possibly in scope later; not specified here.
- **Scheduling.** Automation stays off until three successful manual runs.
- **A review tool.** No approval button, status field or queue.

## Further Notes

### One thing to verify before trusting ADR 0010

DataForSEO's documentation does not state that the rectangle coordinates share a pixel
space with the screenshot image, and the screenshot takes its own width, height and scale
factor. Check this against one real keyword early, holding the scale factor at 1 and
matching the widths. If they do not line up, the fallback is reading the text in the image
to find the yellowslate.com line and cropping below it.

### The riskiest part is the field maps

Sixty maps, each written once by reading a hand-made deck, each capable of being wrong in
a way that repeats silently every month. The first Monthly Report produced for each Client
must be reviewed in full before that Client's map is trusted. The run's check that each
mapped field still sits beside the label it sat beside last month is the guard against a
map drifting after someone edits a deck.

### Known unknowns, none blocking

- When a Reported Keyword actually gets swapped: whether there is a bar such as top three
  or first page, or whether it is pure judgement, and how often it happens.
- What makes one Client's report 15 slides and another's 91. Campuses is the working
  theory; Global Edge School is 47 slides across at least two Campuses.
- Where the 20 to 30 minutes per Monthly Report actually goes. Screenshots is the stated
  guess and has never been measured.

### Scale

Roughly 60 Clients and perhaps 125 Campuses. At about half a US cent per Reported Keyword
the DataForSEO bill is under a dollar a month, so the five dollar cap is a guard against a
loop, not a budget.
