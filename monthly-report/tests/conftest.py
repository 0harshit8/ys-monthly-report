"""Helpers shared by the tests: building a folder of inputs, and reading a produced deck."""

import csv
import shutil
from dataclasses import dataclass
from pathlib import Path

from pptx import Presentation

TESTS = Path(__file__).resolve().parent
REPO = TESTS.parent
SEED_DECK = TESTS / "fixtures" / "seeds" / "kairos-international-school.pptx"
REAL_EXPORT = TESTS / "fixtures" / "master-reports" / "kairos-international-school.csv"
FIELD_MAP = REPO / "context" / "field-maps" / "kairos-international-school.json"

CLIENT = "Kairos International School"
CAMPUS = "Financial District"
SLUG = "kairos-international-school"
MONTH = "2026-11"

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
):
    """Build a folder of inputs for one Client, the way a person would lay them out."""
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
        shutil.copy(SEED_DECK, folders.seeds / f"{SLUG}.pptx")
    if field_map_json is not None:
        import json

        (folders.field_maps / f"{SLUG}.json").write_text(
            json.dumps(field_map_json), encoding="utf-8"
        )
    elif field_map:
        shutil.copy(FIELD_MAP, folders.field_maps / f"{SLUG}.json")
    exports = folders.exports_for(month)
    exports.mkdir(parents=True, exist_ok=True)
    if master_report_text is not None:
        (exports / f"{SLUG}.csv").write_text(master_report_text, encoding="utf-8")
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
    """Write an export shaped like the real CRM one, with chosen Lead figures.

    All 33 columns of the real export, so a synthetic case is the same shape as the
    genuine one; only the five the run reads are changed.
    """
    with open(REAL_EXPORT, newline="", encoding="utf-8-sig") as handle:
        row = next(csv.DictReader(handle))
    row[CLIENT_COLUMN] = client
    row[CAMPUS_COLUMN] = campus
    for name, value in numbers.items():
        row[LEAD_COLUMNS[name]] = value
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(row))
        writer.writeheader()
        writer.writerow(row)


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


def read_field_map():
    import json

    return json.loads(FIELD_MAP.read_text(encoding="utf-8"))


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
