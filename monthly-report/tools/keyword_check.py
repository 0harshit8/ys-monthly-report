"""The Keyword Check: for each keyword, is Yellow Slate's Listing Blog in Google's AI
Overview and in the top 2 ordinary results, and so does it need a revision?

Read from one parsed Decodo search per keyword (ADR 0027), by plain rules: no model
decides anything here. The rows go to the Keyword Check Sheet, one tab per month the
check ran, appended and never overwritten.
"""

import argparse
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

from tools import deck

HERE = Path(__file__).resolve().parent
DEFAULT_SEEDS = HERE.parent / "seeds"
DEFAULT_OUTPUT = HERE.parent / "output"
# What separates a pasted line's keyword from its Client or city. The last one counts,
# so a keyword with a dash of its own in it still reads.
SEPARATOR = re.compile(r"\s+(?:—|–|--|-)\s+")

HEADER = [
    "Checked on",
    "Client",
    "Campus",
    "Keyword",
    "City",
    "AI Overview",
    "Top 2",
    "Needs revision",
    "Yellow Slate link",
]
OUR_SITE = "yellowslate.com/"


def clean(url):
    """A URL with its scheme, `www.`, query, fragment and trailing `/` taken off."""
    url = re.sub(r"^https?://", "", (url or "").strip().lower())
    url = re.sub(r"^www\.", "", url)
    return re.split(r"[?#]", url, maxsplit=1)[0].rstrip("/")


def expected_prefix(keyword):
    """`best schools in hauz khas` -> `yellowslate.com/blog/best-schools-in-hauz-khas`.

    Not `ranking.decodo._slug`: that one cuts at 60 characters, and a Listing Blog's
    URL does not.
    """
    return f"{OUR_SITE}blog/{_piece(keyword)}"


