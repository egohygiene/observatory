# Reading benchmark evidence

Open the [catalog pilot](pilot/comparison.md) or the
[synthetic failure exercise](synthetic/comparison.md). Each report links
to the downloadable run log, the scope and limits of the claim, and a
machine-readable comparison. Review the input files for public release
separately. The renderer reads a local, already approved bundle and
never fetches a URL or executes a command in the evidence.

## Rebuild from the repository root

```sh
export PYTHONPATH=src
for example in synthetic pilot
do
  python3 -m observatory.benchmarks "docs/benchmarks/$example" --as-of 2026-12-26T11:28:40Z
done
python3 -m unittest discover -s tests -p test_benchmarks.py
```

Use a new explicit UTC time to reassess freshness. The CLI replaces only
comparison.json and comparison.md in the chosen local example directory.
Inputs are bounded to 1 MiB each by the owner parser. Supply a trusted
directory. Symlinks to other artifacts are rejected.

## Read contract

- **claim.json** is a public Hygiene benchmark with one public evidence
  record for the exact bytes of runs.json, referenced by verification.
  The [Hygiene #30](https://github.com/egohygiene/hygiene/issues/30)
  validator is pinned [verbatim](https://github.com/egohygiene/hygiene/blob/0c2ac9b67e0deb0a62172976c6b9865e5bfb1569/tools/claims.py)
  as [the local adapter](../../src/observatory/_hygiene_claims.py) under the
  same MIT license. Its digest is tested. Upgrade the pin and test together.
  The packaged public repository register limits admission. Arbitrary
  commands, prose and external locators are omitted from both projections.
  A digest checks binding. It cannot authenticate the producer.
- **runs.json** uses `observatory.benchmark-runs/v1`. Declare the metrics
  once, then provide each uniquely identified attempted run, condition,
  status, reason code and pairing fields. Use stable lower-case identifiers
  with versions for task, dataset, fixture, agent, model, configuration and
  environment. Include the full represented revision and integer seed.
  Include all settings shared by the experiment in configuration and keep
  the treatment in condition. Change the environment identifier if the
  runtime or platform changes. The example's seed varies execution order.
  Record retries in the same run. Reject ambiguous replicates.
- **comparison.json** uses `observatory.benchmark-comparison/v1`. The
  qualified claim and per-run values preserve declared and effective states.
  Each condition has status counts and per-metric missing counts across all
  attempts. Only completed values with the same effective state contribute
  to a group. A paired difference additionally needs an exact match on
  every pairing field with a completed baseline. A failed attempt remains
  visible even when no metric can be summarized. Task failure can also be
  measured as zero success in a completed run.
- **comparison.md** renders headings and text for every layer and run.
  Read size in bytes or tokens and compression as original divided by
  stored size. Fidelity records protected recall, preserved constraints,
  retrieval counts or faithfulness. Runtime is nanoseconds, memory bytes,
  cache hits and retries are counts. Keep provider bills and local cost
  estimates in separate USD fields. Task outcomes cover tests, patch
  validity, success and violations. A missing cell is unknown. An omitted
  metric is outside the experiment.

Measured denotes a bounded observation. Verified denotes a specific checked
outcome. Provider-reported values come from a provider. Estimated and
inferred values retain different labels and need assumptions in the claim.
Reported values remain attributed. Unverified, stale, blocked, unknown and
not-applicable values never contribute to numerical summaries. A stale
claim demotes current-looking cells. Read the claim's verification date and
limitations alongside each group. Ranges describe observed variation only.

## What the pilot tested

The [standalone example producer](pilot/capture.py) reads the public repository
catalog at the represented Git commit, then compares original JSON, compact
JSON and gzip level 6. Each of four seeds shuffles three conditions. The
timer includes in-memory transformation, restoration and JSON parsing. It
excludes initial file access and equality checks. Recall compares the
organization and observation timestamp. Success compares the entire decoded
object. The producer is a separate example outside the package.

All twelve decoded objects matched. Original, compact and gzip forms used
35,117, 25,247 and 5,313 bytes respectively. The smallest took the most
time here. A single file and four orders on a shared host cannot estimate
population uncertainty, model quality, network performance or billing.
The synthetic set demonstrates missingness and state handling only.

To repeat the pilot, use a disposable checkout with the represented commit,
run `python3 docs/benchmarks/pilot/capture.py` there, then rebuild that
example using a clock at or after capture. The script replaces the pilot
inputs. Timings and dates will vary. Keep the checked-in evidence for
comparison.
