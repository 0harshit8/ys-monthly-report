---
name: field-map
description: Write one Client's field map at onboarding, so the Monthly Run knows which shape holds which value. Use when adding a new Client or when a Client's deck has been rebuilt.
---

# field-map

A front door. The work is done by the `field-map` agent, which runs on Opus because a
map written wrong repeats silently every month.

1. Ask which Client, if it was not said, and find that Client's existing Monthly Report.
2. Launch the `field-map` agent on it.
3. When it returns, show the person **the list of fields it was unsure about**. That list
   is the point of this step.
4. Tell them plainly: the first Monthly Report produced for this Client must be reviewed
   in full before the map is trusted.

Do not write or edit a field map yourself here, and do not run this during a Monthly Run.
