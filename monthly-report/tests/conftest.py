"""Helpers shared by the tests: building a folder of inputs, and reading a produced deck."""

import copy
import csv
import re
import shutil
import zipfile

import pytest
from dataclasses import dataclass
from pathlib import Path

from pptx import Presentation

TESTS = Path(__file__).resolve().parent
REPO = TESTS.parent
SEED_DECK = TESTS / "fixtures" / "seeds" / "kairos-international-school.pptx"
# A genuine Decodo screenshot of a Google results page, saved during the ADR 0015
# measurements. Nothing in the suite contacts Decodo; this stands in for it.
RECORDED_SCREENSHOT = TESTS / "fixtures" / "screenshots" / "decodo-google-results.png"
# Two saved copies of the real Hyderabad listing, page one and page two, taken on
# 2026-12-03. Nothing in the suite opens yellowslate.com; these stand in for it.
SAVED_PAGES = TESTS / "fixtures" / "pages"
# A real crop of the Kairos card, taken off the live Hyderabad listing on 2026-12-03
# by the capturer itself. Stands in for the browser everywhere but test_yellowslate.py.
RECORDED_PLACEMENT = TESTS / "fixtures" / "screenshots" / "yellowslate-placement.png"
REAL_EXPORT = TESTS / "fixtures" / "master-reports" / "kairos-international-school.csv"
FIELD_MAP = REPO / "context" / "field-maps" / "kairos-international-school.json"

CLIENT = "Kairos International School"
KAIROS_SLUG = "kairos-international-school-financial-district"
CAMPUS = "Financial District"
SLUG = "kairos-international-school"
MONTH = "2026-11"

# The second Campus of the two-Campus deck below. Global Edge School is the real
# worked example, 47 slides across several Campuses, and its October report is not in
# this repo: `two_campus_seed` builds a stand-in out of the Kairos one instead.
SECOND_CAMPUS = "Gachibowli"
SECOND_SLUG = "kairos-international-school-gachibowli"
SEED_SLIDES = 21

# Named here as well as in tools/master_report.py, on purpose: the tests say which
# columns the real CRM export carries, so a change to the reader cannot quietly agree
# with itself.
CLIENT_COLUMN = "School Name"
CAMPUS_COLUMN = "Area"
LEAD_COLUMNS = {
    "total_leads": "Total Leads",
    "qualified_leads": "Qualified Leads",
    "new_leads": "Total New Leads",
}


@pytest.fixture(autouse=True)
def never_open_yellowslate(monkeypatch):
    """Refuse to start a real browser anywhere in the suite.

    The fetch half reaches for the real one whenever nothing is passed in its place,
    so one test built with Placement slides and no stub would open yellowslate.com.
    `test_yellowslate.py` starts its own browser straight from Playwright, which this
    leaves alone, and points it at saved pages.
    """
    from placements import yellowslate

    def refuse():
        raise AssertionError(
            "a test tried to open yellowslate.com; stub the browser instead"
        )

    monkeypatch.setattr(yellowslate, "sync_playwright", refuse)


@dataclass
class Inputs:
    """The folders a person points the run at, plus where it should write."""

    seeds: Path
    master_reports: Path
    field_maps: Path
    output: Path
    run_log: Path

    def argv(self, month=MONTH, client=None):
        args = [
            "--month", month,
            "--seeds", str(self.seeds),
            "--master-reports", str(self.master_reports),
            "--field-maps", str(self.field_maps),
            "--output", str(self.output),
            "--run-log", str(self.run_log),
        ]
        if client:
            args += ["--client", client]
        return args

    def produced_deck(self, month=MONTH, slug=SLUG):
        return self.output / month / f"{slug}.pptx"

    def exports_for(self, month=MONTH):
        """Where that month's Master Reports live. The month is part of the path so
        that last month's export cannot be picked up by this month's run."""
        return self.master_reports / month


