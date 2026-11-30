"""Seam one: the whole run. Point it at a folder of inputs, assert on what comes out."""

import shutil
from datetime import date

from tests.conftest import (
    CLIENT,
    REAL_EXPORT,
    REPO,
    SLUG,
    cell_text,
    digest,
    layout_of,
    lead_sentence_in,
    make_inputs,
    read_field_map,
    total_leads_in,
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


def test_the_summary_names_the_client_and_says_the_images_are_still_the_seeds(
    tmp_path, capsys
):
    folders = make_inputs(tmp_path)

    monthly_report.main(folders.argv())

    printed = capsys.readouterr().out
    assert f"{CLIENT}: done, no flags" in printed
    assert "1 Client in, 1 done, 0 flagged, 0 skipped" in printed
    assert "No screenshots were taken" in printed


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


def test_nothing_in_the_run_can_reach_dataforseo_or_the_yellow_slate_site():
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
