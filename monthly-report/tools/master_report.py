"""Read this month's numbers for one Campus out of a Master Report export.

One Client, one export, saved as `<client-slug>.csv` in the master-reports folder.
The real Yellow Slate CRM export carries 33 columns; these are the five the run needs.

**The file name is the join, and a person makes it.** Saving an export as
`acumen.csv` is somebody saying this export is Acumen's; a row is then picked by its
`Area` alone. The `School Name` column is not matched against anything, because the
name the CRM uses is not the name the deck prints -- the CRM says "Acumen
International School" where the deck, and so the field map, says "Acumen" -- and of
45 Clients only a handful agree. Matching on it rejected correct data for most of the
roster. What is still checked is that the file holds one school and not several, so a
Campus picked by `Area` cannot come from a different school's row.

ADR 0005 says the CRM API later replaces this reader. It stays the contained change.
"""

import csv

CLIENT_COLUMN = "School Name"
CAMPUS_COLUMN = "Area"
LEAD_COLUMNS = {
    "total_leads": "Total Leads",
    "qualified_leads": "Qualified Leads",
    "new_leads": "Total New Leads",
}
REQUIRED_COLUMNS = (CLIENT_COLUMN, CAMPUS_COLUMN) + tuple(LEAD_COLUMNS.values())
# What a Visibility slide's Total Visibility adds up, as Yellow Slate defined it on
# 2026-12-23. Not required of an export: one without them still gets its Lead figures,
# and only the Total Visibility is left as the seed had it, with a flag.
VISIBILITY_COLUMNS = ("Blog Views", "Blog Listing Views", "FB Reach", "Google Clicks")


class MasterReportProblem(Exception):
    """The Master Report cannot be read, or has nothing for this Campus."""


class CampusMissing(MasterReportProblem):
    """The export reads, but carries no row for this one Campus.

    Apart from its parent because the two mean different things to a run: an export
    that cannot be read costs the whole Client, while one Campus without a row costs
    that Campus's numbers and flags the Monthly Report for a person.
    """


def read_campus(path, campus):
    """The Lead figures for one Campus, as the export wrote them.

    Values come back as text, exactly as the export had them, so that a blank or a
    non-number reaches the checking step instead of blowing up here. Every way this can
    fail raises `MasterReportProblem`, so one unreadable export skips one Client rather
    than stopping the whole run.

    The export carries no month of its own. Which month it belongs to is said by the
    folder it sits in, which `monthly_report` builds from the month being run.

    `campus` is None for a Campus Block whose deck never names its Campus: a deck with
    one Campus has no title slide to take the name from, which is 16 of the 61 blocks.
    Then the export has to say it, and it can only say it when it carries one Campus --
    one Client's export with one row leaves nothing to choose between. With more than
    one the block is left alone and flagged, because nothing on disk says which row is
    its (ADR 0011).
    """
    row = _campus_row(path, campus)
    return {name: _text(row[column]) for name, column in LEAD_COLUMNS.items()}


def read_visibility(path, campus):
    """One Campus's Total Visibility: blog views, blog listing views, Meta reach and
    Google clicks, added up. Raises `MasterReportProblem` when any of the four is
    missing or not a number, because a sum with a hole in it is a wrong number.
    """
    row = _campus_row(path, campus)
    total = 0
    for column in VISIBILITY_COLUMNS:
        value = _text(row.get(column)).replace(",", "")
        try:
            # The CRM writes some counts as "0.00", the way it writes its spend.
            total += round(float(value))
        except ValueError:
            raise MasterReportProblem(
                f"{path.name} has {value or 'nothing'!r} under {column} for "
                f"{_text(row[CAMPUS_COLUMN])}, so Total Visibility cannot be added up"
            ) from None
    return total


def _campus_row(path, campus):
    rows = _rows(path)
    if campus is None:
        campus = _unnamed_campus(path, rows)
    for row in rows:
        if _text(row[CAMPUS_COLUMN]) == campus:
            return row
    raise CampusMissing(f"{path.name} has no row for {campus}")


def _unnamed_campus(path, rows):
    """The Campus an export carries, when the deck did not name one. Never a guess."""
    carried = _campuses_in(rows)
    if len(carried) != 1:
        raise CampusMissing(
            f"the deck does not name this Campus and {path.name} carries "
            f"{len(carried)}: {', '.join(carried) or 'none'}"
        )
    return carried[0]


def campuses(path):
    """Every Campus this export carries a row for, in the file's order.

    What the CRM thinks this Client has. The field map decides what is reported on, so
    a Campus in here with no Campus Block is news for the summary rather than a reason
    to touch the deck (ADR 0006, ADR 0011).
    """
    return _campuses_in(_rows(path))


def _campuses_in(rows):
    found = []
    for row in rows:
        campus = _text(row[CAMPUS_COLUMN])
        if campus and campus not in found:
            found.append(campus)
    return found


def _rows(path):
    """Every row of one export, once it is known to be an export this run can read."""
    try:
        with open(path, newline="", encoding="utf-8-sig") as handle:
            reader = csv.DictReader(handle)
            columns = reader.fieldnames or []
            rows = list(reader)
    except OSError as problem:
        raise MasterReportProblem(f"{path.name} cannot be read: {problem}") from problem

    missing = [column for column in REQUIRED_COLUMNS if column not in columns]
    if missing:
        raise MasterReportProblem(f"{path.name} has no {', '.join(missing)} column")
    if not rows:
        raise MasterReportProblem(f"{path.name} has its columns but no rows")

    # The guard that replaces matching every row against a Client name: the file name
    # says whose export this is, so one file holding two schools means the saved file
    # is not what its name claims, and picking by `Area` could cross between them.
    schools = sorted({_text(row[CLIENT_COLUMN]) for row in rows})
    if len(schools) > 1:
        raise MasterReportProblem(
            f"{path.name} carries more than one school: {', '.join(schools)}"
        )
    return rows


def _text(value):
    return (value or "").strip()
