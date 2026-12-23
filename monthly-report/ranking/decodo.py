"""One Google results screenshot per Reported Keyword, bought from Decodo (ADR 0016).

The run never queries Google itself. It shells out to Decodo's own CLI, which reads
`DECODO_AUTH_TOKEN` from the environment, so no credential passes through this file.

The Blog Ranking slide needs only the picture: no position is printed on any delivered
slide and the label is read out of the picture (ADR 0017). Settled with the user on
2026-12-02, and still true for the deck.

The Keyword Check is the one reason a keyword is also bought as a parsed search
(`parsed`, ADR 0027): it needs a yes or no per keyword, on any day, and the
picture-reading agent cannot give that cheaply or outside a full run. So a Monthly Run
now makes two requests per keyword, one for each reader.
"""

import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
LOCALE = "en-IN"
TIMEOUT_SECONDS = 180
# $1.50 per 1,000 requests: Decodo's published rate for a premium request with
# JavaScript, which is what rendering a results page to PNG is (ADR 0016). It is the
# dearest of the three rates this call could be billed at, so a run never counts its
# own spend lower than the bill.
PRICE_PER_REQUEST = 0.0015


class DecodoProblem(Exception):
    """Decodo did not return a screenshot for this keyword."""


class DecodoMissing(DecodoProblem):
    """There is no Decodo CLI on this machine to ask.

    Its own kind because it is the one failure here that trying again cannot mend: a
    run that retried it would pause once per keyword for a machine that was never set
    up.
    """


def screenshot(keyword, geo, folder):
    """The Google results page for one keyword, saved under `folder`. Returns its path.

    `geo` is the Campus's search location, e.g. "Hyderabad,Telangana,India". The image
    is written to disk during the run and the deck is later given those bytes, never a
    URL.
    """
    decodo = shutil.which("decodo")
    if decodo is None:
        raise DecodoMissing(
            "the decodo CLI is not on PATH, so no Ranking Screenshot can be fetched"
        )

    folder.mkdir(parents=True, exist_ok=True)
    out_path = folder / f"{_slug(keyword)}.png"
    finished = subprocess.run(
        [
            decodo, "google-search", keyword,
            "--headless", "png",
            # Left to choose, Decodo sometimes renders a 767-pixel-wide page, which
            # Google lays out cut off at the side (seen 2026-12-23).
            "--device-type", "desktop",
            "--locale", LOCALE,
            "--geo", geo,
            "-o", str(out_path),
        ],
        capture_output=True,
        text=True,
        timeout=TIMEOUT_SECONDS,
    )
    if finished.returncode != 0:
        raise DecodoProblem(
            f"Decodo refused the search for {keyword!r} from {geo}: "
            f"{_first_line(finished.stderr) or finished.returncode}"
        )
    if not out_path.exists():
        raise DecodoProblem(f"Decodo wrote no file for {keyword!r}")

    # Checked rather than trusted: a JSON error page saved as a .png would otherwise
    # be placed on a slide and look like a screenshot that failed to load.
    if not out_path.read_bytes().startswith(PNG_MAGIC):
        raise DecodoProblem(
            f"what Decodo wrote for {keyword!r} is not a PNG, so there is nothing "
            "to crop"
        )
    return out_path


def parsed(keyword, geo):
    """Google's results for one keyword as data: the `results.results` part of
    Decodo's parsed response (organic results, AI Overviews and the rest).

    Same CLI, same errors and the same search location as `screenshot`, with `--parse`
    and no picture. Rendered as HTML because Google draws its AI Overview with
    JavaScript: unrendered, the response never has one, and every keyword read as
    "None shown" (measured 2026-12-23 on "Acumen international school fee").
    """
    decodo = shutil.which("decodo")
    if decodo is None:
        raise DecodoMissing("the decodo CLI is not on PATH, so no search can be bought")

    with tempfile.TemporaryDirectory() as folder:
        out_path = Path(folder) / "parsed.json"
        finished = subprocess.run(
            [
                decodo, "google-search", keyword,
                "--parse",
                "--headless", "html",
                "--locale", LOCALE,
                "--geo", geo,
                "-o", str(out_path),
            ],
            capture_output=True,
            text=True,
            timeout=TIMEOUT_SECONDS,
        )
        if finished.returncode != 0:
            raise DecodoProblem(
                f"Decodo refused the search for {keyword!r} from {geo}: "
                f"{_first_line(finished.stderr) or finished.returncode}"
            )
        try:
            results = json.loads(out_path.read_text(encoding="utf-8"))["results"][
                "results"
            ]
        except (OSError, ValueError, KeyError, TypeError) as problem:
            raise DecodoProblem(
                f"Decodo gave no parsed results for {keyword!r}"
            ) from problem
    if not isinstance(results, dict):
        raise DecodoProblem(f"Decodo gave no parsed results for {keyword!r}")
    return results


def _slug(keyword):
    return re.sub(r"[^a-z0-9]+", "-", keyword.lower()).strip("-")[:60] or "keyword"


def _first_line(text):
    return (text or "").strip().splitlines()[0] if (text or "").strip() else ""
