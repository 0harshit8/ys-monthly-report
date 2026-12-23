"""Helpers shared by the tests: building a folder of inputs, and reading a produced deck."""

import csv
import json
import shutil
from dataclasses import dataclass
from pathlib import Path
from urllib.error import URLError

import pytest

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
# Beside the fixture deck it describes, not in context/field-maps/: it was written
# against this 21-slide fixture, and the real Kairos Monthly Report is 20 slides
# with different shape ids throughout, so the two are not interchangeable.
FIELD_MAP = TESTS / "fixtures" / "field-maps" / "kairos-international-school.json"

CLIENT = "Kairos International School"
KAIROS_SLUG = "kairos-international-school-financial-district"
CAMPUS = "Financial District"
SLUG = "kairos-international-school"
MONTH = "2026-11"
# The month before MONTH, which is where last month's record of where each Campus sat
# on its Yellow Slate page is: last month's run left it in last month's output folder.
LAST_MONTH = "2026-10"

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


@pytest.fixture(autouse=True)
def never_read_the_tracking_sheet(monkeypatch):
    """Refuse to reach Google Sheets anywhere in the suite.

    The fetch half reads the Client tracking sheet whenever nothing is passed in its
    place, so every test that runs `--fetch` would make a real request. Refused the way
    an unreachable sheet is refused, rather than with an assertion, because that is a
    case the run handles on purpose: it costs the notes and not the run (ADR 0026), and
    a test about the sheet passes its own `read_sheet=`.
    """
    from tracking import sheet

    def refuse(*_args, **_kwargs):
        raise URLError("the suite does not reach the network")

    monkeypatch.setattr(sheet, "urlopen", refuse)


@pytest.fixture(autouse=True)
def never_open_the_keyword_check_sheet(monkeypatch):
    """Refuse to open the Keyword Check Sheet anywhere in the suite.

    Refused the way missing setup is refused, which the fetch half handles on purpose:
    it buys no parsed searches and says the sheet was not written. A test about the
    Keyword Check passes its own `open_sheet=`.
    """
    from sheets import keyword_check

    def refuse(*_args, **_kwargs):
        raise keyword_check.SheetSetupMissing("the suite does not reach Google Sheets")

    monkeypatch.setattr(keyword_check, "open_sheet", refuse)


@pytest.fixture(autouse=True)
def never_open_powerpoint(monkeypatch):
    """Export the PDF without PowerPoint, everywhere in the suite.

    The build half exports each finished deck through PowerPoint's own COM interface
    (ADR 0012), so a test that passed nothing in its place would open PowerPoint sixty
    times. This writes a file where the real one would and nothing else. Patched in
    the module that owns it, so a test calling `to_pdf` straight cannot escape it
    either. A test about exporting passes its own `export=`.
    """
    from export import powerpoint

    def stub(deck_path):
        pdf_path = deck_path.with_suffix(".pdf")
        pdf_path.write_bytes(b"%PDF-1.4 not really a PDF")
        return pdf_path

    monkeypatch.setattr(powerpoint, "to_pdf", stub)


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
    slug=SLUG,
    client=CLIENT,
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
        shutil.copy(seed_deck, folders.seeds / f"{slug}.pptx")
    if field_map_json is not None:
        (folders.field_maps / f"{slug}.json").write_text(
            json.dumps(field_map_json), encoding="utf-8"
        )
    elif field_map:
        written = read_field_map()
        for campus in written["campuses"]:
            if not blog_rankings:
                campus.pop("blog_rankings", None)
            if not placements:
                campus.pop("placements", None)
        (folders.field_maps / f"{slug}.json").write_text(
            json.dumps(written), encoding="utf-8"
        )
    exports = folders.exports_for(month)
    exports.mkdir(parents=True, exist_ok=True)
    if master_report_text is not None:
        (exports / f"{slug}.csv").write_text(master_report_text, encoding="utf-8")
    elif master_report_rows is not None:
        write_master_report_rows(
            exports / f"{slug}.csv", master_report_rows, client=client
        )
    elif master_report:
        write_master_report(
            exports / f"{slug}.csv",
            client=client,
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


def total_leads_in(deck_path):
    """The Total Leads figure as it appears in the deck's table on slide 3."""
    deck = Presentation(deck_path)
    for shape in deck.slides[2].shapes:
        if shape.shape_id == 67:
            return shape.table.cell(1, 2).text.strip()
    raise AssertionError("the Total Leads table is not on slide 3")


def lead_sentence_in(deck_path):
    """The 'We have N Qualified Lead and N New Leads' line as it appears in the deck."""
    deck = Presentation(deck_path)
    for shape in deck.slides[2].shapes:
        if shape.shape_id == 69:
            return shape.text_frame.paragraphs[2].text.strip()
    raise AssertionError("the lead sentence is not on slide 3")


def saved_page(number):
    """One saved page of the real Hyderabad listing."""
    return SAVED_PAGES / f"schools-hyderabad-page-{number}.html"


def saved_article():
    """The real blog article Tatva Global School has a Placement on."""
    return SAVED_PAGES / "blog-best-schools-in-bachupally.html"


def read_field_map():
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


def boxes_of(deck_path):
    """Where every picture in a deck sits, and the size of the image behind it."""
    from pptx import Presentation

    found = {}
    for slide in Presentation(deck_path).slides:
        for shape in slide.shapes:
            if not hasattr(shape, "image"):
                continue
            found[shape.shape_id] = {
                "left": shape.left,
                "top": shape.top,
                "width": shape.width,
                "height": shape.height,
                "image": shape.image.size,
            }
    return found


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
    box=(0.0, 1.0, 0.0, 0.08, 0.20, 0.45),
    arrows=(0.08, 0.85),
    only=None,
    found=True,
    keyword=None,
    field_map=None,
    seed_deck=SEED_DECK,
):
    """A crops file filled in the way the crop agent fills one in."""
    left, right, head_top, head_bottom, body_top, body_bottom = box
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
                    "right": right,
                    "head": {"top": head_top, "bottom": head_bottom},
                    "body": {"top": body_top, "bottom": body_bottom},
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
            right=1.0,
            head_top=0.0,
            head_bottom=0.08,
            body_top=0.20,
            body_bottom=0.45,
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


