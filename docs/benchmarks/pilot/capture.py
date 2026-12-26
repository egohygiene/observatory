"""Standalone, bounded example producer. Never called from Observatory."""

import gzip
import json
import platform
import random
import statistics
import subprocess
import time
import zlib
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path

REVISION = "d475f95ce8b6d899a40418397b96abb9201b5e90"
INPUT = "src/observatory/data/hygiene.public-repositories.v1.json"
ROOT = Path(__file__).resolve().parent
CONDITIONS = ["baseline", "stock", "experimental"]
SEED = 42


def measure(source, document, condition, seed):
    start = time.perf_counter_ns()
    if condition == "baseline":
        packed, restored = source, source
    elif condition == "stock":
        packed = json.dumps(
            document, separators=(",", ":"), ensure_ascii=False
        ).encode()
        restored = packed
    else:
        packed = gzip.compress(source, compresslevel=6, mtime=0)
        restored = gzip.decompress(packed)
    decoded = json.loads(restored)
    elapsed = time.perf_counter_ns() - start
    protected = ("organization", "observed_at")
    recall = sum(decoded.get(k) == document[k] for k in protected) / len(protected)
    values = {
        "bytes": len(packed),
        "compression_ratio": len(source) / len(packed),
        "protected_recall": recall,
        "latency_ns": elapsed,
        "retries": 0,
        "success": int(decoded == document),
    }
    return {
        "id": f"{condition}-{seed}",
        "task": "json-roundtrip-v1",
        "seed": seed,
        "dataset": "repository-catalog-v1",
        "fixture": sha256(source).hexdigest(),
        "agent": "python-" + platform.python_version(),
        "model": "no-model-v1",
        "configuration": "roundtrip-v1",
        "revision": REVISION,
        "environment": "local-python",
        "condition": condition,
        "status": "completed",
        "reason": "finished",
        "values": {k: {"value": v, "state": "measured"} for k, v in values.items()},
    }


def write(name, value):
    raw = (json.dumps(value, indent=2) + "\n").encode()
    (ROOT / name).write_bytes(raw)
    return sha256(raw).hexdigest()


def main():
    raw = subprocess.check_output(["git", "show", f"{REVISION}:{INPUT}"])
    doc = json.loads(raw)
    rows = []
    for seed in range(SEED, SEED + 4):
        order = CONDITIONS.copy()
        random.Random(seed).shuffle(order)
        rows.extend(measure(raw, doc, condition, seed) for condition in order)
    digest = write(
        "runs.json",
        {
            "schema": "observatory.benchmark-runs/v1",
            "metrics": list(rows[0]["values"]),
            "runs": rows,
        },
    )
    when = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    script = sha256(Path(__file__).read_bytes()).hexdigest()
    task = {"id": "json-roundtrip", "version": "1.0.0", "sha256": script}
    fixture = {
        "id": "repository-catalog",
        "version": "1.0.0",
        "sha256": sha256(raw).hexdigest(),
    }
    baseline = [
        r["values"]["bytes"]["value"] for r in rows if r["condition"] == "baseline"
    ]
    write(
        "claim.json",
        {
            "schema": "egohygiene.claim-provenance/v1",
            "version": "1.0.0-alpha.1",
            "id": "benchmark.catalog-size",
            "kind": "benchmark",
            "state": "measured",
            "visibility": "public",
            "subject": {
                "id": "observatory",
                "repository": "egohygiene/observatory",
                "component": "catalog",
                "revision": REVISION,
                "tag": None,
                "released_version": None,
            },
            "statement": "The unmodified catalog size is the byte baseline for the paired representation pilot.",
            "environment": {
                "id": "local-python",
                "architecture": platform.machine(),
                "platform": platform.system().lower(),
                "runtime": {"id": "python", "version": platform.python_version()},
                "dependencies": [],
            },
            "procedure": {
                "id": "json-roundtrip",
                "version": "1.0.0",
                "kind": "command",
                "command": ["python3", "docs/benchmarks/pilot/capture.py"],
                "configuration": task,
                "dataset": fixture,
                "task": task,
                "fixture": fixture,
                "seed": SEED,
            },
            "measurement": {
                "metric": "bytes",
                "definition": "Original catalog bytes per baseline run.",
                "unit": "bytes",
                "aggregation": "mean",
                "sample_count": len(baseline),
                "value": statistics.mean(baseline),
                "uncertainty": None,
            },
            "evidence": [
                {
                    "id": "run-log",
                    "reference": {
                        "access": "public",
                        "locator": "https://github.com/egohygiene/observatory/blob/main/docs/benchmarks/pilot/runs.json",
                    },
                    "sha256": digest,
                    "captured_at": when,
                    "retained_until": "2027-12-31T23:59:59Z",
                }
            ],
            "verification": {
                "at": when,
                "responsible": "local-pilot",
                "method": "measurement",
                "evidence_ids": ["run-log"],
            },
            "valid_until": "2027-06-30T23:59:59Z",
            "superseded_by": None,
            "limitations": [
                "One source file and host. Seeds change execution order only."
            ],
            "exclusions": ["Network, disk transfer, models and provider accounting."],
            "confounders": [
                "Interpreter warmup, scheduling and zlib " + zlib.ZLIB_RUNTIME_VERSION
            ],
        },
    )


if __name__ == "__main__":
    main()
