"""Build static service snapshots from an explicitly selected local export."""

import argparse
import json
from pathlib import Path
import sys

from .intelligence import write_json
from .service_status import build, compare


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument(
        "--previous", type=Path, help="Optional previous input for comparison"
    )
    parser.add_argument(
        "--output", type=Path, required=True, help="New directory for snapshots"
    )
    parser.add_argument(
        "--private-local",
        action="store_true",
        help="Include authorized private rows. Keep output local.",
    )
    args = parser.parse_args(argv)
    try:
        source = json.loads(args.input.read_bytes())
        fleet, repositories = build(source, local=args.private_local)
        changes = None
        if args.previous:
            changes = compare(
                json.loads(args.previous.read_bytes()), source, local=args.private_local
            )
        args.output.mkdir(mode=0o700)
        if changes is not None:
            write_json(args.output / "changes.json", changes)
        for slug, value in repositories.items():
            write_json(args.output / "repositories" / f"{slug}.json", value)
        write_json(args.output / "fleet.json", fleet)
    except (OSError, ValueError, RecursionError):
        print(
            "observatory-status: check selected input and use a new output directory",
            file=sys.stderr,
        )
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
