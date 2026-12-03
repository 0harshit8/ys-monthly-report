"""The one step of a Monthly Run that is not a deterministic script.

Claude looks at each Ranking Screenshot and crops it (ADR 0017), and the picture it
looks at is bought from Decodo (ADR 0016). Both reach outside the process, so neither
can live in `tools/`, where a test asserts the run's own code imports no network
library.
"""
