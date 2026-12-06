"""Seam one: the whole run. Point it at a folder of inputs, assert on what comes out."""

import json
import shutil
from pathlib import Path
from datetime import date

from tests.conftest import (
    CLIENT,
    KAIROS_SLUG,
    MONTH,
    REAL_EXPORT,
    RECORDED_SCREENSHOT,
    REPO,
    SLUG,
    arrows_in,
    cell_text,
    digest,
    layout_of,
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
    seed_placement_urls,
    slide_count,
    total_leads_in,
    write_crops,
    CAMPUS,
    SECOND_CAMPUS,
    SECOND_SLUG,
    SEED_SLIDES,
    two_campus_field_map,
    two_campus_inputs,
)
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


def test_nothing_in_the_run_can_reach_the_network_at_all():
    """No network client exists yet, so no test can contact one by accident."""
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
        assert forbidden not in sources, f"the run reaches for {forbidden}"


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

    assert build(tmp_path, folders, box=(0.0, 0.0, 1.4, 0.5)) == 0

    printed = capsys.readouterr().out
    assert "unusable" in printed and "outside the picture" in printed
    assert "0 Ranking Screenshots placed" in printed


def test_a_crop_that_cuts_off_the_google_logo_is_refused(tmp_path, capsys):
    """Every hand-made crop starts at the page's top-left corner."""
    folders = make_inputs(tmp_path, blog_rankings=True)

    build(tmp_path, folders, box=(0.10, 0.0, 1.0, 0.5))

    assert "top-left corner" in capsys.readouterr().out


def test_the_produced_deck_keeps_the_seeds_layout_apart_from_the_arrows(tmp_path):
    folders = make_inputs(tmp_path, blog_rankings=True)

    build(tmp_path, folders)

    moved = {
        shape_id
        for ranking in rankings_in()
        for shape_id in ranking["arrow_shape_ids"]
    }
    before = layout_of(folders.seeds / f"{SLUG}.pptx")
    after = layout_of(folders.produced_deck())
    assert before[:2] == after[:2], "the slide size"
    for seed_slide, made_slide in zip(before[2], after[2]):
        assert [s for s in seed_slide if s[0] not in moved] == [
            s for s in made_slide if s[0] not in moved
        ]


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
            crop={"left": 0.0, "top": 0.0, "right": 1.0, "bottom": 0.45},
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

    assert [url for url, _ in take.asked] == seed_placement_urls(), (
        "the Placement URL is read out of the seed Monthly Report"
    )
    assert {slug for _, slug in take.asked} == {KAIROS_SLUG}, (
        "the Campus is asked for by its slug, never by its name on the page"
    )
    assert "3 Placement Screenshots taken" in capsys.readouterr().out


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


# --- A Client with several Campuses ------------------------------------------
#
# One Monthly Report whose structure repeats once per Campus. The seed decides how
# many Campus Blocks there are and how many Placement slides sit inside each; the run
# adds and removes nothing. Every test here uses a deck built out of the genuine
# October report, with its Campus Block, Blog Ranking slides and Placement slides
# twice over, and an export carrying a different row per Campus.


def test_each_campus_block_is_filled_from_its_own_row_of_the_master_report(tmp_path):
    """The numbers differ per Campus on purpose: a mix-up shows up as a wrong figure."""
    folders = two_campus_inputs(
        tmp_path,
        first={"total_leads": 72, "qualified_leads": 55, "new_leads": 17},
        second={"total_leads": 50, "qualified_leads": 31, "new_leads": 9},
    )

    assert monthly_report.main(folders.argv()) == 0

    deck = folders.produced_deck()
    assert total_leads_in(deck) == "72"
    assert lead_sentence_in(deck) == "We have 55 Qualified Lead and 17 New Leads"
    assert total_leads_in(deck, slide_number=3 + SEED_SLIDES) == "50"
    assert (
        lead_sentence_in(deck, slide_number=3 + SEED_SLIDES)
        == "We have 31 Qualified Lead and 9 New Leads"
    )


def test_a_deck_with_two_campus_blocks_comes_out_with_exactly_the_slides_it_went_in_with(
    tmp_path,
):
    folders = two_campus_inputs(tmp_path)
    seed = folders.seeds / f"{SLUG}.pptx"

    assert monthly_report.main(folders.argv()) == 0

    assert layout_of(folders.produced_deck()) == layout_of(seed)


