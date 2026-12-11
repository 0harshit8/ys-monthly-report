# 0026. The Client tracking sheet is an input, and a checked name map is what joins it

**Status:** Accepted. Adds an input to the Monthly Run. Does not touch ADR 0006's rule
that this month's report starts from the previous report, and does not change what any
slide says.

## Context

Yellow Slate keeps a Google Sheet, "Client tracking sheet", recording per Client per
month the blog that was written — status, topic and URL — and the Quora post that went
with it, plus Interviews and Reddit columns. The user named it on 2026-12-11 as "the
sheet we use to get latest client blog written", and asked for it to be wired in.

Two facts made that cheap. The sheet is shared to anyone with the link, so Google's own
export endpoint serves a tab as CSV over plain HTTP: no API client, no credential, no
OAuth. And the run already has a two-half shape with a file passing between them, so the
sheet needs no new machinery — it is read where Placements are read and written down the
same way.

One fact made it expensive, and it is the whole of the work here. **The sheet's School
Name column does not match this repo's Clients.** Of 45 Clients, 15 matched on name
alone. The sheet carries 114 distinct names against the roster's 45: short forms
(`TSUS`, `NPS`, `MVM`, `TWA`, `NHIS`), misspellings (`Suchitra Acadmy`,
`Akshara Nadregul` for the Campus the field map calls `Nadergul`, `JBCN Oshiniware` for
`Oshiwara`), and one row per Campus where the field map has one Client with several.
Nothing joins those by rule without guessing, and a wrong join would attribute one
school's blog to another.

ADR 0006 already records a *different* sheet, the Keyword Sheet, and says it is not an
input. That still holds. This is a second sheet with different contents.

## Decision

**The Client tracking sheet is an input to the fetch half, and `tracking.json` is what it
leaves behind.** The fetch half reads one tab, once per run, and writes what it said into
the month's output folder beside `placements.json` and `crops.json`. The build half reads
that file. Nobody fills it in by hand.

**The join is a checked file, not a rule.** `monthly-report/context/tracking-names.json`
maps each Client slug to the sheet's own School Names, and carries the sheet id, the tab
and the year that tab covers. A Client mapped to `null` is one nobody has worked out, and
the run names it rather than guessing; a Client mapped to `[]` is one a person looked for
and the sheet does not carry. This is the same shape as a field map and for the same
reason (ADR 0011, ADR 0020): a confidently wrong guess reaches a school every month and
nothing downstream notices.

The map as accepted: **44 of 45 Clients mapped, covering 85 sheet rows.**
`global-edge-school` is `[]`: the sheet carries no row for it at all. 29 of the sheet's
names belong to no Client in the roster, which is expected — the sheet covers more
schools than the Monthly Run does.

Four Clients were left `null` in the first pass and settled on the same day, each off
evidence in the sheet rather than by name resemblance:

| Client | Rows | What settled it |
|---|---|---|
| `aachi-global-school` | 3 | The deck has three Campus Blocks and the sheet three Aachi rows. `Aachi Global School, Vanagram`'s blog URL reads `aachi-universal-school-vanagaram-…`, which identifies the Campus Block the field map could not name. |
| `gitanjali-school` | 5 | The deck's five Campus Blocks are Vedika, Devakul, Devashray, Devshala and Senior & Primary, and the sheet carries exactly those five names. |
| `sanskriti-pre-schools` | 18 | The field map names 17 Campus localities and the sheet has 17 `sanskrati pre school <locality>` rows, one per locality, plus the Client's own `Sanskriti Preschools` row. |
| `national-centre-for-excellence` | 3 | `NCFE CV` carries every CV Raman Nagar blog, June to October, and its URLs say `ncfe-cv-raman-nagar`. `NCE CV` is one April row with no blog in it, so it is a stray and stays unmapped — the same shape as Redbridge's. |

Two Sanskriti rows are deliberately left unclaimed, `Sanskriti` and `Sanskriti kompally`,
six rows between them with blogs in each. There are three Sanskriti Clients in the roster
and nothing in the sheet says which of them these short names mean. Guessing would
attribute one school's blog to another, which is the one failure this map exists to
prevent, so they wait for somebody who knows.

**Mapping a Client is not the same as reporting on it.** Three of the four — Aachi,
Gitanjali and the Sanskriti pre-schools — have field maps that say the deck needs a
person (ADR 0011), and both halves of the run skip such a Client before any note is
reached. Their rows are now in `tracking.json` and nothing reads them. That is the right
state: the join is settled and waiting, and the thing still blocking those three is the
question their own field map asks — whether Aachi Universal School is a Client of its
own, what the Master Report calls the five Gitanjali schools, and what shape the
249-slide Sanskriti deck really is.

