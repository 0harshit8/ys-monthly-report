"""Read and write the values a field map points at, inside a Monthly Report.

Deliberately not a test seam (see the spec): both the run and the checking step go
through here, so the two of them always read a deck the same way.

Every way a field map can fail to match its deck raises `FieldMapProblem`, so a bad map
flags or skips one Client instead of stopping a run of sixty.
"""

import hashlib
import io
import re
import shutil

from PIL import Image
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE, MSO_SHAPE_TYPE

DIGITS = re.compile(r"-?\d[\d,]*")
PLACEHOLDER = re.compile(r"\{(\w+)\}")
SPLIT_PLACEHOLDER = re.compile(r"(\{\w+\})")
WHITESPACE = re.compile(r"\s+")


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


def read_link(deck_path, field):
    """The address the link in a mapped table cell points at.

    A Placement URL is a link on a hand-made slide, not words on it: the cell reads
    "Link". So it is read off the hyperlink, and the run never writes it back — which
    page a Campus is reported on is a human decision, like a Reported Keyword.
    """
    return _link(Presentation(deck_path), field)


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
            if "month" in values:
                _write_month(shape, field, values["month"])
        else:
            _set_text(_paragraph(shape, field), field["template"].format(**wanted))
    deck.save(deck_path)


def write_month(deck_path, fields, month):
    """Write this month's name into the Month cell of each Leads table that has one."""
    write_fields(deck_path, [(field, {"month": month}) for field in fields])


MONTH_LABEL = "month"


def _write_month(shape, field, month):
    """Put the month being reported in the cell under this table's `Month` heading.

    No field map points at it: a map carries the Lead figures and nothing else, so the
    Month cell kept whatever the seed had and a November report went out headed
    "september". It is found the way every other figure is anchored — by the word
    beside it (ADR 0011) — in the row of headings the Lead figure's own label sits in,
    and the figure's own row underneath. A table without such a heading is left alone;
    only two of the thirty-five decks on disk have one, and in those two the seed's own
    months disagree, so nothing here trusts what was there before.
    """
    if not shape.has_table:
        return
    headings = field.get("label_cell", {}).get("row", 0)
    row = field["table_cell"]["row"]
    table = shape.table
    for column, cell in enumerate(table.rows[headings].cells):
        if cell.text.strip().lower() != MONTH_LABEL:
            continue
        target = table.rows[row].cells[column]
        _set_text(
            target.text_frame.paragraphs[0], _keep_padding(target.text, month)
        )
        return


def place_ranking_screenshots(deck_path, placements):
    """Put this month's cropped pictures and arrows onto the Blog Ranking slides.

    `placements` is a sequence of (ranking, image_bytes, look) triples. The deck is
    opened and saved once for all of them. The seed's own two arrows are moved rather
    than replaced, so they keep the shape, size and colour the Client is used to; only
    their height on the slide is this month's.

    Returns one complaint per slide it could not place, and places the rest. A field map
    that has lost one arrow would otherwise cost the Client every other slide too.
    """
    deck = Presentation(deck_path)
    problems = []
    for ranking, image, decided in placements:
        try:
            slide = _slide(deck, ranking)
            picture = _picture(slide, ranking)
            _set_image(slide, picture, image)
            _point_arrows(slide, ranking, picture, decided.arrows)
        except FieldMapProblem as problem:
            problems.append(str(problem))
    deck.save(deck_path)
    return problems


def place_placement_screenshots(deck_path, placed):
    """Put this month's cropped Yellow Slate pictures onto the Placement slides.

    `placed` is a sequence of (placement, image_bytes) pairs. No arrows: a Placement
    slide carries the picture alone.

    Returns one complaint per slide it could not place, and places the rest.
    """
    deck = Presentation(deck_path)
    problems = []
    for placement, image in placed:
        try:
            slide = _slide(deck, placement)
            _set_image(slide, _picture(slide, placement, "Placement Screenshot"), image)
        except FieldMapProblem as problem:
            problems.append(str(problem))
    deck.save(deck_path)
    return problems


