# Master Reports arrive as local files, with the CRM API as the real fix

The Yellow Slate CRM has no API available yet, so for now a person exports each Client's
Master Report and saves it to a folder on the machine that runs the pipeline. The
pipeline reads it from disk.

## Consequences

- The export stays a manual step, so the Monthly Run is not fully unattended until the
  CRM API exists.
- Getting the CRM API from Yellow Slate's tech team remains the single biggest saving
  left, and swapping the file reader for an API client is a contained change.
