# 24. A Ranking Screenshot is two bands of the page joined

Date: 2026-12-09

## Status

Accepted

## Context

ADR 0017 settles that Claude looks at each Ranking Screenshot and decides the crop. What
it decided was one rectangle, running from the page's top-left corner down to just past
the Yellow Slate mention, because every hand-made crop in a delivered report has
Google's logo and search box in frame.

The first real run showed what that costs now. Google's AI Overview has grown: on
"tatva global school infrastructure" the organic results begin about three thousand
pixels down a four-thousand-pixel page. An honest rectangle from the logo to the mention
came out 998 by 3384 — three and a half times taller than wide — and the slide's picture
box is one and a half times **wider** than tall. The picture was squeezed to fill the
box, five and a half times over, and nobody could read it.

Looking again at a delivered crop settles it. Zoom in on the seam below the search box
in Tatva Global School's October report and the search box is **sliced flat**, with a
band of results joined straight underneath. The hand-made crops were never one
rectangle. They are two bands of the page with the middle left out, which is how they
stayed the shape of the slide's box while keeping the search box in frame.

Their short shape was read as a short page. It was a cut.

## Decision

A crop is two bands of the page, cut at the same left and right and joined one straight
on top of the other:

- **head** — the strip at the very top, holding Google's logo and the search box. It
  starts at the page's top-left corner, as before.
- **body** — the band the Yellow Slate mention sits in, with two or three results above
  it so a reader can see what Yellow Slate is above or below.

The page between the two is left out. The body must start at or below the head's bottom,
so no strip is shown twice. The two arrow heights are fractions of the joined picture.

## Consequences

The picture is the shape of the slide's box whatever Google puts at the top of the page,
and the label stays checkable because the results around the mention are in frame.

Nothing here decides where the bands go: that is still the look, and still Claude's
(ADR 0017). The brief now asks for a shape as well as a boundary.

A reader of the slide cannot tell how far down the page the mention was, because the cut
hides it. They could not before either — a crop that ran the whole way down was so
flattened that nothing in it could be read — and the Blog Ranking label is what says
where the mention sat, in words, which is the whole of ADR 0021.

Pictures are no longer stretched to fill the box they are given. A picture whose shape
does not match its box is fitted inside it and centred, so a bad crop now shows up as a
small picture rather than a smeared one, which is a thing a reviewer can see.
