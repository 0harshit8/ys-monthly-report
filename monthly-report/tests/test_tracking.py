"""The Client tracking sheet: reading it, joining it to Clients, and what a run says."""

import json
from urllib.error import URLError

import pytest
from tests.conftest import MONTH, SLUG, make_inputs

from tools import monthly_report, tracking
from tracking import sheet

# The sheet's real header, duplicate "Comments" columns and the trailing space after
# "Month" included. Both are the reason the columns are looked up by name on first
# occurrence, so the fixture keeps them rather than tidying them away.
HEADER = (
    "School Name,Campaign Status,Month ,Report,Blogs,Comments,Blog Topic,Blogs Link,"
    "Interviews,Interviews Link/schedule time,Comments,Quora,Quora Link,Comments,"
    "Reddit,Reddit Link,Lead comments"
)


def a_sheet(*rows):
    return "\n".join([HEADER, *rows]) + "\n"


def a_row(
    name="Kairos",
    month="November",
    blogs="Live",
    topic="A blog about Kairos",
    url="https://yellowslate.com/blog/a-blog-about-kairos",
    quora="Live",
    quora_url="https://indianschooltalk.quora.com/A-question",
    interviews_url="",
):
    return ",".join(
        [
            name, "", month, "", blogs, "a comment", topic, url, "",
            f'"{interviews_url}"',
            "another comment", quora, quora_url, "a third comment", "", "", "",
        ]
    )


def names_file(tmp_path, clients, year=2026):
    path = tmp_path / "tracking-names.json"
    path.write_text(
        json.dumps({"sheet": "sheet-id", "tab": "7", "year": year, "clients": clients}),
        encoding="utf-8",
    )
    return path


def test_only_the_months_rows_are_read():
    text = a_sheet(a_row(month="November"), a_row(name="Acumen", month="October"))
    assert set(tracking.rows_by_name(text, "November")) == {"Kairos"}


def test_the_columns_are_read_past_the_three_called_comments():
    """Three columns share the name "Comments", so a lookup could read the wrong one."""
    (row,) = tracking.rows_by_name(a_sheet(a_row()), "November")["Kairos"]
    assert row.topic == "A blog about Kairos"
    assert row.url == "https://yellowslate.com/blog/a-blog-about-kairos"
    assert row.quora_url == "https://indianschooltalk.quora.com/A-question"
    assert row.live and row.quora_live


def test_every_interview_link_in_the_cell_is_read_however_it_was_typed():
    text = a_sheet(
        a_row(interviews_url="Podcast - \nhttps://youtu.be/A  , https://youtu.be/B ")
    )
    (row,) = tracking.rows_by_name(text, "November")["Kairos"]
    assert row.interview_links == ["https://youtu.be/A", "https://youtu.be/B"]


def test_one_client_collects_every_sheet_name_mapped_to_it():
    """A Client with several Campuses has one row per Campus, under its own name."""
    text = a_sheet(
        a_row(name="Akshara LB Nagar"),
        a_row(name="Akshara Pocharam"),
        a_row(name="Someone Else"),
    )
    entries = tracking.for_clients(
        text, "November", {"akshara": ("Akshara LB Nagar", "Akshara Pocharam")}
    )
    assert [row.name for row in entries["akshara"].rows] == [
        "Akshara LB Nagar",
        "Akshara Pocharam",
    ]


def test_a_name_appearing_twice_in_a_month_keeps_both_rows():
    """The sheet carries both "KIIT Gurugram" and "KIIT - Gurugram"."""
    text = a_sheet(a_row(name="KIIT Gurugram"), a_row(name="KIIT Gurugram", blogs=""))
    entries = tracking.for_clients(text, "November", {"kiit": ("KIIT Gurugram",)})
    assert len(entries["kiit"].rows) == 2


def test_a_client_nobody_has_mapped_is_named_and_not_guessed_at():
    entries = tracking.for_clients(a_sheet(a_row()), "November", {"aachi": None})
    entry = entries["aachi"]
    assert not entry.mapped and entry.rows == ()
    assert entry.complaint("november") == "no tracking-sheet rows are mapped for this Client"


