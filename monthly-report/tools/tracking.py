"""This month's blog and Quora post per Client, read from the Client tracking sheet.

The sheet is where Yellow Slate records, per Client per month, the blog that was written
and the Quora post that went with it. The Monthly Run reads it the same way it reads
Placements: the fetch half goes out to the network and writes `tracking.json` into the
month's output folder, and the build half reads that file. Nobody fills this one in by
hand.

Reading it needs no credentials. The sheet is shared to anyone with the link, so Google's
own CSV export serves a tab over plain HTTP, which is why there is no API client here.
The reaching out lives in `tracking/sheet.py`, outside `tools/`, because no module here
may import a network library and a test enforces that.

The join is the hard part and it is not in this file. The sheet's School Name column does
not match the repo's Client slugs — of 45 Clients only 15 matched on name alone — so
`context/tracking-names.json` holds the mapping a person checked, and a Client nobody has
mapped is named by the run rather than guessed at (ADR 0026).
"""

import csv
import io
import json
import re
from dataclasses import dataclass
from difflib import SequenceMatcher

# The columns this run reads, by the header the sheet writes. Three columns share the
# name "Comments", so headers are matched on first occurrence and none of the three is
# read: a lookup that took the last would silently read a different column from the one
# it named.
COLUMNS = {
    "name": "School Name",
    "month": "Month",
    "blog": "Blogs",
    "topic": "Blog Topic",
    "url": "Blogs Link",
    "quora": "Quora",
    "quora_url": "Quora Link",
    "interviews_url": "Interviews Link/schedule time",
}
MONTH_NAMES = (
    "January February March April May June "
    "July August September October November December"
).split()
# A draft lives here, not on the public site. Google cannot rank it and a screenshot of
# it would be a login page, so a blog whose only link is a CMS edit URL counts as not
# published however the status column reads.
CMS_HOST = "cmsadmin.yellowslate.com"
# The interviews cell holds any number of links, run together however a person typed
# them: one per line, spaced out, comma-separated, or after a word like "Podcast -".
# A schedule time written there instead is not a link and is not picked up.
LINK = re.compile(r"https?://[^\s,]+")


class TrackingProblem(Exception):
    """The tracking sheet or its name map does not say something this run can use."""


@dataclass(frozen=True)
class Row:
    """One month's row for one name in the sheet's School Name column."""

    name: str
    blog: str
    topic: str
    url: str
    quora: str
    quora_url: str
    # Defaulted so a tracking.json written before interviews were read still loads.
    interviews_url: str = ""

    @property
    def live(self):
        """Whether this month's blog is published, by the sheet's own account."""
        return self.blog.strip().lower() == "live" and not self.drafting

    @property
    def drafting(self):
        """Whether the only link is the CMS edit page, so nothing public exists yet."""
        return CMS_HOST in self.url

    @property
    def interview_links(self):
        """Every parent or educator interview link this row carries, in its order."""
        return LINK.findall(self.interviews_url)

    @property
    def quora_live(self):
        return self.quora.strip().lower() == "live"


@dataclass(frozen=True)
class Entry:
    """What the sheet says about one Client this month."""

    mapped: bool
    rows: tuple

    def complaint(self, month):
        """What a reviewer needs told about this Client, or None when all is well.

        Quiet when every row's blog is live, because a note printed for every Client
        every month is a note nobody reads: a quarter of the Blog Ranking slides in
        the Client base were flagged over their own vocabulary once already, and the
        lesson recorded in ADR 0021 was that the flags beside them stop being read.
        """
        if not self.mapped:
            return "no tracking-sheet rows are mapped for this Client"
        if not self.rows:
            return f"the tracking sheet has no {month} row for this Client"
        behind = [row for row in self.rows if not row.live]
        if not behind:
            return None
        return f"the tracking sheet's {month} blog is not live for " + ", ".join(
            f"{row.name} ({row.blog.strip() or 'no status'}"
            + (", CMS draft link" if row.drafting else "")
            + ")"
            for row in behind
        )


def read_names(path):
    """The checked Client-to-sheet-name map: which sheet rows are whose.

    A Client mapped to `null` is one nobody has worked out yet, and is kept apart from
    one mapped to an empty list, which means a person looked and the sheet carries no
    row for it. Both come back as "the sheet says nothing", but only the first is
    somebody's job.
    """
    try:
        body = json.loads(path.read_text(encoding="utf-8-sig"))
        names = {
            slug: None if value is None else tuple(value)
            for slug, value in body["clients"].items()
        }
        return body["sheet"], str(body["tab"]), int(body["year"]), names
    except (OSError, ValueError, KeyError, TypeError) as problem:
        raise TrackingProblem(
            f"{path} is not a tracking-names file ({problem})"
        ) from problem