def recorded_take(page=1, position=4, missing=(), page_slug=None):
    """Stand in for the headless browser: the recorded card crop, saved as if taken.

    A Placement whose name is in `missing` comes back as a Campus found on no page.
    `page_slug` stands in for a page that had the Campus under a slug of its own,
    which is what the browser comes back with when the field map's slug is not on the
    page. Named apart from `slug` below, which is the slug the run asked for.
    Every call it was asked to make is kept on the returned function as `asked`.
    """
    from placements.yellowslate import Found

    asked = []

    def take(url, slug, out_path, city=None):
        asked.append((url, slug, city))
        if out_path.stem in missing:
            return None
        out_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(RECORDED_PLACEMENT, out_path)
        return Found(image=out_path, page=page, position=position, slug=page_slug)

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


# --- A Client with several Campuses ------------------------------------------
#
# Global Edge School's real October Monthly Report, 47 slides across four Campus
# Blocks: Kokapet, KPHB/Kukatpally, Vasanthnagar and Madhapur. Its field map is a test
# fixture rather than a production one, written by reading the deck; the real map for
# this Client is issue 09's. The deck is what makes these tests worth running: the four
# blocks are not alike. Vasanthnagar has no Lead Generation slide at all, the three that
# do word their Lead sentence differently, and each block carries one Blog Ranking slide
# and four Placement slides where Kairos carries seven and three.

GLOBAL_EDGE_SEED = TESTS / "fixtures" / "seeds" / "global-edge-school.pptx"
GLOBAL_EDGE_MAP = TESTS / "fixtures" / "field-maps" / "global-edge-school.json"
GLOBAL_EDGE = "Global Edge School"
GLOBAL_EDGE_SLUG = "global-edge-school"
KOKAPET, KPHB, VASANTHNAGAR, MADHAPUR = (
    "Kokapet",
    "KPHB, Kukatpally",
    "Vasanthnagar",
    "Madhapur",
)
# This month's figures, a different set per Campus on purpose: a Campus Block filled
# from the wrong row then shows up as the wrong number rather than passing.
GLOBAL_EDGE_LEADS = {
    KOKAPET: {"total_leads": 80, "qualified_leads": 6, "new_leads": 74},
    KPHB: {"total_leads": 130, "qualified_leads": 5, "new_leads": 125},
    VASANTHNAGAR: {"total_leads": 44, "qualified_leads": 7, "new_leads": 37},
    MADHAPUR: {"total_leads": 170, "qualified_leads": 3, "new_leads": 167},
}


def global_edge_field_map(blog_rankings=False, placements=False):
    """Global Edge School's field map, with the picture slides left out by default."""
    field_map = json.loads(GLOBAL_EDGE_MAP.read_text(encoding="utf-8"))
    for campus in field_map["campuses"]:
        if not blog_rankings:
            campus.pop("blog_rankings", None)
        if not placements:
            campus.pop("placements", None)
    return field_map


def global_edge_inputs(
    tmp_path, rows=None, field_map=None, blog_rankings=False, placements=False, **kwargs
):
    """A folder of inputs for the Client whose deck has four Campus Blocks."""
    if rows is None:
        rows = [dict(campus=campus, **numbers) for campus, numbers in GLOBAL_EDGE_LEADS.items()]
    if field_map is None:
        field_map = global_edge_field_map(
            blog_rankings=blog_rankings, placements=placements
        )
    return make_inputs(
        tmp_path,
        slug=GLOBAL_EDGE_SLUG,
        client=GLOBAL_EDGE,
        seed_deck=GLOBAL_EDGE_SEED,
        field_map_json=field_map,
        master_report_rows=rows,
        **kwargs,
    )


def campus_in(field_map, campus):
    """One Campus Block of a field map, by the Campus it belongs to."""
    return next(one for one in field_map["campuses"] if one["campus"] == campus)


def values_in(deck_path, field_map, campus, field_name):
    """What one Campus Block holds for one of its mapped fields."""
    from tools import deck as deck_tools

    field = next(
        one for one in campus_in(field_map, campus)["fields"] if one["name"] == field_name
    )
    return deck_tools.read_values(deck_path, field)


def month_cells_in(deck_path):
    """What every Leads table in a deck has under its `Month` heading, in order."""
    from pptx import Presentation

    found = []
    for slide in Presentation(deck_path).slides:
        for shape in slide.shapes:
            if not shape.has_table:
                continue
            table = shape.table
            headings = [cell.text.strip().lower() for cell in table.rows[0].cells]
            if "month" not in headings or len(table.rows) < 2:
                continue
            found.append(table.rows[1].cells[headings.index("month")].text.strip())
    return found


def leads_table_in(deck_path):
    """The first table in a deck that carries a `No:of Leads` heading, as text."""
    from pptx import Presentation

    for slide in Presentation(deck_path).slides:
        for shape in slide.shapes:
            if not shape.has_table:
                continue
            rows = [
                [cell.text.strip() for cell in row.cells] for row in shape.table.rows
            ]
            if any("no:of leads" == cell.lower() for cell in rows[0]):
                return rows
    return None
