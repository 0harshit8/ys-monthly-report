/* Read a Google results page the pipeline is already looking at.
 *
 * Paste into any browser automation (Playwright `page.evaluate`, Puppeteer, the
 * devtools console) once the results page has loaded. Returns everything the
 * Blog Ranking slide needs from ONE render, so the number and the screenshot can
 * never disagree - which is the whole reason to use a browser instead of
 * DataForSEO (see open-questions.md, ADR 0010 and ADR 0014).
 *
 * It does NOT solve CAPTCHAs and must not be made to. `blocked` is a tripwire:
 * when it is true, stop, keep the ranking from Decodo, and flag the slide for a
 * human. Defeating Google's bot checks is both against their terms and the thing
 * ADR 0002 refused on Yellow Slate's behalf.
 */
function probeGoogle(needles = ["yellowslate", "yellow slate"]) {
  const text = document.body.innerText;

  // Tripwire. If this is true nothing else on the page is trustworthy.
  const blocked =
    /\/sorry\/|recaptcha/i.test(location.href) ||
    /unusual traffic|not a robot|systems have detected|verify you.re human/i.test(text);
  if (blocked) return { blocked: true };

  const hit = (s) => needles.some((n) => s.toLowerCase().includes(n));

  // `cite` is the grey display URL under each result. Sitelinks carry one too,
  // so this over-counts on results that have them - see the caveat in
  // open-questions.md. Good enough to locate the result, not to print a rank.
  const cites = [...document.querySelectorAll("cite")]
    .map((c) => ({ el: c, url: (c.innerText || "").split("\n")[0].trim() }))
    .filter((c) => c.url.startsWith("http"));

  const y = (el) => Math.round(el.getBoundingClientRect().top + window.scrollY);

  // Every leaf element naming the brand, under any identity: the blog domain,
  // the Facebook page, the YouTube channel, an AI overview citation chip.
  const mentions = [...document.querySelectorAll("*")]
    .filter((e) => e.children.length === 0 && hit(e.innerText || ""))
    .map((e) => ({ text: (e.innerText || "").trim().slice(0, 80), y: y(e) }));

  const own = cites.find((c) => hit(c.url));

  return {
    blocked: false,
    aiOverview: /AI Overview/i.test(text),
    organic: cites.map((c) => c.url.replace(/^https?:\/\/(www\.)?/, "").split(" ")[0]),
    // Position among the display URLs found. Sitelinks inflate it; treat as a
    // pointer to the result, and read the printed rank off the picture.
    approxRank: own ? cites.indexOf(own) + 1 : null,
    blueLinkY: own ? y(own.el) : null,
    mentionCount: mentions.length,
    // The seed deck's crop rule: top of page down to just past the LOWEST place
    // the brand appears anywhere, panel cards and video carousels included.
    lowestMentionY: mentions.length ? Math.max(...mentions.map((m) => m.y)) : null,
    cropTo: mentions.length ? Math.max(...mentions.map((m) => m.y)) + 60 : null,
    pageHeight: document.body.scrollHeight,
  };
}

// Self-check: on a page with no brand present the crop must be null, never 60,
// or the pipeline would silently crop a sliver off the top of the page.
if (typeof module !== "undefined") {
  module.exports = { probeGoogle };
}
