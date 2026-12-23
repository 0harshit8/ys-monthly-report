"""Seam one: the whole run. Point it at a folder of inputs, assert on what comes out."""

import io
import json
import os
import shutil
import threading
import time
from pathlib import Path

import pytest
from datetime import date

from tests.conftest import (
    CAMPUS,
    CLIENT,
    KAIROS_SLUG,
    LAST_MONTH,
    MONTH,
    REAL_EXPORT,
    RECORDED_SCREENSHOT,
    REPO,
    SLUG,
    arrows_in,
    cell_text,
    digest,
    boxes_of,
    layout_of,
    leads_table_in,
    month_cells_in,
    lead_sentence_in,
    make_inputs,
    placement_pictures_in,
    placements_in,
    pictures_in,
    rankings_in,
    ranking_text_in,
    read_field_map,
    recorded_buy,
    recorded_take,
    seed_keywords,
    seed_placement_urls,
    slide_count,
    total_leads_in,
    write_crops,
    GLOBAL_EDGE,
    GLOBAL_EDGE_LEADS,
    GLOBAL_EDGE_SLUG,
    KOKAPET,
    KPHB,
    MADHAPUR,
    VASANTHNAGAR,
    campus_in,
    global_edge_field_map,
    global_edge_inputs,
    values_in,
)
from ranking.decodo import PRICE_PER_REQUEST, DecodoProblem
from tools import monthly_report


def test_the_run_writes_this_months_lead_numbers_into_the_produced_deck(tmp_path):
    folders = make_inputs(tmp_path, total_leads=72, qualified_leads=55, new_leads=17)

    monthly_report.main(folders.argv())

    deck = folders.produced_deck()
    assert total_leads_in(deck) == "72"
    assert lead_sentence_in(deck) == "We have 55 Qualified Lead and 17 New Leads"


def test_the_run_never_writes_to_the_seed_monthly_report(tmp_path):
    folders = make_inputs(tmp_path)
    seed = folders.seeds / f"{SLUG}.pptx"
    before = digest(seed)

    monthly_report.main(folders.argv())

    assert digest(seed) == before


def test_the_produced_deck_keeps_the_seeds_layout(tmp_path):
    folders = make_inputs(tmp_path)

    monthly_report.main(folders.argv())

    assert layout_of(folders.produced_deck()) == layout_of(folders.seeds / f"{SLUG}.pptx")


def test_the_run_writes_where_the_field_map_points_not_where_the_text_is(tmp_path):
    """Move Total Leads to another table in the field map and the run follows it."""
    field_map = read_field_map()
    moved = dict(field_map["campuses"][0]["fields"][0])
    moved.update({"slide": 7, "shape_id": 101, "table_cell": {"row": 1, "column": 2}})
    moved.pop("label")
    moved.pop("label_cell")
    field_map["campuses"][0]["fields"][0] = moved
    folders = make_inputs(tmp_path, total_leads=72, field_map_json=field_map)

    monthly_report.main(folders.argv())

    deck = folders.produced_deck()
    assert cell_text(deck, 7, 101, 1, 2) == "72"
    assert total_leads_in(deck) == "61", "slide 3 is no longer mapped, so it keeps the seed's value"


def test_a_deck_that_fails_a_check_is_kept_and_named_in_the_summary(tmp_path, capsys):
    folders = make_inputs(tmp_path, total_leads="")

    monthly_report.main(folders.argv())

    assert folders.produced_deck().exists(), "a Flagged Report is kept, not deleted"
    printed = capsys.readouterr().out
    assert CLIENT in printed
    assert "flagged" in printed and "total_leads is blank" in printed


def test_the_summary_names_the_client_and_counts_the_screenshots_placed(
    tmp_path, capsys
):
    folders = make_inputs(tmp_path)

    monthly_report.main(folders.argv())

    printed = capsys.readouterr().out
    assert f"{CLIENT}: done, no flags" in printed
    assert "1 Client in, 1 done, 0 flagged, 0 skipped" in printed
    assert "0 Ranking Screenshots placed" in printed


def test_the_run_appends_one_row_to_the_run_log(tmp_path):
    folders = make_inputs(tmp_path)
    before = folders.run_log.read_text(encoding="utf-8").count("\n")

    monthly_report.main(folders.argv())

    rows = folders.run_log.read_text(encoding="utf-8").strip().split("\n")
    assert len(rows) == before + 1
    assert rows[-1].startswith(f"| {date.today().isoformat()} | 1 | 1 | 0 | 0 |")


def test_a_client_with_no_master_report_is_skipped_and_named(tmp_path, capsys):
    folders = make_inputs(tmp_path, master_report=False)

    monthly_report.main(folders.argv())

    printed = capsys.readouterr().out
    assert f"{CLIENT}: skipped" in printed and "no Master Report" in printed
    assert not folders.produced_deck().exists()
    assert "0 done, 0 flagged, 1 skipped" in printed


def test_a_skip_names_the_export_that_is_in_the_folder_under_another_name(
    tmp_path, capsys
):
    """The commonest skip is an export saved under the CRM's own download name."""
    folders = make_inputs(tmp_path, master_report=False)
    wrong_name = folders.exports_for(MONTH) / "master-report-2026-11-01_2026-11-30.csv"
    wrong_name.parent.mkdir(parents=True, exist_ok=True)
    wrong_name.write_text("School Name,Area\n", encoding="utf-8")

    monthly_report.main(folders.argv())

    printed = capsys.readouterr().out
    assert "no Master Report at" in printed
    assert "that folder holds master-report-2026-11-01_2026-11-30.csv" in printed


def test_nothing_in_the_run_can_reach_the_network_at_all():
    """No network client is imported, so no test can contact one by accident.

    Looked for as an import rather than anywhere in the text: this half of the run
    buys Decodo requests, so its own prose says "request" and "requests" and must be
    allowed to.
    """
    sources = "\n".join(
        path.read_text(encoding="utf-8") for path in (REPO / "tools").glob("*.py")
    )
    for forbidden in (
        "requests",
        "urllib",
        "http.client",
        "httpx",
        "aiohttp",
        "socket",
        "playwright",
        "selenium",
    ):
        for how in (f"import {forbidden}", f"from {forbidden}"):
            assert how not in sources, f"the run reaches for {forbidden}"


def test_naming_one_client_runs_only_that_client(tmp_path, capsys):
    folders = make_inputs(tmp_path)
    (folders.field_maps / "another-client.json").write_text(
        (folders.field_maps / f"{SLUG}.json").read_text(encoding="utf-8").replace(
            CLIENT, "Another Client"
        ),
        encoding="utf-8",
    )

    monthly_report.main(folders.argv(client=SLUG))

    printed = capsys.readouterr().out
    assert "Another Client" not in printed
    assert "1 Client in, 1 done" in printed


def test_an_export_missing_a_column_skips_that_client_and_the_run_carries_on(
    tmp_path, capsys
):
    folders = make_inputs(
        tmp_path,
        master_report_text=(
            "School ID,School Name,City,Total Leads,Qualified Leads,Total New Leads\n"
            "13941,Kairos International School,Hyderabad,72,55,17\n"
        ),
    )

    assert monthly_report.main(folders.argv()) == 0

    printed = capsys.readouterr().out
    assert f"{CLIENT}: skipped" in printed and "has no Area column" in printed
    assert not folders.produced_deck().exists()
    assert folders.run_log.read_text(encoding="utf-8").strip().endswith("|")


def test_an_export_naming_the_school_differently_to_the_deck_is_still_read(
    tmp_path, capsys
):
    """The CRM's name for a school is not the one its deck prints.

    The export says "Acumen International School" where the deck, and so the field
    map, says "Acumen"; of 45 Clients only a handful agree. The row is picked by its
    `Area`, and the file name is what says whose export this is.
    """
    folders = make_inputs(
        tmp_path,
        master_report_text=(
            "School ID,School Name,City,Area,Total Leads,Qualified Leads,Total New Leads,"
            "Blog Views,Blog Listing Views,FB Reach,Google Clicks\n"
            f"13941,A Name No Deck Prints,Hyderabad,{CAMPUS},72,55,17,1,2,3,4\n"
        ),
    )

    assert monthly_report.main(folders.argv()) == 0

    printed = capsys.readouterr().out
    assert "1 Client in, 1 done, 0 flagged, 0 skipped" in printed
    assert total_leads_in(folders.produced_deck()) == "72"


def test_a_deck_that_never_names_its_campus_reads_the_exports_only_one(
    tmp_path, capsys
):
    """16 of the 61 Campus Blocks carry `campus: null`.

    A deck with one Campus has no title slide to take the name from. The export says
    it instead, and with one row there is nothing to choose between.
    """
    field_map = read_field_map()
    campus = field_map["campuses"][0]
    campus["campus"] = None
    # Off for the same reason `make_inputs` turns them off: this is a test about a
    # Campus name, and an uncropped Ranking Screenshot would flag the deck anyway.
    campus.pop("blog_rankings", None)
    campus.pop("placements", None)
    folders = make_inputs(tmp_path, field_map_json=field_map)

    assert monthly_report.main(folders.argv()) == 0

    printed = capsys.readouterr().out
    assert "1 Client in, 1 done, 0 flagged, 0 skipped" in printed
    assert total_leads_in(folders.produced_deck()) == "72"
    assert "has no Campus Block for" not in printed, (
        "the one block covers the one Campus; saying otherwise is a false alarm"
    )


