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

**Status:** done

- [x] The run tracks what it has spent as it goes, counting every search and every
      screenshot
- [x] The run stops before a request that would take it past two dollars
- [x] On stopping, the run says in plain English that it hit the cap, how much it spent,
      which Clients were finished and which were not started
- [x] Monthly Reports already produced before the cap was hit are kept
- [x] The summary always states total spend, cap or no cap
- [x] A Decodo error or timeout for one keyword flags that Client's Monthly Report
      and the run continues to the next Client
- [x] A screenshot that cannot be downloaded flags that Monthly Report rather than
      leaving the seed's image in place unnoticed
- [x] Tests cover the cap being reached part way through a multi-Client run
- [x] Tests cover a Decodo error and a failed image download, and assert the run
      finishes

## Comments

**2026-12-02** — Provider swapped to Decodo (ADR 0016) and the cap halved to two dollars
per run. The reason is in the body: Decodo's five dollars is the whole month, not a
balance, so the old cap no longer protected anything. Tracking spend across runs was
considered and left out, because the free plan stops serving rather than billing.

**2026-12-07, built.** 105 tests pass, 8 of them new. The cap is in the fetch half and
nowhere else, because that is the only half that spends: one Decodo request per Reported
Keyword. Placement Screenshots come off Yellow Slate's own site through the run's own
browser and cost nothing, and the build half buys nothing at all.

**"Every search and every screenshot" is now one thing.** The ticket was written when
DataForSEO charged for a search and charged again for a picture. Decodo's `--headless
png` is one paid request that returns both, and the run never asks for positions
(ADR 0016), so there is one number to count and nothing to add up. Counted at $0.0015 a
request, Decodo's published premium-with-JavaScript rate, which is the dearest of the
three rates the call could be billed at — a run should not report its spend lower than
the bill.

**A failed request counts.** The thing a cap exists to stop is a loop, and a loop of
failing requests that counted nothing would spin past any cap for ever. So the counter
goes up before the call, whatever comes back. If Decodo does not bill failures, a run
with a broken provider stops a little earlier than it strictly had to, which is the safe
direction.

**What a capped run says.** Three lines: what it spent against what it was allowed, then
which Clients finished, which one it was in the middle of, and which it never started,
then that the screenshots already paid for are kept. The Client it stopped inside is
named separately from the two lists, because a Client half fetched is neither done nor
untouched and whoever reads this has to know which it was.

**Nothing paid for is thrown away.** The crops file and the placements file are written
even on a capped run, so a rerun does not buy the same screenshots twice. "Monthly
Reports already produced are kept" is stronger than it needs to be here: no Monthly
Report can be lost to the cap, because the half that produces decks spends nothing. The
test says it the way a person would check it — a capped fetch, then a build, and a deck
on disk for every Client including the ones the cap never reached. They are flagged, not
missing.

**The cap is 2.00 and only the tests change it.** Passed in as `cap=` beside `buy=` and
`take=`, the way the stubs already go in. No `--cap` flag: a person who wants a different
ceiling is making a decision about a shared monthly allowance, not typing a number on one
command. A run that hits the cap still exits 0 — it did not fail, it stopped on purpose
and said so.

**One existing test was loosened, and it should be said plainly.**
`test_nothing_in_the_run_can_reach_the_network_at_all` scanned every `tools/*.py` for the
text "requests", among others, and this module's own prose says "requests" about Decodo.
It now looks for `import requests` and `from requests`, which is what the test's docstring
always meant. A network client reached for by `__import__` would slip through, as it would
have before.

**Known gaps.**

- The spend is stated in the fetch half's summary, which is the summary of the half that
  spends. Issue 08 wants one summary ending with the spend; it will have to either run
  both halves under one command or write the number down, because today nothing persists
  it. Deliberately not built in advance.
- No spend is tracked across runs, per the body of this ticket and ADR 0016. The free
  plan's own $5 ceiling is the backstop and it stops serving rather than billing.
- $0.0015 is a published rate, not a figure read off an invoice. Nobody has compared a
  run's printed spend with what Decodo actually billed, and the ADR's own estimate of
  $0.31 to $0.70 was worked out when a keyword meant two requests.
- The cap has never been reached by a real run. Every test drives it with a cap of a few
  requests rather than 1,334 of them.
