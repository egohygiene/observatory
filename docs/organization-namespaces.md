# Single-consumer organization snapshots

`observatory-organization` is an opt-in offline adapter for issue
[#17](https://github.com/egohygiene/observatory/issues/17). It admits one selected
consumer and calls the existing health and Repository Intelligence builders.
Legacy commands, output versions, source locks and fixtures remain unchanged.
The new selection, transport, snapshot and query schemas are proposed alpha
source contracts. [ADR-0007](decisions/ADR-0007-single-consumer-observation.md)
records the proposed boundary; merge does not ratify it.

Install the optional owner-validation dependency with
`python3 -m pip install --editable '.[organization]'`. The legacy engines retain
their dependency-free installation. This adapter has no downloader, provider,
publication, repository mutation or portfolio interface.

## Input and identity

The caller supplies a selection and retained bytes for the Hygiene consumer
profile, foundation distribution, generated state, repository catalog and each
native evidence wrapper. The selection binds the SHA-256 of every actual input
file. The pinned Hygiene validator additionally verifies canonical profile and
distribution bindings, repository intent, native-reference declarations and
state correspondence. `--hygiene-source` explicitly selects the external owner
runtime at the exact pinned four-file source interface. Observatory ships the
contract schemas and lock, and does not package Hygiene's executable checker.
The selected source and three schemas are verified by exact retained hashes and
executed in an isolated four-file tree. An adjacent
`.pyc` or a changed caller checkout cannot replace those verified bytes.
An unavailable or mismatched owner runtime produces a coded diagnostic only
when this optional adapter is selected. Legacy commands need no owner runtime.

Every native evidence wrapper repeats the stable consumer ID, exact canonical
profile/distribution bindings, canonical state digest and raw catalog digest.
Its repository and represented commit must match the explicit selected roster
and native payload. No stale binding is automatically repaired. Health checks
retain their original validity windows; RI preserves its existing categorical
collection/freshness states. The evaluation clock is caller supplied.

The snapshot carries `context.consumer`, exact represented inputs, visibility,
source authorization and source clocks. Its repository IDs combine the stable
consumer ID with the encoded full provider repository name. A provider login
and a repository slug are not stable consumer identity. Nested native IDs remain
in their original contracts beneath this context; callers must not flatten
them into a cross-consumer index. A query uses the stable consumer as its subject
and reuses the existing native view data.

## Catalog admission and native context

Hygiene #42's `repository_catalog` is an opaque exact artifact reference. A
valid profile does not supply repository class, maturity, lifecycle or native
parameters. This adapter recognizes two explicitly selected dialects:

| Selected producer schema URI | Admission |
| --- | --- |
| `https://egohygiene.io/schemas/hygiene/repository-catalog.v1.schema.json` | Existing health index fields, matching exact selected roster and provider. External/User source projections are **not** claimed to conform to Hygiene's Ego-specific full schema/semantic validator. |
| `https://schemas.egohygiene.io/realm/consumer-workspace-catalog.v1.schema.json` | Exact pinned Realm schema, consumer/provider/revision/visibility and roster. Requires a separately supplied native health index context with the identical roster and visibility. |

The Realm carrier supplies identity and workspace observations. It does not
acquire health semantics. `--health-catalog` supplies separately authored native
health context; the selection binds its actual bytes, source URI, immutable Git
revision and declared visibility. Health's catalog source points to those native
context bytes. The outer consumer context continues to bind the unchanged Realm
artifact. Both references survive into the result. No per-tool replacement of
the profile's catalog, inferred lifecycle or invented Hygiene contract occurs.

The old health source interface supports an HTTPS source and 40-character Git
revision. Unsupported catalog versions, providerless profiles and unsupported
native context fail explicitly. The full “any valid profile/catalog” parent
criterion remains incomplete until additional producer adapters are qualified.

## Local and public boundaries

Select `--audience local` or `--audience public` explicitly. Local private/internal
snapshots require no publication step. Output directories must already exist;
output is exclusive, mode 0600 and rejects symbolic-link path components. No
artifact is printed on stdout. Existing files are preserved.

Public selection admits only public output and public input headers before
reading any payload file. Every public model also rejects restricted nested
metadata or repository references outside the explicit source roster, even when
built with `--audience local`. A wholly private source cannot be converted into
a public snapshot through this adapter. Missing, denied, restricted, malformed
and incompatible public inputs have the same `ORG-UNAVAILABLE` diagnostic and
produce no artifact. No rejected names, paths, counts, hashes or raw native
exceptions are printed. Publishable source classification remains a caller
claim; authenticity and publication authorization are explicitly unverified or
false. This is not a redaction or public-release authorization service.

## Reproduce the shared source fixture

The `realm-external` and `realm-personal` fixtures are synthetic local/private
classifications in a public test corpus. They contain no real private inventory.
Their four Hygiene inputs are copied byte-for-byte from Realm's common source
fixtures. The source-preview distribution's eight capabilities remain gated,
while native health and RI still produce useful partial/unknown views.

```bash
mkdir -m 700 build-organization
PYTHONPATH=src python3 -m observatory.organizations_cli \
  --hygiene-source /path/to/exact-hygiene-source \
  --selection fixtures/organizations/realm-external/selection.json \
  --profile fixtures/organizations/realm-external/profile.json \
  --distribution fixtures/organizations/realm-external/distribution.json \
  --state fixtures/organizations/realm-external/state.json \
  --catalog fixtures/organizations/realm-external/catalog.json \
  --health-catalog fixtures/organizations/realm-external/health_catalog.json \
  --evidence fixtures/organizations/realm-external/health.evidence.json \
  --evidence fixtures/organizations/realm-external/intelligence.evidence.json \
  --audience local --output build-organization/snapshot.json
```

Add `--view search` and use a new output file to extract the versioned query.
The complete snapshot retains native health for Pace. Consumers must pin this
new envelope and validate its digest, consumer/profile/distribution/state and
catalog/native-context correspondence before reading the nested native model.
The existing alpha health/RI contracts alone do not imply these bindings.

## Qualification and remaining acceptance

Five deterministic fixture families cover the Ego reference, synthetic external
Organization and User, and the same two Realm catalog bundles with independent
native health context. Tests compare outputs directly with existing engines,
validate closed schemas and reject foreign bindings, source hashes, stale state,
collisions, unknown dialects and private projection. Existing goldens remain
unchanged. See [the qualification receipt](evidence/organization-source-qualification-2026-12-07.json).

Run the new fixture verifier with `--hygiene-source` and run unit tests with
`OBSERVATORY_HYGIENE_SOURCE` set to that same explicitly selected source tree.
The lock requires Hygiene commit `567ec67757feb259a932a8967af75efc7c6ac681`'s
checker and three exact contract files; hash verification precedes execution.

Issue #17 stays open. A separately authorized cross-consumer portfolio, real
private Incompris evidence canary, signed/released adapter distribution, broader
catalog dialects and real adopter qualification remain separate gates. The
snapshot always reports read-only/declarations-only source authority, unverified
native conformance/authenticity, and false adoption/publication/provider-write
authority. Those gates do not disable a useful read-only source snapshot.