def read_placements(deck_path, placements):
    """What a deck holds for each Placement slide: its picture, and how many it has.

    One dict per Placement, in the order given, with the same `problem` rather than
    raising that `read_rankings` uses and for the same reason.
    """
    deck = Presentation(deck_path)
    found = []
    for placement in placements:
        try:
            slide = _slide(deck, placement)
            picture = _picture(slide, placement, "Placement Screenshot")
            found.append(
                {
                    "problem": None,
                    "screenshot": hashlib.sha256(picture.image.blob).hexdigest(),
                    "pictures": sum(
                        shape.shape_type == MSO_SHAPE_TYPE.PICTURE
                        for shape in slide.shapes
                    ),
                }
            )
        except FieldMapProblem as problem:
            found.append({"problem": str(problem)})
    return found


def read_rankings(deck_path, rankings):
    """What a deck holds for each Blog Ranking slide: its text, its picture, its arrows.

    One dict per ranking, in the order given. A ranking the field map cannot find in
    this deck comes back as a `problem` rather than raising, because a Flagged Report
    kept for a person beats a run that stopped.
    """
    deck = Presentation(deck_path)
    found = []
    for ranking in rankings:
        try:
            slide = _slide(deck, ranking)
            picture = _picture(slide, ranking)
            found.append(
                {
                    "problem": None,
                    "values": _read_template(
                        ranking["template"],
                        _paragraph(_find_shape(deck, ranking), ranking).text.strip(),
                        ranking,
                    ),
                    "screenshot": hashlib.sha256(picture.image.blob).hexdigest(),
                    "pictures": sum(
                        shape.shape_type == MSO_SHAPE_TYPE.PICTURE
                        for shape in slide.shapes
                    ),
                    "arrows": sum(_is_left_arrow(shape) for shape in slide.shapes),
                }
            )
        except FieldMapProblem as problem:
            found.append({"problem": str(problem)})
    return found


def _link(deck, field):
    """The address of the link in a mapped table cell of an already-open deck."""
    if "link_cell" not in field:
        raise FieldMapProblem(
            f"{field['name']} records no link_cell, so there is no Placement URL to open"
        )
    cell = _cell(_find_shape(deck, field), field, field["link_cell"])
    for paragraph in cell.text_frame.paragraphs:
        for run in paragraph.runs:
            if run.hyperlink is not None and run.hyperlink.address:
                return run.hyperlink.address
    raise FieldMapProblem(
        f"{field['name']} points at a cell on slide {field['slide']} that carries no "
        "link, so there is no Placement URL to open"
    )


def _is_left_arrow(shape):
    if shape.shape_type != MSO_SHAPE_TYPE.AUTO_SHAPE:
        return False
    try:
        return shape.auto_shape_type == MSO_SHAPE.LEFT_ARROW
    except (NotImplementedError, ValueError):
        return False


def _set_image(slide, picture, image):
    """Swap the bytes behind a picture, fitting it inside the seed's box undistorted.

    The old image's relationship is dropped, or last month's screenshot would stay in
    the file: invisible, but counted against the 25 MB a Client's PDF may weigh.

    The box is the seed's, and a person sized it to that month's picture: every picture
    in a delivered deck is exactly its box's shape. This month's is a different shape,
    so keeping the box as it stands stretches the picture to fill it — five and a half
    times over on one real slide, which is why the writing came out unreadable. The
    picture is fitted inside the box instead, centred, so it is never distorted and
    never covers more of the slide than the seed's did.
    """
    was = picture._element.blipFill.blip.rEmbed
    _, now = slide.part.get_or_add_image_part(io.BytesIO(image))
    picture._element.blipFill.blip.rEmbed = now
    if was != now:
        slide.part.drop_rel(was)
    _fit_in_box(picture, image)


def _fit_in_box(picture, image):
    """Resize a picture to its image's own shape, inside the box it already has."""
    with Image.open(io.BytesIO(image)) as opened:
        wide, tall = opened.size
    if not wide or not tall:
        return
    box_left, box_top = picture.left, picture.top
    box_width, box_height = picture.width, picture.height
    scale = min(box_width / wide, box_height / tall)
    width, height = int(wide * scale), int(tall * scale)
    picture.left = box_left + (box_width - width) // 2
    picture.top = box_top + (box_height - height) // 2
    picture.width, picture.height = width, height