def _piece(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def judge(keyword, results, client=""):
    """(AI Overview, Top 2, Needs revision, Yellow Slate link) for one search.

    `results` is what `ranking.decodo.parsed` returns: the `results.results` part of
    Decodo's parsed response.

    A brand keyword, one that carries the Client's own name, also counts any Yellow
    Slate article whose URL carries that name: the Client's own article is rarely
    worded like the keyword (seen live on 2026-12-23, ADR 0027).
    """
    prefixes = [expected_prefix(keyword)]
    name = _piece(client or "")
    if name and name in _piece(keyword):
        prefixes.append(f"{OUR_SITE}blog/")
    overviews = results.get("ai_overviews") or []
    sources = [
        item.get("url")
        for overview in overviews
        for item in (overview.get("source_panel") or {}).get("items") or []
    ] + [
        reference.get("url")
        for overview in overviews
        for answer in overview.get("answer_text") or []
        for fragment in answer.get("fragments") or []
        for reference in fragment.get("references") or []
    ]
    organic = results.get("organic") or []
    top_two = [entry.get("url") for entry in organic if entry.get("pos") in (1, 2)]
    everything = sources + [entry.get("url") for entry in organic]

    def ours(url):
        cleaned = clean(url)
        return cleaned.startswith(prefixes[0]) or (
            len(prefixes) > 1 and cleaned.startswith(prefixes[1]) and name in cleaned
        )

    if not overviews:
        in_overview = "None shown"
    else:
        in_overview = "Yes" if any(ours(url) for url in sources) else "No"
    in_top_two = "Yes" if any(ours(url) for url in top_two) else "No"
    needs_revision = "Yes" if "No" in (in_overview, in_top_two) else "No"

    matched = [url for url in everything if ours(url)]
    others = [url for url in everything if clean(url).startswith(OUR_SITE)]
    if matched:
        link = matched[0]
    elif others:
        link = f"{others[0]} (other article)"
    else:
        link = ""
    return in_overview, in_top_two, needs_revision, link


def row(day, client, campus, keyword, city, verdict):
    """One line of the Keyword Check Sheet, in `HEADER`'s order."""
    return [day.isoformat(), client, campus, keyword, city, *verdict]


def revisions(rows):
    """How many of these rows say the article needs a revision."""
    column = HEADER.index("Needs revision")
    return sum(row[column] == "Yes" for row in rows)


def tab_name(day):
    """The tab for the month the check ran, e.g. `Dec 2026`."""
    return day.strftime("%b %Y")


def write(sheet, day, rows):
    """Append `rows` to this month's tab of `sheet`, making the tab if it is missing.

    One append call, so a check that fails never leaves half its rows behind. A new
    tab gets its header in that same call. Returns the tab's name.
    """
    title = tab_name(day)
    tab = next((tab for tab in sheet.worksheets() if tab.title == title), None)
    if tab is None:
        tab = sheet.add_worksheet(title=title, rows=1, cols=len(HEADER))
        rows = [HEADER, *rows]
    tab.append_rows(rows, value_input_option="RAW")
    return title


class Job:
    """One keyword to check, and where it is searched from."""

    def __init__(self, keyword, geo, client="", campus=""):
        self.keyword, self.geo, self.client, self.campus = keyword, geo, client, campus


def latest_deck(slug, seeds=DEFAULT_SEEDS, output=DEFAULT_OUTPUT):
    """A Client's newest Monthly Report on disk, produced or seed, or None.

    Both folders hold one sub-folder per month. A produced deck beats a seed of the
    same month; either way the run never changes a Reported Keyword, so they agree.
    """
    found = [
        (path.parent.name, rank, path)
        for rank, folder in enumerate((seeds, output))
        for path in folder.glob(f"*/{slug}.pptx")
    ]
    return max(found)[2] if found else None


def client_jobs(map_path, seeds=DEFAULT_SEEDS, output=DEFAULT_OUTPUT):
    """(jobs, notes) for every Reported Keyword of one Client, from its latest deck."""
    field_map = json.loads(map_path.read_text(encoding="utf-8"))
    name = field_map.get("client") or map_path.stem
    if field_map.get("needs_a_person"):
        return [], [f"{name}: skipped, its field map says the deck needs a person"]
    deck_path = latest_deck(map_path.stem, seeds, output)
    if deck_path is None:
        return [], [f"{name}: skipped, no Monthly Report for it in {seeds} or {output}"]
    jobs, notes = [], []
    for campus in field_map.get("campuses", []):
        rankings = campus.get("blog_rankings", [])
        if not rankings:
            continue
        geo = campus.get("search_location")
        if not geo:
            notes.append(f"{name}: a Campus has no search_location, so it is skipped")
            continue
        for found in deck.read_rankings(deck_path, rankings):
            if found["problem"]:
                notes.append(f"{name}: {found['problem']}")
                continue
            jobs.append(
                Job(found["values"]["keyword"], geo, name, campus.get("campus") or "")
            )
    return jobs, notes


def find_client(name, field_maps):
    """The field map a Client's name or slug points at, or None."""
    wanted = name.strip().lower()
    for map_path in sorted(field_maps.glob("*.json")):
        if map_path.stem == wanted:
            return map_path
        try:
            client = json.loads(map_path.read_text(encoding="utf-8")).get("client")
        except (OSError, ValueError):
            continue
        if (client or "").strip().lower() == wanted:
            return map_path
    return None


def find_city(city, field_maps):
    """A Campus search_location for a bare city, e.g. `Hyderabad,Telangana,India`.

    Looked up in the Campus locations the field maps already hold, because those are
    the strings Decodo is known to accept. A full location typed with commas is taken
    as it is.
    """
    if "," in city:
        return city.strip()
    wanted = city.strip().lower()
    for map_path in sorted(field_maps.glob("*.json")):
        try:
            campuses = json.loads(map_path.read_text(encoding="utf-8")).get("campuses")
        except (OSError, ValueError):
            continue
        for campus in campuses or []:
            geo = campus.get("search_location") or ""
            if geo.split(",")[0].strip().lower() == wanted:
                return geo
    return None


def pasted_jobs(lines, field_maps, seeds=DEFAULT_SEEDS, output=DEFAULT_OUTPUT):
    """(jobs, problems) for pasted `keyword — Client` or `keyword — city` lines.

    A Client with several Campuses is checked from each Campus's city, one row each.
    Any problem means nothing should be bought: the person is asked once, first.
    """
    jobs, problems = [], []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        last = None
        for last in SEPARATOR.finditer(line):
            pass
        keyword = line[: last.start()].strip() if last else line
        place = line[last.end() :].strip() if last else ""
        if not keyword or not place:
            problems.append(f"no Client or city given for {line!r}")
            continue
        map_path = find_client(place, field_maps)
        if map_path is not None:
            field_map = json.loads(map_path.read_text(encoding="utf-8"))
            campuses = [
                campus
                for campus in field_map.get("campuses", [])
                if campus.get("search_location")
            ]
            if not campuses:
                problems.append(f"{place} has no Campus with a search_location")
            for campus in campuses:
                jobs.append(
                    Job(
                        keyword,
                        campus["search_location"],
                        field_map.get("client") or place,
                        campus.get("campus") or "",
                    )
                )
            continue
        geo = find_city(place, field_maps)
        if geo is None:
            problems.append(
                f"{place!r} is neither a Client nor a city any Campus is in; give the "
                "city as City,State,India"
            )
            continue
        jobs.append(Job(keyword, geo))
    return jobs, problems


def main(argv=None, check=None, open_sheet=None, today=None):
    """The on-demand Keyword Check that `/keyword-check` runs."""
    from sheets import keyword_check as sheet_setup
    from tools import monthly_report as run

    args = _parse_args(argv)
    if args.lines:
        text = (
            sys.stdin.read()
            if str(args.lines) == "-"
            else args.lines.read_text(encoding="utf-8")
        )
        jobs, problems = pasted_jobs(
            text.splitlines(), args.field_maps, args.seeds, args.output
        )
        notes = []
    else:
        if args.client:
            map_path = find_client(args.client, args.field_maps)
            if map_path is None:
                print(f"No Client called {args.client!r} in {args.field_maps}.")
                return 2
            map_paths = [map_path]
        else:
            map_paths = sorted(args.field_maps.glob("*.json"))
        jobs, notes, problems = [], [], []
        for map_path in map_paths:
            got, said = client_jobs(map_path, args.seeds, args.output)
            jobs += got
            notes += said
    if problems:
        print("Nothing was bought. Fix these first:")
        for problem in problems:
            print(f"- {problem}")
        return 2
    if not jobs:
        print("No keywords to check.")
        return 2

    try:
        sheet = (open_sheet or sheet_setup.open_sheet)()
    except sheet_setup.SheetSetupMissing as problem:
        print(f"Nothing was bought: {problem}.")
        return 2

    if check is None:
        from ranking.decodo import parsed as check
    today = today or date.today()
    spend, retries = run.Spend(), run.Retries()

    def check_one(job):
        return run._buy_one(
            lambda keyword, geo, _folder: check(keyword, geo),
            job.keyword,
            job.geo,
            None,
            spend,
            retries,
        )

    with ThreadPoolExecutor(max_workers=run.REQUESTS_AT_ONCE) as pool:
        got = list(pool.map(check_one, jobs))

    rows = []
    for job, (results, failure) in zip(jobs, got):
        if results is None:
            notes.append(
                f"No Keyword Check for {job.keyword!r}: "
                f"{failure or 'the spend cap was reached'}"
            )
            continue
        verdict = judge(job.keyword, results, job.client)
        rows.append(row(today, job.client, job.campus, job.keyword, job.geo, verdict))

    for note in notes:
        print(note)
    tab = None
    if rows:
        try:
            tab = write(sheet, today, rows)
        except Exception as problem:  # noqa: BLE001
            print(f"The Keyword Check Sheet was not written: {problem}")
            return 1
    print(
        f"Checked {run._count(len(rows), 'keyword')}; {revisions(rows)} need a "
        "revision. "
        f"Spent ${spend.total:.4f} over {run._count(spend.requests, 'Decodo request')}."
    )
    print(
        f"Written to the {tab!r} tab of the Keyword Check Sheet."
        if tab
        else "Nothing was written to the Keyword Check Sheet."
    )
    return 0 if len(rows) == len(jobs) else 1


def _parse_args(argv):
    from tools.monthly_report import DEFAULT_FIELD_MAPS

    parser = argparse.ArgumentParser(description="Check keywords into the Keyword Check Sheet.")
    parser.add_argument("--client", help="check only this Client, by name or slug")
    parser.add_argument(
        "--lines",
        type=Path,
        help="a file of `keyword — Client` or `keyword — city` lines, or - for stdin",
    )
    parser.add_argument("--field-maps", type=Path, default=DEFAULT_FIELD_MAPS)
    parser.add_argument("--seeds", type=Path, default=DEFAULT_SEEDS)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    return parser.parse_args(argv)


if __name__ == "__main__":
    raise SystemExit(main())
