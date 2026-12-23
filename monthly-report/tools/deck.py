"""Read and write the values a field map points at, inside a Monthly Report.

Deliberately not a test seam (see the spec): both the run and the checking step go
through here, so the two of them always read a deck the same way.

Every way a field map can fail to match its deck raises `FieldMapProblem`, so a bad map
flags or skips one Client instead of stopping a run of sixty.
"""

import copy
import hashlib
import io
import re
import shutil

from PIL import Image
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE, MSO_SHAPE_TYPE
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.oxml.ns import qn

DIGITS = re.compile(r"-?\d[\d,]*")
PLACEHOLDER = re.compile(r"\{(\w+)\}")
SPLIT_PLACEHOLDER = re.compile(r"(\{\w+\})")
WHITESPACE = re.compile(r"\s+")
# A slide the run added carries this as its name, followed by where it goes: "before"
# or "after" and the id of the seed slide it sits beside. Every field map counts the
# seed's slides only, so a slide with this name is skipped when one is looked up, and
# the maps stay right however many the run adds.
ADDED = "monthly-report: added"
# Seeds word it "Quora Written: 1", "Total Quora written: 1", "Latest Quora Written".
INTERVIEW_TITLE = re.compile(r"^\s*(?:total\s+|latest\s+)?interview", re.I)
QUORA_TITLE = re.compile(r"^\s*(?:total\s+|latest\s+)?quora", re.I)
VISIBILITY_LABEL = "total visibility"
FIGURE = re.compile(r"\d[\d,]*")
# The address-carrying attributes a copied slide's shapes can hold, each naming one of
# the slide's own relationships.
REL_ATTRIBUTES = (qn("r:embed"), qn("r:id"), qn("r:link"))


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


def read_blog_placements(deck_path, placements):
    """The keyword of each Placement slide that shows a Yellow Slate blog, else None.

    The keyword is the words in the cell beside the link, "Best Schools in Mokila",
    which is how every deck on disk names the blog it placed the Campus in. A
    Placement on a listing or search page is not a blog, and comes back as None.
    """
    deck = Presentation(deck_path)
    found = []
    for placement in placements:
        try:
            url = _link(deck, placement)
            where = placement["link_cell"]
            cell = _cell(
                _find_shape(deck, placement),
                placement,
                {"row": where["row"], "column": where["column"] - 1},
            )
            keyword = WHITESPACE.sub(" ", cell.text).strip()
        except FieldMapProblem:
            keyword, url = "", ""
        found.append(keyword if "/blog/" in url and keyword else None)
    return found


def add_ranking_slides(deck_path, added):
    """Add one Blog Ranking slide per entry, each a copy of an existing one.

    `added` is a sequence of entries made by the run, each naming the seed slide to
    copy (`copy_of`) and the one to sit above (`before`). Each copy goes on the end of
    the deck, where it moves no seed slide, and its entry's `slide` is set to where it
    landed so the ordinary writing and placing can find it. `put_added_slides_in_place`
    moves it up beside its Placement slide once everything else is done.
    """
    if not added:
        return
    deck = Presentation(deck_path)
    for entry in added:
        source = _slide(deck, {"slide": entry["copy_of"]})
        anchor = _slide(deck, {"slide": entry["before"]})
        _append_copy(deck, source, "before", anchor)
        entry["slide"] = len(deck.slides)
    deck.save(deck_path)


def fill_campus_extras(deck_path, field_map, wanted):
    """Write each Campus's Total Visibility and Interview links, by what its slides say.

    No field map points at either, so both are found the way the Month cell is: by
    the words on the slide (ADR 0011), and only inside that Campus's own block of
    slides, so one Campus's figure never lands in the next one's.

    `wanted` maps a Campus's index in the field map to a dict that may carry
    `total_visibility` (a number) and `interviews` (a list of links, or None when the
    run does not know which are this Campus's). Returns one note per thing a person
    should know about, each naming nothing but the Campus and what happened.
    """
    deck = Presentation(deck_path)
    blocks = _campus_blocks(deck, field_map)
    notes = []
    for index, values in wanted.items():
        slides = blocks[index]
        # A Campus Block with no Total Visibility box has nothing to update, so
        # whether one was found is not news.
        if "total_visibility" in values:
            _write_total_visibility(slides, values["total_visibility"])
        if "interviews" in values:
            note = _write_interviews(deck, slides, values["interviews"])
            if note:
                notes.append((index, note))
    deck.save(deck_path)
    return notes


