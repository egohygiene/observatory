"""Explicit offline CLI for the versioned organization-roadmap module."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import public_reviews as shared
from .intelligence import ContractError, json_text, write_json
from .organization_roadmap import (
    DEFAULT_ROOT, STRATEGY_PATH, VIEW_NAMES, build_organization_roadmap,
    compare_organization_roadmaps, query_organization_roadmap, validate_organization_roadmap,
)


def parser():
    result = argparse.ArgumentParser(prog="observatory-roadmap", allow_abbrev=False,
        description="Compose declared organization strategy and supplied public Repository Intelligence offline.")
    commands = result.add_subparsers(dest="command", required=True)
    build = commands.add_parser("build", allow_abbrev=False)
    build.add_argument("--strategy", type=Path, required=True)
    build.add_argument("--source-revision", required=True)
    build.add_argument("--source-sha256", required=True)
    build.add_argument("--repository-snapshot", action="append", default=[], type=Path,
        help="Exact Observatory alpha.2 repository snapshot or Hygiene alpha.1/alpha.2 projection; repeat explicitly")
    build.add_argument("--as-of", required=True)
    build.add_argument("--output", type=Path)
    validate = commands.add_parser("validate", allow_abbrev=False)
    validate.add_argument("--snapshot", type=Path, required=True)
    query = commands.add_parser("query", allow_abbrev=False)
    query.add_argument("--snapshot", type=Path, required=True)
    query.add_argument("--view", choices=VIEW_NAMES, required=True)
    query.add_argument("--output", type=Path)
    compare = commands.add_parser("compare", allow_abbrev=False)
    compare.add_argument("--before", type=Path, required=True)
    compare.add_argument("--after", type=Path, required=True)
    compare.add_argument("--output", type=Path)
    for command in (build, validate, query, compare):
        command.add_argument("--admission-root", default=DEFAULT_ROOT, type=Path,
            help="Exact packaged owner/admission capsule root; hashes remain fixed")
    return result


def emit(value, path):
    if path is None:
        sys.stdout.write(json_text(value))
    else:
        if path.exists() or path.is_symlink():
            raise ContractError("Organization roadmap output already exists")
        write_json(path, value)


def main(argv=None):
    try:
        args = parser().parse_args(argv)
        if args.command == "build":
            source = {"repository": "egohygiene/hygiene", "revision": args.source_revision,
                "path": STRATEGY_PATH, "sha256": args.source_sha256,
                "url": f"https://github.com/egohygiene/hygiene/blob/{args.source_revision}/{STRATEGY_PATH}"}
            result = build_organization_roadmap(shared.base._read(args.strategy), source=source,
                repository_snapshots=[shared.parse(shared.base._read(path)) for path in args.repository_snapshot],
                as_of=args.as_of, admission_root=args.admission_root)
            emit(result, args.output)
        elif args.command == "validate":
            validate_organization_roadmap(shared.parse(shared.base._read(args.snapshot)), admission_root=args.admission_root)
            sys.stdout.write("valid organization-roadmap module snapshot\n")
        elif args.command == "query":
            emit(query_organization_roadmap(shared.parse(shared.base._read(args.snapshot)), args.view,
                admission_root=args.admission_root), args.output)
        else:
            emit(compare_organization_roadmaps(shared.parse(shared.base._read(args.before)),
                shared.parse(shared.base._read(args.after)), admission_root=args.admission_root), args.output)
        return 0
    except (OSError, ValueError, TypeError, KeyError, RecursionError):
        # The caller may have selected a rejected private source. Do not echo its
        # path, title, IDs, provider response or the number of rejected records.
        sys.stderr.write("observatory-roadmap: input or output is incompatible\n")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
