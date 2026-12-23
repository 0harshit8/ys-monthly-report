"""Read one Client's Monthly Report and draft that Client's field map.

A draft, never a map. The run reads `context/field-maps/`, and nothing here writes
there: a draft is printed, checked against the deck entry by entry, and only then saved
by the `field-map` agent. ADR 0020 is why a script drafts at all, and ADR 0011 is why a
person still signs the result off.

    python tools/draft_field_map.py --show   <deck.pptx>   # every slide and shape
    python tools/draft_field_map.py --draft  <deck.pptx>   # a candidate field map

`--show` is the pass over the deck's own structure. `--draft` is a first guess at the
field map, with a `to_check` list naming everything it could not read out of the deck,
which is the list to work through first.

Three values are not in any deck and are guessed from it: the Campus name, which has to
match the `Area` column of that Client's Master Report; the Campus's Yellow Slate slug;
and the search location. A wrong guess at the first two costs that Campus its numbers or
its Placement Screenshot and flags the Monthly Report, so it fails where a person can
see it. A wrong search location would buy a screenshot of the wrong city's results and
say nothing, so it is only ever taken from a `/schools/<city>` link the deck itself
carries, and is left out when the deck does not say.
"""

import argparse
import collections
import json
import re
from pathlib import Path

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE, MSO_SHAPE_TYPE

# The headings a Monthly Report's own section slides carry. One of these on a slide of
# its own is not a Campus name, which is otherwise what a slide holding one short line
# and nothing else means.
SECTION = re.compile(
    r"^(lead generation|visibility|content support|social media|paid (ads|marketing)"
    r"|seo|performance marketing|thank you|agenda|index|google ads|meta ads"
    r"|monthly report|report|summary|overview|conclusion|website|blog|quora)\b", re.I)
LEAD_HEADER = re.compile(r"no\s*[:.]?\s*of\s+leads", re.I)
RANKING = re.compile(r"ranking", re.I)
# A figure as a deck writes it. The comma group matters: "Out of 5, 1 lead is
# qualified" would otherwise read the figure as "5," and match nothing.
NUMBER = re.compile(r"\d+(?:,\d\d\d)*")
QUALIFIED = re.compile(r"qualif", re.I)
NEW = re.compile(r"\bnew\b", re.I)
LOCALITY = re.compile(r"/search\?q=([a-z0-9-]+)")
CITY_LINK = re.compile(r"/schools/([a-z-]+)")
# The cities Yellow Slate's own listing pages are named after, as Decodo wants them:
# city, state, country. Only these, because a city this does not know is a city the
# search location is left out for rather than guessed.
STATE = {
    "hyderabad": "Telangana", "karimnagar": "Telangana",
    "bengaluru": "Karnataka", "bangalore": "Karnataka",
    "chennai": "Tamil Nadu", "coimbatore": "Tamil Nadu",
    "delhi": "Delhi", "noida": "Uttar Pradesh", "gurugram": "Haryana",
    "mumbai": "Maharashtra", "pune": "Maharashtra",
    "vizag": "Andhra Pradesh", "vizianagaram": "Andhra Pradesh",
    "chittoor": "Andhra Pradesh",
}
# Yellow Slate's own page says "vizag"; Google is asked about the city's name.
CITY = {"vizag": "Visakhapatnam"}
OURS = "yellowslate.com"


def slides_of(path):
    """Every slide of a Monthly Report as plain data: shapes, text, tables, links.

    Everything else here reads this rather than the deck, so one pass over a
    forty-megabyte file answers every question about it.
    """
    read = []
    for number, slide in enumerate(Presentation(path).slides, 1):
        shapes = []
        for shape in slide.shapes:
            one = {"id": shape.shape_id, "name": shape.name}
            if shape.has_text_frame:
                one["paragraphs"] = [p.text for p in shape.text_frame.paragraphs]
            if shape.has_table:
                one["table"] = [[c.text for c in r.cells] for r in shape.table.rows]
                one["links"] = _links(shape.table)
            one["picture"] = shape.shape_type == MSO_SHAPE_TYPE.PICTURE
            one["left_arrow"] = _is_left_arrow(shape)
            shapes.append(one)
        read.append({"slide": number, "shapes": shapes})
    return read