def put_added_slides_in_place(deck_path):
    """Move every slide the run added to beside the seed slide its name says.

    The last thing done to a deck before it is exported, because it is the one step
    that changes which slide is which number.
    """
    deck = Presentation(deck_path)
    order = deck.slides._sldIdLst
    by_id = {entry.id: entry for entry in order.sldId_lst}
    moved = False
    for slide in list(deck.slides):
        name = slide._element.cSld.get("name") or ""
        if not name.startswith(ADDED):
            continue
        where, anchor_id = name[len(ADDED):].split()
        mine, anchor = by_id[slide.slide_id], by_id.get(int(anchor_id))
        if anchor is None:
            continue
        order.remove(mine)
        if where == "before":
            anchor.addprevious(mine)
        else:
            # After the anchor and after any slide already added after it, so two
            # added after one slide keep the order they were added in.
            last = anchor
            while (
                last.getnext() is not None
                and _added_after(deck, last.getnext(), anchor_id)
            ):
                last = last.getnext()
            last.addnext(mine)
        moved = True
    if moved:
        deck.save(deck_path)


def _added_after(deck, entry, anchor_id):
    slide = deck.slides.get(entry.id)
    return (slide._element.cSld.get("name") or "") == f"{ADDED} after {anchor_id}"


def _campus_blocks(deck, field_map):
    """Each Campus's own slides, in field map order: everything after the last slide
    of the Campus before it, up to and including its own last mapped slide. The last
    Campus runs to the end of the deck. A Campus with no mapped slide gets none.
    """
    seed = _seed_slides(deck)
    lasts = []
    for campus in field_map["campuses"]:
        numbers = [
            entry["slide"]
            for key in ("fields", "blog_rankings", "placements")
            for entry in campus.get(key, [])
        ]
        lasts.append(max(numbers) if numbers else None)
    ends = sorted({last for last in lasts if last is not None})
    blocks = []
    for last in lasts:
        if last is None:
            blocks.append([])
            continue
        start = max([end for end in ends if end < last], default=0)
        stop = len(seed) if last == ends[-1] else last
        blocks.append(seed[start:stop])
    return blocks