def test_a_deck_that_never_names_its_campus_is_flagged_when_the_export_has_several(
    tmp_path, capsys
):
    """Nothing on disk says which row is the block's, so no row is used."""
    field_map = read_field_map()
    campus = field_map["campuses"][0]
    campus["campus"] = None
    # Off for the same reason `make_inputs` turns them off: this is a test about a
    # Campus name, and an uncropped Ranking Screenshot would flag the deck anyway.
    campus.pop("blog_rankings", None)
    campus.pop("placements", None)
    folders = make_inputs(
        tmp_path,
        field_map_json=field_map,
        master_report_rows=[
            dict(campus="Financial District", total_leads=400, qualified_leads=1, new_leads=1),
            dict(campus="Kompally", total_leads=500, qualified_leads=1, new_leads=1),
        ],
    )

    assert monthly_report.main(folders.argv()) == 0

    printed = capsys.readouterr().out
    assert "flagged" in printed
    assert "the deck does not name this Campus" in printed and "carries 2" in printed
    deck = folders.produced_deck()
    assert deck.exists(), "a Flagged Report is kept, not deleted"
    assert total_leads_in(deck) not in ("400", "500"), (
        "the block keeps the seed's number rather than taking one of the two rows"
    )


def test_an_export_carrying_two_schools_skips_that_client(tmp_path, capsys):
    """The guard that replaces matching every row against the Client's name.

    One file is one Client's export, said by the name a person saved it under. A file
    holding two schools is not what its name claims, and a Campus picked by `Area`
    could take another school's row.
    """
    folders = make_inputs(
        tmp_path,
        master_report_text=(
            "School ID,School Name,City,Area,Total Leads,Qualified Leads,Total New Leads\n"
            f"13941,{CLIENT},Hyderabad,{CAMPUS},72,55,17\n"
            f"13942,Somebody Else School,Hyderabad,{CAMPUS},400,300,100\n"
        ),
    )

    assert monthly_report.main(folders.argv()) == 0

    printed = capsys.readouterr().out
    assert f"{CLIENT}: skipped" in printed
    assert "carries more than one school" in printed
    assert not folders.produced_deck().exists()


def test_a_field_map_wanting_a_value_the_export_lacks_skips_that_client(tmp_path, capsys):
    field_map = read_field_map()
    field_map["campuses"][0]["fields"].append(
        {
            "name": "total_visibility",
            "holds": ["total_visibility"],
            "slide": 5,
            "shape_id": 88,
            "paragraph": 0,
            "template": "{total_visibility}",
        }
    )
    folders = make_inputs(tmp_path, field_map_json=field_map)

    assert monthly_report.main(folders.argv()) == 0

    printed = capsys.readouterr().out
    assert f"{CLIENT}: skipped" in printed
    assert "total_visibility" in printed and "does not carry" in printed


def test_naming_a_client_with_no_field_map_says_so_and_produces_nothing(tmp_path, capsys):
    folders = make_inputs(tmp_path)

    assert monthly_report.main(folders.argv(client="no-such-client")) == 2

    assert "no field map for no-such-client" in capsys.readouterr().out


def test_the_real_crm_export_lands_in_the_deck(tmp_path):
    """The genuine November export for Kairos, start to finish."""
    folders = make_inputs(tmp_path, master_report=False)
    shutil.copy(REAL_EXPORT, folders.exports_for() / f"{SLUG}.csv")

    monthly_report.main(folders.argv())

    deck = folders.produced_deck()
    assert total_leads_in(deck) == "145"
    assert lead_sentence_in(deck) == "We have 23 Qualified Lead and 4 New Leads"


def test_last_months_export_is_not_used_for_this_month(tmp_path, capsys):
    """The month is part of the path, so a stale export cannot be picked up silently."""
    folders = make_inputs(tmp_path, month="2026-10", total_leads=999)

    monthly_report.main(folders.argv(month="2026-11"))

    printed = capsys.readouterr().out
    assert f"{CLIENT}: skipped" in printed and "no Master Report" in printed
    assert "2026-11" in printed, "the summary says which month it looked in"
    assert not folders.produced_deck(month="2026-11").exists()


# --- The Ranking Screenshots -------------------------------------------------
#
# The crop itself is not in this suite and cannot be: Claude decides it by looking at
# the picture (ADR 0017), and two looks at one screenshot need not cut at the same
# pixel. What is tested is everything around the crop.


def build(tmp_path, folders, **crops):
    """Run the build half against a crops file filled in as the agent fills one in."""
    path = write_crops(tmp_path / "crops.json", tmp_path / "shots", **crops)
    return monthly_report.main(folders.argv() + ["--crops", str(path)])


def test_the_fetch_half_buys_one_screenshot_per_reported_keyword(tmp_path, capsys):
    folders = make_inputs(tmp_path, blog_rankings=True)
    asked = []

    def buy(keyword, geo, folder):
        asked.append((keyword, geo))
        return recorded_buy(keyword, geo, folder)

    monthly_report.main(folders.argv() + ["--fetch"], buy=buy)

    keywords = [keyword for keyword, _ in asked]
    assert len(keywords) == 7, "one per Blog Ranking slide in the seed deck"
    assert "Kairos International School admission" in keywords
    assert {geo for _, geo in asked} == {"Hyderabad,Telangana,India"}, (
        "searched from the Campus's own city"
    )
    assert "7 Ranking Screenshots waiting to be cropped" in capsys.readouterr().out


def test_four_keywords_are_bought_at_once_and_a_repeated_one_never_twice_over(tmp_path):
    """The fetch keeps several Decodo requests in flight rather than waiting on each.

    Global Edge School's four Blog Ranking slides report three keywords between them,
    and Decodo names the file it writes after the keyword alone, so the repeated one
    has to wait its turn instead of two requests writing over the same picture.
    """
    field_map = global_edge_field_map(blog_rankings=True)
    folders = global_edge_inputs(tmp_path, field_map=field_map)
    keywords = seed_keywords(folders.seeds / f"{GLOBAL_EDGE_SLUG}.pptx", field_map)
    repeated = next(one for one in keywords if keywords.count(one) > 1)
    lock = threading.Lock()
    in_flight, most, same_keyword = [], [], []

    def buy(keyword, geo, folder):
        with lock:
            in_flight.append(keyword)
            most.append(len(in_flight))
            same_keyword.append(in_flight.count(keyword))
        time.sleep(0.1)
        with lock:
            in_flight.remove(keyword)
        return recorded_buy(keyword, geo, folder)

    monthly_report.main(folders.argv() + ["--fetch"], buy=buy)

    assert len(most) == 4, "one request per Blog Ranking slide, the repeat included"
    assert max(most) > 1, "the requests went out together, not one after another"
    assert max(same_keyword) == 1, (
        f"{repeated!r} was bought twice at once, over the one file Decodo names for it"
    )


def test_the_fetch_half_writes_a_crops_file_with_one_blank_entry_per_keyword(tmp_path):
    import json

    folders = make_inputs(tmp_path, blog_rankings=True)
    crops_path = tmp_path / "crops.json"

    monthly_report.main(
        folders.argv() + ["--fetch", "--crops", str(crops_path)], buy=recorded_buy
    )

    body = json.loads(crops_path.read_text(encoding="utf-8"))
    assert len(body["screenshots"]) == 7
    first = body["screenshots"][0]
    assert first["found"] is None and first["label"] is None
    assert Path(first["image"]).exists(), "the screenshot is downloaded, never linked to"


def test_the_reported_keyword_is_read_from_the_seed_and_never_changed(tmp_path):
    folders = make_inputs(tmp_path, blog_rankings=True)

    build(tmp_path, folders)

    deck = folders.produced_deck()
    admission = next(r for r in rankings_in() if r["name"] == "blog_ranking_admission")
    assert ranking_text_in(deck, admission) == (
        "Blog ranking for keyword: Kairos International School admission "
        "( AI Overview )"
    )


def test_the_blog_ranking_reads_as_a_label_never_a_position(tmp_path):
    folders = make_inputs(tmp_path, blog_rankings=True)

    build(tmp_path, folders, label="After School's Website")

    deck = folders.produced_deck()
    for ranking in rankings_in():
        text = ranking_text_in(deck, ranking)
        assert text.endswith("( After School's Website )")
        assert "Top 1" not in text and "Top)" not in text


def test_the_cropped_image_replaces_the_seeds_ranking_screenshot(tmp_path):
    folders = make_inputs(tmp_path, blog_rankings=True)
    seeded = pictures_in(folders.seeds / f"{SLUG}.pptx")

    build(tmp_path, folders)

    produced = pictures_in(folders.produced_deck())
    assert len(produced) == 7
    for name, image in produced.items():
        assert image != seeded[name], f"{name} still shows the seed's picture"
        assert image != RECORDED_SCREENSHOT.read_bytes(), "the picture is cropped"


