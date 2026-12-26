"""Exercise the comparison with real and deliberately incomplete input."""

import copy
import json
import unittest
from hashlib import sha256
from pathlib import Path

from observatory import benchmarks

ROOT = Path(__file__).resolve().parents[1]
PILOT = ROOT / "docs/benchmarks/pilot"
SYNTHETIC = PILOT.parent / "synthetic"
AS_OF = "2026-12-26T11:28:40Z"


def load(path):
    return json.loads((path / "claim.json").read_bytes()), (
        path / "runs.json"
    ).read_bytes()


def edited(mutate):
    claim, data = load(PILOT)
    value = json.loads(data)
    mutate(value["runs"])
    raw = json.dumps(value).encode()
    claim["evidence"][0]["sha256"] = sha256(raw).hexdigest()
    return benchmarks.compare(claim, raw, AS_OF)


class BenchmarkTests(unittest.TestCase):
    def test_snapshots(self):
        for path in (PILOT, SYNTHETIC):
            model = benchmarks.compare(*load(path), AS_OF)
            self.assertEqual(json.loads((path / "comparison.json").read_bytes()), model)
            self.assertEqual(
                (path / "comparison.md").read_text(), benchmarks.markdown(model)
            )
        self.assertEqual(
            sha256((PILOT / "capture.py").read_bytes()).hexdigest(),
            load(PILOT)[0]["procedure"]["task"]["sha256"],
        )
        self.assertEqual(
            sha256(Path(benchmarks.claims.__file__).read_bytes()).hexdigest(),
            "54ca941e98526981a2950646f5b2f3bcdd3c725862590c510ba6d4855e893b88",
        )

    def test_pilot(self):
        result = benchmarks.compare(*load(PILOT), AS_OF)
        self.assertEqual(12, len(result["runs"]))
        for summary in result["summaries"][1:]:
            size = summary["metrics"]["bytes"]["groups"][0]
            self.assertEqual(4, size["paired_delta"]["n"])
            self.assertLess(size["paired_delta"]["median"], 0)
            self.assertEqual(
                0, summary["metrics"]["success"]["groups"][0]["paired_delta"]["mean"]
            )

    def test_mismatched_context(self):
        for key in benchmarks.KEYS:

            def mutate(rows, field=key):
                row = next(r for r in rows if r["condition"] == "stock")
                row[field] = 1234 if field == "seed" else "unrelated"

            if key == "revision":
                with self.assertRaises(ValueError):
                    edited(mutate)
            else:
                group = edited(mutate)["summaries"][1]["metrics"]["bytes"]["groups"][0]
                self.assertEqual(3, group["paired_delta"]["n"])
                self.assertEqual(4, group["observed"]["n"])

    def test_failures_and_missing_values(self):
        model = benchmarks.compare(*load(SYNTHETIC), AS_OF)
        summary = model["summaries"][1]
        self.assertEqual(1, summary["status"]["failed"])
        self.assertEqual(2, summary["metrics"]["tokens"]["missing"])
        self.assertEqual([], summary["metrics"]["tokens"]["groups"])
        self.assertEqual(1, model["runs"][1]["values"]["retries"]["value"])
        report = benchmarks.markdown(model)
        for label in (
            "provider-reported",
            "estimated",
            "inferred",
            "unknown",
            "stale",
            "excluded",
            "passthrough",
            "cancelled",
        ):
            self.assertIn(label, report)

    def test_no_mixed_state_deltas(self):
        def change(rows):
            for row in rows:
                if row["condition"] == "stock":
                    row["values"]["bytes"]["state"] = "estimated"

        summary = edited(change)["summaries"][1]
        self.assertEqual(
            0, summary["metrics"]["bytes"]["groups"][0]["paired_delta"]["n"]
        )

    def test_stale_claim(self):
        model = benchmarks.compare(*load(PILOT), "2027-07-01T00:00:00Z")
        self.assertEqual("stale", model["runs"][0]["values"]["bytes"]["state"])
        self.assertEqual([], model["summaries"][0]["metrics"]["bytes"]["groups"])

    def test_no_private_or_unbound_evidence(self):
        original, raw = load(PILOT)
        for field, value in (("visibility", "restricted"), ("visibility", "unknown")):
            with self.assertRaises(ValueError):
                benchmarks.compare({**original, field: value}, raw, AS_OF)
        with self.assertRaises(ValueError):
            benchmarks.compare(original, raw + b" ", AS_OF)
        original["evidence"][0]["reference"] = {
            "access": "restricted",
            "locator": "evidence:hidden",
        }
        with self.assertRaises(ValueError):
            benchmarks.compare(original, raw, AS_OF)

    def test_ambiguous_unsafe_and_invalid_observations(self):
        def duplicate(rows):
            rows.append(copy.deepcopy(rows[0]))
            rows[-1]["id"] = "second-run"

        for mutate in (
            duplicate,
            lambda rows: rows[0].update(reason="[x](bad)"),
            lambda rows: rows[0]["values"]["success"].update(value=2),
            lambda rows: rows[0]["values"]["bytes"].update(value=True),
        ):
            with self.assertRaises(ValueError):
                edited(mutate)
