"""The Monthly Run: turn each Client's seed Monthly Report into this month's one.

A script, not a model (ADR 0003). Every step of a run lives here.
"""

import argparse
import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

from export import powerpoint
from ranking.decodo import PRICE_PER_REQUEST, DecodoMissing
from tools import crops, deck, keyword_check, master_report, placements, tracking, verify

HERE = Path(__file__).resolve().parent
DEFAULT_FIELD_MAPS = HERE.parent / "context" / "field-maps"
DEFAULT_TRACKING_NAMES = HERE.parent / "context" / "tracking-names.json"
DEFAULT_RUN_LOG = HERE.parent / "memory" / "run-log.md"
RUN_LOG_HEADER = (
    "| date | clients in | done | flagged | failed | note |\n|---|---|---|---|---|---|\n"
)
# Two dollars a run, not five. Decodo's free five dollars is the whole calendar month
# where DataForSEO's was a balance that got topped up (ADR 0016), so a five dollar run
# could eat the month in one go. A run that goes wrong at two dollars has burnt well
# under half of it, and the plan's own ceiling is the backstop: it stops serving rather
# than billing, which is why nothing here tracks spend across runs. Expected spend for
# a whole month is $0.31 to $0.70, so this is a guard against a loop, not a budget.
SPEND_CAP = 2.00
# One line per fetch, in that month's output folder. The half that spends is not the
# half that prints the run's summary, and the summary has to end with what the month
# cost, so the number is written down where the month's other paperwork already is.
SPEND_FILE = "decodo-requests.txt"
# A refusal at Decodo is usually the provider throttling for a moment — "Requests for
# this page type are temporarily limited" — and it clears before a person could notice.
# One more attempt turns that into a screenshot instead of a slide that still shows
# last month's. Budgeted per run, not per keyword: a provider that is down would
# otherwise make a run of 326 keywords sit out 326 pauses.
RETRY_PAUSE_SECONDS = 15
RETRIES_PER_RUN = 10
# How many Decodo requests one Client's fetch keeps in flight. A request is about
# fifty seconds of waiting on Decodo and almost no work here, so four at a time is
# most of a 97 minute fetch gone. Four and not more because the free plan's own
# ceiling is what stops a runaway run, and a wider pool would reach it faster than
# a person could notice (ADR 0025).
REQUESTS_AT_ONCE = 4
# How many Yellow Slate pages one Client's fetch opens at once. Its own number, and a
# smaller one, because a page costs a whole headless browser where a Decodo request
# costs a socket. Two and not four: `yellowslate._ours_only` is a Python callback on
# every single request the page makes, so every browser's assets queue through this one
# process. Measured on the Hyderabad listing, the heaviest page the run opens: one
# browser loads it in 16s, two in 25s each, four cannot load it at all — they report a
# 60 second timeout after six minutes of wall clock, because the driver is too starved
# to count. A timeout costs a Placement slide, so this buys less speed on purpose
# (ADR 0025).
PAGES_AT_ONCE = 2


class UnknownClient(Exception):
    """A Client was named that has no field map."""


class Retries:
    """The second attempts this run may still make, and the wait before each.

    `sleep` is given so the suite can take the same path without waiting.
    """

    def __init__(self, budget=RETRIES_PER_RUN, pause=RETRY_PAUSE_SECONDS, sleep=None):
        self.left = budget
        self.pause = pause
        self.sleep = sleep or time.sleep
        self.lock = threading.Lock()

    def wait(self):
        """True once there is budget for another attempt, having paused for it.

        The budget is taken under the lock and the pause is waited outside it: four
        workers that shared one pause would wait a minute between them for fifteen
        seconds of throttling.
        """
        with self.lock:
            if self.left <= 0:
                return False
            self.left -= 1
        self.sleep(self.pause)
        return True


class Spend:
    """What this run has spent at Decodo, and the stop before it spends more.

    Counted per request attempted, not per screenshot received. The thing a cap exists
    to stop is a loop, and a loop of failing requests that counted nothing would spin
    past any cap for ever. One request buys both the search and the picture (ADR 0016),
    so there is one price and nothing else to add up.
    """

    def __init__(self, cap=SPEND_CAP, price=PRICE_PER_REQUEST):
        self.cap = cap
        self.price = price
        self.requests = 0
        self.capped = False
        self.lock = threading.Lock()

    @property
    def total(self):
        return self.requests * self.price

    def room_for_one_more(self):
        """True while one more request would still leave the run inside its cap."""
        return self.total + self.price <= self.cap

    def take_one(self):
        """Count one request and say whether it may be made.

        Asking and spending in one call, under one lock: four workers that each asked
        "is there room for one more?" and then spent would all be told yes by the same
        last request. False also means the run is capped, so the fetch stops here.
        """
        with self.lock:
            if not self.room_for_one_more():
                self.capped = True
                return False
            self.requests += 1
            return True


class Result:
    """What happened to one Client in this run."""

    def __init__(self, client, slug):
        self.client = client
        self.slug = slug
        self.deck_path = None
        self.pdf_path = None
        self.flags = []
        self.notes = []
        self.skipped = None
        self.already = None
        self.cropped = 0
        self.placed = 0

    @property
    def done(self):
        return self.deck_path is not None and not self.flags

    @property
    def flagged(self):
        return self.deck_path is not None and bool(self.flags)


def main(
    argv=None,
    buy=None,
    take=None,
    cap=SPEND_CAP,
    export=None,
    read_sheet=None,
    check=None,
    open_sheet=None,
):
    args = _parse_args(argv)
    if not args.fetch and args.master_reports is None:
        print("--master-reports is needed to build decks; --fetch does not use it")
        return 2
    crops_path = args.crops or (args.output / args.month / "crops.json")
    try:
        if args.fetch:
            for line in fetch(
                month=args.month,
                seeds=args.seeds,
                field_maps=args.field_maps,
                output=args.output,
                crops_path=crops_path,
                client=args.client,
                buy=buy,
                take=take,
                cap=cap,
                run_log=args.run_log,
                tracking_names=args.tracking_names,
                read_sheet=read_sheet,
                check=check,
                open_sheet=open_sheet,
            ):
                print(line)
            return 0

        results = run(
            month=args.month,
            seeds=args.seeds,
            master_reports=args.master_reports,
            field_maps=args.field_maps,
            output=args.output,
            client=args.client,
            # --fetch wrote this path. A build told nothing reads it anyway, or there
            # would be no way to finish a run except by repeating a path the script
            # chose itself. An explicit --crops that is not there still complains.
            crops_path=crops_path if args.crops or crops_path.exists() else None,
            export=export,
        )
    except UnknownClient as problem:
        print(problem)
        return 2
    except crops.CropsProblem as problem:
        print(problem)
        return 2

    for line in summary_lines(results, _requests_this_month(args.output, args.month)):
        print(line)
    append_run_log(args.run_log, args.month, results)
    # `--client X` names one Client, so a run that skipped it produced nothing the
    # caller asked for, and saying so with an exit code is the difference between a
    # summary and an error. A run of forty-five that skips three still did its job,
    # which is why this is only ever about the named one. Before the seeds became the
    # roster this same input raised `UnknownClient`, and it should stay an error.
    if args.client and all(result.skipped for result in results):
        return 2
    return 0


