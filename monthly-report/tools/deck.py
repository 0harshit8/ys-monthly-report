"""Read and write the values a field map points at, inside a Monthly Report.

Deliberately not a test seam (see the spec): both the run and the checking step go
through here, so the two of them always read a deck the same way.

Every way a field map can fail to match its deck raises `FieldMapProblem`, so a bad map
flags or skips one Client instead of stopping a run of sixty.
"""

import re
import shutil

from pptx import Presentation

DIGITS = re.compile(r"-?\d[\d,]*")
PLACEHOLDER = re.compile(r"\{(\w+)\}")


class FieldMapProblem(Exception):
    """The field map does not match the deck it describes."""


def copy_seed(seed_path, out_path):
    """Copy the seed Monthly Report, which is never written to (ADR 0006)."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(seed_path, out_path)
    return out_path


def read_values(deck_path, field):
    """What the deck currently holds for one mapped field, keyed by value name."""
    deck = Presentation(deck_path)
    shape = _find_shape(deck, field)
    if "table_cell" in field:
        name = _single_name(field)
        return {name: _cell(shape, field, field["table_cell"]).text.strip()}
    paragraph = _paragraph(shape, field)
    return _read_template(field["template"], paragraph.text.strip(), field)


def read_label(deck_path, field):
    """The label text sitting beside a mapped field, or None if the field has no label.

    The run compares this against the field map each month: it is the only guard
    against a map drifting after someone edits a deck by hand (ADR 0011).
    """
    if "label" not in field:
        return None
    if "label_cell" not in field:
        raise FieldMapProblem(
            f"{field['name']} records a label but no label_cell, so there is nothing "
            "to compare it against"
        )
    deck = Presentation(deck_path)
    shape = _find_shape(deck, field)
    return _cell(shape, field, field["label_cell"]).text.strip()


def write_fields(deck_path, writes):
    """Write several mapped fields into one deck, keeping the seed's formatting.

    `writes` is a sequence of (field, values) pairs. The deck is opened and saved once
    for all of them, because a Monthly Report runs to tens of megabytes and a full
    field map carries many fields.
    """
    deck = Presentation(deck_path)
    for field, values in writes:
        shape = _find_shape(deck, field)
        wanted = _values_for(field, values)
        if "table_cell" in field:
            target = _cell(shape, field, field["table_cell"])
            written = wanted[_single_name(field)]
            _set_text(
                target.text_frame.paragraphs[0], _keep_padding(target.text, written)
            )
        else:
            _set_text(_paragraph(shape, field), field["template"].format(**wanted))
    deck.save(deck_path)


def _values_for(field, values):
    """The values this field needs, or a complaint naming the ones that are not there."""
    missing = [name for name in field["holds"] if name not in values]
    if missing:
        raise FieldMapProblem(
            f"{field['name']} maps {', '.join(missing)}, which this month's "
            "Master Report does not carry"
        )
    return {name: values[name] for name in field["holds"]}


def _single_name(field):
    if len(field["holds"]) != 1:
        raise FieldMapProblem(
            f"{field['name']} maps {len(field['holds'])} values into one table cell, "
            "which holds one"
        )
    return field["holds"][0]


def _find_shape(deck, field):
    slide_number = field["slide"]
    if not 1 <= slide_number <= len(deck.slides):
        raise FieldMapProblem(f"the deck has no slide {slide_number}")
    for shape in deck.slides[slide_number - 1].shapes:
        if shape.shape_id == field["shape_id"]:
            return shape
    raise FieldMapProblem(
        f"slide {slide_number} has no shape {field['shape_id']} for {field['name']}"
    )


def _cell(shape, field, where):
    if not shape.has_table:
        raise FieldMapProblem(
            f"{field['name']} points at a cell, but shape {field['shape_id']} on slide "
            f"{field['slide']} is not a table"
        )
    table = shape.table
    rows, columns = len(table.rows), len(table.columns)
    if not (0 <= where["row"] < rows and 0 <= where["column"] < columns):
        raise FieldMapProblem(
            f"{field['name']} points at row {where['row']}, column {where['column']} "
            f"of a table that is {rows} by {columns}"
        )
    return table.cell(where["row"], where["column"])


def _paragraph(shape, field):
    if not shape.has_text_frame:
        raise FieldMapProblem(
            f"{field['name']} points at a paragraph, but shape {field['shape_id']} on "
            f"slide {field['slide']} holds no text"
        )
    paragraphs = shape.text_frame.paragraphs
    index = field["paragraph"]
    if index >= len(paragraphs):
        raise FieldMapProblem(
            f"shape {field['shape_id']} has no paragraph {index} for {field['name']}"
        )
    return paragraphs[index]


def _set_text(paragraph, text):
    """Replace a paragraph's text, keeping the first run so the font survives."""
    runs = paragraph.runs
    if not runs:
        raise FieldMapProblem("a mapped field points at an empty paragraph")
    runs[0].text = text
    for run in runs[1:]:
        run.text = ""


def _keep_padding(original, written):
    """Keep the spaces the seed used to position a number inside its cell."""
    match = DIGITS.search(original)
    if not match:
        return written
    return original[: match.start()] + written + original[match.end() :]


def _read_template(template, text, field):
    """Pull the values back out of a sentence the template describes."""
    names = PLACEHOLDER.findall(template)
    if len(set(names)) != len(names):
        raise FieldMapProblem(
            f"{field['name']} uses the same placeholder twice in {template!r}, so the "
            "values cannot be told apart"
        )
    pattern = re.escape(template)
    for name in names:
        pattern = pattern.replace(
            re.escape("{" + name + "}"), r"(?P<" + name + r">.*?)", 1
        )
    match = re.fullmatch(pattern, text)
    if not match:
        raise FieldMapProblem(
            f"{field['name']} no longer reads as {template!r}, the deck says {text!r}"
        )
    return {name: match.group(name).strip() for name in names}
