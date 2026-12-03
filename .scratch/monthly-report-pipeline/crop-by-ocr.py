"""Crop a Google results screenshot at the Yellow Slate result, using only the picture.

    python crop-by-ocr.py <screenshot.png> [target-domain] [out.png]

No provider coordinates are involved (ADR 0015). Every organic result carries a URL line
under its site name; the crop ends just above the next one of those below the target.
Run with no arguments to re-check the saved pages in rectangle-check/.
"""
import json, re, statistics, subprocess, sys
from pathlib import Path

HERE = Path(__file__).parent
URLISH = re.compile(r"http|www|\b[a-z0-9-]+\s?\.\s?(com|in|org|net|co)\b", re.I)
OVERSHOOT = 1.6   # a gap this much larger than the page's usual one means a missed line


def flatten(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def ocr_lines(image, cache):
    """Every line of text in the image, via the OCR engine built into Windows."""
    if not Path(cache).exists():
        r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
                            "-File", str(HERE / "ocr-lines.ps1"),
                            str(Path(image).resolve()), str(Path(cache).resolve())],
                           capture_output=True, timeout=300)
        if r.returncode != 0:
            sys.exit("OCR failed: " + r.stderr.decode("utf-8", "replace")[:400])
    return sorted(json.loads(Path(cache).read_text(encoding="utf-8-sig")), key=lambda l: l["y"])


def url_lines(lines):
    """One line per result: the address under its site name.

    Snippet text, email addresses and 'More results from ...' footers also look like
    addresses. Real URL lines share one left edge, because they sit in the same column;
    the impostors do not. A site whose name is its domain ("topschools.in") puts two
    lines in that column, so lines closer together than a result is tall are one result.
    """
    urlish = [l for l in lines if URLISH.search(l["text"])]
    if not urlish:
        return []
    column = statistics.mode([l["x"] for l in urlish])
    out = []
    for l in urlish:
        if abs(l["x"] - column) <= 3 and (not out or l["y"] - out[-1]["y"] > 40):
            out.append(l)
    return out


def find_cut(lines, domain):
    """Where to end the crop, and a warning if a result's URL line went unread."""
    urls = url_lines(lines)
    key = flatten(domain)
    mine = [l for l in urls if key in flatten(l["text"])]
    if len(mine) != 1:
        return None, f"{domain}: found {len(mine)} URL lines, need exactly one"
    below = [l for l in urls if l["y"] > mine[0]["y"]]
    if not below:
        return None, f"{domain} is the last result read; nothing marks where it ends"

    # Cut above the next result's site name, the short line just over its URL line.
    over = [l for l in lines if l["y"] < below[0]["y"]][-1]
    start = over["y"] if below[0]["y"] - over["y"] <= 40 else below[0]["y"]
    warn = None
    gaps = [b["y"] - a["y"] for a, b in zip(urls, urls[1:])]
    if len(gaps) >= 3 and (below[0]["y"] - mine[0]["y"]) > OVERSHOOT * statistics.median(gaps):
        warn = "the gap to the next result is unusually large; a URL line was probably missed"
    return start - 8, warn


def main(image, domain="yellowslate.com", out="crop-by-ocr.png"):
    from PIL import Image
    lines = ocr_lines(image, Path(image).with_suffix(".ocr.json"))
    cut, warn = find_cut(lines, domain)
    if cut is None:
        sys.exit(warn)
    if warn:
        print("!! " + warn)
    im = Image.open(image)
    im.crop((0, 0, im.width, min(cut, im.height))).save(out)
    print(f"{Path(image).name}: {len(lines)} lines, cut at {cut} of {im.height} -> {out}")


# What ADR 0015 measured, page by page: results the provider listed, and results whose
# address line is in the picture. The rest fall below the screenshot's bottom edge.
MEASURED = {"admission-run": (8, 8), "hyderabad-run-1": (8, 6), "hyderabad-run-2": (8, 6),
            "india-run": (8, 7), "reviews-ai-run": (9, 7)}


def check():
    """Self-check: the column filter must still find exactly what ADR 0015 recorded."""
    for name, (results, expected) in sorted(MEASURED.items()):
        img = HERE / "rectangle-check" / name / "serp-full.png"
        if not img.exists():
            print(f"{name:18} skipped, no saved page")
            continue
        lines = ocr_lines(img, img.with_suffix(".ocr.json"))
        urlish = [l for l in lines if URLISH.search(l["text"])]
        urls = url_lines(lines)
        assert len(urls) == expected, f"{name}: {len(urls)} address lines, ADR 0015 says {expected}"
        print(f"{name:18} {results} results, {len(urlish):2d} address-like lines "
              f"-> {len(urls)} in the column, {results - len(urls)} below the image")


if __name__ == "__main__":
    check() if len(sys.argv) == 1 else main(*sys.argv[1:])
