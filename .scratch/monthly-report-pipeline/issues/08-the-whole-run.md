# 08: The whole run, every Client, one sentence

**What to build:** A Yellow Slate team member types one sentence into the Claude Code
desktop app and every Client's Monthly Report for the month is produced, unattended. At
the end they read a plain-English summary saying what was done, what is flagged and what
was skipped, and they know which decks to open.

The same sentence works every month. A single Client can be redone on request, which is
the path for a deck that failed review.

**Blocked by:** 05, 06, 07

**Status:** done

- [x] One command produces Monthly Reports for every Client that has the inputs it needs
- [x] Finished decks land in a folder for that month, which is the answer to what is
      done
- [x] Each finished deck is exported to a `.pdf` beside it, which is the file a person
      sends; a run that produces the deck but cannot export is flagged, not silently
      left without a PDF
- [x] A Client whose Monthly Report already exists for that month is skipped, unless the
      run was asked to redo it
- [x] A Client missing its seed Monthly Report, its field map or its Master Report is
      skipped and named, with the reason, and the run carries on
- [x] A single named Client can be redone on its own
- [x] The summary lists every Client on its own line with its flags, in plain English,
      and ends with totals and the spend
- [x] One row is appended to the run log: date, clients in, done, flagged, failed, note
- [x] The run log records what broke and what the next run should do differently, not
      what the output folder already says
- [x] Nothing is emailed, sent or published
- [x] Tests drive a run over several Clients mixing clean, flagged, skipped and failed,
      and assert on the summary wording and the log row
- [x] Tests cover a redo of a single Client leaving the other decks untouched

## Comments

**2026-12-07, built.** 118 tests pass, 13 of them new. Most of the ticket was already
standing: one command has run every Client since issue 01, the decks have landed in
`output/<YYYY-MM>/` since then, a Client with a missing input has been skipped by name
and the run carried on, and `--client` has named one Client since issue 01 as well.
Four things were missing, and they are what this ticket added.

**The PDF, which is the only file anybody sends.** `export/powerpoint.py` opens the
finished deck read-only and with no window and calls `SaveAs(dest, 32)` — the exact
call ADR 0012 wrote down, through the PowerPoint already on this machine. It needs
`pywin32`, which is the first thing in the pipeline that is not pure Python; it is
installed here now. Nothing quits PowerPoint: `Dispatch` attaches to the copy a person
may already have open, and quitting that would take their unsaved work with it. An
instance the run started goes when the run does, and no process was left behind.
Measured today against a real 2026-11 deck: 3.6 MB of `.pptx` out as 2.1 MB of PDF,
about 7.5 seconds a deck, so roughly ten minutes over Yellow Slate's Clients. The
export happens before the checks run, so issue 06's 25 MB flag now has this run's PDF
to weigh rather than nothing.

**A deck with no PDF is flagged, and it is not "done".** A failure at PowerPoint costs
that one Client its PDF and nothing else. The file is looked for afterwards as well,
because an exporter that returns quietly having written nothing would otherwise leave
last build's PDF standing in for this one.

**Typing the same sentence twice does not rebuild what is finished.** A Client with
both files in this month's folder is left alone and said so, which is what makes a run
of sixty resumable: a run that stopped half way is carried on by typing the same
command again. Both files, because a Client whose export failed has nothing to send and
a run that called it done would bury the thing the last run flagged. A PDF merely older
than its deck is left alone on purpose — that is a reviewer who corrected a Flagged
Report by hand and has still to export it (ADR 0012), and rebuilding from the seed would
throw their work away. There is a test for each of those three states.

**`--client` is the redo, and the only thing that writes over a Monthly Report.** It
ignores what is already there, which is the path for a deck that failed review. A test
drives it over two Clients and asserts the other deck was not so much as touched.

**The spend had to be written down.** Issue 07 left this open: the half that spends is
not the half that prints the summary. Each fetch now appends its request count to
`output/<YYYY-MM>/decodo-requests.txt` and the build half sums the month and ends its
summary with it. Appended, not written over, so a month that needed a second fetch
after a cap or an outage reports what both of them spent. No record at all and a record
of zero are different things and read differently: the first is a build whose
screenshots came from somewhere this run cannot see.

**The run log stopped repeating the output folder.** The note used to count the
screenshots placed and list what was skipped — the first is in the summary and in the
folder, and `memory/run-log.md`'s own header has always said this file holds "only what
the folder cannot say". It now carries the month, then what broke and what to do about
it: each skipped Client with its reason and the `--client` command that redoes it, and
any deck that came out with no PDF with what to check. A run where nothing broke says
"nothing broke".

