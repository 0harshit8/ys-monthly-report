"""Check one produced Monthly Report on its own. The checks live in `tools/verify.py`."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import verify  # noqa: E402


def main(argv=None):
    parser = argparse.ArgumentParser(description="Check one produced Monthly Report.")
    parser.add_argument("deck", type=Path, help="the produced .pptx to check")
    parser.add_argument("--seed", type=Path, required=True, help="the seed it came from")
    parser.add_argument("--field-map", type=Path, required=True)
    parser.add_argument("--master-report", type=Path, required=True)
    args = parser.parse_args(argv)

    flags = verify.check(
        args.deck,
        args.seed,
        json.loads(args.field_map.read_text(encoding="utf-8")),
        args.master_report,
    )
    for flag in flags:
        print(flag)
    print(f"{args.deck.name}: {len(flags)} flags")
    return 1 if flags else 0


if __name__ == "__main__":
    raise SystemExit(main())