def _point_arrows(slide, ranking, picture, heights):
    """Move the slide's two arrows to the heights this month's picture puts them at.

    The arrows are matched to the heights by the order they already sit in, so the
    upper one stays the upper one. Nothing about them is constant across slides, so
    neither their x nor their size is touched.
    """
    if "arrow_shape_ids" not in ranking:
        raise FieldMapProblem(
            f"{ranking['name']} says nothing about the two arrows on slide "
            f"{ranking['slide']}, so they cannot be pointed at this month's picture"
        )
    arrows = sorted(
        (_arrow(slide, ranking, shape_id) for shape_id in ranking["arrow_shape_ids"]),
        key=lambda shape: shape.top,
    )
    for arrow, height in zip(arrows, sorted(heights)):
        wanted = picture.top + int(height * picture.height) - arrow.height // 2
        lowest = picture.top + picture.height - arrow.height
        arrow.top = max(picture.top, min(wanted, lowest))


def _arrow(slide, ranking, shape_id):
    for shape in slide.shapes:
        if shape.shape_id == shape_id:
            return shape
    raise FieldMapProblem(
        f"slide {ranking['slide']} has no arrow {shape_id} for {ranking['name']}"
    )


def _picture(slide, field, what="Ranking Screenshot"):
    for shape in slide.shapes:
        if shape.shape_id == field["screenshot_shape_id"]:
            if shape.shape_type != MSO_SHAPE_TYPE.PICTURE:
                raise FieldMapProblem(
                    f"{field['name']} points at shape "
                    f"{field['screenshot_shape_id']} on slide {field['slide']} for "
                    f"its {what}, which is not a picture"
                )
            return shape
    raise FieldMapProblem(
        f"slide {field['slide']} has no shape {field['screenshot_shape_id']} for "
        f"the {what} of {field['name']}"
    )


def _slide(deck, field):
    slide_number = field["slide"]
    if not 1 <= slide_number <= len(deck.slides):
        raise FieldMapProblem(f"the deck has no slide {slide_number}")
    return deck.slides[slide_number - 1]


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


def _pattern_for(template):
    """The template as a pattern, forgiving about how much whitespace sits where.

    A hand-made deck spaces its brackets differently on every slide — `( AI Overview )`
    on one, `(AI Overview )` on the next — and that is not drift worth flagging. The
    words and their order still have to match exactly.
    """
    parts = []
    for chunk in SPLIT_PLACEHOLDER.split(template):
        placeholder = PLACEHOLDER.fullmatch(chunk)
        if placeholder:
            parts.append(f"(?P<{placeholder.group(1)}>.*?)")
        else:
            parts.append(_spacing(chunk))
    return r"\s*" + "".join(parts) + r"\s*"


def _spacing(literal):
    """One literal chunk of a template, loose about spaces only where a deck varies.

    Beside a bracket the space is optional, which is the drift that is not worth
    flagging. Between two words it stays required, or the pattern would also match a
    deck that ran the sentence together.
    """
    parts, last = [], 0
    for gap in WHITESPACE.finditer(literal):
        parts.append(re.escape(literal[last : gap.start()]))
        before = literal[gap.start() - 1] if gap.start() else ""
        after = literal[gap.end()] if gap.end() < len(literal) else ""
        parts.append(r"\s+" if before.isalnum() and after.isalnum() else r"\s*")
        last = gap.end()
    parts.append(re.escape(literal[last:]))
    return "".join(parts)


def _read_template(template, text, field):
    """Pull the values back out of a sentence the template describes."""
    names = PLACEHOLDER.findall(template)
    if len(set(names)) != len(names):
        raise FieldMapProblem(
            f"{field['name']} uses the same placeholder twice in {template!r}, so the "
            "values cannot be told apart"
        )
    match = re.fullmatch(_pattern_for(template), text)
    if not match:
        raise FieldMapProblem(
            f"{field['name']} no longer reads as {template!r}, the deck says {text!r}"
        )
    return {name: match.group(name).strip() for name in names}
