"""The Keyword Check: is Yellow Slate's Listing Blog in the AI Overview, and in the top 2?"""

import json
from pathlib import Path

from tools import keyword_check

SAMPLE = (
    Path(__file__).resolve().parents[2]
    / ".scratch"
    / "keyword-check"
    / "sample-parsed-response.json"
)


def test_the_recorded_search_has_an_overview_without_yellow_slate():
    """Yellow Slate only shows as an image there, and images are not results."""
    parsed = json.loads(SAMPLE.read_text(encoding="utf-8"))["results"]["results"]

    verdict = keyword_check.judge("best cbse schools in hyderabad", parsed)

    assert verdict == ("No", "No", "Yes", "")


KEYWORD = "best schools in hauz khas"
OURS = "https://yellowslate.com/blog/best-schools-in-hauz-khas"


def search(panel=(), references=(), organic=(), overview=True):
    """A parsed search, as small as the rule being shown needs."""
    results = {"organic": [{"pos": pos, "url": url} for pos, url in organic]}
    if overview:
        results["ai_overviews"] = [
            {
                "source_panel": {"items": [{"url": url} for url in panel]},
                "answer_text": [
                    {"fragments": [{"references": [{"url": url} for url in references]}]}
                ],
            }
        ]
    return results


def test_no_overview_is_none_shown_and_alone_never_asks_for_a_revision():
    verdict = keyword_check.judge(KEYWORD, search(overview=False, organic=[(1, OURS)]))

    assert verdict == ("None shown", "Yes", "No", OURS)


def test_an_empty_overview_list_is_none_shown_too():
    results = {"ai_overviews": [], "organic": [{"pos": 1, "url": OURS}]}

    assert keyword_check.judge(KEYWORD, results)[0] == "None shown"


def test_a_match_in_the_source_panel_is_in_the_overview():
    verdict = keyword_check.judge(KEYWORD, search(panel=[OURS], organic=[(2, OURS)]))

    assert verdict == ("Yes", "Yes", "No", OURS)


def test_a_match_only_in_the_answers_references_is_in_the_overview():
    verdict = keyword_check.judge(KEYWORD, search(references=[OURS]))

    assert verdict == ("Yes", "No", "Yes", OURS)


def test_position_two_is_top_2_and_position_three_is_not():
    assert keyword_check.judge(KEYWORD, search(organic=[(2, OURS)]))[1] == "Yes"
    assert keyword_check.judge(KEYWORD, search(organic=[(3, OURS)]))[1] == "No"


def test_another_yellow_slate_article_is_shown_but_counts_as_no():
    other = "https://yellowslate.com/blog/top-schools-delhi"

    verdict = keyword_check.judge(KEYWORD, search(panel=[other], organic=[(1, other)]))

    assert verdict == ("No", "No", "Yes", f"{other} (other article)")


def test_scheme_www_query_and_trailing_slash_are_cleaned_off():
    messy = "http://www.YellowSlate.com/blog/best-schools-in-hauz-khas/?utm=x#top"

    verdict = keyword_check.judge(KEYWORD, search(panel=[messy], organic=[(1, messy)]))

    assert verdict[:3] == ("Yes", "Yes", "No")


def test_a_listing_blog_with_more_words_after_the_keyword_still_matches():
    longer = "https://yellowslate.com/blog/best-schools-in-hauz-khas-delhi"

    verdict = keyword_check.judge(KEYWORD, search(organic=[(1, longer)]))

    assert verdict[1:] == ("Yes", "Yes", longer)


CLIENT_ARTICLE = (
    "https://yellowslate.com/blog/kairos-international-school-hyderabad-review-parent"
)


def test_a_brand_keyword_counts_the_clients_own_article():
    """Seen live on 2026-12-23: a Client's article is rarely worded like the keyword."""
    results = search(panel=[CLIENT_ARTICLE], organic=[(1, CLIENT_ARTICLE)])

    verdict = keyword_check.judge(
        "Is kairos international school hyderabad good?",
        results,
        client="Kairos International School",
    )

    assert verdict == ("Yes", "Yes", "No", CLIENT_ARTICLE)


def test_a_keyword_without_the_clients_name_keeps_the_strict_rule():
    results = search(organic=[(1, CLIENT_ARTICLE)])

    verdict = keyword_check.judge(
        KEYWORD, results, client="Kairos International School"
    )

    assert verdict[1:] == ("No", "Yes", f"{CLIENT_ARTICLE} (other article)")


def test_another_clients_article_does_not_count_for_a_brand_keyword():
    other = "https://yellowslate.com/blog/global-edge-school-fees"

    verdict = keyword_check.judge(
        "kairos international school fee",
        search(organic=[(1, other)]),
        client="Kairos International School",
    )

    assert verdict[1] == "No"


def test_the_keyword_is_made_into_a_url_piece_without_a_length_cut():
    keyword = "Best  CBSE schools, in Kondapur & Gachibowli (Hyderabad) for nursery admissions"

    assert keyword_check.expected_prefix(keyword) == (
        "yellowslate.com/blog/best-cbse-schools-in-kondapur-gachibowli-hyderabad-"
        "for-nursery-admissions"
    )


class FakeTab:
    def __init__(self, title):
        self.title = title
        self.appends = []

    def append_rows(self, rows, **kwargs):
        self.appends.append(rows)


class FakeSheet:
    """Stands in for a gspread Spreadsheet: tabs by title, and adding one."""

    def __init__(self, *titles):
        self.tabs = [FakeTab(title) for title in titles]

    def worksheets(self):
        return list(self.tabs)

    def add_worksheet(self, title, rows, cols):
        self.tabs.append(FakeTab(title))
        return self.tabs[-1]