def fetch(
    month,
    seeds,
    field_maps,
    output,
    crops_path,
    client=None,
    buy=None,
    take=None,
    cap=SPEND_CAP,
    run_log=None,
    retries=None,
    tracking_names=DEFAULT_TRACKING_NAMES,
    read_sheet=None,
    check=None,
    open_sheet=None,
):
    """The first half of a run: buy this month's Ranking Screenshots.

    One screenshot per Reported Keyword, and the keywords are read out of each Client's
    seed Monthly Report, because the previous report is what says what to report on
    (ADR 0006). Writes the crops file the `crop-ranking-screenshots` agent fills in.

    Each keyword is also bought once more as a parsed search for the Keyword Check, and
    the rows go to the Keyword Check Sheet in one append at the end (ADR 0027). Only
    when that sheet opens: a search whose result cannot be saved is not bought.
    """
    if buy is None:
        from ranking.decodo import screenshot as buy
    if take is None:
        from placements.yellowslate import screenshot as take
    if read_sheet is None:
        from tracking.sheet import fetch as read_sheet
    if check is None:
        from ranking.decodo import parsed as check

    spend = Spend(cap=cap)
    retries = retries or Retries()
    waiting, taken, lines, finished, problems = [], [], [], [], []
    sheet, sheet_problem = _open_keyword_check_sheet(open_sheet)
    checks = [] if sheet is not None else None
    # Once per fetch: a fetch that crosses midnight at a month's end must not date its
    # rows in one month and write them to the next month's tab.
    today = date.today()
    to_run = _field_maps_to_run(seeds, field_maps, client)
    for index, map_path in enumerate(to_run):
        if not map_path.exists():
            lines.append(f"{map_path.stem}: skipped, {_no_field_map(map_path)}")
            continue
        field_map = json.loads(map_path.read_text(encoding="utf-8"))
        if field_map.get("needs_a_person"):
            lines.append(f"{field_map['client']}: skipped, {_needs_a_person(field_map)}")
            continue
        clash = _name_clash_complaint(field_map)
        if clash:
            lines.append(f"{field_map['client']}: skipped, {clash}")
            continue
        seed_path = seeds / f"{map_path.stem}.pptx"
        if not seed_path.exists():
            lines.append(
                f"{field_map['client']}: skipped, no seed Monthly Report at {seed_path}"
            )
            continue
        folder = output / month / "screenshots" / map_path.stem
        lines.extend(
            _fetch_one_client(
                field_map,
                map_path.stem,
                seed_path,
                folder,
                buy,
                waiting,
                spend,
                retries,
                problems,
                check,
                checks,
                today,
            )
        )
        if spend.capped:
            lines.extend(
                _cap_lines(
                    spend, field_map["client"], finished, to_run[index + 1 :], waiting
                )
            )
            break
        lines.extend(
            _take_placements(
                field_map,
                map_path.stem,
                seed_path,
                output / month / "placements" / map_path.stem,
                take,
                taken,
                problems,
            )
        )
        finished.append(field_map["client"])

    # Read once for the whole run, not once per Client: it is one HTTP request for
    # every Client's row, and it costs nothing, so a capped run still gets it.
    lines.extend(_read_tracking(month, output, tracking_names, read_sheet))
    # Written even on a capped run: the screenshots already paid for are on disk, and a
    # crops file without them would mean buying them a second time.
    crops.write_blanks(crops_path, month, waiting)
    placements.write(_placements_path(output, month), month, taken)
    _record_requests(output, month, spend.requests)
    lines.extend(_write_keyword_checks(sheet, sheet_problem, checks, today))
    lines.append(
        f"{_count(len(waiting), 'Ranking Screenshot')} waiting to be cropped. Next: "
        f"the crop-ranking-screenshots agent fills in {crops_path}, then run again "
        f"with --crops {crops_path}."
    )
    lines.append(
        f"Spent ${spend.total:.2f} of the ${spend.cap:.2f} one run may spend, over "
        f"{_count(spend.requests, 'Decodo request')}."
    )
    # The half that fails is not the half that writes the log, so a keyword Decodo
    # refused used to live only in whatever terminal the fetch was run in. The deck
    # flags the slide a month later, but it cannot say why the picture is missing.
    if run_log is not None:
        append_fetch_log(run_log, month, len(finished), problems)
    return lines


def _open_keyword_check_sheet(open_sheet):
    """The Keyword Check Sheet and None, or None and why it cannot be written."""
    from sheets import keyword_check as sheet_setup

    try:
        return (open_sheet or sheet_setup.open_sheet)(), None
    except sheet_setup.SheetSetupMissing as problem:
        return None, str(problem)


def _write_keyword_checks(sheet, sheet_problem, checks, today):
    """Append this fetch's Keyword Check rows in one call, and say what it did.

    A sheet that cannot be written costs the rows and not the Monthly Reports: the
    decks are built either way, and the run says plainly that the sheet was not.
    """
    if sheet is None:
        return [f"The Keyword Check Sheet was not written: {sheet_problem}"]
    if not checks:
        return ["Keyword Check: no keywords checked, so nothing was written."]
    try:
        tab = keyword_check.write(sheet, today, checks)
    except Exception as problem:  # noqa: BLE001
        return [
            f"The Keyword Check Sheet was not written: {type(problem).__name__}: "
            f"{problem}"
        ]
    revisions = keyword_check.revisions(checks)
    return [
        f"Keyword Check: {_count(len(checks), 'keyword')} checked, {revisions} "
        f"need a revision, written to the {tab!r} tab of the Keyword Check Sheet."
    ]


