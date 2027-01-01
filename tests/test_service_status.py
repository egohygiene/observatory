"""End-to-end service evidence, disclosure and history controls."""

import io
import json
import stat
import tempfile
import unittest
from contextlib import redirect_stderr
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from jsonschema import Draft202012Validator, FormatChecker

from observatory.intelligence import ContractError, digest, json_text, load_json
from observatory.service_status import build, compare, STATES
from observatory.service_status_cli import main

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "fixtures/service-status"
BASE = load_json(FIXTURES / "catalog.input.json")
SCHEMA = load_json(ROOT / "schemas/service-status.v1.schema.json")
VALIDATOR = Draft202012Validator(SCHEMA, format_checker=FormatChecker())


def fleet(doc, **options):
    value, singles = build(doc, **options)
    VALIDATOR.validate(value)
    for single in singles.values():
        VALIDATOR.validate(single)
    return value


def components(doc, **options):
    return {c["id"]: c for c in fleet(doc, **options)["repositories"][0]["components"]}


class StatusTests(unittest.TestCase):
    def setUp(self):
        self.d = deepcopy(BASE)
        self.repo = self.d["repositories"][0]
        self.search = self.repo["components"][0]
        self.evidence = self.search["evidence"]
        self.incident = self.evidence["incidents"][0]

    def test_exports_are_reproducible_and_isolated(self):
        Draft202012Validator.check_schema(SCHEMA)
        expected = fleet(BASE)
        self.assertEqual(expected, load_json(FIXTURES / "fleet.json"))
        self.assertEqual(
            digest({k: v for k, v in expected.items() if k != "snapshot_id"}),
            expected["snapshot_id"],
        )
        self.repo["components"].reverse()
        self.evidence["incidents"].reverse()
        self.evidence["observations"].reverse()
        self.incident["updates"].reverse()
        self.assertEqual(expected, fleet(self.d))
        item = components(BASE)["search"]
        self.assertEqual("partial_outage", item["current"])
        self.assertEqual(
            ["healthy", "partial_outage"], [s["state"] for s in item["observations"]]
        )
        self.assertEqual("example-probe/0.1.0", item["provenance"]["adapter"])
        self.assertEqual("sync-delay", expected["summary"]["active_incidents"][0]["id"])
        self.assertEqual("index-rebuild", expected["summary"]["maintenance"][0]["id"])
        self.assertEqual(
            "https://status.example.org/status/", expected["repositories"][0]["url"]
        )

    def test_runtime_state_does_not_override_incidents(self):
        for state in STATES:
            self.evidence["observations"][-1]["state"] = state
            item = components(self.d)["search"]
            self.assertEqual(state, item["current"])
            self.assertEqual(1, len(fleet(self.d)["summary"]["active_incidents"]))
        self.evidence["observations"] = []
        self.assertEqual("unknown", components(self.d)["search"]["current"])

    def test_provider_down_expired_and_wrong_revision(self):
        item = components(BASE)["index"]
        self.assertEqual(
            ("stale", "unreachable", "healthy", "unknown"),
            tuple(
                item[k] for k in ("freshness", "availability", "last_known", "current")
            ),
        )
        self.evidence["availability"] = "unavailable"
        item = components(self.d)["search"]
        self.assertEqual(("current", "unknown"), (item["freshness"], item["current"]))
        self.evidence["availability"] = "available"
        self.d["as_of"] = "2026-12-28T12:15:00Z"
        self.assertEqual("stale", components(self.d)["search"]["freshness"])
        self.d["as_of"] = BASE["as_of"]
        self.repo["revision"] = "c" * 40
        self.assertEqual("stale", components(self.d)["search"]["freshness"])

    def test_monitoring_compatibility_and_redaction(self):
        for mode in ("unmonitored", "not_applicable", "unsupported"):
            self.search["monitoring"] = mode
            item = components(self.d)["search"]
            self.assertEqual(mode, item["monitoring"])
            self.assertEqual("unknown", item["current"])
        self.evidence["availability"] = "redacted"
        redacted = components(self.d)["search"]
        self.assertEqual([], redacted["incidents"])
        self.assertIsNone(redacted["provenance"])
        self.evidence["schema"] = "future"
        self.assertEqual("incompatible", components(self.d)["search"]["availability"])
        self.search["evidence"] = None
        self.assertEqual("unavailable", components(self.d)["search"]["availability"])

    def test_public_bytes_unchanged_at_each_visibility_boundary(self):
        before = build(self.d)
        for rows in (
            self.d["repositories"],
            self.repo["components"],
            self.evidence["observations"],
            self.evidence["incidents"],
            self.incident["updates"],
        ):
            for vis in ("private", "redacted", "not-publishable", "future", None):
                rows.append(dict(rows[0], visibility=vis, secret="never-disclose"))
                rows.append({"visibility": vis, "id": "private-sentinel"})
        self.evidence.update(
            raw_response="never-disclose", ci="passing", health_score=100
        )
        self.assertEqual(json_text(before), json_text(build(self.d)))
        self.assertEqual([], compare(BASE, self.d)["changes"])
        self.search["evidence"] = None
        missing = build(self.d)
        self.search["evidence"] = dict(self.evidence, visibility="private")
        self.assertEqual(missing, build(self.d))

    def test_explicit_local_selection_is_separate_and_schema_bound(self):
        other = deepcopy(self.repo)
        other.update(visibility="private", repository="example/hidden")
        self.d["repositories"].append(other)
        self.repo["components"].append(
            dict(self.search, visibility="private", id="local-only")
        )
        self.assertEqual(fleet(self.d), fleet(BASE))
        selected = fleet(self.d, local=True)
        self.assertEqual(2, len(selected["repositories"]))
        self.assertEqual("private-local", selected["audience"])
        self.assertIn("local-only", json_text(selected))
        selected["audience"] = "public"
        self.assertFalse(VALIDATOR.is_valid(selected))
        with self.assertRaises(ContractError):
            build(self.d, local="true")

    def test_malformed_entries_are_local(self):
        self.d["repositories"].extend(
            [
                {"visibility": "public", "repository": "other/private"},
                dict(self.repo, repository="example/missing", components=None),
                dict(self.repo, repository="example/future", schema="other"),
                dict(self.repo, repository="example/broken", revision="bad"),
            ]
        )
        self.repo["components"].extend(
            [dict(self.search, id="bad", name=[]), {"visibility": "public"}]
        )
        output = fleet(self.d)
        self.assertTrue(output["partial"])
        repos = {r["repository"]: r for r in output["repositories"]}
        self.assertEqual(
            {
                "example/broken": "malformed",
                "example/catalog": "partial",
                "example/future": "incompatible",
                "example/missing": "unavailable",
            },
            {k: r["availability"] for k, r in repos.items()},
        )
        self.assertEqual(
            "partial_outage", repos["example/catalog"]["components"][-1]["current"]
        )
        self.assertNotIn("other/private", json_text(output))

    def test_duplicates_cannot_vote_for_healthy(self):
        self.repo["components"].append(deepcopy(self.search))
        self.assertEqual(["index"], list(components(self.d)))
        self.assertTrue(fleet(self.d)["partial"])
        self.repo["components"].pop()
        self.evidence["observations"].append(deepcopy(self.evidence["observations"][0]))
        self.assertEqual("malformed", components(self.d)["search"]["availability"])

    def test_unsafe_anchors_and_future_time_are_dropped(self):
        for path in (
            "//secret.example",
            "/../test",
            "/a?token=foo",
            "/a%2Fb",
            "/a#x",
            "http://other/path",
        ):
            self.evidence["path"] = path
            item = components(self.d)["search"]
            self.assertEqual("malformed", item["availability"])
            self.assertNotIn(path, json_text(item))
        self.evidence["path"] = "/ref"
        self.evidence["verified_at"] = "2026-12-28T12:01:00Z"
        self.assertEqual("malformed", components(self.d)["search"]["availability"])
        self.d["origin"] = "https://key:password@secret.example"
        with self.assertRaises(ContractError):
            build(self.d)

    def test_disappearance_or_permission_loss_is_not_resolution(self):
        self.evidence["incidents"].pop(0)
        self.assertEqual([], compare(BASE, self.d)["changes"])
        self.assertEqual([], fleet(self.d)["summary"]["recently_resolved"])
        self.search["visibility"] = "private"
        self.assertNotIn("search", json_text(compare(BASE, self.d)))
        self.assertNotIn("sync-delay", json_text(fleet(self.d)))

    def test_resolution_requires_an_explicit_dated_update(self):
        self.incident["updates"].append(
            dict(
                self.incident["updates"][0],
                id="restored",
                state="resolved",
                at="2026-12-28T11:55:00Z",
                path="/status/restored",
            )
        )
        change = compare(BASE, self.d)["changes"][0]
        self.assertEqual("identified", change["incidents"][0]["before"])
        self.assertEqual("resolved", change["incidents"][0]["after"])
        self.assertFalse(change["history_conflict"])
        summary = fleet(self.d)["summary"]
        self.assertEqual([], summary["active_incidents"])
        self.assertEqual("sync-delay", summary["recently_resolved"][0]["id"])
        self.d["as_of"] = "2027-02-01T00:00:00Z"
        self.assertEqual([], fleet(self.d)["summary"]["recently_resolved"])
        self.assertEqual(2, len(components(self.d)["search"]["incidents"]))
        with self.assertRaises(ContractError):
            compare(self.d, BASE)

    def test_rewriting_same_update_cannot_prove_resolution(self):
        self.incident["updates"][-1]["state"] = "resolved"
        change = compare(BASE, self.d)["changes"][0]
        self.assertTrue(change["history_conflict"])
        self.assertEqual([], change["incidents"])
        self.evidence["observations"][-1]["state"] = "major_outage"
        self.assertEqual({}, compare(BASE, self.d)["changes"][0]["fields"])

    def test_bad_maintenance_dates_isolate_the_case(self):
        self.evidence["incidents"][1]["starts_at"] = "2030-01-01T12:00:00Z"
        result = fleet(self.d)
        self.assertEqual(1, len(result["summary"]["active_incidents"]))
        self.assertEqual([], result["summary"]["maintenance"])
        self.assertEqual("partial", components(self.d)["search"]["incident_coverage"])

    def test_offline_cli_no_overwrite_or_network(self):
        with (
            tempfile.TemporaryDirectory() as folder,
            patch("socket.socket", side_effect=AssertionError("network")),
        ):
            out = Path(folder) / "run"
            src = str(FIXTURES / "catalog.input.json")
            args = ["--input", src, "--output", str(out), "--previous", src]
            self.assertEqual(0, main(args))
            self.assertEqual(0o700, stat.S_IMODE(out.stat().st_mode))
            self.assertEqual(
                (FIXTURES / "fleet.json").read_bytes(),
                (out / "fleet.json").read_bytes(),
            )
            self.assertEqual(
                (FIXTURES / "catalog.repository.json").read_bytes(),
                (out / "repositories/example--catalog.json").read_bytes(),
            )
            self.assertEqual(
                [], json.loads((out / "changes.json").read_bytes())["changes"]
            )
            with redirect_stderr(io.StringIO()) as err:
                self.assertEqual(2, main(args))
            self.assertNotIn(folder, err.getvalue())