def make_inputs(
    tmp_path,
    total_leads=72,
    qualified_leads=55,
    new_leads=17,
    month=MONTH,
    seed=True,
    field_map=True,
    master_report=True,
    field_map_json=None,
    master_report_text=None,
    master_report_rows=None,
    seed_deck=SEED_DECK,
    blog_rankings=False,
    placements=False,
):
    """Build a folder of inputs for one Client, the way a person would lay them out.

    `blog_rankings` keeps the field map's seven Blog Ranking slides and `placements`
    its three Placement slides. Both are off by default so that a test about Lead
    numbers stays a test about Lead numbers.
    """
    folders = Inputs(
        seeds=tmp_path / "seeds",
        master_reports=tmp_path / "master-reports",
        field_maps=tmp_path / "field-maps",
        output=tmp_path / "output",
        run_log=tmp_path / "run-log.md",
    )
    for folder in (folders.seeds, folders.master_reports, folders.field_maps):
        folder.mkdir(parents=True, exist_ok=True)

    if seed:
        shutil.copy(seed_deck, folders.seeds / f"{SLUG}.pptx")
    if field_map_json is not None:
        import json

        (folders.field_maps / f"{SLUG}.json").write_text(
            json.dumps(field_map_json), encoding="utf-8"
        )
    elif field_map:
        import json

        written = read_field_map()
        for campus in written["campuses"]:
            if not blog_rankings:
                campus.pop("blog_rankings", None)
            if not placements:
                campus.pop("placements", None)
        (folders.field_maps / f"{SLUG}.json").write_text(
            json.dumps(written), encoding="utf-8"
        )
    exports = folders.exports_for(month)
    exports.mkdir(parents=True, exist_ok=True)
    if master_report_text is not None:
        (exports / f"{SLUG}.csv").write_text(master_report_text, encoding="utf-8")
    elif master_report_rows is not None:
        write_master_report_rows(exports / f"{SLUG}.csv", master_report_rows)
    elif master_report:
        write_master_report(
            exports / f"{SLUG}.csv",
            total_leads=total_leads,
            qualified_leads=qualified_leads,
            new_leads=new_leads,
        )
    folders.run_log.write_text(
        "| date | clients in | done | flagged | failed | note |\n|---|---|---|---|---|---|\n",
        encoding="utf-8",
    )
    return folders


def write_master_report(path, client=CLIENT, campus=CAMPUS, **numbers):
    """Write an export shaped like the real CRM one, with chosen Lead figures."""
    write_master_report_rows(path, [dict(campus=campus, **numbers)], client=client)


def write_master_report_rows(path, rows, client=CLIENT):
    """Write an export with one row per Campus, the way the real CRM exports one.

    All 33 columns of the real export, so a synthetic case is the same shape as the
    genuine one; only the five the run reads are changed. Each row is a dict of a
    `campus` and whichever Lead figures that Campus should carry.
    """
    with open(REAL_EXPORT, newline="", encoding="utf-8-sig") as handle:
        template = next(csv.DictReader(handle))
    written = []
    for numbers in rows:
        row = dict(template)
        row[CLIENT_COLUMN] = client
        row[CAMPUS_COLUMN] = numbers["campus"]
        for name, value in numbers.items():
            if name != "campus":
                row[LEAD_COLUMNS[name]] = value
        written.append(row)
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(template))
        writer.writeheader()
        writer.writerows(written)


def total_leads_in(deck_path, slide_number=3):
    """The Total Leads figure as it appears in the deck's table on slide 3."""
    deck = Presentation(deck_path)
    for shape in deck.slides[slide_number - 1].shapes:
        if shape.shape_id == 67:
            return shape.table.cell(1, 2).text.strip()
    raise AssertionError(f"the Total Leads table is not on slide {slide_number}")


def lead_sentence_in(deck_path, slide_number=3):
    """The 'We have N Qualified Lead and N New Leads' line as it appears in the deck."""
    deck = Presentation(deck_path)
    for shape in deck.slides[slide_number - 1].shapes:
        if shape.shape_id == 69:
            return shape.text_frame.paragraphs[2].text.strip()
    raise AssertionError(f"the lead sentence is not on slide {slide_number}")


def saved_page(number):
    """One saved page of the real Hyderabad listing."""
    return SAVED_PAGES / f"schools-hyderabad-page-{number}.html"


