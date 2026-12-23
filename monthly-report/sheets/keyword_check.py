"""Opening the Keyword Check Sheet, as Yellow Slate's service account (a Google bot login).

Outside `tools/` because it reaches the network, which a test forbids there. Everything
it needs is in `monthly-report/.env`, which a person writes and nothing here ever does:

    KEYWORD_CHECK_SHEET_ID=<the id in the sheet's URL>
    GOOGLE_SERVICE_ACCOUNT_FILE=<path to the bot's JSON key, absolute or beside .env>

A value set in the environment wins over the same one in `.env`.
"""

import json
import os
from pathlib import Path

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"
SHEET_ID = "KEYWORD_CHECK_SHEET_ID"
KEY_FILE = "GOOGLE_SERVICE_ACCOUNT_FILE"


class SheetSetupMissing(Exception):
    """The Keyword Check Sheet cannot be written, so no search should be bought."""


def settings(env_file=ENV_FILE, environ=None):
    """The `KEY=value` lines of `.env`, with the environment laid over them."""
    values = {}
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8-sig").splitlines():
            name, sep, value = line.partition("=")
            if sep and not name.strip().startswith("#"):
                values[name.strip()] = value.strip().strip("'\"")
    values.update(os.environ if environ is None else environ)
    return values


def open_sheet(env_file=ENV_FILE):
    """The Keyword Check Sheet, opened and ready to write, or SheetSetupMissing.

    Asked before any search is bought: money spent on results that cannot be saved is
    money wasted.
    """
    values = settings(env_file)
    missing = [name for name in (SHEET_ID, KEY_FILE) if not values.get(name)]
    if missing:
        raise SheetSetupMissing(f"{' and '.join(missing)} not set in {env_file}")
    key = Path(values[KEY_FILE]).expanduser()
    if not key.is_absolute():
        key = env_file.parent / key
    if not key.exists():
        raise SheetSetupMissing(f"the service account key file {key} does not exist")
    try:
        bot = json.loads(key.read_text(encoding="utf-8"))["client_email"]
    except (OSError, ValueError, KeyError, TypeError):
        raise SheetSetupMissing(f"{key} is not a service account key file") from None

    try:
        import gspread
    except ImportError:
        raise SheetSetupMissing(
            "gspread is not installed (pip install gspread google-auth)"
        ) from None

    try:
        return gspread.service_account(filename=str(key)).open_by_key(values[SHEET_ID])
    except (gspread.exceptions.SpreadsheetNotFound, PermissionError):
        raise SheetSetupMissing(
            f"the Keyword Check Sheet is not shared with {bot} (share it as Editor)"
        ) from None
    except Exception as problem:  # noqa: BLE001
        raise SheetSetupMissing(
            f"the Keyword Check Sheet could not be opened: {problem}"
        ) from None
