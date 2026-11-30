# Review is a list, and delivery is an email with the deck attached

The Monthly Run ends by printing one line per Client with its flags beside it. The
reviewer opens the Flagged Reports and a small sample of the rest. There is no approval
button, no status field and no queue: approval is the act of sending. Yellow Slate sends
each Monthly Report to its Client as an email with the PDF exported from the deck
attached (ADR 0012).

## Consequences

- Nothing has to track review state, so there is nothing to keep in sync and nothing to
  go stale.
- A report that is never sent leaves no trace that it was skipped. If Yellow Slate later
  needs to know what went out and when, that has to be added deliberately.
- Sending by attachment puts a hard ceiling on file size that a shared link would not.
  Gmail refuses attachments over 25 MB, and at least one October deck is 50.4 MB. The
  ceiling applies to the exported PDF, which is smaller than the deck, so the pipeline
  has to keep the screenshots small enough that the PDF sends.