def test_every_placement_slide_in_both_campus_blocks_gets_its_own_campuss_picture(
    tmp_path, capsys
):
    field_map = two_campus_field_map(placements=True)
    folders = two_campus_inputs(tmp_path, field_map=field_map)
    seeded = placement_pictures_in(folders.seeds / f"{SLUG}.pptx", field_map)

    take = take_placements(folders)
    assert monthly_report.main(folders.argv()) == 0

    assert {slug for _, slug in take.asked} == {KAIROS_SLUG, SECOND_SLUG}, (
        "each Campus is asked for by its own slug"
    )
    produced = placement_pictures_in(folders.produced_deck(), field_map)
    assert len(produced) == 6, "three Placement slides in each of the two Campus Blocks"
    assert slide_count(folders.produced_deck()) == slide_count(folders.seeds / f"{SLUG}.pptx")
    for name, image in produced.items():
        assert image != seeded[name], f"{name} still shows the seed's picture"
    assert "6 Placement Screenshots placed" in capsys.readouterr().out


def test_a_campus_the_master_report_has_no_row_for_is_flagged_and_filled_with_nothing(
    tmp_path, capsys
):
    """The other Campus is still reported. Nothing is borrowed from the row that exists."""
    folders = two_campus_inputs(
        tmp_path, rows=[{"campus": CAMPUS, "total_leads": 72}]
    )

    assert monthly_report.main(folders.argv()) == 0

    printed = capsys.readouterr().out
    assert "flagged" in printed
    assert f"{SECOND_CAMPUS}: " in printed and f"has no row for {CLIENT}" in printed
    deck = folders.produced_deck()
    assert deck.exists(), "a Flagged Report is kept, not deleted"
    assert total_leads_in(deck) == "72"
    assert total_leads_in(deck, slide_number=3 + SEED_SLIDES) == "61", (
        "the Campus with no row keeps the seed's number rather than another Campus's"
    )


def test_a_campus_the_deck_has_no_block_for_is_named_in_the_summary_and_adds_no_slide(
    tmp_path, capsys
):
    folders = two_campus_inputs(
        tmp_path,
        rows=[
            {"campus": CAMPUS, "total_leads": 72},
            {"campus": SECOND_CAMPUS, "total_leads": 50},
            {"campus": "Kompally", "total_leads": 31},
        ],
    )
    seed = folders.seeds / f"{SLUG}.pptx"

    assert monthly_report.main(folders.argv()) == 0

    printed = capsys.readouterr().out
    assert f"{CLIENT}: done, no flags" in printed
    assert "the Master Report also has Kompally" in printed
    assert layout_of(folders.produced_deck()) == layout_of(seed), (
        "a Campus the deck has no block for adds no slide"
    )


def test_two_campuses_sharing_one_slide_name_skips_that_client(tmp_path, capsys):
    """Rather than quietly putting one Campus's screenshot on another's slide."""
    field_map = two_campus_field_map(placements=True)
    for placement in field_map["campuses"][1]["placements"]:
        placement["name"] = placement["name"].removesuffix("_gachibowli")
    folders = two_campus_inputs(tmp_path, field_map=field_map)

    assert monthly_report.main(folders.argv()) == 0

    printed = capsys.readouterr().out
    assert f"{CLIENT}: skipped" in printed
    assert "both named 'blog_placement'" in printed
    assert not folders.produced_deck().exists()


def test_each_campus_blocks_blog_ranking_slides_get_their_own_decided_crops(
    tmp_path, capsys
):
    """The one place a mix-up between two Campuses of one Client could still happen.

    The crops file is keyed by Client and slide name, not by Campus, so the second
    Campus Block's slides are given the other label here: each Campus Block has to
    come out reading the label its own entry decided.
    """
    field_map = two_campus_field_map(blog_rankings=True)
    folders = two_campus_inputs(tmp_path, field_map=field_map)
    seed = folders.seeds / f"{SLUG}.pptx"
    crops_path = write_crops(
        tmp_path / "crops.json",
        tmp_path / "shots",
        field_map=field_map,
        seed_deck=seed,
    )
    second = {one["name"] for one in field_map["campuses"][1]["blog_rankings"]}
    body = json.loads(crops_path.read_text(encoding="utf-8"))
    for entry in body["screenshots"]:
        if entry["ranking"] in second:
            entry["label"] = "After School's Website"
    crops_path.write_text(json.dumps(body), encoding="utf-8")

    assert monthly_report.main(folders.argv() + ["--crops", str(crops_path)]) == 0

    deck = folders.produced_deck()
    rankings = rankings_in(field_map)
    assert len(rankings) == 14, "seven Blog Ranking slides in each of the two blocks"
    for ranking in rankings:
        expected = (
            "After School's Website" if ranking["name"] in second else "AI Overview"
        )
        assert f"( {expected} )" in ranking_text_in(deck, ranking), (
            f"{ranking['name']} reads another Campus Block's label"
        )
    assert slide_count(deck) == slide_count(seed), "no slide was added or removed"
    assert "14 Ranking Screenshots placed" in capsys.readouterr().out
