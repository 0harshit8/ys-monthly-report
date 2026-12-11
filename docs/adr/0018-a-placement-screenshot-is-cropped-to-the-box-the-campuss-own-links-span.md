# 18. A Placement Screenshot is cropped to the box the Campus's own links span

Date: 2026-12-03

## Status

Superseded by [ADR 0023](0023-a-placement-screenshot-is-a-screenful-of-the-page-the-campus-is-on.md)

## Context

A Placement slide shows the part of a Yellow Slate page where the Campus appears. The
spec says the crop is "the card's own bounding box", which assumes the run can point at
the card. It cannot, reliably: Yellow Slate is a Next.js site and the card's class is
`style-module-scss-module__ftQ4rq__blog_details_card` on a blog page and
`hover-card hover-shadow flex-1 mt-3 position-relative card` on a listing. The hashed
part changes whenever the site is built, and the two pages agree on nothing. A selector
written against either would break silently, and a broken selector here does not fail
loudly: it puts a picture of the wrong thing on a Client's slide.

What is stable is the anchor. Every school on every one of these pages is linked by
`/school/<city>/<slug>`, and that slug is the Campus's identity across the whole site.
Three such anchors sit inside a listing card — the photo, the name and "Read more..." —
and five inside a blog article's school card.

## Decision

The crop is the box spanned by every anchor on the page that points at that Campus,
plus eight points of padding. Nothing names a card, a class or a page kind.

## Consequences

The same code crops a listing page, a search page and a blog article, and survives a
Yellow Slate rebuild that renames every class.

A page that linked the same Campus twice, far apart — once in its card and once in a
"schools nearby" strip at the foot of the page — would give a box with everything
between them in it. No page does today, and a crop that is visibly too big is caught by
the person reviewing the deck, which is already the only thing that catches a bad crop
(ADR 0017). If it starts happening, the fix is to take the tightest cluster of anchors
rather than all of them.

The padding is a constant, not a setting. Eight points is what puts the edge back
outside the card's own padding at the size the page is rendered.