def _links(table):
    """Every hyperlink in a table, keyed "row,column".

    A string rather than the `{"row": …, "column": …}` a field map uses, because
    `--show` prints this whole reading of a deck out as JSON and a tuple key would not
    survive that. `placement_entry` turns it back into a cell.
    """
    found = {}
    for row_number, row in enumerate(table.rows):
        for column, cell in enumerate(row.cells):
            for paragraph in cell.text_frame.paragraphs:
                for run in paragraph.runs:
                    if run.hyperlink is not None and run.hyperlink.address:
                        found[f"{row_number},{column}"] = run.hyperlink.address
    return found


def _is_left_arrow(shape):
    if shape.shape_type != MSO_SHAPE_TYPE.AUTO_SHAPE:
        return False
    try:
        return shape.auto_shape_type == MSO_SHAPE.LEFT_ARROW
    except (NotImplementedError, ValueError):
        return False


def show(slides):
    """Every slide and shape, one line each, for reading the deck's own structure."""
    lines = []
    for slide in slides:
        lines.append(f"--- slide {slide['slide']}")
        for shape in slide["shapes"]:
            marks = "".join(
                [" PICTURE" if shape["picture"] else "",
                 " ARROW" if shape["left_arrow"] else ""])
            said = ""
            if shape.get("table"):
                said = " table=" + json.dumps(shape["table"], ensure_ascii=False)
                if shape.get("links"):
                    said += " links=" + json.dumps(shape["links"])
            elif shape.get("paragraphs"):
                kept = [p for p in shape["paragraphs"] if p.strip()]
                if kept:
                    said = " " + json.dumps(kept, ensure_ascii=False)
            lines.append(f"  {shape['id']:>5} {shape['name'][:30]:32}{marks}{said}")
    return lines


def _tidy(text):
    """One line of a deck's text, with its line breaks and padding taken out."""
    return re.sub(r"\s+", " ", text.replace("\x0b", " ")).strip()


def _slugify(text, keep=60):
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")[:keep].strip("_")


def _texts(slide):
    return [s for s in slide["shapes"] if s.get("paragraphs")]


def _pictures(slide):
    return [s for s in slide["shapes"] if s["picture"]]


def _arrows(slide):
    return [s for s in slide["shapes"] if s["left_arrow"]]


def campus_title(slide):
    """The Campus name, if this slide is one short line of text and nothing else.

    How a Monthly Report starts a Campus Block. A deck with one Campus has no such
    slide, which is why a block with no name is still a block.
    """
    if _pictures(slide) or any("table" in s for s in slide["shapes"]):
        return None
    lines = [_tidy(p) for s in _texts(slide) for p in s["paragraphs"] if p.strip()]
    if len(lines) != 1:
        return None
    title = lines[0]
    if not title or len(title) > 60 or SECTION.match(title) or NUMBER.search(title):
        return None
    return title


def lead_fields(slide, to_check):
    """The Total Leads cell and the Leads sentence on one Lead Generation slide.

    Returns the fields and the School Name the table gives, which is where the
    Client's own name comes from.
    """
    table = next(
        (s for s in slide["shapes"] if s.get("table") and s["table"]
         and any(LEAD_HEADER.search(c) for c in s["table"][0])), None)
    if table is None:
        return [], None
    rows = table["table"]
    column = next(i for i, c in enumerate(rows[0]) if LEAD_HEADER.search(c))
    if len(rows) != 2:
        to_check.append(f"slide {slide['slide']}: the Leads table has {len(rows) - 1} "
                        "data rows, so which row is this Campus needs deciding by hand")
        return [], None
    fields = [{
        "name": "total_leads",
        "holds": ["total_leads"],
        "slide": slide["slide"],
        "shape_id": table["id"],
        "table_cell": {"row": 1, "column": column},
        "label": rows[0][column].strip(),
        "label_cell": {"row": 0, "column": column},
    }]
    sentence = lead_sentence(slide, rows[1][column].strip(), to_check)
    if sentence:
        fields.append(sentence)
    return fields, _tidy(rows[1][column - 1]) if column else None


