# The Monthly Run is a script, not a model

Claude Code is how a Yellow Slate team member starts the Monthly Run and reads
its summary, but it is not what fills the reports. The reports have the same
shape every month and every number has exactly one correct value, so the work is
done by a deterministic script: it reads the Master Reports, fills each Monthly
Report, captures the Placement Screenshots, and prints what it did and what it
flagged.

## Consequences

- A wrong number is a bug with a root cause that can be fixed once, rather than
  a run that happened to go differently.
- Cost per Monthly Run is the external services only, and does not grow with the
  number of Clients.
- Anything genuinely irregular is flagged for a human instead of being
  improvised, which is what keeps Flagged Report meaningful.
