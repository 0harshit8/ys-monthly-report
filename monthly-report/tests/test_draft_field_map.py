"""The drafter: hand it a Monthly Report, assert on the field map it proposes.

The one real test here is the Global Edge School deck. It is the genuine 47-slide
October report, four Campus Blocks, one of them with no Lead slide at all, and the field
map beside it in `fixtures/field-maps/` was written by hand against it. So drafting that
deck and getting that map back is the whole claim of ADR 0020 checked against a real
deck, offline, in a second.

It is also the regression test the ADR asks for: if the template the decks are made from
moves, `--draft` finds fewer slides and says nothing, and this is what notices.
"""

from tests.conftest import (
    GLOBAL_EDGE,
    GLOBAL_EDGE_SEED,
    GLOBAL_EDGE_SLUG,
    SEED_DECK,
    global_edge_field_map,
)
from tools import draft_field_map

import json


def entries_of(field_map):
    """Where a field map points, flattened, in the order the deck has them.

    Compared instead of the whole file because a draft cannot know what a checked map
    knows: what it covers, who reviewed it, what was confirmed by hand. Each slide's
    `name` is left out too — it only has to be unique inside one Client, so a person
    checking a draft is free to shorten `blog_ranking_best_schools_in_kokapet_kokapet`
    to `blog_ranking_kokapet`, and the hand-written map did. So is `yellowslate_slug`,
    which no deck carries: the draft joins the whole Campus name where the hand-written
    map shortened "KPHB, Kukatpally" to "kphb", and neither of them knows which Yellow
    Slate uses.
    """
    flattened = []
    for campus in field_map["campuses"]:
        flattened.append(("campus", campus["campus"]))
        for key in ("fields", "blog_rankings", "placements"):
            for entry in campus.get(key, []):
                where = {k: v for k, v in entry.items() if k != "name"}
                flattened.append((key, json.dumps(where, sort_keys=True)))
    return flattened


def names_in(field_map):
    return [entry["name"]
            for campus in field_map["campuses"]
            for entry in campus.get("blog_rankings", []) + campus.get("placements", [])]


def test_drafting_the_real_global_edge_deck_gives_the_map_written_by_hand():
    by_hand = global_edge_field_map(blog_rankings=True, placements=True)

    drafted, _ = draft_field_map.draft(GLOBAL_EDGE_SEED, GLOBAL_EDGE_SLUG)

    assert entries_of(drafted) == entries_of(by_hand)
    assert drafted["client"] == GLOBAL_EDGE


def test_every_campus_is_drafted_a_yellowslate_slug_under_the_clients_own():
    """No deck carries it, so the draft can only say which Client it belongs to."""
    drafted, _ = draft_field_map.draft(GLOBAL_EDGE_SEED, GLOBAL_EDGE_SLUG)

    slugs = [campus["yellowslate_slug"] for campus in drafted["campuses"]]
    assert all(slug.startswith(GLOBAL_EDGE_SLUG + "-") for slug in slugs)
    assert len(set(slugs)) == 4


def test_the_drafted_notes_say_the_yellowslate_slug_is_a_guess():
    """43 of 61 drafted slugs were wrong (issue 11), so the draft has to say so."""
    for deck, slug in ((GLOBAL_EDGE_SEED, GLOBAL_EDGE_SLUG),
                       (SEED_DECK, "kairos-international-school")):
        drafted, _ = draft_field_map.draft(deck, slug)

        assert any("yellowslate_slug" in note and "guess" in note
                   for note in drafted["notes"])


def test_no_two_slides_of_a_drafted_map_are_named_alike():
    """ADR 0019: a repeat would put one Campus's picture on another Campus's slide."""
    drafted, _ = draft_field_map.draft(GLOBAL_EDGE_SEED, GLOBAL_EDGE_SLUG)

    names = names_in(drafted)
    assert len(names) == 20 and len(set(names)) == 20


def test_the_campus_block_with_no_lead_slide_is_drafted_as_having_none():
    """Vasanthnagar goes from its title slide straight to Visibility.

    A drafter that assumed a Lead slide per Campus Block would either guess or fail,
    and `GLOSSARY.md` once said a Campus Block's shape was fixed. It is not.
    """
    drafted, _ = draft_field_map.draft(GLOBAL_EDGE_SEED, GLOBAL_EDGE_SLUG)

    vasanthnagar = next(
        campus for campus in drafted["campuses"] if campus["campus"] == "Vasanthnagar"
    )
    assert "fields" not in vasanthnagar
    assert len(vasanthnagar["blog_rankings"]) == 1
    assert len(vasanthnagar["placements"]) == 4


def test_a_deck_naming_one_client_needs_nothing_checked_about_its_name():
    """Kairos has one Campus Block, so its one Lead table says what it is called."""
    drafted, to_check = draft_field_map.draft(SEED_DECK, "kairos-international-school")

    assert drafted["client"] == "Kairos International School"
    assert not any("Leads tables of this deck name" in one for one in to_check)


def test_a_leads_sentence_whose_figures_the_words_do_not_name_is_handed_back():
    """The one place a wrong guess writes a wrong number into a real school's report."""
    template, holds, why = draft_field_map.templatise(
        "We shared 5 leads and 9 of something else entirely", total="5"
    )

    assert template is None and holds is None
    assert "the figure 9 is neither the Total in the table nor named by the words" in why


def test_a_leads_sentence_the_words_do_name_becomes_a_template():
    template, holds, why = draft_field_map.templatise(
        "Out of 8 Leads, 5 are Qualified Leads, and 2 are New leads", total="8"
    )

    assert why is None
    assert template == (
        "Out of {total_leads} Leads, {qualified_leads} are Qualified Leads, "
        "and {new_leads} are New leads"
    )
    assert holds == ["total_leads", "qualified_leads", "new_leads"]


def test_a_figure_followed_by_a_comma_is_still_that_figure():
    """"Out of 5," reads as the figure 5, not as "5,", which matches nothing."""
    template, holds, why = draft_field_map.templatise(
        "Out of 5, 1 lead is qualified & 5 Lead is in New lead status", total="5"
    )

    assert why is None
    assert holds == ["total_leads", "qualified_leads", "new_leads"]


def test_a_search_location_is_left_out_rather_than_guessed():
    """A wrong one buys a screenshot of the wrong city's results and says nothing."""
    to_check = []
    found = draft_field_map._search_location(
        ["https://yellowslate.com/schools/hyderabad",
         "https://yellowslate.com/schools/mumbai"],
        to_check,
        "a Campus",
    )

    assert found is None
    assert "the search location is not in the deck" in to_check[0]
