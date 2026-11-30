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

**Status:** ready-for-human

- [x] One real Reported Keyword is sent to DataForSEO on the standard queue, advanced
      result type, with rectangle calculation switched on
- [x] The screenshot for the same task is fetched and saved the same day
- [ ] The image is cropped at the rectangle for the yellowslate.com result and the
      result is looked at by a human
- [x] The finding is recorded in ADR 0010, replacing the "unverified" note either way
- [x] If the coordinates do not line up, the scale factor and width settings that would
      make them line up are recorded, or the fallback is confirmed as necessary
- [x] Total spend for this experiment is under one dollar

## Comments

**2026-11-30** — Answered. **No: the coordinates do not line up, and no setting makes
them.** The fallback is confirmed as necessary. The finding, the numbers and what the
run does not show are all in ADR 0010; this is the short version.

The scale is fine. The image came back exactly 1920 wide as asked and the x coordinates
match it. The y coordinates are wrong, because the result data and the screenshot are
two separate renders and Google served different content to each — a tall AI overview in
one, a one-line "can't generate" message in the other — so everything below sits about
720 pixels higher in the image than the coordinates say. Cropping at the first organic
result's rectangle cut through the fifth element.

Spend $0.0052: $0.0012 for the task, $0.0040 for the screenshot.

Two boxes above are left unticked on purpose. yellowslate.com was not on page one for
this keyword, so the topmost organic result stood in — that answers the pixel question
but does not exercise the yellowslate-specific path. And a human has not looked at the
crop yet.

### Left for a human

- Look at `rectangle-check/proof-at-claimed-rect.png`, which is committed. It is the
  slice of the screenshot at the rectangle DataForSEO gave for the chosen result, and it
  shows two entirely different results. Confirm that reading.
- Decide the replacement crop method. Ticket 03 cannot be built until that is settled,
  and ADR 0010's fallback is itself unproven.

### Also learned

Do not poll `task_get` for a task that is still queued: DataForSEO returned HTTP 403 on
the sixth poll. Wait on the free `tasks_ready` endpoint, then fetch `task_get` once. The
experiment script does this now, and re-running it with the saved files in place redoes
the crops for free.
