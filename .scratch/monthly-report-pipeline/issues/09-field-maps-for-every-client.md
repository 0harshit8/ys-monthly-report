# 09: A field map for every Client

**What to build:** Every Client gets a field map, so the run can produce their Monthly
Report. Claude reads each Client's existing Monthly Report and writes the map; the run
only ever reads it.

This is deliberately last. Writing sixty maps before the pipeline that consumes them
works would mean rewriting them when the shape changes.

This is the riskiest part of the project. A wrong map repeats silently every month, so
the first Monthly Report produced for each Client is reviewed in full before that
Client's map is trusted.

**Blocked by:** 08

**Status:** ready-for-agent

- [ ] A field map exists for every Client with a seed Monthly Report
- [ ] Each map was written by Claude reading that Client's own deck, not copied from
      another Client
- [ ] Each map names, for every value the run replaces, which slide and which shape
      holds it, and the label that sits beside it
- [ ] The run checks that each mapped field still sits beside the label it sat beside
      last month, and flags that Monthly Report when it does not
- [ ] The first Monthly Report produced for each Client is reviewed in full by a person,
      and that review is recorded
- [ ] A Client whose deck does not fit the expected shape is recorded as needing a
      person, rather than being given a guessed map
- [ ] Adding a Client later needs only one Claude pass over their existing deck, with no
      change to the run
- [ ] Tests confirm the run refuses to produce a Monthly Report for a Client with no
      field map, and names it in the summary

## Comments

**2026-12-06, the seed Monthly Reports are on disk.** 78 real decks, extracted from the
two archives the team exported from Drive, renamed to slugs and sorted by the month each
sat in: `monthly-report/seeds/2026-09/` (39 Clients), `2026-10/` (35) and `2026-11/` (3).
539 MB, gitignored, with a README beside them saying where they came from and how the
slugs were made. CGR Academy's Quarterly Report is parked in
`seeds/not-a-monthly-report/`: out of scope, and its slug would have collided.

This is the input this ticket needs. The slug is the file name and also the field map's
name; the Client's real name still has to come from the map and match the `School Name`
column of that Client's Master Report, because several decks were named short by hand
(`manchester`, `suchitra`, `akshara`, `sagebrook`, `acumen`, `knowledgeum`, `tsus`).

**The one field map that exists does not fit either real Kairos deck.** The committed
`kairos-international-school.json` was written against
`tests/fixtures/seeds/kairos-international-school.pptx`, which is 21 slides. It is
byte-identical to a copy in `D:/Agentic Workflows/N8N Automations/Yellow Slate Deck
Automation/`, and it is **not** the September or the October Kairos report: both of those
are 20 slides, with no `Interview: 1` slide, and different figures (Qualified 29, 28
blogs in October against the fixture's 18 and 26). Checked field by field against both:
`total_leads` reads (96 in September, 116 in October) and the other eleven mapped fields
fail — the ranking slides sit one slide earlier, shape ids differ throughout, and there is
no slide 21 at all. So a real run would skip Kairos and name it, which is the designed
behaviour, but issue 01's box "the run reads a real seed `.pptx` taken from the October
reports" is not true of the fixture that shipped.

**Campus Blocks are not uniform, even inside one Client.** Global Edge School's October
report is 47 slides across four Campuses — Kokapet, KPHB/Kukatpally, Vasanthnagar,
Madhapur — and Vasanthnagar has **no Lead Generation slide at all**: it goes straight from
its title slide to Visibility. `GLOSSARY.md` says a Campus Block's "shape is fixed; only
the number of Placement slides inside it varies". That is wrong against the real deck, and
a map writer that assumes a Lead slide per Campus will either guess or fail. Each of these
four blocks carries one Blog Ranking slide and three Placement slides, where Kairos
carries seven and three.