def test_every_blog_ranking_slide_keeps_exactly_two_arrows(tmp_path):
    folders = make_inputs(tmp_path, blog_rankings=True)

    build(tmp_path, folders)

    for ranking in rankings_in():
        assert len(arrows_in(folders.produced_deck(), ranking)) == 2


def test_the_arrows_move_to_the_heights_the_crop_decided(tmp_path):
    folders = make_inputs(tmp_path, blog_rankings=True)

    build(tmp_path, folders, arrows=(0.10, 0.70))

    for ranking in rankings_in():
        upper, lower = arrows_in(folders.produced_deck(), ranking)
        assert abs(upper - 0.10) < 0.03, "the search box arrow"
        assert abs(lower - 0.70) < 0.03, "the Yellow Slate arrow"


def test_a_keyword_claude_could_not_find_yellow_slate_in_is_flagged_not_cropped(
    tmp_path, capsys
):
    folders = make_inputs(tmp_path, blog_rankings=True)
    seeded = pictures_in(folders.seeds / f"{SLUG}.pptx")

    build(tmp_path, folders, only={"blog_ranking_fee"})

    printed = capsys.readouterr().out
    assert "flagged" in printed and "was not cropped" in printed
    produced = pictures_in(folders.produced_deck())
    assert produced["blog_ranking_fee"] != seeded["blog_ranking_fee"]
    assert produced["blog_ranking_reviews"] == seeded["blog_ranking_reviews"], (
        "an uncropped keyword keeps the seed's picture rather than getting a wrong one"
    )
    assert "1 Ranking Screenshot placed" in printed


def test_a_crop_outside_the_picture_flags_that_keyword_and_the_run_carries_on(
    tmp_path, capsys
):
    folders = make_inputs(tmp_path, blog_rankings=True)

    assert build(tmp_path, folders, box=(0.0, 1.4, 0.0, 0.08, 0.20, 0.5)) == 0

    printed = capsys.readouterr().out
    assert "unusable" in printed and "outside the picture" in printed
    assert "0 Ranking Screenshots placed" in printed


def test_a_crop_that_cuts_off_the_google_logo_is_refused(tmp_path, capsys):
    """Every hand-made crop starts at the page's top-left corner."""
    folders = make_inputs(tmp_path, blog_rankings=True)

    build(tmp_path, folders, box=(0.10, 1.0, 0.0, 0.08, 0.20, 0.5))

    assert "top-left corner" in capsys.readouterr().out


def test_the_produced_deck_keeps_the_seeds_layout_apart_from_the_pictures(tmp_path):
    """Only the two arrows and the Ranking Screenshot itself may move.

    The picture moves because this month's screenshot is not the shape the seed's was,
    and a picture is fitted inside its seed box rather than stretched to fill it. Every
    other shape on every slide is the seed's, to the point.
    """
    folders = make_inputs(tmp_path, blog_rankings=True)

    build(tmp_path, folders)

    moved = {
        shape_id
        for ranking in rankings_in()
        for shape_id in (*ranking["arrow_shape_ids"], ranking["screenshot_shape_id"])
    }
    before = layout_of(folders.seeds / f"{SLUG}.pptx")
    after = layout_of(folders.produced_deck())
    assert before[:2] == after[:2], "the slide size"
    for seed_slide, made_slide in zip(before[2], after[2]):
        assert [s for s in seed_slide if s[0] not in moved] == [
            s for s in made_slide if s[0] not in moved
        ]


def test_a_placed_picture_stays_inside_the_box_the_seed_gave_it(tmp_path):
    """Fitted, never stretched, and never spilling over the slide around it.

    A screenshot whose shape differs from the seed's used to be squeezed to fill the
    seed's box: on one real slide eleven times taller than wide, flattened into a
    strip nobody could read. It is fitted inside that box instead, centred, keeping
    its own proportions.
    """
    folders = make_inputs(tmp_path, blog_rankings=True)

    build(tmp_path, folders)

    seeds = boxes_of(folders.seeds / f"{SLUG}.pptx")
    made = boxes_of(folders.produced_deck())
    for ranking in rankings_in():
        shape_id = ranking["screenshot_shape_id"]
        box, now = seeds[shape_id], made[shape_id]
        assert now["width"] <= box["width"] and now["height"] <= box["height"], (
            "the picture is inside the box the seed gave it"
        )
        assert now["left"] >= box["left"] and now["top"] >= box["top"]
        assert (
            now["left"] + now["width"] <= box["left"] + box["width"]
            and now["top"] + now["height"] <= box["top"] + box["height"]
        )
        shape = now["width"] / now["height"]
        picture = now["image"][0] / now["image"][1]
        assert abs(shape - picture) < 0.02, (
            f"{ranking['name']} is stretched: box {shape:.2f}, picture {picture:.2f}"
        )


def test_a_keyword_swapped_between_the_two_halves_is_flagged_not_cropped(
    tmp_path, capsys
):
    """A crop belongs to the keyword it was decided for, not to the slide.

    The screenshots are bought in the first half and the decks built in the second. If
    a person swaps a Reported Keyword in between, the saved picture is of the old
    search, and placing it would put the wrong page on the slide and say nothing.
    """
    folders = make_inputs(tmp_path, blog_rankings=True)
    seeded = pictures_in(folders.seeds / f"{SLUG}.pptx")

    assert build(tmp_path, folders, keyword="something nobody asked about") == 0

    printed = capsys.readouterr().out
    assert "does not match" in printed
    assert "0 Ranking Screenshots placed" in printed
    assert pictures_in(folders.produced_deck()) == seeded


def test_the_build_half_finds_the_crops_file_the_fetch_half_wrote(tmp_path, capsys):
    """Nothing has to repeat a path the script chose for itself."""
    folders = make_inputs(tmp_path, blog_rankings=True)
    monthly_report.main(folders.argv() + ["--fetch"], buy=recorded_buy)
    written = folders.output / MONTH / "crops.json"
    body = json.loads(written.read_text(encoding="utf-8"))
    for entry in body["screenshots"]:
        entry.update(
            found=True,
            label="AI Overview",
            crop={
                "left": 0.0,
                "right": 1.0,
                "head": {"top": 0.0, "bottom": 0.08},
                "body": {"top": 0.20, "bottom": 0.45},
            },
            arrows={"search_box": 0.08, "mention": 0.85},
        )
    written.write_text(json.dumps(body), encoding="utf-8")

    assert monthly_report.main(folders.argv()) == 0

    assert "7 Ranking Screenshots placed" in capsys.readouterr().out


def test_a_field_map_that_lost_an_arrow_costs_one_slide_not_the_client(
    tmp_path, capsys
):
    """Six good slides beat none. The seventh is flagged for a person."""
    field_map = read_field_map()
    rankings = field_map["campuses"][0]["blog_rankings"]
    rankings[0]["arrow_shape_ids"] = [rankings[0]["arrow_shape_ids"][0], 9999]
    folders = make_inputs(tmp_path, blog_rankings=True, field_map_json=field_map)

    assert build(tmp_path, folders) == 0

    printed = capsys.readouterr().out
    assert "has no arrow 9999" in printed
    assert "6 Ranking Screenshots placed" in printed
    assert folders.produced_deck().exists(), "the other six slides are still worth having"


# --- The Placement Screenshots -----------------------------------------------
#
# A Campus is found by its slug on whatever page of the Yellow Slate listing it has
# drifted to, and the browser doing that is stubbed here: what it gets right against
# real saved pages is `test_yellowslate.py`.


def take_placements(folders, **stub):
    """Run the fetch half with the headless browser stubbed out."""
    take = recorded_take(**stub)
    monthly_report.main(folders.argv() + ["--fetch"], buy=recorded_buy, take=take)
    return take


def record_for(folders, name):
    """What the fetch half wrote down about one Placement."""
    body = json.loads(
        (folders.output / MONTH / "placements.json").read_text(encoding="utf-8")
    )
    return next(one for one in body["placements"] if one["placement"] == name)


def test_the_fetch_half_takes_one_placement_screenshot_per_placement_slide(
    tmp_path, capsys
):
    folders = make_inputs(tmp_path, placements=True)

    take = take_placements(folders)

    # Sorted, not in order: the Placements of one Client are opened PAGES_AT_ONCE at a
    # time, so which browser gets to its page first is the operating system's business.
    # What the run writes down is still in the deck's own order; that is tested below.
    assert sorted(url for url, _, _ in take.asked) == sorted(seed_placement_urls()), (
        "the Placement URL is read out of the seed Monthly Report"
    )
    assert {slug for _, slug, _ in take.asked} == {KAIROS_SLUG}, (
        "the Campus is asked for by its slug, never by its name on the page"
    )
    assert "3 Placement Screenshots taken" in capsys.readouterr().out


