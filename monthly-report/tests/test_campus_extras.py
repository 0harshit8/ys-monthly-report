"""What the run writes that no field map points at: Total Visibility, the Interview
slide, and a Blog Ranking slide above each Blog Placement (asked for on 2026-12-23)."""

import json

from pptx import Presentation
from tests.conftest import (
    SEED_DECK,
    SLUG,
    make_inputs,
    read_field_map,
    recorded_buy,
    recorded_take,
    write_crops,
)
from tests.test_tracking import a_row, a_sheet, names_file

from tools import deck, monthly_report


def texts_of(slide):
    return [s.text_frame.text.strip() for s in slide.shapes if s.has_text_frame]


def links_of(slide):
    return [
        run.hyperlink.address
        for shape in slide.shapes
        if shape.has_table
        for row in shape.table.rows
        for cell in row.cells
        for paragraph in cell.text_frame.paragraphs
        for run in paragraph.runs
        if run.hyperlink.address
    ]


def test_total_visibility_is_blog_views_listing_views_meta_reach_and_google_clicks(
    tmp_path,
):
    folders = make_inputs(tmp_path)
    assert monthly_report.main(folders.argv()) == 0

    produced = Presentation(folders.produced_deck())
    (slide,) = [s for s in produced.slides if "Total Visibility" in texts_of(s)]
    # The conftest export carries the real Kairos row: 3287 + 5509 + 18861 + 0.
    assert {"27657", "27,657"} & set(texts_of(slide))


def test_each_interview_link_gets_its_own_row_on_the_interview_slide(tmp_path):
    folders = make_inputs(tmp_path)
    links = "https://youtu.be/A\nhttps://youtu.be/B\nhttps://youtu.be/A"
    monthly_report.main(
        folders.argv()
        + ["--fetch", "--tracking-names", str(names_file(tmp_path, {SLUG: ["Kairos"]}))],
        buy=lambda *a, **k: None,
        read_sheet=lambda *a, **k: a_sheet(a_row(interviews_url=links)),
    )
    assert monthly_report.main(folders.argv()) == 0

    produced = Presentation(folders.produced_deck())
    (slide,) = [
        s
        for s in produced.slides
        if any(text.lower().startswith("interview") for text in texts_of(s))
    ]
    assert "Interview : 2" in texts_of(slide)
    assert links_of(slide) == ["https://youtu.be/A", "https://youtu.be/B"], (
        "one row per link, the repeated one once"
    )


def test_a_blog_placement_gets_a_ranking_slide_just_above_it(tmp_path):
    folders = make_inputs(tmp_path, blog_rankings=True, placements=True)
    field_map = read_field_map()
    ((entry, keyword, _),) = monthly_report.blog_placement_rankings(SEED_DECK, field_map)

    asked = []

    def buy(keyword, geo, folder):
        asked.append(keyword)
        return recorded_buy(keyword, geo, folder)

    monthly_report.main(folders.argv() + ["--fetch"], buy=buy, take=recorded_take())
    assert keyword in asked, "the Blog Placement's keyword is bought like the others"

    crops_path = write_crops(tmp_path / "crops.json", tmp_path / "shots")
    body = json.loads(crops_path.read_text(encoding="utf-8"))
    body["screenshots"].append(
        {**body["screenshots"][0], "ranking": entry["name"], "keyword": keyword}
    )
    crops_path.write_text(json.dumps(body), encoding="utf-8")
    monthly_report.main(folders.argv() + ["--crops", str(crops_path)])

    seed = Presentation(SEED_DECK)
    produced = Presentation(folders.produced_deck())
    assert len(produced.slides) == len(seed.slides) + 1
    above = produced.slides[entry["before"] - 1]
    below = produced.slides[entry["before"]]
    assert f"Blog ranking for keyword: {keyword} ( AI Overview )" in texts_of(above)
    assert texts_of(below) == texts_of(seed.slides[entry["before"] - 1]), (
        "the Blog Placement slide comes straight after"
    )
    # Every field map entry still finds its own slide in the longer deck.
    rankings = field_map["campuses"][0]["blog_rankings"]
    assert all(
        found["problem"] is None
        for found in deck.read_rankings(folders.produced_deck(), rankings)
    )


def test_a_quora_or_interview_slide_is_found_however_the_seed_words_its_title():
    for title in ["Quora Written: 1", "Total Quora written: 1", "Latest Quora Written"]:
        assert deck.QUORA_TITLE.match(title), title
    assert deck.INTERVIEW_TITLE.match("Total Interview : 2")
    assert not deck.QUORA_TITLE.match("Blog ranking for keyword: quora")