def lead_sentence(slide, total, to_check):
    """The 'out of N leads, M are qualified' line beside the table, as a template.

    Not every deck has one. Several say only "Please provide an update on lead
    status", and those Campus Blocks have their Total Leads in the table alone.
    """
    for shape in _texts(slide):
        for index, paragraph in enumerate(shape["paragraphs"]):
            if not NUMBER.search(paragraph):
                continue
            template, holds, why = templatise(paragraph, total)
            if why:
                to_check.append(f"slide {slide['slide']}: {why} — {_tidy(paragraph)!r}")
                return None
            return {
                "name": "leads_sentence",
                "holds": holds,
                "slide": slide["slide"],
                "shape_id": shape["id"],
                "paragraph": index,
                "template": template,
            }
    return None


def templatise(paragraph, total):
    """One Leads sentence with each figure replaced by the value it is.

    A figure is named by the words between it and the next figure: "5 are Qualified
    Leads, and 2 are New leads" names both. A figure no words name, and that is the
    one in the table beside the sentence, is the Total. Anything else is handed back
    for a person, because a figure put in the wrong place writes a wrong number into
    a real report every month.
    """
    found = list(NUMBER.finditer(paragraph))
    if not found:
        return None, None, "the sentence carries no figure"
    out, holds, last = [], [], 0
    for position, match in enumerate(found):
        following = found[position + 1].start() if position + 1 < len(found) else None
        span = paragraph[match.end():following]
        qualified, new = QUALIFIED.search(span), NEW.search(span)
        if qualified and (not new or qualified.start() < new.start()):
            name = "qualified_leads"
        elif new:
            name = "new_leads"
        elif match.group() == total:
            name = "total_leads"
        else:
            return None, None, (f"the figure {match.group()} is neither the Total in "
                                "the table nor named by the words after it")
        if name in holds and match.group() != found[holds.index(name)].group():
            return None, None, f"{name} reads as two different figures in one sentence"
        holds.append(name)
        out.append(paragraph[last:match.start()] + "{" + name + "}")
        last = match.end()
    out.append(paragraph[last:])
    return _tidy("".join(out)), list(dict.fromkeys(holds)), None


def ranking_entry(slide, to_check, notes):
    """One Blog Ranking slide: its keyword line, its picture and its two arrows.

    What makes it one is left arrows over one picture, not the words on the line. The
    decks say "Blog Ranking", "Video Ranking", "Blog and Videos Ranking" and "videos
    Ranking top on Youtube", and every one of them is a picture the run must replace.
    """
    pictures, arrows = _pictures(slide), _arrows(slide)
    if not arrows:
        return None
    if len(pictures) != 1:
        to_check.append(f"slide {slide['slide']}: {len(arrows)} arrows over "
                        f"{len(pictures)} pictures, so which one is the Ranking "
                        "Screenshot is unclear")
        return None
    if len(arrows) != 2:
        arrows = _the_pair(slide, arrows, pictures[0], to_check, notes)
        if arrows is None:
            return None
    line = _ranking_line(slide)
    if line is None:
        to_check.append(f"slide {slide['slide']}: arrows over a picture but no line "
                        "that reads as a ranking, so its keyword cannot be read")
        return None
    shape, index, text = line
    template, holds = _ranking_template(slide, text, to_check, notes)
    if template is None:
        return None
    return {
        "name": "blog_ranking_" + _slugify(_keyword_of(template, text), 48),
        "holds": holds,
        "slide": slide["slide"],
        "shape_id": shape["id"],
        "paragraph": index,
        "template": template,
        "screenshot_shape_id": pictures[0]["id"],
        "arrow_shape_ids": [a["id"] for a in arrows],
    }