**Wording.** A Client left alone reads "left alone", not "skipped", and the totals line
counts them separately from the skipped ones, so the five numbers still add up to the
Clients that went in. The ticket says "skipped"; a summary that used one word for a
Client that needs attention and a Client that needs none would be read wrong once and
never trusted again.

**Not covered, and the honest bits.**

- `export/powerpoint.py` has no automated test. COM is stubbed suite-wide, so a typo in
  the real call would only show up on a live run; it was driven by hand four times
  today against a real deck, which is all the evidence there is.
- `pywin32` is installed on this machine and recorded in two documents, but this repo
  has no requirements file at all — `python-pptx` and `playwright` are undeclared too —
  so nothing stops the next machine from being short of it.
- The run log's `failed` column holds the Clients that produced nothing. A deck that
  came out without its PDF is counted in `flagged` and named in the note instead, which
  is a reading of that column, not the only one.
- A corrupted `decodo-requests.txt` reads as no record rather than as a problem. A run
  of sixty decks must not stop over the note it keeps about its own spend.
- "A Client missing its field map is skipped and named" can only mean the Client named
  on the command line, which was already the case. The field maps in `context/field-maps/`
  *are* the list of Clients: nothing else in the repo says who they are. That is issue
  09's, and until it lands a Client without a field map is not skipped, it is unseen.
- Nobody has run the whole thing over all 78 real decks. Every test runs on one, two or
  six Clients built from the Kairos and Global Edge fixtures.

**2026-12-07, after review.** Reviewed on both axes. Seven fixes, two tests added,
nothing else changed.

**A deck with no PDF was being called done by the next run.** The skip asked only
whether the `.pptx` existed, so a run where PowerPoint failed for ten Clients would be
followed by a run reporting those ten as "left alone" with no flags — and only the
previous log row would still carry the news. The skip asks for both files now, which is
the fix the spec review proposed, and the hand-corrected case above is why it is the
files and not their timestamps that decide it.

**The mixed run had no failed Client in it.** The ticket asks for clean, flagged,
skipped and failed in one run; the test had clean, flagged, skipped twice and already
done. Six Clients now, one of whose exports fails, and the row it logs is asserted.

**An exception class nobody caught.** `ExportProblem` wrapped every COM error and
re-prefixed its message, so the flag read "could not be exported to PDF, ExportProblem:
AttributeError: Open". Gone: the real error reaches the flag with one name on it.

**A wrapper that justified itself with a reason that was not true.** `_export_pdf`
existed to defer importing PowerPoint, which `to_pdf` already does inside itself.
`monthly_report` imports the module the way it imports `ranking.decodo`, and the suite
patches `powerpoint.to_pdf` in the module that owns it, so a test calling it straight
cannot open PowerPoint either — which the old patch allowed.

**Three smaller ones.** `_export` returned flags and wrote into the result at the same
time, where every helper beside it just returns; it returns the PDF path now. The path
to the spend record was built inline in both functions that touch it, so it is
`_spend_path(output, month)` beside `_placements_path`. And a skipped Client's log entry
read "once that is there", which says nothing useful about an export missing a column.

**Two new rules recorded where they belong.** `context/report-rules.md` now says a
finished Monthly Report has its PDF beside it and that the PDF is newer than the deck —
both checkable, which is that file's standard, and the second is the invariant ADR 0012
demands. The spend record is in `GLOSSARY.md` beside the crops file and the placements
file, which is where the other two files that carry work between the halves live.

**What the review raised and was left alone, with reasons.**

- *`--client` always writes over the deck, so it cannot be used to re-check a Client
  whose Flagged Report was corrected by hand.* It is not meant to be:
  `tools/verify_monthly-report.py` checks one produced deck on its own without building
  anything, and that is the command for it. The ticket calls `--client` the path for a
  deck that failed review, which is a rebuild.
- *Two ways to put a stand-in exporter in: the `export=` parameter and the suite-wide
  patch.* The browser already has exactly that pair — `take=` for the tests that care
  and an autouse refusal for the rest — and the reason is the same: 46 tests build
  decks and none of them should know PowerPoint exists.
- *`verify.this_decks_pdf` is an accessor living in the file of checks.* It is the one
  place that decides whether a PDF belongs to the deck beside it, which is ADR 0012's
  rule and was already written in `verify.py`. Two callers, one definition; moving it
  would mean two files owning one rule.
