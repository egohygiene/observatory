#!/usr/bin/env python3
"""Bind an exact public Hygiene git blob to the existing native roadmap builder.

Used by the manual artifact mode of the existing CI workflow. No source program,
fixture snapshot, publisher, or inferred repository observation is selected.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
from pathlib import Path
import re
import subprocess
import sys

from observatory.intelligence import ContractError, write_json
from observatory.organization_roadmap import (
    STRATEGY_PATH, build_organization_roadmap, validate_organization_roadmap,
)


def require(value):
    if not value:
        raise ContractError("Hosted organization roadmap source binding denied")


def build(source_root, revision, expected_sha256, as_of, output):
    require(re.fullmatch(r"[a-f0-9]{40}", revision)
        and re.fullmatch(r"[a-f0-9]{64}", expected_sha256)
        and re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", as_of))
    instant = datetime.fromisoformat(as_of.replace("Z", "+00:00"))
    require(instant <= datetime.now(timezone.utc))
    source_root = source_root.absolute()
    require(source_root.is_dir() and not any(path.is_symlink() for path in (source_root, *source_root.parents)))
    def git(*args):
        return subprocess.check_output(["git", "-C", str(source_root), *args], timeout=10)
    require(git("rev-parse", "HEAD").decode().strip() == revision)
    entry = git("ls-tree", "-z", revision, "--", STRATEGY_PATH)
    match = re.fullmatch(rb"100644 blob ([a-f0-9]{40})\torganization/roadmap\.v1\.json\x00", entry)
    require(match)
    size = git("cat-file", "-s", match[1].decode()).strip()
    require(size.isdigit() and 0 < int(size) <= 1024 * 1024)
    raw = git("cat-file", "blob", match[1].decode())
    require(hashlib.sha256(raw).hexdigest() == expected_sha256)
    # The native owner validates visibility/public catalog before projection.
    model = build_organization_roadmap(raw, source={"repository": "egohygiene/hygiene",
        "revision": revision, "path": STRATEGY_PATH, "sha256": expected_sha256,
        "url": f"https://github.com/egohygiene/hygiene/blob/{revision}/{STRATEGY_PATH}"},
        repository_snapshots=[], as_of=as_of)
    validate_organization_roadmap(model)
    require(not output.exists() and not output.is_symlink())
    write_json(output, model)
    return model


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--source-revision", required=True)
    parser.add_argument("--source-sha256", required=True)
    parser.add_argument("--as-of", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        build(args.source_root, args.source_revision, args.source_sha256, args.as_of, args.output)
    except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError):
        sys.stderr.write("Hosted organization roadmap source binding denied\n")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
