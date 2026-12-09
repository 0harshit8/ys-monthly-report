# What must be true of a finished Monthly Report

Written for whoever or whatever checks a deck. Every rule here is checkable.

## Numbers

- Every number traces to this month's Master Report for that Client. Nothing is
  estimated or typed in. One number may be carried over, and only this one: a Campus
  Block whose Campus has no row in this month's export keeps the seed's figures rather
  than borrowing the Campus above it, and the run flags the Monthly Report by that
  Campus's name, so a person reads that deck in full before it is sent.
- Total Leads and the Qualified / New split cover different periods and are not
  expected to add up, so nothing compares them (ADR 0013).
- No number is negative, blank or non-numeric.
- A Campus lead count that moved more than 50% either way from last month is suspicious.
  The report still shows the true number; the run flags the deck.

## Structure

- The deck has one Campus Block per Campus, in the order the seed report had them.
- Each Blog Ranking slide has exactly one Ranking Screenshot. A Campus Block may have
  several Blog Ranking slides: the delivered Kairos report has seven, one per Reported
  Keyword.
- Each Placement slide has exactly one Placement Screenshot.
- No slide is added or removed. The seed report decides the shape.

## Pictures

- Every image in the deck was captured during this run. No image survives from the seed.
- A Ranking Screenshot runs from the top of the Google results page, with the logo and
  the search box in frame, down to just past the place Yellow Slate is mentioned. Where
  to cut is decided by looking at the picture, not by a rule (ADR 0017). The run refuses
  a crop that starts more than 0.02 of the way in from the top-left corner.
- Each Blog Ranking slide carries exactly two left-pointing arrows over its screenshot:
  one at the search box, one at the Yellow Slate mention.
- The Blog Ranking text beside it reads `Blog ranking for keyword: <keyword>` and then a
  label in brackets, `AI Overview`, `Top` or `After School's Website` (ADR 0021).
  Never a position: `Top` says the mention was above the school's own site, never
  how high.
- A Placement Screenshot is cropped to the part of the Yellow Slate page that shows the
  Campus, located by its slug in the page.
- A finished Monthly Report has the PDF a person sends beside it, `<client-slug>.pdf`
  in the same folder, exported from that deck by PowerPoint (ADR 0012). A deck without
  one is not finished, whatever else is right about it.
- That PDF is newer than the deck beside it. An older one was exported from some
  earlier version, so it is not this Monthly Report and nothing may treat it as proof
  the deck was exported.
- The PDF exported from the finished deck is under 25 MB, so it can be emailed as an
  attachment.

## The field map it was built from

- Every Client with a seed Monthly Report has a field map. A Client whose deck is on
  disk and whose map has not been written yet is skipped and named, not passed over.
- A Monthly Report built from a field map nobody has checked is flagged. The run trusts
  the map, so a confidently wrong one reaches a school every month and nothing
  downstream notices (ADR 0011): the one guard is a person reading that first report in
  full and writing their name into the map's `reviewed`.
- A deck that does not fit the shape a field map has is skipped with the reason, rather
  than given a guessed map.

## Honesty

- A Campus that has slipped to a later page of a listing, or down the same page, is
  shown where it now is. The deck tells the truth and the run flags the slip.
- A Blog Ranking that has gone from being cited in Google's AI Overview to sitting
  below the school's own website is reported as it is, and flagged.
- A keyword Yellow Slate no longer ranks for is reported as it is. Only a person may
  swap it, in a later month.
