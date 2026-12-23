"""The crops Claude decided, written down between the two halves of a Monthly Run.

ADR 0017 settles that Claude looks at each Ranking Screenshot and crops it, because a
crop has no single correct value and two attempts to write it as a rule failed against
a delivered report. Claude Code is what starts a run, so it does the looking itself:
it opens each saved screenshot, decides the crop, the label and the two arrow heights,
and writes them into one file. Nothing in this module calls a model. This is the
paperwork either side of that look, and it is ordinary deterministic script code.

Everything is a **fraction** of the picture, never a pixel. A Ranking Screenshot is
four thousand pixels tall and is scaled down before anyone looks at it, so a pixel
named by whoever looked is a pixel of an image this code never holds. Fractions
survive that; pixels do not.
"""

import copy
import io
import json
import re
from dataclasses import dataclass
from pathlib import Path

from PIL import Image

FRAME = 0.02
# How far in from the left a crop may start: past the grey strip Decodo's pages now
# carry down Google's left side (about 0.05 of the width), never into the search box.
SIDE = 0.08
# In order, best first: `verify._slipped` compares by position in this tuple.
LABELS = ("AI Overview", "Top", "After School's Website")


def canonical(label):
    """Which of `LABELS` this label means, or None if it means none of them.

    A label on a delivered slide was typed by a person, so the same place is written
    many ways: Word turns ' into the curly U+2019, "AI Overview" picks up a lowercase
    o, and the possessive in "After School's Website" goes missing. 37 of the 310
    Blog Ranking labels in the real decks differ from an allowed one only like that.

    None of it changes where the blog was, and two things went wrong because the
    comparison was exact (ADR 0022). A Monthly Report flagged every month over
    punctuation is one whose flags get skipped, and the flag beside them is the one
    saying nobody has reviewed that Client's field map (ADR 0011). Worse, `_slipped`
    compares nothing when either month's label is unrecognised, so those slides
    quietly had no month-on-month check at all.

    A difference that changes the meaning is still a difference: 'AI' alone does not
    say where the blog was, 'AI Overview & Top' names two places where the brief says
    to write the better one, and a position never becomes a place.
    """
    if not isinstance(label, str):
        return None
    wanted = _flattened(label)
    for official in LABELS:
        if _flattened(official) == wanted:
            return official
    return None


def _flattened(label):
    """One label with the differences that are only typing taken out."""
    plain = label.lower().replace("’", "'").replace("'s ", " ")
    return re.sub(r"\s+", " ", plain).strip()
BLANK = {
    "found": None,
    "label": None,
    "crop": {
        "left": None,
        "right": None,
        "head": {"top": None, "bottom": None},
        "body": {"top": None, "bottom": None},
    },
    "arrows": {"search_box": None, "mention": None},
}
# What a crop should be is the crop-ranking-screenshots agent's brief, in one place.
# This says only what this file's own shape is, for whoever opens it without that brief.
HOW_TO_FILL_IT_IN = (
    "The crop-ranking-screenshots agent fills this in; its brief says how to decide. "
    "Every number here is a fraction of that entry's image, 0.0 to 1.0, never a pixel. "
    "A crop is two bands of the page joined one above the other, both cut at the same "
    "left and right: 'head' is the strip at the very top holding Google's logo and the "
    "search box, and 'body' is the band around the Yellow Slate mention. The two arrow "
    "heights are fractions of the JOINED picture. Set found to false and leave the rest "
    "alone when Yellow Slate is not in the picture: that keyword is flagged for a "
    "person instead of cropped. The label is "
    f"{' or '.join(repr(label) for label in LABELS)} and nothing else."
)


class CropsProblem(Exception):
    """The crops file does not say something this run can use."""


@dataclass(frozen=True)
class Crop:
    """One decided crop. Fractions of the screenshot, 0.0 to 1.0.

    Two bands of the page, joined one above the other at the same left and right: the
    `head` strip that holds Google's logo and the search box, and the `body` band
    around the Yellow Slate mention. A single rectangle from the top of the page down
    to the mention is what this used to be, and on a page whose AI Overview runs for
    three thousand pixels it produced a picture eleven times taller than the slide's
    box, squeezed flat and unreadable (ADR 0024).
    """

    image: Path
    keyword: str
    label: str
    left: float
    right: float
    head_top: float
    head_bottom: float
    body_top: float
    body_bottom: float
    search_box_arrow: float
    mention_arrow: float

    @property
    def arrows(self):
        return (self.search_box_arrow, self.mention_arrow)

    @property
    def bands(self):
        return ((self.head_top, self.head_bottom), (self.body_top, self.body_bottom))


