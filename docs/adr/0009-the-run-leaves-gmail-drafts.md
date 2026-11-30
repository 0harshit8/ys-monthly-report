---
status: deferred
---

# Gmail drafts are deliberately out of scope for now

The run could end by creating one Gmail draft per Client, already addressed with the
Monthly Report attached, leaving a person only to glance and click send. Yellow Slate has
decided not to build that yet. Sending stays entirely manual, as ADR 0007 describes, and
drafts remain an option for later.

## Consequences

- The pipeline needs no Google connection of any kind, so ADR 0008 holds completely: no
  Google account, no scopes, no OAuth.
- Where Client email addresses live stays an open question, and only becomes one if
  drafting is built.
- Writing and sending 60 emails by hand costs roughly 20-30 minutes a month. That is a
  large share of the one-hour target for work carrying no judgement, so this is the
  obvious next saving once the pipeline itself is working.
- Gmail's 25 MB attachment limit still applies at send time, to the exported PDF (ADR
  0012), where a person meets it rather than the pipeline.
