# Monthly Reports are PowerPoint files, edited directly, with no Google involved

Yellow Slate's reports are authored and kept as `.pptx` files. Nobody needs them to be
Google Slides. The pipeline therefore opens the previous `.pptx`, replaces the text and
the images inside it, and writes a new `.pptx`. No Google account, no Google API, nothing
converted on the way in. The Client is sent a PDF exported from the finished deck as the
last step (ADR 0012).

## Considered Options

Converting everything to native Google Slides and driving the Slides API was the earlier
decision (ADR 0001), taken because the brief said the output had to stay Google Slides.
It turned out nothing required that. The Google route would have cost a one-off
conversion of 60 decks with a human checking each for layout damage, then two lossy
conversions of every deck every month, because Slides can only edit Slides and Yellow
Slate authors in PowerPoint.

## Consequences

- ADR 0001 and ADR 0004 are superseded. No OAuth, no app verification, no 7-day sign-in
  expiry, no Slides or Drive quotas, no 15 GB storage ceiling, and no question of who
  owns the files.
- Fidelity improves, because nothing is converted while the deck is being built. What
  the pipeline edits is the deck the Client's PDF is exported from.
- A reviewer who wants to correct a deck by hand opens it in PowerPoint, not in a
  browser. There is no shareable link unless someone makes one.
- Yellow Slate keeps full control of the files: they are ordinary documents on a machine
  and in email, not objects in a third party's account.