def _the_pair(slide, arrows, picture, to_check, notes):
    """Which two of a slide's arrows the run marks, when the deck carries more.

    The pair drawn before the picture, because that is where every Blog Ranking slide
    made from the template puts them and an arrow added by hand sits on top. Only two
    are moved, so the deck keeps an arrow pointing at nothing and the checking step
    flags it every month until a person takes it out.
    """
    order = [s["id"] for s in slide["shapes"]]
    before = [a for a in arrows if order.index(a["id"]) < order.index(picture["id"])]
    if len(before) != 2:
        to_check.append(f"slide {slide['slide']}: {len(arrows)} arrows over one "
                        "picture, and not two of them drawn before it, so the pair the "
                        "run marks cannot be told from the rest")
        return None
    notes.append(
        f"Slide {slide['slide']} carries {len(arrows)} arrows, not two. The two mapped "
        "are the pair drawn before the picture, where every other Blog Ranking slide "
        "in this deck puts them; the extra one was added by hand, the run leaves it "
        "where it is, and this Monthly Report is flagged every month until a person "
        "removes it.")
    return before


def _ranking_line(slide):
    for shape in _texts(slide):
        for index, paragraph in enumerate(shape["paragraphs"]):
            if RANKING.search(paragraph) or re.search(r"\(.*\)", paragraph):
                return shape, index, _tidy(paragraph)
    return None


def _ranking_template(slide, text, to_check, notes):
    """The ranking line as a template, and which values it holds."""
    match = re.fullmatch(r"(.*?:\s*)(.*?)\s*\(([^()]*)\)", text)
    if match:
        return match.group(1) + "{keyword} ( {label} )", ["keyword", "label"]
    match = re.fullmatch(r"(.*?:\s*)(.+)", text)
    if not match:
        to_check.append(f"slide {slide['slide']}: a ranking line with no colon in it, "
                        f"so its keyword cannot be told from its wording — {text!r}")
        return None, None
    notes.append(
        f"Slide {slide['slide']} carries no Blog Ranking label in brackets, so the run "
        "cannot write one and this Monthly Report is flagged every month until a person "
        "adds it to the deck.")
    return match.group(1) + "{keyword}", ["keyword"]


def _keyword_of(template, text):
    """What the keyword reads as today, which is only used to name the slide."""
    pattern = re.escape(template).replace(r"\{keyword\}", "(.*?)")
    pattern = re.sub(r"\\\{label\\\}", ".*?", pattern).replace(r"\ ", r"\s*")
    match = re.fullmatch(pattern, text)
    return match.group(1) if match else text


def placement_entry(slide, to_check):
    """One Placement slide: the cell holding its Placement URL, and its picture.

    A picture beside exactly one Yellow Slate link. The slides listing this month's
    blogs, or the competitors a Campus was placed among, carry the same kind of link
    and no picture, which is what tells them apart.
    """
    pictures = _pictures(slide)
    tables = [s for s in slide["shapes"] if s.get("links")]
    if not pictures or not tables:
        return None
    links = [(t, where, url) for t in tables for where, url in t["links"].items()
             if OURS in url]
    if len(links) != 1:
        to_check.append(f"slide {slide['slide']}: a picture beside {len(links)} Yellow "
                        "Slate links, so the Placement URL cannot be told from the rest")
        return None
    table, where, url = links[0]
    if len(pictures) > 1:
        to_check.append(f"slide {slide['slide']}: {len(pictures)} pictures on the "
                        f"Placement slide for {url}, so which one is the Placement "
                        "Screenshot is unclear")
        return None
    row, column = (int(part) for part in where.split(","))
    return {
        "name": _slugify(_name_from_url(url), 52),
        "slide": slide["slide"],
        "shape_id": table["id"],
        "link_cell": {"row": row, "column": column},
        "screenshot_shape_id": pictures[0]["id"],
    }, url


