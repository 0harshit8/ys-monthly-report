# 08: The whole run, every Client, one sentence

**What to build:** A Yellow Slate team member types one sentence into the Claude Code
desktop app and every Client's Monthly Report for the month is produced, unattended. At
the end they read a plain-English summary saying what was done, what is flagged and what
was skipped, and they know which decks to open.

The same sentence works every month. A single Client can be redone on request, which is
the path for a deck that failed review.

**Blocked by:** 05, 06, 07

**Status:** ready-for-agent

- [ ] One command produces Monthly Reports for every Client that has the inputs it needs
- [ ] Finished decks land in a folder for that month, which is the answer to what is
      done
- [ ] Each finished deck is exported to a `.pdf` beside it, which is the file a person
      sends; a run that produces the deck but cannot export is flagged, not silently
      left without a PDF
- [ ] A Client whose Monthly Report already exists for that month is skipped, unless the
      run was asked to redo it
- [ ] A Client missing its seed Monthly Report, its field map or its Master Report is
      skipped and named, with the reason, and the run carries on
- [ ] A single named Client can be redone on its own
- [ ] The summary lists every Client on its own line with its flags, in plain English,
      and ends with totals and the spend
- [ ] One row is appended to the run log: date, clients in, done, flagged, failed, note
- [ ] The run log records what broke and what the next run should do differently, not
      what the output folder already says
- [ ] Nothing is emailed, sent or published
- [ ] Tests drive a run over several Clients mixing clean, flagged, skipped and failed,
      and assert on the summary wording and the log row
- [ ] Tests cover a redo of a single Client leaving the other decks untouched
