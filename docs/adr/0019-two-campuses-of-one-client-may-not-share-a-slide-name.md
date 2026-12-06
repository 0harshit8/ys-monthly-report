# 19. Two Campuses of one Client may not share a slide name

Date: 2026-12-06

## Status

Accepted

## Context

A Monthly Run happens in two halves. The fetch half buys and takes this month's
pictures; the build half puts them on slides. Between them sit two files, the crops file
and the placements file, and both are keyed by Client plus the `name` the field map gives
that slide. The saved image is named the same way.

A Client with one Campus cannot trip over this. A Client with several can: Global Edge
School has 47 slides across several Campuses, and a field map that called both Campuses'
Placement slides `blog_placement` would have had the second Campus's picture saved over
the first's and then looked up for both. The result is one Campus's Yellow Slate page
presented as another's, on a deck that looks finished. Issue 04 named this and left it to
issue 05.

Two ways out. Key all three by Campus as well as by name, which means changing the crops
file, the placements file, the saved image paths and the `crop-ranking-screenshots`
agent's brief, and leaves a map free to repeat a name. Or require the names to be unique
within a Client and refuse a map that repeats one.

## Decision

Within one Client's field map, no two Blog Ranking or Placement slides may share a
`name`, Campus Blocks included. A Campus's name inside the slide's name is the way to do
it: `blog_placement_gachibowli`. Both halves of the run check this before doing anything
for that Client, and a repeat skips that Client, naming the repeated name.

Lead fields are not covered. Nothing is keyed by a field's name, so both Campuses may
have a `total_leads`.

## Consequences

The mistake cannot reach a Client. It is caught at the start of a run, on a Client whose
map a person wrote once and froze (ADR 0011), and the summary says which name to change.

The cost lands on the `field-map` agent and on whoever checks its work: a map for a
Client with several Campuses has to name slides per Campus, which is one more thing to
get right in the riskiest artefact in this pipeline. The agent's brief and the field maps
README both say so.

A map that already repeats a name loses that whole Client for a run rather than one
slide. Only the single-Campus Kairos map exists today, and the fix is a one-line edit the
summary points straight at.

Nothing about the three files changes, so next month's run reads this month's output the
way it always did.
