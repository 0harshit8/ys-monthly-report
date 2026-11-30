# Reports are delivered as a PDF exported from the deck

Yellow Slate's team builds the Monthly Report as a `.pptx`, exports it to PDF, and emails
the Client the PDF. The deck is the working file; the PDF is what the Client receives. The
Monthly Run therefore writes both for each Client: the `.pptx`, which is also next month's
seed (ADR 0006), and a `.pdf` beside it, which is the file a person attaches and sends.

The export uses the PowerPoint already installed on the machine that runs the pipeline,
because that is the converter whose output the team already trusts — it is literally what
they do by hand today. Confirmed present 2026-11-30: Office 16 at
`C:\Program Files\Microsoft Office\Root\Office16\POWERPNT.EXE`, with
`PowerPoint.Application` registered for COM, and no LibreOffice installed. The export
call is `Presentations.Open(path, ReadOnly=True, WithWindow=False)` then
`SaveAs(dest, 32)`.

## Consequences

- ADR 0008 is narrowed, not overturned. Editing is still native `.pptx` with nothing
  converted on the way in. The one conversion is the last step, on a file nobody edits
  afterwards, which is a different thing from the two lossy conversions every month that
  ADR 0008 rejected.
- The 25 MB attachment ceiling applies to the PDF, not the deck, and the flag has to
  weigh the PDF. Measured 2026-11-30 on a real 21-slide report whose bytes are 93%
  images: 3.41 MB of `.pptx` exported to 1.93 MB of PDF, 57%. At that ratio the 50.4 MB
  October deck would still come out near 28 MB, so the flag earns its place. Exporting at
  screen intent rather than print would shrink it further and is untested.
- The Client cannot edit or reflow the report, and cannot see the speaker notes or stray
  off-slide objects a `.pptx` carries. That is a gain, not a loss.
- A reviewer who corrects a Flagged Report by hand in PowerPoint has to export it again.
  The run must not treat the presence of a PDF as proof it matches the deck beside it.
- The run now depends on software outside Python being installed. It is the first such
  dependency in the pipeline, and the first thing to check when a run fails on a new
  machine.
- Fonts and layout are resolved at export time by whatever is installed locally. A font
  missing on the pipeline machine becomes visible to the Client, where previously
  PowerPoint on the Client's own machine would have substituted it.
