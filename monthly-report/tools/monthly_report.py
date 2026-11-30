"""The Monthly Run: turn each Client's seed Monthly Report into this month's one.

A script, not a model (ADR 0003). Every step of a run lives here.
"""

import argparse
import json
from datetime import date
from pathlib import Path

from tools import deck, master_report, verify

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
        self.skipped = None

    @property
    def done(self):
        return self.deck_path is not None and not self.flags

    @property
    def flagged(self):
        return self.deck_path is not None and bool(self.flags)


def main(argv=None):
    args = _parse_args(argv)
    try:
        results = run(
            month=args.month,
            seeds=args.seeds,
            master_reports=args.master_reports,
            field_maps=args.field_maps,
            output=args.output,
            client=args.client,
        )
    except UnknownClient as problem:
        print(problem)
        return 2

    for line in summary_lines(results):
        print(line)
    append_run_log(args.run_log, args.month, results)
    return 0


def run(month, seeds, master_reports, field_maps, output, client=None):
    """Produce one Monthly Report per Client and check each one."""
    return [
        _one_client(month, seeds, master_reports, map_path, output)
        for map_path in _field_maps_to_run(field_maps, client)
    ]


def _one_client(month, seeds, master_reports, map_path, output):
    field_map = json.loads(map_path.read_text(encoding="utf-8"))
    result = Result(field_map["client"], map_path.stem)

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
        deck.write_fields(out_path, _writes(field_map, export_path))
    except (master_report.MasterReportProblem, deck.FieldMapProblem) as problem:
        out_path.unlink(missing_ok=True)
        result.skipped = str(problem)
        return result

    result.deck_path = out_path
    result.flags = verify.check(out_path, seed_path, field_map, export_path)
    return result


def _writes(field_map, export_path):
    """Every (field, values) pair this Client's deck needs, in field map order."""
    writes = []
    for campus in field_map["campuses"]:
        values = master_report.read_campus(
            export_path, field_map["client"], campus["campus"]
        )
        writes.extend((field, values) for field in campus["fields"])
    return writes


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
            lines.append(f"{result.client}: skipped, {result.skipped}")
        elif result.flags:
            lines.append(
                f"{result.client}: flagged, {'; '.join(result.flags)}. "
                f"Kept at {result.deck_path}"
            )
        else:
            lines.append(f"{result.client}: done, no flags. {result.deck_path}")
    lines.append(
        f"{_count(len(results), 'Client')} in, {sum(r.done for r in results)} done, "
        f"{sum(r.flagged for r in results)} flagged, "
        f"{sum(bool(r.skipped) for r in results)} skipped. "
        "No screenshots were taken: every image is still the seed's."
    )
    return lines


def append_run_log(run_log, month, results):
    """One row per run: date, clients in, done, flagged, failed, note."""
    skipped = [r for r in results if r.skipped]
    note = f"{month}: images left as the seed's, no screenshots yet"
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
        required=True,
        help="folder of exports, one sub-folder per month: <folder>/YYYY-MM/<client>.csv",
    )
    parser.add_argument("--field-maps", type=Path, default=DEFAULT_FIELD_MAPS)
    parser.add_argument("--output", type=Path, default=Path("output"))
    parser.add_argument("--run-log", type=Path, default=DEFAULT_RUN_LOG)
    parser.add_argument("--client", help="redo one Client, named as its field map is")
    return parser.parse_args(argv)


if __name__ == "__main__":
    raise SystemExit(main())
