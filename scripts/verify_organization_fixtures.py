#!/usr/bin/env python3
"""Rebuild and verify public synthetic source snapshots; no private fleet reads."""
from copy import deepcopy
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from observatory import organizations as org

FIXTURES = ROOT / "fixtures/organizations"


def load_case(name):
    root = FIXTURES / name
    selection = org.decode(org.read_bytes(root / "selection.json"))
    raw = {key: org.read_bytes(root / (key + ".json")) for key in ("profile", "distribution", "state", "catalog")}
    if "health_catalog" in selection["inputs"]:
        raw["health_catalog"] = org.read_bytes(root / "health_catalog.json")
    raw["evidence"] = [org.read_bytes(root / filename) for filename in ("health.evidence.json", "intelligence.evidence.json")]
    return selection, raw


def verify(hygiene_source):
    for name in ("egohygiene", "external", "personal", "realm-external", "realm-personal"):
        selection, raw = load_case(name)
        model = org.build_organization_snapshot(selection, raw, audience="local" if name.startswith("realm-") else "public", hygiene_source=hygiene_source)
        expected = org.decode(org.read_bytes(FIXTURES / name / "expected.json"))
        if model != expected:
            raise SystemExit("Organization fixture differs: " + name)
    print("5 single-consumer source snapshots match existing native health/RI engines")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hygiene-source", type=Path, required=True)
    verify(parser.parse_args().hygiene_source)
