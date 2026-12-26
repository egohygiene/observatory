"""Render a local, public benchmark evidence bundle. Never run the recorded command."""

import argparse
import json
import statistics
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path

from . import _hygiene_claims as claims

LAYERS = {
    "Size": ("bytes", "tokens", "prefix_bytes", "compression_ratio"),
    "Fidelity": (
        "protected_recall",
        "retrievals",
        "faithfulness",
        "constraints_preserved",
    ),
    "System cost": (
        "latency_ns",
        "cache_hits",
        "billed_usd",
        "local_usd",
        "memory_bytes",
        "retries",
    ),
    "Task outcome": ("tests_passed", "patch_valid", "success", "violations"),
}
METRICS = {metric for layer in LAYERS.values() for metric in layer}
CONDITIONS = ("baseline", "stock", "experimental", "ablation")
STATUSES = ("completed", "failed", "excluded", "cancelled", "passthrough")
KEYS = (
    "task",
    "seed",
    "dataset",
    "fixture",
    "agent",
    "model",
    "configuration",
    "revision",
    "environment",
)
NUMERIC = {
    "measured",
    "verified",
    "estimated",
    "provider-reported",
    "inferred",
    "reported",
}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def cell(raw, effective):
    claims.closed(raw, {"value", "state"})
    state, value = raw["state"], raw["value"]
    require(state in claims.STATES, "invalid value state")
    if value is not None:
        claims.number(value)
        require(
            value >= 0 and state not in {"unknown", "blocked", "not-applicable"},
            "invalid measurement",
        )
    else:
        require(
            state not in NUMERIC, "missing value requires an explicit missing state"
        )
    # The claim bounds the whole experiment. Never upgrade an observation.
    if (
        (
            effective in {"stale", "blocked", "unverified", "unknown", "not-applicable"}
            and value is not None
        )
        or effective
        in {
            "provider-reported",
            "estimated",
            "reported",
            "inferred",
        }
        and state in {"measured", "verified"}
    ):
        state = effective
    return {"state": state, "value": value, "declared": raw["state"]}


def stats(values):
    if not values:
        return {"n": 0, "mean": None, "median": None, "range": None}
    return {
        "n": len(values),
        "mean": statistics.fmean(values),
        "median": statistics.median(values),
        "range": [min(values), max(values)],
    }


def summarize(runs, metrics):
    by_condition = defaultdict(dict)
    for row in runs:
        key = tuple(row[k] for k in KEYS)
        group = by_condition[row["condition"]]
        require(key not in group, "ambiguous duplicate condition and pairing key")
        group[key] = row
    require("baseline" in by_condition, "baseline required")
    summaries = []
    for name in CONDITIONS:
        if name not in by_condition:
            continue
        rows = by_condition[name]
        status = Counter(r["status"] for r in rows.values())
        result = {
            "condition": name,
            "runs": len(rows),
            "status": {s: status[s] for s in STATUSES},
            "metrics": {},
        }
        for metric in metrics:
            observations = defaultdict(list)
            deltas = defaultdict(list)
            missing = 0
            for key, row in rows.items():
                val = row["values"][metric]
                state, value = val["state"], val["value"]
                missing += value is None
                if row["status"] != "completed" or state not in NUMERIC:
                    continue
                observations[state].append(value)
                base = by_condition["baseline"].get(key)
                if name != "baseline" and base and base["status"] == "completed":
                    other = base["values"][metric]
                    if other["state"] == state:
                        deltas[state].append(value - other["value"])
            result["metrics"][metric] = {
                "missing": missing,
                "groups": [
                    {
                        "state": s,
                        "observed": stats(observations[s]),
                        "paired_delta": stats(deltas[s]),
                    }
                    for s in sorted(observations)
                ],
            }
        summaries.append(result)
    return summaries


