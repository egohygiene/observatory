#!/usr/bin/env python3
"""Verify that checked-in offline consumer fixtures are reproducible."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from observatory.intelligence import (
    build_fleet_snapshot,
    build_repository_snapshot,
    extract_view,
    json_text,
    load_projection,
)


def main() -> int:
    fixtures = ROOT / "fixtures" / "repository-intelligence"
    expected = ROOT / "fixtures" / "expected"
    projections = [
        load_projection(fixtures / "observatory-active.input.json"),
        load_projection(fixtures / "relay-complete-quest.input.json"),
    ]
    snapshots = [build_repository_snapshot(item) for item in projections]
    artifacts = {
        "egohygiene--observatory.repository.json": snapshots[0],
        "egohygiene--relay.repository.json": snapshots[1],
        "fleet.json": build_fleet_snapshot(snapshots),
        "search/observatory.search.json": extract_view(
            build_repository_snapshot(projections[0], search_attribution=True), "search"
        ),
    }
    for path in sorted((fixtures / "coverage").glob("*.json")):
        snapshot = build_repository_snapshot(load_projection(path))
        artifacts[f"coverage/{path.stem}.repository.json"] = snapshot
        if path.stem == "roadmap-only":
            artifacts["coverage/mixed.fleet.json"] = build_fleet_snapshot([snapshot, snapshots[0]])
            for view in ("journey", "work", "decisions"):
                artifacts[f"coverage/roadmap-only.{view}.json"] = extract_view(snapshot, view)
    mismatches = []
    for filename, artifact in artifacts.items():
        path = expected / filename
        if not path.is_file() or path.read_text(encoding="utf-8") != json_text(artifact):
            mismatches.append(filename)
    if mismatches:
        sys.stderr.write(
            "fixture snapshots are stale or missing: " + ", ".join(mismatches) + "\n"
        )
        return 1
    print(f"verified {len(artifacts)} repository, view and fleet snapshots")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
