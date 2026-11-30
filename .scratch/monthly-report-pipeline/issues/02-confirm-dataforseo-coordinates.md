# 02: Confirm DataForSEO's coordinates line up with its screenshot

**What to build:** An answer to the one unverified assumption in ADR 0010. DataForSEO
returns a pixel rectangle for each organic result and, separately, a screenshot of the
results page. The documentation never says the two share a pixel space, and the
screenshot takes its own width, height and scale factor.

Run one real keyword through both, hold the scale factor at 1, match the widths, and
check whether cropping the image at the rectangle actually lands just past the Yellow
Slate result. Write the answer down.

This is an experiment, not a slice of the product. It exists because finding this out
after ticket 03 is built would be expensive.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

- [ ] One real Reported Keyword is sent to DataForSEO on the standard queue, advanced
      result type, with rectangle calculation switched on
- [ ] The screenshot for the same task is fetched and saved the same day
- [ ] The image is cropped at the rectangle for the yellowslate.com result and the
      result is looked at by a human
- [ ] The finding is recorded in ADR 0010, replacing the "unverified" note either way
- [ ] If the coordinates do not line up, the scale factor and width settings that would
      make them line up are recorded, or the fallback is confirmed as necessary
- [ ] Total spend for this experiment is under one dollar
