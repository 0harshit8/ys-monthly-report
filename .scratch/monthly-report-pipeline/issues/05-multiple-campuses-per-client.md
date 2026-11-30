# 05: A Client with several Campuses

**What to build:** A Client whose Monthly Report repeats its structure once per Campus
gets every Campus Block filled, each from its own row of the Master Report. Global Edge
School is the worked example: 47 slides across several Campuses.

The seed deck decides how many Campus Blocks there are and how many Placement slides sit
inside each. The run adds and removes nothing.

**Blocked by:** 01

**Status:** ready-for-agent

- [ ] The run finds every Campus Block in the seed deck and the Campus each one belongs
      to
- [ ] Each Campus Block is filled from that Campus's own row of the Master Report, never
      from another Campus's
- [ ] The number of Campus Blocks and Placement slides in the produced deck matches the
      seed exactly
- [ ] A Campus present in the deck but missing from the Master Report flags that Monthly
      Report rather than being filled with anything
- [ ] A Campus present in the Master Report but absent from the deck is reported in the
      summary, and no slide is added for it
- [ ] Tests use a real multi-Campus seed deck from the October reports
- [ ] Tests assert that two Campuses in one deck get different numbers, so a mix-up
      would fail
