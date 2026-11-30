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
