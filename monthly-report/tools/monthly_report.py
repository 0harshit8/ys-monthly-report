"""The Monthly Run: turn each Client's seed Monthly Report into this month's one.

A script, not a model (ADR 0003). Every step of a run lives here.
"""

import argparse
import json
from datetime import date
from pathlib import Path

from export import powerpoint
from ranking.decodo import PRICE_PER_REQUEST
from tools import crops, deck, master_report, placements, verify

HERE = Path(__file__).resolve().parent
DEFAULT_FIELD_MAPS = HERE.parent / "context" / "field-maps"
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


class UnknownClient(Exception):
    """A Client was named that has no field map."""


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

    @property
    def total(self):
        return self.requests * self.price

    def room_for_one_more(self):
        """True while one more request would still leave the run inside its cap."""
        return self.total + self.price <= self.cap

    def count_one(self):
        self.requests += 1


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


def main(argv=None, buy=None, take=None, cap=SPEND_CAP, export=None):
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
):
    """The first half of a run: buy this month's Ranking Screenshots.

    One screenshot per Reported Keyword, and the keywords are read out of each Client's
    seed Monthly Report, because the previous report is what says what to report on
    (ADR 0006). Writes the crops file the `crop-ranking-screenshots` agent fills in.
    """
    if buy is None:
        from ranking.decodo import screenshot as buy
    if take is None:
        from placements.yellowslate import screenshot as take

    spend = Spend(cap=cap)
    waiting, taken, lines, finished = [], [], [], []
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
                field_map, map_path.stem, seed_path, folder, buy, waiting, spend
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
            )
        )
        finished.append(field_map["client"])

    # Written even on a capped run: the screenshots already paid for are on disk, and a
    # crops file without them would mean buying them a second time.
    crops.write_blanks(crops_path, month, waiting)
    placements.write(_placements_path(output, month), month, taken)
    _record_requests(output, month, spend.requests)
    lines.append(
        f"{_count(len(waiting), 'Ranking Screenshot')} waiting to be cropped. Next: "
        f"the crop-ranking-screenshots agent fills in {crops_path}, then run again "
        f"with --crops {crops_path}."
    )
    lines.append(
        f"Spent ${spend.total:.2f} of the ${spend.cap:.2f} one run may spend, over "
        f"{_count(spend.requests, 'Decodo request')}."
    )
    return lines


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


def _placements_path(output, month):
    """Where the fetch half leaves what it found. Nobody fills this one in by hand."""
    return output / month / "placements.json"


def _take_placements(field_map, slug, seed_path, folder, take, taken):
    """Take this month's Placement Screenshot for each of a Client's Placement slides.

    The Placement URL comes out of the seed Monthly Report and is never changed. The
    Campus is handed to the browser as its slug, so it is found wherever it now is on
    that page rather than by its name (ADR 0006).
    """
    lines, got = [], 0
    for campus in field_map["campuses"]:
        for placement in campus.get("placements", []):
            campus_slug = campus.get("yellowslate_slug")
            if not campus_slug:
                lines.append(
                    f"{field_map['client']}: {campus['campus']} has no "
                    "yellowslate_slug, so it cannot be found on a Yellow Slate page"
                )
                continue
            try:
                url = deck.read_link(seed_path, placement)
            except deck.FieldMapProblem as problem:
                lines.append(f"{field_map['client']}: {problem}")
                continue
            try:
                found = take(url, campus_slug, folder / f"{placement['name']}.png")
            # Any failure at the page costs one slide, never the other Clients.
            except Exception as problem:  # noqa: BLE001
                lines.append(
                    f"{field_map['client']}: no Placement Screenshot for "
                    f"{placement['name']}, {type(problem).__name__}: {problem}"
                )
                continue
            taken.append(
                placements.Taken(
                    client=slug,
                    campus=campus["campus"],
                    placement=placement["name"],
                    slug=campus_slug,
                    url=url,
                    found=found,
                )
            )
            if found is None:
                lines.append(
                    f"{field_map['client']}: {campus['campus']} was not found on any "
                    f"page of {url}"
                )
            else:
                got += 1
    if any(campus.get("placements") for campus in field_map["campuses"]):
        lines.append(
            f"{field_map['client']}: {_count(got, 'Placement Screenshot')} taken"
        )
    return lines


