# Organization roadmap module alpha

Tracking: [Observatory #22](https://github.com/egohygiene/observatory/issues/22).
The standalone output contract is
`egohygiene.observatory.organization-roadmap/v1`, exact `1.0.0-alpha.1`.
Its [closed schema](../schemas/organization-roadmap.v1.schema.json) and pure
`build_organization_roadmap` / `validate_organization_roadmap` API compose the
existing proposed Hygiene organization source and supplied public Repository
Intelligence inputs. Observatory does not edit strategy, authenticate human
review, choose priorities, or derive strategic completion from delivery activity.

## Inputs and owner pins

Hygiene's `organization/roadmap.v1.json` and composition contract at
`d51043f1e4d2ddc22ef4534bd0d65c0053afcbda` own organization intent. Contract
status remains proposed and approval remains null. The unchanged native owner
checker, RI validator, vocabulary and schemas are hash-bound in
[the owner lock](../contracts/hygiene.organization-roadmap.v1.lock.json).
The actual canonical bytes are also present at inspected source
`ff4abbb19da40e73aeb0a83a9b0b904ef6faabed`; selecting that source does not
update the document's November 14 observation clocks or inferred placements.

The module separately selects the already-supported native Relay97 public30
profile at Hygiene `eaee94c059e286530e739fe82a9498afd0a4bf00`. Its artifact is
`3d45e21d…`, not a consumer-authored roster. The [admission capsule](../contracts/relay.organization-roadmap-admission.v1.lock.json)
retains the unchanged native helper, explicit profile lock and exact artifact.
The native `validate_selection` seam authenticates the rows and receipt offline.
Older conformance/review defaults retain their original public28 artifact.

Inputs may be exact Hygiene RI alpha.1/alpha.2 projections or Observatory
repository alpha.2 snapshots. Saved snapshots are checked against their graph
and recomputed views. Their original upstream generator is not retained by the
RI read-model contract, so its opaque original projection digest is not claimed
to be independently reconstructed. Raw projections use the existing native
Hygiene semantic validator. Neither path introduces another vocabulary.

## Output and joins

The output retains:

- `strategy.source`: immutable canonical source reference and verified input byte
  digest; `strategy.document`: original header, sources, clocks and events;
- `initiatives`: stable existing RI identities and one copy of each canonical
  definition in the module's explicit `egohygiene.organization-roadmap` wrapper;
- `repository_nodes`: stable repository-step references, exact expected source
  IDs, a binding resolution and separately scoped observed step/evidence;
- `repository_snapshots`: grouped repository/revision/observation metadata,
  original nine-domain coverage and original dependency/blocking edges with
  their assertions, freshness and provenance;
- `relationships`: source-declared `depends-on`, `supersedes` and `implements`
  references, categorical confidence and original provenance; and
- deterministic queries and a content seal.

The wrapper's rich source state remains unchanged. Compatibility display values
map `completed` to `complete` and `proposed` to `planned`; paused/optional intent
maps to unknown rather than execution readiness. The original value, horizon,
owner, applicability, review and supersession remain available in the definition.
The [namespace compatibility review](reviews/2026-12-10-organization-roadmap-compatibility.md)
distinguishes this standalone wrapper from canonical RI graph extensions.

`matched` requires the expected immutable revision, repository, key and roadmap
source URL. A same-key observation at another revision stays `different_revision`.
Missing, uncollected, partial-missing, unavailable, failed, not-applicable,
unversioned, ambiguous and not-found references remain distinct. A known
positive legacy record can be source-bound while its inventory completeness
still remains unavailable. Contextual external nodes do not substitute for a
root repository observation. Repository-only nodes remain visible without
manufactured organization significance.

Observed candidate content may be shown alongside an unresolved binding, but a
renderer must expose `resolution` rather than treating the observation as the
canonical strategy's accepted decomposition. Actual source freshness remains
separate from collection coverage and the module's explicit evaluation time.

Evidence is a bounded four-hop source-graph neighborhood over existing issue,
PR, commit, check, release, deployment and ADR relationships. It preserves
relationship types and provenance, and declares truncation. It does not claim
complete provider collection. Authored issue references are still authored
references, not collected provider state. The descriptor's `selection_digest`
explicitly covers only roadmap, dependency and selected evidence content;
unselected actors/history and optional outer extensions cannot influence public
output or this digest. It is not a claimed whole-artifact digest.

## Queries, comparison and privacy

`horizons`, `states`, `repositories`, `dependencies`, `human_review`, `drift` and
`evidence` are standalone versioned queries. Dependency layers are structural,
inferred parallel candidates with execution eligibility unassessed. They are not
Pace focus selections. Review references remain source claims; account
authentication is not performed. Later observation timestamps do not prove that
content changed. The source-declared composition is never an exhaustive fleet
inventory.

Before/after comparison reports stable-ID additions, removals and changed paths,
not causes, priority changes, acceptance or automatic source edits.

Only the public canonical source is admitted by this module. Restricted roots
are refused before protected prose, IDs, counts or digests are used. Public input
cannot reference unadmitted repositories. Private/unadmitted repository inputs
are omitted before validation or aggregation, without names or placeholder
counts. Authorized private/local strategy needs an appropriate qualified public
source boundary before selecting this public module; a private source must not
be mislabeled with the fixed public canonical source URL. Classification and
source review remain upstream responsibilities.

## Offline use and actual canary

```bash
PYTHONPATH=src python -m observatory.organization_roadmap_cli build \
  --strategy fixtures/organization-roadmap/canonical.actual.json \
  --source-revision ff4abbb19da40e73aeb0a83a9b0b904ef6faabed \
  --source-sha256 52a57038a299dd7eb0aea530edf7485c3f0b778dfe7869e58cf865c9864bd72e \
  --repository-snapshot fixtures/organization-roadmap/github-strategy-source.actual.projection.json \
  --as-of 2026-12-10T05:37:36Z --output build/organization-roadmap.json

PYTHONPATH=src python -m observatory.organization_roadmap_cli validate \
  --snapshot build/organization-roadmap.json

PYTHONPATH=src python -m observatory.organization_roadmap_cli query \
  --snapshot build/organization-roadmap.json --view dependencies
```

The CLI refuses output overwrite. Build, validation, queries and comparison need
no live GitHub access or runtime package dependency. The output schema references
pinned Hygiene and existing Observatory definitions; schema tools must use those
local resources rather than downloading unpinned definitions. Native semantic
validation complements that closed JSON Schema boundary and its format checks.

[The actual fixture](../fixtures/organization-roadmap/actual.public.expected.json)
and [provenance](../fixtures/organization-roadmap/actual.provenance.json) join
five genuine inferred initiatives to the native collector's exact historical
`.github` source `5a3ffa4d…`, observed December 10 at 05:09:53Z. ORG-Q02/Q03/Q04
are matched with stale declared intent; Q01/Q05 remain repository-only. Eighteen
other references lack a supplied root snapshot. The other eight RI collection
domains, including issues, remain uncollected. No provider execution, strategic
approval or delivery acceptance is manufactured from this replay.

Functional/schema source `5d8e8a2f47daa29e63c154f78931254f3b07692b` passes 25 focused
controls, including schema formats and resealed nested-field rejections.
The genuine sample, all seven query results and a controlled comparison validate
against the closed schemas. This comparison holds strategy fixed while adding
the supplied native observation; it is not an earlier published organization
state. Runtime bytes remain identical to F2 `e496bc6a…`.
The original 16 RI goldens remain unchanged. A prior 118-test run passed before
the final module-only guard repair; it is not relabeled as an exact-head broad
qualification. Hosted artifact selection, website v2 integration, private/local
consumer adoption, publication and stable-release acceptance remain separate.


## Existing CI manual retained artifact — 2026-12-13

The existing `ci.yml` workflow now has an explicit `roadmap_artifact` manual mode
on public canonical main. It runs only source binding, native build and saved
validation; the ordinary contract job remains unchanged for push/PR/default
manual runs. This review-artifact mode is not a passing broad-CI qualification.
It requires full immutable `strategy_revision`, raw `strategy_sha256` and an
explicit UTC `roadmap_as_of` which cannot be in the future. Source owner and
path stay fixed to public Hygiene `organization/roadmap.v1.json`.

The helper reads a regular Git blob at the exact checked-out SHA, checks the
raw byte hash, then invokes the existing native builder and saved-model
validator. Working-tree replacement cannot replace that selected blob. No
source program, fixture snapshot, repository observation or strategic approval
is selected. The initial hosted model therefore retains missing repository
observations and original proposed/null-review source state.

The only retained ordinary artifact is
`organization-roadmap-v1-<run>-<attempt>`, containing exactly
`organization-roadmap.json`. Its raw SHA is exposed by the producing job; the
actual ordinary ZIP identity/digest and canonical run/attempt/head must be
selected independently by the website. This adds no schedule, publisher,
deployment, repository adoption, strategy mutation or normalized snapshot commit.

Functional source `b345d1e64dbd52ff6e60bf016672678a9713f4ee` passes four focused
Git/source/hash/future-time/symlink/overwrite controls and all 25 existing owner
roadmap tests with the exact cached JSON Schema format runtime. YAML and every
workflow shell block parse. An actual local build from Hygiene
`cfbaac470019bc17c3fd8ecefef65e30bccdeb69` binds raw strategy SHA-256
`52a57038a299dd7eb0aea530edf7485c3f0b778dfe7869e58cf865c9864bd72e` and
passes native validation. Default Python's absent date-time formatter caused
one earlier schema negative control to fail; the format-enabled runtime passes.
Actual GitHub job/artifact, website transport/intake, consumer recovery and live
publication remain separate evidence until the producing run is inspected.