def write_blanks(path, month, waiting):
    """Write the file Claude fills in: one blank entry per Ranking Screenshot.

    `waiting` is a sequence of (client slug, ranking name, keyword, image path).
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            {
                "month": month,
                "how_to_fill_it_in": HOW_TO_FILL_IT_IN,
                "screenshots": [
                    {
                        "client": client,
                        "ranking": ranking,
                        "keyword": keyword,
                        "image": str(image),
                        **copy.deepcopy(BLANK),
                    }
                    for client, ranking, keyword, image in waiting
                ],
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    return path


def read(path):
    """Every decided crop, keyed by (client slug, ranking name).

    A keyword nobody has filled in is absent from the result; one whose entry says
    `found: false` is in it with no crop. Both get flagged rather than cropped, but
    they are different news. The first means the look has not happened yet. The second
    means whoever looked saw that Yellow Slate is not in this month's results at all,
    which is a person's cue to think about swapping that keyword. A half-finished
    crops file still produces fifty-nine good decks either way.
    """
    try:
        body = json.loads(path.read_text(encoding="utf-8-sig"))
        entries = body["screenshots"]
    except (OSError, ValueError, KeyError, TypeError) as problem:
        raise CropsProblem(f"{path} is not a crops file ({problem})") from problem

    decided = {}
    for entry in entries:
        try:
            where = (entry["client"], entry["ranking"])
            if entry.get("found") is False:
                decided[where] = None
                continue
            if _unfilled(entry):
                continue
            decided[where] = _one(entry)
        except (KeyError, TypeError, ValueError) as problem:
            raise CropsProblem(
                f"{path} has an entry this run cannot read ({problem}): {entry}"
            ) from problem
    return decided


def _unfilled(entry):
    """Whether nobody has decided this one yet."""
    box = entry.get("crop") or BLANK["crop"]
    return any(
        value is None
        for value in (
            entry.get("label"),
            box.get("left"),
            box.get("right"),
            *(box.get("head") or BLANK["crop"]["head"]).values(),
            *(box.get("body") or BLANK["crop"]["body"]).values(),
            *(entry.get("arrows") or BLANK["arrows"]).values(),
        )
    )


def _one(entry):
    box, arrows = entry["crop"], entry["arrows"]
    head, body = box["head"], box["body"]
    return Crop(
        image=Path(entry["image"]),
        keyword=entry["keyword"],
        label=entry["label"],
        left=float(box["left"]),
        right=float(box["right"]),
        head_top=float(head["top"]),
        head_bottom=float(head["bottom"]),
        body_top=float(body["top"]),
        body_bottom=float(body["bottom"]),
        search_box_arrow=float(arrows["search_box"]),
        mention_arrow=float(arrows["mention"]),
    )


def check(crop):
    """Complain unless this crop describes a usable box inside the picture.

    Checked where the crop is used rather than where it was decided, so a bad box is
    caught whoever wrote it down and costs one keyword a flag, not the whole run.
    """
    if crop.label not in LABELS:
        raise CropsProblem(
            f"the Blog Ranking label {crop.label!r} is not "
            f"{' or '.join(repr(label) for label in LABELS)}"
        )
    edges = {
        "left": crop.left,
        "right": crop.right,
        "the head's top": crop.head_top,
        "the head's bottom": crop.head_bottom,
        "the body's top": crop.body_top,
        "the body's bottom": crop.body_bottom,
        "the search box arrow": crop.search_box_arrow,
        "the Yellow Slate arrow": crop.mention_arrow,
    }
    outside = [name for name, value in edges.items() if not 0.0 <= value <= 1.0]
    if outside:
        raise CropsProblem(
            f"the crop puts {', '.join(outside)} outside the picture: {edges}"
        )
    if crop.left >= crop.right:
        raise CropsProblem(f"the crop is empty or inside out across: {edges}")
    for band, (top, bottom) in zip(("head", "body"), crop.bands):
        if top >= bottom:
            raise CropsProblem(f"the {band} band is empty or inside out: {edges}")
    # Every hand-made crop in a delivered report starts at the page's top-left corner,
    # with the Google logo and the search box in frame. A crop that starts inside the
    # page loses them, which looks wrong on the slide but breaks nothing, so it would
    # otherwise ship unnoticed.
    if crop.left > SIDE or crop.head_top > FRAME:
        raise CropsProblem(
            f"the head starts at {crop.left}, {crop.head_top} rather than the page's "
            "top-left corner, so it cuts off the Google logo or the search box"
        )
    if crop.body_top < crop.head_bottom:
        raise CropsProblem(
            f"the body band starts at {crop.body_top}, above the head band's bottom "
            f"at {crop.head_bottom}, so the two would show the same strip twice"
        )


def cut(image, crop):
    """A screenshot cut to its two decided bands, joined, as PNG bytes.

    The head sits straight on top of the body, with nothing between them: that is what
    the delivered Monthly Reports show, a strip of the search box above the results the
    mention is in, and the page between the two left out.
    """
    check(crop)
    picture = Image.open(io.BytesIO(image))
    width, height = picture.size
    left = int(crop.left * width)
    right = max(int(crop.right * width), left + 1)
    bands = []
    for band_top, band_bottom in crop.bands:
        top = int(band_top * height)
        bottom = max(int(band_bottom * height), top + 1)
        bands.append(picture.crop((left, top, right, bottom)))

    joined = Image.new("RGB", (right - left, sum(band.height for band in bands)), "white")
    at = 0
    for band in bands:
        joined.paste(band, (0, at))
        at += band.height

    cut_to = io.BytesIO()
    joined.save(cut_to, format="PNG")
    return cut_to.getvalue()
