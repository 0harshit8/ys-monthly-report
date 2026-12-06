"""Read this month's numbers for one Campus out of a Master Report export.

One Client, one export, saved as `<client-slug>.csv` in the master-reports folder.
The real Yellow Slate CRM export carries 33 columns; these are the five the run needs.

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


class MasterReportProblem(Exception):
    """The Master Report cannot be read, or has nothing for this Campus."""


class CampusMissing(MasterReportProblem):
    """The export reads, but carries no row for this one Campus.

    Apart from its parent because the two mean different things to a run: an export
    that cannot be read costs the whole Client, while one Campus without a row costs
    that Campus's numbers and flags the Monthly Report for a person.
    """


def read_campus(path, client, campus):
    """The Lead figures for one Campus, as the export wrote them.

    Values come back as text, exactly as the export had them, so that a blank or a
    non-number reaches the checking step instead of blowing up here. Every way this can
    fail raises `MasterReportProblem`, so one unreadable export skips one Client rather
    than stopping the whole run.

    The export carries no month of its own. Which month it belongs to is said by the
    folder it sits in, which `monthly_report` builds from the month being run.
    """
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

    for row in rows:
        if _text(row[CLIENT_COLUMN]) == client and _text(row[CAMPUS_COLUMN]) == campus:
            return {name: _text(row[column]) for name, column in LEAD_COLUMNS.items()}

    raise CampusMissing(f"{path.name} has no row for {client} in {campus}")


def campuses(path, client):
    """Every Campus this export carries a row for, for one Client, in the file's order.

    What the CRM thinks this Client has. The deck decides what is reported on, so a
    Campus in here that the deck has no Campus Block for is news for the summary, not
    a reason to touch the deck (ADR 0006).
    """
    try:
        with open(path, newline="", encoding="utf-8-sig") as handle:
            rows = list(csv.DictReader(handle))
    except OSError as problem:
        raise MasterReportProblem(f"{path.name} cannot be read: {problem}") from problem

    found = []
    for row in rows:
        if _text(row.get(CLIENT_COLUMN)) != client:
            continue
        campus = _text(row.get(CAMPUS_COLUMN))
        if campus and campus not in found:
            found.append(campus)
    return found


def _text(value):
    return (value or "").strip()