def _fetch_one_client(field_map, slug, seed_path, folder, buy, waiting, spend):
    lines, bought = [], 0
    for campus in field_map["campuses"]:
        rankings = campus.get("blog_rankings", [])
        if not rankings:
            continue
        geo = campus.get("search_location")
        if not geo:
            lines.append(
                f"{field_map['client']}: {campus['campus']} has no search_location, "
                "so its keywords cannot be searched from the right city"
            )
            continue
        for ranking, found in zip(rankings, deck.read_rankings(seed_path, rankings)):
            if found["problem"]:
                lines.append(f"{field_map['client']}: {found['problem']}")
                continue
            keyword = found["values"]["keyword"]
            if not spend.room_for_one_more():
                spend.capped = True
                break
            # Counted before the request, not after it: a request that fails may still
            # have been billed, and a failing one that counted nothing would let a loop
            # run for ever inside a cap it never moved.
            spend.count_one()
            try:
                image_path = buy(keyword, geo, folder)
            # Any failure at the provider costs one keyword, never the other 124.
            except Exception as problem:  # noqa: BLE001
                lines.append(
                    f"{field_map['client']}: no screenshot for {keyword!r}, "
                    f"{type(problem).__name__}: {problem}"
                )
                continue
            waiting.append((slug, ranking["name"], keyword, image_path))
            bought += 1
        if spend.capped:
            break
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
            result.skipped = f"no {what} at {path}"
            return result

    out_path = deck.copy_seed(seed_path, out_path)
    try:
        writes = _writes(field_map, export_path)
        ranking_writes, cropped, flags = _rankings(
            out_path, field_map, map_path.stem, decided
        )
        to_place, placement_flags = _placements(
            field_map, map_path.stem, found, last_month
        )
        deck.write_fields(out_path, writes + ranking_writes)
        uncropped = deck.place_ranking_screenshots(out_path, cropped)
        unplaced = deck.place_placement_screenshots(out_path, to_place)
    except (master_report.MasterReportProblem, deck.FieldMapProblem) as problem:
        out_path.unlink(missing_ok=True)
        result.skipped = str(problem)
        return result

    result.deck_path = out_path
    result.notes = _campuses_with_no_block(field_map, export_path)
    result.cropped = len(cropped) - len(uncropped)
    result.placed = len(to_place) - len(unplaced)
    result.pdf_path, export_flags = _export(out_path, export)
    result.flags = (
        flags
        + placement_flags
        + uncropped
        + unplaced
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


def _rankings(deck_path, field_map, slug, decided):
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
    for ranking, found in zip(rankings, deck.read_rankings(deck_path, rankings)):
        if found["problem"]:
            flags.append(found["problem"])
            continue
        keyword = found["values"]["keyword"]
        where = (slug, ranking["name"])
        if where not in decided:
            flags.append(
                f"the Ranking Screenshot for {keyword!r} was not cropped, so that "
                "slide still shows the seed's picture"
            )
            continue
        crop = decided[where]
        # Said apart from a crop nobody got to, because this one is not work left
        # undone: Yellow Slate has gone from the results for a keyword the Client is
        # still reported on, which is a person's cue to consider swapping it.
        if crop is None:
            flags.append(
                f"Yellow Slate is not in this month's Google results for {keyword!r}, "
                "so there was nothing to crop and that slide still shows the seed's "
                "picture"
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


def _placements(field_map, slug, found, last_month):
    """This month's Placement Screenshots, plus a flag per Campus worth looking at.

    A Campus the browser could not find on any page of its Yellow Slate page keeps the
    seed's picture: a slide showing some other school would say less than nothing. One
    that was found, but lower than last month, gets this month's picture and a flag.
    """
    to_place, flags = [], []
    for campus in field_map["campuses"]:
        for placement in campus.get("placements", []):
            where = found.get((slug, placement["name"]))
            if where is None:
                flags.append(
                    f"no Placement Screenshot was taken for {campus['campus']} on the "
                    f"{placement['name']} slide, so it still shows the seed's picture"
                )
                continue
            if not where.found:
                flags.append(
                    f"{campus['campus']} was not found on any page of {where.url}, so "
                    f"the slide for {placement['name']} still shows the seed's picture"
                )
                continue
            flags.extend(
                _slip_complaints(
                    campus["campus"],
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


def _writes(field_map, export_path):
    """Every (field, values) pair this Client's deck needs, in field map order.

    A Campus Block whose Campus has no row in this month's export is written nothing
    at all: it keeps the seed's numbers and the checking step flags the Monthly Report
    for a person. Half-filling the block, or filling it from the Campus above it,
    would both reach a Client looking finished.
    """
    writes = []
    for campus in field_map["campuses"]:
        try:
            values = master_report.read_campus(
                export_path, field_map["client"], campus["campus"]
            )
        except master_report.CampusMissing:
            continue
        # `.get`, because a Campus Block need not have a Lead slide: Global Edge
        # School's Vasanthnagar block goes straight from its title to Visibility.
        writes.extend((field, values) for field in campus.get("fields", []))
    return writes


def _campuses_with_no_block(field_map, export_path):
    """A note per Campus the export carries that this Client's field map does not cover.

    The field map says which Campus Blocks a deck has (ADR 0011) and the run adds no
    slide, so a branch the CRM has and the map does not is something for a person to
    decide about: either the Client's deck has no block for it, or the map is short one.
    Saying nothing would let a Campus go unreported for months.
    """
    try:
        carried = master_report.campuses(export_path, field_map["client"])
    except master_report.MasterReportProblem:
        return []
    reported = {campus["campus"] for campus in field_map["campuses"]}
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