def _write_total_visibility(slides, total):
    """Put `total` in the figure under the first "Total Visibility" label it finds.

    The figure is the number-only box below the label whose middle is nearest the
    label's middle, which is how every Visibility slide on disk lays them out. The
    seed's comma style is kept: "4,667" stays with commas, "1127" stays without.
    """
    for slide in slides:
        texts = [shape for shape in slide.shapes if shape.has_text_frame]
        label = next(
            (s for s in texts if s.text_frame.text.strip().lower() == VISIBILITY_LABEL),
            None,
        )
        if label is None:
            continue
        figures = [
            s
            for s in texts
            if FIGURE.fullmatch(s.text_frame.text.strip()) and s.top >= label.top
        ]
        if not figures:
            return False
        middle = label.left + label.width // 2
        figure = min(figures, key=lambda s: abs(s.left + s.width // 2 - middle))
        written = f"{total:,}" if "," in figure.text_frame.text else str(total)
        paragraph = next(p for p in figure.text_frame.paragraphs if p.text.strip())
        _set_text(paragraph, _keep_padding(paragraph.text, written))
        return True
    return False


def _write_interviews(deck, slides, links):
    """Fill this Campus's Interview slide with one row per link, making the slide if
    the block has none. Returns a note for a person, or None when there is nothing to
    say.
    """
    found = _titled(slides, INTERVIEW_TITLE)
    if links is None:
        return (
            "the tracking sheet's interview links were not put in the deck: "
            "context/tracking-names.json does not say which of this Client's sheet "
            "rows are this Campus's, so the Interview slide still shows the seed's"
            if found
            else None
        )
    if not links:
        return (
            "the tracking sheet has no interview link this month, so the Interview "
            "slide still shows the seed's"
            if found
            else None
        )
    made = found is None
    if made:
        quora = _titled(slides, QUORA_TITLE)
        if quora is None:
            return (
                f"the tracking sheet has {len(links)} interview link(s) this month, but "
                "this Campus Block has no Interview or Quora slide to build an "
                "Interview slide from, so they are not in the deck"
            )
        slide = _append_copy(deck, quora[0], "after", quora[0])
        found = _titled([slide], QUORA_TITLE)
    _, title, table = found
    _put(title.text_frame, f"Interview : {len(links)}")
    _fill_link_rows(table.table, links, made)
    return None


def _titled(slides, pattern):
    """(slide, title shape, table shape) for the first slide titled by `pattern` that
    carries a table, or None."""
    for slide in slides:
        title = next(
            (
                shape
                for shape in slide.shapes
                if shape.has_text_frame and pattern.match(shape.text_frame.text)
            ),
            None,
        )
        table = next((shape for shape in slide.shapes if shape.has_table), None)
        if title is not None and table is not None:
            return slide, title, table
    return None


def _fill_link_rows(table, links, made):
    """One row per link under the heading row: a number, a name, and "Link".

    Rows are added by copying the last one, so they keep its look, and extra rows are
    taken away. A row's name is kept as the seed had it ("Parent Review") because the
    sheet does not say which kind of interview a link is; a slide made from the Quora
    slide says "Interview" instead of a Quora title.
    """
    rows = table._tbl.tr_lst
    first = 1 if len(rows) > 1 else 0
    while len(table._tbl.tr_lst) - first < len(links):
        table._tbl.tr_lst[-1].addnext(copy.deepcopy(table._tbl.tr_lst[-1]))
    while len(table._tbl.tr_lst) - first > len(links):
        table._tbl.remove(table._tbl.tr_lst[-1])
    if made and first:
        _put(table.cell(0, 1).text_frame, "Name")
    columns = len(table.columns)
    for number, link in enumerate(links, start=1):
        row = first + number - 1
        _put(table.cell(row, 0).text_frame, str(number))
        if made and columns > 2:
            _put(table.cell(row, 1).text_frame, "Interview")
        _put(table.cell(row, columns - 1).text_frame, "Link", link)


def _put(text_frame, text, link=None):
    """Make a text frame say `text` and nothing else, in its first run's font."""
    paragraphs = text_frame.paragraphs
    for extra in paragraphs[1:]:
        extra._p.getparent().remove(extra._p)
    paragraph = paragraphs[0]
    for line_break in paragraph._p.findall(qn("a:br")):
        paragraph._p.remove(line_break)
    run = paragraph.runs[0] if paragraph.runs else paragraph.add_run()
    for other in paragraph.runs[1:]:
        other._r.getparent().remove(other._r)
    run.text = text
    if link:
        run.hyperlink.address = link


def _append_copy(deck, source, where, anchor):
    """A copy of `source` on the end of the deck, named for where it is to go.

    Its shapes keep their ids, so a field map entry for `source` finds the same shapes
    on the copy. Pictures and links are carried over by relating the copy to the same
    parts, never by sharing the source's relationships.
    """
    slide = deck.slides.add_slide(source.slide_layout)
    tree = slide.shapes._spTree
    for shape in list(slide.shapes):
        tree.remove(shape._element)
    renamed = {}
    for rel_id, rel in source.part.rels.items():
        if rel.reltype in (RT.SLIDE_LAYOUT, RT.NOTES_SLIDE):
            continue
        if rel.is_external:
            renamed[rel_id] = slide.part.relate_to(
                rel.target_ref, rel.reltype, is_external=True
            )
        else:
            renamed[rel_id] = slide.part.relate_to(rel.target_part, rel.reltype)
    source_tree = source.shapes._spTree
    for element in source_tree.iterchildren():
        if element.tag in (qn("p:nvGrpSpPr"), qn("p:grpSpPr")):
            continue
        tree.append(copy.deepcopy(element))
    background = source._element.cSld.bg
    if background is not None:
        slide._element.cSld.insert(0, copy.deepcopy(background))
    for element in slide._element.iter():
        for attribute in REL_ATTRIBUTES:
            if element.get(attribute) in renamed:
                element.set(attribute, renamed[element.get(attribute)])
    slide._element.cSld.set("name", f"{ADDED} {where} {anchor.slide_id}")
    return slide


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
    """The slide a field map entry names, counting the seed's slides only.

    An entry the run made for a slide it added counts every slide instead, because
    that slide is not in any field map.
    """
    slides = list(deck.slides) if field.get("added") else _seed_slides(deck)
    slide_number = field["slide"]
    if not 1 <= slide_number <= len(slides):
        raise FieldMapProblem(f"the deck has no slide {slide_number}")
    return slides[slide_number - 1]


def _seed_slides(deck):
    return [slide for slide in deck.slides if not _is_added(slide)]


def _is_added(slide):
    return (slide._element.cSld.get("name") or "").startswith(ADDED)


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
    for shape in _slide(deck, field).shapes:
        if shape.shape_id == field["shape_id"]:
            return shape
    raise FieldMapProblem(
        f"slide {field['slide']} has no shape {field['shape_id']} for {field['name']}"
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