def _spend_path(output, month):
    """Where a fetch writes down what it spent, for the build half to read back."""
    return output / month / SPEND_FILE


def _record_requests(output, month, requests):
    """Write down how many Decodo requests this fetch made, for the build's summary.

    Appended rather than written over: a month that needed a second fetch, after a cap
    or a provider outage, spent what both of them spent.
    """
    path = _spend_path(output, month)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as handle:
        print(requests, file=handle)


def _requests_this_month(output, month):
    """Decodo requests across every fetch this month, or None if none is recorded.

    None and zero are different things and the summary says them differently: one is a
    build whose screenshots came from somewhere this run cannot see, the other is a
    fetch that bought nothing. A file nobody can read counts as the first: a run of
    sixty must not stop over the note it keeps about its own spend.
    """
    path = _spend_path(output, month)
    try:
        return sum(int(line) for line in path.read_text(encoding="utf-8").split())
    except (OSError, ValueError):
        return None


def _cap_lines(spend, stopped_in, finished, not_started, waiting):
    """What a run says when it stops because one more request would pass the cap.

    It names the Client it was in the middle of as well as the ones either side of it,
    because a Client half fetched is neither done nor untouched and whoever reads this
    has to know which it was.
    """
    return [
        f"Stopped: this run has spent ${spend.total:.2f} of the ${spend.cap:.2f} one "
        f"run may spend, over {_count(spend.requests, 'Decodo request')}, so it did "
        "not make the next one.",
        f"Finished: {_names(finished)}. Stopped part way through: {stopped_in}. "
        f"Not started: {_names([_client_name(path) for path in not_started])}.",
        f"The {_count(len(waiting), 'Ranking Screenshot')} already bought are kept and "
        "are in the crops file, so none of that money is spent twice.",
    ]


def _names(clients):
    return ", ".join(clients) or "none"


def _client_name(map_path):
    """A Client's own name, read from a field map this run never got to.

    Falls back to the field map's filename, which is also what `--client` takes, rather
    than letting a map it never read turn a clean stop into a traceback.
    """
    try:
        return json.loads(map_path.read_text(encoding="utf-8"))["client"]
    except (OSError, ValueError, KeyError):
        return map_path.stem


def _city_of(search_location):
    """The city whose Yellow Slate listing a `/search` page needs chosen, or None.

    `search_location` is what Decodo searches a keyword from, e.g.
    "Hyderabad,Telangana,India", and its first part is the city whose listing sits at
    `/schools/<city>`. The field map reads it off a `/schools/<city>` link the deck
    itself carries, so the two agree by construction; a Campus without one gets None
    and the browser says so rather than reporting the Campus as having dropped off.
    """
    city = (search_location or "").split(",")[0].strip().lower().replace(" ", "-")
    return city or None


def _placements_path(output, month):
    """Where the fetch half leaves what it found. Nobody fills this one in by hand."""
    return output / month / "placements.json"


def _tracking_path(output, month):
    """Where the fetch half leaves what the Client tracking sheet said (ADR 0026)."""
    return output / month / "tracking.json"


def _read_tracking(month, output, tracking_names, read_sheet):
    """Read the Client tracking sheet and write down what it says about this month.

    One request for the whole run. A sheet that cannot be read costs the notes and not
    the run: forty-five Monthly Reports must not wait on a hand-kept spreadsheet, and
    every number in them comes from the Master Report regardless (ADR 0003). So the
    problem is said out loud in the fetch's own output and the build half carries on
    without it.
    """
    try:
        sheet, tab, year, names = tracking.read_names(tracking_names)
        entries = tracking.for_clients(
            read_sheet(sheet, tab), tracking.month_name(month, year), names
        )
    except tracking.TrackingProblem as problem:
        return [f"The Client tracking sheet was not read: {problem}"]
    path = tracking.write(_tracking_path(output, month), month, sheet, tab, entries)
    rows = sum(len(entry.rows) for entry in entries.values())
    unmapped = [slug for slug, entry in entries.items() if not entry.mapped]
    lines = [
        f"The Client tracking sheet gave {_count(rows, 'row')} for "
        f"{_month_name(month)}, written to {path}."
    ]
    if unmapped:
        lines.append(
            f"{_count(len(unmapped), 'Client')} have no tracking-sheet rows mapped "
            f"and are left out of it: {_names(unmapped)}. Map them in {tracking_names}."
        )
    return lines


def _take_placements(field_map, slug, seed_path, folder, take, taken, problems):
    """Take this month's Placement Screenshot for each of a Client's Placement slides.

    The Placement URL comes out of the seed Monthly Report and is never changed. The
    Campus is handed to the browser as its slug, so it is found wherever it now is on
    that page rather than by its name (ADR 0006).
    """
    lines, wanted = [], []
    for campus in field_map["campuses"]:
        for placement in campus.get("placements", []):
            campus_slug = campus.get("yellowslate_slug")
            if not campus_slug:
                lines.append(
                    f"{field_map['client']}: {_the_campus(field_map, campus)} has no "
                    "yellowslate_slug, so it cannot be found on a Yellow Slate page"
                )
                continue
            try:
                url = deck.read_link(seed_path, placement)
            except deck.FieldMapProblem as problem:
                lines.append(f"{field_map['client']}: {problem}")
                continue
            wanted.append((campus, placement, campus_slug, url))

    # PAGES_AT_ONCE browsers rather than one after another. Each Placement is its own
    # browser on its own page already, and a Placement slide's name is unique within a
    # Client (`_name_clash_complaint` turns the Client away if it is not), so no two of
    # these write the same file.
    def take_one(job):
        campus, placement, campus_slug, url = job
        try:
            return (
                take(
                    url,
                    campus_slug,
                    folder / f"{placement['name']}.png",
                    # A `/search` page lists nothing until a city is chosen, and the
                    # Campus's own search_location is where the run has one.
                    city=_city_of(campus.get("search_location")),
                ),
                None,
            )
        # Any failure at the page costs one slide, never the other Clients.
        except Exception as problem:  # noqa: BLE001
            return None, f"{type(problem).__name__}: {problem}"

    with ThreadPoolExecutor(max_workers=PAGES_AT_ONCE) as pool:
        got_each = list(pool.map(take_one, wanted))

    got = 0
    for (campus, placement, campus_slug, url), (found, problem) in zip(
        wanted, got_each
    ):
        if problem is not None:
            lines.append(
                f"{field_map['client']}: no Placement Screenshot for "
                f"{placement['name']}, {problem}"
            )
            problems.append(
                f"{field_map['client']}: no Placement Screenshot for "
                f"{placement['name']} ({problem})"
            )
            continue
        # The slug the page answered to, which is the field map's unless the page
        # had the Campus under another one. Written down as what was actually used.
        used = (found.slug if found is not None else None) or campus_slug
        taken.append(
            placements.Taken(
                client=slug,
                campus=campus["campus"],
                placement=placement["name"],
                slug=used,
                url=url,
                found=found,
            )
        )
        if found is None:
            lines.append(
                f"{field_map['client']}: {_the_campus(field_map, campus)} was not "
                f"found on any page of {url}"
            )
        else:
            got += 1
            if used != campus_slug:
                lines.append(
                    f"{field_map['client']}: {url} has no {campus_slug}, which is "
                    f"this Campus's yellowslate_slug; it calls the Campus {used}, "
                    "and that is what the picture was taken of"
                )
    if any(campus.get("placements") for campus in field_map["campuses"]):
        lines.append(
            f"{field_map['client']}: {_count(got, 'Placement Screenshot')} taken"
        )
    return lines