def read_field_map():
    import json

    return json.loads(FIELD_MAP.read_text(encoding="utf-8"))


def lead_field_map():
    """The field map with its Blog Ranking slides left out.

    A test about Lead numbers should stay a test about Lead numbers: without this it
    would also carry every complaint about seven uncropped Ranking Screenshots.
    """
    field_map = read_field_map()
    for campus in field_map["campuses"]:
        campus.pop("blog_rankings", None)
        campus.pop("placements", None)
    return field_map


def craft_deck(tmp_path, values, skip=(), name="crafted.pptx"):
    """Copy the seed and write only the fields not named in `skip`.

    A field in `skip` is left holding the seed's value, which is what a run that
    failed to replace a field leaves behind.
    """
    from tools import deck as deck_tools

    field_map = read_field_map()
    out = deck_tools.copy_seed(SEED_DECK, tmp_path / name)
    deck_tools.write_fields(
        out,
        [
            (field, values)
            for campus in field_map["campuses"]
            for field in campus["fields"]
            if field["name"] not in skip
        ],
    )
    return out


def write_label(deck_path, text):
    """Reword the label beside Total Leads, as someone editing the deck by hand would."""
    from pptx import Presentation

    presentation = Presentation(deck_path)
    for shape in presentation.slides[2].shapes:
        if shape.shape_id == 67:
            shape.table.cell(0, 2).text_frame.paragraphs[0].runs[0].text = text
    presentation.save(deck_path)


def layout_of(deck_path):
    """Everything about a deck that a reader would see as its layout."""
    from pptx import Presentation

    presentation = Presentation(deck_path)
    slides = [
        [
            (
                shape.shape_id,
                shape.name,
                str(shape.shape_type),
                shape.left,
                shape.top,
                shape.width,
                shape.height,
            )
            for shape in slide.shapes
        ]
        for slide in presentation.slides
    ]
    return (presentation.slide_width, presentation.slide_height, slides)


def slide_count(deck_path):
    """How many slides a deck has."""
    from pptx import Presentation

    return len(Presentation(deck_path).slides)


def digest(path):
    import hashlib

    return hashlib.sha256(path.read_bytes()).hexdigest()


def cell_text(deck_path, slide_number, shape_id, row, column):
    from pptx import Presentation

    presentation = Presentation(deck_path)
    for shape in presentation.slides[slide_number - 1].shapes:
        if shape.shape_id == shape_id:
            return shape.table.cell(row, column).text.strip()
    raise AssertionError(f"slide {slide_number} has no shape {shape_id}")


def recorded_buy(keyword, geo, folder):
    """Stand in for Decodo: save the recorded screenshot as if it had just been bought."""
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{keyword.lower().replace(' ', '-')[:40]}.png"
    shutil.copy(RECORDED_SCREENSHOT, path)
    return path


def rankings_in(field_map=None):
    """Every Blog Ranking entry in a field map, across all its Campuses."""
    field_map = field_map or read_field_map()
    return [
        ranking
        for campus in field_map["campuses"]
        for ranking in campus.get("blog_rankings", [])
    ]


def seed_keywords(seed_deck=SEED_DECK, field_map=None):
    """The Reported Keyword on each of the seed's Blog Ranking slides, in order."""
    from tools import deck as deck_tools

    return [
        found["values"]["keyword"]
        for found in deck_tools.read_rankings(seed_deck, rankings_in(field_map))
    ]


def write_crops(
    path,
    folder,
    slug=SLUG,
    month=MONTH,
    label="AI Overview",
    box=(0.0, 0.0, 1.0, 0.45),
    arrows=(0.08, 0.85),
    only=None,
    found=True,
    keyword=None,
    field_map=None,
    seed_deck=SEED_DECK,
):
    """A crops file filled in the way the crop agent fills one in."""
    import json

    left, top, right, bottom = box
    search_box, mention = arrows
    entries = []
    for ranking, seeded in zip(
        rankings_in(field_map), seed_keywords(seed_deck, field_map)
    ):
        if only is not None and ranking["name"] not in only:
            continue
        image = recorded_buy(ranking["name"], "Hyderabad,Telangana,India", folder)
        entries.append(
            {
                "client": slug,
                "ranking": ranking["name"],
                "keyword": keyword or seeded,
                "image": image.as_posix(),
                "found": found,
                "label": label,
                "crop": {
                    "left": left,
                    "top": top,
                    "right": right,
                    "bottom": bottom,
                },
                "arrows": {"search_box": search_box, "mention": mention},
            }
        )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps({"month": month, "screenshots": entries}, indent=2), encoding="utf-8"
    )
    return path


