---
status: superseded by ADR-0008
---

# The pipeline runs on an ordinary Gmail account, not Google Workspace

Yellow Slate uses a personal Gmail account and has decided against buying a Google
Workspace seat for this. The pipeline therefore runs as that one person, and every
Monthly Report lives in and is owned by that person's My Drive.

## Consequences

- No Shared Drives, so Yellow Slate as a company never owns the reports. If that person
  leaves or loses the account, the reports go with them, and consumer-to-consumer
  ownership transfer has to be accepted by hand, one file at a time.
- 15 GB of storage shared with that account's Gmail and Photos, and native Slides files
  have counted against it since June 2021. At roughly 380 MB a month the account fills in
  about three to four years, sooner if the mailbox is large.
- Service accounts are unusable, because a robot account cannot own files without a
  Shared Drive. A human signs in once and the pipeline reuses that sign-in.
- The Google sign-in cannot be marked Internal, because there is no organisation. It must
  be published to Production or set to Personal mode; left in Testing, the saved sign-in
  expires every 7 days and the Monthly Run breaks every month.
- Buying one seat later reverses all of this, but the reports already created would need
  migrating.