Two Clients are mapped to a pair of sheet names rather than one, and the pair is not
interchangeable: `KIIT Gurugram` and `KIIT - Gurugram` each carry blogs, in different
months, so dropping either would lose rows somebody filled in. A third pair was not
kept — `Redbridge International Academy` exists as one October row with no blog in it,
while every Redbridge blog sits under `Redbridge International School`, so only the
second is mapped. A dead name in the map reads as if it meant something.

**Nothing on a slide changes.** The sheet decides no number and writes no text. What it
produces is one note per Client in the run's summary, and only when something is wrong:
no rows mapped, no row for this month, or a blog the sheet does not call live. A Client
whose blog is live is not mentioned. That restraint is deliberate and is the lesson of
ADR 0021 — a report flagged over its own paperwork is a report whose flags a reviewer
learns to skip.

**A note, never a flag.** The deck still counts as done. Every number in it comes from
the Master Report (ADR 0003) and the sheet cannot make one wrong, so a sheet nobody has
filled in must not be able to stop forty-five Monthly Reports. A sheet that cannot be
read at all costs the notes and not the run, and says so in the fetch's own output.

## What a blog being "live" means here

The sheet's own `Blogs` column, with one correction the run makes. 23 of the 433 blog
links are `cmsadmin.yellowslate.com/dashboard/posts/edit/<uuid>` — the CMS edit page,
not a public URL. Google cannot rank one and a screenshot of one is a login page, so a
row whose only link is a CMS URL is not live however the status column reads.

## Consequences

- The run gains an input that costs nothing and can fail safely. One HTTP request per
  run, no credential, no spend, and every failure path ends in a printed line.
- Four Clients will be named in every fetch until somebody maps them. That is the point:
  it is a small, finite, actionable list, and it is somebody's job.
- **The year is not in the data being read, and this is the sharp edge.** The sheet's
  Month column holds a month name with no year, and the workbook keeps one tab per year
  (`Client Monthly track 26-27`, `Client Monthly Track 25-26`). So nothing in the tab can
  confirm which year it is. The name map states it, and a run for any other year stops
  rather than quietly reporting the wrong year's blogs. When the sheet rolls over to a
  new tab, `tab` and `year` must both be changed, together, by hand.
- **A name map rots quietly.** A school renamed in the sheet stops matching, and the only
  symptom is that Client's note saying there is no row this month — which is also what a
  genuinely empty month looks like. The guard is a person reading the fetch's output.
- The sheet lags the month it describes. Read on 2026-12-11, December had 17 of 69 rows
  with a topic, 2 with a link and no Quora rows live, while November was complete. A run
  for a month still in progress will report most Clients as having no live blog, and that
  is true rather than a fault.
- **Anyone with the link can read the whole Client list.** That is what makes the CSV
  export work with no credential, and it is a fact about the sheet, not about this run.
- Quora is read and written down, and nothing uses it yet. The columns are in
  `tracking.json` so that whatever comes next needs no second fetch. Worth knowing before
  anything is built on it: 241 rows carry a Quora URL, but they stop at October. July
  through October have 50 to 67 live Quora rows each; November and December have none.
  Either Quora work paused or it stopped being recorded, and the sheet cannot say which.
- Measured with the map complete: October, the last month the sheet has filled in,
  gives 63 rows and 46 live blogs, and 34 of 45 Clients draw no note at all. November
  gives 56 rows, 29 live, and 25 of 45 quiet. So about a quarter to a half of Clients
  carry a note, every one of them a real gap rather than a false alarm — which is the
  distinction ADR 0021 turned on. It is still a long list, and if it stays this long
  every month the notes will be skipped just the same. What it mostly measures is how
  far behind the sheet is, not how the run is doing.
- Some mapped rows stop part-way through the year, and the note cannot tell that apart
  from a month nobody has filled in yet. The `sanskrati pre school` rows run to July
  only, `Sanskriti Preschools` to May, and Gitanjali's five start in September. A Client
  whose rows stopped will say "no row this month" for ever.

## What this does not decide

What a slide should say. The decks print blog counts and Total Visibility, and no field
map covers them — every one of the 45 says so in its own `covers` line. This sheet is the
plausible source for a blog count, but putting a number on a slide means mapping the
shape that holds it in 45 hand-made decks, which is the `field-map` agent's job and a
separate decision. Until then the sheet informs a reviewer and nothing else.