def test_yellow_slate_pages_are_opened_side_by_side(tmp_path):
    """One Client's Placements are taken side by side, not one browser after another.

    Each Placement is a whole headless browser walking up to fifteen listing pages,
    which is where most of a run's waiting went. How many at once is PAGES_AT_ONCE,
    and it is deliberately small; this only asks that it is more than one.
    """
    folders = make_inputs(tmp_path, placements=True)
    lock = threading.Lock()
    open_now, most = [], []
    recorded = recorded_take()

    def take(url, slug, out_path, city=None):
        with lock:
            open_now.append(url)
            most.append(len(open_now))
        time.sleep(0.1)
        with lock:
            open_now.remove(url)
        return recorded(url, slug, out_path, city=city)

    monthly_report.main(folders.argv() + ["--fetch"], buy=recorded_buy, take=take)

    assert len(most) == 3, "one browser per Placement slide in the seed deck"
    assert max(most) > 1, "the pages were open together, not one after another"


def test_the_browser_is_told_which_city_to_choose_before_a_search_page(
    tmp_path, capsys
):
    """Yellow Slate's /search pages list nothing until a city has been chosen.

    The city comes off the Campus's own search_location, which the field map read from
    a /schools/<city> link in the deck, so the two agree by construction. Without it
    the browser sees an empty page and reports every Campus as having dropped off its
    listing, which is a wrong and alarming piece of news for a person.
    """
    folders = make_inputs(tmp_path, placements=True)

    take = take_placements(folders)
    capsys.readouterr()

    assert {city for _, _, city in take.asked} == {"hyderabad"}, (
        "every Placement is asked for with the Campus's own city"
    )


def test_a_campus_with_no_search_location_is_asked_for_without_a_city(
    tmp_path, capsys
):
    """A Campus the deck gave no /schools/<city> link has no city to pass on.

    The browser refuses only the pages that need one, so a Client whose Placements are
    all blog articles and listings is unaffected, and one with a /search Placement is
    told why rather than reported as having slipped.
    """
    folders = make_inputs(tmp_path, placements=True)
    map_path = folders.field_maps / "kairos-international-school.json"
    field_map = json.loads(map_path.read_text(encoding="utf-8"))
    for campus in field_map["campuses"]:
        campus.pop("search_location", None)
    map_path.write_text(json.dumps(field_map), encoding="utf-8")

    take = take_placements(folders)
    capsys.readouterr()

    assert {city for _, _, city in take.asked} == {None}


def test_the_page_and_position_the_campus_was_found_on_are_recorded(tmp_path):
    """Page four and all, so next month can see that the Campus has slipped."""
    folders = make_inputs(tmp_path, placements=True)

    take_placements(folders, page=4, position=2)

    written = record_for(folders, "search_placement_hyderabad")
    assert written["found"] is True
    assert (written["page"], written["position"]) == (4, 2)
    assert written["url"] == "https://yellowslate.com/schools/hyderabad"
    assert Path(written["image"]).exists(), "saved to disk during the run"


def test_the_cropped_image_replaces_the_seeds_placement_screenshot(tmp_path, capsys):
    folders = make_inputs(tmp_path, placements=True)
    seeded = placement_pictures_in(folders.seeds / f"{SLUG}.pptx")
    take_placements(folders)

    assert monthly_report.main(folders.argv()) == 0

    produced = placement_pictures_in(folders.produced_deck())
    assert len(produced) == 3
    for name, image in produced.items():
        assert image != seeded[name], f"{name} still shows the seed's picture"
    assert "3 Placement Screenshots placed" in capsys.readouterr().out


def test_the_placement_url_is_never_changed_by_the_run(tmp_path):
    folders = make_inputs(tmp_path, placements=True)
    take_placements(folders)

    monthly_report.main(folders.argv())

    from tools import deck as deck_tools

    assert [
        deck_tools.read_link(folders.produced_deck(), one) for one in placements_in()
    ] == seed_placement_urls()


def test_a_campus_found_on_no_page_is_recorded_as_not_found_and_flagged(
    tmp_path, capsys
):
    folders = make_inputs(tmp_path, placements=True)
    seeded = placement_pictures_in(folders.seeds / f"{SLUG}.pptx")
    take_placements(folders, missing={"search_placement_hyderabad"})

    assert monthly_report.main(folders.argv()) == 0

    assert record_for(folders, "search_placement_hyderabad")["found"] is False
    printed = capsys.readouterr().out
    assert "flagged" in printed
    assert (
        "was not found on any page of https://yellowslate.com/schools/hyderabad"
        in printed
    )
    produced = placement_pictures_in(folders.produced_deck())
    assert produced["search_placement_hyderabad"] == seeded["search_placement_hyderabad"]
    assert produced["blog_placement"] != seeded["blog_placement"], (
        "one Campus off the listing costs that slide, not the other two"
    )
    assert "2 Placement Screenshots placed" in printed


def test_a_placement_nobody_looked_at_does_not_read_as_a_campus_that_has_gone(
    tmp_path, capsys
):
    """A browser that broke and a Campus that has left the listing are different news.

    One sends a person to Yellow Slate to see what happened to the Campus. The other
    means the run never got that far, and the Campus may be exactly where it was.
    """
    folders = make_inputs(tmp_path, placements=True)

    assert monthly_report.main(folders.argv()) == 0

    printed = capsys.readouterr().out
    assert "no Placement Screenshot was taken" in printed
    assert "was not found on any page" not in printed
    assert "0 Placement Screenshots placed" in printed


def test_a_slug_the_page_corrected_is_written_down_and_flagged_once(tmp_path, capsys):
    """The field map is a person's file, so a corrected slug is reported, not written."""
    folders = make_inputs(tmp_path, placements=True)
    take_placements(folders, page_slug="kairos-international-school-somewhere-else")
    fetched = capsys.readouterr().out

    assert monthly_report.main(folders.argv()) == 0

    printed = capsys.readouterr().out
    assert "it calls the Campus kairos-international-school-somewhere-else" in fetched
    assert "yellowslate_slug is kairos-international-school-financial-district" in printed
    assert printed.count("which Yellow Slate's pages do not use") == 1, (
        "one wrong slug is one edit, however many Placement slides it cost"
    )
    assert (
        record_for(folders, placements_in()[0]["name"])["slug"]
        == "kairos-international-school-somewhere-else"
    ), "what was written down is the slug the picture is actually of"
    assert folders.produced_deck().exists(), "a corrected slug does not stop the run"


# --- This month against last month -------------------------------------------
#
# Last month's run wrote down which page and which position each Campus was found at,
# in last month's output folder. This month's run compares against it, and says only
# what has got worse.


def last_month_found(folders, page=1, position=4):
    """Run last month's fetch half, so this month has a record to compare against."""
    monthly_report.main(
        folders.argv(month=LAST_MONTH) + ["--fetch"],
        buy=recorded_buy,
        take=recorded_take(page=page, position=position),
    )


def test_a_campus_on_a_later_listing_page_than_last_month_is_flagged(tmp_path, capsys):
    folders = make_inputs(tmp_path, placements=True)
    last_month_found(folders, page=1, position=4)
    take_placements(folders, page=3, position=1)

    assert monthly_report.main(folders.argv()) == 0

    printed = capsys.readouterr().out
    assert "flagged" in printed
    assert (
        f"{CAMPUS} has slipped to page 3 of "
        "https://yellowslate.com/schools/hyderabad, from page 1 last month"
    ) in printed
    assert "3 Placement Screenshots placed" in printed, (
        "a slip is a reason to look, not a reason to leave the picture off the slide"
    )


def test_a_campus_at_a_worse_position_on_the_same_page_is_flagged(tmp_path, capsys):
    folders = make_inputs(tmp_path, placements=True)
    last_month_found(folders, page=1, position=2)
    take_placements(folders, page=1, position=7)

    assert monthly_report.main(folders.argv()) == 0

    printed = capsys.readouterr().out
    assert "flagged" in printed
    assert (
        f"{CAMPUS} has slipped from position 2 to position 7 on page 1 of "
        "https://yellowslate.com/schools/hyderabad"
    ) in printed


def test_a_campus_that_has_climbed_since_last_month_is_not_flagged(tmp_path, capsys):
    """A Monthly Report with nothing wrong with it comes out clean and says so."""
    folders = make_inputs(tmp_path, placements=True)
    last_month_found(folders, page=3, position=5)
    take_placements(folders, page=1, position=1)

    assert monthly_report.main(folders.argv()) == 0

    printed = capsys.readouterr().out
    assert f"{CLIENT}: done, no flags" in printed
    assert "slipped" not in printed
    assert "1 Client in, 1 done, 0 flagged, 0 skipped" in printed


def test_a_keyword_yellow_slate_has_gone_from_is_not_read_as_work_left_undone(
    tmp_path, capsys
):
    """A keyword to think about swapping and a crop nobody got to are different news.

    One means Yellow Slate is no longer in Google's results for a keyword the Client
    is still reported on. The other means the looking has not happened yet.
    """
    folders = make_inputs(tmp_path, blog_rankings=True)
    seeded = pictures_in(folders.seeds / f"{SLUG}.pptx")

    assert build(tmp_path, folders, found=False) == 0

    printed = capsys.readouterr().out
    assert "flagged" in printed
    assert "Yellow Slate is not in this month's Google results for" in printed
    assert "was not cropped" not in printed
    assert pictures_in(folders.produced_deck()) == seeded, (
        "a keyword Yellow Slate has gone from keeps the seed's picture"
    )
    assert "0 Ranking Screenshots placed" in printed


