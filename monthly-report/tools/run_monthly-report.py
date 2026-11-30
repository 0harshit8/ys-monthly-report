"""Start the Monthly Run. The run itself lives in `tools/monthly_report.py`."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.monthly_report import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