def pictures_in(deck_path, rankings=None):
    """The image bytes behind each Blog Ranking slide's Ranking Screenshot."""
    from pptx import Presentation

    presentation = Presentation(deck_path)
    found = {}
    for ranking in rankings or rankings_in():
        slide = presentation.slides[ranking["slide"] - 1]
        for shape in slide.shapes:
            if shape.shape_id == ranking["screenshot_shape_id"]:
                found[ranking["name"]] = shape.image.blob
    return found


def ranking_text_in(deck_path, ranking):
    """The Blog Ranking line as it reads on the slide."""
    from pptx import Presentation

    presentation = Presentation(deck_path)
    for shape in presentation.slides[ranking["slide"] - 1].shapes:
        if shape.shape_id == ranking["shape_id"]:
            return shape.text_frame.paragraphs[ranking["paragraph"]].text.strip()
    raise AssertionError(f"slide {ranking['slide']} has no shape {ranking['shape_id']}")


def arrows_in(deck_path, ranking):
    """Each arrow's centre on a Blog Ranking slide, as a fraction of the picture."""
    from pptx import Presentation

    presentation = Presentation(deck_path)
    slide = presentation.slides[ranking["slide"] - 1]
    shapes = {shape.shape_id: shape for shape in slide.shapes}
    picture = shapes[ranking["screenshot_shape_id"]]
    return sorted(
        (shapes[shape_id].top + shapes[shape_id].height / 2 - picture.top)
        / picture.height
        for shape_id in ranking["arrow_shape_ids"]
    )


def craft_ranking_deck(tmp_path, label="AI Overview", skip=(), name="rankings.pptx"):
    """Copy the seed and give its Blog Ranking slides this month's text and pictures.

    The seam-two equivalent of `craft_deck`: a ranking named in `skip` is left holding
    the seed's picture, which is what a run that failed to crop it leaves behind.
    """
    from tools import crops as crop_tools
    from tools import deck as deck_tools

    out = deck_tools.copy_seed(SEED_DECK, tmp_path / name)
    image = RECORDED_SCREENSHOT.read_bytes()
    writes, placements = [], []
    for ranking in rankings_in():
        crop = crop_tools.Crop(
            image=RECORDED_SCREENSHOT,
            keyword="a keyword",
            label=label,
            left=0.0,
            top=0.0,
            right=1.0,
            bottom=0.45,
            search_box_arrow=0.08,
            mention_arrow=0.85,
        )
        writes.append((ranking, {"keyword": "a keyword", "label": label}))
        if ranking["name"] not in skip:
            placements.append((ranking, crop_tools.cut(image, crop), crop))
    deck_tools.write_fields(out, writes)
    deck_tools.place_ranking_screenshots(out, placements)
    return out


def relabel_ranking(deck_path, ranking, label):
    """Write a different Blog Ranking label, as a wrong run or a person would."""
    from tools import deck as deck_tools

    deck_tools.write_fields(
        deck_path, [(ranking, {"keyword": "a keyword", "label": label})]
    )


def drop_arrow(deck_path, ranking):
    """Take one of a Blog Ranking slide's two arrows away."""
    from pptx import Presentation

    presentation = Presentation(deck_path)
    slide = presentation.slides[ranking["slide"] - 1]
    for shape in slide.shapes:
        if shape.shape_id == ranking["arrow_shape_ids"][0]:
            shape._element.getparent().remove(shape._element)
            break
    presentation.save(deck_path)