def _buy_one(buy, keyword, geo, folder, spend, retries):
    """One Decodo request (a Ranking Screenshot, or a Keyword Check's parsed search),
    trying a second time when the first is refused.

    Returns the path, or None and what went wrong on the last attempt, or None and no
    failure when the cap had no room for this keyword at all. Both attempts are counted
    against the cap, because both are billed whether or not a picture comes back. A
    machine with no Decodo CLI is never retried: that is not a refusal that waiting
    mends.
    """
    failure = None
    while True:
        if not spend.take_one():
            # No room left in the cap for this keyword: None and no failure, so the
            # caller knows this is the cap stopping and not Decodo refusing.
            return None, failure
        try:
            return buy(keyword, geo, folder), None
        except DecodoMissing as problem:
            return None, f"{type(problem).__name__}: {problem}"
        except Exception as problem:  # noqa: BLE001
            failure = f"{type(problem).__name__}: {problem}"
        if not spend.room_for_one_more() or not retries.wait():
            return None, failure


def _fetch_one_client(
    field_map,
    slug,
    seed_path,
    folder,
    buy,
    waiting,
    spend,
    retries,
    problems,
    check=None,
    checks=None,
    today=None,
):
    lines, wanted = [], []
    for campus in field_map["campuses"]:
        rankings = campus.get("blog_rankings", [])
        if not rankings:
            continue
        geo = campus.get("search_location")
        if not geo:
            lines.append(
                f"{field_map['client']}: {_the_campus(field_map, campus)} has no "
                "search_location, so its keywords cannot be searched from the "
                "right city"
            )
            continue
        for ranking, found in zip(rankings, deck.read_rankings(seed_path, rankings)):
            if found["problem"]:
                lines.append(f"{field_map['client']}: {found['problem']}")
                continue
            wanted.append((ranking, found["values"]["keyword"], geo, campus))
    # A Blog Placement gets a Blog Ranking slide of its own above it, so its keyword
    # is bought like any other. A Campus with no search location was named above.
    for entry, keyword, campus in blog_placement_rankings(seed_path, field_map):
        if campus.get("search_location"):
            wanted.append((entry, keyword, campus["search_location"], campus))

    # Every keyword of this Client is asked for at once, REQUESTS_AT_ONCE of them in
    # flight. The cap, not the loop, is what stops a capped run now: `take_one` hands
    # out the room under a lock, and a keyword it refuses comes back bought by nobody.
    # Grouped by keyword rather than one worker per keyword, because Decodo names the
    # file it writes after the keyword alone: two Campuses reporting the same keyword
    # write the same path, and in parallel they would write it over each other.
    # shortcut: that also means the second Campus keeps the first one's picture even
    # though its city differs; split the folder per Campus if a Client ever needs both.
    groups = {}
    for job in wanted:
        groups.setdefault(job[1], []).append(job)

    def buy_group(group):
        return [
            (
                _buy_one(buy, keyword, geo, folder, spend, retries),
                # The Keyword Check covers Reported Keywords only, and a Blog
                # Placement's keyword is not one.
                None
                if checks is None or ranking.get("added")
                else _buy_one(
                    lambda k, g, _folder: check(k, g), keyword, geo, folder, spend, retries
                ),
            )
            for ranking, keyword, geo, _ in group
        ]

    with ThreadPoolExecutor(max_workers=REQUESTS_AT_ONCE) as pool:
        got = {
            keyword: iter(results)
            for keyword, results in zip(groups, pool.map(buy_group, groups.values()))
        }

    bought = 0
    for ranking, keyword, geo, campus in wanted:
        (image_path, failure), parsed = next(got[keyword])
        if parsed is not None:
            results, check_failure = parsed
            if results is not None:
                checks.append(
                    keyword_check.row(
                        today,
                        field_map["client"],
                        campus.get("campus") or "",
                        keyword,
                        geo,
                        keyword_check.judge(keyword, results),
                    )
                )
            elif check_failure is not None:
                lines.append(
                    f"{field_map['client']}: no Keyword Check for {keyword!r}, "
                    f"{check_failure}"
                )
        if image_path is None:
            # No failure means the cap stopped this one, and a capped run says so once
            # in its own lines rather than per keyword.
            if failure is not None:
                # Any failure at the provider costs one keyword, never the other 325.
                lines.append(
                    f"{field_map['client']}: no screenshot for {keyword!r}, {failure}"
                )
                problems.append(
                    f"{field_map['client']}: no Ranking Screenshot for {keyword!r} "
                    f"({failure})"
                )
            continue
        waiting.append((slug, ranking["name"], keyword, image_path))
        bought += 1
    lines.append(
        f"{field_map['client']}: {_count(bought, 'Ranking Screenshot')} fetched"
    )
    return lines