def test_a_flag_changes_no_reported_keyword_and_no_figure(tmp_path, capsys):
    """A flag is a reason for a person to look, never for the run to put it right."""
    folders = make_inputs(tmp_path, total_leads=200, blog_rankings=True)

    assert build(tmp_path, folders) == 0

    printed = capsys.readouterr().out
    assert "flagged" in printed and "more than the 50%" in printed
    deck = folders.produced_deck()
    assert total_leads_in(deck) == "200", "the figure stands as the export had it"
    assert seed_keywords(deck) == seed_keywords(), "no Reported Keyword was swapped"


# --- A Client with several Campuses ------------------------------------------
#
# Global Edge School's real October Monthly Report: 47 slides, four Campus Blocks, and
# every row of this month's export carrying a different set of figures, so a Campus
# Block filled from the wrong row comes out as the wrong number rather than passing.


def produced(folders):
    return folders.produced_deck(slug=GLOBAL_EDGE_SLUG)


def test_each_campus_block_is_filled_from_its_own_row_of_the_master_report(tmp_path):
    field_map = global_edge_field_map()
    folders = global_edge_inputs(tmp_path, field_map=field_map)

    assert monthly_report.main(folders.argv()) == 0

    deck = produced(folders)
    for campus in (KOKAPET, KPHB, MADHAPUR):
        wanted = {
            name: str(value) for name, value in GLOBAL_EDGE_LEADS[campus].items()
        }
        assert values_in(deck, field_map, campus, "total_leads") == {
            "total_leads": wanted["total_leads"]
        }, f"{campus} has another Campus's Total Leads"
        assert values_in(deck, field_map, campus, "leads_sentence") == wanted, (
            f"{campus}'s Lead sentence does not read its own row"
        )


def test_a_campus_block_with_no_lead_slide_costs_nothing(tmp_path, capsys):
    """Vasanthnagar's Campus Block has no Lead Generation slide at all.

    The deck decides what a Campus Block holds and the run adds nothing, so a block
    with no Lead slide is not a gap to fill or a thing to complain about.
    """
    folders = global_edge_inputs(tmp_path)

    assert monthly_report.main(folders.argv()) == 0

    printed = capsys.readouterr().out
    assert f"{GLOBAL_EDGE}: done, no flags" in printed
    assert VASANTHNAGAR not in printed, "there is nothing to say about it"


def test_a_four_campus_deck_comes_out_with_exactly_the_slides_it_went_in_with(tmp_path):
    folders = global_edge_inputs(tmp_path)

    assert monthly_report.main(folders.argv()) == 0

    assert slide_count(produced(folders)) == 47
    assert layout_of(produced(folders)) == layout_of(
        folders.seeds / f"{GLOBAL_EDGE_SLUG}.pptx"
    )


def test_every_placement_slide_in_every_campus_block_gets_its_own_campuss_picture(
    tmp_path, capsys
):
    field_map = global_edge_field_map(placements=True)
    folders = global_edge_inputs(tmp_path, field_map=field_map)
    seed = folders.seeds / f"{GLOBAL_EDGE_SLUG}.pptx"
    seeded = placement_pictures_in(seed, field_map)

    take = take_placements(folders)
    assert monthly_report.main(folders.argv()) == 0

    assert {slug for _, slug, _ in take.asked} == {
        campus_in(field_map, campus)["yellowslate_slug"]
        for campus in (KOKAPET, KPHB, VASANTHNAGAR, MADHAPUR)
    }, "each Campus is asked for by its own slug"
    pictures = placement_pictures_in(produced(folders), field_map)
    assert len(pictures) == 16, "four Placement slides in each of the four blocks"
    for name, image in pictures.items():
        assert image != seeded[name], f"{name} still shows the seed's picture"
    assert slide_count(produced(folders)) == slide_count(seed)
    assert "16 Placement Screenshots placed" in capsys.readouterr().out


def test_each_campus_blocks_blog_ranking_slide_gets_its_own_decided_crop(
    tmp_path, capsys
):
    """The one place a mix-up between two Campuses of one Client could still happen.

    The crops file is keyed by Client and slide name, not by Campus, so two of the four
    Campus Blocks are given the other label here: each has to come out reading the
    label its own entry decided.
    """
    field_map = global_edge_field_map(blog_rankings=True)
    folders = global_edge_inputs(tmp_path, field_map=field_map)
    seed = folders.seeds / f"{GLOBAL_EDGE_SLUG}.pptx"
    crops_path = write_crops(
        tmp_path / "crops.json",
        tmp_path / "shots",
        slug=GLOBAL_EDGE_SLUG,
        field_map=field_map,
        seed_deck=seed,
    )
    other = {"blog_ranking_kphb", "blog_ranking_madhapur"}
    body = json.loads(crops_path.read_text(encoding="utf-8"))
    for entry in body["screenshots"]:
        if entry["ranking"] in other:
            entry["label"] = "After School's Website"
    crops_path.write_text(json.dumps(body), encoding="utf-8")

    assert monthly_report.main(folders.argv() + ["--crops", str(crops_path)]) == 0

    deck = produced(folders)
    rankings = rankings_in(field_map)
    assert len(rankings) == 4, "one Blog Ranking slide in each of the four blocks"
    for ranking in rankings:
        expected = (
            "After School's Website" if ranking["name"] in other else "AI Overview"
        )
        assert f"( {expected} )" in ranking_text_in(deck, ranking), (
            f"{ranking['name']} reads another Campus Block's label"
        )
    assert slide_count(deck) == slide_count(seed), "no slide was added or removed"
    assert "4 Ranking Screenshots placed" in capsys.readouterr().out


def test_the_summary_names_the_client_and_the_campus_a_flag_belongs_to(tmp_path, capsys):
    """One of four Campus Blocks has a Lead count that trebled. The other three are
    fine, and "total_leads is 400" on its own sends a reviewer into 47 slides blind."""
    rows = [
        dict(campus=campus, **{**numbers, **({"total_leads": 400} if campus == KPHB else {})})
        for campus, numbers in GLOBAL_EDGE_LEADS.items()
    ]
    folders = global_edge_inputs(tmp_path, rows=rows)

    monthly_report.main(folders.argv())

    printed = capsys.readouterr().out
    assert f"{GLOBAL_EDGE}: flagged, {KPHB}: the Lead count is 400" in printed
    assert "222.6% up from last month's 124" in printed
    assert KOKAPET not in printed and MADHAPUR not in printed


def test_a_campus_the_master_report_has_no_row_for_is_flagged_and_filled_with_nothing(
    tmp_path, capsys
):
    """The other Campuses are still reported. Nothing is borrowed from a row that exists."""
    field_map = global_edge_field_map()
    folders = global_edge_inputs(
        tmp_path,
        field_map=field_map,
        rows=[
            dict(campus=campus, **GLOBAL_EDGE_LEADS[campus])
            for campus in (KOKAPET, VASANTHNAGAR, MADHAPUR)
        ],
    )

    assert monthly_report.main(folders.argv()) == 0

    printed = capsys.readouterr().out
    assert "flagged" in printed
    assert f"{KPHB}: " in printed and f"has no row for {KPHB}" in printed
    deck = produced(folders)
    assert deck.exists(), "a Flagged Report is kept, not deleted"
    assert values_in(deck, field_map, KOKAPET, "total_leads") == {"total_leads": "80"}
    assert values_in(deck, field_map, KPHB, "total_leads") == {"total_leads": "124"}, (
        "the Campus with no row keeps the seed's number rather than another Campus's"
    )


def test_a_flag_for_a_campus_the_deck_never_named_says_the_client_not_none(
    tmp_path, capsys
):
    """36 of the 61 Campus Blocks carry no Campus name, because a deck with one Campus
    has no title slide to take one from (issue 10). "None: the deck does not name this
    Campus" is a reviewer being told nothing twice."""
    field_map = global_edge_field_map()
    for campus in field_map["campuses"]:
        if campus["campus"] == KPHB:
            campus["campus"] = None
    folders = global_edge_inputs(
        tmp_path,
        field_map=field_map,
        rows=[
            dict(campus=campus, **numbers)
            for campus, numbers in GLOBAL_EDGE_LEADS.items()
        ],
    )

    assert monthly_report.main(folders.argv()) == 0

    printed = capsys.readouterr().out
    assert f"{GLOBAL_EDGE}: the deck does not name this Campus" in printed
    assert "None: " not in printed


def test_the_fetch_half_names_the_client_when_a_nameless_campus_has_no_search_location(
    tmp_path, capsys
):
    """The two gaps meet here: no Campus name to print, and nothing to print it about."""
    field_map = read_field_map()
    block = field_map["campuses"][0]
    block["campus"] = None
    block.pop("search_location", None)
    block.pop("placements", None)
    folders = make_inputs(tmp_path, field_map_json=field_map)

    monthly_report.main(folders.argv() + ["--fetch"], buy=recorded_buy)

    printed = capsys.readouterr().out
    assert f"{CLIENT}: {CLIENT} has no search_location" in printed
    assert "None has no search_location" not in printed