def add_picture(deck_path, ranking):
    """Put a second picture on a Blog Ranking slide."""
    from pptx import Presentation
    from pptx.util import Emu

    presentation = Presentation(deck_path)
    slide = presentation.slides[ranking["slide"] - 1]
    slide.shapes.add_picture(
        str(RECORDED_SCREENSHOT), Emu(0), Emu(0), Emu(914400), Emu(914400)
    )
    presentation.save(deck_path)


def placements_in(field_map=None):
    """Every Placement slide in a field map, across all its Campuses."""
    field_map = field_map or read_field_map()
    return [
        placement
        for campus in field_map["campuses"]
        for placement in campus.get("placements", [])
    ]


def seed_placement_urls():
    """The Placement URL on each of the seed's Placement slides, in order."""
    from tools import deck as deck_tools

    return [deck_tools.read_link(SEED_DECK, one) for one in placements_in()]


def recorded_take(page=1, position=4, missing=()):
    """Stand in for the headless browser: the recorded card crop, saved as if taken.

    A Placement whose name is in `missing` comes back as a Campus found on no page.
    Every call it was asked to make is kept on the returned function as `asked`.
    """
    from placements.yellowslate import Found

    asked = []

    def take(url, slug, out_path):
        asked.append((url, slug))
        if out_path.stem in missing:
            return None
        out_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(RECORDED_PLACEMENT, out_path)
        return Found(image=out_path, page=page, position=position)

    take.asked = asked
    return take


def placement_pictures_in(deck_path, field_map=None):
    """The image bytes behind each Placement slide's Placement Screenshot."""
    from pptx import Presentation

    presentation = Presentation(deck_path)
    found = {}
    for placement in placements_in(field_map):
        slide = presentation.slides[placement["slide"] - 1]
        for shape in slide.shapes:
            if shape.shape_id == placement["screenshot_shape_id"]:
                found[placement["name"]] = shape.image.blob
    return found


def craft_placement_deck(tmp_path, skip=(), name="placements.pptx"):
    """Copy the seed and give its Placement slides this month's pictures.

    A Placement named in `skip` is left holding the seed's picture, which is what a
    run that could not find that Campus leaves behind.
    """
    from tools import deck as deck_tools

    out = deck_tools.copy_seed(SEED_DECK, tmp_path / name)
    image = RECORDED_PLACEMENT.read_bytes()
    deck_tools.place_placement_screenshots(
        out,
        [(one, image) for one in placements_in() if one["name"] not in skip],
    )
    return out


def drop_picture(deck_path, placement):
    """Take a Placement slide's picture away, as a deck edited by hand would."""
    from pptx import Presentation

    presentation = Presentation(deck_path)
    slide = presentation.slides[placement["slide"] - 1]
    for shape in slide.shapes:
        if shape.shape_id == placement["screenshot_shape_id"]:
            shape._element.getparent().remove(shape._element)
            break
    presentation.save(deck_path)


# --- A Client with two Campuses ----------------------------------------------
#
# Global Edge School is the real worked example and its October report is not in this
# repo. The stand-in is the genuine Kairos October deck with every one of its 21
# slides duplicated, so the fixture is real slides, real shapes and real pictures: a
# Campus Block, the Blog Ranking slides inside it and the Placement slides after it,
# twice over. The field map for it is the real one plus a copy pointing 21 slides
# further on, which is how a second Campus Block sits in a hand-made deck.

SLIDE_TYPE = "application/vnd.openxmlformats-officedocument.presentationml.slide+xml"
SLIDE_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide"