def whose_campus(names, campuses):
    """Which Campus each of one Client's sheet rows is, read off the row's own name.

    A row names its branch ("Akshara Kukatpally", "NCE Mandur"), though not always
    spelt the way the field map spells the Campus ("Nadregul", "NCFE CV"). A row
    matches a Campus when a run of its words is the Campus name, starts it, or is
    close to it; a row that matches no Campus, or two equally, is left out.
    """
    found = {}
    for name in names:
        words = re.findall(r"[a-z0-9]+", name.lower())
        runs = [
            "".join(words[i:j])
            for i in range(len(words))
            for j in range(i + 1, len(words) + 1)
        ]
        scores = sorted(
            (max(_alike(run, _letters(campus)) for run in runs), campus)
            for campus in campuses
        )
        if not scores or not runs:
            continue
        best, campus = scores[-1]
        if best >= 0.75 and (len(scores) == 1 or scores[-2][0] < best):
            found[name] = campus
    return found


def _letters(text):
    return "".join(re.findall(r"[a-z0-9]+", text.lower()))


def _alike(run, campus):
    if len(run) >= 2 and campus.startswith(run):
        return 1.0
    return SequenceMatcher(None, run, campus).ratio()


def month_name(month, year):
    """The sheet's own word for a run's `YYYY-MM`, checked against the mapped year.

    The sheet's Month column holds a month name and no year, and one tab holds one
    year — the workbook keeps separate tabs for 25-26 and 26-27. So the year is not in
    the data being read and cannot be checked against it; the name map states which
    year its tab covers, and a run for any other year stops here rather than quietly
    reporting the wrong one.
    """
    try:
        at, number = (int(part) for part in month.split("-"))
        name = MONTH_NAMES[number - 1]
    except (ValueError, IndexError) as problem:
        raise TrackingProblem(f"{month} is not a month as YYYY-MM") from problem
    if at != year:
        raise TrackingProblem(
            f"the tracking sheet's tab holds {year} and this run is for {month}. "
            f"Point `tab` at that year's tab in the name map and set `year` to match"
        )
    return name


def rows_by_name(text, month):
    """Every row for that month name, grouped by the School Name it carries.

    Grouped rather than keyed one-to-one because a name can appear twice in a month —
    the sheet has both "KIIT Gurugram" and "KIIT - Gurugram" — and dropping one of a
    pair would hide a row somebody filled in.
    """
    reader = csv.reader(io.StringIO(text))
    try:
        header = [cell.strip() for cell in next(reader)]
    except StopIteration:
        raise TrackingProblem("the tracking sheet came back empty") from None
    where = {}
    for field, column in COLUMNS.items():
        if column not in header:
            raise TrackingProblem(
                f"the tracking sheet has no {column!r} column, only {header}"
            )
        where[field] = header.index(column)

    found = {}
    width = max(where.values()) + 1
    for line in reader:
        # Padded rather than skipped: a person who left the trailing cells off a row
        # still filled in its School Name and its Month, and dropping the row for that
        # would lose a blog without saying so.
        line = line + [""] * (width - len(line))
        name = line[where["name"]].strip()
        if not name or line[where["month"]].strip().lower() != month.lower():
            continue
        found.setdefault(name, []).append(
            Row(
                name=name,
                blog=line[where["blog"]],
                topic=line[where["topic"]].strip(),
                url=line[where["url"]].strip(),
                quora=line[where["quora"]],
                quora_url=line[where["quora_url"]].strip(),
                interviews_url=line[where["interviews_url"]].strip(),
            )
        )
    return found


def for_clients(text, month, names):
    """What the sheet says this month about each Client in the name map."""
    by_name = rows_by_name(text, month)
    return {
        slug: Entry(
            mapped=mapped is not None,
            rows=tuple(row for name in mapped or () for row in by_name.get(name, ())),
        )
        for slug, mapped in names.items()
    }


def write(path, month, sheet, tab, entries):
    """Write what the fetch half read, for the build half to use."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            {
                "month": month,
                "sheet": sheet,
                "tab": tab,
                "clients": {
                    slug: {
                        "mapped": entry.mapped,
                        "rows": [vars(row) for row in entry.rows],
                    }
                    for slug, entry in entries.items()
                },
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    return path


def read(path):
    """What the fetch half wrote, keyed by Client slug."""
    try:
        body = json.loads(path.read_text(encoding="utf-8-sig"))
        return {
            slug: Entry(
                mapped=bool(entry["mapped"]),
                rows=tuple(Row(**row) for row in entry["rows"]),
            )
            for slug, entry in body["clients"].items()
        }
    except (OSError, ValueError, KeyError, TypeError) as problem:
        raise TrackingProblem(f"{path} is not a tracking file ({problem})") from problem
