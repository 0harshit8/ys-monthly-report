---
status: superseded by ADR-0008
---

# Monthly Reports are native Google Slides files

Yellow Slate's October reports are mostly PowerPoint `.pptx` files stored in
Drive, with a few native Google Slides among them. The Google Slides API cannot
read or edit a `.pptx` — to Google it is an opaque binary — so no automation is
possible while the Monthly Report is a PowerPoint file. We decided the Monthly
Report is authored and generated as a native Google Slides file, and `.pptx` or
PDF are produced by exporting at the end if a Client needs a file to keep.

## Consequences

- The existing `.pptx` reports must be converted to Google Slides once, to
  become the template. Conversion is not always faithful, so the template needs
  a visual check against the original.
- PDF export through Drive is capped at 10 MB per file. October's reports run up
  to 50.4 MB, so image-heavy reports will not export to PDF without the images
  being compressed first.
