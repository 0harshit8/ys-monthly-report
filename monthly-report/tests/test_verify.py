"""Seam two: the checking step. Hand it a broken deck, assert it complains correctly."""

import pytest

from tests.conftest import (
    CLIENT,
    MONTH,
    REAL_EXPORT,
    SEED_DECK,
    craft_deck,
    read_field_map,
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
    return verify.check(deck_path, SEED_DECK, read_field_map(), export_path)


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

    flags = verify.check(deck_path, SEED_DECK, read_field_map(), empty)

    assert flags == ["empty.csv has its columns but no rows"]
