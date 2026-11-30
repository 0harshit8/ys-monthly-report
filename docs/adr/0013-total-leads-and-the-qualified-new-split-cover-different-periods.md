# Total Leads and the Qualified / New split cover different periods

The Kairos International School Monthly Report shows Total Leads of 61 on slide 3 and,
in the sentence beside it, "We have 18 Qualified Lead and 4 New Leads". 18 plus 4 is 22,
not 61. Confirmed with the user on 2026-11-30: the two figures are not meant to add up,
because they cover different periods. Total Leads is a wider window than the Qualified
and New counts.

The real November export confirms it: Total Leads 145, Qualified Leads 23, Total New
Leads 4. 23 plus 4 is 27, not 145, in the source data itself rather than only in a
hand-built deck.

So the check "Qualified Leads plus New Leads equals Total Leads" is wrong and is not
implemented. Running it would flag every Monthly Report, every month, for a fault that
does not exist, which is the fastest way to teach a reviewer to ignore flags.

This replaces user story 12 in `.scratch/monthly-report-pipeline/spec.md` and the
matching line in `monthly-report/context/report-rules.md`.

## Considered Options

Keeping the check and flagging the deck was rejected: the figures disagree by design, so
the flag carries no information. Keeping it as a soft flag rather than a failure was
rejected for the same reason.

## Consequences

- Nothing now ties the Qualified and New counts to the Total. An export that reports a
  wrong split cannot be caught by arithmetic; the remaining guards are that each number
  is present, numeric and non-negative, and matches this month's Master Report.
- Which period each figure covers is not yet known, only that they differ. Recorded as
  an open question. Until it is answered, no check can compare the two.
- The 50% month-on-month movement check (user story 11, not yet built) becomes the main
  guard against a broken export, because it is the only one that looks at whether a
  number is plausible rather than merely well formed.