def run(
    month,
    seeds,
    master_reports,
    field_maps,
    output,
    client=None,
    crops_path=None,
    export=None,
):
    """Produce one Monthly Report per Client and check each one."""
    decided = crops.read(crops_path) if crops_path else {}
    record_path = _placements_path(output, month)
    found = placements.read(record_path) if record_path.exists() else {}
    last_month = _last_months_placements(output, month)
    tracked = _this_months_tracking(output, month)
    return [
        _one_client(
            month,
            seeds,
            master_reports,
            map_path,
            output,
            decided,
            found,
            last_month,
            tracked,
            export or powerpoint.to_pdf,
            # Naming one Client is how a deck that failed review is redone, so it is
            # the one run that writes over a Monthly Report already on disk.
            redo=bool(client),
        )
        for map_path in _field_maps_to_run(seeds, field_maps, client)
    ]


def _last_months_placements(output, month):
    """Where each Campus sat on its Yellow Slate page last month, to compare against.

    Last month's run left it in last month's output folder, so there is nothing to keep
    in sync and nothing extra to pass in: a first run has nothing to compare with and
    says nothing about slips. Missing or unreadable costs the comparison and not the
    run, because sixty Monthly Reports must not wait on last month's paperwork.
    """
    try:
        return placements.read(_placements_path(output, _previous_month(month)))
    except (ValueError, placements.PlacementsProblem):
        return {}


def _this_months_tracking(output, month):
    """What the fetch half read out of the Client tracking sheet, or nothing.

    Missing or unreadable costs the notes and not the run, for the reason given in
    `_read_tracking`: a run whose fetch half never reached the sheet still produces
    every Monthly Report, it just says nothing about this month's blogs.
    """
    try:
        return tracking.read(_tracking_path(output, month))
    except tracking.TrackingProblem:
        return {}


def _previous_month(month):
    """The month before this one, as YYYY-MM."""
    year, number = (int(part) for part in month.split("-"))
    return f"{year - 1}-12" if number == 1 else f"{year}-{number - 1:02d}"


def _one_client(
    month,
    seeds,
    master_reports,
    map_path,
    output,
    decided,
    found,
    last_month,
    tracked,
    export,
    redo=False,
):
    # The seeds say who the Clients are, so a Client can reach here with no field map
    # written yet. Named by its slug, which is what `--client` takes and what the file
    # to write is called.
    if not map_path.exists():
        result = Result(map_path.stem, map_path.stem)
        result.skipped = _no_field_map(map_path)
        return result

    field_map = json.loads(map_path.read_text(encoding="utf-8"))
    result = Result(field_map["client"], map_path.stem)

    # Asked before anything reads `campuses`, because a map that says a deck needs a
    # person has none: a guessed map would repeat its guess every month, so the deck
    # is left for a person instead (ADR 0011).
    if field_map.get("needs_a_person"):
        result.skipped = _needs_a_person(field_map)
        return result

    clash = _name_clash_complaint(field_map)
    if clash:
        result.skipped = clash
        return result

    out_path = output / month / f"{map_path.stem}.pptx"
    # Asked before the inputs are, because a Client that already has this month's
    # Monthly Report needs none of them: a run of sixty that stopped half way is
    # carried on by typing the same command again, and nothing already produced and
    # perhaps already reviewed is written over. `--client` is the way back in.
    #
    # Both files, because a deck whose export failed has nothing anybody can send, and
    # a run that called it done would hide the one thing the last run flagged. A PDF
    # merely older than its deck is left alone on purpose: that is a reviewer who has
    # corrected a Flagged Report by hand and has still to export it (ADR 0012), and
    # rebuilding from the seed would throw their work away.
    if out_path.exists() and out_path.with_suffix(".pdf").exists() and not redo:
        result.already = out_path
        return result

    seed_path = seeds / f"{map_path.stem}.pptx"
    # The month is part of the path on purpose: an export carries no date of its own, so
    # a flat folder would let last month's file be used again without anything noticing.
    export_path = master_reports / month / f"{map_path.stem}.csv"
    for what, path in (("seed Monthly Report", seed_path), ("Master Report", export_path)):
        if not path.exists():
            result.skipped = f"no {what} at {path}{_but_the_folder_holds(path)}"
            return result

    out_path = deck.copy_seed(seed_path, out_path)
    try:
        writes = _writes(field_map, export_path, month)
        ranking_writes, cropped, flags = _rankings(
            out_path,
            field_map,
            map_path.stem,
            decided,
            blog_placement_rankings(out_path, field_map),
        )
        # Only a Blog Placement whose screenshot came through gets its slide: one
        # added without it would show some other keyword's picture.
        deck.add_ranking_slides(
            out_path, [ranking for ranking, _ in ranking_writes if ranking.get("added")]
        )
        to_place, placement_flags = _placements(
            field_map, map_path.stem, found, last_month
        )
        deck.write_fields(out_path, writes + ranking_writes)
        uncropped = deck.place_ranking_screenshots(out_path, cropped)
        unplaced = deck.place_placement_screenshots(out_path, to_place)
        extra_flags, extra_notes = _campus_extras(
            out_path, field_map, export_path, tracked.get(map_path.stem)
        )
        deck.put_added_slides_in_place(out_path)
    except (master_report.MasterReportProblem, deck.FieldMapProblem) as problem:
        out_path.unlink(missing_ok=True)
        result.skipped = str(problem)
        return result

    result.deck_path = out_path
    result.notes = _campuses_with_no_block(field_map, export_path)
    said = tracked.get(map_path.stem)
    complaint = said.complaint(_month_name(month)) if said else None
    if complaint:
        result.notes.append(complaint)
    result.notes.extend(extra_notes)
    result.cropped = len(cropped) - len(uncropped)
    result.placed = len(to_place) - len(unplaced)
    result.pdf_path, export_flags = _export(out_path, export)
    result.flags = (
        flags
        + placement_flags
        + uncropped
        + unplaced
        + extra_flags
        + export_flags
        + verify.check(out_path, seed_path, field_map, export_path)
    )
    return result


def _export(deck_path, export):
    """The PDF a person sends, and a flag for a deck that did not get one (ADR 0012).

    A run that produced the deck but could not export it is flagged rather than left
    quietly without the only file anybody is going to send. The file is looked for
    afterwards as well, because last build's PDF sitting beside the deck is not proof
    this build exported one, and a reviewer sending that would send last month's.
    """
    try:
        export(deck_path)
    # Whatever PowerPoint does wrong costs one Client's PDF, never the other 59.
    except Exception as problem:  # noqa: BLE001
        return None, [
            f"the deck was produced but could not be exported to PDF, "
            f"{type(problem).__name__}: {problem}, so there is no file to send"
        ]
    pdf_path = verify.this_decks_pdf(deck_path)
    if pdf_path is None:
        return None, [
            "the deck was produced but no PDF of it appeared beside it, so there is "
            "no file to send"
        ]
    return pdf_path, []