def test_a_campus_with_no_campus_block_is_named_in_the_summary_and_adds_no_slide(
    tmp_path, capsys
):
    rows = [
        dict(campus=campus, **numbers) for campus, numbers in GLOBAL_EDGE_LEADS.items()
    ]
    rows.append(
        {"campus": "Bachupally", "total_leads": 31, "qualified_leads": 2, "new_leads": 29}
    )
    folders = global_edge_inputs(tmp_path, rows=rows)

    assert monthly_report.main(folders.argv()) == 0

    printed = capsys.readouterr().out
    assert f"{GLOBAL_EDGE}: done, no flags" in printed
    assert "the Master Report also has Bachupally" in printed
    assert layout_of(produced(folders)) == layout_of(
        folders.seeds / f"{GLOBAL_EDGE_SLUG}.pptx"
    ), "a Campus with no Campus Block adds no slide"


def test_two_campuses_sharing_one_slide_name_skips_that_client(tmp_path, capsys):
    """Rather than quietly putting one Campus's screenshot on another's slide."""
    field_map = global_edge_field_map(placements=True)
    for placement in campus_in(field_map, KPHB)["placements"]:
        placement["name"] = placement["name"].replace("_kphb", "_kokapet")
    folders = global_edge_inputs(tmp_path, field_map=field_map)

    assert monthly_report.main(folders.argv()) == 0

    printed = capsys.readouterr().out
    assert f"{GLOBAL_EDGE}: skipped" in printed
    assert "both named 'blog_placement_kokapet'" in printed
    assert not produced(folders).exists()


# The spend cap, and what a failure at Decodo costs ---------------------------------
#
# Every penny this pipeline spends is spent in the fetch half, one Decodo request per
# Reported Keyword. The Placement Screenshots are taken off Yellow Slate's own site by
# the run's own browser and cost nothing, and the build half buys nothing at all, so a
# cap belongs here and nowhere else.


def two_clients(tmp_path):
    """Inputs for both Clients in one folder, so one run does them in turn.

    Global Edge School sorts first and has four Reported Keywords; Kairos follows with
    seven. Eleven paid requests in all, which is what the cap gets to interrupt.
    """
    make_inputs(tmp_path, blog_rankings=True)
    return global_edge_inputs(tmp_path, blog_rankings=True)


def test_the_fetch_half_always_says_what_it_spent(tmp_path, capsys):
    folders = make_inputs(tmp_path, blog_rankings=True)

    monthly_report.main(folders.argv() + ["--fetch"], buy=recorded_buy)

    assert (
        "Spent $0.01 of the $2.00 one run may spend, over 7 Decodo requests."
        in capsys.readouterr().out
    ), "the spend is stated whether or not the cap was anywhere near"


def test_the_run_stops_before_the_request_that_would_pass_the_cap(tmp_path, capsys):
    folders = two_clients(tmp_path)
    asked = []

    def buy(keyword, geo, folder):
        asked.append(keyword)
        return recorded_buy(keyword, geo, folder)

    # Room for five: Global Edge School's four keywords and one of Kairos's seven.
    monthly_report.main(
        folders.argv() + ["--fetch"], buy=buy, cap=5 * PRICE_PER_REQUEST
    )

    assert len(asked) == 5, "it stopped rather than buying the other six"
    printed = capsys.readouterr().out
    assert "Stopped: this run has spent $0.01 of the $0.01 one run may spend" in printed
    assert "over 5 Decodo requests, so it did not make the next one." in printed
    assert "Finished: Global Edge School." in printed
    assert "Stopped part way through: Kairos International School." in printed
    assert "Not started: none." in printed


def test_the_clients_the_cap_never_reached_are_named(tmp_path, capsys):
    folders = two_clients(tmp_path)

    monthly_report.main(
        folders.argv() + ["--fetch"], buy=recorded_buy, cap=2 * PRICE_PER_REQUEST
    )

    printed = capsys.readouterr().out
    assert "Finished: none." in printed
    assert "Stopped part way through: Global Edge School." in printed
    assert "Not started: Kairos International School." in printed


def test_requests_that_fail_still_count_towards_the_cap(tmp_path, capsys):
    folders = two_clients(tmp_path)
    asked = []

    def buy(keyword, geo, folder):
        asked.append(keyword)
        raise DecodoProblem("Decodo refused the search")

    monthly_report.main(
        folders.argv() + ["--fetch"], buy=buy, cap=3 * PRICE_PER_REQUEST
    )

    assert len(asked) == 3, (
        "a provider that fails every time is exactly what the cap is for, so a failed "
        "request has to count: one that did not would loop for ever inside any cap"
    )
    assert "Stopped: this run has spent" in capsys.readouterr().out


def test_the_screenshots_bought_before_the_cap_are_kept(tmp_path, capsys):
    folders = two_clients(tmp_path)
    crops_path = tmp_path / "crops.json"

    monthly_report.main(
        folders.argv() + ["--fetch", "--crops", str(crops_path)],
        buy=recorded_buy,
        cap=4 * PRICE_PER_REQUEST,
    )

    body = json.loads(crops_path.read_text(encoding="utf-8"))
    assert len(body["screenshots"]) == 4, "what was paid for is not thrown away"
    assert {entry["client"] for entry in body["screenshots"]} == {GLOBAL_EDGE_SLUG}
    assert all(Path(entry["image"]).exists() for entry in body["screenshots"])
    assert "4 Ranking Screenshots already bought are kept" in capsys.readouterr().out


def test_a_capped_run_still_produces_a_deck_for_every_client(tmp_path, capsys):
    folders = two_clients(tmp_path)
    crops_path = tmp_path / "crops.json"
    monthly_report.main(
        folders.argv() + ["--fetch", "--crops", str(crops_path)],
        buy=recorded_buy,
        cap=2 * PRICE_PER_REQUEST,
    )
    capsys.readouterr()

    assert monthly_report.main(folders.argv() + ["--crops", str(crops_path)]) == 0

    assert folders.produced_deck(slug=GLOBAL_EDGE_SLUG).exists()
    assert folders.produced_deck(slug=SLUG).exists(), (
        "the cap costs a Client its pictures and a flag, never its Monthly Report"
    )
    assert "flagged" in capsys.readouterr().out


def test_a_decodo_failure_costs_one_keyword_and_not_the_run(tmp_path, capsys):
    folders = make_inputs(tmp_path, blog_rankings=True)
    crops_path = tmp_path / "crops.json"
    refused = seed_keywords()[2]

    def buy(keyword, geo, folder):
        if keyword == refused:
            raise DecodoProblem("Decodo refused the search")
        return recorded_buy(keyword, geo, folder)

    code = monthly_report.main(
        folders.argv() + ["--fetch", "--crops", str(crops_path)], buy=buy
    )

    assert code == 0, "the run finishes"
    printed = capsys.readouterr().out
    assert f"no screenshot for {refused!r}, DecodoProblem" in printed
    assert "6 Ranking Screenshots waiting to be cropped" in printed
    body = json.loads(crops_path.read_text(encoding="utf-8"))
    # Absent from the crops file is how the build half comes to flag that deck: there
    # is nothing to crop for that keyword, so the slide keeps the seed's picture and
    # says so.
    assert refused not in [entry["keyword"] for entry in body["screenshots"]]


def test_a_screenshot_that_cannot_be_read_flags_the_report(tmp_path, capsys):
    folders = make_inputs(tmp_path, blog_rankings=True)
    crops_path = write_crops(tmp_path / "crops.json", tmp_path / "shots")
    body = json.loads(crops_path.read_text(encoding="utf-8"))
    missing = Path(body["screenshots"][0]["image"])
    missing.unlink()

    assert monthly_report.main(folders.argv() + ["--crops", str(crops_path)]) == 0

    printed = capsys.readouterr().out
    assert "unusable" in printed, (
        "a download that left nothing readable is said, not left as the seed's picture"
    )
    assert folders.produced_deck().exists()


# The whole run: every Client in one command, the PDF a person sends, and a redo of one.


def test_every_finished_deck_is_exported_to_the_pdf_a_person_sends(tmp_path):
    """ADR 0012: the deck is the working file and the PDF is what the Client gets."""
    folders = make_inputs(tmp_path)

    monthly_report.main(folders.argv())

    assert folders.produced_deck().with_suffix(".pdf").exists(), (
        "a deck with no PDF beside it is not something anybody can send"
    )


def test_a_deck_that_could_not_be_exported_is_flagged_and_kept(tmp_path, capsys):
    folders = make_inputs(tmp_path)

    def refuse(deck_path):
        raise RuntimeError("PowerPoint is not installed on this machine")

    assert monthly_report.main(folders.argv(), export=refuse) == 0

    printed = capsys.readouterr().out
    assert folders.produced_deck().exists(), "the deck is kept; only the PDF is missing"
    assert "could not be exported to PDF" in printed
    assert "PowerPoint is not installed on this machine" in printed
    assert "0 done, 1 flagged" in printed, (
        "a run that produced the deck but no PDF is flagged, not silently left alone"
    )