def test_a_client_mapped_to_rows_the_month_does_not_have_says_so():
    entries = tracking.for_clients(
        a_sheet(a_row(month="October")), "November", {"kairos": ("Kairos",)}
    )
    assert entries["kairos"].complaint("november") == (
        "the tracking sheet has no november row for this Client"
    )


def test_a_live_blog_is_not_complained_about():
    """Quiet in the ordinary case, or the notes beside it stop being read (ADR 0021)."""
    entries = tracking.for_clients(a_sheet(a_row()), "November", {"kairos": ("Kairos",)})
    assert entries["kairos"].complaint("november") is None


@pytest.mark.parametrize("status", ["Draft", "draft sent. approval pending", "On Hold", ""])
def test_a_blog_that_is_not_live_is_named_with_the_word_the_sheet_used(status):
    entries = tracking.for_clients(
        a_sheet(a_row(blogs=status)), "November", {"kairos": ("Kairos",)}
    )
    complaint = entries["kairos"].complaint("november")
    assert "not live" in complaint
    assert (status or "no status") in complaint


def test_a_blog_whose_only_link_is_the_cms_is_not_live_whatever_the_status_says():
    """A CMS edit URL is a draft nobody outside Yellow Slate can open."""
    text = a_sheet(
        a_row(blogs="Live", url="https://cmsadmin.yellowslate.com/dashboard/posts/edit/x")
    )
    entries = tracking.for_clients(text, "November", {"kairos": ("Kairos",)})
    assert "CMS draft link" in entries["kairos"].complaint("november")


def test_a_run_for_a_year_the_tab_does_not_cover_stops():
    """The Month column has no year in it, so the tab's year cannot be checked by data."""
    with pytest.raises(tracking.TrackingProblem) as stopped:
        tracking.month_name("2027-11", 2026)
    assert "holds 2026 and this run is for 2027" in str(stopped.value)


def test_what_the_fetch_half_wrote_is_what_the_build_half_reads(tmp_path):
    entries = tracking.for_clients(
        a_sheet(a_row(), a_row(name="Acumen", blogs="Draft")),
        "November",
        {"kairos": ("Kairos",), "acumen": ("Acumen",), "aachi": None},
    )
    path = tracking.write(tmp_path / "tracking.json", MONTH, "sheet-id", "7", entries)
    read_back = tracking.read(path)
    assert read_back == entries


def test_a_tracking_file_that_is_not_one_is_refused(tmp_path):
    path = tmp_path / "tracking.json"
    path.write_text('{"month": "2026-11"}', encoding="utf-8")
    with pytest.raises(tracking.TrackingProblem):
        tracking.read(path)


def test_a_sign_in_page_is_not_taken_for_data():
    """Google answers a sheet nobody may read with a web page, at status 200."""

    class Reply:
        def read(self):
            return b"<!doctype html><html><body>Sign in</body></html>"

        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

    with pytest.raises(tracking.TrackingProblem) as stopped:
        sheet.fetch("sheet-id", "7", open_url=lambda *_a, **_k: Reply())
    assert "not CSV" in str(stopped.value)


def test_a_sheet_that_cannot_be_read_costs_the_notes_and_not_the_run(tmp_path, capsys):
    """Forty-five Monthly Reports must not wait on a hand-kept spreadsheet."""
    folders = make_inputs(tmp_path)

    def refuse(*_args, **_kwargs):
        raise URLError("no network")

    code = monthly_report.main(
        folders.argv() + ["--fetch"],
        buy=lambda *a, **k: None,
        read_sheet=lambda *a, **k: sheet.fetch("s", "7", open_url=refuse),
    )
    printed = capsys.readouterr().out
    assert code == 0
    assert "The Client tracking sheet was not read" in printed
    assert not (folders.output / MONTH / "tracking.json").exists()


def test_the_fetch_half_writes_down_what_the_sheet_said(tmp_path, capsys):
    folders = make_inputs(tmp_path)
    monthly_report.main(
        folders.argv()
        + ["--fetch", "--tracking-names", str(names_file(tmp_path, {SLUG: ["Kairos"]}))],
        buy=lambda *a, **k: None,
        read_sheet=lambda *a, **k: a_sheet(a_row()),
    )
    written = json.loads(
        (folders.output / MONTH / "tracking.json").read_text(encoding="utf-8")
    )
    assert written["month"] == MONTH
    assert written["clients"][SLUG]["rows"][0]["topic"] == "A blog about Kairos"
    assert "gave 1 row for november" in capsys.readouterr().out


