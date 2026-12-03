"""Seam two: the checking step. Hand it a broken deck, assert it complains correctly."""

import pytest

from tests.conftest import (
    CLIENT,
    MONTH,
    REAL_EXPORT,
    SEED_DECK,
    add_picture,
    craft_deck,
    craft_placement_deck,
    craft_ranking_deck,
    drop_arrow,
    drop_picture,
    lead_field_map,
    placements_in,
    rankings_in,
    read_field_map,
    relabel_ranking,
    write_label,
    write_master_report,
)
from tools import verify

THIS_MONTH = {"total_leads": "72", "qualified_leads": "55", "new_leads": "17"}


def export(tmp_path, **numbers):
    path = tmp_path / "master-report.csv"
    write_master_report(path, **{**THIS_MONTH, **numbers})
    return path


def flags_for(deck_path, export_path):
    return verify.check(deck_path, SEED_DECK, lead_field_map(), export_path)


def test_a_correct_deck_raises_no_flags(tmp_path):
    deck_path = craft_deck(tmp_path, THIS_MONTH)

    assert flags_for(deck_path, export(tmp_path)) == []


def test_a_field_still_holding_the_seeds_value_is_flagged(tmp_path):
    deck_path = craft_deck(tmp_path, THIS_MONTH, skip=("total_leads",))

    flags = flags_for(deck_path, export(tmp_path))

    assert len(flags) == 1
    assert "total_leads" in flags[0]
    assert "still holds the seed's value" in flags[0]
    assert "61" in flags[0]


@pytest.mark.parametrize(
    "bad, complaint",
    [("", "blank"), ("-4", "negative"), ("n/a", "not a number")],
)
def test_a_number_that_is_blank_negative_or_not_a_number_is_flagged(
    tmp_path, bad, complaint
):
    deck_path = craft_deck(tmp_path, {**THIS_MONTH, "total_leads": bad})

    flags = flags_for(deck_path, export(tmp_path, total_leads=bad))

    assert any("total_leads" in flag and complaint in flag for flag in flags)


def test_a_number_that_does_not_match_this_months_master_report_is_flagged(tmp_path):
    deck_path = craft_deck(tmp_path, {**THIS_MONTH, "new_leads": "99"})

    flags = flags_for(deck_path, export(tmp_path))

    assert len(flags) == 1
    assert "new_leads" in flags[0]
    assert "99" in flags[0] and "17" in flags[0]


def test_a_reworded_label_beside_a_mapped_field_is_flagged(tmp_path):
    deck_path = craft_deck(tmp_path, THIS_MONTH)
    write_label(deck_path, "Leads this month")

    flags = flags_for(deck_path, export(tmp_path))

    assert any("label" in flag and "Leads this month" in flag for flag in flags)


def test_a_label_recorded_against_a_text_box_is_reported_not_raised(tmp_path):
    field_map = read_field_map()
    sentence = field_map["campuses"][0]["fields"][1]
    sentence["label"] = "Leads"
    sentence["label_cell"] = {"row": 0, "column": 0}
    deck_path = craft_deck(tmp_path, THIS_MONTH)

    flags = verify.check(deck_path, SEED_DECK, field_map, export(tmp_path))

    assert any("is not a table" in flag for flag in flags)


def test_a_label_with_no_label_cell_is_reported_not_raised(tmp_path):
    field_map = read_field_map()
    field_map["campuses"][0]["fields"][1]["label"] = "Leads"
    deck_path = craft_deck(tmp_path, THIS_MONTH)

    flags = verify.check(deck_path, SEED_DECK, field_map, export(tmp_path))

    assert any("no label_cell" in flag for flag in flags)


def test_a_template_using_one_placeholder_twice_is_reported_not_raised(tmp_path):
    field_map = read_field_map()
    field_map["campuses"][0]["fields"][1]["template"] = (
        "We have {new_leads} Qualified Lead and {new_leads} New Leads"
    )
    deck_path = craft_deck(tmp_path, THIS_MONTH)

    flags = verify.check(deck_path, SEED_DECK, field_map, export(tmp_path))

    assert any("same placeholder twice" in flag for flag in flags)


def test_an_export_with_columns_but_no_rows_says_so(tmp_path):
    deck_path = craft_deck(tmp_path, THIS_MONTH)
    empty = tmp_path / "empty.csv"
    header = REAL_EXPORT.read_text(encoding="utf-8-sig").splitlines()[0]
    empty.write_text(header + "\n", encoding="utf-8")

    # The Blog Ranking slides are left out so this stays a test about the export: the
    # slides are checked now even when the numbers cannot be read, and would add seven.
    flags = verify.check(deck_path, SEED_DECK, lead_field_map(), empty)

    assert flags == ["empty.csv has its columns but no rows"]


