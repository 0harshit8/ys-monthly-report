# What the three DataForSEO one-offs found

`labs-ranked.py`, `oakridge-depth100.py` and `tracker-replay.py` are dead code: the
credentials are gone and Google results now come from Decodo (ADR 0016). Each one asked a
real question and none of the answers was written down anywhere. They are here so the
output folders can be deleted without losing them.

## tracker-replay.py: DataForSEO's SERP API is a coin toss on the tracker's own keywords

The question was whether Yellow Slate going missing is caused by the *keyword class*
(brand questions behave differently from blog keywords) or by the n8n tracker's
*parameters* (country-level India, depth 100, desktop).

It is neither. It is the provider.

The tracker's exact parameters were replayed twice, minutes apart, using its own
"any URL containing yellowslate.com/blog/" match rule:

| keyword | tracker, week of 2026-08-11 | run A | run B |
|---|---|---|---|
| best schools in hyderabad | 1 | absent from 94 organic | **1** |
| best schools in Chennai | 19 | absent from 86 | absent from 83 |
| schools in gachibowli | 25 | absent from 95 | absent from 96 |

The first row is the finding. Same keyword, same parameters, minutes apart: absent from
ninety-four results, then first. A provider that answers both ways in one sitting cannot
be checked by asking it again.

**This makes every DataForSEO "absent" recorded in this repo unreliable, including the
one below.** An absence from DataForSEO is not evidence that a page does not rank.

## oakridge-depth100.py: still no answer about Oakridge

The screenshot run saw page one only, where `oakridge.in` appeared for none of its own
brand questions. Page one cannot tell "not ranking" from "ranking at 14", so this asked
the same three keywords at depth 100 from Hyderabad, checking both the school's own
domain and the Nord Anglia group site its Google Business listings point at.

Both domains were absent from all three results sets (65, 82 and 83 organic results).

That looked like a finding until `tracker-replay.py` above. Read together, the honest
statement is that **where Oakridge ranks for its own brand questions is untested**, and
it needs one Decodo search per keyword to settle. It matters because the report covers
Oakridge campuses and the Blog Ranking slide needs a number.

## labs-ranked.py: the index could see what the live SERP API could not

DataForSEO Labs `ranked_keywords` was asked what `yellowslate.com` ranks for in India.
Its index returned 69 keywords: 16 at #1, 44 in positions 2 to 10, 9 at 11 or deeper,
all of them `yellowslate.com/blog/` URLs, including "best schools in hyderabad" at #1 —
the same keyword the live SERP API could not find minutes earlier.

So DataForSEO always knew about Yellow Slate. Only its live page fetch was unreliable.
That distinction is worth keeping: the swap in ADR 0016 is about one endpoint being
unusable, not about the vendor being ignorant.

Not actionable now, because the credentials are gone. Recorded because the shape is
attractive if per-keyword live searches ever become the bottleneck: one request covers
every keyword at once instead of ~94 paid searches, it is refreshed weekly so it has no
run-to-run jitter, and it is the only option seen so far that gives a position without
fetching a page. It gives no screenshot, and weekly means a report can cite a rank that
is six days old.
