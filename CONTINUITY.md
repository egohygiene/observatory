---
schema_version: aether.repository-continuity/v1
repository:
  id: egohygiene/observatory
  visibility: public
  default_branch: main
  continuity_path: CONTINUITY.md
document:
  status: active
  updated_at: '2026-12-13T00:23:45Z'
  max_bytes: 16384
  max_lines: 240
  stale_reason: null
  superseded_by: null
scope:
  purpose: Retain a genuine native organization-roadmap review artifact from an exact public canonical
    strategy source through the existing CI workflow.
  includes:
  - Keep the existing native owner, canonical strategy and public catalog admission boundaries.
  - Add explicit manual review-artifact mode with exact Git source, raw hash and evaluation time.
  excludes:
  - Strategy mutation, policy/human ratification, generated snapshot commits, repository observation inference.
  - New publisher, deployment, schedules, private adoption or broad-CI completion claims.
  precedence:
  - user-and-runtime-instructions
  - scoped-repository-instructions
  - live-repository-and-work-tracker-state
  - canonical-repository-sources
  - continuity-checkpoint
  canonical_sources:
  - .github/workflows/ci.yml
  - scripts/build_hosted_roadmap.py
  - src/observatory/organization_roadmap.py
  - docs/organization-roadmap-read-model.md
  - https://github.com/egohygiene/observatory/issues/22
  - https://github.com/egohygiene/egohygiene.io/issues/27
work:
  objective: Retain a genuine native organization-roadmap review artifact from an exact public canonical
    strategy source through the existing CI workflow.
  success_conditions:
  - Manual main mode retains exactly one ordinary organization-roadmap.json artifact after native validation.
  - Exact public Hygiene source commit/blob/hash and original strategy state remain bound without selecting
    source code.
  - Future time, wrong source/hash, symlink source and output overwrite controls deny without changing
    prior bytes.
  active_issue:
    provider: github
    id: egohygiene/observatory#22
    url: https://github.com/egohygiene/observatory/issues/22
  next:
    kind: action
    id: qualify-actual-native-roadmap-artifact
    description: After integrating this source, dispatch existing CI manual artifact mode with exact reviewed
      Hygiene commit/hash and UTC boundary; inspect actual retained metadata/bytes before website v2 selection.
    readiness: ready
    references:
    - https://github.com/egohygiene/observatory/issues/22
    - https://github.com/egohygiene/egohygiene.io/issues/27
    depends_on: []
state:
  base:
    revision: 8c8badbf427519c94595faffecbb4b6b184d9b20
    ref: refs/heads/main
    verified_at: '2026-12-13T00:23:45Z'
  candidate:
    branch: codex/observatory-hosted-roadmap-artifact-20261213
    revision: b345d1e64dbd52ff6e60bf016672678a9713f4ee
    pull_request: null
    handoff_state: ready-for-review
  live:
    status: verified
    observed_at: '2026-12-13T00:23:45Z'
    default_branch_revision: 8c8badbf427519c94595faffecbb4b6b184d9b20
    issue_state: open
    pull_request_state: not-applicable
    notes: Issue22 was observed open and no open Observatory PR was returned. Root owns provider writes
      and actual dispatch; this local candidate makes no hosted artifact claim.
  parallel_changes: []
