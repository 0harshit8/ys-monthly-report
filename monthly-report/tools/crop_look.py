"""Pictures for the crop agent to look at, so it can read its fractions and check them.

A Ranking Screenshot is about four thousand pixels tall. Shown whole, it is shrunk so
far that a fraction read off it is a guess, and the crops it gave were (ADR 0017). So
the agent looks at the page in strips at full size, each with a ruler of page
fractions drawn on it, and then at its own crop cut the way the slide will show it.
Nothing here decides a crop; it only draws what is already decided or on the page.

    python -m tools.crop_look strips <crops file> <entry number>
    python -m tools.crop_look preview <crops file> [<entry number>]
"""

import io
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

from tools import crops

MARGIN = 64  # white space on the left that holds the ruler's numbers
STRIP = 0.75  # a strip's height, as a share of the page's width: about a slide's shape
RED = (220, 30, 30)


def strips(image_path, folder):
    """The page cut into strips, each ruled every 0.01 of the page's height and every
    0.05 of its width. Returns [(path, top, bottom)] with top and bottom as fractions."""
    page = Image.open(image_path).convert("RGB")
    width, height = page.size
    step = max(int(width * STRIP), 1)
    folder.mkdir(parents=True, exist_ok=True)
    made = []
    for number, top in enumerate(range(0, height, step), 1):
        bottom = min(top + step, height)
        strip = Image.new("RGB", (width + MARGIN, bottom - top + 24), "white")
        strip.paste(page.crop((0, top, width, bottom)), (MARGIN, 24))
        draw = ImageDraw.Draw(strip)
        for tenth in range(21):
            x = MARGIN + int(width * tenth / 20)
            draw.line((x, 0, x, 10), fill=RED)
            draw.text((x + 2, 10), f"{tenth / 20:.2f}", fill=RED)
        first = -(-top * 100 // height)  # the first whole hundredth at or below `top`
        for hundredth in range(first, 101):
            y = int(hundredth * height / 100)
            if y >= bottom:
                break
            y = y - top + 24
            draw.line((0, y, MARGIN + width, y), fill=RED if hundredth % 5 == 0 else (255, 160, 160))
            draw.text((2, y - 11), f"{hundredth / 100:.2f}", fill=RED)
        path = folder / f"strip-{number:02}.png"
        strip.save(path)
        made.append((path, top / height, bottom / height))
    return made


def preview(crop):
    """The crop cut and joined as the slide will hold it, with the two arrows drawn
    at the right edge pointing left, as PNG bytes."""
    joined = Image.open(io.BytesIO(crops.cut(crop.image.read_bytes(), crop)))
    canvas = Image.new("RGB", (joined.width + 60, joined.height), "white")
    canvas.paste(joined, (0, 0))
    draw = ImageDraw.Draw(canvas)
    for height in crop.arrows:
        y = int(height * joined.height)
        tip = joined.width + 4
        draw.polygon([(tip, y), (tip + 24, y - 14), (tip + 24, y + 14)], fill=RED)
        draw.rectangle((tip + 24, y - 5, tip + 56, y + 5), fill=RED)
    out = io.BytesIO()
    canvas.save(out, format="PNG")
    return out.getvalue()


def _entries(crops_path):
    return json.loads(crops_path.read_text(encoding="utf-8-sig"))["screenshots"]


def _look_folder(crops_path):
    return crops_path.parent / "look"


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) < 2 or args[0] not in ("strips", "preview"):
        print(__doc__)
        return 2
    command, crops_path = args[0], Path(args[1])
    entries = _entries(crops_path)
    chosen = [int(args[2])] if len(args) > 2 else range(1, len(entries) + 1)
    for number in chosen:
        entry = entries[number - 1]
        name = f"{number:02}-{Path(entry['image']).stem}"
        if command == "strips":
            print(f"{number}: {entry['keyword']}")
            for path, top, bottom in strips(Path(entry["image"]), _look_folder(crops_path) / name):
                print(f"  {path}  (page {top:.2f} to {bottom:.2f})")
            continue
        if entry.get("found") is False:
            print(f"{number}: {entry['keyword']}: found is false, nothing to cut")
            continue
        try:
            crop = crops._one(entry)
            picture = preview(crop)
        except (KeyError, TypeError, ValueError, crops.CropsProblem) as problem:
            print(f"{number}: {entry['keyword']}: cannot cut it: {problem}")
            continue
        path = _look_folder(crops_path) / f"{name}-crop.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(picture)
        shown = Image.open(io.BytesIO(picture))
        shape = (shown.width - 60) / shown.height
        hint = "" if 1.2 <= shape <= 2.0 else "  <- the slide wants about 1.5 wide to 1 tall"
        print(f"{number}: {entry['keyword']}: {path}  ({shape:.2f} wide to 1 tall){hint}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