def test_an_export_that_writes_no_pdf_is_flagged_rather_than_believed(tmp_path, capsys):
    """A PDF left over from an earlier build is not proof this build exported one."""
    folders = make_inputs(tmp_path)
    stale = folders.produced_deck().with_suffix(".pdf")
    stale.parent.mkdir(parents=True, exist_ok=True)
    stale.write_bytes(b"%PDF-1.4 last build's")
    os.utime(stale, (0, 0))

    monthly_report.main(folders.argv(), export=lambda deck_path: None)

    printed = capsys.readouterr().out
    assert "no PDF of it appeared beside it" in printed
    assert "1 flagged" in printed


def test_a_client_that_already_has_this_months_report_is_left_alone(tmp_path, capsys):
    """Run the same command twice and the second run does not rebuild what is done."""
    folders = make_inputs(tmp_path)
    monthly_report.main(folders.argv())
    capsys.readouterr()
    deck = folders.produced_deck()
    os.utime(deck, (0, 0))

    monthly_report.main(folders.argv())

    printed = capsys.readouterr().out
    assert deck.stat().st_mtime == 0, "the deck already there was not written over"
    assert f"{CLIENT}: left alone" in printed
    assert "already at" in printed and str(deck) in printed
    assert "1 Client in, 0 done, 0 flagged, 0 skipped, 1 already done" in printed


def test_redoing_one_client_leaves_the_other_decks_untouched(tmp_path, capsys):
    """The path for a deck that failed review: redo that Client and nothing else."""
    folders = make_inputs(tmp_path)
    global_edge_inputs(tmp_path)
    monthly_report.main(folders.argv())
    capsys.readouterr()
    redone = folders.produced_deck()
    others = folders.produced_deck(slug=GLOBAL_EDGE_SLUG)
    for deck in (redone, others):
        os.utime(deck, (0, 0))

    monthly_report.main(folders.argv(client=SLUG))

    printed = capsys.readouterr().out
    assert redone.stat().st_mtime > 0, "the Client named is built again"
    assert others.stat().st_mtime == 0, "and no other Client's deck is touched"
    assert GLOBAL_EDGE not in printed
    assert "1 Client in, 1 done" in printed


def test_the_summary_ends_with_the_totals_and_what_the_month_spent(tmp_path, capsys):
    """The half that spends is not the half that prints, so the number is written down."""
    folders = make_inputs(tmp_path, blog_rankings=True)
    monthly_report.main(folders.argv() + ["--fetch"], buy=recorded_buy)
    capsys.readouterr()

    monthly_report.main(folders.argv())

    lines = capsys.readouterr().out.strip().split("\n")
    assert "1 Client in" in lines[-2]
    assert lines[-1] == "Spent $0.01 at Decodo this month, over 7 Decodo requests."


def test_a_build_with_no_fetch_behind_it_says_no_spend_is_recorded(tmp_path, capsys):
    folders = make_inputs(tmp_path)

    monthly_report.main(folders.argv())

    assert "No Decodo spend is recorded for this month" in capsys.readouterr().out, (
        "silence would read as a month that cost nothing"
    )


def another_client(tmp_path, slug, client, **kwargs):
    """One more Client in the same folder of inputs, built from the same seed deck.

    Its field map is the Kairos one under the other Client's name, with the Blog
    Ranking and Placement slides dropped, so a test about a run of several Clients
    stays a test about the run.
    """
    field_map = read_field_map()
    for campus in field_map["campuses"]:
        campus.pop("blog_rankings", None)
        campus.pop("placements", None)
    field_map["client"] = client
    return make_inputs(
        tmp_path, slug=slug, client=client, field_map_json=field_map, **kwargs
    )


def test_the_run_log_says_what_broke_and_what_to_do_about_it(tmp_path):
    """The log is read for news: what came out is in the output folder already."""
    folders = make_inputs(tmp_path)
    another_client(tmp_path, "sunrise-school", "Sunrise School", master_report=False)

    monthly_report.main(folders.argv())

    row = folders.run_log.read_text(encoding="utf-8").strip().split("\n")[-1]
    assert row.startswith(f"| {date.today().isoformat()} | 2 | 1 | 0 | 1 |")
    assert "Sunrise School: no Master Report" in row
    assert "redo it with --client sunrise-school" in row
    assert "Screenshots" not in row, "the output folder already says how many were placed"


def test_the_run_log_says_when_a_deck_came_out_with_no_pdf(tmp_path):
    folders = make_inputs(tmp_path)

    def refuse(deck_path):
        raise RuntimeError("PowerPoint said no")

    monthly_report.main(folders.argv(), export=refuse)

    row = folders.run_log.read_text(encoding="utf-8").strip().split("\n")[-1]
    assert "no PDF to send" in row and "PowerPoint" in row


def test_a_run_where_nothing_broke_says_so_in_the_log(tmp_path):
    folders = make_inputs(tmp_path)

    monthly_report.main(folders.argv())

    row = folders.run_log.read_text(encoding="utf-8").strip().split("\n")[-1]
    assert "nothing broke" in row


def test_one_run_over_several_clients_says_what_happened_to_each(tmp_path, capsys):
    """Five Clients, five outcomes, one command: the run a person actually types."""
    folders = make_inputs(tmp_path)
    another_client(tmp_path, "sunrise-school", "Sunrise School", total_leads="")
    another_client(tmp_path, "harbour-school", "Harbour School", master_report=False)
    another_client(
        tmp_path,
        "fairview-school",
        "Fairview School",
        master_report_text=(
            "School ID,School Name,City,Total Leads,Qualified Leads,Total New Leads\n"
            "13941,Fairview School,Hyderabad,72,55,17\n"
        ),
    )
    another_client(tmp_path, "lakeview-school", "Lakeview School")
    another_client(tmp_path, "westwood-school", "Westwood School")
    done_already = folders.produced_deck(slug="westwood-school")
    done_already.parent.mkdir(parents=True, exist_ok=True)
    done_already.write_bytes(b"last night's deck")
    done_already.with_suffix(".pdf").write_bytes(b"%PDF-1.4 last night's")

    def export_all_but_lakeview(deck_path):
        if deck_path.stem == "lakeview-school":
            raise RuntimeError("PowerPoint said no")
        deck_path.with_suffix(".pdf").write_bytes(b"%PDF-1.4 stand-in")

    assert monthly_report.main(folders.argv(), export=export_all_but_lakeview) == 0

    printed = capsys.readouterr().out
    assert f"{CLIENT}: done, no flags" in printed
    assert "Sunrise School: flagged, total_leads is blank" in printed
    assert "Harbour School: skipped, no Master Report at" in printed
    assert "Fairview School: skipped," in printed and "has no Area column" in printed
    assert "Lakeview School: flagged," in printed
    assert "could not be exported to PDF" in printed
    assert "Westwood School: left alone" in printed
    assert (
        "6 Clients in, 1 done, 2 flagged, 2 skipped, 1 already done." in printed
    ), "the totals add up to the Clients that went in"
    assert done_already.read_bytes() == b"last night's deck"
    assert folders.produced_deck().with_suffix(".pdf").exists()
    assert not folders.produced_deck(slug="harbour-school").exists()

    row = folders.run_log.read_text(encoding="utf-8").strip().split("\n")[-1]
    assert row.startswith(f"| {date.today().isoformat()} | 6 | 1 | 2 | 2 |")
    assert "Harbour School: no Master Report at" in row
    assert "Fairview School:" in row and "redo it with --client fairview-school" in row
    assert "no PDF to send (Lakeview School)" in row


def test_a_deck_whose_pdf_never_appeared_is_not_called_done_next_run(tmp_path, capsys):
    """A Client with nothing to send is not finished, so the next run finishes it."""
    folders = make_inputs(tmp_path)

    def refuse(deck_path):
        raise RuntimeError("PowerPoint said no")

    monthly_report.main(folders.argv(), export=refuse)
    capsys.readouterr()
    deck = folders.produced_deck()
    os.utime(deck, (0, 0))

    monthly_report.main(folders.argv())

    printed = capsys.readouterr().out
    assert deck.stat().st_mtime > 0, "the Client is built again, not left unsendable"
    assert deck.with_suffix(".pdf").exists()
    assert "1 Client in, 1 done, 0 flagged, 0 skipped, 0 already done" in printed


def test_a_deck_corrected_by_hand_is_not_rebuilt_from_the_seed(tmp_path, capsys):
    """ADR 0012: a reviewer corrects a Flagged Report in PowerPoint and exports again.

    Between those two steps the deck is newer than the PDF beside it, which is the one
    state that must not read as a failed export: rebuilding from the seed would throw
    the correction away.
    """
    folders = make_inputs(tmp_path)
    monthly_report.main(folders.argv())
    capsys.readouterr()
    deck = folders.produced_deck()
    deck.write_bytes(b"corrected by hand")

    monthly_report.main(folders.argv())

    assert deck.read_bytes() == b"corrected by hand"
    assert f"{CLIENT}: left alone" in capsys.readouterr().out


# Who the Clients are -------------------------------------------------------------
#
# The seeds are the roster, not the field maps (issue 09). Until that was true a
# Client whose deck was on disk but whose field map had not been written yet was not
# skipped, it was unseen: the only list of Clients this repo had was the field maps
# themselves, so there was nothing for one to be missing from.