def _name_from_url(url):
    """A Placement slide's name, from the Yellow Slate page it points at."""
    path = re.sub(r"^https?://[^/]+", "", url)
    parts = [p for p in re.sub(r"[?&]", "/", path).strip("/").split("/")
             if p and not re.fullmatch(r"page=\d+", p)]
    return "_".join(parts[-2:]) if len(parts) > 1 else (parts[0] if parts else "placement")


def _search_location(urls, to_check, whose):
    """The city to search this Campus's keywords from, if the deck's own links say it."""
    cities = {m.group(1) for url in urls for m in [CITY_LINK.search(url)] if m}
    cities = {c for c in cities if c in STATE}
    if len(cities) != 1:
        to_check.append(f"{whose}: its own links name {sorted(cities) or 'no'} city, so "
                        "the search location is not in the deck and is left out, which "
                        "costs this Campus its Ranking Screenshots until a person fills "
                        "it in")
        return None
    city = cities.pop()
    return f"{CITY.get(city, city.title())},{STATE[city]},India"


def _locality(urls):
    """The Campus's own locality, as Yellow Slate's own search for it names it.

    Only for a deck with one Campus Block, and only when its Placement slides search
    for one locality. A Campus name that turns out wrong costs that block its Lead
    numbers and flags the Monthly Report, which is loud; it is never silent.
    """
    found = {m.group(1) for url in urls for m in [LOCALITY.search(url)] if m}
    if len(found) != 1:
        return None
    return found.pop().replace("-", " ").title()


def draft(path, slug):
    """A candidate field map for one Client, and the list of what to check in it."""
    slides = slides_of(path)
    to_check, notes, blocks = [], [], []

    def start(name):
        blocks.append({"campus": name, "urls": [], "schools": [],
                       "fields": [], "blog_rankings": [], "placements": []})
        return blocks[-1]

    here = None
    for slide in slides:
        title = campus_title(slide)
        if title:
            here = start(title)
            continue
        if here is None:
            here = start(None)
        fields, school = lead_fields(slide, to_check)
        if fields:
            if here["fields"]:
                to_check.append(
                    f"slide {slide['slide']}: a second Leads table inside one Campus "
                    "Block, so where this Campus Block starts needs deciding by hand")
            here["fields"] = fields
            if school:
                here["schools"].append(school)
            continue
        ranking = ranking_entry(slide, to_check, notes)
        if ranking:
            here["blog_rankings"].append(ranking)
            continue
        placement = placement_entry(slide, to_check)
        if placement:
            here["placements"].append(placement[0])
            here["urls"].append(placement[1])

    blocks = [b for b in blocks
              if b["fields"] or b["blog_rankings"] or b["placements"]]
    everywhere = [url for b in blocks for url in b["urls"]]
    campuses = []
    for block in blocks:
        campus = block["campus"] or _locality(block["urls"])
        whose = campus or "the only Campus Block"
        one = {
            "campus": campus,
            "search_location": _search_location(
                block["urls"] or everywhere, to_check, whose),
            "yellowslate_slug": "-".join(
                part for part in (slug, _slugify(campus or "").replace("_", "-")) if part),
        }
        if campus is None:
            to_check.append("a Campus Block whose Campus the deck does not name, so its "
                            "row of the Master Report cannot be found")
        if len(blocks) > 1 and campus:
            suffix = "_" + _slugify(campus, 24)
            for entry in block["blog_rankings"] + block["placements"]:
                entry["name"] += suffix
        for key in ("fields", "blog_rankings", "placements"):
            if block[key]:
                one[key] = block[key]
        campuses.append(one)

    _unrepeat(campuses, notes)
    client, complaint = _client_name(blocks)
    if complaint:
        to_check.append(complaint)
    rankings = sum(len(c.get("blog_rankings", [])) for c in campuses)
    places = sum(len(c.get("placements", [])) for c in campuses)
    leads = sum(1 for c in campuses if c.get("fields"))
    guessed = [c["campus"] for c in campuses
               if c["campus"] and not any(b["campus"] for b in blocks)]
    if guessed:
        notes.append(
            f"The Campus name {guessed[0]!r} was read from this deck's own "
            "/search?q= link, because a deck with one Campus Block carries no Campus "
            "title slide. It has to match the Area column of this Client's Master "
            "Report, and nothing in the deck says it does.")
    notes.append(
        "Every yellowslate_slug is a guess: the Client slug joined to the Campus name, "
        "because no deck carries one. Yellow Slate's own slug usually has a different "
        "locality or the school's full name. Check each at "
        "https://yellowslate.com/school/<city>/<slug> and take the canonical URL the "
        "page returns; a redirect is not a match.")
    return {
        "client": client or slug.replace("-", " ").title(),
        "covers": f"The Lead numbers of {leads} Campus Block"
                  + ("s" if leads != 1 else "")
                  + f", {rankings} Blog Ranking slide" + ("s" if rankings != 1 else "")
                  + f" and {places} Placement slide" + ("s" if places != 1 else "")
                  + ". Total Visibility and the blog counts are not mapped: the run "
                  "replaces Lead figures only, and only the ones this deck prints "
                  "— most decks print fewer than all three.",
        "read_from": f"{Path(path).name}, {len(slides)} slides, {len(campuses)} Campus "
                     f"Block" + ("s" if len(campuses) != 1 else ""),
        "notes": notes,
        "reviewed": None,
        "campuses": campuses,
    }, to_check


