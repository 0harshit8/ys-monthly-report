"""The pictures the crop agent reads its fractions off and checks its crop on."""

import io
import json

from PIL import Image

from tools import crop_look


def a_page(path, width=400, height=1200):
    Image.new("RGB", (width, height), "white").save(path)
    return path


def test_the_page_is_cut_into_ruled_strips_that_cover_all_of_it(tmp_path):
    made = crop_look.strips(a_page(tmp_path / "page.png"), tmp_path / "look")

    assert made[0][1] == 0.0 and made[-1][2] == 1.0
    assert all(a[2] == b[1] for a, b in zip(made, made[1:])), "no gap, no overlap"
    first = Image.open(made[0][0])
    assert first.width == 400 + crop_look.MARGIN
    assert first.getpixel((5, 24)) == crop_look.RED, "the 0.00 line is ruled"


def test_a_preview_is_the_cut_crop_with_its_two_arrows(tmp_path):
    image = a_page(tmp_path / "page.png")
    entry = {
        "client": "c", "ranking": "r", "keyword": "k", "image": str(image),
        "found": True, "label": "Top",
        "crop": {"left": 0.0, "right": 1.0, "head": {"top": 0.0, "bottom": 0.1},
                 "body": {"top": 0.5, "bottom": 0.7}},
        "arrows": {"search_box": 0.2, "mention": 0.8},
    }
    crops_file = tmp_path / "crops.json"
    crops_file.write_text(json.dumps({"screenshots": [entry]}))

    assert crop_look.main(["preview", str(crops_file)]) == 0

    shown = Image.open(next((tmp_path / "look").glob("*-crop.png")))
    assert shown.size == (400 + 60, 120 + 240)
    assert shown.getpixel((400 + 20, int(0.8 * 360))) == crop_look.RED