def test_a_client_with_a_seed_but_no_field_map_is_skipped_and_named(tmp_path, capsys):
    folders = make_inputs(tmp_path, field_map=False)

    assert monthly_report.main(folders.argv()) == 0

    printed = capsys.readouterr().out
    assert f"{SLUG}: skipped" in printed and "no field map" in printed
    assert not folders.produced_deck().exists()
    assert "1 Client in, 0 done, 0 flagged, 1 skipped" in printed


def test_a_field_map_saying_its_deck_needs_a_person_is_skipped_and_named(
    tmp_path, capsys
):
    """Three of the real forty-five decks are like this (issue 09).

    A map that says why beats a map that guesses: a guess repeats itself every month
    and nothing downstream can catch it (ADR 0011).
    """
    folders = make_inputs(
        tmp_path,
        field_map_json={
            "client": CLIENT,
            "needs_a_person": "its three Campus Blocks name two different schools",
        },
    )

    assert monthly_report.main(folders.argv()) == 0

    printed = capsys.readouterr().out
    assert f"{CLIENT}: skipped, its field map says this deck needs a person" in printed
    assert "name two different schools" in printed
    assert not folders.produced_deck().exists()
    assert "0 done, 0 flagged, 1 skipped" in printed


def test_a_powerpoint_lock_file_in_the_seeds_folder_is_not_a_client(tmp_path, capsys):
    """`~$...pptx` is what PowerPoint leaves beside a deck somebody has open.

    The seeds folder holds real Monthly Reports and people do open them, so without
    this every run while one is open would name an invented Client in its summary.
    """
    folders = make_inputs(tmp_path)
    (folders.seeds / f"~${SLUG}.pptx").write_bytes(b"a lock file")

    assert monthly_report.main(folders.argv()) == 0

    printed = capsys.readouterr().out
    assert "~$" not in printed
    assert "1 Client in" in printed


def test_naming_one_client_whose_field_map_is_missing_is_an_error(tmp_path, capsys):
    """A bulk run names a skipped Client and carries on; `--client X` has nothing else
    to do, so the skip is the whole result and the exit code has to say so."""
    folders = make_inputs(tmp_path, field_map=False)

    assert monthly_report.main(folders.argv(client=SLUG)) == 2

    printed = capsys.readouterr().out
    assert f"{SLUG}: skipped" in printed and "no field map" in printed


def test_a_crop_joins_its_two_bands_and_leaves_the_page_between_them_out():
    """The delivered crops are the search box with the results joined underneath.

    A single rectangle from the logo down to a mention below a long AI Overview is a
    picture many times taller than the slide's box (ADR 0024). Cutting the head off
    the body keeps the search box in frame and the picture the shape of its box.
    """
    from PIL import Image

    from tools import crops

    page = Image.new("RGB", (400, 1000), "white")
    page.paste(Image.new("RGB", (400, 100), "red"), (0, 0))
    page.paste(Image.new("RGB", (400, 100), "blue"), (0, 800))
    bytes_in = io.BytesIO()
    page.save(bytes_in, format="PNG")

    crop = crops.Crop(
        image=Path("a.png"),
        keyword="a keyword",
        label="AI Overview",
        left=0.0,
        right=1.0,
        head_top=0.0,
        head_bottom=0.1,
        body_top=0.8,
        body_bottom=0.9,
        search_box_arrow=0.25,
        mention_arrow=0.75,
    )

    with Image.open(io.BytesIO(crops.cut(bytes_in.getvalue(), crop))) as joined:
        assert joined.size == (400, 200), "the two bands, one above the other"
        assert joined.getpixel((200, 50)) == (255, 0, 0), "the head on top"
        assert joined.getpixel((200, 150)) == (0, 0, 255), "the body straight under it"


def test_a_body_band_above_the_head_is_refused():
    """Two bands that overlap would show the same strip of the page twice."""
    from tools import crops

    crop = crops.Crop(
        image=Path("a.png"),
        keyword="a keyword",
        label="AI Overview",
        left=0.0,
        right=1.0,
        head_top=0.0,
        head_bottom=0.3,
        body_top=0.1,
        body_bottom=0.5,
        search_box_arrow=0.25,
        mention_arrow=0.75,
    )

    with pytest.raises(crops.CropsProblem) as refused:
        crops.check(crop)

    assert "same strip twice" in str(refused.value)


def test_the_month_being_reported_is_written_into_the_leads_table(tmp_path):
    """No field map points at the Month cell, so nothing else would ever write it.

    A November report built from October's deck went out headed "september", because
    the run replaced the Lead figures and left every other cell as the seed had it.
    The cell is found by the heading above it, the way every other figure in a deck is
    anchored (ADR 0011).
    """
    from pptx import Presentation

    folders = make_inputs(tmp_path)
    seed = folders.seeds / f"{SLUG}.pptx"
    deck = Presentation(seed)
    field = next(
        one
        for campus in json.loads(
            (folders.field_maps / f"{SLUG}.json").read_text(encoding="utf-8")
        )["campuses"]
        for one in campus.get("fields", [])
        if "table_cell" in one
    )
    for shape in deck.slides[field["slide"] - 1].shapes:
        if shape.shape_id == field["shape_id"]:
            heading = shape.table.rows[0].cells[0]
            heading.text_frame.paragraphs[0].runs[0].text = "Month"
    deck.save(seed)

    build(tmp_path, folders)

    assert month_cells_in(folders.produced_deck()) == ["november"], (
        "the month the run was asked for, not the seed's"
    )


def test_a_leads_table_with_no_month_heading_is_left_alone(tmp_path):
    """Only two of the thirty-five decks on disk have that cell at all."""
    folders = make_inputs(tmp_path)

    build(tmp_path, folders)

    assert month_cells_in(folders.produced_deck()) == []
    assert leads_table_in(folders.produced_deck()) == [
        ["S.No", "School Name", "No:of Leads"],
        ["1", "Kairos International School", "72"],
    ], "the row is this month's figures and nothing else has moved"


def test_the_fetch_half_checks_every_keyword_and_writes_the_rows_once(tmp_path, capsys):
    """The Keyword Check rides along: one parsed search per keyword, one append."""
    from tests.test_keyword_check import FakeSheet

    folders = make_inputs(tmp_path, blog_rankings=True)
    sheet = FakeSheet()
    checked = []

    def check(keyword, geo):
        checked.append((keyword, geo))
        # Not a blog, so every keyword still needs a revision (ADR 0027).
        return {"organic": [{"pos": 1, "url": "https://yellowslate.com/schools/x"}]}

    monthly_report.main(
        folders.argv() + ["--fetch"],
        buy=recorded_buy,
        check=check,
        open_sheet=lambda: sheet,
    )

    printed = capsys.readouterr().out
    assert len(checked) == 7, "one parsed search per Reported Keyword"
    assert {geo for _, geo in checked} == {"Hyderabad,Telangana,India"}
    (tab,) = sheet.tabs
    (rows,) = tab.appends
    assert rows[0][0] == "Checked on" and len(rows) == 8, "header and seven rows"
    assert {row[1] for row in rows[1:]} == {CLIENT}
    assert {row[2] for row in rows[1:]} == {CAMPUS}
    assert {row[4] for row in rows[1:]} == {"Hyderabad,Telangana,India"}
    assert "Keyword Check: 7 keywords checked, 7 need a revision" in printed
    assert "14 Decodo requests" in printed, "both kinds of request count towards the cap"


def test_a_fetch_without_the_sheet_set_up_buys_no_parsed_search(tmp_path, capsys):
    from sheets.keyword_check import SheetSetupMissing

    folders = make_inputs(tmp_path, blog_rankings=True)

    def no_sheet():
        raise SheetSetupMissing("KEYWORD_CHECK_SHEET_ID not set in .env")

    def check(keyword, geo):
        raise AssertionError("a parsed search was bought with nowhere to save it")

    monthly_report.main(
        folders.argv() + ["--fetch"], buy=recorded_buy, check=check, open_sheet=no_sheet
    )

    printed = capsys.readouterr().out
    assert (
        "The Keyword Check Sheet was not written: KEYWORD_CHECK_SHEET_ID not set in .env"
        in printed
    )
    assert "7 Ranking Screenshots waiting to be cropped" in printed


def test_a_keyword_whose_parsed_search_fails_is_one_line_not_a_failed_fetch(
    tmp_path, capsys, monkeypatch
):
    from tests.test_keyword_check import FakeSheet

    monkeypatch.setattr(monthly_report.time, "sleep", lambda _seconds: None)

    folders = make_inputs(tmp_path, blog_rankings=True)
    sheet = FakeSheet()
    failing = "Kairos International School admission"

    def check(keyword, geo):
        if keyword == failing:
            raise DecodoProblem("limited")
        return {}

    monthly_report.main(
        folders.argv() + ["--fetch"],
        buy=recorded_buy,
        check=check,
        open_sheet=lambda: sheet,
    )

    printed = capsys.readouterr().out
    assert f"no Keyword Check for {failing!r}" in printed
    assert len(sheet.tabs[0].appends[0]) == 7, "header and the six that were checked"