def two_campus_seed(tmp_path):
    """The seed deck with every slide duplicated, so it holds two Campus Blocks.

    Done on the `.pptx` zip rather than through python-pptx, which cannot copy a
    slide: a copied part keeps the original's shapes, ids and pictures exactly, which
    is the whole point of using a real deck. Notes are dropped from the copies,
    because a notes slide points back at the one slide it belongs to.
    """
    out_path = tmp_path / "two-campus.pptx"
    with zipfile.ZipFile(SEED_DECK) as archive:
        parts = {entry: archive.read(entry) for entry in archive.namelist()}

    slides = sorted(
        (int(found.group(1)), name)
        for name in parts
        if (found := re.fullmatch(r"ppt/slides/slide(\d+)\.xml", name))
    )
    presentation = parts["ppt/presentation.xml"].decode("utf-8")
    rels = parts["ppt/_rels/presentation.xml.rels"].decode("utf-8")
    types = parts["[Content_Types].xml"].decode("utf-8")
    next_id = max(int(one) for one in re.findall(r'<p:sldId id="(\d+)"', presentation)) + 1

    new_rels, new_ids, new_types = [], [], []
    for number, part_name in slides:
        copied = number + len(slides)
        parts[f"ppt/slides/slide{copied}.xml"] = parts[part_name]
        rel_name = f"ppt/slides/_rels/slide{number}.xml.rels"
        if rel_name in parts:
            body = parts[rel_name].decode("utf-8")
            body = re.sub(r"<Relationship[^>]*notesSlide[^>]*/>", "", body)
            parts[f"ppt/slides/_rels/slide{copied}.xml.rels"] = body.encode("utf-8")
        rel_id = f"rIdCampus{copied}"
        new_rels.append(
            f'<Relationship Id="{rel_id}" Type="{SLIDE_REL}" '
            f'Target="slides/slide{copied}.xml"/>'
        )
        new_ids.append(f'<p:sldId id="{next_id}" r:id="{rel_id}"/>')
        new_types.append(
            f'<Override PartName="/ppt/slides/slide{copied}.xml" '
            f'ContentType="{SLIDE_TYPE}"/>'
        )
        next_id += 1

    parts["ppt/presentation.xml"] = presentation.replace(
        "</p:sldIdLst>", "".join(new_ids) + "</p:sldIdLst>"
    ).encode("utf-8")
    parts["ppt/_rels/presentation.xml.rels"] = rels.replace(
        "</Relationships>", "".join(new_rels) + "</Relationships>"
    ).encode("utf-8")
    parts["[Content_Types].xml"] = types.replace(
        "</Types>", "".join(new_types) + "</Types>"
    ).encode("utf-8")

    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as archive:
        for part_name, body in parts.items():
            archive.writestr(part_name, body)
    return out_path


def two_campus_field_map(blog_rankings=False, placements=False):
    """The Kairos field map with a second Campus Block 21 slides further on.

    The Lead fields keep their names in both Campuses, because nothing is keyed by a
    field name. The Blog Ranking and Placement names do not: a picture is saved under
    its name and looked up by it, so two Campuses sharing one would swap their
    screenshots.
    """
    field_map = read_field_map()
    first = field_map["campuses"][0]
    second = copy.deepcopy(first)
    second["campus"] = SECOND_CAMPUS
    second["yellowslate_slug"] = SECOND_SLUG
    for group in ("fields", "blog_rankings", "placements"):
        for entry in second.get(group, []):
            entry["slide"] += SEED_SLIDES
            if group != "fields":
                entry["name"] += "_gachibowli"
    field_map["campuses"] = [first, second]
    for campus in field_map["campuses"]:
        if not blog_rankings:
            campus.pop("blog_rankings", None)
        if not placements:
            campus.pop("placements", None)
    return field_map


def two_campus_inputs(
    tmp_path,
    first=None,
    second=None,
    rows=None,
    field_map=None,
    blog_rankings=False,
    placements=False,
    **kwargs,
):
    """A folder of inputs for one Client whose deck has two Campus Blocks.

    `first` and `second` are the Lead figures for each Campus, deliberately different
    so that a Campus Block filled from the wrong row shows up as the wrong number.
    """
    first = first or {"total_leads": 72, "qualified_leads": 55, "new_leads": 17}
    second = second or {"total_leads": 50, "qualified_leads": 31, "new_leads": 9}
    if rows is None:
        rows = [dict(campus=CAMPUS, **first), dict(campus=SECOND_CAMPUS, **second)]
    if field_map is None:
        field_map = two_campus_field_map(
            blog_rankings=blog_rankings, placements=placements
        )
    return make_inputs(
        tmp_path,
        seed_deck=two_campus_seed(tmp_path),
        field_map_json=field_map,
        master_report_rows=rows,
        **kwargs,
    )
