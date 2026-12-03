# Claude makes each Client's field map once; the script uses it every month

A Monthly Report is hand-made, so nothing inside the file says which box holds the lead
count and which holds the campus name. A script cannot work that out, and asking a
person to mark up 60 decks would cost about twelve hours. Claude can read a deck and
produce the map. So the map is made once per Client by Claude, checked by a human the
first time, and frozen. From then on the Monthly Run is a plain script reading that map.

This sharpens ADR 0003 rather than contradicting it. The model does the one-off
understanding. The run itself stays deterministic, with no model in it.

**That last sentence stopped being true on 2026-12-02.** ADR 0017 puts one model step
inside the run, cropping each Ranking Screenshot. It does not affect this decision: the
field map is still made once per Client and frozen, and the run still reads it as a plain
script. Only the claim about the run containing no model at all has changed.

## Considered Options

Matching fields by the label text beside them every month was rejected as the primary
mechanism: decks word things differently and a near miss means a wrong number reaching a
school silently. It is kept as a cross-check. Having a person map each deck by hand was
rejected on cost. Rebuilding all 60 reports from one standard template was rejected
because Clients would see their report change shape.

## Consequences

- Adding Client 61 costs one Claude pass over their existing deck, not 25 minutes every
  month, so the cost of a new Client stays near zero as intended.
- A wrong map repeats silently every month, so the first run for each Client must be
  reviewed in full before the map is trusted.
- The script re-checks the label beside each mapped box against what it said last month.
  If a deck was edited and the map has drifted, that Monthly Report is flagged rather
  than published with a wrong number.
- Field maps are files that have to be stored, versioned and kept beside the decks they
  describe.
