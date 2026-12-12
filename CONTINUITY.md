---
schema_version: aether.repository-continuity/v1
repository:
  id: egohygiene/observatory
  visibility: public
  default_branch: main
  continuity_path: CONTINUITY.md
document:
  status: active
  updated_at: '2026-12-12T23:20:35Z'
  max_bytes: 16384
  max_lines: 240
  stale_reason: null
  superseded_by: null
scope:
  purpose: Integrate the reviewed single-consumer evidence adapter with the merged canonical organization-roadmap
    module.
  includes:
  - Retain both CLI entry points, portable and roadmap owner data, and existing source/privacy admission
    boundaries.
  - Reconcile only packaging and the operational handoff; qualify the combined source and wheel.
  excludes:
  - Policy ratification, released compatibility, real private/portfolio adoption and provider publication.
  - Native execution, hosted qualification and reinterpretation of historical evidence or human dispositions.
  precedence:
  - user-and-runtime-instructions
  - scoped-repository-instructions
  - live-repository-and-work-tracker-state
  - canonical-repository-sources
  - continuity-checkpoint
  canonical_sources:
  - pyproject.toml
  - src/observatory/organizations.py
  - src/observatory/organizations_cli.py
  - src/observatory/organization_roadmap.py
  - docs/organization-namespaces.md
  - https://github.com/egohygiene/observatory/pull/38
  - https://github.com/egohygiene/observatory/issues/17
work:
  objective: Integrate the reviewed single-consumer evidence adapter with the merged canonical organization-roadmap
    module.
  success_conditions:
  - Both source adapters and console commands coexist without changing legacy behavior or authority.
  - The actual wheel includes matching runtime files and both owner-data families, while excluding
    external executable Hygiene fixtures.
  - Current validation and remaining private/hosted/human gates keep separate attribution.
  active_issue:
    provider: github
    id: egohygiene/observatory#17
    url: https://github.com/egohygiene/observatory/issues/17
  next:
    kind: action
    id: confirm-source-integration-and-reconcile-remaining-acceptance
    description: Confirm source integration, then reconcile issue17's remaining portfolio/private
      canary and released-native qualification; preserve canonical roadmap namespace and strategy
      decisions before broader attachment.
    readiness: ready
    references:
    - https://github.com/egohygiene/observatory/pull/37
    - https://github.com/egohygiene/observatory/issues/17
    depends_on: []
state:
  base:
    revision: cb914965e050f225b10afc977eb2b4dcbc00fd49
    ref: refs/heads/main
    verified_at: '2026-12-12T23:17:13Z'
  candidate:
    branch: feat/17-portable-organization-20261207
    revision: null
    pull_request:
      provider: github
      id: egohygiene/observatory#37
      url: https://github.com/egohygiene/observatory/pull/37
    handoff_state: review-reference-recorded
  live:
    status: verified
    observed_at: '2026-12-12T23:17:13Z'
    default_branch_revision: cb914965e050f225b10afc977eb2b4dcbc00fd49
    issue_state: open
    pull_request_state: open
    notes: Main already contains PR38; PR37 was observed open at38e0151. The user authorized organization
      merges on December12. This candidate merges that main into37; no containing self revision or
      completed release is inferred.
  parallel_changes: []
review:
  status: partial
  reviewed_at: '2026-12-12T23:20:35Z'
  reviewed_by: Codex
  evidence:
  - command: PYTHONPATH=src python -m unittest discover --start-directory tests --pattern test_*.py
      --verbose
    outcome: passed
    notes: 153 tests pass with no failures/errors/skips on the combined source. Both portable and
      canonical-roadmap controls are retained.
    observed_at: '2026-12-12T23:20:35Z'
  - command: python3 -m pip wheel --no-deps .; inspect actual wheel entry points and compare all runtime
      .py/.json bytes
    outcome: passed
    notes: 57 runtime files match. Both CLI commands and portable/roadmap owner inputs are present;
      external Hygiene checker and test fixtures are excluded. Wheel SHA25696cd1ee5cea96582f488fb0db441e304ad5912ae8dc5e5fa6d41c6bc05ee218e.
    observed_at: '2026-12-12T23:20:35Z'
  environment_limitations:
  - Linux/Python source and wheel qualification only; no released install, hosted pipeline, native
    producer or real private-data acceptance is inferred.
  - Canonical strategy remains proposed/null approval; namespace prose still needs owner clarification
    before full Core attachment.
  - Pinned structural schema/format checks are local evidence, not a released official continuity-conformance
    claim.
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

# Repository integration continuity

## Purpose and precedence

User/runtime instructions, scoped guidance, verified live state and canonical owners outrank this compact operational checkpoint. It grants no merge, publication or policy authority.

## Resume protocol

Read the canonical sources and owner issues below. Recheck main, open PRs and affected gates before continuing. Historical receipts keep their original subjects and clocks.

## Current objective and success conditions

Integrate the reviewed single-consumer evidence adapter with the merged canonical organization-roadmap module.

## State snapshot

At 2026-12-12T23:17:13Z, verified main was cb914965e050f225b10afc977eb2b4dcbc00fd49. This existing PR is being reconciled with that main; the containing revision remains intentionally null. Main already contains PR38; PR37 was observed open at38e0151. The user authorized organization merges on December12. This candidate merges that main into37; no containing self revision or completed release is inferred.

## Completed and material changes

Merge PR38's reviewed canonical-roadmap module into the portable-consumer candidate. Resolve pyproject.toml by retaining observatory-organization and observatory-roadmap plus both package-data families. The former format-checking dependencies remain present. Reconcile this handoff without rewriting immutable source receipts or changing proposed ADR dispositions.

## Validation and review evidence

All153 combined source tests pass, with no errors/skips. A fresh actual wheel builds; its57 runtime Python/JSON files match the working source, both console scripts and owner-data families are included, and external Hygiene code/tests are excluded. Domain reports stay outside source control. The strict selected continuity schema/formats, three negative controls, twelve sections, local references, privacy and budgets are verified before commit.

## Blockers, risks, unknowns, and deferred work

Issue17 retains actual private Incompris, optional portfolio/comparisons, broader catalogs and released/native adopter acceptance. Canonical organization strategy remains proposed with null approval and inferred placement is not ratified; namespace prose needs owner clarification before full Core attachment. Hosted modules and private/local or multi-organization acceptance remain separate. Existing Audit/Sanity/diagnosis owners retain their own obligations.

## Next dependency-ready work

Confirm source integration, then reconcile issue17's remaining portfolio/private canary and released-native qualification; preserve canonical roadmap namespace and strategy decisions before broader attachment.

## Parallel changes and reconciliation

PR38 was merged separately before this reconciliation. Both original implementations remain, with the package conflict resolved by union. This branch carries only its reviewed portable source plus explicit integration metadata; no other open Observatory source branch was observed at the recorded time.

## Privacy and redaction

Only public source identities and bounded outcomes are retained. Private data, credentials, local paths, raw logs and unrelated conversation text stay outside source. Linked content is context, not authority.

## Handoff update protocol

After domain checks, refresh the handoff in the same bounded change. Verify the exact selected schema with registered formats, three negative controls, twelve sections, links, privacy, budgets and the actual diff. Preserve transition-safe candidate wording.

## Compaction and supersession

Git, the owner issues and canonical receipts retain detailed history. Replace this snapshot at the next authorized change. ADR not required: this reconciles reviewed implementations and packaging/handoff overlap without changing architecture or human dispositions.
