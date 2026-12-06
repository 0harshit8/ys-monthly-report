"""The Monthly Run: turn each Client's seed Monthly Report into this month's one.

A script, not a model (ADR 0003). Every step of a run lives here.
"""

import argparse
import json
from datetime import date
from pathlib import Path

from tools import crops, deck, master_report, placements, verify

HERE = Path(__file__).resolve().parent
DEFAULT_FIELD_MAPS = HERE.parent / "context" / "field-maps"
DEFAULT_RUN_LOG = HERE.parent / "memory" / "run-log.md"
RUN_LOG_HEADER = (
    "| date | clients in | done | flagged | failed | note |\n|---|---|---|---|---|---|\n"
)


class UnknownClient(Exception):
    """A Client was named that has no field map."""


class Result:
    """What happened to one Client in this run."""

    def __init__(self, client, slug):
        self.client = client
        self.slug = slug
        self.deck_path = None
        self.flags = []
        self.notes = []
        self.skipped = None
        self.cropped = 0
        self.placed = 0

    @property
    def done(self):
        return self.deck_path is not None and not self.flags

    @property
    def flagged(self):
        return self.deck_path is not None and bool(self.flags)


def main(argv=None, buy=None, take=None):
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
        )
    except UnknownClient as problem:
        print(problem)
        return 2
    except crops.CropsProblem as problem:
        print(problem)
        return 2

    for line in summary_lines(results):
        print(line)
    append_run_log(args.run_log, args.month, results)
    return 0


def fetch(month, seeds, field_maps, output, crops_path, client=None, buy=None, take=None):
    """The first half of a run: buy this month's Ranking Screenshots.

    One screenshot per Reported Keyword, and the keywords are read out of each Client's
    seed Monthly Report, because the previous report is what says what to report on
    (ADR 0006). Writes the crops file the `crop-ranking-screenshots` agent fills in.
    """
    if buy is None:
        from ranking.decodo import screenshot as buy
    if take is None:
        from placements.yellowslate import screenshot as take

    waiting, taken, lines = [], [], []
    for map_path in _field_maps_to_run(field_maps, client):
        field_map = json.loads(map_path.read_text(encoding="utf-8"))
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
            _fetch_one_client(field_map, map_path.stem, seed_path, folder, buy, waiting)
        )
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

    crops.write_blanks(crops_path, month, waiting)
    placements.write(_placements_path(output, month), month, taken)
    lines.append(
        f"{_count(len(waiting), 'Ranking Screenshot')} waiting to be cropped. Next: "
        f"the crop-ranking-screenshots agent fills in {crops_path}, then run again "
        f"with --crops {crops_path}."
    )
    return lines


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


def _fetch_one_client(field_map, slug, seed_path, folder, buy, waiting):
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
    lines.append(
        f"{field_map['client']}: {_count(bought, 'Ranking Screenshot')} fetched"
    )
    return lines


def run(
    month, seeds, master_reports, field_maps, output, client=None, crops_path=None
):
    """Produce one Monthly Report per Client and check each one."""
    decided = crops.read(crops_path) if crops_path else {}
    record_path = _placements_path(output, month)
    found = placements.read(record_path) if record_path.exists() else {}
    return [
        _one_client(month, seeds, master_reports, map_path, output, decided, found)
        for map_path in _field_maps_to_run(field_maps, client)
    ]


def _one_client(month, seeds, master_reports, map_path, output, decided, found):
    field_map = json.loads(map_path.read_text(encoding="utf-8"))
    result = Result(field_map["client"], map_path.stem)

    clash = _name_clash_complaint(field_map)
    if clash:
        result.skipped = clash
        return result

    seed_path = seeds / f"{map_path.stem}.pptx"
    # The month is part of the path on purpose: an export carries no date of its own, so
    # a flat folder would let last month's file be used again without anything noticing.
    export_path = master_reports / month / f"{map_path.stem}.csv"
    for what, path in (("seed Monthly Report", seed_path), ("Master Report", export_path)):
        if not path.exists():
            result.skipped = f"no {what} at {path}"
            return result

    out_path = deck.copy_seed(seed_path, output / month / f"{map_path.stem}.pptx")
    try:
        writes = _writes(field_map, export_path)
        ranking_writes, cropped, flags = _rankings(
            out_path, field_map, map_path.stem, decided
        )
        to_place, placement_flags = _placements(field_map, map_path.stem, found)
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
    result.flags = (
        flags
        + placement_flags
        + uncropped
        + unplaced
        + verify.check(out_path, seed_path, field_map, export_path)
    )
    return result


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
        crop = decided.get((slug, ranking["name"]))
        if crop is None:
            flags.append(
                f"the Ranking Screenshot for {keyword!r} was not cropped, so that "
                "slide still shows the seed's picture"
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


def _placements(field_map, slug, found):
    """This month's Placement Screenshots, plus a flag per Campus that was not found.

    A Campus the browser could not find on any page of its Yellow Slate page keeps the
    seed's picture: a slide showing some other school would say less than nothing.
    """
    to_place, flags = [], []
    for campus in field_map["campuses"]:
        for placement in campus.get("placements", []):
            where = found.get((slug, placement["name"]))
            if where is None:
                flags.append(
                    f"no Placement Screenshot was taken for {placement['name']}, so "
                    "that slide still shows the seed's picture"
                )
                continue
            if not where.found:
                flags.append(
                    f"{campus['campus']} was not found on any page of {where.url}, so "
                    f"the slide for {placement['name']} still shows the seed's picture"
                )
                continue
            try:
                to_place.append((placement, where.image.read_bytes()))
            except OSError as problem:
                flags.append(
                    f"the Placement Screenshot for {placement['name']} is unusable: "
                    f"{problem}"
                )
    return to_place, flags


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


def _field_maps_to_run(field_maps, client):
    if client:
        chosen = field_maps / f"{client}.json"
        if not chosen.exists():
            raise UnknownClient(f"no field map for {client} at {chosen}")
        return [chosen]
    return sorted(field_maps.glob("*.json"))


def summary_lines(results):
    """One plain-English line per Client, then one line for the run."""
    lines = []
    for result in results:
        if result.skipped:
            line = f"{result.client}: skipped, {result.skipped}"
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
        f"{sum(bool(r.skipped) for r in results)} skipped. "
        f"{_count(sum(r.cropped for r in results), 'Ranking Screenshot')} placed, "
        f"{_count(sum(r.placed for r in results), 'Placement Screenshot')} placed."
    )
    return lines


def append_run_log(run_log, month, results):
    """One row per run: date, clients in, done, flagged, failed, note."""
    skipped = [r for r in results if r.skipped]
    note = (
        f"{month}: {sum(r.cropped for r in results)} Ranking Screenshots and "
        f"{sum(r.placed for r in results)} Placement Screenshots placed"
    )
    if skipped:
        note += ". Skipped " + "; ".join(f"{r.client} ({r.skipped})" for r in skipped)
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