def compare(claim, raw_bytes, as_of):
    """One experiment, one authoritative claim and its public, digest-bound run log."""
    registry = Path(__file__).with_name("data") / "hygiene.public-repositories.v1.json"
    repos = {
        r["full_name"]
        for r in json.loads(registry.read_bytes())["repositories"]
        if r["visibility"] == "public"
    }
    public = claims.project_public(claim, as_of=as_of, public_repositories=repos)
    require(
        public and claim["kind"] == "benchmark" and public["revision"],
        "public benchmark required",
    )
    evidence = claim["evidence"]
    require(
        len(evidence) == 1
        and evidence[0]["id"] in claim["verification"]["evidence_ids"]
        and evidence[0]["sha256"] == sha256(raw_bytes).hexdigest()
        and evidence[0]["reference"]["access"] == "public",
        "run log must match the verified evidence handle",
    )
    # External locators and arbitrary claim text never appear in the projection.
    public.pop("evidence_references")
    public.update(
        repository=claim["subject"]["repository"], sha256=evidence[0]["sha256"]
    )
    public["id"] = claim["id"]
    data = claims.parse(raw_bytes)
    claims.closed(data, {"schema", "metrics", "runs"})
    require(data["schema"] == "observatory.benchmark-runs/v1", "unknown run format")
    metrics = data["metrics"]
    require(
        isinstance(metrics, list)
        and metrics
        and len(set(metrics)) == len(metrics)
        and set(metrics) <= METRICS,
        "unknown or duplicate metric",
    )
    require(isinstance(data["runs"], list) and data["runs"], "empty experiment")
    ids, runs = set(), []
    for row in data["runs"]:
        claims.closed(row, {"id", "condition", "status", "reason", "values", *KEYS})
        for field in ("id", "reason", *KEYS):
            if field != "seed":
                claims.identity(row[field])
        require(type(row["seed"]) is int and 0 <= row["seed"] < 2**64, "invalid seed")
        require(
            all(row[k] not in claims.UNKNOWN_VALUES for k in KEYS if k != "seed"),
            "unknown pairing input",
        )
        require(row["revision"] == public["revision"], "mixed represented revisions")
        require(
            row["id"] not in ids
            and row["condition"] in CONDITIONS
            and row["status"] in STATUSES,
            "invalid condition, status or duplicate run",
        )
        ids.add(row["id"])
        require(
            type(row["values"]) is dict and row["values"].keys() <= set(metrics),
            "undeclared observation",
        )
        values = {
            m: cell(
                row["values"].get(m, {"state": "unknown", "value": None}),
                public["state"],
            )
            for m in metrics
        }
        for metric in (
            "protected_recall",
            "faithfulness",
            "success",
            "patch_valid",
            "constraints_preserved",
        ):
            if metric in values and values[metric]["value"] is not None:
                require(values[metric]["value"] <= 1, "expected a fraction")
        for cost, forbidden in (
            ("local_usd", "provider-reported"),
            ("billed_usd", "estimated"),
        ):
            require(
                cost not in values or values[cost]["declared"] != forbidden,
                "mixed cost sources",
            )
        runs.append({**row, "values": values})
    return {
        "schema": "observatory.benchmark-comparison/v1",
        "as_of": as_of,
        "claim": public,
        "runs": runs,
        "summaries": summarize(runs, metrics),
    }


def describe(s):
    if not s["n"]:
        return "n=0"
    low, high = s["range"]
    return f"n={s['n']}, {s['mean']:.6g}, {s['median']:.6g}, [{low:.6g}, {high:.6g}]"


def markdown(model):
    c = model["claim"]
    lines = [
        "# Benchmark comparison",
        "",
        f"Evidence set **{c['id']}**. Review its [scope and limitations](claim.json) before interpreting the results.",
        "",
        f"{c['repository']} at `{c['revision']}` · {c['state']} · verification date {c['verified_at'] or 'unknown'}",
        "",
        f"Assessed {model['as_of']}. [Raw runs](runs.json) · [Comparison JSON](comparison.json)",
        "",
        "Descriptive only. Each summary shows count, mean, median and observed range.",
        "Differences subtract the matched baseline. Ranges are not confidence intervals.",
        "Only completed numeric observations contribute. Missing values never become zero.",
        "",
        "## Coverage",
        "",
    ]
    for group in model["summaries"]:
        counts = ", ".join(f"{n} {s}" for s, n in group["status"].items())
        lines.append(f"- **{group['condition']}** — {counts}")
    for layer, names in LAYERS.items():
        lines.extend(["", f"## {layer}", ""])
        for group in model["summaries"]:
            for name in names:
                metric = group["metrics"].get(name)
                if metric is None:
                    continue
                prefix = (
                    f"- {group['condition']} / {name} · {metric['missing']} missing"
                )
                if not metric["groups"]:
                    lines.append(prefix + " · no eligible observations")
                for item in metric["groups"]:
                    line = (
                        f"{prefix} · **{item['state']}** · {describe(item['observed'])}"
                    )
                    if group["condition"] != "baseline":
                        line += f" · paired difference {describe(item['paired_delta'])}"
                    lines.append(line)
    lines.extend(["", "## Individual runs", ""])
    for r in model["runs"]:
        context = ", ".join(f"{k} {r[k]}" for k in KEYS if k != "revision")
        cells = ", ".join(
            f"{m} {v['value'] if v['value'] is not None else 'missing'} ({v['state']})"
            for m, v in r["values"].items()
        )
        lines.extend(
            [
                f"### {r['id']} · {r['condition']} · {r['status']} ({r['reason']})",
                "",
                context,
                "",
                cells,
                "",
            ]
        )
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("--as-of", required=True)
    args = parser.parse_args()
    path = args.bundle
    for name in ("claim.json", "runs.json", "comparison.json", "comparison.md"):
        require(not (path / name).is_symlink(), "unsafe bundle path")
    model = compare(
        claims.parse((path / "claim.json").read_bytes()),
        (path / "runs.json").read_bytes(),
        args.as_of,
    )
    (path / "comparison.json").write_text(
        json.dumps(model, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    (path / "comparison.md").write_text(markdown(model), encoding="utf-8")


if __name__ == "__main__":
    main()
