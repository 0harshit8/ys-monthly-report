# 07: The spend cap, and what happens when Decodo fails

**What to build:** The run cannot spend more than two dollars of Decodo credit, however
badly it misbehaves, and a failure at Decodo costs one Client's Monthly Report rather
than the whole run.

Expected spend is $0.31 to $0.70 a month (ADR 0016), so the cap is a guard against a
loop, not a budget.

The cap is **two dollars per run, not five**, and the run does not track spend across
runs. Decodo's free plan is $5 for the whole calendar month, where DataForSEO's five
dollars was a balance that got topped up. A per-run cap of $5 would let one runaway run
eat the entire month. Two dollars means a runaway run burns well under half the month,
and the plan's own ceiling is the backstop: it stops serving rather than billing. That
is deliberately cheaper to build than a month-to-date spend file.

**Blocked by:** 03

**Status:** ready-for-agent

- [ ] The run tracks what it has spent as it goes, counting every search and every
      screenshot
- [ ] The run stops before a request that would take it past two dollars
- [ ] On stopping, the run says in plain English that it hit the cap, how much it spent,
      which Clients were finished and which were not started
- [ ] Monthly Reports already produced before the cap was hit are kept
- [ ] The summary always states total spend, cap or no cap
- [ ] A Decodo error or timeout for one keyword flags that Client's Monthly Report
      and the run continues to the next Client
- [ ] A screenshot that cannot be downloaded flags that Monthly Report rather than
      leaving the seed's image in place unnoticed
- [ ] Tests cover the cap being reached part way through a multi-Client run
- [ ] Tests cover a Decodo error and a failed image download, and assert the run
      finishes

## Comments

**2026-12-02** — Provider swapped to Decodo (ADR 0016) and the cap halved to two dollars
per run. The reason is in the body: Decodo's five dollars is the whole month, not a
balance, so the old cap no longer protected anything. Tracking spend across runs was
considered and left out, because the free plan stops serving rather than billing.