# --- The Blog Ranking slides -------------------------------------------------


def ranking_flags(deck_path, tmp_path):
    """Only the complaints about Blog Ranking slides, not about Lead numbers."""
    flags = verify.check(deck_path, SEED_DECK, read_field_map(), export(tmp_path))
    return [
        flag
        for flag in flags
        if "Ranking" in flag or "arrows" in flag or "Blog Ranking" in flag
    ]


def test_a_correctly_built_blog_ranking_slide_raises_no_ranking_flags(tmp_path):
    deck_path = craft_ranking_deck(tmp_path)

    assert ranking_flags(deck_path, tmp_path) == []


def test_a_ranking_screenshot_left_as_the_seeds_is_flagged(tmp_path):
    deck_path = craft_ranking_deck(tmp_path, skip=("blog_ranking_reviews",))

    flags = ranking_flags(deck_path, tmp_path)

    assert len(flags) == 1
    assert "blog_ranking_reviews" in flags[0]
    assert "still the one from the seed" in flags[0]


def test_a_blog_ranking_slide_with_only_one_arrow_is_flagged(tmp_path):
    """A crop that worked while the arrows were lost would otherwise look finished."""
    deck_path = craft_ranking_deck(tmp_path)
    drop_arrow(deck_path, rankings_in()[0])

    flags = ranking_flags(deck_path, tmp_path)

    assert any("1 arrows, not the two" in flag for flag in flags)


def test_a_blog_ranking_slide_with_a_second_picture_is_flagged(tmp_path):
    deck_path = craft_ranking_deck(tmp_path)
    add_picture(deck_path, rankings_in()[0])

    flags = ranking_flags(deck_path, tmp_path)

    assert any("2 pictures" in flag and "exactly one" in flag for flag in flags)


@pytest.mark.parametrize("label", ["Top 1", "Top", "4", "#3"])
def test_a_blog_ranking_written_as_a_position_is_flagged(tmp_path, label):
    """No delivered slide carries a position. The deck says where, not how high."""
    deck_path = craft_ranking_deck(tmp_path)
    relabel_ranking(deck_path, rankings_in()[0], label)

    flags = ranking_flags(deck_path, tmp_path)

    assert any(repr(label) in flag and "which is not" in flag for flag in flags)


def test_the_seeds_own_labels_do_not_pass_the_check(tmp_path):
    """The Kairos seed says "(Top)" on one slide and "After school website" on two.

    The run rewrites all of them, so this is what a deck looks like when it did not.
    """
    deck_path = craft_deck(tmp_path, {"total_leads": "72", "qualified_leads": "55",
                                      "new_leads": "17"}, name="seedlabels.pptx")

    flags = ranking_flags(deck_path, tmp_path)

    assert any("'Top'" in flag for flag in flags)
    assert sum("still the one from the seed" in flag for flag in flags) == 7


# --- The Placement slides ----------------------------------------------------


def placement_flags(deck_path, tmp_path):
    """Only the complaints about Placement slides."""
    flags = verify.check(deck_path, SEED_DECK, read_field_map(), export(tmp_path))
    return [flag for flag in flags if "Placement" in flag]


def test_a_correctly_built_placement_slide_raises_no_placement_flags(tmp_path):
    deck_path = craft_placement_deck(tmp_path)

    assert placement_flags(deck_path, tmp_path) == []


def test_a_placement_screenshot_left_as_the_seeds_is_flagged(tmp_path):
    deck_path = craft_placement_deck(tmp_path, skip=("search_placement_hyderabad",))

    flags = placement_flags(deck_path, tmp_path)

    assert len(flags) == 1
    assert "search_placement_hyderabad" in flags[0]
    assert "still the one from the seed" in flags[0]


def test_a_placement_slide_with_no_placement_screenshot_is_flagged(tmp_path):
    deck_path = craft_placement_deck(tmp_path)
    drop_picture(deck_path, placements_in()[0])

    flags = placement_flags(deck_path, tmp_path)

    assert any("has no shape" in flag for flag in flags)


def test_the_seeds_own_placement_slides_do_not_pass_the_check(tmp_path):
    """What a deck looks like when the run never reached Yellow Slate at all."""
    deck_path = craft_deck(tmp_path, THIS_MONTH, name="seedplacements.pptx")

    flags = placement_flags(deck_path, tmp_path)

    assert sum("still the one from the seed" in flag for flag in flags) == 3
