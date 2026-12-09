"""Seam two: the checking step. Hand it a broken deck, assert it complains correctly."""

import os

import pytest

from tests.conftest import (
    CLIENT,
    GLOBAL_EDGE,
    GLOBAL_EDGE_LEADS,
    GLOBAL_EDGE_SEED,
    KPHB,
    MONTH,
    REAL_EXPORT,
    SEED_DECK,
    campus_in,
    global_edge_field_map,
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


# --- This month against last month -------------------------------------------
#
# The seed Monthly Report is last month's deck, so it is also last month's figures:
# the Kairos seed says 61 Total Leads for Financial District.


@pytest.mark.parametrize(
    "now, says",
    [
        (200, "227.9% up from last month's 61"),
        (20, "67.2% down from last month's 61"),
    ],
)
def test_a_lead_count_more_than_half_away_from_last_months_is_flagged(
    tmp_path, now, says
):
    deck_path = craft_deck(tmp_path, {**THIS_MONTH, "total_leads": str(now)})

    flags = flags_for(deck_path, export(tmp_path, total_leads=now))

    assert len(flags) == 1
    assert f"the Lead count is {now}" in flags[0]
    assert says in flags[0]
    assert "more than the 50%" in flags[0]


def test_a_lead_count_that_moved_less_than_half_is_not_flagged(tmp_path):
    """90 against last month's 61 is a 48% rise: a busy month, not a broken export."""
    deck_path = craft_deck(tmp_path, {**THIS_MONTH, "total_leads": "90"})

    assert flags_for(deck_path, export(tmp_path, total_leads=90)) == []


def test_a_lead_count_moving_is_one_flag_however_many_slides_print_it(tmp_path):
    """Global Edge School prints its Total Leads in a table and again in a sentence."""
    field_map = global_edge_field_map()
    campus = campus_in(field_map, KPHB)
    export_path = tmp_path / "global-edge.csv"
    write_master_report(
        export_path, client=GLOBAL_EDGE, campus=KPHB, **{**GLOBAL_EDGE_LEADS[KPHB], "total_leads": 400}
    )
    field_map["campuses"] = [campus]

    flags = verify.check(GLOBAL_EDGE_SEED, GLOBAL_EDGE_SEED, field_map, export_path)

    assert sum("more than the 50%" in flag for flag in flags) == 1
    assert any("400" in flag and "last month's 124" in flag for flag in flags)


@pytest.mark.parametrize("weighs, says", [(25_000_000, "25.0 MB"), (24_000_000, None)])
def test_a_pdf_too_heavy_to_email_is_flagged(tmp_path, weighs, says):
    """25 MB is the most a mail server carries before turning it into a link, counted
    the way a mail client counts it: 25 million bytes, not 25 MiB."""
    deck_path = craft_deck(tmp_path, THIS_MONTH)
    deck_path.with_suffix(".pdf").write_bytes(b"0" * weighs)

    flags = flags_for(deck_path, export(tmp_path))

    if says is None:
        assert flags == []
    else:
        assert len(flags) == 1
        assert says in flags[0] and "cannot be emailed" in flags[0]


def test_a_pdf_older_than_the_deck_is_not_weighed_as_this_decks(tmp_path):
    """ADR 0012: a PDF beside a deck is no proof it was exported from that deck.

    A reviewer who corrects a Flagged Report by hand leaves last build's PDF sitting
    there, and so does a redo of one Client. Weighing it would flag the new deck for
    the weight of a file nobody is going to send.
    """
    deck_path = craft_deck(tmp_path, THIS_MONTH)
    pdf = deck_path.with_suffix(".pdf")
    pdf.write_bytes(b"0" * 30_000_000)
    stale = deck_path.stat().st_mtime - 60
    os.utime(pdf, (stale, stale))

    assert flags_for(deck_path, export(tmp_path)) == []


def test_a_deck_with_no_pdf_beside_it_yet_is_not_flagged_for_its_weight(tmp_path):
    """Exporting the PDF is the run's job, and a run that could not says so itself."""
    deck_path = craft_deck(tmp_path, THIS_MONTH)

    assert flags_for(deck_path, export(tmp_path)) == []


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


@pytest.mark.parametrize("label", ["Top 1", "Top 2", "4", "#3"])
def test_a_blog_ranking_written_as_a_position_is_flagged(tmp_path, label):
    """No delivered slide carries a position. The deck says where, not how high.

    `Top` itself used to be in this list. It says where (above the school's own site),
    so ADR 0021 made it the middle of the three places and left the rule alone.
    """
    deck_path = craft_ranking_deck(tmp_path)
    relabel_ranking(deck_path, rankings_in()[0], label)

    flags = ranking_flags(deck_path, tmp_path)

    assert any(repr(label) in flag and "which is not" in flag for flag in flags)


def test_a_blog_ranking_worse_than_last_months_is_flagged(tmp_path):
    """The seed has four slides reading "AI Overview" and one reading "Top". Being
    below the school's own website is worse than either, and that is news.

    Five, not four: the fifth is the seed's "(Top)" slide. Until ADR 0021 made Top a
    place the run knew, that slide's label was not in `crops.LABELS` and so was never
    compared, and a Client who fell from above the school's own site to below it was
    told nothing. The remaining two seed slides read "After school website" with a
    lowercase w, which the comparison still does not forgive.
    """
    deck_path = craft_ranking_deck(tmp_path, label="After School's Website")

    flags = [flag for flag in ranking_flags(deck_path, tmp_path) if "slipped" in flag]

    assert len(flags) == 5
    assert "the Blog Ranking for blog_ranking_fee has slipped from" in flags[0]
    assert "'AI Overview' to" in flags[0]
    assert "After School's Website" in flags[0]
    assert "since last month" in flags[0]


def test_a_blog_ranking_as_good_as_last_months_is_not_flagged(tmp_path):
    deck_path = craft_ranking_deck(tmp_path, label="AI Overview")

    assert [flag for flag in ranking_flags(deck_path, tmp_path) if "slipped" in flag] == []


def test_the_seeds_own_labels_now_pass_the_check(tmp_path):
    """The Kairos seed says "(Top)" on one slide and "After school website" on two.

    All three were flagged until recently: 'Top' for being read as a position, which
    ADR 0021 made the middle of the three places, and the lowercase pair for being
    unrecognised, which ADR 0022 now compares by meaning. The run rewrites a label
    only where it has a usable crop, so this is what a deck looks like when it did
    not: flagged for its pictures, and no longer for its own vocabulary.
    """
    deck_path = craft_deck(tmp_path, {"total_leads": "72", "qualified_leads": "55",
                                      "new_leads": "17"}, name="seedlabels.pptx")

    flags = ranking_flags(deck_path, tmp_path)

    assert not any("which is not" in flag for flag in flags)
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


# The first Monthly Report from a new field map ------------------------------------
#
# A wrong field map repeats silently every month and nothing downstream can catch it,
# because the run trusts the map (ADR 0011). So the one guard is a person reading the
# first Monthly Report built from it in full, and the deck says so until they have.


def test_a_deck_from_a_field_map_nobody_has_reviewed_is_flagged(tmp_path):
    deck_path = craft_deck(tmp_path, THIS_MONTH)
    field_map = lead_field_map()
    field_map["reviewed"] = None

    flags = verify.check(deck_path, SEED_DECK, field_map, export(tmp_path))

    assert len(flags) == 1
    assert "no person has checked this Client's field map" in flags[0]
    assert "read in full" in flags[0]


def test_a_deck_from_a_reviewed_field_map_is_not_flagged_for_it(tmp_path):
    deck_path = craft_deck(tmp_path, THIS_MONTH)
    field_map = lead_field_map()
    field_map["reviewed"] = {"by": "Yellow Slate", "on": "2026-12-08"}

    assert verify.check(deck_path, SEED_DECK, field_map, export(tmp_path)) == []


def test_a_ranking_slide_with_no_label_in_brackets_says_so(tmp_path):
    """Six of the real Blog Ranking slides are like this (issue 09).

    The slide reads "Blog ranking for keyword: X" and stops, so the field map holds
    the keyword and no label. The run cannot write a label onto a slide with nowhere
    to put one, and report-rules.md says a Blog Ranking slide carries one, so the deck
    is flagged until a person adds the brackets.
    """
    from tools import deck as deck_tools

    field_map = read_field_map()
    deck_path = craft_ranking_deck(tmp_path)
    ranking = rankings_in(field_map)[0]
    ranking["holds"] = ["keyword"]
    ranking["template"] = "Blog ranking for keyword: {keyword}"
    deck_tools.write_fields(deck_path, [(ranking, {"keyword": "a keyword"})])

    flags = verify.check(deck_path, SEED_DECK, field_map, export(tmp_path))

    assert any("carries no Blog Ranking label in brackets" in flag for flag in flags)
    assert not any("which is not" in flag for flag in flags)



# Top, the third place a Blog Ranking can be ----------------------------------------
#
# ADR 0021. 43 of the real Blog Ranking slides read 'Top', which is Yellow Slate above
# the school's own website: better than being the result below it, worse than being
# cited in the AI Overview. `crops.LABELS` carries that order and `_slipped` reads it.


def test_a_blog_ranking_of_top_is_allowed(tmp_path):
    deck_path = craft_ranking_deck(tmp_path, label="Top")

    flags = ranking_flags(deck_path, tmp_path)

    assert not any("which is not" in flag for flag in flags)


def test_slipping_from_the_ai_overview_to_top_is_flagged(tmp_path):
    """The seed's four slides read 'AI Overview', which beats being merely above the
    school's own site, so dropping to 'Top' is news."""
    deck_path = craft_ranking_deck(tmp_path, label="Top")

    flags = [flag for flag in ranking_flags(deck_path, tmp_path) if "slipped" in flag]

    assert len(flags) == 4
    assert "'AI Overview' to 'Top'" in flags[0]


def test_top_is_counted_better_than_being_below_the_schools_own_site(tmp_path):
    """Both directions, so the order cannot be read backwards: a deck that fell to
    'After School's Website' is flagged against a 'Top' seed, and one that climbed to
    'Top' against the same seed is not."""
    seed = craft_ranking_deck(tmp_path, label="Top", name="topseed.pptx")
    fell = craft_ranking_deck(tmp_path, label="After School's Website", name="fell.pptx")
    climbed = craft_ranking_deck(tmp_path, label="AI Overview", name="climbed.pptx")

    field_map = read_field_map()
    export_path = export(tmp_path)
    worse = verify.check(fell, seed, field_map, export_path)
    better = verify.check(climbed, seed, field_map, export_path)

    assert [flag for flag in worse if "slipped" in flag]
    assert [flag for flag in better if "slipped" in flag] == []


# How a label is spelt, versus what it says ----------------------------------------
#
# ADR 0022. A label on a delivered slide was typed by a person. 37 of the 310 real
# Blog Ranking labels differ from an allowed one only in capitals, apostrophe shape or
# a dropped possessive. The comparison forgives those and nothing else.


@pytest.mark.parametrize(
    "label",
    [
        "AI overview",            # lowercase o
        "Ai Overview",            # lowercase i
        "After School Website",   # the possessive dropped
        "After school website",   # and lowercase too
        "After School\u2019s Website",  # the curly apostrophe Word inserts
        "After school\u2019s website",
        "  AI   Overview  ",      # stray whitespace
    ],
)
def test_a_label_spelt_differently_is_still_the_same_place(tmp_path, label):
    deck_path = craft_ranking_deck(tmp_path)
    relabel_ranking(deck_path, rankings_in()[0], label)

    flags = ranking_flags(deck_path, tmp_path)

    assert not any("which is not" in flag for flag in flags)


@pytest.mark.parametrize(
    "label",
    [
        "AI",                     # does not say where the blog was
        "AI Overview & Top",      # two places; the brief says write the better one
        "On Top",                 # not a wording the vocabulary has
        "Top 1",                  # a position, not a place
    ],
)
def test_a_label_that_means_something_else_is_still_flagged(tmp_path, label):
    """The point of forgiving punctuation is that a real difference still shows."""
    deck_path = craft_ranking_deck(tmp_path)
    relabel_ranking(deck_path, rankings_in()[0], label)

    flags = ranking_flags(deck_path, tmp_path)

    assert any(repr(label) in flag and "which is not" in flag for flag in flags)


def test_a_slip_is_seen_even_when_last_month_was_spelt_differently(tmp_path):
    """The reason this matters more than the flag count.

    `_slipped` compared nothing when either month's label was unrecognised, so a seed
    reading 'After school website' lost its month-on-month check in silence. Here last
    month was above the school's own site, spelt oddly, and this month is below it.
    """
    ranking = rankings_in()[0]
    seed = craft_ranking_deck(tmp_path, name="oddseed.pptx")
    now = craft_ranking_deck(tmp_path, name="now.pptx")
    # Written straight into the deck, because `crops.check` is still strict: the
    # cropping agent must write the vocabulary's spelling, and only a hand-made slide
    # carries anything else. That asymmetry is the decision, not an oversight.
    relabel_ranking(seed, ranking, "tOp")
    relabel_ranking(now, ranking, "After school website")

    flags = verify.check(now, seed, read_field_map(), export(tmp_path))

    slips = [flag for flag in flags if "slipped" in flag and ranking["name"] in flag]
    assert slips, "a slip from Top to below the school's own site was missed"
    assert "'tOp' to 'After school website'" in slips[0]
