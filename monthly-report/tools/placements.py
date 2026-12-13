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
from collections import namedtuple
from dataclasses import dataclass
from pathlib import Path


class PlacementsProblem(Exception):
    """The placements file does not say something this run can use."""


# What the fetch half hands over about one Placement slide, before it is written down.
Taken = namedtuple("Taken", "client campus placement slug url found")


@dataclass(frozen=True)
class Placed:
    """What one Placement slide's entry says, read back by the build half."""

    url: str
    image: Path | None
    page: int | None
    position: int | None
    # The slug the page used, so the build half can see it differ from the field map's.
    slug: str | None = None

    @property
    def found(self):
        """Whether the Campus was on any page of that Yellow Slate page at all."""
        return self.image is not None


def write(path, month, taken):
    """Write what the fetch half found, one entry per Placement slide.

    `taken` is a sequence of `Taken`, each carrying the `Found` the browser came back
    with or None. A Campus found on no page is written down as not found rather than
    left out, because "we looked and it has gone" is this month's news, and it is also
    what tells the build half apart from a Placement the fetch half never reached.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            {
                "month": month,
                "placements": [
                    {
                        "client": one.client,
                        "campus": one.campus,
                        "placement": one.placement,
                        "slug": one.slug,
                        "url": one.url,
                        "found": one.found is not None,
                        "image": str(one.found.image) if one.found else None,
                        "page": one.found.page if one.found else None,
                        "position": one.found.position if one.found else None,
                    }
                    for one in taken
                ],
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    return path


def read(path):
    """Every Placement the fetch half looked at, keyed by (client slug, placement name).

    A Campus that was not found is in here too, with no picture. The build half needs
    the three cases apart: a picture to place, a Campus that has gone from that page,
    and a Placement nobody looked at — which is what an entry that is missing
    altogether means. Telling a Client's reviewer "not found on any page" when the
    browser merely broke would send them looking for the wrong thing.
    """
    try:
        body = json.loads(path.read_text(encoding="utf-8-sig"))
        entries = body["placements"]
    except (OSError, ValueError, KeyError, TypeError) as problem:
        raise PlacementsProblem(f"{path} is not a placements file ({problem})") from problem

    found = {}
    for entry in entries:
        try:
            was_found = bool(entry.get("found"))
            found[(entry["client"], entry["placement"])] = Placed(
                url=entry["url"],
                image=Path(entry["image"]) if was_found else None,
                page=int(entry["page"]) if was_found else None,
                position=int(entry["position"]) if was_found else None,
                slug=entry.get("slug"),
            )
        except (KeyError, TypeError, ValueError) as problem:
            raise PlacementsProblem(
                f"{path} has an entry this run cannot read ({problem}): {entry}"
            ) from problem
    return found