def _rankings(deck_path, field_map, slug, decided, added=()):
    """This month's Blog Ranking text and pictures, plus a flag per keyword without one.

    The Reported Keyword is read back out of the deck and never changed: swapping one
    is a human decision made outside the run.
    """
    writes, cropped, flags = [], [], []
    rankings = [
        ranking
        for campus in field_map["campuses"]
        for ranking in campus.get("blog_rankings", [])
    ]
    pairs = list(zip(rankings, deck.read_rankings(deck_path, rankings))) + [
        (entry, {"problem": None, "values": {"keyword": keyword}})
        for entry, keyword, _ in added
    ]
    for ranking, found in pairs:
        # A slide the run would have added is not in the deck to keep a picture on.
        kept = (
            "no Blog Ranking slide was added above its Blog Placement"
            if ranking.get("added")
            else "that slide still shows the seed's picture"
        )
        if found["problem"]:
            flags.append(found["problem"])
            continue
        keyword = found["values"]["keyword"]
        where = (slug, ranking["name"])
        if where not in decided:
            flags.append(
                f"the Ranking Screenshot for {keyword!r} was not cropped, so {kept}"
            )
            continue
        crop = decided[where]
        # Said apart from a crop nobody got to, because this one is not work left
        # undone: Yellow Slate has gone from the results for a keyword the Client is
        # still reported on, which is a person's cue to consider swapping it.
        if crop is None:
            flags.append(
                f"Yellow Slate is not in this month's Google results for {keyword!r}, "
                f"so there was nothing to crop and {kept}"
            )
            continue
        # The crops file was written by an earlier half of this run. If someone swapped a
        # Reported Keyword in between, its screenshot is of the old keyword, and placing
        # it would put a picture of the wrong search on the slide and say nothing.
        if crop.keyword != keyword:
            flags.append(
                f"the Ranking Screenshot decided for {crop.keyword!r} does not match "
                f"{keyword!r}, which the deck now asks for, so it was not placed"
            )
            continue
        try:
            picture = crops.cut(crop.image.read_bytes(), crop)
        except (OSError, crops.CropsProblem) as problem:
            flags.append(f"the Ranking Screenshot for {keyword!r} is unusable: {problem}")
            continue
        writes.append((ranking, {"keyword": keyword, "label": crop.label}))
        cropped.append((ranking, picture, crop))
    return writes, cropped, flags


def blog_placement_rankings(deck_path, field_map):
    """A Blog Ranking slide to add above each Blog Placement slide, and its keyword.

    Yellow Slate asked on 2026-12-23 for the blog a Campus is placed in to be shown
    ranking as well, on a slide just above the Placement slide, made the same way as
    every other Blog Ranking slide. The keyword is the one the Placement slide already
    names. Each comes back as (entry, keyword, campus), where the entry is a copy of
    the Campus's first Blog Ranking entry, so the copied slide's shapes are found by
    the same ids. Both halves of the run call this, so the name the fetch half buys a
    screenshot under is the name the build half looks it up by.

    A Placement already sitting under a Blog Ranking slide has one, as National Centre
    for Excellence's decks do, and gets no second.
    """
    every = [r for c in field_map["campuses"] for r in c.get("blog_rankings", [])]
    if not every:
        return []
    below_one = {ranking["slide"] + 1 for ranking in every}
    wanted = []
    for campus in field_map["campuses"]:
        source = (campus.get("blog_rankings") or every)[0]
        candidates = [
            placement
            for placement in campus.get("placements", [])
            if placement["slide"] not in below_one
        ]
        for placement, keyword in zip(
            candidates, deck.read_blog_placements(deck_path, candidates)
        ):
            if keyword is None:
                continue
            entry = {
                **source,
                "name": f"{placement['name']}_ranking",
                "added": True,
                "copy_of": source["slide"],
                "before": placement["slide"],
            }
            wanted.append((entry, keyword, campus))
    return wanted


def _campus_extras(deck_path, field_map, export_path, said):
    """Each Campus's Total Visibility and Interview links, written into the deck.

    Returns (flags, notes). A Total Visibility the export cannot add up is a flag,
    because the deck then carries last month's figure. Interview links follow the
    tracking sheet's own rule (ADR 0026): what it is missing is a note, never a flag.
    """
    several = len(field_map["campuses"]) > 1
    whose = (
        tracking.whose_campus(
            [row.name for row in said.rows],
            [campus["campus"] for campus in field_map["campuses"]],
        )
        if several and said is not None
        else {}
    )
    wanted, flags = {}, []
    for index, campus in enumerate(field_map["campuses"]):
        called = _the_campus(field_map, campus)
        values = {}
        try:
            values["total_visibility"] = master_report.read_visibility(
                export_path, campus["campus"]
            )
        except master_report.CampusMissing:
            pass  # The checking step already flags a Campus with no row.
        except master_report.MasterReportProblem as problem:
            flags.append(
                f"{called}: Total Visibility still shows the seed's figure: {problem}"
            )
        if said is not None and said.mapped:
            values["interviews"] = _interview_links(campus, said, whose, several)
        wanted[index] = values
    notes = [
        f"{_the_campus(field_map, field_map['campuses'][index])}: {note}"
        if several
        else note
        for index, note in deck.fill_campus_extras(deck_path, field_map, wanted)
    ]
    return flags, notes


def _interview_links(campus, said, whose, several):
    """This Campus's interview links from the tracking sheet, or None when none of
    the Client's sheet rows names this Campus."""
    rows = said.rows
    if several:
        rows = [row for row in rows if whose.get(row.name) == campus["campus"]]
        if not rows:
            return None
    # The same video is sometimes pasted twice into one cell.
    return list(dict.fromkeys(link for row in rows for link in row.interview_links))


