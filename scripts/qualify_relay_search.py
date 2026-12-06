#!/usr/bin/env python3
"""Offline handoff proof against an explicitly supplied clean Relay Git checkout.

This does not fetch, change a pin, run a workflow or publish a site. Relay owns
its UI acceptance; this checks that its existing reader consumes owner output.
"""

from __future__ import annotations

import argparse
from copy import deepcopy
import hashlib
from html.parser import HTMLParser
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from observatory.intelligence import build_repository_snapshot, load_projection
from observatory.search_fields import match_search_record


class Records(HTMLParser):
    def __init__(self):
        super().__init__()
        self.records = []
        self.sources = []

    def handle_starttag(self, tag, attributes):
        values = dict(attributes)
        if tag == "article" and "data-search-record" in values:
            self.records.append((values["data-entity-id"], json.loads(values["data-search-record"])))
        if tag == "a" and values.get("href"):
            self.sources.append(values["href"])


def git(root, *arguments):
    return subprocess.check_output(["git", "-C", str(root), *arguments], text=True).strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--relay-root", type=Path, required=True)
    args = parser.parse_args()
    relay = args.relay_root.resolve(strict=True)
    action = relay / "actions/repository-intelligence"
    revision = git(relay, "rev-parse", "HEAD")
    if git(relay, "status", "--porcelain", "--", "actions/repository-intelligence"):
        raise SystemExit("Relay action checkout must be clean for an immutable handoff proof")
    lock = json.loads((action / "contracts/search-fields.v1.lock.json").read_text())
    # Refuse a consumer that has silently forked either matching implementation.
    hashes = {}
    for upstream, entry in lock["files"].items():
        owner = ROOT / upstream
        consumer = action / entry["vendored"]
        digest = hashlib.sha256(owner.read_bytes()).hexdigest()
        if digest != entry["sha256"] or owner.read_bytes() != consumer.read_bytes():
            raise SystemExit("Relay pin does not contain the exact current owner helper bytes")
        hashes[upstream] = digest
    path = action / "scripts/render_repository_intelligence_search.py"
    spec = importlib.util.spec_from_file_location("qualified_relay_search", path)
    if spec is None or spec.loader is None:
        raise SystemExit("Relay reader is unavailable")
    search = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(search)  # Relay verifies its own immutable byte lock.
    projection = load_projection(ROOT / "fixtures/repository-intelligence/observatory-active.input.json")
    projection["entities"][0]["title"] = None
    projection["entities"][1]["title"] = '<script>alert("example")</script>'
    snapshot = build_repository_snapshot(projection, search_attribution=True)
    records = snapshot["views"]["search"]["records"]
    del records[2]["search_fields"]  # Real migration shape: matched, unavailable attribution.
    private = {"visibility": "private", "title": "PRIVATE-SENTINEL", "search_fields": "malformed"}
    records.append(private)  # Admission must precede validation, text and counts.
    summary = {"generated_at": snapshot["observed_at"], "repository": {
        "name": projection["repository"], "source_commit": projection["represented_commit"]},
        "states": {"execution": {"failure": 0, "success": 0, "unknown": 1}}}
    kwargs = dict(snapshot=snapshot, summary=summary, repository=projection["repository"], source_commit=projection["represented_commit"])
    rendered = search.render_page(**kwargs)
    assert rendered == search.render_page(**kwargs), "Relay rendering is nondeterministic"
    assert "PRIVATE-SENTINEL" not in rendered
    assert '<script>alert("example")</script>' not in rendered
    assert "&lt;script&gt;" in rendered
    assert "Field attribution unavailable in this snapshot." in rendered
    assert "<noscript>" in rendered
    assert 'data-filter-query' in rendered and 'data-filter-extra="freshness"' in rendered
    parsed = Records()
    parsed.feed(rendered)
    admitted = records[:-1]
    assert [identifier for identifier, _ in parsed.records] == [record["id"] for record in admitted]
    for record, (_, query_record) in zip(admitted, parsed.records):
        names = ["title", "key", "kind", "state", "repository", "search_text"]
        if "search_fields" in record:
            names.append("search_fields")
        assert query_record == {name: record[name] for name in names}
        assert record["canonical_url"] in parsed.sources
        assert search.search_contract.match_search_record(query_record, record["key"]) == match_search_record(record, record["key"])
    vectors = json.loads((ROOT / "fixtures/search-field-attribution/v1.json").read_text())
    for case in vectors["cases"]:
        for query in case["queries"]:
            assert search.search_contract.match_search_record(deepcopy(case["record"]), query["query"]) == query["expected"]
    browser = action / lock["files"]["contracts/search-fields.v1.js"]["vendored"]
    subprocess.run(["node", str(ROOT / "tests/javascript/search-fields.test.mjs"), str(browser)], check=True, stdout=sys.stderr)
    print(json.dumps({
        "schema": "egohygiene.observatory.relay-search-handoff-proof/v1",
        "relay_commit": revision, "relay_owner_pin": lock["source_commit"],
        "owner_helper_sha256": hashes, "public_records": len(admitted),
        "partial_adoption": True, "private_record_excluded_before_validation": True,
        "hostile_title_escaped": True, "null_title_preserved": True,
        "record_order_and_canonical_sources_preserved": True,
        "deterministic_rendering": True, "shared_queries": sum(len(case["queries"]) for case in vectors["cases"]),
        "limits": ["local source integration", "no hosted publication", "no browser or accessibility qualification", "Relay #102 remains independently owned"]
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