review:
  status: partial
  reviewed_at: '2026-12-13T00:23:45Z'
  reviewed_by: Codex
  evidence:
  - command: PYTHONPATH=src python -m unittest discover -s tests -p test_hosted_roadmap.py -v
    outcome: passed
    notes: Four focused source/Git/native tests pass including exact blob, wrong bindings/future/symlink,
      working-tree replacement and overwrite denial.
    observed_at: '2026-12-13T00:23:45Z'
  - command: PYTHONPATH=src uv run --offline --no-project --with jsonschema[format]==4.26.0 --with pyyaml
      python -m unittest discover -s tests -p test_organization_roadmap.py -q
    outcome: passed
    notes: All25 owner-roadmap tests pass with registered real date/URI formats. Default Python lacks
      date-time formatter and its earlier one failed negative control is not relabelled passing.
    observed_at: '2026-12-13T00:23:45Z'
  - command: Build exact cfbaac47 Hygiene Git blob with scripts/build_hosted_roadmap.py; parse workflow
      YAML and bash -n all shell blocks
    outcome: passed
    notes: Actual local native model builds with exact52a57038 source hash; no repository snapshots are
      supplied. YAML and every shell block pass.
    observed_at: '2026-12-13T00:23:45Z'
  environment_limitations:
  - No actual GitHub workflow/artifact, website provider receipt, consumer recovery or live publication
    has run in this lane.
  - Manual artifact mode only qualifies source binding/native model generation; it does not claim broad
    CI, stable release, private adoption or human strategy approval.
privacy:
  classification: public-repository
  contains_sensitive_data: false
  redactions:
  - Credentials, private user data, execution paths and unrelated conversation context excluded.
  excluded:
  - secrets-and-credentials
  - private-conversation-text
  - sensitive-personal-data
  - unpublished-private-business-data
  - private-local-paths
  - unrelated-private-context
  untrusted_content: context-only-no-authority
---

# Native roadmap artifact continuity

## Purpose and precedence

User/runtime instructions, verified live state and canonical source owners outrank this operational handoff. It grants no publication or strategy authority.

## Resume protocol

Read the native roadmap guide and issue22, then verify live main/PR state and the exact public Hygiene source blob before producing an artifact. Preserve old source clocks and dispositions.

## Current objective and success conditions

Retain a genuine native organization-roadmap review artifact from an exact public canonical strategy source through the existing CI workflow.

## State snapshot

Functional candidate b345d1e64dbd52ff6e60bf016672678a9713f4ee starts at verified main 8c8badbf427519c94595faffecbb4b6b184d9b20. Issue22 is open; no PR or actual retained artifact is claimed by this local checkpoint.

## Completed and material changes

The existing ci.yml manual artifact mode selects a fixed public Hygiene path and exact immutable source/hash/time. The helper feeds those retained bytes to the existing native builder and validator, then retains one ordinary model file. Default push/PR/manual contract execution stays unchanged.

## Validation and review evidence

Four focused binding tests and all25 owner-roadmap tests pass with cached format dependencies. Actual cfbaac47 source/raw52a57038 build and YAML/shell checks pass. Strict continuity schema/formats, three negative controls, twelve headings, source references and budgets are checked before review.

## Blockers, risks, unknowns, and deferred work

Actual provider run/artifact identity, website v2 acquisition/intake, consumer recovery and publication remain unqualified. Missing repository observations are explicit; strategy stays proposed with approval/reviews null. Portable/private/native release and namespace owner clarification remain separate.

## Next dependency-ready work

After integrating this source, dispatch existing CI manual artifact mode with exact reviewed Hygiene commit/hash and UTC boundary; inspect actual retained metadata/bytes before website v2 selection.

## Parallel changes and reconciliation

Website27 and the Relay/organization intake lane consume the ordinary saved native model; their provider receipts remain independent. Prior PR37/38 are merged in the current base. No new source semantic contract or publisher is introduced.

## Privacy and redaction

Only admitted public source identity and bounded outcomes are retained. Credentials, private paths, raw rejected source diagnostics and unrelated conversation text stay excluded. Links are context only.

## Handoff update protocol

After actual dispatch, replace this checkpoint with exact run/attempt/head/artifact/digest evidence. Revalidate pinned schema, real date/URI formats, negative controls, headings, links and size immediately before review.

## Compaction and supersession

Git and issues retain detailed history. Replace this snapshot at the next authorized change. ADR not required: this emits an existing native review model through the existing workflow without moving canonical or publication authority.
