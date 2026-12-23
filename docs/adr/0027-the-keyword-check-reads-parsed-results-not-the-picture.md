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
URL is Yellow Slate's if, cleaned, it starts with `yellowslate.com/blog/`, whatever the
article is called — and one row per keyword is appended to the Keyword Check Sheet, in a tab
named after the month the check ran. No model decides anything.

It runs two ways: at the end of the Monthly Run's fetch half, and on demand through
`/keyword-check`. Before a single search is bought, the sheet must open with the service
account; a search whose result cannot be saved is not bought.

## Consequences

- The parsed search is bought rendered (`--headless html`). Google draws the AI
  Overview with JavaScript, so an unrendered search never has one; the first live
  check read "None shown" for every keyword until this was found. It is billed at
  the JavaScript rate, which `PRICE_PER_REQUEST` already counted.

- A Monthly Run makes two Decodo requests per keyword instead of one. About $0.19 more a
  month at ~125 keywords, counted at the screenshot's price (an upper bound) and under the
  same $2 cap.
- The deck label (read from the picture) and the sheet (read from parsed data) may
  disagree now and then; ADR 0010 saw parsed data report an overview the page did not
  show. The **sheet** is the source of truth for revisions.
- Any Yellow Slate blog cited counts, whatever its address says. Settled with the user
  on 2026-12-23 after two stricter rules: "starts with the keyword" read Acumen's
  `…/inside-the-acumen-international-school-curriculum-…` as No though Google cites it
  for that keyword, and the user checked the live AI Overviews. This undoes the earlier
  call that a Client's own article does not count for its brand keywords. The "Yellow
  Slate link" column shows which article Google cited, so a person can still see when
  it is a different one. A Yellow Slate page that is not a blog shows as "(not a blog)"
  and counts as No.
- A new credential: a Google service account in Yellow Slate's own Google account, its
  key file and the sheet's ID named in `monthly-report/.env`, which a person writes.