def _client_name(blocks):
    """The Client's own name, as its Lead tables write it.

    One Campus's table says "Global Edge School Kokapet" and the next "Global Edge
    School Madhapur", so the Client is what they share. This is the name the run prints
    and nothing joins on it: the Master Report export is found by the Client's slug, not
    by this, because the CRM's name for a school is usually not the one its deck prints.

    Returns the name and, when the tables did not all say the same thing, what to check
    about it.
    """
    names = [school for block in blocks for school in block["schools"]]
    if not names:
        return None, ("no Leads table anywhere in the deck, so the deck does not "
                      "say what this Client is called")
    if len(set(names)) == 1:
        return names[0], None
    shared = names[0]
    for name in names[1:]:
        while shared and not name.startswith(shared):
            shared = shared[:-1]
    shared = shared.rstrip(" ,-")
    return shared or names[0], (
        "the Leads tables of this deck name "
        + ", ".join(repr(name) for name in dict.fromkeys(names))
        + f", so {shared or names[0]!r} was taken as the Client. A deck whose Campuses "
        "are differently named schools needs a person: one field map carries one "
        "Client name, and the Master Report is looked up by it")


def _unrepeat(campuses, notes):
    """Give any two slides that would be named alike the slide number as well.

    A Ranking or Placement name is how the two halves of a run find each other's
    pictures, so a repeat would put one Campus's screenshot on another's slide. The run
    skips a Client whose map repeats one, so a draft must not hand it any.
    """
    entries = [e for c in campuses
               for e in c.get("blog_rankings", []) + c.get("placements", [])]
    counted = collections.Counter(e["name"] for e in entries)
    repeated = {name for name, count in counted.items() if count > 1}
    for entry in entries:
        if entry["name"] in repeated:
            entry["name"] += f"_s{entry['slide']}"
    if repeated:
        notes.append(
            "Slides that would have been named alike — " + ", ".join(sorted(repeated))
            + " — carry their slide number in the name as well, because the name is how "
            "the two halves of a run find each other's pictures.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("deck", type=Path)
    what = parser.add_mutually_exclusive_group(required=True)
    what.add_argument("--show", action="store_true",
                      help="print every slide and shape of the deck")
    what.add_argument("--draft", action="store_true",
                      help="print a candidate field map and what to check in it")
    args = parser.parse_args(argv)
    if args.show:
        print("\n".join(show(slides_of(args.deck))))
        return 0
    candidate, to_check = draft(args.deck, args.deck.stem)
    print(json.dumps({"draft": candidate, "to_check": to_check},
                     indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