def test_a_client_with_no_rows_mapped_is_named_by_the_fetch_half(tmp_path, capsys):
    folders = make_inputs(tmp_path)
    monthly_report.main(
        folders.argv()
        + ["--fetch", "--tracking-names", str(names_file(tmp_path, {SLUG: None}))],
        buy=lambda *a, **k: None,
        read_sheet=lambda *a, **k: a_sheet(a_row()),
    )
    printed = capsys.readouterr().out
    assert "1 Client have no tracking-sheet rows mapped" in printed
    assert SLUG in printed


def test_a_blog_that_is_not_live_reaches_the_built_decks_summary(tmp_path, capsys):
    """The note a reviewer reads, carried from the sheet through to the run's summary."""
    folders = make_inputs(tmp_path)
    monthly_report.main(
        folders.argv()
        + ["--fetch", "--tracking-names", str(names_file(tmp_path, {SLUG: ["Kairos"]}))],
        buy=lambda *a, **k: None,
        read_sheet=lambda *a, **k: a_sheet(a_row(blogs="Draft")),
    )
    capsys.readouterr()
    monthly_report.main(folders.argv())
    printed = capsys.readouterr().out
    assert "Also: the tracking sheet's november blog is not live for Kairos (Draft)." in printed


def test_a_live_blog_adds_nothing_to_the_summary(tmp_path, capsys):
    folders = make_inputs(tmp_path)
    monthly_report.main(
        folders.argv()
        + ["--fetch", "--tracking-names", str(names_file(tmp_path, {SLUG: ["Kairos"]}))],
        buy=lambda *a, **k: None,
        read_sheet=lambda *a, **k: a_sheet(a_row()),
    )
    capsys.readouterr()
    monthly_report.main(folders.argv())
    printed = capsys.readouterr().out
    assert "blog is not live" not in printed and "no tracking-sheet rows" not in printed
    assert "done, no flags" in printed


def test_the_name_map_on_disk_covers_every_client_the_run_knows():
    """A Client with no entry at all is a Client the run would say nothing about.

    `null` is an entry: it means nobody has worked that Client out, and the run names it.
    A missing key is different, and it is silent — which is how a Client added to the
    roster would quietly stop being tracked.
    """
    from tests.conftest import REPO

    _, _, _, names = tracking.read_names(REPO / "context" / "tracking-names.json")
    clients = {path.stem for path in (REPO / "context" / "field-maps").glob("*.json")}
    assert clients and not clients - set(names)


def test_no_sheet_name_is_claimed_by_two_clients():
    """One row cannot be two schools' blog, and a copy-paste in the map is easy."""
    from tests.conftest import REPO

    _, _, _, names = tracking.read_names(REPO / "context" / "tracking-names.json")
    claimed = [name for mapped in names.values() for name in mapped or ()]
    assert len(claimed) == len(set(claimed))


def test_a_row_with_its_trailing_cells_left_off_is_still_read():
    """A person filling the sheet in can stop typing before the last column."""
    short = "Kairos,,November,,Live,,A topic,https://yellowslate.com/blog/a-topic"
    (row,) = tracking.rows_by_name(a_sheet(short), "November")["Kairos"]
    assert row.live and row.topic == "A topic" and row.quora == ""


def test_a_sheet_row_belongs_to_the_campus_its_name_says_however_it_is_spelt():
    rows = ["NCFE CV", "NCE Mandur", "NCE Indiranagar", "JBCN Oshiniware", "NCE Head Office"]
    campuses = ["CV Raman Nagar", "Mandur", "Indira Nagar", "Oshiwara"]

    assert tracking.whose_campus(rows, campuses) == {
        "NCFE CV": "CV Raman Nagar",
        "NCE Mandur": "Mandur",
        "NCE Indiranagar": "Indira Nagar",
        "JBCN Oshiniware": "Oshiwara",
    }
