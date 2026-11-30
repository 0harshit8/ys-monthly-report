---
status: accepted
---

# Ranking Screenshots come from DataForSEO, Placement Screenshots are captured by us

A Monthly Report contains two kinds of picture, and they come from different places.
A Placement Screenshot is a Yellow Slate page, so the pipeline opens the URL itself and
captures it. A Ranking Screenshot is a Google results page, and automating Google Search
directly breaches Google's terms and runs into CAPTCHAs, so those are bought from
DataForSEO, which Yellow Slate already pays for.

## Context

This was first recorded on the assumption that every screenshot in the report was a
Google results page. Reading the Global Edge School report showed that is wrong: the
Blog Placement and Search Placement slides are all Yellow Slate pages. Only the Blog
Ranking slide (slide 8 for the first campus) carries a Google results screenshot, and
there is one per campus per brand keyword.

## Consequences

- Two capture paths to build and test, not one.
- DataForSEO image URLs expire after roughly a day, so the pipeline must download the
  image during the Monthly Run, not link to it.
- Ranking Screenshots are the only part of the report that depends on a paid third party
  and can fail for reasons outside Yellow Slate's control.
- If DataForSEO's screenshot framing differs from what Yellow Slate produces by hand, the
  Blog Ranking slide will look different from previous months.
