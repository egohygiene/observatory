# Offline service status and incident history

[Observatory #23](https://github.com/egohygiene/observatory/issues/23) provides a
draft read model for selected service evidence. The [example input](../fixtures/service-status/catalog.input.json),
[repository file](../fixtures/service-status/catalog.repository.json) and
[fleet file](../fixtures/service-status/fleet.json) are fictional. They show
a partial outage with a human-authored incident, separate maintenance and
an unreachable monitor whose last healthy result has expired.

## Build and compare

Install the package and run from the checkout. Use a new output directory
each time. No service, credentials, database or wall clock are required.

```sh
observatory-status --input fixtures/service-status/catalog.input.json --output sample
cmp sample/fleet.json fixtures/service-status/fleet.json
cmp sample/repositories/example--catalog.json fixtures/service-status/catalog.repository.json
```

To compare retained inputs, add `--previous earlier.input.json` to a build
of the later input. The command replays both at their own UTC boundaries.
Retain the source exports separately, with their revisions and checksums.
The [v1 draft schema](../schemas/service-status.v1.schema.json) covers both
snapshot scopes. Each snapshot ID hashes the canonical projected JSON before
adding the ID. It can establish consistency with a retained projection.
Authenticity and disclosure decisions belong to the evidence owner.

## Input boundary

The [Hygiene contract](https://github.com/egohygiene/hygiene/issues/62)
and [Relay workflow](https://github.com/egohygiene/relay/issues/41)
are open. This adapter accepts the exact Observatory draft versions shown
in the fixture. No upstream approval or production feed is implied.

| Selection | Required meaning |
| --- | --- |
| Input | One organization, approved HTTPS site origin, UTC `as_of` and selected repository declarations. Only the exact input version is supported. The origin must be safe for the selected audience. |
| Repository | Canonical organization/name, 40-digit Git revision, stable surface ID, path, visibility and source schema. Null components mean an unavailable source. An explicitly empty list carries no service observation. |
| Component | Stable ID within the surface, approved display name, owner role, monitoring applicability and optional evidence. Surface and component IDs must remain stable between runs. |
| Evidence | Source version, authorized visibility, adapter and collector versions, availability, verification and generation times, lifetime in seconds, evidence path, observations and incident coverage. Verification precedes or equals generation. Generation cannot exceed the evaluation boundary. |
| Observation | Stable ID, evidence path, explicit public or private visibility, revision, UTC time, state and source authority. Provide a separate record for each change. A tie or duplicate ID cannot establish the latest state. |
| Incident or maintenance | Component-local ID, kind, impact, visibility and dated updates with stable IDs, visibility, authority, source path and state. Maintenance needs a positive schedule window. Use explicit updates to record resolution, completion or cancellation. |

Use UTC timestamps ending in Z. Paths are absolute paths relative to the
approved site origin. Arbitrary hosts, traversal, query strings and
fragments are rejected. Export only reviewed metadata. Keep credentials,
internal addresses, raw logs, provider prose and personal identity out of
the selection. The reader cannot decide whether an otherwise valid name
or site path is appropriate for public display.

## Reading the output

- `current` is a derived display state. Only a monitored component with
  available, matching-revision evidence strictly inside its freshness
  window can show the latest observed state. Retain `last_known` as
  historical context, even when it says healthy. Do not render it as
  current while the source is stale or unreachable.
- `monitoring`, `availability`, `freshness` and `incident_coverage` are
  independent. `partial` signals incomplete collection or interpretation.
  An outage on a completely observed fleet need not produce a partial
  export. Keep these facts separate from CI, package releases, Hygiene,
  audits, security posture and Repository Intelligence health.
- `summary` indexes components needing attention, reported active incidents,
  scheduled and ongoing maintenance, and incidents explicitly resolved
  within the last 30 days. Inspect each component for details, supporting
  links and older history. If the incident source is incomplete, label
  these entries as last reported. Empty arrays carry no uptime guarantee.
- `changes.json` lists changed fields and incident transitions for identities
  in the later selection. A missing incident never emits a resolution.
  Do not reconstruct hidden names from earlier outputs. Rewritten retained
  facts or regressive history set `history_conflict`. Review the originals
  before using a conflicting comparison.
- A malformed envelope stops the build. One malformed visible component
  receives unknown state. Ambiguous visible identities are omitted and
  mark their enclosing collection partial. An unsupported source version
  is incompatible. No monitor or fallback collection is attempted.

## Disclosure and consumers

The default audience includes only explicitly public records at every
level. Filtering precedes grouping, counts, summaries and hashing.
Non-publishable, redacted and unknown visibility classes stay excluded.
An owner can explicitly declare a public component with redacted evidence
to show that component without exposing provider details. A selected
private/local run requires `--private-local` and an already authorized operator.
Keep its directory, inputs and comparisons private. A flag cannot establish
permission. Each output root is created with owner-only permissions and
must be new.

- **Relay** can generate a reviewed selection offline, retain both inputs
  and validate the resulting repository file. Check proposed versions
  before adopting this interface. Reconcile them with the owner contracts
  when those land.
- **[Organization site](https://github.com/egohygiene/.github/issues/33)**
  can consume only approved public `fleet.json` files and link through the
  supplied surface and evidence URLs. Require a fresh publishing boundary.
  Never copy a local export or treat the fictional fixture as live status.
- **[Pace](https://github.com/egohygiene/pace/issues/15)** can use explicitly
  declared monitoring, owner, compatibility and coverage fields to select
  a rollout candidate. An omitted repository conveys no applicability
  judgment. A live canary and publication remain separate work.
