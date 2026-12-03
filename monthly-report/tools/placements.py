"""Where each Campus was found on Yellow Slate, written down between the two halves.

The fetch half takes the pictures, because that is the half allowed to reach outside
the process. The build half puts them on the slides. This file is what passes between
them, and the same entries are the record of which page and which position a Campus
was on, which is what next month's run has to compare against (ADR 0006).

Unlike the crops file, nobody fills this one in: a Placement Screenshot needs no
judgement, only a browser. The browser that writes it lives in
`placements/yellowslate.py`, outside `tools/`.
"""

import json
from dataclasses import dataclass
from pathlib import Path


class PlacementsProblem(Exception):
    """The placements file does not say something this run can use."""


@dataclass(frozen=True)
class Placed:
    """One Campus, found on a Yellow Slate page, and the picture taken of it."""

    image: Path
    url: str
    page: int
    position: int


def write(path, month, taken):
    """Write what the fetch half found, one entry per Placement slide.

    `taken` is a sequence of (client slug, Campus, placement name, Campus slug, url,
    `Found` or None). A Campus found on no page is written down as not found rather
    than left out, because "we looked and it has gone" is this month's news.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            {
                "month": month,
                "placements": [
                    {
                        "client": client,
                        "campus": campus,
                        "placement": placement,
                        "slug": slug,
                        "url": url,
                        "found": found is not None,
                        "image": str(found.image) if found else None,
                        "page": found.page if found else None,
                        "position": found.position if found else None,
                    }
                    for client, campus, placement, slug, url, found in taken
                ],
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    return path


def read(path):
    """Every Placement that was found, keyed by (client slug, placement name).

    A Campus that was not found is absent from the result. That is how the build half
    learns to flag it and leave the seed's picture alone, rather than put the wrong
    school on a Client's slide.
    """
    try:
        body = json.loads(path.read_text(encoding="utf-8-sig"))
        entries = body["placements"]
    except (OSError, ValueError, KeyError, TypeError) as problem:
        raise PlacementsProblem(f"{path} is not a placements file ({problem})") from problem

    found = {}
    for entry in entries:
        try:
            if not entry.get("found"):
                continue
            found[(entry["client"], entry["placement"])] = Placed(
                image=Path(entry["image"]),
                url=entry["url"],
                page=int(entry["page"]),
                position=int(entry["position"]),
            )
        except (KeyError, TypeError, ValueError) as problem:
            raise PlacementsProblem(
                f"{path} has an entry this run cannot read ({problem}): {entry}"
            ) from problem
    return found
