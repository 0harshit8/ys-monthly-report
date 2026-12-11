# 23. A Placement Screenshot is one picture per kind of page

Date: 2026-12-09

## Status

Accepted

Supersedes [ADR 0018](0018-a-placement-screenshot-is-cropped-to-the-box-the-campuss-own-links-span.md)

## Context

ADR 0018 cropped to the box every anchor pointing at the Campus spans, counting on five
such anchors inside a blog article's school card. The first real run, on Tatva Global
School's November report, produced four wrong pictures from that rule.

Two things were wrong. Yellow Slate's pages now carry **two** copies of each school's
links, one rendered and one not. An element that is not rendered reports a box of all
zeros, which sits at the page's top-left corner, so the span ran from the site header
down past two other schools. And the rendered copy links a school from only the two
buttons at the foot of its card, so once the unrendered ones were dropped the span
became that button strip: 1400 by 90 points of nothing.

Reaching the card itself — by walking up from the links to the largest ancestor holding
no other school — did produce the card, and it was still the wrong picture on a listing.
So we looked at what the delivered reports actually show, and found that they show two
different pictures, one for each kind of page. One rule was never going to give both.

On a **listing or search page** every hand-made screenshot is Yellow Slate's own header
bar, the page's heading and filters, then two rows of school cards with the Campus among
them. A Placement there is a position in a grid, and a card cut out on its own shows no
position.

On a **blog article** it is the opposite: the header bar and the Campus's own write-up,
opened out, and nothing else. No article title, no other school. The article is a list
of schools and the Campus's entry is the Placement. The September and October seeds
carry the identical picture, so it is a convention and not one person's choice.

Those two pieces are only next to each other when the Campus is near the top of its
page. In October every Campus was. In November, Tatva had slipped to the third row on
two of its four pages, where no single rectangle holds both the header and the Campus.

## Decision

The picture is two bands of the page, joined one above the other with the page between
them left out, and which two depends on the address.

A **blog article** (`/blog/...`): the head is the site's header bar, the body is the
Campus's own write-up. The run clicks that write-up's "Show More" first, because the
page ships it short and the delivered picture shows it open. The picture is cut at the
write-up's right edge: the article is two columns now and a "Parent Tools" panel begins
exactly where the write-up ends, so any margin past it brings half that panel in.

Any **other page**: the head runs from the top of the page to where the first row of
cards begins, which takes in the header, the heading and the filters; the body is the
row the Campus is in together with the row above it. A Campus in the first row takes the
row below it instead, so there are always two.

Joined, no picture is taller than one screenful. The delivered ones are a person's own
browser screenshot, so a listing's second row runs off the bottom of the window. Two
whole rows instead make the picture squarer than the box it goes in, and fitting it
there leaves it a quarter narrower and everything in it a quarter smaller to read. The
cut never lands above the Campus's own card.

When the two bands happen to be contiguous one rectangle is cut instead and the join
cannot be seen, which is the common case on a listing and always the case on an article.

Cards are found the way ADR 0018 found them, from the rendered links that point at each
school and the element those links share with nothing else; rows are the cards that
start at about the same height. The header bar is the page's `nav`, or its `header`. No
class name is read, because Yellow Slate's build renames them.

## Consequences

Every Placement Screenshot carries the Yellow Slate header, so a reader can see at a
glance which site and which page the Campus was found on.

The blog picture is about one to one and the delivered one is about six to five, both
squarer than the 3:2 box they go in. The hand-made deck stretched its picture sideways
to fill that box; this run does not, so the blog picture sits in the box about a quarter
narrower than the seed's, with everything in it correspondingly smaller. That is the
price of not distorting it, and it was taken knowingly.

A Campus far down a listing now gets a picture whose top and bottom are not contiguous.
Nothing marks the join. A reader who counts rows will get the wrong position; the page
and position are written down in `placements.json`, and the slide's own heading names
the Placement, so the picture is not what the position is read from.

The crop still does not prove which card is the Campus's on a listing: it is two rows
with up to eight schools in them, and nothing in the picture points at the Campus. The
same was true of every hand-made one. On an article there is only the Campus, so there
the picture does prove it.

Clicking "Show More" is the first thing a Monthly Run does to a Yellow Slate page rather
than merely read it. It is a layout change inside one card, it is looked for inside the
Campus's own write-up so another school's can never be opened, and nothing is submitted.
