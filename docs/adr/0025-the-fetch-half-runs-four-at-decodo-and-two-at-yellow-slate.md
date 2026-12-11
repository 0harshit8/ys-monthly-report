# 25. The fetch half runs four at Decodo and two at Yellow Slate

Date: 2026-12-11

## Status

Accepted

## Context

The fetch half was strictly serial: one Decodo request at a time, then one headless
browser at a time. Measured over five Clients on 2026-12-10, it took 97 minutes — 54 of
them at Decodo over 65 requests, and 43 at Yellow Slate over 56 Placements.

Almost none of that is work. A Decodo request is about 44 seconds of waiting for Decodo
to render a results page, and a Placement walks up to fifteen listing pages with a two
second settle on each. The run sits still for nearly all of 97 minutes, and it has sixty
Clients to get through.

## Decision

One Client's Ranking Screenshots are bought `REQUESTS_AT_ONCE` at a time, and one
Client's Placement Screenshots are taken `PAGES_AT_ONCE` at a time. Clients are still
done one after another, so what a capped run says about them — finished, stopped part
way through, not started — still means what it said.

The two numbers are different on purpose: **four** at Decodo, **two** at Yellow Slate.
The reason is measured below.

Three things had to become safe to share:

- **The spend cap.** `Spend.take_one` asks and spends in one call, under one lock. Four
  workers that each asked "is there room for one more?" and then spent would all be told
  yes by the same last request, and the cap would be passed by three.
- **The retry budget.** Taken under a lock; the fifteen second pause is waited outside
  it, so four throttled workers share one pause rather than queueing four.
- **The file Decodo writes.** It is named after the keyword alone, so two Campuses
  reporting the same keyword write the same path. Keywords, not requests, are what gets
  spread across the four: a repeated keyword goes twice in the same worker, one after
  the other, instead of two requests writing over each other's picture.

## Why two at Yellow Slate and four at Decodo

A Decodo request costs a socket. A Yellow Slate page costs a whole headless browser, and
`yellowslate._ours_only` is a Python callback on **every single request that page
makes** — the thing that keeps CLAUDE.md's "opens yellowslate.com and nothing else"
true. Every browser's assets queue through this one process.

Measured on `/schools/hyderabad`, the heaviest page the run opens:

| Browsers at once | Result |
|---|---|
| 1 | loads in 16.1s |
| 2 | loads in 25.1s each |
| 4 | none of them loads at all |

At four, each browser reports a *sixty second* timeout after six minutes of wall clock,
because Playwright's timer lives in its node driver and the driver is too starved to
count. Run for real at four, Global Edge School lost 9 of its 16 Placements that way.
Run again at two, it lost none, and every Campus reported not found exactly as the
serial run had.

## Consequences

The fetch half is about three times faster. Global Edge School end to end: 5m10s to
fetch, 5m5s for the crop agent, 27s to build the deck and its PDF.

A timeout costs a Placement slide, and the line it prints is not the same news as a
Campus that has dropped off the listing. One says the run failed, the other says the
month went badly, and a reviewer must be able to tell them apart. That is the whole
reason for two rather than four: speed is not worth a slide that lies.

What the run writes down is unchanged. Jobs are collected first, run through a pool,
and walked back in the deck's own order, so `crops.json`, `placements.json` and the
printed lines read exactly as they did.

Which browser reaches its page first is now the operating system's business. A test that
asserted the browser was *called* in the deck's order now compares sorted lists; the
order of what is recorded is still asserted, because that is the part that matters.

The retry budget is per run, and it now spreads across whatever is in flight. Four
requests failing together take four slots and pause at the same moment, where one
keyword used to retry ten times alone. This is untested against a Decodo that is
actually throttling: both measured runs were clean.

The per-request Python callback is why this is two and not more. Narrowing it so that
only requests bound for somewhere other than Yellow Slate reach Python would likely let
the pool go wider — but that callback is what makes the "and nothing else" limit true,
so it is not a thing to change in passing.
