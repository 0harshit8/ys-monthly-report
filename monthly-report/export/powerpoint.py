"""Export one Monthly Report to the PDF a Client is sent, using PowerPoint itself.

PowerPoint is the converter Yellow Slate's team already trusts, because exporting by
hand is what they do today (ADR 0012). Outside `tools/` for the same reason
`ranking/decodo.py` is: this is the one thing in the run that talks to software that is
not Python, and a test keeps `tools/` free of anything like it.
"""

PDF = 32  # ppSaveAsPDF, PowerPoint's own number for the format.


def to_pdf(deck_path):
    """Write `<deck>.pdf` beside the deck and return its path.

    Opened read-only and with no window, so a deck a reviewer has open in PowerPoint
    is not fought over. Nothing here quits PowerPoint: `Dispatch` attaches to the copy
    a person already has open, and quitting that would take their unsaved work with it.
    An instance this started instead goes when the last reference to it does, which is
    the end of the run. Measured 2026-12-07: about 7.5 seconds a deck, so roughly ten
    minutes across all of Yellow Slate's Clients.
    """
    import win32com.client  # pywin32, and only ever on the machine that runs the run.

    # PowerPoint resolves a relative path against its own working directory, not this
    # process's, so `--output output` reached it as a path it could not find and the
    # deck came out with no PDF to send. Absolute here rather than at the caller: every
    # caller would otherwise have to remember, and one forgetting costs a Client's PDF.
    deck_path = deck_path.resolve()
    pdf_path = deck_path.with_suffix(".pdf")
    app = win32com.client.Dispatch("PowerPoint.Application")
    deck = app.Presentations.Open(str(deck_path), ReadOnly=True, WithWindow=False)
    try:
        deck.SaveAs(str(pdf_path), PDF)
    finally:
        deck.Close()
    return pdf_path
