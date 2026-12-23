# 0027. The Keyword Check reads parsed results, not the picture

**Status:** Accepted, 2026-12-23. Partly reverses the 2026-12-02 decision recorded in
`ranking/decodo.py` that a keyword is bought once, as a picture only. The deck, the PDF,
the crop agent and the Blog Ranking label do not change.

## Context

Yellow Slate wants a list, for every keyword it reports on: is its Listing Blog cited in
Google's AI Overview, and is it in the top 2 ordinary results? Either No means the
article needs a revision.

The Monthly Run only buys a screenshot per keyword, and the `crop-ranking-screenshots`
agent picks one label for the deck from it. That label never says "top 2", and it only
exists inside a full monthly run. The team also wants to check any day, for any keyword,
without building decks.

## Decision

Each keyword is also bought as a **parsed** Decodo search (`ranking/decodo.py::parsed`):
data, not a picture. `tools/keyword_check.py::judge` reads it with plain rules — a result
URL is Yellow Slate's if, cleaned, it starts with `yellowslate.com/blog/<the keyword as a
URL piece>` — and one row per keyword is appended to the Keyword Check Sheet, in a tab
named after the month the check ran. No model decides anything.

**Brand keywords** (added 2026-12-23, after the first live run). A keyword that carries
the Client's own name, such as `kairos international school fee`, also counts any
`yellowslate.com/blog/` URL that carries that name. The first live check had Yellow
Slate's Kairos articles ranking for both Kairos keywords tried, and both read as No
because their URLs (`…/kairos-international-school-hyderabad-review-parent-perceptive`)
are not worded like the keyword. The user decided the Client's own article counts. A
keyword without the Client's name, and any pasted line naming only a city, keeps the
strict rule. A brand keyword written with a short name the field map does not use
(`Kairos school fee`) still gets only the strict rule.

It runs two ways: at the end of the Monthly Run's fetch half, and on demand through
`/keyword-check`. Before a single search is bought, the sheet must open with the service
account; a search whose result cannot be saved is not bought.

## Consequences

- A Monthly Run makes two Decodo requests per keyword instead of one. About $0.19 more a
  month at ~125 keywords, counted at the screenshot's price (an upper bound) and under the
  same $2 cap.
- The deck label (read from the picture) and the sheet (read from parsed data) may
  disagree now and then; ADR 0010 saw parsed data report an overview the page did not
  show. The **sheet** is the source of truth for revisions.
- A Listing Blog whose URL is worded differently from its keyword reads as No. The
  "Yellow Slate link" column shows whichever Yellow Slate URL did rank, so a person can
  spot it. How often this happens has not been measured.
- The match is "starts with", so `…/best-schools-in-hauz-khas-delhi` counts for
  `best schools in hauz khas`, as wanted. The same rule would also count a different
  article, `…/best-schools-in-hauz-khas-west`, as a Yes. Accepted for now; the link
  column shows which URL matched.
- A new credential: a Google service account in Yellow Slate's own Google account, its
  key file and the sheet's ID named in `monthly-report/.env`, which a person writes.
