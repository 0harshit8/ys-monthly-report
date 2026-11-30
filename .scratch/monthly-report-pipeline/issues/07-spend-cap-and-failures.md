# 07: The spend cap, and what happens when DataForSEO fails

**What to build:** The run cannot spend more than five dollars of DataForSEO credit,
however badly it misbehaves, and a failure at DataForSEO costs one Client's Monthly
Report rather than the whole run.

Expected spend is under a dollar a month, so the cap is a guard against a loop, not a
budget.

**Blocked by:** 03

**Status:** ready-for-agent

- [ ] The run tracks what it has spent as it goes, counting every task and every
      screenshot
- [ ] The run stops before a request that would take it past five dollars
- [ ] On stopping, the run says in plain English that it hit the cap, how much it spent,
      which Clients were finished and which were not started
- [ ] Monthly Reports already produced before the cap was hit are kept
- [ ] The summary always states total spend, cap or no cap
- [ ] A DataForSEO error or timeout for one keyword flags that Client's Monthly Report
      and the run continues to the next Client
- [ ] A screenshot that cannot be downloaded flags that Monthly Report rather than
      leaving the seed's image in place unnoticed
- [ ] Tests cover the cap being reached part way through a multi-Client run
- [ ] Tests cover a DataForSEO error and a failed image download, and assert the run
      finishes
