"""Fetching one tab of the Client tracking sheet, as CSV.

The whole of the reaching out, and the only file in this job that does it for the sheet.
It lives outside `tools/` for the same reason `ranking/decodo.py` does: no module in
`tools/` may import a network library, and a test enforces that.

There is no API client and no credential. The sheet is shared to anyone with the link,
so Google's own export endpoint serves a tab as CSV over plain HTTP. That is also the
risk worth knowing: anyone holding the link can read the whole Client list.
"""

from urllib.error import URLError
from urllib.request import urlopen

from tools.tracking import TrackingProblem

EXPORT_URL = "https://docs.google.com/spreadsheets/d/{sheet}/export?format=csv&gid={tab}"
# Long enough for a sheet of a few thousand rows on a slow line, short enough that a
# run of forty-five Clients does not sit behind a sheet that will never answer. The
# sheet is read once per run, not once per Client, so this is waited at most once.
TIMEOUT_SECONDS = 30


def fetch(sheet, tab, open_url=None):
    """That tab of the sheet, as the CSV text Google's export serves.

    `open_url` is given so the suite can take this path without a network.
    """
    url = EXPORT_URL.format(sheet=sheet, tab=tab)
    try:
        with (open_url or urlopen)(url, timeout=TIMEOUT_SECONDS) as reply:
            body = reply.read()
    except (URLError, OSError, ValueError) as problem:
        raise TrackingProblem(
            f"could not read the tracking sheet at {url}: {problem}"
        ) from problem
    text = body.decode("utf-8-sig", errors="replace")
    # Google answers a sheet nobody may read with a sign-in page, at status 200. A run
    # that took that for data would report every Client as having no row this month.
    if text.lstrip().lower().startswith(("<!doctype", "<html")):
        raise TrackingProblem(
            f"the tracking sheet at {url} answered with a web page, not CSV. It is "
            f"most likely no longer shared to anyone with the link"
        )
    return text