def _placements(field_map, slug, found, last_month):
    """This month's Placement Screenshots, plus a flag per Campus worth looking at.

    A Campus the browser could not find on any page of its Yellow Slate page keeps the
    seed's picture: a slide showing some other school would say less than nothing. One
    that was found, but lower than last month, gets this month's picture and a flag.
    """
    to_place, flags, said = [], [], set()
    for campus in field_map["campuses"]:
        called = _the_campus(field_map, campus)
        for placement in campus.get("placements", []):
            where = found.get((slug, placement["name"]))
            if where is None:
                flags.append(
                    f"no Placement Screenshot was taken for {called} on the "
                    f"{placement['name']} slide, so it still shows the seed's picture"
                )
                continue
            if not where.found:
                flags.append(
                    f"{called} was not found on any page of {where.url}, so "
                    f"the slide for {placement['name']} still shows the seed's picture"
                )
                continue
            # Once per Campus, not once per slide: one wrong slug is one edit.
            wanted = campus.get("yellowslate_slug")
            if where.slug and wanted and where.slug != wanted and wanted not in said:
                said.add(wanted)
                flags.append(
                    f"{called}'s yellowslate_slug is {wanted}, which Yellow Slate's "
                    f"pages do not use; they call this Campus {where.slug}, and that "
                    "is what this month's Placement Screenshots are of, so correct "
                    "the field map before next month"
                )
            flags.extend(
                _slip_complaints(
                    called,
                    where,
                    last_month.get((slug, placement["name"])),
                )
            )
            try:
                to_place.append((placement, where.image.read_bytes()))
            except OSError as problem:
                flags.append(
                    f"the Placement Screenshot for {placement['name']} is unusable: "
                    f"{problem}"
                )
    return to_place, flags


def _the_campus(field_map, campus):
    """What to call a Campus in a flag. A single-Campus deck names none (ADR 0011)."""
    return campus.get("campus") or field_map["client"]


def _slip_complaints(campus, now, before):
    """What has got worse about where this Campus sits on its Yellow Slate page.

    Only a move for the worse is said. A Campus that has climbed, or sits exactly where
    it did, needs nobody to look at it, and a flag per Campus per month that said so
    would bury the sixty that matter.

    A Placement whose URL changed between the two months is not compared: page three of
    one listing says nothing about page one of another.
    """
    if before is None or not before.found or before.url != now.url:
        return []
    if now.page > before.page:
        return [
            f"{campus} has slipped to page {now.page} of {now.url}, from page "
            f"{before.page} last month"
        ]
    if now.page == before.page and now.position > before.position:
        return [
            f"{campus} has slipped from position {before.position} to position "
            f"{now.position} on page {now.page} of {now.url}"
        ]
    return []


def _writes(field_map, export_path, month):
    """Every (field, values) pair this Client's deck needs, in field map order.

    A Campus Block whose Campus has no row in this month's export is written nothing
    at all: it keeps the seed's numbers and the checking step flags the Monthly Report
    for a person. Half-filling the block, or filling it from the Campus above it,
    would both reach a Client looking finished.

    `month` rides along with the Lead figures so that a Leads table with a `Month`
    heading gets this month's name instead of keeping the seed's. No field map points
    at that cell, so nothing else would ever write it.
    """
    writes = []
    for campus in field_map["campuses"]:
        try:
            values = master_report.read_campus(export_path, campus["campus"])
        except master_report.CampusMissing:
            continue
        values = {**values, "month": _month_name(month)}
        # `.get`, because a Campus Block need not have a Lead slide: Global Edge
        # School's Vasanthnagar block goes straight from its title to Visibility.
        writes.extend((field, values) for field in campus.get("fields", []))
    return writes


def _but_the_folder_holds(path):
    """What the folder does hold, when the file the run wanted is not in it.

    The file name is the join (ADR 0026), so an export saved under the CRM's own
    download name is skipped with this month's numbers sitting in the folder. Naming
    the files that are there turns "but I gave you the export" into a rename.
    """
    try:
        others = sorted(other.name for other in path.parent.glob(f"*{path.suffix}"))
    except OSError:
        return ""
    if not others:
        return "" if path.parent.is_dir() else f"; {path.parent} does not exist"
    return f"; that folder holds {', '.join(others)}, and the file name is the join"


def _month_name(month):
    """"2026-11" as the decks write it: the month's name, lowercase.

    Lowercase because that is how the two decks on disk with a Month cell have it, and
    `_keep_padding` puts back whatever spacing the cell had.
    """
    return date.fromisoformat(f"{month}-01").strftime("%B").lower()


def _campuses_with_no_block(field_map, export_path):
    """A note per Campus the export carries that this Client's field map does not cover.

    The field map says which Campus Blocks a deck has (ADR 0011) and the run adds no
    Campus Block, so a branch the CRM has and the map does not is something for a person to
    decide about: either the Client's deck has no block for it, or the map is short one.
    Saying nothing would let a Campus go unreported for months.
    """
    try:
        carried = master_report.campuses(export_path)
    except master_report.MasterReportProblem:
        return []
    # A Campus Block whose deck never names its Campus covers the export's only one,
    # the same way `master_report.read_campus` reads it. Without this every such
    # Client would be told its one Campus has no Campus Block.
    reported = {campus["campus"] for campus in field_map["campuses"]}
    if None in reported and len(carried) == 1:
        reported = (reported - {None}) | {carried[0]}
    return [
        f"the Master Report also has {campus}, which this Client's field map has no "
        "Campus Block for, so nothing was reported for it"
        for campus in carried
        if campus not in reported
    ]


def _name_clash_complaint(field_map):
    """The complaint about a field map naming two slides alike, or None.

    A Ranking or Placement name is how the two halves of a run find each other's
    work: the picture is saved under it and looked up by it. Two Campuses sharing a
    name would quietly put one Campus's screenshot on another Campus's slide, which is
    the one mistake a Client with several Campuses must not be able to make.
    """
    seen = set()
    for campus in field_map["campuses"]:
        entries = campus.get("blog_rankings", []) + campus.get("placements", [])
        for entry in entries:
            # A slide with no name at all is one of them, and it reads the same way:
            # two of those would be looked up as each other.
            name = entry.get("name")
            if name in seen:
                return (
                    f"two slides in the field map are both named {name!r}, so one "
                    "Campus's screenshots would land on another Campus's slides"
                )
            seen.add(name)
    return None


def _needs_a_person(field_map):
    """What both halves of a run say about a deck a field map refuses to describe.

    One definition, for the same reason as `_no_field_map`: the two halves wording it
    differently would read as two different problems.
    """
    return (
        f"its field map says this deck needs a person: {field_map['needs_a_person']}"
    )


