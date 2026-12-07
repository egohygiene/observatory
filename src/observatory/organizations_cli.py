"""Build one explicitly selected organization snapshot from local retained bytes."""
import argparse
from pathlib import Path
import sys

from . import organizations as owner


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--selection", required=True, type=Path)
    for name in ("profile", "distribution", "state", "catalog"):
        parser.add_argument("--" + name, required=True, type=Path)
    parser.add_argument("--evidence", action="append", default=[], type=Path)
    parser.add_argument("--health-catalog", type=Path, help="Explicit native health index context for Realm catalogs")
    parser.add_argument("--hygiene-source", type=Path, help="Explicit Hygiene owner source with the exact pinned checker and schemas")
    parser.add_argument("--audience", required=True, choices=("local", "public"))
    parser.add_argument("--view", choices=owner.intelligence.VIEW_NAMES)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        selection = owner.decode(owner.read_bytes(args.selection))
        # Admit source headers before attempting even a stat/read of payloads.
        owner._selection(selection, args.audience)
        raw = {name: owner.read_bytes(getattr(args, name)) for name in ("profile", "distribution", "state", "catalog")}
        if args.health_catalog:
            raw["health_catalog"] = owner.read_bytes(args.health_catalog)
        raw["evidence"] = [owner.read_bytes(path) for path in args.evidence]
        model = owner.build_organization_snapshot(selection, raw, audience=args.audience, hygiene_source=args.hygiene_source)
        if args.view:
            model = owner.query_organization_snapshot(model, args.view)
        owner.write_snapshot(args.output, model)
        return 0
    except (ValueError, TypeError, KeyError, AttributeError, OSError, UnicodeError, RecursionError):
        # Missing, denied, private, malformed and incompatible inputs have one
        # public diagnostic; no path/name/value or traceback becomes a channel.
        print("ORG-UNAVAILABLE" if args.audience == "public" else "ORG-INCOMPATIBLE", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
