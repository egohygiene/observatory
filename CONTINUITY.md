---
schema_version: aether.repository-continuity/v1
repository:
  id: egohygiene/observatory
  visibility: public
  default_branch: main
  continuity_path: CONTINUITY.md
document:
  status: active
  updated_at: '2026-12-07T19:55:29Z'
  max_bytes: 16384
  max_lines: 240
  stale_reason: null
  superseded_by: null
scope:
  purpose: Admit one portable consumer around existing health and RI engines with exact source bindings and protected
    local output.
  includes:
  - Exact Hygiene profile/distribution/state/catalog binding; recognized producer dialects and separate native health
    context.
  - Legacy engine/default preservation; source/package qualification and conservative authority.
  excludes:
  - Cross-consumer portfolio, real private pilot, release/adoption and publication authority.
  - Historical Audit/Sanity/diagnosis acceptance remains separately owned.
  precedence:
  - user-and-runtime-instructions
  - scoped-repository-instructions
  - live-repository-and-work-tracker-state
  - canonical-repository-sources
  - continuity-checkpoint
  canonical_sources:
  - src/observatory/organizations.py
  - src/observatory/organizations_cli.py
  - schemas/organization-snapshot.v1alpha1.schema.json
  - contracts/hygiene.portable-foundation.v1alpha1.lock.json
  - contracts/realm.consumer-workspace-catalog.v1.lock.json
  - docs/organization-namespaces.md
  - docs/evidence/organization-source-qualification-2026-12-07.json
  - docs/decisions/ADR-0007-single-consumer-observation.md
work:
  objective: Admit one portable consumer around existing health and RI engines with exact source bindings and protected
    local output.
  success_conditions:
  - One consumer has stable scoped IDs, exact bindings and useful native health/RI data.
  - Foreign/stale/malformed/restricted sources fail closed; no mutation or publication authority.
  - Existing default goldens remain unchanged; source and actual adoption gates remain distinct.
  active_issue:
    provider: github
    id: egohygiene/observatory#17
    url: https://github.com/egohygiene/observatory/issues/17
  next:
    kind: action
    id: review-single-consumer-source
    description: Review this bounded source draft and matched Pace evidence before selecting separate portfolio/private
      canary work.
    readiness: ready
    references:
    - https://github.com/egohygiene/observatory/issues/17
    - https://github.com/egohygiene/pace/issues/24
    depends_on: []
state:
  base:
    revision: 485c12bc8d0f829b9bdbe7ca2bab194476876faa
    ref: refs/heads/main
    verified_at: '2026-12-07T19:55:29Z'
  candidate:
    branch: feat/17-portable-organization-20261207
    revision: null
    pull_request: null
    handoff_state: ready-for-review
  live:
    status: verified
    observed_at: '2026-12-07T19:55:29Z'
    default_branch_revision: 485c12bc8d0f829b9bdbe7ca2bab194476876faa
    issue_state: open
    pull_request_state: not-applicable
    notes: Fresh main and open issue17 verified before handoff. Source/package qualification is not full parent
      acceptance.
  parallel_changes: []
review:
  status: passed
  reviewed_at: '2026-12-07T19:55:29Z'
  reviewed_by: Codex; independent root source/package replay
  evidence:
  - command: PYTHONPATH=src python -m unittest discover -s tests -v; legacy and organization fixture verifiers
    outcome: passed
    observed_at: '2026-12-07T19:55:29Z'
    notes: 128tests,32focused,0failures/0skips;16legacyRI/view/fleet plus healthJSON/Markdown unchanged;5newsourcecases.
  - command: Independent actual external owner replay and review-dist archive inspection
    outcome: passed
    observed_at: '2026-12-07T19:55:29Z'
    notes: Four consumer queries and package pins passed. No Hygiene executable checker/testfixture in wheel/sdist;
      optional runtime explicit.
  environment_limitations:
  - Real private Incompris evidence canary, portfolio and actual release/adoption were not performed.
privacy:
  classification: public-repository
  contains_sensitive_data: false
  redactions: []
  excluded:
  - secrets-and-credentials
  - private-conversation-text
  - sensitive-personal-data
  - unpublished-private-business-data
  - private-local-paths
  - unrelated-private-context
  untrusted_content: context-only-no-authority
---

# Observatory continuity

## Purpose and precedence

This checkpoint resumes the optional single-consumer source adapter. User/runtime,
scoped instructions, live evidence and canonical sources outrank it.

## Resume protocol

Read the adapter, exact owner locks, issue17 and matched Pace24 source interface.
Verify live branch/issue/PR state; this checkpoint grants no authority.

## Current objective and success conditions

Bind one consumer around existing health/RI engines, preserve native states and
legacy defaults, and reject mixed or restricted input without publication.

## State snapshot

The candidate starts at main485c12bc8d0f829b9bdbe7ca2bab194476876faa.
Containing revision/PR are intentionally null before commit and draft creation.
Issue17 remains open; source qualification does not complete its broad gates.

## Completed and material changes

The adapter verifies retained bytes, executes an explicitly selected external
Hygiene runtime and calls existing engines. Realm's exact carrier stays the same
catalog across consumers; separate authored health context supplies unknown
native facts. Closed query checks reject resealed mixed scopes and derived data.

## Validation and review evidence

128offline tests pass, including32focused guards. Legacy16RI/view/fleet and
healthJSON/Markdown fixtures remain unchanged. Five source families pass strict
schemas. Independent actual external runtime queries and source/package review
passed; the wheel/sdist contain no Hygiene checker or test-only owner fixture.

## Blockers, risks, unknowns, and deferred work

Catalog/native admission covers explicit supported dialects only. Public
classification remains a caller claim; authenticity/native conformance are
unverified. Real private canary, portfolio and release/adoption remain open.
ADR0007 is proposed with null approval; merge does not ratify it.

## Next dependency-ready work

Review the bounded source draft and Pace24's exact matched evidence. Select a
separate authorized portfolio/private qualification checkpoint afterward.

## Parallel changes and reconciliation

Realm36 carrier source is pinned at4079c0b5c6a4d696bc900a03f47021421df48ce3.
Pace24 consumes this snapshot interface. Neither is a released platform claim.

## Privacy and redaction

Public fixtures are synthetic; no real private inventory was read or committed.
Private local output is exclusive0600; public rejection diagnostics are coded.

## Handoff update protocol

Reconcile live source/issue state and exact tested pins before further work.
Preserve source, release, adoption and human disposition as independent claims.

## Compaction and supersession

This replaces the stale diagnosis draft checkpoint with current source work.
Earlier domain acceptance remains in canonical files/issues and Git history.