def _no_field_map(map_path):
    """What both halves of a run say about a Client whose map is not written yet.

    One definition, because it is the commonest thing a run of sixty now says and the
    two halves saying it differently would read as two different problems.
    """
    return f"no field map at {map_path}. Write one with the field-map skill"


def _field_maps_to_run(seeds, field_maps, client):
    """Every Client this run is about, as the path its field map has or would have.

    The seeds are the roster, not the field maps. A Client whose seed Monthly Report
    is on disk but whose field map has not been written yet is a Client the run has to
    name: before this the only list of Clients the repo had was the field maps
    themselves, so a Client without one was not skipped, it was unseen (issue 09).

    A field map with no seed beside it is still in the list, because that is how a run
    pointed at the wrong month's folder says so rather than falling quiet.
    """
    if client:
        chosen = field_maps / f"{client}.json"
        if not chosen.exists() and not (seeds / f"{client}.pptx").exists():
            raise UnknownClient(
                f"no field map for {client} at {chosen}, and no seed Monthly Report "
                f"for it in {seeds} either"
            )
        return [chosen]
    # `~$...` is the lock file PowerPoint leaves beside a deck somebody has open, and
    # the seeds folder holds real Monthly Reports that people do open. Reading one as a
    # Client would put an invented slug in the summary every time.
    slugs = {
        path.stem for path in seeds.glob("*.pptx") if not path.name.startswith("~$")
    }
    slugs |= {path.stem for path in field_maps.glob("*.json")}
    return [field_maps / f"{slug}.json" for slug in sorted(slugs)]


def summary_lines(results, requests=None):
    """One plain-English line per Client, then the run's totals, then its spend."""
    lines = []
    for result in results:
        if result.skipped:
            line = f"{result.client}: skipped, {result.skipped}"
        elif result.already:
            line = (
                f"{result.client}: left alone, this month's Monthly Report is already "
                f"at {result.already}. Redo it with --client {result.slug}"
            )
        elif result.flags:
            line = (
                f"{result.client}: flagged, {'; '.join(result.flags)}. "
                f"Kept at {result.deck_path}"
            )
        else:
            line = f"{result.client}: done, no flags. {result.deck_path}"
        lines.append(" ".join([line] + [f"Also: {note}." for note in result.notes]))
    lines.append(
        f"{_count(len(results), 'Client')} in, {sum(r.done for r in results)} done, "
        f"{sum(r.flagged for r in results)} flagged, "
        f"{sum(bool(r.skipped) for r in results)} skipped, "
        f"{sum(bool(r.already) for r in results)} already done. "
        f"{_count(sum(r.cropped for r in results), 'Ranking Screenshot')} placed, "
        f"{_count(sum(r.placed for r in results), 'Placement Screenshot')} placed."
    )
    if requests is None:
        lines.append(
            "No Decodo spend is recorded for this month: no --fetch has written a "
            "readable record to this output folder."
        )
    else:
        lines.append(
            f"Spent ${requests * PRICE_PER_REQUEST:.2f} at Decodo this month, over "
            f"{_count(requests, 'Decodo request')}."
        )
    return lines


def append_fetch_log(run_log, month, clients_in, problems):
    """One row per fetch, in the same table, saying what the provider would not give.

    Marked "fetch" in the note, because the done and flagged columns belong to the
    half that builds decks and a reader seeing zeros would otherwise read a disaster.
    """
    note = f"{month} fetch: " + (
        "; ".join(problems) if problems else "nothing refused"
    )
    row = (
        f"| {date.today().isoformat()} | {clients_in} | - | - | "
        f"{len(problems)} | {note} |\n"
    )
    _append_row(run_log, row)


def append_run_log(run_log, month, results):
    """One row per run: date, clients in, done, flagged, failed, note.

    The note says what broke and what the next run should do differently, and nothing
    else. What came out is in the output folder and in the summary the run just
    printed, and a log that repeated those would be read every month for news it does
    not carry.
    """
    skipped = [r for r in results if r.skipped]
    no_pdf = [r for r in results if r.deck_path and r.pdf_path is None]
    broke = [
        f"{r.client}: {r.skipped}, so redo it with --client {r.slug} once that is "
        "sorted out"
        for r in skipped
    ]
    if no_pdf:
        broke.append(
            f"{_count(len(no_pdf), 'deck')} came out with no PDF to send "
            f"({_names([r.client for r in no_pdf])}): check PowerPoint is installed on "
            "this machine and can open a deck, then redo those Clients"
        )
    note = f"{month}: " + (". ".join(broke) if broke else "nothing broke")
    row = (
        f"| {date.today().isoformat()} | {len(results)} | "
        f"{sum(r.done for r in results)} | {sum(r.flagged for r in results)} | "
        f"{len(skipped)} | {note} |\n"
    )
    _append_row(run_log, row)


def _append_row(run_log, row):
    existed = run_log.exists()
    with open(run_log, "a", encoding="utf-8") as handle:
        if not existed:
            handle.write(RUN_LOG_HEADER)
        handle.write(row)


def _count(number, word):
    return f"{number} {word}" if number == 1 else f"{number} {word}s"


def _parse_args(argv):
    parser = argparse.ArgumentParser(description="Produce this month's Monthly Reports.")
    parser.add_argument("--month", required=True, help="the month to report on, YYYY-MM")
    parser.add_argument("--seeds", type=Path, required=True, help="folder of seed .pptx")
    parser.add_argument(
        "--master-reports",
        type=Path,
        required=False,
        help="folder of exports, one sub-folder per month: <folder>/YYYY-MM/<client>.csv",
    )
    parser.add_argument("--field-maps", type=Path, default=DEFAULT_FIELD_MAPS)
    parser.add_argument(
        "--tracking-names",
        type=Path,
        default=DEFAULT_TRACKING_NAMES,
        help="the checked map from Client to Client-tracking-sheet School Name",
    )
    parser.add_argument("--output", type=Path, default=Path("output"))
    parser.add_argument("--run-log", type=Path, default=DEFAULT_RUN_LOG)
    parser.add_argument("--client", help="redo one Client, named as its field map is")
    parser.add_argument(
        "--fetch",
        action="store_true",
        help="buy this month's Ranking Screenshots and write the crops file, then stop",
    )
    parser.add_argument(
        "--crops",
        type=Path,
        help="the crops file the crop-ranking-screenshots agent filled in",
    )
    return parser.parse_args(argv)


if __name__ == "__main__":
    raise SystemExit(main())