ROW = ["2026-12-31", "Kairos", "Kondapur", KEYWORD, "Hyderabad,Telangana,India",
       "No", "Yes", "Yes", OURS]


def test_a_month_with_no_tab_yet_gets_one_with_its_header_in_the_same_append():
    from datetime import date

    sheet = FakeSheet("Nov 2026")

    title = keyword_check.write(sheet, date(2026, 12, 3), [ROW, ROW])

    assert title == "Dec 2026", "the month the check ran, not the month reported on"
    new = sheet.tabs[-1]
    assert new.title == "Dec 2026"
    assert new.appends == [[keyword_check.HEADER, ROW, ROW]], "one call, header first"
    assert sheet.tabs[0].appends == []


def test_a_second_check_in_the_month_appends_below_the_first():
    from datetime import date

    sheet = FakeSheet("Dec 2026")

    keyword_check.write(sheet, date(2026, 12, 31), [ROW])

    assert len(sheet.tabs) == 1
    assert sheet.tabs[0].appends == [[ROW]], "appended, and no second header"


def test_a_row_is_the_date_then_who_then_the_verdict():
    from datetime import date

    row = keyword_check.row(
        date(2026, 12, 31), "Kairos", "Kondapur", KEYWORD, "Hyderabad,Telangana,India",
        ("No", "Yes", "Yes", OURS),
    )

    assert row == ROW
    assert len(row) == len(keyword_check.HEADER)


def on_demand(tmp_path, *args, check=None, sheet=None, open_sheet=None):
    """Run `/keyword-check`'s script against the test Client, laid out by month."""
    import shutil

    from tests.conftest import SLUG, SEED_DECK, read_field_map

    field_maps = tmp_path / "field-maps"
    field_maps.mkdir(exist_ok=True)
    (field_maps / f"{SLUG}.json").write_text(json.dumps(read_field_map()), "utf-8")
    seeds = tmp_path / "seeds" / "2026-10"
    seeds.mkdir(parents=True, exist_ok=True)
    shutil.copy(SEED_DECK, seeds / f"{SLUG}.pptx")
    asked = []

    def default_check(keyword, geo):
        asked.append((keyword, geo))
        return {"organic": [{"pos": 1, "url": keyword_check.expected_prefix(keyword)}]}

    code = keyword_check.main(
        [*args, "--field-maps", str(field_maps), "--seeds", str(tmp_path / "seeds"),
         "--output", str(tmp_path / "output")],
        check=check or default_check,
        open_sheet=open_sheet or (lambda: sheet),
        today=__import__("datetime").date(2026, 12, 31),
    )
    return code, asked


def test_with_nothing_named_every_clients_reported_keywords_are_checked(
    tmp_path, capsys
):
    from tests.conftest import CLIENT

    sheet = FakeSheet()

    code, asked = on_demand(tmp_path, sheet=sheet)

    assert code == 0
    assert len(asked) == 7, "one per Blog Ranking slide in the latest deck"
    (rows,) = sheet.tabs[0].appends
    assert sheet.tabs[0].title == "Dec 2026"
    assert {row[1] for row in rows[1:]} == {CLIENT}
    assert {row[5:8] == ["None shown", "Yes", "No"] for row in rows[1:]} == {True}
    printed = capsys.readouterr().out
    assert "Checked 7 keywords; 0 need a revision." in printed
    assert "'Dec 2026' tab" in printed


def test_pasted_lines_take_a_client_or_a_city(tmp_path):
    from tests.conftest import CLIENT

    pasted = tmp_path / "pasted.txt"
    pasted.write_text(
        f"best schools in kokapet — {CLIENT}\nbest cbse schools - grade 1 — Hyderabad\n",
        encoding="utf-8",
    )
    sheet = FakeSheet()

    code, asked = on_demand(tmp_path, "--lines", str(pasted), sheet=sheet)

    assert code == 0
    assert asked == [
        ("best schools in kokapet", "Hyderabad,Telangana,India"),
        ("best cbse schools - grade 1", "Hyderabad,Telangana,India"),
    ], "a dash inside the keyword stays in it; a bare city is looked up"
    rows = sheet.tabs[0].appends[0]
    assert rows[1][1] == CLIENT
    assert rows[2][1:3] == ["", ""], "a city line names no Client or Campus"


def test_a_line_with_no_place_buys_nothing_at_all(tmp_path, capsys):
    pasted = tmp_path / "pasted.txt"
    pasted.write_text("best schools in kokapet — Hyderabad\nfee of kairos\n", "utf-8")

    def check(keyword, geo):
        raise AssertionError("bought before the person was asked")

    code, _ = on_demand(tmp_path, "--lines", str(pasted), check=check, sheet=FakeSheet())

    assert code == 2
    assert "no Client or city given for 'fee of kairos'" in capsys.readouterr().out


def test_missing_sheet_setup_stops_before_any_search(tmp_path, capsys):
    from sheets.keyword_check import SheetSetupMissing

    def check(keyword, geo):
        raise AssertionError("bought with nowhere to save it")

    def no_sheet():
        raise SheetSetupMissing("the Keyword Check Sheet is not shared with bot@x")

    code, _ = on_demand(tmp_path, check=check, open_sheet=no_sheet)

    assert code == 2
    assert (
        "Nothing was bought: the Keyword Check Sheet is not shared with bot@x."
        in capsys.readouterr().out
    )
