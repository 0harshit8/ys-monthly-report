# The Monthly Run is a script, not a model

**Amended 2026-12-02 by ADR 0017, which is the one exception.** Claude now crops each
Ranking Screenshot inside the run. Two consequences below no longer hold as written: cost
per run does grow with the number of Clients, by about 125 model calls a month, and one
step is decided per page rather than flagged. Everything about numbers stands unchanged —
every value still has exactly one correct answer and is produced by a script. ADR 0017
states what it breaks and why it was accepted.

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
