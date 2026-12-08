---
name: field-map
description: Settle one Client's field map at onboarding, so the Monthly Run knows which shape holds which value. Use when adding a new Client or when a Client's deck has been rebuilt.
---

# field-map

A front door. The work is done by the `field-map` agent, which runs on Opus because a
map settled wrong repeats silently every month.

1. Ask which Client, if it was not said, and find that Client's existing Monthly Report
   in `seeds/`. The newest month on disk is the one to read.
2. Launch the `field-map` agent on it. It drafts the map with
   `tools/draft_field_map.py`, checks the draft against the deck, and saves the result
   (ADR 0020).
3. When it returns, show the person **the list of fields it was unsure about**. That list
   is the point of this step.
4. Tell them plainly: the first Monthly Report produced for this Client must be read in
   full before the map is trusted, and the run will flag that deck until the map's
   `reviewed` is filled in. Filling it in is theirs, not yours.

Do not write or edit a field map yourself here, and do not run this during a Monthly Run.
